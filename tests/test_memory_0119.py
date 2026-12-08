"""Verifica a paginação real do histórico com controles simulados."""
import ast
import asyncio
from datetime import date, timedelta
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from contextlib import closing
from tempfile import TemporaryDirectory
from unittest.mock import patch
from services import database, history

ROOT = Path(__file__).resolve().parents[1]


class HistoryPagingTests(unittest.TestCase):
    def setUp(self):
        today = date.today().isoformat()
        self.sessions = [dict(id=i, study_date=today, duration=60, subject='A' if i%2 else 'B') for i in range(45)]
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        guard = patch.object(database, "DB_PATH", Path(folder.name) / "lunary.db")
        guard.start()
        self.addCleanup(guard.stop)
        database.init_db()
        history.ensure_history_schema()
        self.created = []
        self.pagers = [(NS(), NS(), NS(), NS()) for _ in range(2)]
        self.ns = dict(get_history_page=self.get_page, date=date, timedelta=timedelta,
                       list_subjects=lambda **kw:[dict(id=1,name='A',color='a'),dict(id=2,name='B',color='b')],
                       applied_subject='all', applied_period='all', applied_date=None,
                       total_text=NS(),count_text=NS(), records_text=NS(),tr=lambda s:s,
                       duration_label=str,session_end=lambda s:s['id'],groupby=groupby,
                       pagination={'index':0}, HISTORY_PAGE_SIZE=20,pagers=self.pagers,
                       day_header=lambda day,total:('day',day,total),session_card=self.card,
                       LAVENDER='purple',ft=NS(Container=lambda **kw:('space',)),
                       empty_state=lambda has:('empty',has),cards=NS(),page=NS(update=lambda:None))
        tree=ast.parse((ROOT/'screens/history.py').read_text(encoding='utf8'))
        names={'render_sessions','move_page','previous_page','next_page'}
        nodes=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in names]
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'screens/history.py','exec'), self.ns)
    def get_page(self, *args, **kwargs):
        # A mesma consulta real da tela, com dados descartáveis dos testes.
        from datetime import datetime, timezone
        with closing(database.get_connection()) as db, db:
            db.execute("DELETE FROM study_sessions")
            for row in self.sessions:
                stamp = datetime.fromtimestamp(row['id'], timezone.utc).isoformat()
                db.execute("INSERT INTO study_sessions (id, subject, duration, mode, completed, study_date, created_at, updated_at) VALUES (?, ?, ?, 'Livre', 0, ?, ?, ?)",
                           (str(row['id']), row['subject'], row['duration'], row['study_date'], stamp, stamp))
        result = history.get_history_page(*args, **kwargs)
        for row in result['sessions']:
            row['id'] = int(row['id'])
        return result
    def card(self, session, color):
        self.created.append(session['id'])
        return ('session',session['id'],color)
    def render(self):
        self.created.clear()
        self.ns['render_sessions']()
        return self.ns['cards'].controls
    def test_bounded_controls_and_full_totals(self):
        controls=self.render()
        self.assertEqual(self.created,list(range(44,24,-1)))
        self.assertEqual(controls[0][2],2700)
        self.assertEqual(self.ns['total_text'].value,'2700')
        self.assertEqual(self.ns['records_text'].value,'45 registros')
        for bar,prev,label,nxt in self.pagers:
            self.assertTrue(bar.visible);self.assertTrue(prev.disabled);self.assertFalse(nxt.disabled)
            self.assertEqual(label.value,'Página 1 de 3')
    def test_navigation_replaces_cards_without_duplicate(self):
        self.render();self.created.clear()
        asyncio.run(self.ns['next_page'](None))
        self.assertEqual(self.created,list(range(24,4,-1)))
        self.assertEqual(len([c for c in self.ns['cards'].controls if c[0]=='session']),20)
        self.created.clear();asyncio.run(self.ns['next_page'](None))
        self.assertEqual(self.created,[4,3,2,1,0]);self.assertTrue(self.pagers[0][3].disabled)
        self.assertEqual(self.ns['cards'].controls[0][2],2700)
        self.created.clear();asyncio.run(self.ns['previous_page'](None))
        self.assertEqual(self.created,list(range(24,4,-1)))
    def test_delete_last_page_clamps_index(self):
        self.ns['pagination']['index']=2
        self.sessions[:]=self.sessions[:40]
        self.render();self.assertEqual(self.ns['pagination']['index'],1)
        self.assertEqual(len(self.created),20)
    def test_empty_hides_navigation(self):
        self.sessions.clear();self.ns['pagination']['index']=4
        self.assertEqual(self.render(),[('empty',False)])
        self.assertEqual(self.ns['pagination']['index'],0)
        self.assertFalse(self.pagers[0][0].visible)
    def test_filter_counts_and_daily_totals(self):
        self.ns['applied_subject']=1;controls=self.render()
        self.assertEqual(len(self.created),20)
        self.assertEqual(controls[0][2],22*60)
        self.assertEqual(self.ns['records_text'].value,'22 registros')
        self.ns['applied_period']='specific';self.ns['applied_date']=date.today()-timedelta(days=1)
        self.assertEqual(self.render(),[('empty',True)])
    def test_small_history_has_no_navigation(self):
        self.sessions[:]=self.sessions[:5];self.render()
        self.assertEqual(len(self.created),5)
        self.assertFalse(self.pagers[0][0].visible)
    def test_large_history_creates_only_twenty_cards(self):
        self.sessions[:]=[dict(id=i, study_date=date.today().isoformat(),duration=1,subject='A') for i in range(1000)]
        self.render(); self.assertEqual(len(self.created),20)
        self.assertEqual(self.ns['total_text'].value,'1000')
        self.assertEqual(self.pagers[0][2].value,'Página 1 de 50')

if __name__=='__main__': unittest.main()
