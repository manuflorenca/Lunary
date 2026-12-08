"""Real SQLite fixtures: reset, erase, failure and explicit confirmation."""
import json
import sqlite3
import unittest
from contextlib import closing
from unittest.mock import patch
import test_backup_0118 as fixtures
from services import backup, database, preferences, recovery, settings, subjects
from services.data_management import manage_data, RESET_SUCCESS, DELETE_SUCCESS, INCOMPLETE


class ManagementTests(unittest.TestCase):
    def setUp(self):
        fixtures.BackupTests.setUp(self)
        preferences.save_preference('focus', 45)
        subjects.save_subject('Matéria personalizada', subjects.PALETTE[0])
        with closing(database.get_connection()) as db, db:
            db.execute("UPDATE luna_wardrobe SET equipped='bow' WHERE id=1")
        self.raw = backup.export_backup()
        backup.RECOVERY.write_bytes(self.raw)

    def test_reset_keeps_profile_history_and_accessory(self):
        before = backup.decode_backup(self.raw)
        self.assertEqual(manage_data('reset', study_active=False), RESET_SUCCESS)
        after = backup.decode_backup(backup.export_backup())
        for key in ('study_sessions', 'subjects', 'luna_wardrobe'):
            self.assertEqual(before[key], after[key])
        self.assertEqual(settings.get_settings(), dict(display_name='Manu', daily_goal_minutes=240, onboarding_completed=1))
        self.assertEqual(after['extras']['photo'], before['extras']['photo'])
        self.assertEqual(after['extras']['language.txt'], 'en\n')
        self.assertEqual(json.loads(after['extras']['luna_mood.json']), {'first_seen':'2025-01-01','gentle':False})
        for key in ('appearance.txt','ambient_sounds.json','study_reminder.txt'):
            self.assertIsNone(after['extras'][key])
        self.assertEqual({r['key']:r['value'] for r in after['app_preferences']}, preferences.DEFAULTS)
        self.assertEqual(backup.RECOVERY.read_bytes(), self.raw)
        self.assertTrue(backup.REMINDER_SYNC.exists())

    def test_delete_only_local_data_and_restart_onboarding(self):
        exported = self.root / 'lunary_backup_exportado.json'
        exported.write_bytes(self.raw)
        (self.root/'.backup-orphan').write_bytes(self.raw)
        self.assertEqual(manage_data('delete', study_active=False, confirmation='APAGAR'), DELETE_SUCCESS)
        after = backup.decode_backup(backup.export_backup())
        self.assertEqual(after['study_sessions'], [])
        self.assertEqual(settings.get_settings(), dict(display_name='', daily_goal_minutes=240, onboarding_completed=0))
        self.assertEqual({r['name'] for r in after['subjects']}, set(subjects.DEFAULTS))
        self.assertEqual(after['luna_wardrobe'][0]['equipped'], 'original')
        self.assertTrue(all(x is None for x in after['extras'].values()))
        self.assertFalse(backup.RECOVERY.exists())
        self.assertFalse((self.root/'.backup-orphan').exists())
        self.assertEqual(exported.read_bytes(), self.raw)
        self.assertTrue(backup.REMINDER_SYNC.exists())
        self.assertIsNone(backup.apply_pending_restore())

    def test_requires_exact_confirmation_and_blocks_invalid_operation(self):
        for value in ('', 'apagar', 'APAGAR AGORA'):
            with self.assertRaises(ValueError):
                manage_data('delete', study_active=False, confirmation=value)
        with self.assertRaises(ValueError):
            manage_data('unknown', study_active=False)
        self.assertEqual(backup.decode_backup(backup.export_backup()), backup.decode_backup(self.raw))
        self.assertEqual(manage_data('delete', study_active=False, confirmation='DELETE'), DELETE_SUCCESS)

    def test_blocks_active_and_durable_study(self):
        for operation in ('reset','delete'):
            with self.assertRaisesRegex(ValueError,'Encerre o estudo'):
                manage_data(operation, study_active=True, confirmation='APAGAR')
        key = recovery.start_checkpoint(self.subject['id'], self.subject['name'], 'Livre')
        recovery.checkpoint(key, 12)
        for operation in ('reset','delete'):
            with self.assertRaisesRegex(ValueError,'Encerre o estudo'):
                manage_data(operation, study_active=False, confirmation='APAGAR')
        self.assertTrue(recovery.finish_checkpoint(key, 12))
        self.assertEqual(database.get_total_duration(), 54)

    def test_pending_backup_blocks_both_operations(self):
        backup.stage_restore(self.raw)
        for operation in ('reset','delete'):
            with self.assertRaisesRegex(ValueError,'pendente'):
                manage_data(operation, study_active=False, confirmation='APAGAR')
        self.assertEqual(backup.PENDING.read_bytes(), self.raw)
        self.assertEqual(backup.decode_backup(backup.export_backup()), backup.decode_backup(self.raw))

    def test_database_failure_rolls_back(self):
        with closing(database.get_connection()) as db, db:
            db.execute("CREATE TRIGGER fail_delete BEFORE UPDATE ON app_settings BEGIN SELECT RAISE(ABORT,'fail'); END")
        with self.assertRaises(sqlite3.Error):
            manage_data('delete', study_active=False, confirmation='APAGAR')
        self.assertEqual(backup.decode_backup(backup.export_backup()), backup.decode_backup(self.raw))
        self.assertEqual(backup.RECOVERY.read_bytes(), self.raw)
        self.assertFalse(backup.restore_incomplete())

    def test_interruption_during_file_cleanup_resumes(self):
        with patch.object(backup, 'atomic_write', side_effect=OSError('simulated failure')):
            self.assertEqual(manage_data('delete', study_active=False, confirmation='APAGAR'), INCOMPLETE)
        self.assertTrue(backup.restore_incomplete())
        self.assertEqual(backup.apply_pending_restore(), DELETE_SUCCESS)
        self.assertFalse(backup.restore_incomplete())
        self.assertFalse(backup.RECOVERY.exists())
        self.assertTrue(backup.REMINDER_SYNC.exists())
        self.assertEqual(database.get_total_duration(), 0)
