"""Exercise actual lifecycle handlers and native scheduling with fake bridges."""
import ast
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from screens.focus import completion_sound
from services.timer import StudyTimer, suspend_inclusive_clock

ROOT = Path(__file__).resolve().parents[1]

def get_node(file, name):
    return next(n for n in ast.walk(ast.parse((ROOT/file).read_text(encoding='utf8')))
                if isinstance(n, (ast.AsyncFunctionDef, ast.FunctionDef)) and n.name == name)

class ClockTests(unittest.TestCase):
    def test_boottime_clock_includes_suspend(self):
        with patch('services.timer.time.CLOCK_BOOTTIME', 7, create=True), \
             patch('services.timer.time.clock_gettime', create=True, side_effect=[10,10,70,70]):
            timer=StudyTimer(suspend_inclusive_clock()); timer.start()
            self.assertEqual(timer.elapsed(), 60)
            self.assertEqual(timer.remaining_seconds(90),30)

    def test_missing_clock_api_uses_monotonic(self):
        for symbols in ({}, {"clock_gettime": Mock()}, {"CLOCK_BOOTTIME": 7}):
            with self.subTest(symbols=symbols):
                clock = NS(monotonic=lambda: 37, **symbols)
                with patch("services.timer.time", clock):
                    self.assertIs(suspend_inclusive_clock(), clock.monotonic)

    def test_unavailable_clock_falls_back(self):
        with patch('services.timer.time.CLOCK_BOOTTIME', 7, create=True), \
             patch('services.timer.time.clock_gettime', create=True, side_effect=OSError), \
             patch('services.timer.time.monotonic', return_value=17):
            self.assertEqual(suspend_inclusive_clock()(),17)

class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    def make_handler(self, *, limit=60, elapsed=7, running=True, visual=True, sound=True):
        now=[100.0]; timer=StudyTimer(lambda:now[0]); timer.start(); now[0]+=elapsed
        if not running: timer.pause()
        calls=NS(checkpoint=Mock(), finish=Mock(), render=Mock(), running=Mock(),
                 sync=Mock(return_value=None), page=NS(run_task=Mock(),update=Mock()))
        node=get_node('screens/focus.py','handle_lifecycle')
        # Execute original nested function inside a minimal closure so its
        # nonlocal task/background assignments retain their actual behavior.
        wrapper=ast.parse('def create():\n    background=False\n    ads_foreground=True\n    task_id=1\n    return handle_lifecycle\n').body[0]
        wrapper.body[3:3] = [get_node("screens/focus.py", "completion_text"),
                            get_node("screens/focus.py", "sync_session"), node]
        ns=dict(completion_sound=completion_sound, timer=timer, phase_started=True, pending=None, subject_id=None, active=True, recovery_id='abc', phase_limit=lambda:limit,
                checkpoint=calls.checkpoint, sqlite3=sqlite3, page=calls.page,
                update_timer=Mock(), update_running=calls.running,
                alerts=NS(native=NS(request_phase=calls.sync, request_study_notification=Mock()),play_background_alarm=Mock(),sound_epoch=3),
                get_preferences=lambda:{'visual_alerts':visual,'sound':sound},
                datetime=datetime,timedelta=timedelta,mode='Contínuo',phase_kind=lambda:'focus',
                cycle=None,finish_phase=calls.finish,render=calls.render)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[wrapper],type_ignores=[])), 'focus.py','exec'),ns)
        return ns['create'](), now, calls

    async def event(self, handler, name):
        await handler(NS(state=NS(name=name)))

    async def test_hide_checkpoint_and_resume_before_deadline(self):
        h,now,c=self.make_handler()
        await self.event(h,'INACTIVE'); c.checkpoint.assert_not_called()
        await self.event(h,'HIDE'); await self.event(h,'PAUSE')
        c.checkpoint.assert_called_once_with('abc',7)
        deadline,message,sound=c.sync.call_args.args
        self.assertTrue(sound)
        self.assertGreater((deadline-datetime.now().astimezone()).total_seconds(),51)
        self.assertIn('contínuo',message)
        now[0]+=20; await self.event(h,'RESUME'); await self.event(h,'SHOW')
        c.checkpoint.assert_called_with('abc',27)
        self.assertEqual(c.sync.call_count,2)
        self.assertTrue(c.sync.call_args.args[2])
        c.finish.assert_not_called()
        self.assertEqual(c.page.run_task.call_count,2)

    async def test_resume_after_deadline_caps_and_finalizes_once(self):
        h,now,c=self.make_handler()
        await self.event(h,'HIDE'); now[0]+=200
        await self.event(h,'RESTART'); await self.event(h,'RESUME')
        c.checkpoint.assert_called_with('abc',60)
        c.finish.assert_called_once_with('advance'); c.sync.assert_called_once()

    async def test_free_paused_and_disabled_visual_no_schedule(self):
        for kwargs in ({'limit':None},{'running':False},{'visual':False,'sound':False}):
            h,now,c=self.make_handler(**kwargs)
            await self.event(h,'HIDE')
            c.sync.assert_called_once_with()
            await self.event(h,'RESUME')
            c.finish.assert_not_called()

    async def test_background_tick_capped_no_ui_and_attempt_audio(self):
        now=[0.0]; timer=StudyTimer(lambda:now[0]); timer.start()
        page=NS(update=Mock(),run_task=Mock()); checkpoint=Mock(); finish=Mock(); running=Mock()
        async def sleep(seconds): now[0]+=seconds
        ns=dict(completion_sound=completion_sound,active=True,background=True,timer=timer,task_id=1,recovery_id='id',
                phase_limit=lambda:12,finish_phase=finish,CHECKPOINT_SECONDS=5,checkpoint=checkpoint,
                phase_kind=lambda:'focus',set_live_progress=Mock(),refresh_clock=Mock(),page=page,
                asyncio=NS(sleep=sleep),sqlite3=sqlite3,alerts=NS(native=NS(phase_sound=False),play_background_alarm=Mock(),sound_epoch=1),
                mode='Pomodoro',update_running=running)
        node=get_node('screens/focus.py','update_timer')
        exec(compile(ast.Module(body=[node],type_ignores=[]),'focus.py','exec'),ns)
        await ns['update_timer'](1)
        self.assertEqual([c.args for c in checkpoint.call_args_list],[('id',5),('id',10),('id',12)])
        finish.assert_not_called(); page.update.assert_not_called(); running.assert_called_once_with(False, completed=True)
        page.run_task.assert_called_once_with(ns['alerts'].play_background_alarm,False,1)

