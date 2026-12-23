"""Security and gray-box resilience tests for SQLite queries, SQLi, and corrupted rows."""
import sqlite3
import tempfile
import unittest
from collections.abc import Mapping
from contextlib import ExitStack, closing
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from services import (
    achievements, database, history, luna_mood, preferences,
    recovery, settings, statistics, subjects, universe, wardrobe,
)


class _ReadOnlyMapping(Mapping):
    def __init__(self, data):
        self._data = dict(data)

    def __getitem__(self, key):
        return self._data[key]

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)


class SecurityDatabaseTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_sec_db_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, "DATA_DIR", self.root))
        stack.enter_context(patch.object(database, "DB_PATH", self.root / "lunary.db"))
        stack.enter_context(patch.object(luna_mood, "PREFS", self.root / "luna_mood.json"))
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
        past_day = (date.today() - timedelta(days=1)).strftime("%d/%m/%Y")
        for payload in payloads:
            sid = subjects.save_subject(payload[:40], subjects.PALETTE[0])
            sess_id = history.save_history_session(sid, 120, past_day, "12:00")
            self.assertTrue(sess_id)
            page = history.get_history_page(0, subject=payload[:40], filter_subject=True)
            self.assertGreaterEqual(page["count"], 1)
        with closing(sqlite3.connect(database.DB_PATH)) as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertTrue({"study_sessions", "subjects", "app_settings", "app_preferences", "luna_wardrobe"} <= tables)

    def test_corrupt_preference_text_value_falls_back_safely(self):
        with closing(sqlite3.connect(database.DB_PATH)) as db, db:
            db.execute("UPDATE app_preferences SET value = 'corrupt_text' WHERE key = 'focus'")
        prefs = preferences.get_preferences()
        self.assertEqual(prefs["focus"], preferences.DEFAULTS["focus"])

    def test_missing_singleton_rows_do_not_crash_reads(self):
        with closing(sqlite3.connect(database.DB_PATH)) as db, db:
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
        with closing(sqlite3.connect(database.DB_PATH)) as db, db:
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
        with closing(sqlite3.connect(database.DB_PATH)) as db, db:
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

    def test_check_database_health_handles_spaces_and_special_uri_chars(self):
        special_dir = self.root / "pasta #1 %20 teste"
        special_dir.mkdir(parents=True, exist_ok=True)
        special_db = special_dir / "lunary #test.db"
        with closing(sqlite3.connect(special_db)) as db, db:
            db.execute("CREATE TABLE ok (id INTEGER PRIMARY KEY)")
        ok, detail = database.check_database_health(special_db)
        self.assertTrue(ok, detail)

    def test_history_session_end_and_edit_accept_sqlite_row_and_mapping(self):
        past_br = (date.today() - timedelta(days=1)).strftime("%d/%m/%Y")
        subj_id = subjects.save_subject("Física", subjects.PALETTE[0])
        # 1. Create
        session_id = history.save_history_session(subj_id, 1800, past_br, "10:05")
        with closing(database.get_connection()) as db:
            full_row = db.execute("SELECT * FROM study_sessions WHERE id=?", (session_id,)).fetchone()
            partial_row = db.execute("SELECT id, created_at FROM study_sessions WHERE id=?", (session_id,)).fetchone()
            null_row = db.execute("SELECT NULL AS ended_at, NULL AS created_at").fetchone()
            self.assertIsInstance(full_row, sqlite3.Row)
            self.assertIsNotNone(history.session_end(full_row))
            self.assertIsNotNone(history.session_end(partial_row))
            fallback = history.session_end(null_row)
            self.assertEqual((fallback.year, fallback.month, fallback.day, fallback.hour, fallback.minute),
                             (1970, 1, 1, 0, 0))
            self.assertIsNotNone(fallback.tzinfo)
        self.assertIsNotNone(history.session_end(_ReadOnlyMapping({"ended_at": "2026-12-22T01:02:03+00:00"})))
        empty_fallback = history.session_end(_ReadOnlyMapping({}))
        self.assertEqual((empty_fallback.year, empty_fallback.month, empty_fallback.day,
                          empty_fallback.hour, empty_fallback.minute), (1970, 1, 1, 0, 0))
        self.assertIsNotNone(empty_fallback.tzinfo)

        # 2. Edit existing session (internally passes sqlite3.Row `old` to session_end)
        edited_id = history.save_history_session(subj_id, 2400, past_br, "10:05", session_id=session_id)
        self.assertEqual(edited_id, session_id)
        page = history.get_history_page(0)
        self.assertEqual(page["count"], 1)
        self.assertEqual(page["sessions"][0]["duration"], 2400)

        # Edit with ended_at = NULL on existing row
        with closing(database.get_connection()) as db, db:
            db.execute("UPDATE study_sessions SET ended_at = NULL WHERE id=?", (session_id,))
        edited_id2 = history.save_history_session(subj_id, 2700, past_br, "10:06", session_id=session_id)
        self.assertEqual(edited_id2, session_id)
        self.assertEqual(history.get_history_page(0)["sessions"][0]["duration"], 2700)

        # 3. Delete in sequence
        history.delete_history_session(session_id)
        self.assertEqual(history.get_history_page(0)["count"], 0)

    def test_calculate_achievements_accepts_sqlite_row_objects(self):
        past_br = (date.today() - timedelta(days=1)).strftime("%d/%m/%Y")
        subj_id = subjects.save_subject("Química", subjects.PALETTE[1])
        history.save_history_session(subj_id, 3600, past_br, "10:02")
        with closing(database.get_connection()) as db:
            rows = db.execute("SELECT * FROM study_sessions").fetchall()
            partial = db.execute("SELECT duration, study_date FROM study_sessions").fetchall()
        self.assertIsInstance(rows[0], sqlite3.Row)
        journey = achievements.calculate_achievements(rows)
        self.assertEqual(journey["total"], 3600)
        self.assertEqual(journey["streak"], 1)
        journey_partial = achievements.calculate_achievements(partial)
        self.assertEqual(journey_partial["total"], 3600)


if __name__ == "__main__":
    unittest.main()
