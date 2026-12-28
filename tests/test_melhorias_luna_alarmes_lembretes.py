"""Testes de regressão para melhorias da Luna, alarmes Android, lembretes inteligentes,
Minha Luna ('Sem acessório') e infraestrutura de build dinâmica."""

import asyncio
import json
import sqlite3
import struct
import sys
import tempfile
import tomllib
from contextlib import closing
from datetime import date, datetime, time, timedelta
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, Mock, patch

import flet as ft
import flet_notifications as ftn
from PIL import Image

from services import backup, database, history, settings, subjects, wardrobe
from services.luna_accessories import WEARABLE_IDS, dressed_src
from services.native_alerts import (
    BACKGROUND_PHASE_ID,
    PHASE_ID,
    REMINDER_BASE,
    REMINDER_SLOTS,
    NativeAlerts,
)
from services.version import APP_VERSION
from tools.check_play_bundle import check_manifest
from tools.prepare_play_build import ROOT, project_version, stage
from tools.profiles import PACKAGE


def _android_page():
    return NS(
        web=False,
        platform=ft.PagePlatform.ANDROID,
        services=[],
        run_task=Mock(),
        show_dialog=Mock(),
        get_device_info=AsyncMock(return_value=NS(version=NS(sdk=35))),
    )


def _mock_client():
    return NS(
        are_notifications_enabled=AsyncMock(return_value=True),
        can_schedule_exact_alarms=AsyncMock(return_value=True),
        request_exact_alarm_permission=AsyncMock(return_value=True),
        request_permissions=AsyncMock(return_value=True),
        create_channel=AsyncMock(),
        get_channels=AsyncMock(return_value=[]),
        schedule=AsyncMock(),
        show=AsyncMock(),
        cancel=AsyncMock(),
        get_pending=AsyncMock(return_value=[]),
        get_active=AsyncMock(return_value=[]),
        open_settings=AsyncMock(),
    )


def _mock_native_alarm(**diag_overrides):
    diag = {
        "supported": True,
        "sdk_int": 35,
        "manufacturer": "Samsung",
        "notifications_enabled": True,
        "exact_alarms_allowed": True,
        "alarm_channel_blocked": False,
        "alarm_volume": 5,
        "alarm_max_volume": 7,
        "ringer_mode": "silent",
        "dnd_mode": "off",
        "dnd_blocks_alarms": False,
        "ignoring_battery_optimizations": True,
        "power_save_mode": False,
        "active_alarm_ringing": False,
        "last_triggered_revision": -1,
    }
    diag.update(diag_overrides)
    return NS(
        schedule_alarm=AsyncMock(return_value={"scheduled": True, "mode": "alarmClock", "exact_allowed": True}),
        ring_now=AsyncMock(return_value={"ringing": True, "supported": True}),
        cancel_alarm=AsyncMock(return_value=True),
        stop_alarm=AsyncMock(return_value=True),
        get_diagnostics=AsyncMock(return_value=diag),
        open_exact_alarm_settings=AsyncMock(return_value=True),
        open_notification_settings=AsyncMock(return_value=True),
        open_battery_settings=AsyncMock(return_value=True),
    )


