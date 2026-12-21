"""Backup round trips against real disposable SQLite databases."""
import base64
from contextlib import closing, ExitStack
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

from services import database, backup, recovery, settings, subjects, preferences, wardrobe
from services.history import ensure_history_schema


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, 'DB_PATH', self.root / 'lunary.db'))
        stack.enter_context(patch.object(backup, 'FOLDER', self.root))
        for key in ('PENDING', 'PROCESSING', 'RECOVERY', 'REMINDER_SYNC'):
            stack.enter_context(patch.object(backup, key, self.root / getattr(backup, key).name))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        preferences.init_preferences()
        wardrobe.init_wardrobe()
        ensure_history_schema()
        recovery.init_recovery()
        self.subject = subjects.list_subjects()[0]
        database.save_session(self.subject['name'], 42, 'Manual')
        settings.complete_onboarding('Manu', 120)
        stream = io.BytesIO()
        Image.new('RGB', (512, 512), 'purple').save(stream, format='JPEG')
        self.photo = stream.getvalue()
        self.values = {'language.txt': 'en\n', 'appearance.txt': 'dark',
                       'study_reminder.txt': '19:15',
                       'luna_mood.json': json.dumps({'first_seen':'2025-01-01','gentle':True}),
                       'ambient_sounds.json': json.dumps({'enabled': True,'tracks': {k: {'enabled':k=='rain','volume':34} for k in ('rain','night','luna')}})}
        with closing(database.get_connection()) as db, db:
            backup.ensure_extra_schema(db)
            db.execute('INSERT INTO profile_photo VALUES (1, ?)', (self.photo,))
        for name, value in self.values.items():
            (self.root / name).write_text(value, encoding='utf-8')

    def export(self):
        return backup.export_backup()

    def restore(self, raw):
        backup.stage_restore(raw)
        return backup.apply_pending_restore()

    def test_roundtrip_all_data_and_safety_copy(self):
        raw = self.export()
        original = backup.decode_backup(raw)
        settings.save_name('Outro')
        database.save_session(self.subject['name'], 10, 'Manual')
        (self.root/'language.txt').write_text('pt-BR')
        (self.root/'study_reminder.txt').unlink()
        with closing(database.get_connection()) as db, db:
            db.execute('DELETE FROM profile_photo')
        before = backup.decode_backup(self.export())
        self.assertIn('sucesso', self.restore(raw))
        self.assertEqual(backup.decode_backup(self.export()), original)
        self.assertEqual(backup.decode_backup(backup.RECOVERY.read_bytes()), before)
        self.assertTrue(backup.REMINDER_SYNC.exists())
        self.assertIsNone(backup.apply_pending_restore())

    def test_old_backup_preserves_extras(self):
        doc = json.loads(self.export())
        extras = doc.pop('extras')
        doc['version'] = 1
        doc['data']['app_settings'][0]['display_name'] = 'Antigo'
        self.assertIn('sucesso', self.restore(json.dumps(doc).encode()))
        result = backup.decode_backup(self.export())
        self.assertEqual(result['extras'], extras)
        self.assertEqual(settings.get_settings()['display_name'], 'Antigo')

    def test_empty_extras_clear_destination(self):
        doc = json.loads(self.export())
        doc['extras'] = dict.fromkeys(doc['extras'])
        self.assertIn('sucesso', self.restore(json.dumps(doc).encode()))
        self.assertEqual(backup.decode_backup(self.export())['extras'], doc['extras'])
        self.assertTrue(backup.REMINDER_SYNC.exists())

    def test_invalid_data_rejected_without_changes(self):
        raw = self.export()
        for name, value in [('photo','not a photo'), ('language.txt','xx'),
                            ('study_reminder.txt','25:00'), ('appearance.txt','unexpected'),
                            ('ambient_sounds.json','{}'), ('luna_mood.json','[]'), ('../bad','evil')]:
            with self.subTest(name=name):
                doc = json.loads(raw)
                doc['extras'][name] = value
                with self.assertRaises(ValueError):
                    backup.stage_restore(json.dumps(doc).encode())
                self.assertFalse(backup.PENDING.exists())
        self.assertEqual(backup.decode_backup(self.export()), backup.decode_backup(raw))

    def test_running_checkpoint_included_without_mutation(self):
        key = recovery.start_checkpoint(self.subject['id'], self.subject['name'], 'Livre')
        recovery.checkpoint(key, 17)
        data = backup.decode_backup(self.export())
        self.assertEqual(sum(r['duration'] for r in data['study_sessions']), 59)
        self.assertEqual(database.get_total_duration(), 42)
        self.assertEqual(next(r for r in data['study_sessions'] if r['id']==key)['completed'], 0)
        self.assertTrue(recovery.finish_checkpoint(key, 20))
        self.assertEqual(database.get_total_duration(), 62)

    def test_backup_uses_same_overnight_ids_as_history(self):
        with patch.object(recovery, "_local", return_value="2026-01-01T23:00:00+00:00"):
            key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        recovery.checkpoint(key, 28800)
        def rows():
            return {(r["id"], r["study_date"], r["duration"])
                    for r in backup.decode_backup(self.export())["study_sessions"]}
        before = rows()
        self.assertIn((key, "2026-01-01", 3600), before)
        recovery.finish_checkpoint(key, 28800)
        self.assertEqual(before, rows())

    def test_sql_failure_rolls_back(self):
        raw = self.export()
        settings.save_name('Atual')
        before = backup.decode_backup(self.export())
        with closing(database.get_connection()) as db, db:
            db.execute("CREATE TRIGGER fail_restore BEFORE INSERT ON app_settings BEGIN SELECT RAISE(ABORT,'failure'); END")
        self.assertIn('mantidos', self.restore(raw))
        self.assertEqual(backup.decode_backup(self.export()), before)
        self.assertFalse(backup.restore_incomplete())

    def test_file_failure_resumes_without_overwriting_safety_copy(self):
        raw = self.export()
        settings.save_name('Atual')
        before = backup.decode_backup(self.export())
        original = backup.atomic_write
        def fail(path, data):
            if path.name == 'appearance.txt':
                raise OSError('simulated file failure')
            return original(path, data)
        backup.stage_restore(raw)
        with patch.object(backup, 'atomic_write', side_effect=fail):
            self.assertIn('incompleta', backup.apply_pending_restore())
        self.assertTrue(backup.restore_incomplete())
        self.assertIn('sucesso', backup.apply_pending_restore())
        self.assertFalse(backup.restore_incomplete())
        self.assertEqual(backup.decode_backup(self.export()), backup.decode_backup(raw))
        self.assertEqual(backup.decode_backup(backup.RECOVERY.read_bytes()), before)

    def test_cancel_restore(self):
        raw = self.export()
        backup.stage_restore(raw)
        backup.cancel_restore()
        self.assertIsNone(backup.apply_pending_restore())
        self.assertFalse(backup.RECOVERY.exists())

    def test_interface_restores_before_restart(self):
        raw = self.export()
        settings.save_name('Atual')
        database.save_session(self.subject['name'], 10, 'Manual')
        self.assertIn('sucesso', backup.restore_from_interface(raw, study_active=False))
        self.assertEqual(backup.decode_backup(self.export()), backup.decode_backup(raw))
        self.assertTrue(backup.RECOVERY.exists())
        self.assertFalse(backup.PENDING.exists())
        self.assertIsNone(backup.apply_pending_restore())

    def test_interface_blocks_active_or_durable_study(self):
        raw = self.export()
        with self.assertRaisesRegex(ValueError, 'Encerre o estudo'):
            backup.restore_from_interface(raw, study_active=True)
        key = recovery.start_checkpoint(self.subject['id'], self.subject['name'], 'Livre')
        with self.assertRaisesRegex(ValueError, 'Encerre o estudo'):
            backup.restore_from_interface(raw, study_active=False)
        self.assertFalse(backup.PENDING.exists())
        self.assertFalse(backup.RECOVERY.exists())
        recovery.finish_checkpoint(key, 10)
        self.assertEqual(database.get_total_duration(), 52)

    def test_interface_does_not_override_pending_restore(self):
        raw = self.export()
        backup.stage_restore(raw)
        settings.save_name('Atual')
        with self.assertRaisesRegex(ValueError, 'pendente'):
            backup.restore_from_interface(self.export(), study_active=False)
        self.assertEqual(backup.PENDING.read_bytes(), raw)
        self.assertEqual(settings.get_settings()['display_name'], 'Atual')

    def test_older_missing_continuous(self):
        doc = json.loads(self.export())
        doc.pop('extras')
        doc['version'] = 1
        doc['data']['app_preferences'] = [r for r in doc['data']['app_preferences'] if r['key']!='continuous']
        self.assertIn('sucesso', self.restore(json.dumps(doc).encode()))
        self.assertEqual(next(r['value'] for r in backup.decode_backup(self.export())['app_preferences'] if r['key']=='continuous'), 60)

if __name__ == '__main__':
    unittest.main()
