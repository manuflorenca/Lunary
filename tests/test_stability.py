import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from services.native_alerts import NativeAlerts, BACKGROUND_PHASE_ID, STUDY_NOTIFICATION_ID
from services import database, preferences, subjects, recovery, wardrobe, settings, history
from services.timer import StudyTimer
from screens.focus import focus_view
from screens.home import study_slot
from styles.appearance import get_palette


class AndroidTests(IsolatedAsyncioTestCase):
    def setUp(self):
        n = self.n = NativeAlerts(NS(web=True, run_task=Mock(), show_dialog=Mock()))
        n.supported = True
        n.client = AsyncMock()
        n.client.are_notifications_enabled.return_value = True
        n.client.can_schedule_exact_alarms.return_value = True
        self.deadline = datetime.now().astimezone() + timedelta(seconds=120)

    async def test_stop_while_checking_permission(self):
        async def exact():
            self.n.request_phase()
            return True
        self.n.client.can_schedule_exact_alarms.side_effect = exact
        self.assertFalse(await self.n.sync_background_phase(self.deadline, "Pomodoro"))
        fn, *args = self.n.page.run_task.call_args.args
        await fn(*args)
        self.n.client.schedule.assert_not_awaited()
        self.n.client.cancel.assert_awaited_with(BACKGROUND_PHASE_ID)

    async def test_channels_and_tap(self):
        import flet_notifications as ftn
        self.n.open_focus = Mock()
        await self.n._tap(NS(id=7101))
        self.n.open_focus.assert_not_called()
        await self.n._tap(NS(id=STUDY_NOTIFICATION_ID))
        self.n.open_focus.assert_called_once()
        self.n.client.get_channels.return_value = [NS(id="lunary_phase_v2_10",
            importance=ftn.AndroidImportance.HIGH, play_sound=False)]
        self.assertIn("silenciado", await self.n.channel_issue())
        self.n.client.get_channels.return_value = [NS(id="lunary_study_timer_v1",
            importance=ftn.AndroidImportance.NONE)]
        self.assertIn("bloqueado", await self.n.channel_issue())

    async def test_replace_same_phase_without_gap(self):
        n = self.n
        self.assertTrue(await n.sync_background_phase(self.deadline, "A", False))
        self.assertTrue(await n.sync_background_phase(self.deadline, "A", True))
        n.client.cancel.assert_awaited_once_with(BACKGROUND_PHASE_ID)
        self.assertTrue(n.phase_sound)
        await n.sync_background_phase()
        self.assertFalse(n.phase_armed)
        self.assertFalse(n.phase_sound)

    async def test_permission_granted_after_start(self):
        n = self.n
        n.refresh_session = Mock()
        n.client.are_notifications_enabled.return_value = False
        n.client.request_permissions.return_value = True
        n.request_study_notification(running=True, mode="Pomodoro", remaining=1500)
        fn, *args = n.page.run_task.call_args.args
        await fn(*args)
        n.refresh_session.assert_called_once()
        n.client.request_permissions.assert_awaited_once()

    async def test_scheduled_completion_keeps_single_sound(self):
        from services.alerts import AlertService
        service = NS(_sound_epoch=4, _last_started_epoch=None, sound_lock=asyncio.Lock(), play_sound=AsyncMock(), show_message=Mock(), native=self.n)
        with patch("services.alerts.get_preferences", return_value={"sound": 1, "visual_alerts": 1}):
            self.n.phase_armed = True
            self.n.client.get_active.return_value = [NS(id=BACKGROUND_PHASE_ID)]
            await AlertService.notify(service, "done", sound_epoch=4, allow_sound=True, revision=0)
            self.n.client.show.assert_not_awaited()
            service.play_sound.assert_not_awaited()
            service.show_message.assert_called_once()
            self.n.client.are_notifications_enabled.return_value = False
            await self.n.sync_background_phase()
            await AlertService.notify(service, "done", sound_epoch=4, allow_sound=True, revision=1)
            service.play_sound.assert_awaited_once()
            self.n.client.show.assert_not_awaited()

    async def test_startup_clears_orphans_and_rejects_old_completion(self):
        n = self.n
        n.sync_restored_reminder = AsyncMock(side_effect=asyncio.CancelledError)
        with self.assertRaises(asyncio.CancelledError):
            await n.watch_reminders()
        self.assertEqual([c.args[0] for c in n.client.cancel.call_args_list],
                         [BACKGROUND_PHASE_ID, STUDY_NOTIFICATION_ID])
        await n.sync_background_phase(self.deadline, "focus")
        old = n.phase_revision
        await n.sync_background_phase()
        await n.complete_phase(old, "focus", False, True, False)
        n.client.show.assert_not_awaited()

    async def test_muted_channel_keeps_id_and_warns_without_bypass(self):
        import flet_notifications as ftn
        n = self.n
        n._sdk = 34
        n.warn_once = Mock()
        channel = n.options("break", True, False).android.channel
        n.client.get_channels.return_value = [NS(id=channel.id, play_sound=False,
                                                  importance=ftn.AndroidImportance.HIGH)]
        await n.sync_background_phase(self.deadline, "rest", rest=True)
        n.warn_once.assert_called_once()
        self.assertEqual(n.client.create_channel.call_args.args[0].id, channel.id)
        self.assertEqual(n.client.schedule.call_args.kwargs["options"].android.channel.id, channel.id)

    async def test_missing_delivery_reposts_once_and_dismissal_is_final(self):
        n = self.n
        n.client.get_pending.return_value = []
        n.client.get_active.return_value = []
        await n.sync_background_phase(self.deadline, "focus")
        n._armed_deadline = datetime.now().astimezone()
        for _ in range(2):
            await n.complete_phase(n.phase_revision, "focus", False, True, False)
        n.client.show.assert_awaited_once()
        self.assertEqual(n.client.show.call_args.kwargs["options"].android.channel.sound, "lunary_focus")
        await n.sync_background_phase(self.deadline, "rest", rest=True)
        n._armed_deadline = datetime.now().astimezone() - timedelta(seconds=30)
        await n.complete_phase(n.phase_revision, "rest", True, True, False)
        n.client.show.assert_awaited_once()

    async def test_reordered_deadlines(self):
        self.n.request_phase(self.deadline, "first")
        old, *args = self.n.page.run_task.call_args.args
        await self.n.sync_background_phase(self.deadline + timedelta(seconds=15), "second")
        self.assertFalse(await old(*args))
        self.n.client.schedule.assert_awaited_once()
        self.assertEqual(self.n.client.schedule.call_args.kwargs["body"], "second")

    async def test_study_replacement_during_post(self):
        n = self.n
        n.request_study_notification(running=True, subject="A", mode="Contínuo", remaining=45)
        post, *args = n.page.run_task.call_args.args
        async def replace(*a, **kw):
            n.request_study_notification(running=True, subject="B", mode="Livre", elapsed=9)
        n.client.show.side_effect = replace
        await post(*args)
        n.client.show.side_effect = None
        post, *args = n.page.run_task.call_args.args
        await post(*args)
        self.assertEqual(n.client.show.call_args.args, (STUDY_NOTIFICATION_ID,))
        self.assertIn("B", n.client.show.call_args.kwargs["body"])
        self.assertFalse(n.client.show.call_args.kwargs["options"].android.chronometer_count_down)


