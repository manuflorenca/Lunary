"""Validação das melhorias de prioridade média da 0.1.20, sem runtime gráfico."""
import ast
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, IsolatedAsyncioTestCase
from unittest.mock import patch
from services import achievements, i18n

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'Pequenos passos': 10, 'Florescendo': 90000, 'Órbita constante': 14, 'Universo de dedicação': 30, 'Mestre do tempo': 25, 'Exploradora do saber': 5, 'Chuva de estrelas': 100, 'Além da Lua': 900000, 'Horizontes infinitos': 1800000, 'Uma jornada lunar': 3600000}
ORIGINAL = {'Primeiros passos', 'Ao luar', 'Constelação', 'Mente curiosa', 'Ritual de foco', 'Rotina constante', 'Estudante dedicada', 'Primeiro foco', 'Estrela lunar', 'Brilho lunar'}

def by_name(rows):
    return {b['name']:b for b in achievements.calculate_achievements(rows)['badges']}

def row(day=None, duration=60, subject='A', mode='Livre', completed=0):
    return dict(study_date=(day or date(2026,1,1)).isoformat(), duration=duration, subject=subject, mode=mode, completed=completed)

class MediumTests(TestCase):
    def test_twenty_unique_badges(self):
        badges=by_name([])
        self.assertEqual(set(badges), ORIGINAL | set(EXPECTED))
        self.assertEqual(len(badges),20)
        self.assertTrue(all(not b['unlocked'] for b in badges.values()))
        self.assertEqual({k:badges[k]['target'] for k in EXPECTED},EXPECTED)

    def test_count_thresholds(self):
        for name,target in [('Pequenos passos',10),('Chuva de estrelas',100)]:
            self.assertFalse(by_name([row() for _ in range(target-1)])[name]['unlocked'])
            self.assertTrue(by_name([row() for _ in range(target)])[name]['unlocked'])

    def test_total_time_thresholds(self):
        for name in ('Florescendo','Além da Lua','Horizontes infinitos','Uma jornada lunar'):
            target=EXPECTED[name]
            self.assertFalse(by_name([row(duration=target-1)])[name]['unlocked'])
            self.assertTrue(by_name([row(duration=target)])[name]['unlocked'])

    def test_streak_uses_unique_consecutive_days(self):
        start=date(2026,1,1)
        for name,target in [('Órbita constante',14),('Universo de dedicação',30)]:
            rows=[row(start+timedelta(days=i)) for i in range(target)]
            self.assertFalse(by_name(rows[:-1]+[rows[0]])[name]['unlocked'])
            self.assertTrue(by_name(rows)[name]['unlocked'])

    def test_focus_and_subjects(self):
        rows=[row(subject=chr(65+i),mode='Pomodoro',completed=1) for i in range(5)]
        self.assertTrue(by_name(rows)['Exploradora do saber']['unlocked'])
        self.assertFalse(by_name(rows[:-1]+[row(subject=' a ')])['Exploradora do saber']['unlocked'])
        focus=[row(mode='Pomodoro',completed=1) for _ in range(24)]
        self.assertFalse(by_name(focus+[row(mode='Pomodoro',completed=0)])['Mestre do tempo']['unlocked'])
        self.assertTrue(by_name(focus+[row(mode='Pomodoro',completed=1)])['Mestre do tempo']['unlocked'])

    def test_art_exists_and_translations(self):
        from PIL import Image
        tree=ast.parse((ROOT/'services/achievement_art.py').read_text())
        mapping=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BADGE_ART' for t in n.targets)))
        self.assertEqual(set(mapping),set(by_name([])))
        self.assertEqual(len({v[0] for v in mapping.values()}),20)
        with patch.object(i18n,'LANGUAGE','en'):
            for name,b in by_name([]).items():
                if name not in EXPECTED: continue
                with Image.open(ROOT/'assets/achievements'/f'{mapping[name][0]}.png') as im:
                    self.assertEqual(im.size,(256,256)); im.verify()
                self.assertNotEqual(i18n.tr(name),name)
                self.assertNotEqual(i18n.tr(b['description']),b['description'])
            self.assertEqual(i18n.tr('0/10 sessões'),'0/10 sessions')

    def test_only_pencil_opens_profile_editor(self):
        tree=ast.parse((ROOT/'screens/profile.py').read_text())
        handlers=[n for n in ast.walk(tree) if isinstance(n,ast.keyword) and n.arg=='on_click' and isinstance(n.value,ast.Name) and n.value.id=='edit_profile']
        self.assertEqual(len(handlers),1)

class InstagramTests(IsolatedAsyncioTestCase):
    async def test_link_and_error_feedback(self):
        calls=[]
        class Launcher:
            async def launch_url(self,url):
                calls.append(url)
                return len(calls)==1
        node=next(n for n in ast.walk(ast.parse((ROOT/'screens/preferences.py').read_text())) if isinstance(n,ast.AsyncFunctionDef) and n.name=='open_instagram')
        feedback=SimpleNamespace(visible=True,value='')
        ns=dict(ft=SimpleNamespace(UrlLauncher=Launcher),link_feedback=feedback,page=SimpleNamespace(update=lambda:None),tr=lambda v:v)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'instagram','exec'),ns)
        await ns['open_instagram'](None)
        self.assertFalse(feedback.visible)
        await ns['open_instagram'](None)
        self.assertTrue(feedback.visible)
        self.assertEqual(calls,['https://www.instagram.com/manuflorenca/']*2)
