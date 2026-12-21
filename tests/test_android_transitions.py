"""Real Flet option validation, stopping at the native method boundary."""
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, Mock, patch
import struct

import flet as ft
import flet_audio as fta
import flet_notifications as ftn

from screens.home import study_slot
from services import i18n
from services.ambient import AmbientSounds
from services.native_alerts import NativeAlerts, STUDY_NOTIFICATION_ID, BACKGROUND_PHASE_ID
from services.timer import FocusState
from styles.appearance import get_palette

ROOT = Path(__file__).resolve().parents[1]


class AndroidBridgeTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.native = NativeAlerts(NS(web=True, run_task=Mock(), show_dialog=Mock()))
        self.native.supported = True
        self.native.client = ftn.Notifications()
        self.bridge = AsyncMock(return_value=True)
        for stub in (patch.object(ftn.Notifications, "_call", self.bridge),
                     patch.object(ftn.Notifications, "_require_platform")):
            stub.start()
            self.addCleanup(stub.stop)

    async def post(self, **state):
        self.native.request_study_notification(**state)
        fn, *args = self.native.page.run_task.call_args.args
        self.assertTrue(await fn(*args))
        method, data = self.bridge.call_args.args
        self.assertEqual(data["id"], STUDY_NOTIFICATION_ID)
        return method, data

    async def test_pomodoro_two_minutes(self):
        method, data = await self.post(running=True, remaining=120, subject="A", mode="Pomodoro · Foco")
        self.assertEqual(method, "show")
        self.assertIn("Pomodoro · Foco · A", data["body"])
        options = data["options"].android
        self.assertTrue(options.uses_chronometer and options.chronometer_count_down)
        self.assertTrue(options.silent and options.ongoing)
        self.assertAlmostEqual(options.timeout_after, 120000, delta=1000)

    async def test_continuous_counts_up_but_expires_at_deadline(self):
        _, data = await self.post(running=True, mode="Contínuo", elapsed=37, remaining=83)
        options = data["options"].android
        self.assertFalse(options.chronometer_count_down)
        self.assertTrue(options.uses_chronometer)
        self.assertAlmostEqual((datetime.now().astimezone()-options.timestamp).total_seconds(),37,delta=1)
        self.assertAlmostEqual(options.timeout_after, 83000, delta=1000)

    async def test_pause_break_resume_cancel(self):
        for mode, display in (("Pomodoro", "01:23"), ("Contínuo", "00:37")):
            _, data = await self.post(running=False, paused=True, mode=mode, elapsed=37, remaining=83)
            self.assertIn(display, data["title"])
            self.assertFalse(data["options"].android.uses_chronometer)
            self.assertIsNone(data["options"].android.timeout_after)
        _, data = await self.post(running=True, mode="Pomodoro · Descanso curto",
                                  remaining=83, resting=True, subject="A")
        self.assertIn("Descanso curto", data["body"])
        self.assertTrue(data["options"].android.uses_chronometer)
        self.assertEqual((await self.post(running=False))[0], "cancel")

    async def test_scheduled_transition_resources_and_flags(self):
        for rest, resource in [(False, "lunary_focus"), (True, "lunary_break")]:
            when = datetime.now().astimezone() + timedelta(seconds=120)
            self.assertTrue(await self.native.sync_background_phase(
                when, "done", sound=True, rest=rest, vibration=True))
            method, data = self.bridge.call_args.args
            self.assertEqual(method, "schedule")
            self.assertEqual(data["id"], BACKGROUND_PHASE_ID)
            opts = data["options"].android
            self.assertFalse(opts.silent)
            self.assertTrue(opts.channel.play_sound and opts.channel.enable_vibration)
            self.assertEqual(opts.channel.sound, resource)
            self.assertTrue((ROOT / "android-res/raw" / (resource + ".ogg")).is_file())
        self.assertTrue(self.native.options("phase", False, False).android.silent)

    async def test_permission_denied_no_post(self):
        self.bridge.return_value = False
        self.native.request_study_notification(running=True, mode="Pomodoro", remaining=120)
        fn, *args = self.native.page.run_task.call_args.args
        self.assertFalse(await fn(*args))
        self.assertNotIn("show", [c.args[0] for c in self.bridge.call_args_list])


