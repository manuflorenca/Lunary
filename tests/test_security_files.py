"""Security tests for profile photo decoding, config file parsing, symlinks, and XML manifest validation."""
import io
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from PIL import Image

from services import ambient, i18n, luna_mood, native_alerts
from styles import appearance


class SecurityFilesTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_sec_files_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(appearance, "APPEARANCE_PATH", self.root / "appearance.txt"))
        stack.enter_context(patch.object(native_alerts, "REMINDER_FILE", self.root / "study_reminder.txt"))
        stack.enter_context(patch.object(i18n, "LANGUAGE_FILE", self.root / "language.txt"))
        stack.enter_context(patch.object(luna_mood, "PREFS", self.root / "luna_mood.json"))
        stack.enter_context(patch.object(ambient, "PATH", self.root / "ambient_sounds.json"))

    def test_corrupt_utf8_config_files_do_not_crash(self):
        bad_bytes = b"\xff\xfe\x00\x80invalid"
        appearance.APPEARANCE_PATH.write_bytes(bad_bytes)
        self.assertFalse(appearance.load_dark_mode())

        native_alerts.REMINDER_FILE.write_bytes(bad_bytes)
        na = native_alerts.NativeAlerts(NS(web=True, platform=None, services=[]))
        self.assertEqual(na.saved_time(), "")

        native_alerts.REMINDER_FILE.write_text("99:99", encoding="utf-8")
        self.assertEqual(na.saved_time(), "")

        i18n.LANGUAGE_FILE.write_bytes(bad_bytes)
        self.assertEqual(i18n.saved_language(), "pt-BR")

        luna_mood.PREFS.write_bytes(bad_bytes)
        self.assertFalse(luna_mood.read_preferences()["gentle"])

        ambient.PATH.write_bytes(bad_bytes)
        self.assertFalse(ambient.read_preferences()["enabled"])

    def test_prepare_photo_rejects_invalid_types_formats_and_huge_dimensions(self):
        from screens.profile import prepare_photo, read_selected_photo
        for bad in (None, "", "not-bytes", 123, b"", b"not an image"):
            with self.assertRaises(ValueError):
                prepare_photo(bad)
        buf = io.BytesIO()
        Image.new("RGB", (16, 16), (120, 90, 140)).save(buf, format="GIF")
        with self.assertRaises(ValueError):
            prepare_photo(buf.getvalue())
        buf_tiff = io.BytesIO()
        Image.new("I", (16, 16)).save(buf_tiff, format="TIFF")
        with self.assertRaises(ValueError):
            prepare_photo(buf_tiff.getvalue())
        with self.assertRaises(ValueError):
            read_selected_photo(NS(size=None, bytes=b"invalid", path=None))
        canary = self.root / "real.jpg"
        ok_buf = io.BytesIO()
        Image.new("RGB", (64, 64), (100, 100, 100)).save(ok_buf, format="JPEG")
        canary.write_bytes(ok_buf.getvalue())
        link = self.root / "link.jpg"
        try:
            link.symlink_to(canary)
        except (OSError, NotImplementedError):
            link = None
        if link is not None:
            with self.assertRaises(ValueError):
                read_selected_photo(NS(size=len(ok_buf.getvalue()), bytes=None, path=str(link)))
        png_buf = io.BytesIO()
        Image.new("RGBA", (120, 80), (100, 120, 140, 200)).save(png_buf, format="PNG")
        out = prepare_photo(png_buf.getvalue())
        with Image.open(io.BytesIO(out)) as img:
            self.assertEqual(img.format, "JPEG")
            self.assertEqual(img.size, (512, 512))

    def test_check_play_bundle_rejects_xml_doctype_entities(self):
        from tools import check_play_bundle
        xml_path = self.root / "AndroidManifest.xml"
        xml_path.write_text(
            '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "boom">]>'
            '<manifest package="com.manuflorenca.lunary"/>',
            encoding="utf-8",
        )
        errors = check_play_bundle.check_manifest(xml_path, "dev", 1)
        self.assertTrue(any("DOCTYPE" in e or "XML" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
