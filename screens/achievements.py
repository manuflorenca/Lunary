"""Coleção lunar, missões e fases."""
import flet as ft
from services.i18n import tr
from services.universe import get_universe, RARITIES
from services.lunar_collection import TITLES
from services.celebrations import preview_celebration
from services.achievements import LEVELS
from services.achievement_art import badge_image, phase_image, badge_progress_label
from services.statistics import duration_label
from styles.appearance import get_palette
from styles.premium import surface_border


def achievements_view(page: ft.Page, on_back):
    p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
    dark = page.theme_mode == ft.ThemeMode.DARK
    small = (page.width or 390) < 360
    data = get_universe()
    badges = data['badges']
    count = sum(b['unlocked'] for b in badges)
    index = data['level_index']
    next_level = data['next_level']

    def title(value, size=19, color=None):
        return ft.Text(tr(value), size=size, font_family='Fredoka',
                       weight=ft.FontWeight.BOLD, color=color or p.text)

    def note(value, size=12, color=None):
        return ft.Text(tr(value), size=size, color=color or p.muted)

    def card(items, background=None, padding=15):
        return ft.Container(bgcolor=background or p.surface, border_radius=21, padding=padding,
                            border=surface_border(p),
            content=ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=items))

    def progress(value, color=None):
        return ft.ProgressBar(value=max(0, min(1, value)), color=color or p.progress, bgcolor=p.track, bar_height=7, border_radius=7, track_gap=0)

    hero = ft.Container(border_radius=28, padding=18,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
            colors=['#403452', '#292435'] if dark else ['#E7D9F0', '#F5EDF6']),
        content=ft.Column(spacing=7, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            title('Fases lunares', 17, p.accent),
            phase_image(index, 150),
            note(f'NÍVEL {index+1:02d}', 11, p.accent),
            title(data['level']['name'], 27),
            note(duration_label(data['total']) + ' de dedicação', 14, p.text),
            progress(data['progress'], p.gold_fill),
            ft.Text(tr(f"Faltam {duration_label(data['remaining'])} para {next_level['name']}." if next_level
                else 'Você alcançou a Lua cheia! ♡'), text_align=ft.TextAlign.CENTER, size=12, color=p.muted),
        ]))

    phases = []
    for i, phase in enumerate(LEVELS):
        earned = i <= index
        phases.append(ft.Container(expand=True, padding=3, border_radius=13,
            bgcolor=p.lavender if i == index else p.surface,
            tooltip=tr(phase['name'] + f" · {phase['hours']}h"),
            content=ft.Column(spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                phase_image(i, 42, earned),
                ft.Text(tr(f"{phase['hours']}h"), size=10, color=p.text if earned else p.muted,
                        weight=ft.FontWeight.BOLD if i == index else ft.FontWeight.NORMAL),
                ft.Icon(ft.Icons.CHECK if earned else ft.Icons.LOCK_OUTLINE, size=12,
                        color=p.gold_text if earned else p.muted),
            ])))

    sections = ('Coleção', 'Missões', 'Fases')
    state = dict(section=sections[0], period="Semana", status='Todas', category='Categorias', rarity='Raridade', filters=False)
    body = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    tabs = ft.Row(spacing=0)

    def selector(key, labels):
        def choose(label):
            async def select(e):
                state[key] = label
                render()
                page.update()
            return select

        if key in ('section', 'period'):
            result = []
            for label in labels:
                chosen = state[key] == label
                top = key == 'section'
                text = ft.Text(tr(label), text_align=ft.TextAlign.CENTER,
                    weight=ft.FontWeight.BOLD if chosen else ft.FontWeight.NORMAL,
                    size=15 if top else 13, color=p.text if chosen else p.muted)
                result.append(ft.Container(expand=True, on_click=choose(label),
                    border_radius=None if top else 14,
                    bgcolor=p.surface if chosen and not top else None,
                    border=ft.Border.only(bottom=ft.BorderSide(3 if chosen else 1,
                        p.accent if chosen else p.track)) if top else None,
                    padding=ft.Padding.symmetric(vertical=10), alignment=ft.Alignment.CENTER, content=text))
            return result
        return [ft.Container(bgcolor=p.accent if state[key] == label else p.lavender,
                    border_radius=18, padding=7 if key in ('section', 'status') else 10, on_click=choose(label),
                    content=ft.Text(tr(label), color=p.button_text if state[key] == label else p.accent,
                                    size=13, weight=ft.FontWeight.BOLD)) for label in labels]

    def period(b):
        return f"{b['start']:%d/%m/%Y} – {b['end']:%d/%m/%Y}"

    def status(b):
        return 'Desbloqueada' if b['unlocked'] else 'Em progresso' if b['value'] else 'Bloqueada'

    def meter(b):
        return progress(b['value']/b['target'],
                        p.gold_fill if b['unlocked'] else p.progress)

    def reward(b):
        prefix = 'Título' if b['id'] in TITLES else 'Acessório'
        return tr(prefix) + ' · ' + tr(b['reward'])

    def open_detail(b):
        async def detail(e):
            page.show_dialog(ft.AlertDialog(bgcolor=p.surface, scrollable=True,
                content=ft.Column(tight=True, spacing=9, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[badge_image(b, 156), title(b['name'], 22),
                        note(tr(b['rarity']) + ' · ' + tr(status(b)), 14, p.accent),
                        note(tr(b['category']) + ' · ' + tr(b['description']), 14, p.text),
                        *([note(period(b))] if 'start' in b else []),
                        meter(b), note(badge_progress_label(b), 14),
                        *([note(tr('Reconhecida em') + ' ' + '/'.join(b['recognized'].split('-')[::-1]))]
                          if b['unlocked'] else []),
                        *([title(reward(b), 16, p.gold_text)] if b['reward'] else [])]),
                actions=[ft.TextButton(tr('Fechar'), on_click=lambda e: page.pop_dialog())]))
        return detail

    def tile(b):
        earned = b['unlocked']
        icon = ft.Icons.CHECK_CIRCLE_ROUNDED if earned else ft.Icons.LOCK_OUTLINE
        corner = ft.Icon(icon, size=15, color=p.green_text if earned else p.muted,
                         tooltip=tr(status(b)))
        return ft.Container(col={'xs': 6, 'sm': 4, 'md': 3, 'lg': 2}, bgcolor=p.surface,
            border_radius=22, padding=11, on_click=open_detail(b),
            content=ft.Column(spacing=5, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Stack(height=90, alignment=ft.Alignment.CENTER, controls=[
                    ft.Container(left=0, right=0, alignment=ft.Alignment.CENTER, content=badge_image(b, 86)),
                    ft.Container(right=0, top=0, content=corner)]),
                ft.Text(tr(b['name']), size=16, font_family='Fredoka', color=p.text,
                        weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                note(b['rarity'], 12, p.accent),
                *([note('/'.join(b['recognized'].split('-')[::-1]), 12)] if earned else [
                    meter(b), note(badge_progress_label(b), 12, p.text)]),
                *([ft.Icon(ft.Icons.CARD_GIFTCARD, size=16, color=p.gold_text, tooltip=reward(b))]
                  if b['reward'] else [])]))

    def mission(b):
        done = b['unlocked']
        return ft.Container(bgcolor=p.surface, padding=10 if small else 13, border_radius=21, content=ft.Column(spacing=9,
            controls=[ft.Row(spacing=6 if small else 10, controls=[
                badge_image(dict(b, unlocked=True), 42 if small else 52),
                ft.Column(expand=True, spacing=2, controls=[title(b['name'], 15 if small else 17), note(b['description'], 13)]),
                *([ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=p.green_text, size=21,
                           tooltip=tr('Concluída'))] if done else [])]),
                progress(1 if done else b['value']/b['target'], '#83AE95' if done else p.progress),
                ft.Row(spacing=5, controls=[
                    ft.Icon(ft.Icons.AUTO_AWESOME, size=15, color=p.gold_fill),
                    ft.Container(expand=True, content=note(b['reward'], 12, p.gold_text)),
                    note(badge_progress_label(b), 13,
                         p.green_text if done else p.accent)])]))

    def period_card(items):
        first = items[0]
        week = state['period'] == 'Semana'
        left = (first['end'] - data['today']).days
        remaining = tr('Termina hoje') if not left else tr('Termina amanhã') if left == 1 else (
            tr('Restam {n} dias').format(n=left))
        done = sum(b['unlocked'] for b in items)
        return ft.Container(border_radius=24, padding=12 if small else 16, gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
            colors=['#453259', '#695081'] if dark else ['#624A82', '#9273AA']),
            content=ft.Column(spacing=8, controls=[
                ft.Row(spacing=3, controls=[
                    ft.Column(expand=True, spacing=4, controls=[
                        title('Missões da semana' if week else 'Jornada do mês', 17 if small else 20, '#FFF5E5'),
                        note(period(first), 13, '#F3E9FB'),
                        note(remaining, 13, '#FFE3A7')]),
                    ft.Image(src='luna/luna_studying.png' if week else 'luna/luna_esperancosa.png',
                             width=63 if small else 74, height=68 if small else 80, fit=ft.BoxFit.CONTAIN)]),
                ft.Row(spacing=6, controls=[
                    *[ft.Container(expand=True, height=6, border_radius=4,
                                   bgcolor='#FFDB92' if i < done else '#42FFFFFF') for i in range(len(items))],
                    title(f'{done}/{len(items)}', 15, '#FFEDC7')])]))

    def history_cards():
        groups = {}
        for item in data['history']:
            groups.setdefault((item['start'], item['end']), []).append(item)
        if not groups:
            return [card([title('Missões concluídas', 18),
                          note('As missões de períodos anteriores aparecerão aqui.', 14)])]
        pending = iter(groups.values())
        def more(e=None):
            from itertools import islice
            if e:
                history.pop()
            for items in islice(pending, 6):
                first = items[0]
                scope = 'Semana' if first['id'].startswith('week:') else 'Mês'
                rows = [title(tr(scope) + ' · ' + period(first), 15, p.accent)]
                for b in items:
                    rows.append(ft.Row(controls=[badge_image(b, 44), ft.Column(expand=True, spacing=2,
                        controls=[title(b['name'], 16), note(b['reward'], 12, p.gold_text)]),
                        ft.Icon(ft.Icons.CHECK_ROUNDED, color=p.green_text, size=19)]))
                history.append(card(rows))
            if len(history) < len(groups):
                history.append(ft.TextButton(tr('Ver mais'), on_click=more))
            if e:
                body.controls[1:] = history
                page.update()
        history = []
        more()
        return history

    async def toggle_filters(e):
        state['filters'] = not state['filters']
        render()
        page.update()

    def render():
        tabs.controls = selector('section', sections)
        section = state['section']
        if section == 'Coleção':
            filtered = [b for b in badges if
                        (state['status'] == 'Todas' or (state['status'] == 'Concluídas') == b['unlocked'])
                        and state['category'] in ('Categorias', b['category'])
                        and state['rarity'] in ('Raridade', b['rarity'])]
            categories = list(dict.fromkeys(b['category'] for b in badges))
            active = [state[k] for k, default in [('status','Todas'), ('category','Categorias'),
                      ('rarity','Raridade')] if state[k] != default]
            latest = badges[0]
            body.controls = [
                card([ft.Row(controls=[badge_image(latest, 68),
                    ft.Column(expand=True, spacing=4, controls=[
                        note('Última insígnia' if count else 'Sua primeira insígnia', 13, p.accent),
                        title(latest['name'], 19),
                        progress(count/len(badges)), note(f'{count} / {len(badges)} · ' + tr('Insígnias'), 12, p.text)])])],
                    p.lavender),
                ft.Row(controls=[ft.Container(expand=True, content=title(
                    ' · '.join(map(tr, active)) if active else 'Insígnias', 17)),
                    ft.IconButton(icon=ft.Icons.TUNE, tooltip=tr('Filtros'), on_click=toggle_filters,
                        bgcolor=p.lavender if active or state['filters'] else p.surface, icon_color=p.accent)])]
            if state['filters']:
                body.controls.append(card([ft.Row(wrap=True, spacing=5, run_spacing=5,
                    controls=selector(k, values)) for k, values in [
                        ('status', ['Todas', 'Concluídas', 'Bloqueadas']),
                        ('category', ['Categorias', *categories]), ('rarity', ['Raridade', *RARITIES])]], padding=10))
            body.controls.append(ft.ResponsiveRow(spacing=10, run_spacing=10, controls=[tile(b) for b in filtered])
                                 if filtered else note('Nenhuma conquista neste filtro.'))
        elif section == 'Missões':
            body.controls = [ft.Container(padding=4, border_radius=18, bgcolor=p.lavender,
                content=ft.Row(spacing=2, controls=selector('period', ['Semana', 'Mês', 'Histórico'])))]
            if state['period'] == 'Histórico':
                body.controls.extend(history_cards())
            else:
                items = data['week' if state['period'] == 'Semana' else 'month']
                body.controls.extend([period_card(items), *map(mission, items)])
        else:
            body.controls = [hero, card([title('Fases lunares'), ft.Row(spacing=3, controls=phases)]),
                             ft.TextButton(tr('Prévia da celebração'), on_click=lambda e: preview_celebration(page))]

    render()
    return ft.Column(expand=True, spacing=12, scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Row(spacing=4, controls=[
                ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, icon_color=p.accent, on_click=on_back),
                ft.Container(expand=True, content=title('Conquistas', 26)),
                ft.Icon(ft.Icons.AUTO_AWESOME, size=24, color=p.gold_fill)]),
            tabs, body, ft.Container(height=12)])