class NativeAndroidAlarmEngineTests(IsolatedAsyncioTestCase):
    async def test_native_alarm_schedules_pomodoro_and_continuous_without_duplicates(self):
        page = _android_page()
        native = NativeAlerts(page)
        native.client = _mock_client()
        native.native_alarm = _mock_native_alarm()
        deadline = datetime.now().astimezone() + timedelta(minutes=25)

        # Pomodoro focus
        ok = await native.sync_background_phase(deadline, "Foco concluído!", sound=True, rest=False, vibration=True)
        self.assertTrue(ok)
        self.assertTrue(native.phase_armed)
        self.assertTrue(native._native_alarm_armed)
        native.native_alarm.schedule_alarm.assert_awaited_once()
        kwargs = native.native_alarm.schedule_alarm.await_args.kwargs
        self.assertEqual(kwargs["alarm_id"], BACKGROUND_PHASE_ID)
        self.assertEqual(kwargs["sound_res"], "lunary_focus")
        self.assertTrue(kwargs["play_sound"])
        self.assertTrue(kwargs["vibrate"])
        # flet_notifications must NOT schedule a second alarm for the same phase
        native.client.schedule.assert_not_awaited()
        native.client.cancel.assert_any_await(BACKGROUND_PHASE_ID)

        # Transition to Pomodoro break uses lunary_break
        native.native_alarm.schedule_alarm.reset_mock()
        break_deadline = datetime.now().astimezone() + timedelta(minutes=5)
        ok_break = await native.sync_background_phase(break_deadline, "Descanso concluído!", sound=True, rest=True)
        self.assertTrue(ok_break)
        self.assertEqual(native.native_alarm.schedule_alarm.await_args.kwargs["sound_res"], "lunary_break")

        # Pause/Cancel clears both native AlarmManager and flet_notifications
        native.native_alarm.cancel_alarm.reset_mock()
        native.client.cancel.reset_mock()
        await native.sync_background_phase(None)
        native.native_alarm.cancel_alarm.assert_awaited_once_with(BACKGROUND_PHASE_ID)
        native.client.cancel.assert_awaited_once_with(BACKGROUND_PHASE_ID)
        self.assertFalse(native.phase_armed)

    async def test_native_alarm_deduplicates_when_receiver_already_fired(self):
        page = _android_page()
        native = NativeAlerts(page)
        native.client = _mock_client()
        native.native_alarm = _mock_native_alarm(last_triggered_revision=1, active_alarm_ringing=True)
        deadline = datetime.now().astimezone() + timedelta(seconds=10)
        await native.sync_background_phase(deadline, "Contínuo concluído!", sound=True)

        with patch("services.native_alerts.asyncio.sleep", new_callable=AsyncMock):
            owned = await native.complete_phase(native.phase_revision, "Contínuo concluído!", False, True, False)
        self.assertTrue(owned)
        # Already fired natively -> must NEVER ring twice
        native.native_alarm.ring_now.assert_not_awaited()
        native.client.show.assert_not_awaited()

    async def test_native_alarm_foreground_ring_now_and_stop(self):
        page = _android_page()
        native = NativeAlerts(page)
        native.client = _mock_client()
        native.native_alarm = _mock_native_alarm()
        deadline = datetime.now().astimezone() + timedelta(seconds=2)
        await native.sync_background_phase(deadline, "Foco concluído!", sound=True, vibration=True)

        with patch("services.native_alerts.asyncio.sleep", new_callable=AsyncMock):
            owned = await native.complete_phase(native.phase_revision, "Foco concluído!", False, True, True)
        self.assertTrue(owned)
        native.native_alarm.ring_now.assert_awaited_once()
        # Idempotent: second call for same revision does nothing
        owned2 = await native.complete_phase(native.phase_revision, "Foco concluído!", False, True, True)
        self.assertTrue(owned2)
        native.native_alarm.ring_now.assert_awaited_once()

        # Stop alarm stops native MediaPlayer + cancels notification IDs
        await native.dismiss_active_alarm()
        native.native_alarm.stop_alarm.assert_awaited_once()
        native.client.cancel.assert_any_await(BACKGROUND_PHASE_ID)
        native.client.cancel.assert_any_await(PHASE_ID)

    async def test_native_alarm_fallback_when_native_plugin_errors(self):
        page = _android_page()
        native = NativeAlerts(page)
        native.client = _mock_client()
        native.native_alarm = _mock_native_alarm()
        native.native_alarm.schedule_alarm = AsyncMock(side_effect=RuntimeError("bridge error"))
        deadline = datetime.now().astimezone() + timedelta(minutes=10)

        ok = await native.sync_background_phase(deadline, "Foco concluído!", sound=True)
        self.assertTrue(ok)
        self.assertFalse(native._native_alarm_armed)
        native.client.schedule.assert_awaited_once()

    async def test_diagnostics_reports_issues_across_android_apis(self):
        for sdk in (24, 31, 33, 34, 35, 36):
            page = _android_page()
            native = NativeAlerts(page)
            native.client = _mock_client()
            native.native_alarm = _mock_native_alarm(
                sdk_int=sdk,
                notifications_enabled=True,
                exact_alarms_allowed=(sdk < 31),
                alarm_volume=0,
                dnd_blocks_alarms=True,
                ignoring_battery_optimizations=False,
            )
            diag = await native.get_alarm_diagnostics()
            self.assertTrue(diag["native_engine"])
            self.assertEqual(diag["sdk_int"], sdk)
            self.assertEqual(diag["alarm_volume"], 0)
            self.assertTrue(diag["dnd_blocks_alarms"])
            self.assertTrue(any("volume de alarmes" in m.lower() for m in diag["issues"]))
            self.assertTrue(any("não perturbe" in m.lower() for m in diag["issues"]))
            self.assertTrue(any("bateria" in m.lower() for m in diag["issues"]))
            if sdk >= 31:
                self.assertTrue(any("alarmes exatos" in m.lower() for m in diag["issues"]))

    def test_native_extension_files_and_play_policy_compliance(self):
        pkg_root = ROOT / "packages" / "lunary-alarm"
        expected = [
            pkg_root / "pyproject.toml",
            pkg_root / "src/lunary_alarm/__init__.py",
            pkg_root / "src/lunary_alarm/alarm.py",
            pkg_root / "src/flutter/lunary_alarm/pubspec.yaml",
            pkg_root / "src/flutter/lunary_alarm/lib/lunary_alarm.dart",
            pkg_root / "src/flutter/lunary_alarm/lib/src/extension.dart",
            pkg_root / "src/flutter/lunary_alarm/lib/src/lunary_alarm_service.dart",
            pkg_root / "src/flutter/lunary_alarm/android/build.gradle",
            pkg_root / "src/flutter/lunary_alarm/android/src/main/AndroidManifest.xml",
            pkg_root / "src/flutter/lunary_alarm/android/src/main/java/com/manuflorenca/lunary_alarm/LunaryAlarmPlayer.java",
            pkg_root / "src/flutter/lunary_alarm/android/src/main/java/com/manuflorenca/lunary_alarm/LunaryAlarmReceiver.java",
            pkg_root / "src/flutter/lunary_alarm/android/src/main/java/com/manuflorenca/lunary_alarm/LunaryAlarmPlugin.java",
            ROOT / "android-res/raw/keep.xml",
        ]
        for path in expected:
            self.assertTrue(path.is_file(), f"Arquivo nativo ausente: {path}")

        manifest = (pkg_root / "src/flutter/lunary_alarm/android/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
        pyproject_text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for forbidden in ("USE_EXACT_ALARM", "USE_FULL_SCREEN_INTENT", "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", "FOREGROUND_SERVICE"):
            self.assertNotIn(forbidden, manifest)
            self.assertNotIn(forbidden, pyproject_text)

        keep_xml = (ROOT / "android-res/raw/keep.xml").read_text(encoding="utf-8")
        self.assertIn("@raw/lunary_focus", keep_xml)
        self.assertIn("@raw/lunary_break", keep_xml)
        self.assertIn("@drawable/ic_lunary_notification", keep_xml)

        # Verify Python LunaryAlarm service imports cleanly from packages/lunary-alarm/src
        src_dir = str(pkg_root / "src")
        sys.path.insert(0, src_dir)
        try:
            from lunary_alarm import LunaryAlarm
            svc = LunaryAlarm()
            self.assertIsInstance(svc, ft.Service)
        finally:
            sys.path.remove(src_dir)


class SmartStudyRemindersTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.db_path = self.tmp / "lunary.db"
        self.enterContext(patch.object(database, "DATA_DIR", str(self.tmp)))
        self.enterContext(patch.object(database, "DB_PATH", str(self.db_path)))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        settings.save_daily_goal(60)  # 60 min daily goal
        self.subject_name = subjects.DEFAULTS[0]

    async def test_goal_progress_cancels_today_reschedules_when_dropped_and_keeps_phase_alarms(self):
        page = _android_page()
        native = NativeAlerts(page)
        native.client = _mock_client()
        native.native_alarm = _mock_native_alarm()
        clock = time(19, 0)
        today = date.today()
        today_ident = REMINDER_BASE + today.toordinal() % REMINDER_SLOTS
        tomorrow_ident = REMINDER_BASE + (today + timedelta(days=1)).toordinal() % REMINDER_SLOTS

        now_before = datetime.combine(today, time(14, 0))
        now_after = datetime.combine(today, time(20, 30))

        # 1) 0% studied -> today's reminder is planned
        plan0 = native._plan(clock, now_before)
        self.assertIn(today_ident, plan0)
        self.assertIn(tomorrow_ident, plan0)

        # 2) Partial progress (30/60 min via Livre) -> today's reminder stays planned
        database.save_session(self.subject_name, 1800, "Livre")
        plan_partial = native._plan(clock, now_before)
        self.assertIn(today_ident, plan_partial)

        # 3) 100% goal reached (+30 min via Pomodoro = 60 min total) -> cancels TODAY on Android, keeps TOMORROW
        database.save_session(self.subject_name, 1800, "Pomodoro")
        plan_done = native._plan(clock, now_before)
        self.assertNotIn(today_ident, plan_done)
        self.assertIn(tomorrow_ident, plan_done)

        with patch("services.native_alerts.datetime") as fake_dt:
            fake_dt.now.return_value = now_before
            fake_dt.combine.side_effect = datetime.combine
            await native._apply_plan(clock, replace=False)
        native.client.cancel.assert_any_await(today_ident)

        # CRITICAL: Pomodoro/Continuous alarm is NEVER disabled even at 100% daily goal
        deadline = datetime.now().astimezone() + timedelta(minutes=25)
        self.assertTrue(await native.sync_background_phase(deadline, "Foco concluído!", sound=True))
        self.assertTrue(native.phase_armed)

        # 4) Daily goal increased to 120 min (now 50% < 100%) BEFORE 19:00 -> today is rescheduled
        settings.save_daily_goal(120)
        plan_rescheduled = native._plan(clock, now_before)
        self.assertIn(today_ident, plan_rescheduled)
        self.assertEqual(plan_rescheduled[today_ident][0], datetime.combine(today, clock))

        # 5) If it's already 20:30 (past 19:00), dropping below goal NEVER schedules past time today
        plan_past = native._plan(clock, now_after)
        self.assertNotIn(today_ident, plan_past)
        self.assertIn(tomorrow_ident, plan_past)

        # 6) Tomorrow starts fresh (0 studied tomorrow) -> tomorrow's reminder is active normally
        tomorrow_morning = datetime.combine(today + timedelta(days=1), time(9, 0))
        plan_next_day = native._plan(clock, tomorrow_morning)
        self.assertIn(tomorrow_ident, plan_next_day)

    def test_no_daily_goal_preserves_existing_reminder_behavior(self):
        page = _android_page()
        native = NativeAlerts(page)
        today = date.today()
        today_ident = REMINDER_BASE + today.toordinal() % REMINDER_SLOTS
        with patch("services.settings.get_settings", return_value={"daily_goal_minutes": 0}):
            database.save_session(self.subject_name, 7200, "Contínuo")
            plan = native._plan(time(19, 0), datetime.combine(today, time(10, 0)))
        self.assertIn(today_ident, plan)


class WardrobeNoAccessoryTests(TestCase):
    def setUp(self):
        from services import lunar_collection, preferences, recovery
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.db_path = self.tmp / "lunary.db"
        self.enterContext(patch.object(database, "DATA_DIR", str(self.tmp)))
        self.enterContext(patch.object(database, "DB_PATH", str(self.db_path)))
        self.enterContext(patch.object(backup, "FOLDER", self.tmp))
        database.init_db()
        subjects.init_subjects()
        settings.init_settings()
        preferences.init_preferences()
        wardrobe.init_wardrobe()
        with closing(database.get_connection()) as db, db:
            lunar_collection.initialize(db)
        recovery.init_recovery()
        self.subject_name = subjects.DEFAULTS[0]

    def test_collar_removed_and_legacy_original_migrates_safely(self):
        self.assertNotIn("original", [a["id"] for a in wardrobe.ACCESSORIES])
        self.assertEqual(len(wardrobe.ACCESSORIES), 5)

        # Simulate existing user with legacy 'original' in SQLite + unlocked bow
        database.save_session(self.subject_name, 3600, "Livre")
        with closing(database.get_connection()) as db, db:
            db.execute("UPDATE luna_wardrobe SET equipped = 'original' WHERE id = 1")
        wardrobe.init_wardrobe()

        data = wardrobe.get_wardrobe()
        self.assertEqual(data["equipped"], wardrobe.NO_ACCESSORY_ID)
        self.assertEqual(data["equipped_item"]["name"], "Sem acessório")
        self.assertEqual(data["unlocked_count"], 1)  # Only bow unlocked, not a fake collar

        # Equip bow, then remove accessory via 'none' -> unlocked bow & awards stay intact
        wardrobe.equip_accessory("bow")
        self.assertEqual(wardrobe.get_equipped_accessory()["id"], "bow")
        wardrobe.equip_accessory(wardrobe.NO_ACCESSORY_ID)
        self.assertEqual(wardrobe.get_equipped_accessory()["id"], wardrobe.NO_ACCESSORY_ID)
        after = wardrobe.get_wardrobe()
        self.assertEqual(after["equipped"], wardrobe.NO_ACCESSORY_ID)
        self.assertEqual(after["unlocked_count"], 1)
        self.assertTrue(next(i for i in after["items"] if i["id"] == "bow")["unlocked"])
        self.assertEqual(dressed_src("luna/luna_idle.webp", after["equipped_item"]), "luna/luna_idle.webp")

    def test_legacy_backup_with_original_normalizes_to_none(self):
        with closing(database.get_connection()) as db, db:
            db.execute("UPDATE luna_wardrobe SET equipped = 'original' WHERE id = 1")
        raw = backup.export_backup()
        self.assertIn(b'"equipped":"original"', raw)
        decoded = backup.decode_backup(raw)
        self.assertEqual(decoded["luna_wardrobe"][0]["equipped"], wardrobe.NO_ACCESSORY_ID)


class AssetsAndBuildVersionTests(TestCase):
    def test_luna_bravinha_all_variants_have_16_smooth_transparent_frames(self):
        paths = [
            ROOT / "assets/luna/luna_bravinha_animated.webp",
            *(ROOT / f"assets/accessories/{k}/luna_bravinha_animated.webp" for k in sorted(WEARABLE_IDS)),
        ]
        for path in paths:
            self.assertTrue(path.is_file(), path)
            with Image.open(path) as img:
                self.assertEqual(img.size, (313, 313), path)
                self.assertEqual(img.n_frames, 16, path)
                self.assertEqual(img.info.get("loop"), 0, path)
                for idx in range(img.n_frames):
                    img.seek(idx)
                    img.load()
                    self.assertGreater(img.info.get("duration", 0), 0)
                    self.assertIn("A", img.getbands())

    def test_luna_bark_audio_files_valid(self):
        ogg = (ROOT / "assets/sounds/luna.ogg").read_bytes()
        mp3 = (ROOT / "assets/sounds/windows/luna.mp3").read_bytes()
        self.assertTrue(ogg.startswith(b"OggS"))
        rate = struct.unpack_from("<I", ogg, ogg.index(b"\x01vorbis") + 12)[0]
        last = ogg.rindex(b"OggS")
        granule = struct.unpack_from("<Q", ogg, last + 6)[0]
        self.assertGreaterEqual(granule / rate, 15.0)
        self.assertGreater(len(mp3), 10000)

    def test_dynamic_version_check_accepts_0_9_1_and_0_9_2_and_rejects_mismatch(self):
        self.assertEqual(project_version(), APP_VERSION)
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "AndroidManifest.xml"
            for ver in ("0.9.1", "0.9.2", "1.0.0"):
                manifest.write_text(
                    f'<manifest xmlns:a="http://schemas.android.com/apk/res/android" '
                    f'package="{PACKAGE}" a:versionName="{ver}" a:versionCode="4">'
                    f'<application a:allowBackup="false" a:fullBackupContent="false" '
                    f'a:debuggable="false" a:dataExtractionRules="@xml/lunary_data_extraction_rules"/>'
                    f'</manifest>',
                    encoding="utf-8",
                )
                self.assertEqual(check_manifest(manifest, "dev", 4, version=ver), [])
                self.assertTrue(check_manifest(manifest, "dev", 4, version="9.9.9"))
                self.assertTrue(check_manifest(manifest, "dev", 5, version=ver))
