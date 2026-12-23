"""Regression tests for Android alarm reliability, silent mode audio routing, and Luna notification icon."""
import asyncio
import io
import json
import tempfile
import tomllib
import unittest
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

import flet as ft
import flet_audio as fta
import flet_notifications as ftn
from PIL import Image

from screens.focus import completion_sound
from services import alerts as alerts_mod
from services.ambient import AmbientSounds
from services.native_alerts import (
    ALARM_TIMEOUT_MS,
    BACKGROUND_PHASE_ID,
    NOTIFICATION_ACCENT_COLOR,
    NOTIFICATION_ICON,
    PHASE_CHANNEL_VERSION,
    PHASE_ID,
    STOP_ALARM_ACTION_ID,
    STUDY_NOTIFICATION_ID,
    NativeAlerts,
)
from tools import check_play_bundle, prepare_play_build

ROOT = Path(__file__).resolve().parents[1]


class NotificationIconAssetTests(unittest.TestCase):
    def test_luna_notification_icons_all_densities_monochrome_transparent(self):
        expected_sizes = {
            "drawable-mdpi": 24,
            "drawable-hdpi": 36,
            "drawable-xhdpi": 48,
            "drawable-xxhdpi": 72,
            "drawable-xxxhdpi": 96,
        }
        for folder, size in expected_sizes.items():
            path = ROOT / "android-res" / folder / f"{NOTIFICATION_ICON}.png"
            self.assertTrue(path.is_file(), f"Missing {path}")
            with Image.open(path) as img:
                self.assertEqual(img.mode, "RGBA")
                self.assertEqual(img.size, (size, size))
                pixels = list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
                transparent = sum(1 for _, _, _, a in pixels if a == 0)
                opaque = sum(1 for _, _, _, a in pixels if a > 0)
                # Must have both silhouette and transparent background (never an opaque block)
                self.assertGreater(transparent, size * size * 0.20)
                self.assertGreater(opaque, size * size * 0.15)
                # Every visible pixel must be pure white (#FFFFFF) for Android tinting
                for r, g, b, a in pixels:
                    if a > 0:
                        self.assertEqual((r, g, b), (255, 255, 255))

    def test_pyproject_permissions_play_compliant(self):
        cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        perms = cfg["tool"]["flet"]["android"]["permission"]
        self.assertTrue(perms.get("android.permission.SCHEDULE_EXACT_ALARM"))
        self.assertTrue(perms.get("android.permission.VIBRATE"))
        # Restricted Play Store permissions must not be added
        self.assertNotIn("android.permission.USE_EXACT_ALARM", perms)
        self.assertNotIn("android.permission.USE_FULL_SCREEN_INTENT", perms)


class CompletionSoundModeTests(unittest.TestCase):
    def test_pomodoro_and_continuous_sound_free_silent(self):
        self.assertTrue(completion_sound("Pomodoro", natural=True))
        self.assertTrue(completion_sound("Contínuo", natural=True))
        self.assertFalse(completion_sound("Livre", natural=True))
        self.assertFalse(completion_sound("Pomodoro", natural=False))
        self.assertFalse(completion_sound("Contínuo", natural=False))


