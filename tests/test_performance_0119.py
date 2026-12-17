"""Testes do relógio monotônico e do loop real, sem runtime gráfico."""
import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace
import sqlite3
import unittest
from unittest.mock import patch

from services.timer import StudyTimer

ROOT = Path(__file__).resolve().parents[1]


class TimerTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.clock = patch('services.timer.time.monotonic', lambda: self.now)
        self.clock.start()
        self.addCleanup(self.clock.stop)
        self.timer = StudyTimer()
        self.timer.start()

    def test_next_second(self):
        self.now += .25
        self.assertAlmostEqual(self.timer.next_tick_delay(0), .75)
        self.now += .75
        self.assertEqual(self.timer.elapsed(), 1)
        self.assertEqual(self.timer.next_tick_delay(1), 1)

    def test_processing_crossed_boundary(self):
        self.now += 1.3
        self.assertEqual(self.timer.next_tick_delay(0), 0)
        self.assertAlmostEqual(self.timer.next_tick_delay(1), .7)

    def test_pause_resume_preserves_fraction(self):
        self.now += 2.25
        self.timer.pause()
        self.now += 100
        self.assertEqual(self.timer.elapsed(), 2)
        self.timer.start()
        self.assertAlmostEqual(self.timer.next_tick_delay(2), .75)
        self.now += .75
        self.assertEqual(self.timer.elapsed(), 3)

    def test_delayed_wakeup_does_not_lose_time(self):
        self.now += 67.5
        self.assertEqual(self.timer.elapsed(), 67)
        self.assertAlmostEqual(self.timer.next_tick_delay(67), .5)
        self.timer.reset()
        self.assertEqual(self.timer.elapsed(), 0)

    def run_focus_loop(self, limit, delayed=False, study=True, cancel=False):
        node = next(n for n in ast.walk(ast.parse((ROOT/'screens/focus.py').read_text()))
                    if isinstance(n, ast.AsyncFunctionDef) and n.name == 'update_timer')
        calls = dict(sleeps=[], checkpoints=[], finished=[], progress=[], updates=[])
        async def sleep(seconds):
            calls['sleeps'].append(seconds)
            self.now += 12.0 if delayed and len(calls['sleeps']) == 1 else seconds
            if cancel:
                ns['task_id'] += 1
        ns = dict(active=True, focus_visible=None, clock=SimpleNamespace(update=lambda: calls["updates"].append(1)), background=False, timer=self.timer, task_id=1, recovery_id='id' if study else None,
                  phase_limit=lambda: limit, finish_phase=calls['finished'].append,
                  CHECKPOINT_SECONDS=5, checkpoint=lambda key, seconds: calls['checkpoints'].append(seconds),
                  phase_kind=lambda: 'focus' if study else 'short',
                  set_live_progress=lambda seconds, active: calls['progress'].append(seconds),
                  refresh_clock=lambda: None, page=SimpleNamespace(update=lambda: calls['updates'].append(1)),
                  asyncio=SimpleNamespace(sleep=sleep), sqlite3=sqlite3)
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'focus.py', 'exec'), ns)
        asyncio.run(ns['update_timer'](1))
        return calls

    def test_actual_loop_one_wakeup_per_second(self):
        c = self.run_focus_loop(16)
        self.assertEqual(c['sleeps'], [1.0]*16)
        self.assertEqual(c['checkpoints'], [5, 10, 15])
        self.assertEqual(c['finished'], ['advance'])
        self.assertEqual(c['progress'], list(range(16)))

    def test_actual_loop_delayed_wakeup(self):
        c = self.run_focus_loop(16, delayed=True)
        self.assertEqual(c['checkpoints'], [12])
        self.assertEqual(c['finished'], ['advance'])
        self.assertEqual(self.timer.elapsed(), 16)

    def test_break_not_saved(self):
        c = self.run_focus_loop(6, study=False)
        self.assertEqual(c['checkpoints'], [])
        self.assertEqual(c['progress'], [])
        self.assertEqual(c['finished'], ['advance'])

    def test_old_task_stops_after_invalidation(self):
        c = self.run_focus_loop(None, cancel=True)
        self.assertEqual(c['sleeps'], [1.0])
        self.assertEqual(c['finished'], [])


if __name__ == '__main__':
    unittest.main()
