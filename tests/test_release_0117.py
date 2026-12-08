"""Testes de lógica com controles simulados; não substituem testes no Flet/Android."""
import ast
from datetime import datetime, time
from pathlib import Path
from types import SimpleNamespace
import os
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_temp = tempfile.TemporaryDirectory()
os.environ['FLET_APP_STORAGE_DATA'] = _temp.name
from services import i18n
from services.version import APP_VERSION


class Control:
    def __init__(self, *args, **kwargs):
        self.value = args[0] if args else None
        self.visible = True
        self.disabled = False
        self.__dict__.update(kwargs)


class FakeFlet:
    def __getattr__(self, name):
        if name in ('FontWeight', 'CrossAxisAlignment', 'MainAxisAlignment', 'TextAlign', 'Alignment', 'Icons', 'ScrollMode', 'BoxFit'):
            return SimpleNamespace(**{key: key for key in ('BOLD', 'CENTER', 'STRETCH', 'SPACE_BETWEEN', 'TIMER_OUTLINED', 'BAR_CHART', 'PETS', 'LOCK_OUTLINE', 'ACCESS_TIME', 'TRACK_CHANGES', 'AUTO', 'CONTAIN', 'LEFT', 'TOP_CENTER', 'BOTTOM_CENTER', 'FILL')})
        return Control


class Page:
    def update(self):
        pass
    def show_dialog(self, dialog):
        self.dialog = dialog


class Native:
    def __init__(self, saved=''):
        self.saved = saved
        self.calls = []
        self.fail = False
    def saved_time(self):
        return self.saved
    def _clock(self, value):
        return datetime.strptime(value, '%H:%M').time()
    async def schedule_daily(self, value):
        self.calls.append(('save', value))
        if self.fail:
            raise ValueError('Permita as notificações nas configurações do Android.')
        self.saved = value
        return value
    async def cancel_daily(self):
        self.calls.append(('cancel',))
        self.saved = ''


def get_function(file, name, namespace):
    # Executa exatamente a função do fonte, sem instalar o runtime gráfico.
    tree = ast.parse((ROOT / file).read_text())
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
    unit = ast.Module(body=[node], type_ignores=[])
    exec(compile(unit, str(file), 'exec'), namespace)
    return namespace[name]


def reminder(native, page):
    ns = dict(ft=FakeFlet(), time=time, tr=i18n.tr, page=page,
              alerts=SimpleNamespace(native=native),
              colors=SimpleNamespace(**{k:k for k in ('PRIMARY','TEXT_SECONDARY','SUCCESS','ERROR','SECONDARY')}),
              card=lambda items: items, section_title=lambda s:s)
    return get_function('screens/preferences.py', 'reminder_card', ns)()


class ReleaseTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        i18n.LANGUAGE = 'pt-BR'

    def test_version_and_translations(self):
        self.assertEqual(APP_VERSION, tomllib.loads((ROOT/'pyproject.toml').read_text())['project']['version'])
        self.assertEqual(APP_VERSION, '0.1.19')
        i18n.LANGUAGE = 'en'
        for key in ('Escolher horário', 'Salvar novo horário', 'Sobre o Lunary', 'Livre', 'Contínuo', 'Pomodoro', 'Suas primeiras estrelinhas', 'Acessórios e conquistas'):
            if key != 'Pomodoro':
                self.assertNotEqual(i18n.tr(key), key)
        self.assertEqual(i18n.tr('2 de 4'), '2 of 4')

    async def test_reminder_confirm_change_cancel(self):
        native, page = Native(), Page()
        _, status, clock, save, cancel, feedback, _ = reminder(native, page)
        choose = clock.content.controls[1]
        self.assertFalse(cancel.visible)
        self.assertEqual(status.value, 'Lembrete desativado')
        await choose.on_click(None)
        self.assertEqual(page.dialog.value, time(19))
        # Abrir/fechar seletor sem confirmar não agenda nada.
        self.assertEqual(native.calls, [])
        page.dialog.value = time(21, 45)
        await page.dialog.on_change(SimpleNamespace(control=page.dialog))
        self.assertEqual(native.calls, [])
        await save.on_click(None)
        self.assertEqual(native.saved, '21:45')
        self.assertTrue(cancel.visible)
        self.assertTrue(save.disabled)
        self.assertIn('21:45', status.value)
        await choose.on_click(None)
        page.dialog.value = time(8, 5)
        await page.dialog.on_change(SimpleNamespace(control=page.dialog))
        self.assertEqual(native.saved, '21:45')
        self.assertFalse(save.disabled)
        await save.on_click(None)
        self.assertEqual(native.saved, '08:05')
        await cancel.on_click(None)
        self.assertEqual(native.saved, '')
        self.assertFalse(cancel.visible)

    async def test_permission_error_does_not_claim_success(self):
        native, page = Native(), Page()
        native.fail = True
        _, status, _, save, cancel, feedback, _ = reminder(native, page)
        await save.on_click(None)
        self.assertEqual(status.value, 'Lembrete desativado')
        self.assertIn('Permita', feedback.value)
        self.assertFalse(save.disabled)

    async def test_saved_reminder_reopens(self):
        native, page = Native('06:30'), Page()
        _, status, clock, save, cancel, _, _ = reminder(native, page)
        self.assertIn('06:30', status.value)
        self.assertEqual(clock.content.controls[0].value, '06:30')
        self.assertTrue(save.disabled)
        self.assertTrue(cancel.visible)

    def onboarding(self, dark=False, viewport=800):
        page = Page()
        page.height = viewport
        completed, done = [], []
        from services.settings import validate_name, validate_goal
        palette = SimpleNamespace(**{key: '#756587' for key in ('text','muted','accent','button_text','lavender','background','surface','track','pink_text','button_start','button_end')})
        ns = dict(ft=FakeFlet(), i18n=i18n, tr=i18n.tr,
                  get_palette=lambda dark: palette, load_dark_mode=lambda:dark,
                  get_settings=lambda: {'daily_goal_minutes':240, 'display_name':''},
                  complete_onboarding=lambda name, goal: completed.append((name, goal)),
                  validate_name=validate_name, validate_goal=validate_goal,
                  MIN_GOAL=15, MAX_GOAL=480, duration_label=lambda seconds:str(seconds),
                  sqlite3=__import__('sqlite3'))
        ns['ft'].Page = Page
        tree = ast.parse((ROOT/'screens/onboarding.py').read_text())
        translations = next(node for node in tree.body if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call))
        exec(compile(ast.Module(body=[translations], type_ignores=[]), 'onboarding translations', 'exec'), ns)
        view = get_function('screens/onboarding.py', 'onboarding_view', ns)(page, lambda:done.append(True))
        header, body, footer = view.content.content.controls
        counter = header.content.controls[0].controls[1]
        back = header.content.controls[1].controls[0]
        next_button = footer.content.controls[-1]
        def content():
            return body.content.controls[-1].content.controls
        content.hero = lambda: body.content.controls[0].content
        return completed, done, counter, back, next_button, content

    async def test_onboarding_explicit_choices_and_live_language(self):
        completed, done, counter, back, next_button, content = self.onboarding()
        self.assertTrue(next_button.disabled)
        await next_button.on_click(None)
        self.assertEqual(counter.value, '1 de 4')
        await content()[-1].controls[1].on_click(None)
        self.assertEqual(counter.value, '1 of 4')
        self.assertEqual(next_button.content.value, 'Get started')
        await content()[-1].controls[0].on_click(None)
        self.assertEqual(counter.value, '1 de 4')
        await next_button.on_click(None)
        self.assertEqual(counter.value, '2 de 4')
        await next_button.on_click(None)
        self.assertEqual(counter.value, '3 de 4')
        self.assertTrue(next_button.disabled)
        field = content()[2]
        field.value = '   '
        await field.on_change(SimpleNamespace(control=field))
        await next_button.on_click(None)
        self.assertEqual(counter.value, '3 de 4')
        field.value = '  Manu  '
        await field.on_change(SimpleNamespace(control=field))
        self.assertFalse(next_button.disabled)
        await next_button.on_click(None)
        self.assertEqual(counter.value, '4 de 4')
        self.assertTrue(next_button.disabled)
        await next_button.on_click(None)
        self.assertEqual(completed, [])
        await content()[2].controls[1].on_click(None)
        self.assertFalse(next_button.disabled)
        await back.on_click(None)
        self.assertEqual(content()[2].value, 'Manu')
        await next_button.on_click(None)
        self.assertFalse(next_button.disabled)
        await next_button.on_click(None)
        await next_button.on_click(None)
        self.assertEqual(completed, [('Manu',60)])
        self.assertEqual(done, [True])

    async def test_language_buttons_stable_in_both_languages(self):
        for dark in (False, True):
            _, _, counter, _, next_button, content = self.onboarding(dark=dark, viewport=640)
            def dimensions():
                buttons = content()[-1].controls
                return [(b.height, b.expand, b.content.content.controls[0].value,
                         b.content.content.controls[1].width, b.content.content.controls[1].content.opacity)
                        for b in buttons]
            self.assertEqual(dimensions(), [(54, True, 'Português', 20, 0), (54, True, 'English', 20, 0)])
            self.assertTrue(next_button.disabled)
            await content()[-1].controls[0].on_click(None)
            self.assertEqual(dimensions(), [(54, True, 'Português', 20, 1), (54, True, 'English', 20, 0)])
            await content()[-1].controls[1].on_click(None)
            self.assertEqual(dimensions(), [(54, True, 'Português', 20, 0), (54, True, 'English', 20, 1)])
            self.assertEqual(counter.value, '1 of 4')
            self.assertFalse(next_button.disabled)

    async def test_hero_svg_and_goal_card_dimensions(self):
        from xml.etree import ElementTree
        _, _, _, _, next_button, content = self.onboarding(viewport=600)
        def verify_hero():
            hero = content.hero()
            self.assertGreaterEqual(hero.height, 178)
            src = hero.controls[0].content.src
            ElementTree.fromstring(src)
            asset = hero.controls[1].content.src
            self.assertTrue((ROOT / 'assets' / asset).is_file())
            self.assertLess(hero.controls[1].content.height, hero.height)
        verify_hero()
        await content()[-1].controls[0].on_click(None)
        await next_button.on_click(None)
        verify_hero()
        await next_button.on_click(None)
        verify_hero()
        await content()[-1].on_click(None)
        verify_hero()
        def cards():
            return [(b.height, b.expand, b.content.content.controls[1].visible)
                    for b in content()[2].controls]
        self.assertEqual(cards(), [(84, True, False)] * 4)
        await content()[2].controls[2].on_click(None)
        self.assertEqual(cards(), [(84, True, False), (84, True, False), (84, True, True), (84, True, False)])

    async def test_onboarding_skip_name_and_custom_goal(self):
        completed, done, counter, back, next_button, content = self.onboarding()
        await content()[-1].controls[0].on_click(None)
        await next_button.on_click(None)
        await next_button.on_click(None)
        await content()[-1].on_click(None)
        self.assertEqual(counter.value, '4 de 4')
        self.assertTrue(next_button.disabled)
        await content()[-2].on_click(None)
        panel = content()[-1]
        self.assertTrue(panel.visible)
        slider = panel.content.controls[1]
        slider.value = 75
        await slider.on_change(SimpleNamespace(control=slider))
        self.assertTrue(next_button.disabled)
        await panel.content.controls[-1].on_click(None)
        self.assertFalse(next_button.disabled)
        await next_button.on_click(None)
        self.assertEqual(completed, [('',75)])
        self.assertEqual(done, [True])


if __name__ == '__main__':
    unittest.main()
