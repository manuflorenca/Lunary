"""Exercise the actual main() handlers with simulated Flet controls/services."""
import ast
from components.navbar import session_shortcut
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, AsyncMock
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
SUCCESS = 'Backup restaurado com sucesso! ♡'
INCOMPLETE = 'Restauração incompleta. Reinicie o Lunary para concluir com segurança.'

class Control:
    def __init__(self, *args, **kwargs):
        self.value = args[0] if args else None
        self.controls = []
        self.disabled = False
        self.__dict__.update(kwargs)

class FakeFlet:
    def __getattr__(self, name):
        if name in ('Alignment', 'CrossAxisAlignment', 'FontWeight', 'TextAlign', 'Icons'):
            return NS(**{k:k for k in ('CENTER','STRETCH','BOLD','CHECK_CIRCLE_OUTLINE','STORAGE','DARK_MODE_ROUNDED','PETS','SETTINGS_OUTLINED')})
        return Control

class Page:
    def __init__(self):
        self.controls, self.services, self.tasks, self.dialogs = [], [], [], []
        self.window = NS()
    def add(self, control): self.controls.append(control)
    def update(self): pass
    def run_task(self, callback, *args):
        task = Mock()
        self.tasks.append((callback.__name__, task))
        return task
    def show_dialog(self, dialog): self.dialogs.append(dialog)
    def pop_dialog(self): self.dialogs.pop()

