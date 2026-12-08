"""Lembrete padrão e layout de backup: callbacks reais com pontes simuladas."""
import ast
import asyncio
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch
from services import backup
ROOT = Path(__file__).resolve().parents[1]

def extract(file, name, ns):
    node = next(n for n in ast.walk(ast.parse((ROOT/file).read_text(encoding='utf8')))
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), file, 'exec'), ns)
    return ns[name]

class DefaultReminderTests(IsolatedAsyncioTestCase):
    def setUp(self):
        tmp=TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name); self.marker=self.folder/'default'; self.reminder=self.folder/'reminder'; self.sync=self.folder/'sync'
        guard=patch.object(backup,'REMINDER_SYNC',self.sync);guard.start();self.addCleanup(guard.stop)
        self.ns=dict(REMINDER_DEFAULT_MARKER=self.marker, REMINDER_FILE=self.reminder, DEFAULT_REMINDER_TIME='19:00')
        fn=extract('services/native_alerts.py','ensure_default_reminder',self.ns)
        self.native=NS(supported=True, _reminder_lock=asyncio.Lock(), _reminder_generation=0,
            _clock=lambda v:datetime.strptime(v,'%H:%M').time(), _apply_plan=AsyncMock(),
            request=AsyncMock(return_value=True),client=NS(are_notifications_enabled=AsyncMock(return_value=False)))
        self.native.saved_time=lambda:self.reminder.read_text() if self.reminder.exists() else ''
        self.run_default=lambda:fn(self.native)
    async def test_first_launch(self):
        self.assertTrue(await self.run_default()); self.assertEqual(self.reminder.read_text(),'19:00')
        self.native.request.assert_awaited_once();self.native._apply_plan.assert_awaited_once()
    async def test_existing_time_preserved(self):
        self.reminder.write_text('08:15');self.assertFalse(await self.run_default());self.assertEqual(self.reminder.read_text(),'08:15')
        self.native.request.assert_not_called();self.native._apply_plan.assert_not_called()
    async def test_denial_not_repeated(self):
        self.native.request.return_value=False;self.assertFalse(await self.run_default());self.assertFalse(await self.run_default())
        self.native.request.assert_awaited_once();self.assertFalse(self.reminder.exists())
    async def test_cancellation_not_reenabled(self):
        await self.run_default();self.reminder.unlink();self.assertFalse(await self.run_default());self.native._apply_plan.assert_awaited_once()
    async def test_restore_not_overwritten(self):
        self.sync.touch();self.assertFalse(await self.run_default());self.assertTrue(self.marker.exists());self.native.request.assert_not_called()
    async def test_unsupported(self):
        self.native.supported=False;self.assertFalse(await self.run_default());self.assertFalse(self.marker.exists())
    async def test_existing_permission(self):
        self.native.client.are_notifications_enabled.return_value=True;self.assertTrue(await self.run_default());self.native.request.assert_not_called()
    async def test_choice_while_permission_pending(self):
        async def request():
            self.native._reminder_generation+=1
            return True
        self.native.request.side_effect=request;self.assertFalse(await self.run_default());self.native._apply_plan.assert_not_called()

class Control:
    def __init__(self,*args,**kw):
        self.value=args[0] if args else None;self.visible=True;self.disabled=False;self.__dict__.update(kw)
class Symbols:
    def __getattr__(self,name):return name
class Flet:
    def __getattr__(self,name):
        if name in ('Icons','FontWeight','TextAlign','CrossAxisAlignment','Alignment','ScrollMode','FilePickerFileType'):return Symbols()
        return Control
class BackupLayoutTests(IsolatedAsyncioTestCase):
    async def test_sections_and_confirmations(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp); page=NS(update=Mock()); on_manage=Mock(return_value='done'); colors=NS(**{k:k for k in ('WHITE','PRIMARY','SECONDARY','TEXT_PRIMARY','TEXT_SECONDARY','SUCCESS','ERROR','DANGER_BG','DIVIDER','BUTTON_TEXT','DUSTY_ROSE','MOON_GOLD')})
            ns=dict(ft=Flet(),secondary_colors=lambda page:colors,tr=lambda s:s,PENDING=p/'pending',RECOVERY=p/'recovery',RESET_SUCCESS='done',DELETE_SUCCESS='done',INCOMPLETE='incomplete')
            view=extract('screens/backup.py','backup_view',ns)(page,Mock(),Mock(),Mock(),on_manage)
            self.assertEqual(view.controls[3].value,'Backup e restauração')
            self.assertEqual(view.controls[4].content.controls[1].controls[0].value,'Criar backup')
            details=view.controls[-3]; body=details.content.controls[1];self.assertFalse(body.visible)
            await details.content.controls[0].on_click(None);self.assertTrue(body.visible);self.assertEqual(len(body.controls),14)
            mgmt=view.controls[-2]; await mgmt.controls[2].on_click(None); panel=mgmt.controls[3]
            field=panel.controls[2]; confirm=panel.controls[4];self.assertTrue(confirm.disabled)
            await confirm.on_click(None);on_manage.assert_not_called()
            field.value='APAGAR';await field.on_change(None);self.assertFalse(confirm.disabled)
            await confirm.on_click(None);on_manage.assert_called_once_with('delete','APAGAR')
