import asyncio
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

import flet as ft
import flet_audio as fta
from services import ambient, backup
from services.alerts import AlertService
from services.sound_catalog import SOUNDS, LEGACY_TRACKS
from tools.prepare_play_build import stage, ROOT, ANDROID_SOUNDS


class SoundsTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(ambient, 'PATH', self.folder / 'ambient_sounds.json'))
        self.page = NS(services=[], web=False, platform=ft.PagePlatform.ANDROID, run_task=Mock())
        with patch.object(fta, 'Audio', side_effect=lambda **kw: NS(
                **kw, update=Mock(), play=AsyncMock(), pause=AsyncMock(),
                resume=AsyncMock(), release=AsyncMock(), get_current_position=AsyncMock(return_value=None))):
            self.m = ambient.AmbientSounds(self.page)
        self.audio = self.m.player

    async def start(self):
        self.m.set_enabled(True)
        self.m.set_studying(True)
        self.assertTrue(await self.m.sync())

    async def test_preview_no_autoplay_and_reopen(self):
        self.m.set_enabled(True)
        self.m.save()
        self.assertTrue(await self.m.sync())
        self.assertIsNone(self.audio.src)
        self.assertFalse(self.audio.autoplay)
        self.audio.play.assert_not_called()
        self.m.toggle('sea')
        await self.m.sync()
        self.m.toggle('sea')
        await self.m.sync()
        self.audio.pause.assert_awaited_once()
        self.m.toggle('sea')
        await self.m.sync()
        self.audio.resume.assert_awaited_once()
        self.m.set_enabled(False)
        await self.m.sync()
        self.audio.release.assert_awaited_once()
        self.assertIsNone(self.m.loaded)

    async def test_windows_uses_mp3_and_confirms_position(self):
        self.page.platform = ft.PagePlatform.WINDOWS
        self.m.windows = True
        self.audio.get_current_position = AsyncMock(side_effect=[
            None, None, None, None, None, None, None, None, None,
            ft.Duration(milliseconds=120), ft.Duration(milliseconds=270)])
        await self.start()
        self.assertEqual(self.audio.src, 'sounds/windows/rain.mp3')
        self.audio.play.assert_not_awaited()
        self.audio.resume.assert_awaited_once()
        self.assertEqual(self.m.state, 'playing')
        self.assertFalse(self.m.position_unconfirmed)
        self.assertGreater(self.audio.volume, 0)

    async def test_windows_stalled_position_does_not_silence_playback(self):
        self.page.platform = ft.PagePlatform.WINDOWS
        self.m.windows = True
        self.audio.get_current_position = AsyncMock(return_value=ft.Duration())
        self.m.set_enabled(True)
        self.m.set_studying(True)
        with patch('services.ambient.asyncio.sleep', new_callable=AsyncMock):
            self.assertTrue(await self.m.sync())
        self.assertEqual(self.m.state, 'playing')
        self.assertGreater(self.audio.volume, 0)
        self.assertTrue(self.m.position_unconfirmed)
        self.audio.release.assert_not_awaited()
        self.m.toggle('rain')
        self.assertTrue(await self.m.sync())
        self.audio.pause.assert_awaited_once()

    def test_windows_sources_exist_for_all_sounds(self):
        for key in SOUNDS:
            relative = f'sounds/windows/{key}.mp3'
            self.assertEqual(ambient.source_for(key, windows=True), relative)
            self.assertTrue((ROOT / 'assets' / relative).is_file())
            self.assertEqual(ambient.source_for(key), f'sounds/{key}.ogg')

    async def test_web_can_enable_same_source_again(self):
        self.page.web = True
        await self.start()
        self.m.set_enabled(False)
        await self.m.sync()
        self.audio.pause.assert_awaited_once()
        self.audio.release.assert_not_called()
        await self.start()
        self.assertEqual(self.audio.play.await_count, 2)

    async def test_rebuild_panel_preview_and_close(self):
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.width, self.page.height = 640, 320
        def show(sheet):
            sheet.open = True
            self.sheet = sheet
        self.page.show_dialog = show
        with patch.object(ft.BottomSheet, 'update'):
            await self.m.open_mixer(None)
            self.m.toggle('sea')
            await self.m.sync()
            await self.sheet.on_dismiss(None)
            self.audio.release.assert_awaited_once()
            await self.start()
            await self.m.open_mixer(None)
            await self.sheet.on_dismiss(None)
            self.assertEqual(self.m.state, 'playing')
            self.assertEqual(self.page.services, [self.audio])

    async def test_study_pause_and_manual_pause_are_independent(self):
        await self.start()
        self.m.set_studying(False, paused=True)
        await self.m.sync()
        self.audio.pause.assert_awaited_once()
        self.m.set_studying(True)
        await self.m.sync()
        self.audio.resume.assert_awaited_once()
        self.m.toggle('rain')
        await self.m.sync()
        self.m.set_studying(False, paused=True)
        self.m.set_studying(True)
        await self.m.sync()
        self.assertEqual(self.m.state, 'paused')
        self.audio.play.assert_awaited_once()
        self.m.set_studying(False)
        await self.m.sync()
        self.audio.release.assert_awaited_once()

    async def test_switch_during_load_only_last_track_audible(self):
        started, finish = asyncio.Event(), asyncio.Event()
        async def wait_for_source():
            if self.m.loaded == 'rain':
                started.set()
                await finish.wait()
        self.audio.play.side_effect = wait_for_source
        task = asyncio.create_task(self.start())
        await asyncio.wait_for(started.wait(), 1)
        self.m.toggle('night')
        self.m.toggle('forest')
        self.assertEqual(self.audio.volume, 0)
        finish.set()
        await asyncio.gather(task, self.m.sync(), self.m.sync())
        self.assertEqual(self.m.loaded, 'forest')
        self.assertEqual(self.audio.play.await_count, 2)
        self.audio.release.assert_awaited_once()
        self.assertEqual(len(self.page.services), 1)

    async def test_volume_zero_keeps_player_and_alarm_gains(self):
        alerts = AlertService(self.page)
        await self.start()
        self.m.preferences['tracks']['rain']['volume'] = 0
        await self.m.sync()
        self.m.save()
        self.assertEqual(ambient.read_preferences()['tracks']['rain']['volume'], 0)
        self.assertEqual(self.audio.volume, 0)
        self.audio.play.assert_awaited_once()
        self.assertEqual((alerts.audio.volume, alerts.rest_audio.volume), (.65, .85))
        self.assertEqual(self.audio.context.focus, alerts.audio.context.focus)
        self.assertIsNot(alerts.audio, self.audio)

    async def test_missing_and_failed_sources_recover(self):
        self.m.set_enabled(True)
        self.m.set_studying(True)
        with patch.object(ambient, 'ASSETS', self.folder):
            self.assertFalse(await self.m.sync())
            self.audio.play.assert_not_called()
        self.audio.play.side_effect = RuntimeError('decoder')
        self.assertFalse(await self.m.sync())
        self.assertTrue(self.m.last_error)
        self.audio.release.assert_awaited_once()
        self.audio.play.side_effect = None
        await self.start()
        self.assertFalse(self.m.last_error)

    async def test_failed_release_blocks_overlap(self):
        await self.start()
        self.audio.release.side_effect = RuntimeError('busy')
        self.m.select('sea')
        self.assertFalse(await self.m.sync())
        self.assertEqual(self.audio.volume, 0)
        self.audio.pause.assert_awaited_once()
        self.audio.play.assert_awaited_once()

    async def test_interruption_and_loop_never_replay_by_callback(self):
        await self.start()
        await self.m.on_state_change(NS(state=fta.AudioState.COMPLETED))
        self.assertEqual(self.m.state, 'playing')
        await self.m.on_state_change(NS(state=fta.AudioState.PAUSED))
        await self.m.sync()
        self.assertEqual(self.m.state, 'paused')
        self.audio.play.assert_awaited_once()
        self.audio.resume.assert_not_called()

    def test_legacy_and_new_backup(self):
        extras = dict.fromkeys((*backup.FILES, 'photo'))
        name = 'ambient_sounds.json'
        tracks = {k: dict(enabled=True, volume=16) for k in LEGACY_TRACKS}
        extras[name] = json.dumps(dict(enabled=True, tracks=tracks))
        backup.validate_extras(extras)
        ambient.PATH.write_text(extras[name], encoding='utf8')
        self.m.preferences = ambient.read_preferences()
        self.assertEqual(self.m.selected, 'rain')
        self.assertEqual(sum(t['enabled'] for t in self.m.preferences['tracks'].values()), 1)
        self.m.select('fire')
        self.m.save()
        extras[name] = ambient.PATH.read_text(encoding='utf8')
        backup.validate_extras(extras)
        self.assertTrue(ambient.read_preferences()['tracks']['fire']['enabled'])
        self.assertEqual(ambient.read_preferences()['tracks']['night']['volume'], 16)

    def test_stage_ogg_headers_lengths_and_android_alarms(self):
        out = self.folder / 'android'
        stage(ROOT, out, 'test')
        self.assertFalse((out / 'assets' / 'sounds' / 'windows').exists())
        for key in SOUNDS:
            data = (out / 'assets' / 'sounds' / (key + '.ogg')).read_bytes()
            self.assertTrue(data.startswith(b'OggS'))
            rate = struct.unpack_from('<I', data, data.index(b'\x01vorbis')+12)[0]
            last = data.rindex(b'OggS')
            self.assertTrue(data[last+5] & 4)
            self.assertGreater(struct.unpack_from('<Q', data, last+6)[0], rate)
        for name in ANDROID_SOUNDS:
            self.assertEqual((out / name).read_bytes(), (ROOT / name).read_bytes())


