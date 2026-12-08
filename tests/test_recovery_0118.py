"""Real SQLite tests in a disposable directory (no Flet required)."""
from contextlib import closing
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# Isolate even the database module's initial directory creation.
_import_dir = tempfile.TemporaryDirectory()
with patch.dict(os.environ, {'FLET_APP_STORAGE_DATA': _import_dir.name}):
    from services import database, recovery, subjects
    from services.history import ensure_history_schema


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db_path = Path(self.folder.name) / 'lunary.db'
        self.path_patch = patch.object(database, 'DB_PATH', self.db_path)
        self.path_patch.start()
        self.addCleanup(self.path_patch.stop)
        database.init_db()
        subjects.init_subjects()
        ensure_history_schema()
        self.subject = subjects.list_subjects()[0]
        self.old = database.save_session(self.subject['name'], 40, 'Manual')
        recovery.init_recovery()

    def start(self, mode='Livre'):
        return recovery.start_checkpoint(self.subject['id'], self.subject['name'], mode)

    def row(self, key):
        return next(r for r in database.get_sessions() if r['id'] == key)

    def test_crash_all_three_modes(self):
        keys = [self.start(mode) for mode in ('Livre','Contínuo','Pomodoro')]
        for key in keys:
            recovery.checkpoint(key, 35)
        self.assertEqual(recovery.recover_interrupted(), 3)
        self.assertEqual(recovery.recover_interrupted(), 0)
        self.assertEqual(database.get_total_duration(), 145)
        for key in keys:
            self.assertEqual(self.row(key)['completed'], 0)
        self.assertEqual(self.row(self.old)['duration'], 40)

    def test_normal_completion_no_duplicate(self):
        key = self.start('Contínuo')
        recovery.checkpoint(key, 55)
        self.assertTrue(recovery.finish_checkpoint(key, 60, True))
        self.assertTrue(recovery.finish_checkpoint(key, 60, True))
        self.assertEqual(recovery.recover_interrupted(), 0)
        self.assertEqual(self.row(key)['duration'], 60)
        self.assertEqual(self.row(key)['completed'], 1)
        self.assertEqual(database.get_total_duration(), 100)

    def test_zero_time_does_not_create_history(self):
        recovery.start_checkpoint(self.subject['id'], self.subject['name'], 'Livre')
        self.assertEqual(recovery.recover_interrupted(), 0)
        self.assertFalse(recovery.finish_checkpoint(self.start(), 0))
        self.assertEqual(len(database.get_sessions()), 1)

    def test_paused_time_and_date_preserved(self):
        key = self.start()
        with patch.object(recovery, '_stamp', return_value=('2026-12-07','2026-12-07T20:00:00+00:00')):
            recovery.checkpoint(key, 17)
        with patch.object(recovery, '_stamp', return_value=('2026-12-08','2026-12-08T20:00:00+00:00')):
            recovery.checkpoint(key, 17)
            recovery.checkpoint(key, 10)
            recovery.recover_interrupted()
        self.assertEqual(self.row(key)['duration'], 17)
        self.assertEqual(self.row(key)['study_date'], '2026-12-07')

    def test_atomic_rollback(self):
        key = self.start()
        recovery.checkpoint(key, 15)
        with closing(database.get_connection()) as db, db:
            db.execute('''CREATE TRIGGER fail_delete BEFORE DELETE ON study_recovery
                       BEGIN SELECT RAISE(ABORT, 'simulated failure'); END''')
        with self.assertRaises(sqlite3.Error):
            recovery.finish_checkpoint(key, 20)
        self.assertEqual(len(database.get_sessions()), 1)
        with closing(database.get_connection()) as db, db:
            db.execute('DROP TRIGGER fail_delete')
        self.assertEqual(recovery.recover_interrupted(), 1)
        self.assertEqual(self.row(key)['duration'], 15)

    def test_abrupt_process_exit(self):
        code = '''import os
from services.recovery import start_checkpoint, checkpoint
key=start_checkpoint(%r,%r,'Pomodoro')
checkpoint(key,42)
os._exit(9)
''' % (self.subject['id'], self.subject['name'])
        env = dict(os.environ, FLET_APP_STORAGE_DATA=self.folder.name)
        proc = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env)
        self.assertEqual(proc.returncode, 9)
        self.assertEqual(recovery.recover_interrupted(), 1)
        self.assertEqual(database.get_total_duration(), 82)

    def test_renamed_subject(self):
        key = self.start()
        recovery.checkpoint(key, 10)
        with closing(database.get_connection()) as db, db:
            db.execute('UPDATE subjects SET name=?,name_key=? WHERE id=?',
                       ('Nova matéria','nova matéria',self.subject['id']))
        recovery.recover_interrupted()
        self.assertEqual(self.row(key)['subject'], 'Nova matéria')

    def test_previous_pomodoro_phase_preserved(self):
        first = self.start('Pomodoro')
        recovery.finish_checkpoint(first, 60, True)
        second = self.start('Pomodoro')
        recovery.checkpoint(second, 12)
        recovery.recover_interrupted()
        self.assertEqual(self.row(first)['completed'], 1)
        self.assertEqual(self.row(second)['completed'], 0)
        self.assertEqual(database.get_total_duration(), 112)


if __name__ == '__main__':
    unittest.main()