class AndroidAlarmHotfixTests(unittest.IsolatedAsyncioTestCase):
    def make_native(self, *, exact=True, notif_enabled=True, sdk=34):
        page = NS(
            web=False,
            platform=ft.PagePlatform.ANDROID,
            services=[],
            run_task=Mock(),
            show_dialog=Mock(),
            get_device_info=AsyncMock(return_value=NS(version=NS(sdk=sdk))),
        )
        native = NativeAlerts(page)
        native.client = AsyncMock()
        native.client.are_notifications_enabled.return_value = notif_enabled
        native.client.can_schedule_exact_alarms.return_value = exact
        native.client.request_permissions.return_value = notif_enabled
        native.client.request_exact_alarm_permission.return_value = False
        native.client.get_channels.return_value = []
        native.client.get_pending.return_value = []
        native.client.get_active.return_value = []
        return native

    def test_default_icon_configured_on_client_init(self):
        page = NS(web=False, platform=ft.PagePlatform.ANDROID, services=[], run_task=Mock(), show_dialog=Mock())
        native = NativeAlerts(page)
        self.assertEqual(native.client.android_default_icon, NOTIFICATION_ICON)
        self.assertNotEqual(native.client.android_default_icon, "flet_notifications_icon")

    def test_alarm_channel_uses_usage_alarm_category_insistent_and_luna_icon(self):
        native = self.make_native()
        for kind, res in (("phase", "lunary_focus"), ("break", "lunary_break")):
            opts = native.options(kind, sound=True, vibration=True).android
            self.assertEqual(opts.icon, NOTIFICATION_ICON)
            self.assertEqual(opts.color, NOTIFICATION_ACCENT_COLOR)
            self.assertEqual(opts.category, ftn.AndroidCategory.ALARM)
            self.assertEqual(opts.priority, ftn.AndroidPriority.HIGH)
            self.assertEqual(opts.visibility, ftn.AndroidVisibility.PUBLIC)
            self.assertEqual(opts.additional_flags, ftn.AndroidFlag.INSISTENT)
            self.assertEqual(opts.timeout_after, ALARM_TIMEOUT_MS)
            ch = opts.channel
            self.assertIn(PHASE_CHANNEL_VERSION, ch.id)
            self.assertEqual(ch.sound, res)
            self.assertEqual(ch.audio_attributes_usage, ftn.AndroidAudioAttributesUsage.ALARM)
            self.assertTrue(ch.play_sound and ch.enable_vibration)
            self.assertIsNotNone(ch.vibration_pattern)

        # Reminders and tests also use Luna's icon, without INSISTENT alarm flag
        for kind in ("reminder", "test"):
            opts = native.options(kind, sound=True, vibration=False).android
            self.assertEqual(opts.icon, NOTIFICATION_ICON)
            self.assertIsNone(opts.additional_flags)
            self.assertEqual(opts.channel.audio_attributes_usage, ftn.AndroidAudioAttributesUsage.NOTIFICATION)

    async def test_alarm_clock_fallback_chain_and_silent_mode_schedule(self):
        native = self.make_native(exact=True)
        deadline = datetime.now().astimezone() + timedelta(minutes=5)

        # Audible alarm prefers ALARM_CLOCK to bypass Doze throttling
        self.assertTrue(await native.sync_background_phase(deadline, "Foco concluído!", sound=True, vibration=True))
        call = native.client.schedule.call_args
        self.assertEqual(call.kwargs["schedule_mode"], ftn.AndroidScheduleMode.ALARM_CLOCK)
        self.assertEqual(call.kwargs["payload"], "phase:1")
        self.assertEqual(len(call.kwargs["actions"]), 1)
        self.assertEqual(call.kwargs["actions"][0].id, STOP_ALARM_ACTION_ID)

        # If ALARM_CLOCK raises, falls back to EXACT_ALLOW_WHILE_IDLE
        async def fail_alarm_clock(*args, **kwargs):
            if kwargs.get("schedule_mode") == ftn.AndroidScheduleMode.ALARM_CLOCK:
                raise RuntimeError("alarmClock restricted")

        native.client.schedule.side_effect = fail_alarm_clock
        self.assertTrue(await native.sync_background_phase(
            deadline + timedelta(seconds=10), "Foco concluído!", sound=True))
        self.assertEqual(native.client.schedule.call_args.kwargs["schedule_mode"],
                         ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE)

        # Silent visual-only transition uses EXACT_ALLOW_WHILE_IDLE (not ALARM_CLOCK)
        native.client.schedule.side_effect = None
        self.assertTrue(await native.sync_background_phase(
            deadline + timedelta(seconds=20), "Foco concluído!", sound=False))
        self.assertEqual(native.client.schedule.call_args.kwargs["schedule_mode"],
                         ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE)

    async def test_contextual_exact_alarm_prompt_shown_only_once(self):
        native = self.make_native(exact=False)
        deadline = datetime.now().astimezone() + timedelta(minutes=5)
        self.assertTrue(await native.sync_background_phase(deadline, "Fim", sound=True))
        self.assertEqual(native.client.schedule.call_args.kwargs["schedule_mode"],
                         ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE)
        self.assertEqual(native.page.show_dialog.call_count, 1)
        # Second scheduling when still denied must NOT nag again
        self.assertTrue(await native.sync_background_phase(
            deadline + timedelta(minutes=1), "Fim 2", sound=True))
        self.assertEqual(native.page.show_dialog.call_count, 1)

    async def test_complete_phase_ignores_stale_payload_and_alerts_freshly(self):
        native = self.make_native(exact=True)
        deadline = datetime.now().astimezone() + timedelta(seconds=2)
        await native.sync_background_phase(deadline, "Etapa 1", sound=True)
        # Simulate stale active notification from previous revision (phase:1) while completing revision 2
        native._phase_revision = 2
        native.client.get_active.return_value = [NS(id=BACKGROUND_PHASE_ID, payload="phase:1")]
        owned = await native.complete_phase(2, "Descanso concluído!", True, True, True)
        self.assertTrue(owned)
        # Must cancel stale ID and post fresh notification WITHOUT only_alert_once=True
        native.client.cancel.assert_any_await(BACKGROUND_PHASE_ID)
        show_call = native.client.show.call_args
        self.assertEqual(show_call.args[0], BACKGROUND_PHASE_ID)
        self.assertEqual(show_call.kwargs["payload"], "phase:2")
        self.assertIsNone(show_call.kwargs["options"].android.only_alert_once)
        # Idempotency: calling complete_phase again for revision 2 does NOT repost
        count_before = native.client.show.await_count
        self.assertTrue(await native.complete_phase(2, "Descanso concluído!", True, True, True))
        self.assertEqual(native.client.show.await_count, count_before)

    async def test_stop_alarm_action_cancels_notification_and_stops_local_sound(self):
        native = self.make_native()
        stop_cb = Mock()
        native.on_stop_alarm = stop_cb
        await native._action(NS(id=BACKGROUND_PHASE_ID, action_id=STOP_ALARM_ACTION_ID))
        native.client.cancel.assert_any_await(BACKGROUND_PHASE_ID)
        native.client.cancel.assert_any_await(PHASE_ID)
        stop_cb.assert_called_once()

    async def test_alert_service_context_decoupled_sound_and_ambient_coordination(self):
        page = NS(
            web=False,
            platform=ft.PagePlatform.ANDROID,
            services=[],
            run_task=Mock(),
            show_dialog=Mock(),
        )
        svc = alerts_mod.AlertService(page)
        # AudioContext must NOT silence fallback alarm in Android silent mode
        self.assertFalse(svc.audio.context.respect_silence)
        self.assertEqual(svc.audio.context.focus, fta.AudioFocus.MIX_WITH_OTHERS)

        # Ambient coordination: pauses preview during alarm and resumes after stop
        ambient = AmbientSounds(page)
        ambient.preview = True
        ambient.state = "playing"
        svc.set_ambient(ambient)
        ambient.pause_for_alarm()
        self.assertEqual(ambient.target(), "paused")
        ambient.resume_after_alarm()
        self.assertEqual(ambient.target(), "playing")

        # Decoupled sound: visual_alerts=0 + sound=1 still calls native.complete_phase
        svc.native.complete_phase = AsyncMock(return_value=True)
        with patch.object(alerts_mod, "get_preferences",
                          return_value={"sound": 1, "vibration": 0, "visual_alerts": 0}):
            errors = await svc.notify("Foco contínuo concluído!", rest=False,
                                      sound_epoch=svc.sound_epoch, allow_sound=True, revision=5)
        self.assertEqual(errors, [])
        svc.native.complete_phase.assert_awaited_once_with(
            5, "Foco contínuo concluído!", False, True, False)
        page.show_dialog.assert_not_called()

        # When Android notifications are denied, falls back to play_sound
        svc.native.complete_phase = AsyncMock(return_value=False)
        svc.play_sound = AsyncMock(return_value=True)
        with patch.object(alerts_mod, "get_preferences",
                          return_value={"sound": 1, "vibration": 0, "visual_alerts": 0}):
            await svc.notify("Foco contínuo concluído!", rest=False,
                             sound_epoch=svc.sound_epoch, allow_sound=True, revision=6)
        svc.play_sound.assert_awaited_once()


