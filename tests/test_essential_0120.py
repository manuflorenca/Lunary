"""SQLite real e simulações dos callbacks da notificação Android."""
import ast
import asyncio
from datetime import datetime, timedelta, date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import TestCase, IsolatedAsyncioTestCase
from unittest.mock import patch, AsyncMock, Mock
from services import database, history, settings, luna_mood

ROOT=Path(__file__).resolve().parents[1]

class MoodTests(TestCase):
    def setUp(self):
        folder=TemporaryDirectory(); self.addCleanup(folder.cleanup)
        for obj,key,value in [(database,'DB_PATH',Path(folder.name)/'lunary.db'),(luna_mood,'PREFS',Path(folder.name)/'mood.json')]:
            guard=patch.object(obj,key,value);guard.start();self.addCleanup(guard.stop)
        database.init_db();settings.init_settings();history.ensure_history_schema()
        luna_mood.set_live_progress(0,False)
        self.addCleanup(luna_mood.set_live_progress,0,False)

    def test_first_day_six_hours_then_delete(self):
        self.assertEqual(luna_mood.current_mood().mood.key,'carente')
        key=database.save_session('A',21600,'Livre')
        self.assertEqual(luna_mood.current_mood().mood.key,'feliz')
        history.delete_history_session(key)
        mood=luna_mood.current_mood()
        self.assertEqual((mood.mood.key,mood.progress),('carente',0))

    def test_goal_change_recalculates(self):
        database.save_session('A',7200,'Livre')
        self.assertEqual(luna_mood.current_mood().mood.key,'animada')
        settings.save_daily_goal(120)
        self.assertEqual(luna_mood.current_mood().mood.key,'feliz')
        settings.save_daily_goal(480)
        self.assertEqual(luna_mood.current_mood().mood.key,'esperancosa')

    def test_live_progress_is_not_saved(self):
        luna_mood.set_live_progress(14400,True)
        self.assertEqual(luna_mood.current_mood().mood.key,'feliz')
        self.assertEqual(luna_mood.current_mood(False).mood.key,'carente')
        luna_mood.set_live_progress(0,False)
        self.assertEqual(luna_mood.current_mood().mood.key,'carente')

    def test_existing_absence_and_gentle_rules(self):
        today=date.today(); first=today-timedelta(days=7)
        self.assertEqual(luna_mood.calculate(luna_mood.Context({},3600,first),today).mood.key,'bravinha')
        self.assertEqual(luna_mood.calculate(luna_mood.Context({},3600,first,True),today).mood.key,'carente')

class NativeTimerTests(IsolatedAsyncioTestCase):
    def service(self, allowed=True):
        tree=ast.parse((ROOT/'services/native_alerts.py').read_text())
        nodes=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in ('request_study_notification','_sync_study_notification')]
        ns=dict(datetime=datetime,timedelta=timedelta,STUDY_NOTIFICATION_ID=7105,tr=lambda s:s,
                ftn=NS(NotificationChannel=NS,AndroidImportance=NS(LOW='low'),NotificationOptions=NS,AndroidOptions=NS))
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'native_alerts','exec'),ns)
        obj=NS(supported=True,refresh_session=None,warn_once=Mock(),_study_lock=asyncio.Lock(),_study_revision=0,_study_permission_asked=False,
               client=NS(cancel=AsyncMock(),show=AsyncMock(),are_notifications_enabled=AsyncMock(return_value=allowed)),
               page=NS(run_task=Mock()),request=AsyncMock(return_value=False))
        obj._sync_study_notification=lambda *args:ns['_sync_study_notification'](obj,*args)
        obj.send=lambda **kwargs:ns['request_study_notification'](obj,**kwargs)
        async def flush():
            cb,*args=obj.page.run_task.call_args.args
            return await cb(*args)
        obj.flush=flush
        return obj

    async def test_free_chronometer_and_cancel(self):
        o=self.service(); o.send(running=True,mode='Livre',subject='A',elapsed=15)
        self.assertTrue(await o.flush())
        args=o.client.show.call_args; self.assertEqual(args.args,(7105,));self.assertEqual(args.kwargs['body'],'Livre · A')
        opts=args.kwargs['options'].android
        self.assertTrue(opts.uses_chronometer and opts.ongoing and opts.silent)
        self.assertFalse(opts.chronometer_count_down);self.assertIsNone(opts.timeout_after)
        self.assertAlmostEqual((datetime.now().astimezone()-opts.timestamp).total_seconds(),15,delta=1)
        o.send(running=False); self.assertTrue(await o.flush());o.client.cancel.assert_awaited_once_with(7105)

    async def test_countdown_expires_and_rest(self):
        o=self.service();o.send(running=True,mode='Pomodoro',remaining=30,resting=True)
        self.assertTrue(await o.flush());kw=o.client.show.call_args.kwargs;opts=kw['options'].android
        self.assertEqual(kw['title'],'Descanso em andamento');self.assertTrue(opts.chronometer_count_down)
        self.assertAlmostEqual(opts.timeout_after.total_seconds(),30,delta=1)
        o.send(running=True,remaining=0);self.assertFalse(await o.flush())
        o.client.cancel.assert_awaited_once_with(7105)

    async def test_stale_start_never_posts_after_stop(self):
        o=self.service();o.send(running=True,elapsed=5);cb,*args=o.page.run_task.call_args.args
        o.send(running=False);self.assertFalse(await cb(*args));self.assertTrue(await o.flush())
        o.client.show.assert_not_awaited()

    async def test_denied_permission_only_requests_once(self):
        o=self.service(False)
        for _ in range(2):
            o.send(running=True);self.assertFalse(await o.flush())
        o.request.assert_awaited_once();o.client.show.assert_not_awaited()

    async def test_non_android_never_calls_bridge(self):
        o=self.service();o.supported=False;o.send(running=True)
        o.page.run_task.assert_not_called()

    async def test_failed_bridge_does_not_raise(self):
        o=self.service();o.client.show.side_effect=RuntimeError('bridge unavailable')
        o.send(running=True);self.assertFalse(await o.flush())
