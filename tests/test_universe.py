"""Coleção local com o SQLite e as telas reais, sem tocar no perfil em uso."""
import asyncio
from contextlib import closing
from datetime import date, timedelta
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import flet as ft
import test_backup_0118 as fixtures
from screens.achievements import achievements_view
from screens.profile import profile_view
from services import backup, celebrations, database, lunar_collection as store, recovery, settings
from services import universe as u, wardrobe
from services.data_management import manage_data
from services.pomodoro import PomodoroCycle


def by_id(data):
    return {b['id']: b for b in data['badges']}


class UniverseTests(unittest.TestCase):
    def setUp(self):
        fixtures.BackupTests.setUp(self)
        with closing(database.get_connection()) as db, db:
            db.execute('DELETE FROM study_sessions')
        self.page = SimpleNamespace(theme_mode=ft.ThemeMode.LIGHT, width=320, height=640,
                                    fonts={}, update=Mock(), show_dialog=Mock(), pop_dialog=Mock())

    def add(self, seconds, day, mode='Manual', completed=False):
        key = database.save_session(self.subject['name'], seconds, mode, completed)
        with closing(database.get_connection()) as db, db:
            db.execute('UPDATE study_sessions SET study_date=? WHERE id=?', (str(day), key))

    def read(self, day):
        with closing(database.get_connection()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            return u.evaluate(db, day)

    def test_empty(self):
        data = u.get_universe()
        self.assertEqual(len(by_id(data)), 32)
        self.assertFalse(celebrations.entries(data))
        self.assertEqual(len(data['week']), 3)
        self.assertEqual(len(data['month']), 3)
        self.assertEqual(data['history'], [])
        self.assertFalse(any(b['value'] for b in data['badges'] + data['week'] + data['month']))

    def test_upgrade_existing_history(self):
        for i in range(10):
            self.add(3600, date(2020, 1, 1) + timedelta(days=i))
        with closing(database.get_connection()) as db, db:
            db.execute('DROP TABLE lunar_awards')
            db.execute('DROP TABLE lunar_profile')
        database.init_db()
        database.init_db()
        data = u.get_universe()
        self.assertEqual(data['total'], 36000)
        for key in ['start', 'paw', 'moon', 'hours5', 'star', 'days7', 'constellation', 'steps_10', 'manual']:
            self.assertTrue(by_id(data)[key]['unlocked'], key)
        self.assertFalse(by_id(data)['bloom_25']['unlocked'])
        self.assertEqual(data, u.get_universe())

    def test_time_thresholds(self):
        for hours, key in [(1,'moon'), (5,'hours5'), (10,'star'), (25,'bloom_25'),
                           (50,'stellar'), (100,'trophy'), (250,'beyond_250')]:
            self.add(hours*3600-1-database.get_total_duration(), date.today())
            self.assertFalse(by_id(u.get_universe())[key]['unlocked'])
            self.add(1, date.today())
            self.assertTrue(by_id(u.get_universe())[key]['unlocked'])

    def test_distinct_days_and_streak(self):
        for day in (1, 1, 3, 5):
            self.add(300, date(2024, 2, day))
        badges = by_id(self.read(date(2024, 2, 5)))
        self.assertTrue(badges['days3']['unlocked'])
        self.assertFalse(badges['calendar']['unlocked'])
        self.add(300, date(2024, 2, 4))
        self.assertTrue(by_id(u.get_universe())['calendar']['unlocked'])

    def test_goal_modes_and_pomodoro_completion(self):
        settings.save_daily_goal(15)
        for mode in ('Livre', 'Contínuo', 'Pomodoro'):
            database.save_session(self.subject['name'], 300, mode)
        b = by_id(u.get_universe())
        self.assertTrue(all(b[k]['unlocked'] for k in ('goal','modes','free')))
        self.assertFalse(b['first_focus']['unlocked'])
        for _ in range(20):
            database.save_session(self.subject['name'], 100, 'Pomodoro', True)
        data = u.get_universe()
        self.assertTrue(by_id(data)['focus20']['unlocked'])
        self.assertTrue(data['week'][2]['unlocked'])
        self.assertFalse(by_id(data)['cycle']['unlocked'])

    def test_overnight_recovery_retry_and_pause(self):
        with patch.object(recovery, '_local', return_value='2024-03-31T23:30:00+00:00'):
            key = recovery.start_checkpoint(self.subject['id'], self.subject['name'], 'Livre', phase='free')
        recovery.checkpoint(key, 3600, running=False)
        self.assertEqual(u.get_universe()['total'], 0)
        self.assertEqual(recovery.recover_interrupted(), 1)
        self.assertEqual(recovery.recover_interrupted(), 0)
        self.assertTrue(recovery.finish_checkpoint(key, 3600))
        data = self.read(date(2024, 4, 1))
        self.assertEqual(data['week'][0]['value'], 1800)
        self.assertEqual(data['month'][0]['value'], 1800)
        self.assertEqual(data['total'], 3600)
        self.assertEqual(by_id(data)['steps_10']['value'], 1)
        self.assertTrue(by_id(data)['long']['unlocked'])

    def test_week_year_rollover_and_history(self):
        monday = date(2024, 12, 30)
        for i in range(4):
            self.add(2700, monday+timedelta(days=i), 'Pomodoro', True)
        sunday = monday + timedelta(days=6)
        data = self.read(sunday)
        self.assertEqual(data['week'][0]['start'], monday)
        self.assertEqual(data['week'][0]['end'], sunday)
        self.assertTrue(all(b['unlocked'] for b in data['week']))
        self.assertEqual(self.read(sunday), data)
        after = self.read(sunday + timedelta(days=1))
        self.assertEqual(len(after['history']), 3)
        self.assertFalse(any(b['value'] for b in after['week']))

    def test_month_boundaries(self):
        for year, month, days in [(2024,2,29), (2025,2,28), (2025,4,30), (2025,12,31)]:
            self.assertEqual(u.end_of(date(year,month,1),'month'), date(year,month,days))

    def test_month_history(self):
        for i in range(12):
            self.add(4500, date(2024, 2, 1+2*i))
        data = self.read(date(2024, 2, 29))
        self.assertTrue(all(b['unlocked'] for b in data['month']))
        after = self.read(date(2024, 3, 1))
        self.assertEqual(sum(b['id'].startswith('month:') for b in after['history']), 3)
        self.assertEqual(after['month'][0]['value'], 0)

    def test_season_disabled_then_expired(self):
        event = u.SEASONS['festival_demo']
        self.add(3600, event['start'] - timedelta(days=1))
        self.assertNotIn('festival_demo', by_id(self.read(event['start'])))
        with patch.dict(event, enabled=True):
            self.assertEqual(by_id(self.read(event['start']))['festival_demo']['value'], 0)
            self.add(3600, event['end'])
            self.assertTrue(by_id(self.read(event['end']))['festival_demo']['unlocked'])
        store.equip_title('festival_demo')
        after = self.read(event['end'] + timedelta(days=1))
        self.assertEqual(after['title'], 'festival_demo')
        self.assertIn('festival_demo', by_id(after))

    def test_titles_and_wardrobe_preserved(self):
        with self.assertRaises(ValueError):
            store.equip_title('paw')
        with self.assertRaises(ValueError):
            wardrobe.equip_accessory('bow')
        database.save_session(self.subject['name'], 3600, 'Manual')
        self.assertEqual(u.get_universe()['title'], '')
        self.assertEqual(wardrobe.get_wardrobe()['equipped'], 'none')
        store.equip_title('paw')
        wardrobe.equip_accessory('bow')
        with closing(database.get_connection()) as db, db:
            db.execute('DELETE FROM study_sessions')
        self.assertTrue(by_id(u.get_universe())['outfit']['unlocked'])
        self.assertEqual(wardrobe.get_wardrobe()['equipped'], 'bow')
        wardrobe.equip_accessory('none')
        self.assertEqual(wardrobe.get_wardrobe()['equipped'], 'none')
        wardrobe.equip_accessory('bow')
        self.assertEqual(u.get_universe()['title'], 'paw')
        store.equip_title('')
        self.assertEqual(u.get_universe()['title'], '')

    def test_backup_roundtrip_legacy_and_delete(self):
        database.save_session(self.subject['name'], 3600, 'Livre')
        u.get_universe()
        store.equip_title('paw')
        wardrobe.equip_accessory('bow')
        raw = backup.export_backup()
        manage_data('delete', study_active=False, confirmation='APAGAR')
        self.assertFalse(u.get_universe()['titles'])
        self.assertIn('sucesso', fixtures.BackupTests.restore(self, raw))
        self.assertEqual(u.get_universe()['title'], 'paw')
        self.assertEqual(wardrobe.get_wardrobe()['equipped'], 'bow')
        legacy = json.loads(raw)
        del legacy['universe']
        self.assertIn('sucesso', fixtures.BackupTests.restore(self, json.dumps(legacy).encode()))
        self.assertEqual(u.get_universe()['title'], 'paw')

    def test_invalid_backup(self):
        doc = json.loads(backup.export_backup())
        for key in ('invalid', 'week:2024-01-02:days', 'month:2024-02-01:unknown'):
            doc['universe']['awards'] = {key: '2024-01-01'}
            with self.assertRaises(ValueError):
                backup.decode_backup(json.dumps(doc).encode())
        doc['universe'] = dict(title='paw', awards={})
        with self.assertRaises(ValueError):
            backup.decode_backup(json.dumps(doc).encode())

    def test_cycle_and_grouped_celebration(self):
        cycle = PomodoroCycle(cycles=1)
        cycle.advance(completed=True)
        cycle.advance(completed=False)
        self.assertFalse(cycle.all_completed)
        before = celebrations.snapshot()
        database.save_session(self.subject['name'], 3600, 'Livre')
        self.assertTrue(celebrations.celebrate_new(self.page, before))
        self.page.show_dialog.assert_called_once()
        self.assertIsInstance(self.page.show_dialog.call_args.args[0], ft.BottomSheet)
        celebrations.celebrate_new(self.page, celebrations.snapshot())
        self.page.show_dialog.assert_called_once()
        celebrations.recognize_cycle(self.page)
        celebrations.recognize_cycle(self.page)
        self.assertEqual(self.page.show_dialog.call_count, 2)
        self.assertTrue(by_id(u.get_universe())['cycle']['unlocked'])

    def test_views_and_navigation_during_focus(self):
        key = recovery.start_checkpoint(self.subject['id'], self.subject['name'], 'Livre', phase='free')
        recovery.checkpoint(key, 500)
        for theme in [ft.ThemeMode.LIGHT, ft.ThemeMode.DARK]:
            self.page.theme_mode = theme
            view = achievements_view(self.page, Mock())
            tabs, body = view.controls[1:3]
            asyncio.run(body.controls[-1].controls[0].on_click(None))
            self.assertIsInstance(self.page.show_dialog.call_args.args[0], ft.AlertDialog)
            for tab in list(tabs.controls):
                asyncio.run(tab.on_click(None))
                self.assertTrue(body.controls)
            self.assertIsInstance(profile_view(self.page, Mock(), Mock()), ft.Column)
        self.assertEqual(database.get_total_duration(), 0)
        recovery.finish_checkpoint(key, 600)
        self.assertEqual(database.get_total_duration(), 600)

    def test_real_timer_complete_vs_skipped_break(self):
        from screens.focus import focus_view
        from services import preferences
        from services.timer import StudyTimer
        from test_stability import actions

        self.page.run_task = Mock()
        preferences.save_preference('cycles', 1)
        clock = [0]
        with patch('screens.focus.StudyTimer', return_value=StudyTimer(lambda: clock[0])):
            view, *_, read = focus_view(self.page, ambient=Mock())
        click = {a.__name__: a for a in actions(view) if hasattr(a, '__name__')}

        async def run(skip):
            for rest in (False, True):
                if rest and skip:
                    await click['skip_break'](None)
                    return
                await click['toggle_timer'](None)
                clock[0] += read().target
                await click['toggle_timer'](None)

        asyncio.run(run(True))
        self.assertFalse(by_id(u.get_universe())['cycle']['unlocked'])
        first = database.get_total_duration()
        asyncio.run(run(False))
        self.assertTrue(by_id(u.get_universe())['cycle']['unlocked'])
        self.assertEqual(database.get_total_duration(), 2*first)

    def test_all_symbols_and_rarities(self):
        from xml.etree import ElementTree
        from services.achievement_art import badge_image
        from services.insignia_art import DESIGNS, FRAMES, design_key
        data = u.get_universe()
        self.assertEqual({b['rarity'] for b in data['badges']}, set(u.RARITIES))
        all_items = data['badges'] + data['week'] + data['month']
        self.assertEqual({design_key(b['id']) for b in all_items} | set(u.SEASONS), set(DESIGNS))
        self.assertGreaterEqual(len({DESIGNS[b['id']][0] for b in data['badges']}), 10)
        drawings = set()
        for b in all_items + [dict(id='festival_demo', rank=3, unlocked=False)]:
            self.assertIn(DESIGNS[design_key(b['id'])][0], FRAMES)
            locked = badge_image(b).src
            unlocked = badge_image(dict(b, unlocked=True)).src
            self.assertNotEqual(locked, unlocked)
            for svg in [locked, unlocked]:
                self.assertTrue(ElementTree.fromstring(svg).tag.endswith('svg'))
                self.assertNotIn('href=', svg)
            drawings.add(unlocked)
        self.assertEqual(len(drawings), 39)

    def test_one_unlock_same_art_and_close_during_study(self):
        from services.achievement_art import badge_image
        key = recovery.start_checkpoint(self.subject['id'], self.subject['name'], 'Livre', phase='free')
        recovery.checkpoint(key, 500)
        for theme in [ft.ThemeMode.LIGHT, ft.ThemeMode.DARK]:
            self.page.theme_mode = theme
            b = dict(by_id(u.get_universe())['moon'], unlocked=True)
            english = theme == ft.ThemeMode.DARK
            with patch('services.i18n.LANGUAGE', 'en' if english else 'pt-BR'), \
                    patch.object(ft.BottomSheet, 'update') as update:
                celebrations.show_celebration(self.page, [], [b])
                dialog = self.page.show_dialog.call_args.args[0]
                dialog.open = True
                self.assertIsInstance(dialog, ft.BottomSheet)
                self.assertTrue(dialog.scrollable)
                self.assertTrue(dialog.fullscreen)
                front = dialog.content.content.controls[-1].content
                scroll, button = front.content.content.content.controls
                body = scroll.controls
                self.assertEqual(scroll.scroll, ft.ScrollMode.AUTO)
                self.assertIn('luna_', body[7].src)
                self.assertEqual(button.content.value, celebrations.tr('Continuar minha jornada'))
                self.assertEqual(body[2].controls[1].controls[0].content.src, badge_image(b).src)
                self.assertEqual(body[4].value, 'By moonlight' if english else 'Ao luar')
                self.assertEqual(body[5].value, celebrations.tr(b['description']))
                self.assertIn(celebrations.tr('Laço rosa'), body[6].content.value)
                asyncio.run(button.on_click(None))
                self.assertFalse(dialog.open)
                update.assert_called_once()
        self.assertEqual(wardrobe.get_wardrobe()['equipped'], 'none')
        self.assertEqual(database.get_total_duration(), 0)
        self.assertTrue(recovery.finish_checkpoint(key, 610))
        self.assertEqual(database.get_total_duration(), 610)

    def test_retry_and_reopen_have_no_duplicate_modal(self):
        before = celebrations.snapshot()
        database.save_session(self.subject['name'], 36000, 'Livre')
        self.assertTrue(celebrations.celebrate_new(self.page, before))
        dialog = self.page.show_dialog.call_args.args[0]
        self.assertIsInstance(dialog, ft.BottomSheet)
        front = dialog.content.content.controls[-1].content
        scroll, button = front.content.content.content.controls
        self.assertGreater(len(scroll.controls), 10)
        self.assertIsNotNone(button.on_click)
        self.assertFalse(celebrations.celebrate_new(self.page, before))
        database.init_db()
        self.assertFalse(celebrations.celebrate_new(self.page, celebrations.snapshot()))
        self.page.show_dialog.assert_called_once()
        self.assertEqual(u.get_universe()['title'], '')
        self.assertEqual(wardrobe.get_wardrobe()['equipped'], 'none')

    def test_historical_grants_are_silent_and_preview_is_read_only(self):
        self.add(3600, date(2020, 1, 1))
        previous = celebrations.snapshot()
        self.assertIn('moon', previous[1])
        celebrations.celebrate_new(self.page, previous)
        self.page.show_dialog.assert_not_called()
        before = backup.decode_backup(backup.export_backup())
        celebrations.preview_celebration(self.page)
        self.assertEqual(backup.decode_backup(backup.export_backup()), before)

    def test_animation_respects_accessibility(self):
        from unittest.mock import AsyncMock
        self.page.services = [ft.SemanticsService()]
        self.page.run_task = Mock()
        for reduced in (False, True):
            flags = SimpleNamespace(reduce_motion=False, disable_animations=reduced, accessible_navigation=False)
            with patch.object(ft.SemanticsService, 'get_accessibility_features', AsyncMock(return_value=flags)), \
                    patch.object(ft.BottomSheet, 'update') as update:
                celebrations.preview_celebration(self.page)
                dialog = self.page.show_dialog.call_args.args[0]
                dialog.open = True
                asyncio.run(self.page.run_task.call_args.args[0]())
                self.assertEqual(update.call_count, 0 if reduced else 2)
                self.assertTrue(dialog.open)

    def test_mission_tabs_and_archive(self):
        for day in range(1, 23):
            self.add(3600, date(2024, 1, day))
        data = self.read(date(2024, 2, 1))
        with patch('screens.achievements.get_universe', return_value=data):
            view = achievements_view(self.page, Mock())
        tabs, body = view.controls[1:3]
        self.assertEqual(len(tabs.controls), 3)
        asyncio.run(tabs.controls[1].on_click(None))
        for period in (0, 1):
            asyncio.run(body.controls[0].content.controls[period].on_click(None))
            self.assertEqual(len(body.controls), 5)
            self.assertEqual(body.controls[1].content.controls[1].controls[-1].value, '0/3')
        asyncio.run(body.controls[0].content.controls[2].on_click(None))
        self.assertGreater(len(body.controls), 1)
        self.assertIn('2024', body.controls[1].content.controls[0].value)
        asyncio.run(tabs.controls[0].on_click(None))
        self.assertIsInstance(body.controls[-1], ft.ResponsiveRow)
        asyncio.run(body.controls[1].controls[1].on_click(None))
        asyncio.run(body.controls[2].content.controls[0].controls[1].on_click(None))
        self.assertEqual(len(body.controls[-1].controls), sum(b['unlocked'] for b in data['badges']))
