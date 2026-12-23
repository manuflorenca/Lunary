"""Concurrency, race-condition, and infinite-loop protection tests."""
import asyncio
import tempfile
import threading
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from services import ambient, database, history, preferences, recovery, settings, subjects, wardrobe


class SecurityConcurrencyTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_sec_conc_")
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, "DATA_DIR", root))
        stack.enter_context(patch.object(database, "DB_PATH", root / "lunary.db"))
        stack.enter_context(patch.object(ambient, "PATH", root / "ambient_sounds.json"))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        wardrobe.init_wardrobe()
        preferences.init_preferences()
        history.ensure_history_schema()
        recovery.init_recovery()

    def test_concurrent_checkpoints_and_commits_no_corruption_or_duplicates(self):
        sub_id = subjects.list_subjects()[0]["id"]
        errors = []
        ids = []
        lock = threading.Lock()

        def worker(i):
            try:
                key = recovery.start_checkpoint(sub_id, "Programação", "Livre", phase="free")
                for sec in (5, 10, 15):
                    recovery.checkpoint(key, sec)
                recovery.finish_checkpoint(key, 20, False)
                recovery.finish_checkpoint(key, 20, False)
                with lock:
                    ids.append(key)
            except Exception as exc:
                with lock:
                    errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        sessions = database.get_sessions()
        self.assertEqual(len(sessions), 6)
        self.assertEqual(len({s["id"] for s in sessions}), 6)

    async def test_ambient_sync_terminates_on_nan_volume_and_missing_selection(self):
        class FakeAudio:
            def __init__(self, **kw):
                self.volume = 0
                self.src = None
            def update(self): pass
            async def play(self): pass
            async def pause(self): pass
            async def resume(self): pass
            async def release(self): pass

        with patch.object(ambient.fta, "Audio", FakeAudio):
            page = NS(platform=None, web=True, services=[], run_task=lambda fn, *a: None)
            amb = ambient.AmbientSounds(page)
            amb.preferences["tracks"]["rain"]["volume"] = float("nan")
            amb.preview = True
            await asyncio.wait_for(amb.sync(), timeout=1.5)
            for t in amb.preferences["tracks"].values():
                t["enabled"] = False
            self.assertEqual(amb.selected, "rain")
            amb.set_enabled(1)
            self.assertIs(amb.preferences["enabled"], True)


if __name__ == "__main__":
    unittest.main()