class NativeTests(unittest.IsolatedAsyncioTestCase):
    def service(self, exact=True, allowed=True, fail_exact=False):
        async def schedule(*args,**kwargs):
            if fail_exact and kwargs.get('schedule_mode') == 'exact': raise RuntimeError('denied')
        client=NS(cancel=AsyncMock(),are_notifications_enabled=AsyncMock(return_value=allowed),
                  can_schedule_exact_alarms=AsyncMock(return_value=exact),schedule=AsyncMock(side_effect=schedule))
        obj=NS(supported=True,client=client,prepare_phase_channel=AsyncMock(),exact_available=client.can_schedule_exact_alarms,_phase_revision=0,phase_armed=False, warn_once=Mock(),_phase_lock=asyncio.Lock(),options=Mock(return_value='options'))
        node=get_node('services/native_alerts.py','sync_background_phase')
        ns=dict(datetime=datetime,BACKGROUND_PHASE_ID=7104,tr=lambda s:s,
                ftn=NS(AndroidScheduleMode=NS(EXACT_ALLOW_WHILE_IDLE='exact',INEXACT_ALLOW_WHILE_IDLE='fallback')))
        exec(compile(ast.Module(body=[node],type_ignores=[]),'native.py','exec'),ns)
        return obj,ns['sync_background_phase']

    async def test_exact_and_cancel(self):
        obj,fn=self.service(); end=datetime.now().astimezone()+timedelta(seconds=30)
        self.assertTrue(await fn(obj,end,'done',sound=False))
        self.assertEqual(obj.client.schedule.call_args.kwargs['schedule_mode'],'exact')
        obj.options.assert_called_once_with('phase',False,False)
        await fn(obj); self.assertEqual([c.args for c in obj.client.cancel.call_args_list],[(7104,),(7104,)])

    async def test_fallback_and_denied_notifications(self):
        end=datetime.now().astimezone()+timedelta(seconds=30)
        for exact,fail in ((False,False),(True,True)):
            obj,fn=self.service(exact=exact,fail_exact=fail)
            self.assertTrue(await fn(obj,end,'done'))
            self.assertEqual(obj.client.schedule.call_args.kwargs['schedule_mode'],'fallback')
        obj,fn=self.service(allowed=False)
        self.assertFalse(await fn(obj,end,'done')); obj.client.schedule.assert_not_called()

    async def test_past_deadline_does_not_schedule(self):
        obj,fn=self.service()
        self.assertFalse(await fn(obj,datetime.now().astimezone()-timedelta(seconds=1),'done'))
        obj.client.schedule.assert_not_called()

class AudioTests(unittest.IsolatedAsyncioTestCase):
    async def test_reuse_and_stale_epoch(self):
        player=NS(update=Mock(),play=AsyncMock(),volume=0)
        async def auto_stop(): pass
        obj=NS(_sound_epoch=3,_playing_epoch=None,_last_started_epoch=None,
               _auto_stop_task=None,sound_lock=asyncio.Lock(),audio=player,rest_audio=player,
               _cancel_auto_stop=Mock(),_silence_players=AsyncMock(),_auto_stop=auto_stop)
        node=get_node('services/alerts.py','play_sound')
        ns=dict(asyncio=asyncio)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'alerts.py','exec'),ns)
        fn=ns['play_sound']
        self.assertTrue(await fn(obj,False,3,reuse=True))
        self.assertTrue(await fn(obj,False,3,reuse=True))
        self.assertFalse(await fn(obj,False,2,reuse=True))
        player.play.assert_awaited_once_with(position=0)
        obj._sound_epoch=4
        self.assertTrue(await fn(obj,False,4,reuse=True))
        self.assertEqual(player.play.await_count,2)
        await asyncio.sleep(0)

if __name__=='__main__': unittest.main()
