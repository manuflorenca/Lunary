from calendar import monthrange
"""Real SQLite data and Flet handlers, isolated from the user's history."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch, Mock

import flet as ft
from screens import statistics as screen
from services import database, history, recovery, statistics, subjects, wardrobe
from services.study_chart import chart_step


class ActivityTests(IsolatedAsyncioTestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.today = date.today()
        self.page = SimpleNamespace(theme_mode=ft.ThemeMode.LIGHT, width=320, fonts={}, update=Mock())
        db = patch.object(database, 'DB_PATH', Path(folder.name) / 'history.db')
        db.start()
        self.addCleanup(db.stop)
        database.init_db()
        subjects.init_subjects()
        wardrobe.init_wardrobe()
        history.ensure_history_schema()
        recovery.init_recovery()
        self.subject = subjects.list_subjects()[0]

    def days(self):
        return dict(pair for week in statistics.activity_weeks(self.today) for pair in week)

    def panel(self):
        return screen.statistics_view(self.page).controls[-1].content.controls

    def test_no_activity_and_future_dates(self):
        days = self.days()
        self.assertEqual(len(days), 84)
        self.assertEqual(min(days).weekday(), 0)
        self.assertEqual(max(days).weekday(), 6)
        self.assertTrue(all(v == (0 if day <= self.today else None) for day, v in days.items()))
        self.assertEqual(statistics.get_statistics("Semana")["values"], [0]*7)
        panel = self.panel()
        self.assertIsInstance(panel[3].content.controls[0], ft.Image)

    def test_intensities_and_scale(self):
        values = [0, 1, 1799, 1800, 3599, 3600, 7199, 7200, 86400]
        self.assertEqual(list(map(statistics.activity_level, values)), [0,1,1,2,2,3,3,4,4])
        for seconds in (1800, 28800, 86400):
            self.assertGreaterEqual(4 * chart_step([seconds]), seconds)
        self.assertEqual(statistics.exact_duration(360001), "100h 00m 01s")

    def test_overnight_pause_and_manual_record_not_duplicated(self):
        yesterday = self.today - timedelta(days=1)
        start = datetime.combine(yesterday, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=23)
        with patch.object(recovery, "_local", return_value=start.isoformat()):
            key = recovery.start_checkpoint(self.subject["id"], self.subject["name"], "Livre", phase="free")
        recovery.checkpoint(key, 28800, running=False)
        self.assertEqual(self.days()[self.today], 0)
        recovery.finish_checkpoint(key, 28800)
        recovery.finish_checkpoint(key, 28800)
        database.save_session(self.subject["name"], 67, "Manual")
        before = history.get_history_sessions()
        for _ in range(2):
            days = self.days()
            self.assertEqual(days[yesterday], 3600)
            self.assertEqual(days[self.today], 25267)
            self.assertEqual(sum(x or 0 for x in days.values()), 28867)
            self.assertEqual(statistics.get_statistics("Semana")["values"],
                             [x or 0 for _, x in statistics.activity_weeks(self.today)[-1]])
            self.panel()
        self.assertEqual(before, history.get_history_sessions())

    async def test_month_navigation_selection_and_theme(self):
        self.page.theme_mode = ft.ThemeMode.DARK
        database.save_session(self.subject["name"], 5401, "Manual")
        calendar = self.panel()[2].content.controls
        previous, title, following = calendar[1].controls
        grid, detail = calendar[2], calendar[-1].content
        self.assertTrue(following.disabled)
        self.assertIn("1h 30m 01s", detail.value)
        before = title.value
        await previous.on_click(None)
        self.assertNotEqual(title.value, before)
        self.assertFalse(following.disabled)
        cell = next(c for row in grid.controls[1:] for c in row.controls if c.data is not None)
        await cell.on_click(None)
        self.assertIn("0s", detail.value)
        self.assertIsNotNone(cell.content.border)
        await following.on_click(None)
        self.assertIn("1h 30m 01s", detail.value)
        self.assertEqual(title.value, before)
        self.assertTrue(following.disabled)
        days = [c for row in grid.controls[1:] for c in row.controls if c.data is not None]
        self.assertEqual(len(days), monthrange(self.today.year, self.today.month)[1])
        self.assertTrue(all(c.on_click is None for c in days if c.data > self.today))
        self.assertTrue(all(len(row.controls) == 7 for row in grid.controls))

    async def test_weekly_bars_use_actual_seconds_and_handle_taps(self):
        database.save_session(self.subject["name"], 28805, "Manual")
        chart = self.panel()[0].content.controls[1].controls
        axis, plot = chart[2].controls
        bars = plot.content.controls[-1].content.controls
        self.assertEqual(len(bars), 7)
        self.assertEqual(len(axis.controls), 5)
        for index, bar in enumerate(bars):
            fill = bar.content.controls[1].controls[0]
            self.assertEqual(fill.visible, index == self.today.weekday())
            self.assertLessEqual(fill.height, 126)
            await bar.on_click(None)
            self.assertEqual(chart[3].content.controls[1].value,
                             "8h 00m 05s" if index == self.today.weekday() else "0s")

    def test_month_lengths_leap_year_six_weeks_and_old_records(self):
        today = date(2026, 12, 22)
        history.save_history_session(self.subject["id"], 3601, "29/02/2024", "10:30")
        for year, month, count, weeks in ((2024, 2, 29, 5), (2021, 2, 28, 4),
                                         (2026, 12, 31, 5), (2026, 8, 31, 6),
                                         (2026, 4, 30, 5)):
            with self.subTest(year=year, month=month):
                grid = statistics.month_activity(date(year, month, 1), today)
                self.assertEqual(len(grid), weeks)
                self.assertTrue(all(len(row) == 7 for row in grid))
                dates = [day for row in grid for day, time in row if day]
                self.assertEqual([d.day for d in dates], list(range(1, count + 1)))
                for row in grid:
                    for column, (d, seconds) in enumerate(row):
                        if d:
                            self.assertEqual(d.weekday(), column)
                        if d is None or d > today:
                            self.assertIsNone(seconds)
        leap = dict(cell for row in statistics.month_activity(date(2024, 2, 1), today)
                    for cell in row if cell[0])
        self.assertEqual(leap[date(2024, 2, 29)], 3601)

    async def test_all_dashboard_filters_keep_real_chart_and_calendar(self):
        database.save_session(self.subject["name"], 8, "Manual")
        change = Mock()
        view = screen.statistics_view(self.page, on_period_change=change)
        filters = view.controls[1].content
        for index, name in ((0, "Dia"), (1, "Semana"), (2, "Mês"), (3, "Ano")):
            await filters.controls[index].on_click(None)
            change.assert_called_with(name)
            panel = view.controls[-1].content.controls
            chart = panel[0].content.controls[1].controls
            axis, plot = next(row.controls for row in chart if isinstance(row, ft.Row)
                              and isinstance(row.controls[0], ft.Stack))
            bars = plot.content.controls[-1].content.controls
            self.assertEqual(len(bars), len(statistics.get_statistics(name)["values"]))
            self.assertEqual(len(axis.controls), 5)
            self.assertIsNotNone(panel[2].content.controls[2].controls[1])
