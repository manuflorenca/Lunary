"""Security and gray-box resilience tests for SQLite queries, SQLi, and corrupted rows."""
import sqlite3
import tempfile
import unittest
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from unittest.mock import patch

from services import (
    achievements, database, history, luna_mood, preferences,
    recovery, settings, statistics, subjects, universe, wardrobe,
)


class SecurityDatabaseTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_sec_db_")
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, "DATA_DIR", root))
        stack.enter_context(patch.object(database, "DB_PATH", root / "lunary.db"))
        stack.enter_context(patch.object(luna_mood, "PREFS", root / "luna_mood.json"))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        wardrobe.init_wardrobe()
        preferences.init_preferences()
        history.ensure_history_schema()
        recovery.init_recovery()

    def test_sql_injection_payloads_treated_strictly_as_data(self):
        payloads = [
            "'; DROP TABLE study_sessions; --",
            '" OR 1=1 --',
            "Sub' UNION SELECT name FROM sqlite_master--",
            "A'); DELETE FROM subjects; --",
        ]
        today = date.today().strftime("%d/%m/%Y")
        for payload in payloads:
            sid = subjects.save_subject(payload[:40], subjects.PALETTE[0])
            sess_id = history.save_history_session(sid, 120, today, "00:01")
            self.assertTrue(sess_id)
            page = history.get_history_page(0, subject=payload[:40], filter_subject=True)
            self.assertGreaterEqual(page["count"], 1)
        with sqlite3.connect(database.DB_PATH) as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertTrue({"study_sessions", "subjects", "app_settings", "app_preferences", "luna_wardrobe"} <= tables)

    def test_corrupt_preference_text_value_falls_back_safely(self):
        with sqlite3.connect(database.DB_PATH) as db:
            db.execute("UPDATE app_preferences SET value = 'corrupt_text' WHERE key = 'focus'")
        prefs = preferences.get_preferences()
        self.assertEqual(prefs["focus"], preferences.DEFAULTS["focus"])

    def test_missing_singleton_rows_do_not_crash_reads(self):
        with sqlite3.connect(database.DB_PATH) as db:
            db.execute("DELETE FROM app_settings WHERE id = 1")
            db.execute("DELETE FROM luna_wardrobe WHERE id = 1")
        s = settings.get_settings()
        self.assertEqual(s["daily_goal_minutes"], settings.DEFAULT_GOAL)
        w = wardrobe.get_wardrobe()
        self.assertEqual(w["equipped"], "original")
        u = universe.get_universe()
        self.assertIn("badges", u)

    def test_corrupt_session_dates_and_timestamps_do_not_crash_screens(self):
        today_iso = date.today().isoformat()
        with sqlite3.connect(database.DB_PATH) as db:
            db.execute("""INSERT INTO study_sessions
                (id, subject, duration, mode, completed, study_date, created_at, updated_at, ended_at)
                VALUES ('bad-1', 'Programação', 600, 'Livre', 0, 'not-a-date', 'bad-ts', 'bad-ts', 'bad-ts')""")
            db.execute("""INSERT INTO study_sessions
                (id, subject, duration, mode, completed, study_date, created_at, updated_at, ended_at)
                VALUES ('bad-2', 'Programação', 600, 'Livre', 0, ?, 'bad-ts', 'bad-ts', 'bad-ts')""", (today_iso,))
            db.execute("""INSERT INTO study_sessions
                (id, subject, duration, mode, completed, study_date, created_at, updated_at, ended_at)
                VALUES ('bad-3', 'Programação', 600, 'Livre', 0, ?, '2026-12-22T10:00:00+00:00', '2026-12-22T10:00:00+00:00', '2026-12-22T10:00:00+00:00')""",
                (today_iso[:8] + "01-bad",))
        page = history.get_history_page(0)
        self.assertEqual(page["count"], 3)
        self.assertIsNotNone(history.session_end({"ended_at": "bad", "created_at": "bad"}))
        self.assertIsInstance(statistics.get_statistics("Dia"), dict)
        self.assertIsInstance(statistics.get_statistics("Semana"), dict)
        self.assertIsInstance(statistics.get_statistics("Mês"), dict)
        self.assertIsInstance(universe.get_universe(), dict)
        self.assertIsInstance(achievements.get_achievements(), dict)
        self.assertIsNotNone(luna_mood.current_mood())

    def test_corrupt_lunar_awards_key_does_not_crash_universe(self):
        with sqlite3.connect(database.DB_PATH) as db:
            db.execute("INSERT INTO lunar_awards VALUES ('bad:key', '2026-01-01')")
            db.execute("INSERT INTO lunar_awards VALUES ('week:not-a-date:seconds', '2026-01-01')")
        data = universe.get_universe()
        self.assertIn("badges", data)

    def test_negative_duration_never_crashes_or_formats_negative(self):
        self.assertEqual(database.format_duration(-120), "0h 00m")
        self.assertEqual(statistics.duration_label(-120), "0s")
        self.assertEqual(statistics.exact_duration(-120), "0s")
        journey = achievements.calculate_achievements([
            {"subject": "Math", "duration": -500, "mode": "Livre", "completed": 0, "study_date": "2026-12-22"}
        ])
        self.assertEqual(journey["level_index"], 0)

    def test_corrupt_sqlite_file_detected_and_preserved_untouched(self):
        corrupt_payload = b"CORRUPTED_SQLITE_HEADER_DATA_PRESERVE_ME" * 16
        database.DB_PATH.write_bytes(corrupt_payload)
        ok, detail = database.check_database_health()
        self.assertFalse(ok)
        self.assertTrue(detail)
        self.assertEqual(database.DB_PATH.read_bytes(), corrupt_payload)


if __name__ == "__main__":
    unittest.main()