class FletMountTests(IsolatedAsyncioTestCase):
    async def test_mounts_real_service_before_client_command(self):
        import msgpack
        from flet.controls.base_control import BaseControl
        from flet.controls.context import _context_page
        from flet.messaging.protocol import configure_encode_object_for_msgpack
        from flet.messaging.session import Session

        for callback_context in (True, False):
            with self.subTest(callback_context=callback_context):
                connection = Mock(page_url=None, page_base_path='/')
                pack = configure_encode_object_for_msgpack(BaseControl)
                connection.send_message.side_effect = lambda message: msgpack.packb(message, default=pack)
                session = Session(connection)
                page = session.page
                msgpack.packb(session.get_page_patch(), default=pack)
                token = _context_page.set(page if callback_context else None)
                try:
                    mixer = ambient.AmbientSounds(page)
                finally:
                    _context_page.reset(token)
                mixer.select('rain')
                mixer.studying = True
                mixer.set_enabled(True)

                async def invoke(control_id, method, args, timeout):
                    self.assertIs(page.get_control(control_id), mixer.player)
                    self.assertIs(mixer.player.page, page)
                    self.assertEqual(mixer.player.src, 'sounds/rain.ogg')
                    self.assertEqual(method, 'play')
                with patch.object(session, 'invoke_method', AsyncMock(side_effect=invoke)) as bridge:
                    self.assertTrue(await mixer.sync())
                    bridge.assert_awaited_once()
                self.assertNotIn(mixer.player, page.services)
                self.assertEqual(page._services._services.count(mixer.player), 1)
