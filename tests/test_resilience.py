"""Resilience tests: corrupt recovery journal, timer clock step-back, AdBudget fail-closed, corrupt DB startup."""
import ast
import sqlite3
import sys
import tempfile
import unittest
from contextlib import ExitStack, closing
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

from services import ad_budget, database, history, preferences, recovery, settings, subjects, timer, wardrobe


class ResilienceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_resilience_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, "DATA_DIR", self.root))
        stack.enter_context(patch.object(database, "DB_PATH", self.root / "lunary.db"))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        wardrobe.init_wardrobe()
        preferences.init_preferences()
        history.ensure_history_schema()
        recovery.init_recovery()

    def test_corrupt_recovery_journal_recovers_protected_time_without_crash(self):
        with closing(sqlite3.connect(database.DB_PATH)) as db, db:
            db.execute("""INSERT INTO study_recovery
                (id, subject_id, subject, mode, duration, study_date, ended_at, journal)
                VALUES ('rec-bad-1', 'sub-1', 'Programação', 'Livre', 300, '2026-12-22', '2026-12-22T10:00:00+00:00', '{bad json')""")
        self.assertIsNone(recovery.live_allocation("rec-bad-1"))
        reviews = []
        recovered = recovery.recover_interrupted(reviews)
        self.assertEqual(recovered, 1)
        sessions = database.get_sessions()
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["duration"], 300)

    def test_recovery_allocate_handles_microseconds_and_extreme_delta(self):
        state = {"cursor": "2026-12-22T23:59:59.500000+00:00", "days": {}}
        recovery._allocate(state, 10)
        self.assertEqual(sum(v[0] for v in state["days"].values()), 10)
        state2 = {"cursor": "2026-12-22T10:00:00+00:00", "days": {}}
        with self.assertRaises(ValueError):
            recovery._allocate(state2, 10**12)

    def test_timer_backward_clock_never_produces_negative_duration(self):
        ticks = iter([100.0, 95.0, 90.0])
        t = timer.StudyTimer(clock=lambda: next(ticks))
        t.start()
        self.assertEqual(t.elapsed(), 0)
        t.pause()
        self.assertGreaterEqual(t.accumulated, 0)
        self.assertEqual(timer.StudyTimer.format_time(-42), "00:00")

    def test_ad_budget_fails_closed_on_corrupted_row(self):
        db_path = self.root / "ad_budget_corrupt.db"
        with closing(sqlite3.connect(db_path)) as db, db:
            db.execute("CREATE TABLE ad_budget (id INTEGER PRIMARY KEY, day TEXT, total INTEGER, last_ad REAL)")
            db.execute("INSERT INTO ad_budget VALUES (1, '2026-12-22', 'bad_int', 'bad_float')")
        budget = ad_budget.AdBudget(db_path)
        self.assertFalse(budget.available())
        self.assertFalse(budget.reserve())

    async def test_main_shows_safe_notice_on_corrupt_database_without_wiping(self):
        from test_live_restore_0118 import FakeFlet, Page, ROOT
        page = Page()
        page.views = []
        async def splash(): pass
        def fail_init():
            raise sqlite3.DatabaseError("file is not a database")
        def noop(*a, **kw): pass
        namespace = dict(
            ft=FakeFlet(), sys=sys, sqlite3=sqlite3, Path=Path, __file__=str(ROOT / "main.py"),
            tr=lambda s: s, colors=NS(BACKGROUND="cream", PRIMARY="purple"),
            configure_theme=noop, configure_dark_theme=noop,
            splash_view=lambda p: (NS(), splash),
            init_db=fail_init, init_subjects=noop, init_settings=noop, init_wardrobe=noop,
            init_preferences=noop, ensure_history_schema=noop, init_recovery=noop,
            recover_interrupted=lambda r: 0, apply_pending_restore=lambda: None,
            restore_incomplete=lambda: False, i18n=NS(LANGUAGE="pt-BR", saved_language=lambda: "pt-BR"),
            load_dark_mode=lambda: False, AlertService=Mock(), StudyAds=Mock(),
            AmbientSounds=Mock(), read_ambient_preferences=lambda: {},
            secondary_colors=lambda p: NS(SUCCESS="green", PRIMARY="purple"),
        )
        tree = ast.parse((ROOT / "main.py").read_text(encoding="utf8"))
        node = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "main")
        exec(compile(ast.Module(body=[node], type_ignores=[]), "main.py", "exec"), namespace)
        await namespace["main"](page)
        self.assertTrue(page.controls)
        col = page.controls[0].content.content
        texts = " ".join(str(c.value or "") for c in col.controls)
        self.assertIn("preservado", texts.lower())


if __name__ == "__main__":
    unittest.main()