def actions(control):
    if getattr(control, "on_click", None):
        yield control.on_click
    for child in getattr(control, "controls", []):
        yield from actions(child)
    if getattr(control, "content", None):
        yield from actions(control.content)


class SessionTests(IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = patch.object(database, "DB_PATH", Path(tmp.name) / "fixture.db")
        db.start()
        self.addCleanup(db.stop)
        for init in (database.init_db, subjects.init_subjects, preferences.init_preferences,
                     settings.init_settings, wardrobe.init_wardrobe, history.ensure_history_schema,
                     recovery.init_recovery):
            init()
        self.page = NS(fonts={}, update=Mock(), run_task=Mock(), show_dialog=Mock())
        self.now = 0
        self.timer = StudyTimer(lambda: self.now)
        with patch("screens.focus.StudyTimer", return_value=self.timer) as constructor:
            view, self.refresh, _, _, self.active, self.state = focus_view(self.page, ambient=Mock())
            constructor.assert_called_once()
        self.click = {a.__name__: a for a in actions(view) if hasattr(a, "__name__")}
        for name in ("snapshot", "celebrate_new"):
            stub = patch("screens.focus." + name, return_value=False)
            stub.start()
            self.addCleanup(stub.stop)

    def mobile_flow(self):
        """Drive real controls, SQLite, AlertService and NativeAlerts up to the OS."""
        from services.alerts import AlertService
        self.page.run_task.return_value = None
        native = NativeAlerts(NS(web=True, run_task=self.page.run_task, show_dialog=Mock()))
        native.supported = True
        native._sdk = 34
        native.client = AsyncMock()
        native.client.are_notifications_enabled.return_value = True
        native.client.can_schedule_exact_alarms.return_value = True
        native.client.get_active.return_value = []
        native.client.get_pending.return_value = [NS(id=BACKGROUND_PHASE_ID)]
        native.client.get_channels.return_value = []
        alerts = AlertService.__new__(AlertService)
        alerts.native = native
        alerts.page = self.page
        alerts._sound_epoch = 0
        alerts._playing_epoch = None
        alerts._last_started_epoch = None
        alerts.sound_lock = asyncio.Lock()
        alerts.play_sound = AsyncMock()
        alerts.show_message = Mock()
        alerts.set_running = Mock()
        with patch("screens.focus.StudyTimer", return_value=self.timer):
            view, *_, read = focus_view(self.page, ambient=Mock(), alerts=alerts)
        clicks = {a.__name__: a for a in actions(view) if hasattr(a, "__name__")}

        async def drive(name):
            self.page.run_task.reset_mock()
            if name.isupper():
                await self.page.on_app_lifecycle_state_change(NS(state=NS(name=name)))
            else:
                await clicks[name](None)
            for call in self.page.run_task.call_args_list:
                fn, *args = call.args
                if fn in (native.sync_background_phase, native._sync_study_notification,
                          alerts.notify, alerts.play_background_alarm):
                    await fn(*args, **call.kwargs)
        return drive, read, alerts

    async def test_full_cycle_replaces_overdue_alarm_once_per_phase(self):
        preferences.save_preference("cycles", 2)
        drive, read, alerts = self.mobile_flow()
        client = alerts.native.client
        expected = ["lunary_focus", "lunary_break"] * 2
        for sound in expected:
            await drive("toggle_timer")
            self.assertEqual(client.schedule.call_args.kwargs["options"].android.channel.sound, sound)
            self.now += read().target
            await drive("toggle_timer")
        self.assertIsNone(read())
        posts = [c.kwargs["options"].android.channel.sound for c in client.show.call_args_list
                 if c.args[0] == BACKGROUND_PHASE_ID]
        self.assertEqual(posts, expected)
        self.assertEqual(alerts.show_message.call_count, 4)
        alerts.play_sound.assert_not_awaited()

    async def test_continuous_both_endings_visual_only(self):
        drive, read, alerts = self.mobile_flow()
        await drive("select_continuous")
        await drive("toggle_timer")
        self.now += 12
        await drive("stop_timer")
        await drive("toggle_timer")
        target = read().target
        await drive("HIDE")
        self.now += target
        await drive("RESUME")
        client = alerts.native.client
        self.assertTrue(client.schedule.await_count)
        self.assertTrue(any(c.args[0] == STUDY_NOTIFICATION_ID for c in client.show.call_args_list))
        for c in client.schedule.call_args_list:
            self.assertTrue(c.kwargs["options"].android.channel.play_sound)
        for c in client.show.call_args_list:
            if c.args[0] == BACKGROUND_PHASE_ID:
                self.assertTrue(c.kwargs["options"].android.channel.play_sound)
            else:
                self.assertFalse(c.kwargs["options"].android.channel.play_sound)
        self.assertEqual(database.get_total_duration(), target + 12)
        self.assertEqual(alerts.show_message.call_count, 2)
        alerts.play_sound.assert_not_awaited()

    async def test_resume_delivered_alarm_does_not_cancel_or_replay(self):
        drive, read, alerts = self.mobile_flow()
        await drive("toggle_timer")
        await drive("HIDE")
        client = alerts.native.client
        client.get_active.return_value = [NS(id=BACKGROUND_PHASE_ID)]
        client.cancel.reset_mock()
        client.show.reset_mock()
        self.now += read().target
        await drive("RESUME")
        await drive("SHOW")
        self.assertEqual(alerts.show_message.call_count, 1)
        self.assertTrue(all(c.args[0] == STUDY_NOTIFICATION_ID for c in client.cancel.call_args_list))
        client.show.assert_not_awaited()
        alerts.play_sound.assert_not_awaited()

    async def test_background_local_fallback_not_repeated_on_resume(self):
        drive, read, alerts = self.mobile_flow()
        client = alerts.native.client
        client.are_notifications_enabled.return_value = False
        client.request_permissions.return_value = False
        await drive("toggle_timer")
        self.now += read().target
        def started(rest, epoch, reuse):
            alerts._last_started_epoch = epoch
        alerts.play_sound.side_effect = started
        await drive("HIDE")
        alerts.play_sound.assert_awaited_once()
        client.are_notifications_enabled.return_value = True
        await drive("RESUME")
        self.assertFalse(client.show.call_args.kwargs["options"].android.channel.play_sound)
        alerts.play_sound.assert_awaited_once()

    async def test_pause_cancel_and_muted_completion(self):
        preferences.save_preference("sound", 0)
        drive, read, alerts = self.mobile_flow()
        await drive("toggle_timer")
        self.now += 3
        await drive("toggle_timer")
        self.assertFalse(alerts.native.phase_armed)
        await drive("toggle_timer")
        await drive("stop_timer")
        self.assertFalse(alerts.native.phase_armed)
        alerts.show_message.assert_not_called()
        await drive("toggle_timer")
        self.now += read().target
        await drive("toggle_timer")
        for c in alerts.native.client.schedule.call_args_list + alerts.native.client.show.call_args_list:
            self.assertFalse(c.kwargs["options"].android.channel.play_sound)
        alerts.show_message.assert_called_once()
        alerts.play_sound.assert_not_awaited()

    async def test_mobile_timed_deadlines_after_twelve_hours(self):
        drive, read, alerts = self.mobile_flow()
        await drive("select_continuous")
        await drive("toggle_timer")
        limit = read().target
        await drive("HIDE")
        self.now += 43200
        await drive("RESUME")
        self.assertEqual(database.get_total_duration(), limit)
        self.assertTrue(alerts.native.client.show.call_args.kwargs["options"].android.channel.play_sound)
        self.assertEqual(alerts.native.client.show.call_args.kwargs["options"].android.channel.sound,
                         "lunary_focus")
        await drive("toggle_timer")
        await drive("select_pomodoro")
        await drive("toggle_timer")
        focus = read().target
        await drive("HIDE")
        self.now += 43200
        await drive("RESUME")
        await drive("SHOW")
        self.assertEqual(database.get_total_duration(), limit + focus)
        self.assertEqual(read().status, "Iniciar descanso")
        self.assertEqual(alerts.native.client.show.call_args.kwargs["options"].android.channel.sound,
                         "lunary_focus")
        await drive("toggle_timer")
        await drive("HIDE")
        self.now += 43200
        await drive("RESUME")
        self.assertEqual(database.get_total_duration(), limit + focus)
        self.assertEqual(alerts.native.client.show.call_args.kwargs["options"].android.channel.sound,
                         "lunary_break")

    async def test_home_counts_active_time_without_committing(self):
        from screens.home import home_view
        from services.statistics import duration_label
        from services.i18n import tr
        await self.click["select_free"](None)
        await self.click["toggle_timer"](None)
        bind = Mock()
        view = home_view(self.page, state=self.state(), bind_home=bind)
        controls = view.controls[-1].content.controls
        metric = controls[2].controls[0].content.controls[1]
        self.now += 5
        bind.call_args.args[0](self.state())
        self.assertEqual(metric.value, tr(duration_label(5)))
        self.assertEqual(database.get_total_duration(), 0)
        await self.click["stop_timer"](None)
        self.assertEqual(database.get_total_duration(), 5)

    async def test_real_focus_through_tab_switch_pause_return_and_save(self):
        from test_live_restore_0118 import LiveRestoreTests
        from services.ambient import AmbientSounds
        app = LiveRestoreTests()
        def player(**kwargs):
            return NS(**kwargs, play=AsyncMock(), release=AsyncMock(), update=Mock(),
                      pause=AsyncMock(), resume=AsyncMock())
        def build(page, **kwargs):
            page.fonts = {}
            page.width = 320
            with patch("services.ambient.fta.Audio", side_effect=player):
                self.mixer = AmbientSounds(page)
            self.mixer.set_enabled(True)
            kwargs.update(ambient=self.mixer, alerts=None, ads=None)
            with patch("screens.focus.StudyTimer", return_value=self.timer):
                result = focus_view(page, **kwargs)
            self.read = result[-1]
            return result

        await app.setup_app(android=True, focus_builder=build)
        async def tab(index):
            await app.navbar.on_change(NS(control=NS(selected_index=index)))

        await tab(1)
        focus = app.content.content
        click = {a.__name__: a for a in actions(focus) if hasattr(a, "__name__")}
        bar = app.page.controls[0].content.controls[1]
        await click["select_free"](None)
        await click["toggle_timer"](None)
        await self.mixer.sync()
        audio = self.mixer.player
        audio.play.assert_awaited_once()
        key = self.read().recovery_id
        self.now = 40440
        for index in (0, 2, 3, 4, 2):
            await tab(index)
            self.assertEqual(bar.visible, index != 0)
            if bar.visible:
                self.assertEqual(bar.content.controls[-2].value, "11:14:00")
            self.assertEqual(self.read().recovery_id, key)
            await self.mixer.sync()
            audio.play.assert_awaited_once()
            audio.release.assert_not_awaited()
        await bar.on_click(None)
        self.assertIs(focus, app.content.content)
        self.assertFalse(bar.visible)
        self.assertEqual(self.read().seconds, 40440)
        await click["toggle_timer"](None)
        await tab(3)
        await self.mixer.sync()
        audio.pause.assert_awaited_once()
        self.now += 7200
        self.assertEqual(self.read().status, "Pausado")
        self.assertEqual(bar.content.controls[-2].value, "11:14:00")
        await app.page.views[0].on_confirm_pop(NS(control=app.page.views[0]))
        self.assertIs(focus, app.content.content)
        await click["toggle_timer"](None)
        await self.mixer.sync()
        audio.resume.assert_awaited_once()
        self.now += 17
        await tab(4)
        await bar.on_click(None)
        await click["stop_timer"](None)
        await click["stop_timer"](None)
        await tab(2)
        self.assertFalse(bar.visible)
        await self.mixer.sync()
        audio.release.assert_awaited_once()
        audio.play.assert_awaited_once()
        self.assertEqual(len(app.focus_calls), 1)
        self.assertEqual(sum(name == "update_timer" for name, _ in app.page.tasks), 2)
        self.assertEqual(database.get_total_duration(), 40457)
        self.assertEqual(sum(row["id"] == key for row in database.get_sessions()), 1)
        self.assertEqual(recovery.recover_interrupted(), 0)

    async def test_shortcut_tracks_break_pause_language_and_ticks(self):
        from components.navbar import session_shortcut
        from services import i18n
        from services.timer import FocusState
        bar, refresh = session_shortcut(Mock())
        _, status, direction, digits, _ = bar.content.controls
        for dark, language in ((True, "en"), (False, "pt-BR")):
            with patch.object(i18n, "LANGUAGE", language):
                state = FocusState("A", "Pomodoro", "Descansando", 61, 120)
                refresh(state, dark)
                self.assertEqual(status.value, i18n.tr("Descansando"))
                self.assertEqual(bar.bgcolor, get_palette(dark).green)
                down = direction.icon
                with patch.object(type(digits), "update") as update:
                    refresh(state._replace(seconds=60), dark, tick=True)
                    update.assert_called_once()
                self.assertEqual(digits.value, "01:00")
                refresh(state._replace(mode="Contínuo", status="Pausado"), dark)
                self.assertNotEqual(direction.icon, down)
                self.assertEqual(digits.value, "00:59")
                self.assertEqual(bar.bgcolor, get_palette(dark).gold_surface)
                refresh(None, dark)
                self.assertFalse(bar.visible)

    async def test_clock_layout_and_progress_after_resize(self):
        from services.i18n import tr
        self.page.width = 320
        with patch("screens.focus.StudyTimer", return_value=self.timer):
            view, refresh, theme, *_ = focus_view(self.page, ambient=Mock())
        click = {a.__name__: a for a in actions(view) if hasattr(a, "__name__")}
        card = next(c for c in view.controls if any(
            getattr(a, "__name__", "") == "toggle_timer" for a in actions(c)))
        clock = card.content.controls[1].content.controls[1]
        import flet as ft
        face, bar, text = clock.content.controls
        _, _, digits, caption = text.controls
        self.assertIsInstance(bar, ft.ProgressRing)
        self.assertEqual(face.width, face.height)
        self.assertLess(bar.width, face.width)
        self.assertEqual(bar.width, bar.height)
        self.assertLessEqual(face.width, 320 - 72)
        self.assertEqual(caption.value, tr("Tempo restante"))
        self.assertTrue(bar.visible)
        await click["toggle_timer"](None)
        self.now = 30
        refresh()
        self.assertGreater(bar.value, 0)
        button = card.content.controls[1].content.controls[5]
        self.assertEqual(button.content.controls[0].icon, ft.Icons.PAUSE_ROUNDED)
        await click["stop_timer"](None)
        await click["select_free"](None)
        await click["toggle_timer"](None)
        self.now += 360001
        refresh()
        self.assertEqual(digits.value, "100:00:01")
        self.assertLessEqual(digits.size * len(digits.value) * 0.72, 214)
        self.assertEqual(caption.value, tr("Tempo decorrido"))
        self.assertFalse(bar.visible)
        size = digits.size
        self.page.width = 640
        with patch.object(type(clock), "update"):
            await self.page.on_resize(None)
        self.assertGreater(digits.size, size)
        theme(True)
        self.assertEqual(face.bgcolor, get_palette(True).surface)
        self.assertEqual(bar.color, get_palette(True).accent)
        self.assertEqual(digits.value, "100:00:01")

    async def test_mobile_start_lock_resume_and_pause(self):
        native = NS(supported=True, request_study_notification=Mock(), request_phase=Mock(return_value=None),
                    phase_sound=False, phase_armed=False)
        alerts = Mock(native=native)
        with patch("screens.focus.StudyTimer", return_value=self.timer):
            view, _, _, _, _, read = focus_view(self.page, ambient=Mock(), alerts=alerts)
        toggle = next(a for a in actions(view) if getattr(a, "__name__", "") == "toggle_timer")
        await toggle(None)
        self.assertEqual(native.request_phase.call_count, 1)
        self.assertTrue(native.request_phase.call_args.args[2])
        target = read().target
        self.now += 8
        await self.page.on_app_lifecycle_state_change(NS(state=NS(name="HIDE")))
        self.assertTrue(native.request_phase.call_args.args[2])
        self.now += 21
        await self.page.on_app_lifecycle_state_change(NS(state=NS(name="RESUME")))
        self.assertEqual(read().seconds, target - 29)
        await toggle(None)
        native.request_phase.assert_called_with()
        self.assertFalse(native.request_study_notification.call_args.kwargs["running"])
        self.now += 10
        await toggle(None)
        self.assertEqual(native.request_study_notification.call_args.kwargs["remaining"], target - 29)
        self.assertEqual(read().seconds, target - 29)

    async def test_manual_continuous_cancel_vs_save(self):
        native = NS(supported=True, request_study_notification=Mock(),
                    request_phase=Mock(return_value=None), phase_revision=9, phase_sound=True, phase_armed=True)
        alerts = Mock(native=native, sound_epoch=7)
        with patch("screens.focus.StudyTimer", return_value=self.timer):
            view, *_, read = focus_view(self.page, ambient=Mock(), alerts=alerts)
        click = {a.__name__: a for a in actions(view) if hasattr(a, "__name__")}
        await click["select_continuous"](None)
        await click["toggle_timer"](None)
        await click["stop_timer"](None)
        self.assertFalse(any(c.args[0] is alerts.notify for c in self.page.run_task.call_args_list))
        await click["toggle_timer"](None)
        self.now += 42
        await click["stop_timer"](None)
        await click["stop_timer"](None)
        calls = [c for c in self.page.run_task.call_args_list if c.args[0] is alerts.notify]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[-2:], (False, None))
        self.assertFalse(native.request_study_notification.call_args.kwargs["paused"])
        self.assertFalse(native.request_study_notification.call_args.kwargs["running"])
        native.request_phase.assert_called_with()
        self.assertEqual(database.get_total_duration(), 42)
        self.assertIsNone(read())

    async def test_cycle_uses_one_alert_per_completed_phase(self):
        preferences.save_preference("cycles", 1)
        native = NS(supported=True, request_study_notification=Mock(),
                    request_phase=Mock(return_value=None), phase_revision=9, phase_sound=True, phase_armed=True)
        alerts = Mock(native=native, sound_epoch=2)
        with patch("screens.focus.StudyTimer", return_value=self.timer):
            view, *_, read = focus_view(self.page, ambient=Mock(), alerts=alerts)
        toggle = next(a for a in actions(view) if getattr(a, "__name__", "") == "toggle_timer")
        for rest in (False, True):
            await toggle(None)
            self.assertEqual(native.request_phase.call_args.kwargs["rest"], rest)
            self.now += read().target
            await toggle(None)
        calls = [c for c in self.page.run_task.call_args_list if c.args[0] is alerts.notify]
        self.assertEqual([c.args[2] for c in calls], [False, True])
        self.assertTrue(all(c.args[-2:] == (True,9) for c in calls))
        self.assertFalse(native.request_study_notification.call_args.kwargs["running"])

    async def test_continuous_snapshot_and_single_save(self):
        self.assertIsNone(self.state())
        await self.click["select_continuous"](None)
        await self.click["toggle_timer"](None)
        self.now = 12
        self.refresh()
        state = self.state()
        self.assertEqual(state.seconds, state.target - 12)
        await self.click["select_free"](None)
        self.assertEqual(self.state().mode, "Contínuo")
        await self.click["toggle_timer"](None)
        self.now += 20
        self.assertEqual(self.state().status, "Pausado")
        self.assertEqual(self.state().seconds, state.seconds)
        await self.click["toggle_timer"](None)
        self.now += state.seconds
        await self.click["stop_timer"](None)
        self.assertEqual(self.state().seconds, 0)
        await self.click["toggle_timer"](None)
        self.assertIsNone(self.state())
        self.assertFalse(self.timer.running)
        self.assertEqual(database.get_total_duration(), state.target)
        self.assertEqual(recovery.recover_interrupted(), 0)

    async def test_free_home_and_manual_end(self):
        await self.click["select_free"](None)
        await self.click["toggle_timer"](None)
        self.now = 31
        go = Mock()
        for dark in (True, False):
            bind = Mock()
            slot = study_slot(None, self.state(), go, get_palette(dark), bind)
            self.assertFalse(slot.content.content.controls[4].visible)
            slot.content.content.controls[-1].on_click(None)
            self.assertEqual(self.state().seconds, 31)
        self.assertEqual(go.call_count, 2)
        self.assertEqual(database.get_total_duration(), 0)
        await self.click["stop_timer"](None)
        self.assertIsNone(self.state())
        self.assertEqual(database.get_total_duration(), 31)

    async def test_card_updates_and_disappears_without_another_timer(self):
        bind, start = Mock(), Mock()
        slot = study_slot(start, None, Mock(), get_palette(False), bind)
        refresh = bind.call_args.args[0]
        self.assertIs(slot.content, start)
        await self.click["toggle_timer"](None)
        self.now += 9
        refresh(self.state())
        self.assertTrue(slot.content.content.controls[4].visible)
        self.assertIn(self.timer.format_time(self.state().seconds),
                      slot.content.content.controls[3].value)
        await self.click["stop_timer"](None)
        refresh(self.state())
        self.assertIs(slot.content, start)

    async def test_scene_unmount_cancels_and_accessory_is_refreshed(self):
        from screens.home import AnimatedGreeting
        task = Mock()
        greeting = AnimatedGreeting()
        greeting._task = task
        greeting.will_unmount()
        task.cancel.assert_called_once()
        with patch("screens.focus.get_wardrobe", return_value={"equipped_item": {"id":"hat"}}) as get:
            with patch("screens.focus.dressed_src", return_value="hat.webp") as dressed:
                _, _, appearance, *_ = focus_view(self.page, ambient=Mock())
                appearance(True)
                self.assertEqual(dressed.call_args.args[1]["id"], "hat")
                self.assertEqual(get.call_count, 2)

    async def test_break_does_not_add_time(self):
        await self.click["toggle_timer"](None)
        self.now = self.state().target
        await self.click["toggle_timer"](None)
        self.assertEqual(self.state().status, "Iniciar descanso")
        await self.click["toggle_timer"](None)
        self.assertEqual(self.state().status, "Descansando")
        expected = self.now
        self.now += 5
        await self.click["stop_timer"](None)
        self.assertEqual(database.get_total_duration(), expected)


