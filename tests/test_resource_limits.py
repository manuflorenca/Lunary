"""Resource-limit and local-DoS protection tests."""
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from services import ambient, backup, i18n, luna_mood, native_alerts
from styles import appearance


class ResourceLimitsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_sec_limits_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(appearance, "APPEARANCE_PATH", self.root / "appearance.txt"))
        stack.enter_context(patch.object(native_alerts, "REMINDER_FILE", self.root / "study_reminder.txt"))
        stack.enter_context(patch.object(i18n, "LANGUAGE_FILE", self.root / "language.txt"))
        stack.enter_context(patch.object(luna_mood, "PREFS", self.root / "luna_mood.json"))
        stack.enter_context(patch.object(ambient, "PATH", self.root / "ambient_sounds.json"))

    def test_oversized_config_files_ignored_safely(self):
        huge = b"a" * (128 * 1024)
        appearance.APPEARANCE_PATH.write_bytes(huge)
        self.assertFalse(appearance.load_dark_mode())

        i18n.LANGUAGE_FILE.write_bytes(huge)
        self.assertEqual(i18n.saved_language(), "pt-BR")

        luna_mood.PREFS.write_bytes(huge)
        self.assertFalse(luna_mood.read_preferences()["gentle"])

        ambient.PATH.write_bytes(huge)
        self.assertFalse(ambient.read_preferences()["enabled"])

        native_alerts.REMINDER_FILE.write_bytes(huge)
        na = native_alerts.NativeAlerts(NS(web=True, platform=None, services=[]))
        self.assertEqual(na.saved_time(), "")

    def test_backup_over_20mb_rejected_without_parsing(self):
        oversized = self.root / "huge.json"
        oversized.write_bytes(b"{" + b" " * (backup.MAX_BYTES + 10) + b"}")
        with self.assertRaises(ValueError):
            backup.read_limited(oversized)

    def test_i18n_tr_long_input_fast_without_redos(self):
        prev = i18n.LANGUAGE
        i18n.LANGUAGE = "en"
        try:
            payload = "Faltam " + ("a para " * 2000) + "x."
            t0 = time.perf_counter()
            out = i18n.tr(payload)
            elapsed = time.perf_counter() - t0
            self.assertEqual(out, payload)
            self.assertLess(elapsed, 0.2)
        finally:
            i18n.LANGUAGE = prev


if __name__ == "__main__":
    unittest.main()
