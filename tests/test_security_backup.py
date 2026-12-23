"""Security tests for backup/restore: corruption resilience, symlinks, validation, rollback."""
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from services import (
    backup, database, history, luna_mood, lunar_collection,
    preferences, recovery, settings, subjects, wardrobe,
)


class SecurityBackupTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_sec_backup_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, "DATA_DIR", self.root))
        stack.enter_context(patch.object(database, "DB_PATH", self.root / "lunary.db"))
        stack.enter_context(patch.object(backup, "FOLDER", self.root))
        for key in ("PENDING", "PROCESSING", "RECOVERY", "REMINDER_SYNC"):
            stack.enter_context(patch.object(backup, key, self.root / getattr(backup, key).name))
        stack.enter_context(patch.object(luna_mood, "PREFS", self.root / "luna_mood.json"))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        wardrobe.init_wardrobe()
        preferences.init_preferences()
        history.ensure_history_schema()
        recovery.init_recovery()

    def test_corrupt_local_config_file_does_not_block_export_or_restore(self):
        valid_backup = backup.export_backup()
        luna_mood.PREFS.write_text("{broken json", encoding="utf-8")
        (self.root / "appearance.txt").write_bytes(b"\xff\xfe\x00bad")
        exported = backup.export_backup()
        doc = json.loads(exported)
        self.assertIsNone(doc["extras"]["luna_mood.json"])
        self.assertIsNone(doc["extras"]["appearance.txt"])
        msg = backup.restore_from_interface(valid_backup, study_active=False)
        self.assertEqual(msg, "Backup restaurado com sucesso! ♡")

    def test_symlink_in_data_dir_not_followed_by_export_or_read_limited(self):
        canary_dir = Path(tempfile.mkdtemp(prefix="lunary_canary_"))
        try:
            canary = canary_dir / "external.txt"
            canary.write_text("pt-BR\n", encoding="utf-8")
            link = self.root / "language.txt"
            link.unlink(missing_ok=True)
            try:
                link.symlink_to(canary)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks indisponíveis sem privilégio neste ambiente.")
            exported = backup.export_backup()
            doc = json.loads(exported)
            self.assertIsNone(doc["extras"]["language.txt"])
            with self.assertRaises(ValueError):
                backup.read_limited(link)
        finally:
            link.unlink(missing_ok=True)
            canary.unlink(missing_ok=True)
            canary_dir.rmdir()

    def test_decode_backup_rejects_oversized_subject_and_control_chars(self):
        raw = backup.export_backup()
        doc = json.loads(raw)
        doc["data"]["subjects"][0]["name"] = "A" * 200
        doc["data"]["subjects"][0]["name_key"] = "a" * 200
        with self.assertRaises(ValueError):
            backup.decode_backup(json.dumps(doc).encode("utf-8"))

        doc2 = json.loads(raw)
        doc2["data"]["subjects"][0]["name"] = "Math\x00Evil"
        doc2["data"]["subjects"][0]["name_key"] = "math\x00evil"
        with self.assertRaises(ValueError):
            backup.decode_backup(json.dumps(doc2).encode("utf-8"))

    def test_validate_collection_rejects_bad_types_and_excessive_awards(self):
        with self.assertRaises(ValueError):
            lunar_collection.validate_collection({"awards": {"paw": 12345}, "title": ""})
        with self.assertRaises(ValueError):
            lunar_collection.validate_collection({"awards": {"bad:key": "2026-01-01"}, "title": ""})
        huge_awards = {f"k{i}": "2026-01-05" for i in range(5005)}
        with self.assertRaises(ValueError):
            lunar_collection.validate_collection({"awards": huge_awards, "title": ""})

    def test_failed_restore_preserves_existing_data_intact(self):
        settings.save_name("OriginalUser")
        backup.atomic_write(backup.PENDING, b"{corrupt backup json")
        msg = backup.apply_pending_restore()
        self.assertIn("mantidos", msg)
        self.assertEqual(settings.get_settings()["display_name"], "OriginalUser")
        self.assertFalse(backup.PROCESSING.exists())


if __name__ == "__main__":
    unittest.main()
