"""Deterministic regression cases discovered via Hypothesis fuzzing and boundary probing."""
import unittest

from services import backup, clock_input, native_alerts, universe


class FuzzRegressionsTests(unittest.TestCase):
    def test_universe_valid_key_fuzz_inputs_never_raise(self):
        for sample in (
            "", ":", "::", "a:b", "a:b:c:d", "week:not-a-date:seconds",
            "month:2026-02-02:seconds", "unknown:2026-01-05:seconds",
            None, 123, ["week:2026-01-05:seconds"], "week:2026-01-05:invalid",
        ):
            self.assertFalse(universe.valid_key(sample), f"Expected False for {sample!r}")
        self.assertTrue(universe.valid_key("paw"))
        self.assertTrue(universe.valid_key("item_bow"))
        self.assertTrue(universe.valid_key("week:2026-01-05:seconds"))
        self.assertTrue(universe.valid_key("month:2026-01-01:days"))

    def test_native_clock_non_string_and_boundary_inputs(self):
        for bad in (None, 1900, "", "25:00", "12:60", "ab:cd", "12345", "19:00:00"):
            with self.assertRaises(ValueError):
                native_alerts.NativeAlerts._clock(bad)
        self.assertEqual(native_alerts.NativeAlerts._clock("1900").strftime("%H:%M"), "19:00")
        self.assertEqual(native_alerts.NativeAlerts._clock("07:30").strftime("%H:%M"), "07:30")

    def test_clock_input_fuzz_bounds(self):
        for sample in ("", None, "99999999", "abc:def", "1:23", "0:00", "23:59:59", "\x001234"):
            out = clock_input.format_clock_input(sample)
            self.assertIsInstance(out, str)
            self.assertLessEqual(len(out), 5)

    def test_decode_backup_malformed_fuzz_payloads(self):
        for payload in (
            b"", b"null", b"[]", b"{}", b"\x80\x81\x82",
            b'{"format":"lunary-backup","version":2,"data":null}',
            b'{"format":"lunary-backup","version":true,"data":{}}',
            b"[" * 1500 + b"]" * 1500,
        ):
            with self.assertRaises(ValueError):
                backup.decode_backup(payload)


if __name__ == "__main__":
    unittest.main()