class MixerTests(IsolatedAsyncioTestCase):
    def setUp(self):
        from services.ambient import AmbientSounds
        page = NS(services=[], run_task=Mock())
        with patch("services.ambient.fta.Audio", side_effect=lambda **kw: NS(
                **kw, play=AsyncMock(), release=AsyncMock(), update=Mock(), pause=AsyncMock(), resume=AsyncMock())):
            self.mixer = AmbientSounds(page)
        self.assertEqual(len(page.services), 1)
        self.mixer.select("rain")
        self.rain = self.mixer.player
        self.mixer.preferences["enabled"] = True
        self.mixer.preferences["tracks"]["rain"].update(enabled=True, volume=45)
        self.mixer.set_studying(True)

    async def test_volume_and_concurrent_sync(self):
        await asyncio.gather(self.mixer.sync(), self.mixer.sync())
        self.mixer.preferences["tracks"]["rain"]["volume"] = 60
        await self.mixer.sync()
        self.assertAlmostEqual(self.rain.volume, .39)
        self.rain.play.assert_awaited_once()
        self.assertEqual(self.mixer.loaded, "rain")
        self.mixer.set_studying(False)
        await self.mixer.sync()
        self.rain.release.assert_awaited_once()
        self.assertIsNone(self.mixer.loaded)

    async def test_pause_during_load(self):
        self.rain.play.side_effect = lambda: self.mixer.set_studying(False)
        await self.mixer.sync()
        self.assertIsNone(self.mixer.loaded)
        self.assertEqual(self.rain.volume, 0)
        self.rain.release.assert_awaited_once()


class LunaTests(IsolatedAsyncioTestCase):
    def test_all_frame_streams_and_accessories(self):
        from PIL import Image
        from services.luna_accessories import WEARABLE_IDS, BOW_SOURCES, dressed_src
        root = Path(__file__).resolve().parents[1] / "assets"
        frames = 0
        for name in BOW_SOURCES:
            for key in WEARABLE_IDS | {"none"}:
                path = root / dressed_src("luna/" + name, {"id": key})
                self.assertTrue(path.is_file(), path)
                if path.suffix == ".webp":
                    with Image.open(path) as image:
                        self.assertIn(image.size, [(480,480), (313,313), (318,318), (315,311)])
                        self.assertEqual(image.info["loop"], 0)
                        for frame in range(image.n_frames):
                            image.seek(frame)
                            image.load()
                            self.assertGreater(image.info["duration"], 0)
                            self.assertIn("A", image.getbands())
                            frames += 1
        self.assertEqual(dressed_src("luna/luna_idle.webp", {"id": "original"}), "luna/luna_idle.webp")
        self.assertEqual(frames, 774)
