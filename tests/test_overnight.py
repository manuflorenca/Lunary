"""Real SQLite, simulated clocks and the actual startup review control."""
import asyncio
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from services import database, history, recovery, statistics, subjects
from services.timer import StudyTimer


class Overnight(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.now = datetime.now().replace(hour=23, minute=0, second=0, microsecond=0).astimezone() - timedelta(days=1)
        self.boot = 1000
        for stub in (patch.object(database, 'DB_PATH', Path(tmp.name)/'lunary.db'),
                     patch.object(recovery, '_boot', lambda: self.boot),
                     patch.object(recovery, '_stamp', lambda: (
                         self.now.date().isoformat(), self.now.astimezone(timezone.utc).isoformat())),
                     patch.object(recovery, '_local', lambda stamp: self.now.isoformat())):
            stub.start()
            self.addCleanup(stub.stop)
        database.init_db()
        subjects.init_subjects()
        history.ensure_history_schema()
        recovery.init_recovery()
        self.subject = subjects.list_subjects()[0]

    def start(self, mode='Livre', limit=None):
        return recovery.start_checkpoint(self.subject['id'], self.subject['name'], mode,
            phase='free' if mode == 'Livre' else 'focus', limit=limit,
            number=2 if mode == 'Pomodoro' else None)

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)
        self.boot += seconds

    def review(self):
        items = []
        recovery.recover_interrupted(items)
        return items

    def test_free_8_12_24_hours_no_ticks(self):
        for hours in (8, 12, 24):
            key = self.start()
            timer = StudyTimer(lambda: self.boot)
            timer.start()
            self.advance(hours * 3600)
            recovery.finish_checkpoint(key, timer.elapsed())
            recovery.finish_checkpoint(key, timer.elapsed())
        self.assertEqual(database.get_total_duration(), 44*3600)
        self.assertFalse(self.review())

    def test_overnight_death_frozen_offer_and_partial_confirmation(self):
        key = self.start()
        self.advance(5)
        recovery.checkpoint(key, 5)
        self.advance(11*3600 + 14*60 - 5)
        item, = self.review()
        self.assertEqual(item['safe'] + item['extra'], 40440)
        self.advance(86400)
        self.assertEqual(self.review(), [item])
        self.assertEqual(database.get_total_duration(), 0)
        with self.assertRaises(ValueError):
            recovery.confirm_review(key, item['extra'] + 1)
        recovery.confirm_review(key, 8*3600 - 5)
        recovery.confirm_review(key, 8*3600 - 5)
        rows = history.get_history_sessions()
        self.assertEqual([r['duration'] for r in rows], [25200, 3600])
        self.assertEqual(rows[1]['id'], key)
        self.assertEqual(database.get_today_duration(), 25200)
        self.assertEqual(statistics.get_statistics('Dia')['total'], 25200)
        self.assertFalse(self.review())

    def test_paused_process_death(self):
        key = self.start()
        self.advance(15)
        recovery.checkpoint(key, 15)
        recovery.checkpoint(key, 15, running=False)
        self.advance(43200)
        self.assertFalse(self.review())
        self.assertEqual(database.get_total_duration(), 15)

    def test_pause_crosses_midnight_home_matches_history(self):
        key = self.start()
        self.advance(20)
        recovery.checkpoint(key, 20, running=False)
        self.advance(7200)
        recovery.checkpoint(key, 20, running=True)
        allocation = recovery.live_allocation(key)
        for elapsed in (21, 22, 120):
            self.assertEqual(recovery.live_seconds(allocation, elapsed, self.now.date().isoformat()), elapsed-20)
        recovery.finish_checkpoint(key, 120)
        self.assertEqual(database.get_today_duration(), 100)
        self.assertEqual(database.get_total_duration(), 120)

    def test_clock_edit_reboot_and_zone(self):
        key = self.start()
        self.advance(60)
        recovery.checkpoint(key, 60)
        self.now += timedelta(days=1)
        item, = self.review()
        self.assertTrue(item['changed'])
        self.assertEqual(item['extra'], 0)
        recovery.confirm_review(key, 0)
        key = self.start()
        self.advance(45)
        self.now = self.now.astimezone(timezone(timedelta(hours=-8)))
        item, = self.review()
        self.assertEqual(item['extra'], 45)
        recovery.confirm_review(key, 45)
        key = self.start()
        self.boot = 1
        self.assertTrue(self.review()[0]['changed'])
        recovery.confirm_review(key, 0)
        self.assertEqual(database.get_total_duration(), 105)

    def test_limits_and_pomodoro_completion_once(self):
        for mode in ('Contínuo', 'Pomodoro'):
            key = self.start(mode, 120)
            self.advance(43200)
            item, = self.review()
            self.assertEqual(item['extra'], 120)
            if mode == 'Pomodoro':
                self.assertEqual(item['number'], 2)
            recovery.confirm_review(key, 120)
        key = self.start('Pomodoro', 120)
        recovery.checkpoint(key, 99999)
        self.assertFalse(self.review())
        self.assertEqual(database.get_total_duration(), 360)
        self.assertEqual(sum(r['completed'] for r in database.get_sessions()), 3)

    def test_sql_failure_keeps_review_atomic(self):
        key = self.start()
        self.advance(28800)
        item, = self.review()
        with closing(database.get_connection()) as db, db:
            db.execute("""CREATE TRIGGER fail BEFORE DELETE ON study_recovery
                          BEGIN SELECT RAISE(ABORT, 'disk'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            recovery.confirm_review(key, 28800)
        self.assertEqual(database.get_total_duration(), 0)
        self.assertEqual(self.review(), [item])

    def test_migrate_existing_journal_without_changing_history(self):
        database.save_session(self.subject['name'], 42, 'Manual')
        old = database.get_sessions()[0]
        with closing(database.get_connection()) as db, db:
            db.execute('DROP TABLE study_recovery')
            db.execute('CREATE TABLE study_recovery(id TEXT PRIMARY KEY, subject_id, subject, mode, duration, study_date, ended_at)')
            db.execute('INSERT INTO study_recovery VALUES (?,?,?,?,?,?,?)',
                       ('legacy', self.subject['id'], self.subject['name'], 'Livre', 19, *recovery._stamp()))
        recovery.init_recovery()
        recovery.init_recovery()
        item, = self.review()
        self.assertTrue(item['legacy'])
        recovery.confirm_review('legacy', 0)
        self.assertIn(old, database.get_sessions())
        self.assertEqual(database.get_total_duration(), 61)

    async def test_dialog_requires_explicit_confirmation(self):
        from main import review_interruption
        self.start()
        self.advance(120)
        item, = self.review()
        page = SimpleNamespace(show_dialog=Mock(), pop_dialog=Mock(), update=Mock())
        task = asyncio.create_task(review_interruption(page, item))
        await asyncio.sleep(0)
        if task.done():
            await task
        dialog = page.show_dialog.call_args.args[0]
        self.assertEqual((dialog.hours_field.value, dialog.minutes_field.value, dialog.seconds_field.value), ('00', '00', '00'))
        dialog.hours_field.value = '01'
        await dialog.actions[-1].on_click(None)
        self.assertEqual(self.review(), [item])
        dialog.hours_field.value = '00'
        dialog.minutes_field.value = '01'
        await dialog.actions[-1].on_click(None)
        await task
        self.assertEqual(database.get_total_duration(), 60)

    def test_abrupt_exit_with_running_journal(self):
        code = '''
import os
from services.recovery import start_checkpoint, checkpoint
key = start_checkpoint(%r, %r, 'Livre', phase='free')
checkpoint(key, 61)
os._exit(9)
''' % (self.subject['id'], self.subject['name'])
        process = subprocess.run([sys.executable, '-c', code],
            cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ, FLET_APP_STORAGE_DATA=str(database.DB_PATH.parent)))
        self.assertEqual(process.returncode, 9)
        item, = self.review()
        self.assertEqual(item['safe'], 61)
        recovery.confirm_review(item['id'], 0)
        self.assertEqual(database.get_total_duration(), 61)

    def test_midnight_focus_has_one_completed_phase(self):
        key = self.start('Pomodoro', 4500)
        self.advance(4500)
        recovery.finish_checkpoint(key, 4500, True)
        recovery.finish_checkpoint(key, 4500, True)
        rows = history.get_history_sessions()
        self.assertEqual([r['duration'] for r in rows], [900, 3600])
        self.assertEqual([r['completed'] for r in rows], [1, 0])
        self.assertEqual(rows[1]['id'], key)
