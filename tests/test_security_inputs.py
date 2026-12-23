"""Security tests for input validation, type confusion, SVG injection, and i18n DoS."""
import tempfile
import unittest
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from unittest.mock import patch

from services import database, history, i18n, pomodoro, preferences, settings, subjects


class SecurityInputsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_sec_inputs_")
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, "DATA_DIR", root))
        stack.enter_context(patch.object(database, "DB_PATH", root / "lunary.db"))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        preferences.init_preferences()
        history.ensure_history_schema()

    def test_validate_name_rejects_control_chars_and_non_strings(self):
        for bad in (None, 123, ["a"], "Manu\x00Null", "Manu\x1b[31mRed", "Manu\u202eSpoof", "Manu\x07Bell"):
            with self.assertRaises(ValueError, msg=f"Should reject {bad!r}"):
                settings.validate_name(bad)
        self.assertEqual(settings.validate_name("  Manu  Florença ♡ 👩‍💻 "), "Manu Florença ♡ 👩‍💻")
        self.assertEqual(settings.validate_name("   "), "")

    def test_save_subject_rejects_control_chars_and_non_strings(self):
        color = subjects.PALETTE[0]
        for bad in (None, 42, "Math\x00Drop", "Math\x1b[2J", "Math\u202eEvil", "   ", "A" * 41):
            with self.assertRaises(ValueError, msg=f"Should reject subject {bad!r}"):
                subjects.save_subject(bad, color)
        sid = subjects.save_subject("Cálculo I ✨", color)
        self.assertTrue(sid)

    def test_set_subject_active_rejects_invalid_flag(self):
        sid = subjects.list_subjects()[0]["id"]
        with self.assertRaises(ValueError):
            subjects.set_subject_active(sid, 5)
        with self.assertRaises(ValueError):
            subjects.set_subject_active(sid, "yes")

    def test_bool_rejected_where_strict_int_expected(self):
        with self.assertRaises(ValueError):
            preferences.save_preference("focus", True)
        with self.assertRaises(ValueError):
            preferences.save_preference("cycles", False)
        with self.assertRaises(ValueError):
            pomodoro.PomodoroCycle(focus_minutes=True)
        with self.assertRaises(ValueError):
            pomodoro.PomodoroCycle(cycles=True)
        with self.assertRaises(ValueError):
            history.get_history_page(0, page_size=True)
        sid = subjects.list_subjects()[0]["id"]
        today = date.today().strftime("%d/%m/%Y")
        with self.assertRaises(ValueError):
            history.save_history_session(sid, True, today, "00:01")
        with self.assertRaises(ValueError):
            history.save_history_session(sid, 60.5, today, "00:01")

    def test_save_history_session_rejects_non_string_dates_and_extreme_years(self):
        sid = subjects.list_subjects()[0]["id"]
        for d_txt, t_txt in ((None, "10:00"), ("01/01/2026", None), (123, "10:00"), ("01/01/0001", "00:00")):
            with self.assertRaises(ValueError):
                history.save_history_session(sid, 60, d_txt, t_txt)

    def test_i18n_tr_resists_recursion_dos(self):
        prev = i18n.LANGUAGE
        i18n.LANGUAGE = "en"
        try:
            nested = "Faltam " * 1200 + "10m"
            out = i18n.tr(nested)
            self.assertIsInstance(out, str)
            self.assertEqual(i18n.tr("Faltam 10m para sua meta."), "10m left to reach your goal.")
        finally:
            i18n.LANGUAGE = prev

    def test_statistics_donut_chart_sanitizes_svg_color(self):
        from screens import statistics as stats_screen
        control = stats_screen.donut_chart([("Math", 600, '#FFFFFF"/><script>alert(1)</script><circle stroke="')], 600)
        svg = control.content.controls[0].src
        self.assertNotIn("<script>", svg)
        self.assertIn('stroke="#A994BB"', svg)


if __name__ == "__main__":
    unittest.main()
