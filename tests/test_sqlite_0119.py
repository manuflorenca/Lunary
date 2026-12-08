"""Testes das consultas reais em um SQLite descartável."""
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from services import database, history, statistics


class SQLiteOptimizationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        guard = patch.object(database, 'DB_PATH', Path(folder.name) / 'lunary.db')
        guard.start()
        self.addCleanup(guard.stop)
        database.init_db()
        self.today = date.today()

    def add(self, rows):
        with closing(database.get_connection()) as db, db:
            db.executemany('''INSERT INTO study_sessions
                (id, subject, duration, mode, completed, study_date, created_at, updated_at, ended_at)
                VALUES (?, ?, ?, 'Livre', 0, ?, ?, ?, ?)''', rows)

    def row(self, key, subject='A', day=None, duration=60, stamp='2026-01-01T12:00:00+00:00', end=None):
        return (str(key), subject, duration, (day or self.today).isoformat(), stamp, stamp, end)

    def test_migration_keeps_existing_rows_and_is_repeatable(self):
        key = database.save_session('A', 120, 'Livre')
        history.ensure_history_schema()
        history.ensure_history_schema()
        with closing(database.get_connection()) as db:
            self.assertEqual(db.execute('SELECT duration FROM study_sessions WHERE id=?',(key,)).fetchone()[0],120)
            indexes = {r[1] for r in db.execute('PRAGMA index_list(study_sessions)')}
            self.assertIn('idx_sessions_subject_date', indexes)
            plan = db.execute('EXPLAIN QUERY PLAN SELECT COUNT(*) FROM study_sessions WHERE subject=? AND study_date BETWEEN ? AND ?',('A','2020-01-01','2030-01-01')).fetchall()
            self.assertIn('idx_sessions_subject_date', ' '.join(r[3] for r in plan))

    def test_migrated_schema_read_does_not_require_write_lock(self):
        history.ensure_history_schema()
        with closing(database.get_connection()) as writer, writer:
            writer.execute('BEGIN IMMEDIATE')
            with patch.object(database, 'sqlite3', database.sqlite3):
                self.assertEqual(history.get_history_page(0)['count'],0)

    def test_large_history_paginates_in_database(self):
        history.ensure_history_schema()
        self.add([self.row(f'{i:05d}', duration=1) for i in range(10000)])
        first = history.get_history_page(0)
        last = history.get_history_page(999)
        self.assertEqual((first['count'],first['total'],first['page_count']), (10000,10000,500))
        self.assertEqual(len(first['sessions']),20)
        self.assertEqual(len(last['sessions']),20)
        self.assertEqual(last['index'],499)
        self.assertFalse({r['id'] for r in first['sessions']} & {r['id'] for r in last['sessions']})
        self.assertEqual(first['daily_totals'],{self.today.isoformat():10000})

    def test_filters_and_day_totals(self):
        history.ensure_history_schema()
        self.add([self.row(i, 'A', self.today-timedelta(days=i), 10) for i in range(35)] + [self.row('other', 'B', duration=700)])
        for period, expected in [('today',1),('week',7),('month',30),('all',35)]:
            result=history.get_history_page(0, subject='A', filter_subject=True, period=period, today=self.today)
            self.assertEqual((result['count'],result['total']),(expected,expected*10))
        result=history.get_history_page(0, period='specific', specific_date=self.today)
        self.assertEqual(result['total'],710)
        self.assertEqual(result['daily_totals'],{self.today.isoformat():710})
        result=history.get_history_page(0, subject=None, filter_subject=True)
        self.assertEqual(result['count'],0)
        self.assertTrue(result['has_sessions'])

    def test_timestamp_order_offsets_and_microseconds(self):
        history.ensure_history_schema()
        self.add([self.row('a',stamp='2026-01-01T15:00:00+03:00'), self.row('b',stamp='2026-01-01T12:00:00.000001+00:00'), self.row('c',stamp='2026-01-01T08:00:00-05:00'), self.row('d',stamp='2026-01-01T17:00:00+00:00',end='2026-01-01T10:00:00+00:00')])
        self.assertEqual([r['id'] for r in history.get_history_page(0)['sessions']], ['c','b','a','d'])

    def test_statistics_use_only_requested_period(self):
        history.ensure_history_schema()
        self.add([self.row('today',duration=42),self.row('old',day=self.today-timedelta(days=400),duration=1000),self.row('future',day=self.today+timedelta(days=1),duration=50)])
        with patch.object(statistics,'get_history_sessions', wraps=history.get_history_sessions) as query:
            stats=statistics.get_statistics('Dia')
            query.assert_called_once_with(self.today,self.today)
        self.assertEqual((stats['count'],stats['total']),(1,42))

    def test_daily_aggregation_matches_history(self):
        history.ensure_history_schema()
        yesterday=self.today-timedelta(days=1)
        self.add([self.row('a',duration=10),self.row('b',subject='B',duration=20),self.row('c',day=yesterday,duration=15)])
        self.assertEqual(database.get_daily_totals(),{self.today.isoformat():30,yesterday.isoformat():15})

if __name__=='__main__': unittest.main()
