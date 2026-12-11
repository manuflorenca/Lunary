import ast
from html import unescape
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from services.privacy import policy_for, privacy_controls, UPDATED

ROOT = Path(__file__).resolve().parents[1]

class PrivacyTests(TestCase):
    def test_bilingual_policy(self):
        self.assertEqual(len(policy_for('pt-BR')), 8)
        self.assertEqual(len(policy_for('en')), 8)
        self.assertNotEqual(policy_for('pt-BR'), policy_for('en'))
        self.assertEqual(policy_for('unknown'), policy_for('pt-BR'))

    def test_public_copy_matches_app(self):
        doc = unescape((ROOT/'docs/privacy.html').read_text(encoding='utf-8'))
        for lang in ('pt-BR', 'en'):
            for heading, body in policy_for(lang):
                self.assertIn(heading, doc)
                self.assertIn(body, doc)
        self.assertIn(UPDATED, doc)

    def test_expand_collapse_both_languages(self):
        class Control:
            def __init__(self, *args, **kwargs):
                self.args = args
                self.__dict__.update(kwargs)
        ft = SimpleNamespace(Text=Control, Column=Control, TextButton=Control, FontWeight=SimpleNamespace(BOLD='bold'))
        colors = SimpleNamespace(TEXT_PRIMARY='primary', TEXT_SECONDARY='secondary')
        updates = []
        page = SimpleNamespace(update=lambda: updates.append(True))
        for language, label in [('pt-BR','Política de privacidade'),('en','Privacy policy')]:
            button, details = privacy_controls(ft,page,colors,language)
            self.assertEqual(button.args[0],label)
            self.assertFalse(details.visible)
            button.on_click(None)
            self.assertTrue(details.visible)
            self.assertEqual(len(details.controls),17)
            button.on_click(None)
            self.assertFalse(details.visible)
        self.assertEqual(len(updates),4)

    def test_preferences_integration(self):
        tree=ast.parse((ROOT/'screens/preferences.py').read_text(encoding='utf-8'))
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='privacy_controls']
        self.assertEqual(len(calls),1)
