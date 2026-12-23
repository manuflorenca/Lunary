"""Multi-timezone regression tests for history, editing, statistics, calendar, and recovery."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack, closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from services import ad_budget, backup, database, history, luna_mood, preferences, recovery, settings, statistics, subjects, wardrobe

ROOT = Path(__file__).resolve().parents[1]


class TimezoneRegressionTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lunary_tz_reg_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(database, "DATA_DIR", self.root))
        stack.enter_context(patch.object(database, "DB_PATH", self.root / "lunary.db"))
        database.init_db()
        subjects.init_subjects()
        history.ensure_history_schema()
        recovery.init_recovery()
        self.subject = subjects.list_subjects()[0]

    def test_zero_epoch_null_and_invalid_timestamps(self):
        epoch_utc = "1970-01-01T00:00:00+00:00"
        end_epoch = history.session_end({"ended_at": epoch_utc, "created_at": epoch_utc})
        self.assertIsNotNone(end_epoch.tzinfo)
        self.assertEqual(end_epoch.astimezone(timezone.utc), datetime(1970, 1, 1, 0, 0, tzinfo=timezone.utc))
        self.assertEqual(history._timestamp_key(epoch_utc), 0)

        with closing(database.get_connection()) as db:
            null_row = db.execute("SELECT NULL AS ended_at, NULL AS created_at").fetchone()
        for sample in (
            null_row,
            {},
            {"ended_at": None, "created_at": None},
            {"ended_at": "", "created_at": ""},
            {"ended_at": "invalid-date", "created_at": "not-a-timestamp"},
            {"ended_at": 0, "created_at": 0},
        ):
            fallback = history.session_end(sample)
            self.assertIsNotNone(fallback.tzinfo)
            self.assertEqual(
                (fallback.year, fallback.month, fallback.day, fallback.hour, fallback.minute, fallback.second),
                (1970, 1, 1, 0, 0, 0),
            )
            self.assertEqual(fallback.strftime("%d/%m/%Y %H:%M"), "01/01/1970 00:00")

        self.assertEqual(history._timestamp_key(None), 0)
        self.assertEqual(history._timestamp_key(""), 0)
        self.assertEqual(history._timestamp_key("not-a-date"), 0)

        # Windows raises OSError in mktime for dates around 1970; fallback keeps local wall time
        class WindowsEpochDatetime(datetime):
            def astimezone(self, tz=None):
                if tz is None:
                    raise OSError(22, "Invalid argument")
                return super().astimezone(tz)

        naive_local = history._to_local(WindowsEpochDatetime(1970, 1, 1))
        self.assertIsNotNone(naive_local.tzinfo)
        self.assertEqual((naive_local.year, naive_local.month, naive_local.day, naive_local.hour), (1970, 1, 1, 0))
        aware_local = history._to_local(WindowsEpochDatetime(1970, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(aware_local.astimezone(timezone.utc), datetime(1970, 1, 1, tzinfo=timezone.utc))

        budget = ad_budget.AdBudget(self.root / "ads_zero.db")
        self.assertIsInstance(budget.available(0), bool)

    def test_local_vs_utc_offset_day_boundary_and_editing(self):
        # Local 23:30 on a past date is next day in UTC for negative offsets; local 00:30 is previous day in UTC for positive offsets.
        past = date.today() - timedelta(days=2)
        past_br = past.strftime("%d/%m/%Y")
        sid_late = history.save_history_session(self.subject["id"], 900, past_br, "23:30")
        sid_early = history.save_history_session(self.subject["id"], 600, past_br, "00:30")

        rows = {r["id"]: r for r in history.get_history_sessions(past, past)}
        self.assertEqual(rows[sid_late]["study_date"], past.isoformat())
        self.assertEqual(rows[sid_early]["study_date"], past.isoformat())
        self.assertEqual(history.session_end(rows[sid_late]).strftime("%H:%M"), "23:30")
        self.assertEqual(history.session_end(rows[sid_early]).strftime("%H:%M"), "00:30")

        # Preserve exact seconds when editing with unchanged local minute
        with closing(database.get_connection()) as db, db:
            exact_local = datetime(past.year, past.month, past.day, 23, 30, 42, tzinfo=history._local_tz())
            exact_utc = exact_local.astimezone(timezone.utc).isoformat()
            db.execute("UPDATE study_sessions SET ended_at=? WHERE id=?", (exact_utc, sid_late))
        history.save_history_session(self.subject["id"], 1200, past_br, "23:30", session_id=sid_late)
        updated = {r["id"]: r for r in history.get_history_sessions(past, past)}[sid_late]
        self.assertEqual(updated["duration"], 1200)
        self.assertEqual(updated["ended_at"], exact_utc)
        self.assertEqual(history.session_end(updated).second, 42)

        # Invalid dates before 1970 or malformed strings are rejected
        for bad_date, bad_time in (("31/12/1969", "23:59"), ("31/02/2026", "12:00"), ("bad", "12:00"), (past_br, "25:00")):
            with self.assertRaises(ValueError):
                history.save_history_session(self.subject["id"], 60, bad_date, bad_time)

        # Boundary 01/01/1970 00:00 works in every timezone (including positive UTC offsets on Windows)
        sid_1970 = history.save_history_session(self.subject["id"], 60, "01/01/1970", "00:00")
        row_1970 = {r["id"]: r for r in history.get_history_sessions(date(1970, 1, 1), date(1970, 1, 1))}[sid_1970]
        self.assertEqual(row_1970["study_date"], "1970-01-01")
        self.assertEqual(history.session_end(row_1970).strftime("%d/%m/%Y %H:%M"), "01/01/1970 00:00")

    def test_midnight_month_and_year_rollover_recovery_stats_and_calendar(self):
        tz_br = timezone(timedelta(hours=-3))
        tz_jp = timezone(timedelta(hours=9))
        transitions = [
            # Year rollover in UTC-3: 2025-12-31 23:45 -> 2026-01-01 00:15 (900s + 900s)
            (datetime(2025, 12, 31, 23, 45, 0, tzinfo=tz_br), 1800,
             {"2025-12-31": 900, "2026-01-01": 900}),
            # Non-leap month rollover in UTC+9: 2026-02-28 23:50 -> 2026-03-01 00:10 (600s + 600s)
            (datetime(2026, 2, 28, 23, 50, 0, tzinfo=tz_jp), 1200,
             {"2026-02-28": 600, "2026-03-01": 600}),
            # Leap-year February rollover in UTC-3: 2024-02-28 23:55 -> 2024-02-29 00:05 (300s + 300s)
            (datetime(2024, 2, 28, 23, 55, 0, tzinfo=tz_br), 600,
             {"2024-02-28": 300, "2024-02-29": 300}),
        ]

        for start_dt, total_sec, expected_days in transitions:
            clock = [start_dt, 1000.0]

            def fake_stamp():
                return clock[0].date().isoformat(), clock[0].astimezone(timezone.utc).isoformat()

            with patch.object(recovery, "_boot", lambda: clock[1]), \
                 patch.object(recovery, "_stamp", fake_stamp), \
                 patch.object(recovery, "_local", lambda _s: clock[0].isoformat()):
                key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
                clock[0] = clock[0] + timedelta(seconds=total_sec)
                clock[1] += total_sec
                recovery.finish_checkpoint(key, total_sec)

        totals = database.get_daily_totals()
        for day_iso, expected_sec in (
            ("2025-12-31", 900),
            ("2026-01-01", 900),
            ("2026-02-28", 600),
            ("2026-03-01", 600),
            ("2024-02-28", 300),
            ("2024-02-29", 300),
        ):
            self.assertEqual(totals.get(day_iso), expected_sec, f"Mismatch on {day_iso}")

        # Verify monthly calendar cells reflect exact local study_date across month/year boundaries
        dec_2025 = {d: v for week in statistics.month_activity(date(2025, 12, 1), date(2026, 6, 1)) for d, v in week if d}
        jan_2026 = {d: v for week in statistics.month_activity(date(2026, 1, 1), date(2026, 6, 1)) for d, v in week if d}
        feb_2024 = {d: v for week in statistics.month_activity(date(2024, 2, 1), date(2026, 6, 1)) for d, v in week if d}
        self.assertEqual(dec_2025[date(2025, 12, 31)], 900)
        self.assertEqual(jan_2026[date(2026, 1, 1)], 900)
        self.assertEqual(feb_2024[date(2024, 2, 28)], 300)
        self.assertEqual(feb_2024[date(2024, 2, 29)], 300)

    def test_interrupted_overnight_recovery_and_daily_statistics(self):
        # Simulate an interrupted session crossing local midnight into today
        local_tz = history._local_tz()
        today = date.today()
        yesterday = today - timedelta(days=1)
        start_local = datetime(yesterday.year, yesterday.month, yesterday.day, 23, 40, 0, tzinfo=local_tz)
        clock = [start_local, 5000.0]

        def fake_stamp():
            return clock[0].date().isoformat(), clock[0].astimezone(timezone.utc).isoformat()

        with patch.object(recovery, "_boot", lambda: clock[1]), \
             patch.object(recovery, "_stamp", fake_stamp), \
             patch.object(recovery, "_local", lambda _s: clock[0].isoformat()):
            key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
            clock[0] = clock[0] + timedelta(seconds=600)
            clock[1] += 600
            recovery.checkpoint(key, 600)
            # Process interrupted for 1800s (crosses midnight: 600s left in yesterday + 1200s in today)
            clock[0] = clock[0] + timedelta(seconds=1800)
            clock[1] += 1800
            reviews = []
            recovery.recover_interrupted(reviews)
            self.assertEqual(len(reviews), 1)
            self.assertEqual(reviews[0]["safe"], 600)
            self.assertEqual(reviews[0]["extra"], 1800)
            recovery.confirm_review(key, 1800)

        self.assertEqual(database.get_today_duration(), 1200)
        self.assertEqual(statistics.get_statistics("Dia")["total"], 1200)
        totals = database.get_daily_totals()
        self.assertEqual(totals[yesterday.isoformat()], 1200)
        self.assertEqual(totals[today.isoformat()], 1200)

    def test_non_integer_offsets_and_legacy_naive_ordering(self):
        instant = datetime(2025, 6, 15, 12, 0, tzinfo=timezone.utc)
        utc_stamp = instant.isoformat()
        for offset in (timedelta(hours=5, minutes=30), timedelta(hours=5, minutes=45),
                       timedelta(hours=-3, minutes=-30), timedelta(hours=12, minutes=45)):
            alt = instant.astimezone(timezone(offset)).isoformat()
            self.assertEqual(history._timestamp_key(alt), history._timestamp_key(utc_stamp))
            self.assertEqual(history.session_end({"ended_at": alt}), history.session_end({"ended_at": utc_stamp}))

        # Stamps with offsets are shown in the device zone, using the offset valid on that date (DST-aware)
        end = history.session_end({"ended_at": "2025-06-15T18:15:00+05:45"})
        expected_utc = datetime(2025, 6, 15, 12, 30, tzinfo=timezone.utc)
        self.assertEqual(end.astimezone(timezone.utc), expected_utc)
        self.assertEqual(end.utcoffset(), expected_utc.astimezone().utcoffset())

        # Legacy naive stamps are interpreted as local wall-clock time
        legacy = history.session_end({"ended_at": "2025-06-15T08:00:00"})
        self.assertEqual((legacy.year, legacy.month, legacy.day, legacy.hour, legacy.minute), (2025, 6, 15, 8, 0))
        self.assertEqual(legacy.utcoffset(), datetime(2025, 6, 15, 8, 0).astimezone().utcoffset())

        # Ordering mixes legacy naive, fractional-offset and UTC stamps by real instant
        local_aware = datetime(2025, 6, 15, 8, 0).astimezone()
        earlier = (local_aware - timedelta(minutes=1)).astimezone(timezone(timedelta(hours=5, minutes=45))).isoformat()
        later = (local_aware + timedelta(minutes=1)).astimezone(timezone.utc).isoformat()
        ordered = sorted([later, "2025-06-15T08:00:00", earlier], key=history._timestamp_key)
        self.assertEqual(ordered, [earlier, "2025-06-15T08:00:00", later])

    def test_backup_roundtrip_preserves_offset_timestamps(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(backup, "FOLDER", self.root))
            for key in ("PENDING", "PROCESSING", "RECOVERY", "REMINDER_SYNC"):
                stack.enter_context(patch.object(backup, key, self.root / getattr(backup, key).name))
            stack.enter_context(patch.object(luna_mood, "PREFS", self.root / "luna_mood.json"))
            settings.init_settings()
            wardrobe.init_wardrobe()
            preferences.init_preferences()
            past = date.today() - timedelta(days=3)
            sid = history.save_history_session(self.subject["id"], 900, past.strftime("%d/%m/%Y"), "21:15")
            local_end = datetime(past.year, past.month, past.day, 21, 15).astimezone()
            stamp = local_end.astimezone(timezone(timedelta(hours=5, minutes=45))).isoformat()
            with closing(database.get_connection()) as db, db:
                db.execute("UPDATE study_sessions SET ended_at=? WHERE id=?", (stamp, sid))
            raw = backup.export_backup()
            data = backup.decode_backup(raw if isinstance(raw, bytes) else raw.encode("utf-8"))
        row = next(r for r in data["study_sessions"] if r["id"] == sid)
        self.assertEqual(row["ended_at"], stamp)
        self.assertEqual(row["study_date"], past.isoformat())
        self.assertEqual(history.session_end(row).strftime("%d/%m/%Y %H:%M"), local_end.strftime("%d/%m/%Y %H:%M"))

    @unittest.skipUnless(hasattr(time, "tzset"), "TZ por processo exige time.tzset (POSIX)")
    def test_dst_and_fractional_zones_in_isolated_processes(self):
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo("America/New_York")
        except Exception:
            self.skipTest("Base de fusos (tzdata) indisponível")
        cases = [
            ["epoch", "01/01/1970", "00:00"],
            ["winter", "15/01/2025", "12:00"],
            ["summer", "15/07/2025", "12:00"],
            ["after_us_spring", "09/03/2025", "12:00"],
            ["after_eu_spring", "30/03/2025", "12:00"],
            ["after_eu_autumn", "26/10/2025", "12:00"],
            ["after_us_autumn", "02/11/2025", "12:00"],
            ["year_end", "31/12/2024", "23:59"],
            ["year_start", "01/01/2025", "00:01"],
        ]
        script = r"""