class LiveRestoreTests(unittest.IsolatedAsyncioTestCase):
    async def setup_app(self, android=False, focus_builder=None):
        self.page = Page()
        self.page.views = [NS(confirm_pop=AsyncMock())]
        self.state = NS(language='pt-BR', dark=False, completed=True, result=SUCCESS,
                        incomplete=False, active=False, fail_focus=False)
        self.i18n = NS(LANGUAGE='pt-BR', saved_language=lambda: self.state.language)
        self.alerts = NS(native=NS(request_phase=Mock(), request_study_notification=Mock(), watch_reminders=lambda: None, supported=android),
                         request_stop_sound=Mock(), set_running=Mock())
        self.ambient = NS(preferences={'old':True}, set_studying=Mock())
        self.focus_calls = []
        def focus(page, **kwargs):
            self.focus_calls.append(kwargs)
            if focus_builder:
                return focus_builder(page, **kwargs)
            if self.state.fail_focus: raise RuntimeError('simulated focus refresh failure')
            return Control(tag='focus'), Mock(), Mock(), Mock(), lambda: self.state.active, lambda: None
        def tr(s): return ('EN:'+s) if self.i18n.LANGUAGE=='en' else s
        def restore(raw, *, study_active):
            if study_active: raise ValueError('Encerre o estudo em andamento antes de restaurar.')
            return self.state.result
        def home(page, **kwargs): return Control(tag='home', **kwargs)
        def profile(page, **kwargs): return Control(tag='profile', controls=[Control(tag='end')])
        def navbar(callback):
            self.navbar = Control(destinations=[Control() for _ in range(5)], on_change=callback)
            return self.navbar
        def appearance(page, nav, dark): page.dark = dark
        def backup_view(page, **kwargs):
            self.restore_now = kwargs['on_restore']
            self.manage_now = kwargs['on_manage']
            return Control(tag='backup')
        async def splash(): pass
        def noop(*args, **kwargs): pass
        namespace = dict(ft=FakeFlet(), sys=sys, sqlite3=sqlite3, Path=Path, __file__=str(ROOT/'main.py'),
            tr=tr, colors=NS(BACKGROUND='cream',PRIMARY='purple'), configure_theme=noop,
            configure_dark_theme=noop, splash_view=lambda page:(Control(),splash),
            init_db=noop, init_subjects=noop, init_settings=noop, init_wardrobe=noop,
            init_preferences=noop, ensure_history_schema=noop, init_recovery=noop,
            recover_interrupted=lambda reviews:0, apply_pending_restore=lambda:None,
            restore_incomplete=lambda:self.state.incomplete, i18n=self.i18n,
            load_dark_mode=lambda:self.state.dark, AlertService=lambda page:self.alerts,
            StudyAds=Mock(return_value=NS(supported=False, allowed=False)),
            AmbientSounds=Mock(return_value=self.ambient), read_ambient_preferences=lambda:{'restored':True},
            focus_view=focus, create_navbar=navbar, session_shortcut=session_shortcut, apply_appearance=appearance,
            home_view=home, profile_view=profile, menu_card=lambda *a:Control(on_click=a[-1]),
            is_onboarding_completed=lambda:self.state.completed, restore_from_interface=restore,
            secondary_colors=lambda page:NS(SUCCESS='green',PRIMARY='purple'),
            history_view=lambda page:Control(tag="history"),
            statistics_view=lambda page,**kw:Control(tag="statistics"),
            backup_view=backup_view, onboarding_view=lambda page,**kw:Control(tag='onboarding',**kw))
        # Execute only the actual async main function, not imports or ft.run.
        tree=ast.parse((ROOT/'main.py').read_text(encoding='utf8'))
        node=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='main')
        exec(compile(ast.Module(body=[node],type_ignores=[]), 'main.py','exec'),namespace)
        await namespace['main'](self.page)
        self.namespace=namespace
        namespace.update(RESET_SUCCESS='Configurações padrão restauradas.', DELETE_SUCCESS='Dados locais apagados com sucesso.',
                         INCOMPLETE='Alteração incompleta. Reinicie o Lunary para concluir com segurança.')
        self.content=self.page.controls[0].content.controls[0]
        await self.navbar.on_change(NS(control=NS(selected_index=4)))
        await self.open_backup()

    async def open_backup(self):
        # Capture the actual callback supplied to the profile's backup menu.
        # It is the final inserted card (the fake profile starts empty).
        await self.navbar.on_change(NS(control=NS(selected_index=4)))
        card=self.content.content.controls[-2]
        await card.on_click(None)

    async def test_refreshes_in_same_window_and_reuses_services(self):
        await self.setup_app()
        self.state.language='en'; self.state.dark=True
        self.assertEqual(self.restore_now(b'backup'),SUCCESS)
        self.assertEqual(self.content.content.tag,'home')
        self.assertTrue(self.page.dark)
        self.assertEqual(self.navbar.destinations[0].label,'EN:Início')
        self.assertEqual(self.ambient.preferences,{'restored':True})
        self.assertEqual(len(self.focus_calls),2)
        self.assertIs(self.focus_calls[0]['ambient'],self.focus_calls[1]['ambient'])
        self.assertIs(self.focus_calls[0]['alerts'],self.focus_calls[1]['alerts'])
        self.namespace['AmbientSounds'].assert_called_once()
        self.namespace['StudyAds'].assert_called_once()
        self.assertIs(self.focus_calls[0]['ads'], self.focus_calls[1]['ads'])
        self.assertFalse(self.page.tasks[0][1].cancel.called)
        self.assertIn('sync_backup_reminder',[name for name,_ in self.page.tasks])
        self.assertEqual(self.page.dialogs[-1].content.value,'EN:'+SUCCESS)

    async def test_active_study_is_blocked(self):
        await self.setup_app(); self.state.active=True
        with self.assertRaisesRegex(ValueError,'Encerre o estudo'):
            self.restore_now(b'backup')
        self.assertEqual(self.content.content.tag,'backup')
        self.assertEqual(len(self.focus_calls),1)

    async def test_incomplete_restore_keeps_safe_screen(self):
        await self.setup_app(); self.state.result=INCOMPLETE; self.state.incomplete=True
        self.assertEqual(self.restore_now(b'backup'),INCOMPLETE)
        self.assertTrue(self.navbar.disabled)
        self.assertTrue(self.page.tasks[0][1].cancel.called)
        self.assertEqual(len(self.focus_calls),1)

    async def test_failed_ui_refresh_keeps_success_and_safe_fallback(self):
        await self.setup_app(); self.state.fail_focus=True
        self.assertEqual(self.restore_now(b'backup'),SUCCESS)
        self.assertTrue(self.navbar.disabled)
        self.assertTrue(self.page.tasks[0][1].cancel.called)
        self.assertEqual(self.page.controls[0].content.content.controls[1].value,SUCCESS)

    async def test_unfinished_profile_returns_to_onboarding(self):
        await self.setup_app(); self.state.completed=False
        self.assertEqual(self.restore_now(b'backup'),SUCCESS)
        self.assertEqual(self.page.controls[0].tag,'onboarding')
        self.assertFalse(self.navbar.disabled)

    async def test_settings_reset_returns_home_without_restart(self):
        await self.setup_app()
        self.namespace['manage_data'] = Mock(return_value=self.namespace['RESET_SUCCESS'])
        self.assertEqual(self.manage_now('reset', ''), self.namespace['RESET_SUCCESS'])
        self.namespace['manage_data'].assert_called_once_with('reset', study_active=False, confirmation='')
        self.assertEqual(self.content.content.tag, 'home')
        self.assertEqual(len(self.focus_calls), 2)

    async def test_delete_returns_to_onboarding_without_restart(self):
        await self.setup_app()
        def delete(operation, **kwargs):
            self.state.completed = False
            return self.namespace['DELETE_SUCCESS']
        self.namespace['manage_data'] = Mock(side_effect=delete)
        self.assertEqual(self.manage_now('delete', 'APAGAR'), self.namespace['DELETE_SUCCESS'])
        self.assertEqual(self.page.controls[0].tag, 'onboarding')
        self.namespace['manage_data'].assert_called_once_with('delete', study_active=False, confirmation='APAGAR')
        self.assertIn('sync_backup_reminder', [name for name, _ in self.page.tasks])

    async def test_android_back_from_submenu_and_tabs(self):
        await self.setup_app(android=True)
        view=self.page.views[0]
        self.assertFalse(view.can_pop)
        async def back(): await view.on_confirm_pop(NS(control=view))
        await back(); self.assertEqual(self.content.content.tag,'profile')
        await back(); self.assertEqual(self.content.content.tag,'home')
        await self.navbar.on_change(NS(control=NS(selected_index=1)))
        await self.navbar.on_change(NS(control=NS(selected_index=3)))
        await self.navbar.on_change(NS(control=NS(selected_index=2)))
        await back(); self.assertEqual(self.content.content.tag,'history')
        await back(); self.assertEqual(self.content.content.tag,'focus')
        await back(); self.assertEqual(self.content.content.tag,'home')
        self.assertEqual(len(self.focus_calls),1)
        self.assertEqual(view.confirm_pop.await_count,5)

    async def test_android_back_home_confirmation_and_active_study(self):
        await self.setup_app(android=True)
        view=self.page.views[0]
        async def back(): await view.on_confirm_pop(NS(control=view))
        await back(); await back()
        await back(); dialog=self.page.dialogs[-1]
        await dialog.actions[0].on_click(None)
        view.confirm_pop.assert_awaited_with(False)
        await back(); dialog=self.page.dialogs[-1]
        await dialog.actions[1].on_click(None)
        view.confirm_pop.assert_awaited_with(True)
        self.state.active=True
        await back(); view.confirm_pop.assert_awaited_with(False)
        self.assertIn('estudo em andamento',self.page.dialogs[-1].content.value)

if __name__=='__main__': unittest.main()
