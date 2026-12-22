"""Testes das otimizações de desempenho, SQLite, memória e empacotamento."""
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from services import database, history, luna_mood, settings, statistics, subjects, universe, wardrobe


ROOT = Path(__file__).resolve().parents[1]


class PerformanceOptimizationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data_dir = Path(folder.name)
        db_guard = patch.object(database, "DB_PATH", self.data_dir / "lunary.db")
        prefs_guard = patch.object(luna_mood, "PREFS", self.data_dir / "luna_mood.json")
        db_guard.start()
        prefs_guard.start()
        self.addCleanup(db_guard.stop)
        self.addCleanup(prefs_guard.stop)
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        wardrobe.init_wardrobe()
        history.ensure_history_schema()

    def _insert_session(self, sid, subject, duration, study_day, mode="Pomodoro", completed=1):
        ts = datetime(study_day.year, study_day.month, study_day.day, 14, 0, tzinfo=timezone.utc).isoformat()
        with closing(database.get_connection()) as db, db:
            db.execute(
                """INSERT INTO study_sessions
                (id, subject, duration, mode, completed, study_date, created_at, updated_at, ended_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (sid, subject, duration, mode, completed, study_day.isoformat(), ts, ts, ts),
            )

    def test_equipped_accessory_is_lock_free_and_matches_wardrobe(self):
        self._insert_session("s1", "Programação", 4000, date.today())
        wardrobe.equip_accessory("bow")
        expected = wardrobe.get_wardrobe()["equipped_item"]
        with closing(database.get_connection()) as writer, writer:
            writer.execute("BEGIN IMMEDIATE")
            fast = wardrobe.get_equipped_accessory()
        self.assertEqual(fast["id"], expected["id"])
        self.assertEqual(fast["name"], expected["name"])

    def test_home_metrics_and_mood_from_metrics_match_legacy_queries(self):
        today = date.today()
        self._insert_session("s1", "Programação", 1800, today)
        self._insert_session("s2", "Matemática", 900, today)
        self._insert_session("s3", "Inglês", 1200, today - timedelta(days=1))
        self._insert_session("s4", "História", 600, today - timedelta(days=2))

        metrics = database.get_home_metrics(today)
        self.assertEqual(metrics["today_duration"], database.get_today_duration())
        self.assertEqual(metrics["today_count"], statistics.get_statistics("Dia")["count"])
        self.assertEqual(metrics["streak"], database.get_streak())
        self.assertEqual(metrics["prior_day"], (today - timedelta(days=1)).isoformat())

        goal_seconds = settings.get_settings()["daily_goal_minutes"] * 60
        fast_mood = luna_mood.mood_from_metrics(
            metrics["today_duration"], metrics["prior_day"], goal_seconds, today
        )
        full_mood = luna_mood.current_mood()
        self.assertEqual(fast_mood, full_mood)

    def test_sqlite_statistics_aggregation_matches_all_periods(self):
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        self._insert_session("a1", "Programação", 1500, today)
        self._insert_session("a2", "Matemática", 900, monday)
        self._insert_session("a3", "Programação", 1200, today.replace(day=1))
        self._insert_session("a4", "Inglês", 600, date(today.year, 1, 1))

        for period in ("Dia", "Semana", "Mês", "Ano"):
            res = statistics.get_statistics(period)
            self.assertEqual(res["total"], sum(res["values"]))
            self.assertEqual(res["total"], sum(sec for _, sec in res["subjects"]))
            self.assertGreaterEqual(res["count"], 1)

    def test_universe_combined_scan_preserves_metrics_and_read_snapshot(self):
        today = date.today()
        self._insert_session("u1", "Programação", 3600, today, mode="Pomodoro", completed=1)
        self._insert_session("u2", "Matemática", 1800, today - timedelta(days=1), mode="Livre", completed=0)
        first = universe.get_universe()
        self.assertEqual(first["total"], 5400)
        self.assertGreaterEqual(sum(1 for b in first["badges"] if b["unlocked"]), 2)
        # Segunda leitura (sem novos desbloqueios) não exige bloqueio exclusivo.
        with closing(database.get_connection()) as writer, writer:
            writer.execute("BEGIN IMMEDIATE")
            second = universe.get_universe()
        self.assertEqual(second["total"], first["total"])
        self.assertEqual(len(second["badges"]), len(first["badges"]))

    def test_packaging_excludes_windows_and_legacy_assets(self):
        inv = json.loads((ROOT / "tools/play_files.json").read_text(encoding="utf-8"))
        self.assertNotIn("assets/lunary_windows.ico", inv)
        self.assertNotIn("screens/placeholder.py", inv)
        self.assertFalse(any(k.startswith("assets/sounds/windows/") for k in inv))
        self.assertFalse(any(k.endswith("/luna_default.png") for k in inv))
        self.assertFalse(any(
            k.startswith("assets/achievements/") and not Path(k).name.startswith("phase_")
            for k in inv
        ))
        for i in range(5):
            self.assertIn(f"assets/achievements/phase_{i}.png", inv)

        config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        excluded = set(config["tool"]["flet"]["app"]["exclude"])
        self.assertIn("assets/achievements/paw.png", excluded)
        self.assertIn("assets/achievements/journey_1000.png", excluded)

    def test_main_defers_non_initial_screen_imports(self):
        env = dict(FLET_APP_STORAGE_DATA=str(self.data_dir))
        code = (
            "import sys, main; "
            "loaded = [m for m in ('screens.statistics','screens.history','screens.profile',"
            "'screens.achievements','screens.wardrobe','screens.backup') if m in sys.modules]; "
            "assert not loaded, loaded"
        )
        subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**__import__("os").environ, **env}, check=True)


if __name__ == "__main__":
    unittest.main()