class CardAndRainTests(IsolatedAsyncioTestCase):
    def test_small_card_both_themes_and_languages(self):
        for dark, language in [(True,"en"), (False,"pt-BR")]:
            bind = Mock()
            with patch.object(i18n, "LANGUAGE", language):
                slot = study_slot(None, None, Mock(), get_palette(dark), bind)
                refresh = bind.call_args.args[0]
                for mode, expected in [("Pomodoro","01:23"), ("Contínuo","00:37")]:
                    refresh(FocusState("Matemática aplicada " * 3, mode, "Estudando", 83, 120))
                    card = slot.content
                    controls = card.content.controls
                    self.assertIn(expected, controls[3].value)
                    self.assertAlmostEqual(controls[4].value, 37/120)
                    self.assertIsNone(card.height)
                    refresh(FocusState("A",mode,"Pausado",83,120))
                    self.assertIs(card,slot.content)
                    self.assertIn(i18n.tr("Pausado"),controls[2].value)

    async def test_single_long_native_rain_loop(self):
        page = NS(services=[], platform=ft.PagePlatform.ANDROID)
        mixer = AmbientSounds(page)
        rain = mixer.player
        mixer.select("rain")
        mixer.studying = mixer.preferences["enabled"] = True
        with patch.object(fta.Audio, "update"), patch.object(fta.Audio, "play", AsyncMock()):
            self.assertTrue(await mixer.sync())
        self.assertEqual(rain.release_mode, fta.ReleaseMode.LOOP)
        self.assertEqual(rain.context.focus, fta.AudioFocus.MIX_WITH_OTHERS)
        self.assertEqual(sum(s.src == rain.src for s in page.services), 1)
        data = (ROOT / "assets" / rain.src).read_bytes()
        rate = struct.unpack_from("<I",data,data.index(b"\x01vorbis")+12)[0]
        final = data.rindex(b"OggS")
        self.assertTrue(data[final+5] & 4)
        self.assertGreater(struct.unpack_from("<Q", data, final+6)[0] / rate, 110)


class AndroidVersions(IsolatedAsyncioTestCase):
    def service(self, sdk, enabled=True):
        page = NS(web=True, show_dialog=Mock(), get_device_info=AsyncMock(
            return_value=NS(version=NS(sdk=sdk))))
        n = NativeAlerts(page)
        n.supported = True
        n.client = AsyncMock()
        n.client.are_notifications_enabled.return_value = enabled
        n.client.get_channels.return_value = []
        n.client.can_schedule_exact_alarms.return_value = False
        n.client.request_permissions.return_value = False
        return n

    async def test_notification_permission_and_channels(self):
        for sdk in range(24, 37):
            with self.subTest(sdk=sdk):
                n = self.service(sdk, False)
                self.assertFalse(await n.request())
                self.assertEqual(n.client.request_permissions.await_count, int(sdk >= 33))
                self.assertFalse(await n.sync_background_phase(
                    datetime.now().astimezone() + timedelta(minutes=1), 'Fim'))
                n.client.schedule.assert_not_awaited()
                n.client.are_notifications_enabled.return_value = True
                self.assertEqual(await n.channel_issue(), "")
                self.assertEqual(n.client.get_channels.await_count, int(sdk >= 26))

    async def test_alarm_modes_without_automatic_special_access(self):
        for sdk in range(24, 37):
            for allowed in (True, False):
                with self.subTest(sdk=sdk, allowed=allowed):
                    n = self.service(sdk)
                    n.client.can_schedule_exact_alarms.return_value = allowed
                    self.assertTrue(await n.sync_background_phase(
                        datetime.now().astimezone() + timedelta(minutes=1), 'Fim'))
                    mode = ftn.AndroidScheduleMode
                    expected = (mode.EXACT_ALLOW_WHILE_IDLE if sdk < 31 or allowed
                                else mode.INEXACT_ALLOW_WHILE_IDLE)
                    self.assertEqual(n.client.schedule.call_args.kwargs['schedule_mode'], expected)
                    self.assertEqual(n.client.can_schedule_exact_alarms.await_count, int(sdk >= 31))
                    n.client.request_exact_alarm_permission.assert_not_awaited()
                    await n.exact_available(user_request=True)
                    self.assertEqual(n.client.request_exact_alarm_permission.await_count,
                                     int(sdk >= 31 and not allowed))

    async def test_unknown_sdk_and_revocation(self):
        n = self.service(None)
        n.page.get_device_info.side_effect = RuntimeError('unavailable')
        n.client.can_schedule_exact_alarms.side_effect = [True, False]
        self.assertTrue(await n.exact_available())
        self.assertFalse(await n.exact_available())
        n.client.request_exact_alarm_permission.assert_not_awaited()