import json, shutil, sys, tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch
from services import database, history, subjects
root = Path(tempfile.mkdtemp(prefix="lunary_tz_proc_"))
try:
    with patch.object(database, "DATA_DIR", root), patch.object(database, "DB_PATH", root / "lunary.db"):
        database.init_db(); subjects.init_subjects(); history.ensure_history_schema()
        sid = subjects.list_subjects()[0]["id"]
        out = {}
        for label, d, t in json.loads(sys.argv[1]):
            key = history.save_history_session(sid, 60, d, t)
            rows = {r["id"]: r for r in history.get_history_sessions(date(1970, 1, 1), date(2025, 12, 31))}
            row = rows[key]
            end = history.session_end(row)
            out[label] = [row["study_date"], end.strftime("%d/%m/%Y %H:%M"), end.utcoffset().total_seconds(), row["ended_at"]]
        fallback = history.session_end({})
        out["fallback"] = [fallback.strftime("%d/%m/%Y %H:%M"), fallback.tzinfo is not None]
    print(json.dumps(out))
finally:
    shutil.rmtree(root, ignore_errors=True)
"""
        zones = ["UTC", "America/Sao_Paulo", "America/New_York", "Europe/Lisbon", "Asia/Tokyo",
                 "Asia/Kolkata", "Asia/Kathmandu", "Australia/Lord_Howe"]
        for zone in zones:
            with self.subTest(zone=zone):
                try:
                    tz = ZoneInfo(zone)
                except Exception:
                    continue
                env = dict(os.environ, TZ=zone, PYTHONPATH=str(ROOT))
                proc = subprocess.run([sys.executable, "-c", script, json.dumps(cases)], cwd=ROOT, env=env,
                                      capture_output=True, text=True, timeout=120)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout.strip().splitlines()[-1])
                self.assertEqual(out["fallback"], ["01/01/1970 00:00", True])
                for label, d, t in cases:
                    naive = datetime.strptime(f"{d} {t}", "%d/%m/%Y %H:%M")
                    study_date, shown, offset, stored = out[label]
                    self.assertEqual(study_date, naive.date().isoformat(), label)
                    self.assertEqual(shown, f"{d} {t}", label)
                    self.assertEqual(offset, tz.utcoffset(naive).total_seconds(), label)
                    self.assertEqual(datetime.fromisoformat(stored), naive.replace(tzinfo=tz), label)


if __name__ == "__main__":
    unittest.main()