class PackagingNotificationIconTests(unittest.TestCase):
    def test_prepare_and_check_bundle_verify_notification_icon(self):
        with tempfile.TemporaryDirectory(prefix="lunary_icon_pkg_") as tmp:
            stage_dir = Path(tmp) / "staged"
            prepare_play_build.stage(ROOT, stage_dir, profile="dev")
            for rel in prepare_play_build.ANDROID_ICONS:
                self.assertTrue((stage_dir / rel).is_file(), f"Not staged: {rel}")

            # Verify check_play_bundle detects missing notification icon and accepts present icon
            empty_zip = io.BytesIO()
            with zipfile.ZipFile(empty_zip, "w"):
                pass
            apk_missing = Path(tmp) / "missing_icon.apk"
            with zipfile.ZipFile(apk_missing, "w") as zf:
                for src in prepare_play_build.ANDROID_SOUNDS:
                    zf.writestr(src.replace("android-res/", "res/"), (ROOT / src).read_bytes())
                zf.writestr("assets/app.zip", empty_zip.getvalue())
            errs = check_play_bundle.check(apk_missing, profile="dev")
            self.assertTrue(any("ic_lunary_notification" in e for e in errs))

            apk_with_icon = Path(tmp) / "with_icon.apk"
            with zipfile.ZipFile(apk_with_icon, "w") as zf:
                for src in prepare_play_build.ANDROID_SOUNDS:
                    zf.writestr(src.replace("android-res/", "res/"), (ROOT / src).read_bytes())
                zf.writestr(
                    "res/drawable-xxxhdpi/ic_lunary_notification.png",
                    (ROOT / "android-res/drawable-xxxhdpi/ic_lunary_notification.png").read_bytes(),
                )
                zf.writestr("assets/app.zip", empty_zip.getvalue())
            errs_ok = check_play_bundle.check(apk_with_icon, profile="dev")
            self.assertFalse(any("ic_lunary_notification" in e for e in errs_ok))


if __name__ == "__main__":
    unittest.main()
