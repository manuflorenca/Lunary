# LUNARY_BOW_V1
# LUNARY_ACHIEVEMENTS_V2
"""Coleção lunar — fases, medalhas, filtros e progresso."""
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import flet as ft
from components.empty_state import luna_empty_state
from services.celebrations import preview_celebration
from services.luna_accessories import dressed_src
from services.achievements import LEVELS, get_achievements
from services.achievement_art import CATEGORIES, badge_category, badge_image, phase_image, badge_progress_label
from services.statistics import duration_label
from styles.appearance import get_palette


def achievements_view(page: ft.Page, on_back):
    p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
    dark = page.theme_mode == ft.ThemeMode.DARK
    data = get_achievements()
    badges = data['badges']
    count = sum(b['unlocked'] for b in badges)
    index = data['level_index']
    next_level = data['next_level']
    state = {'status': 'Todas', 'category': 'Todas'}

    def title(value, size=19, color=None):
        return ft.Text(tr(value), size=size, font_family='Fredoka',
                       weight=ft.FontWeight.BOLD, color=color or p.text)

    def note(value, size=12, color=None):
        return ft.Text(tr(value), size=size, color=color or p.muted)

    def card(items, background=None, padding=15):
        return ft.Container(bgcolor=background or p.surface, border_radius=24, padding=padding,
            content=ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=items))

    def progress(value, color=None):
        return ft.ProgressBar(value=max(0, min(1, value)), color=color or p.progress, bgcolor=p.track, bar_height=7)

    hero = ft.Container(border_radius=28, padding=18,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
            colors=['#403452', '#292435'] if dark else ['#E7D9F0', '#F5EDF6']),
        content=ft.Column(spacing=7, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            note('✦   SUA JORNADA LUNAR   ✦', 11, p.accent),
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
    status_row = ft.Row(spacing=5, wrap=True)
    category_row = ft.Row(spacing=5, wrap=True)
    results = ft.Column(spacing=9)

    def badge_card(badge):
        earned = badge['unlocked']
        ratio = min(1, badge['value'] / badge['target'])
        return ft.Container(bgcolor=p.surface, border_radius=21, padding=12,
            content=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                badge_image(badge, 65),
                ft.Column(expand=True, spacing=5, controls=[
                    title(badge['name'], 16),
                    note(badge['description'], 12),
                    progress(ratio, p.gold_fill if earned else p.progress),
                    note('Desbloqueada! ✦' if earned else badge_progress_label(badge), 11,
                         p.gold_text if earned else p.muted),
                ]),
                ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE if earned else ft.Icons.LOCK_OUTLINE,
                        size=21, color=p.gold_text if earned else p.muted),
            ]))

    def filter_chip(label, key):
        chosen = state[key] == label
        async def select(e):
            state[key] = label
            render_filters()
            page.update()
        return ft.Container(bgcolor=p.accent if chosen else p.lavender,
            border_radius=20, padding=9, on_click=select,
            content=ft.Text(tr(label), color=p.button_text if chosen else p.accent,
                            size=11, weight=ft.FontWeight.BOLD if chosen else ft.FontWeight.NORMAL))

    def render_filters():
        status_row.controls = [filter_chip(label, 'status') for label in ('Todas', 'Concluídas', 'Bloqueadas')]
        category_row.controls = [filter_chip(label, 'category') for label in CATEGORIES]
        filtered = [b for b in badges if (state['status'] == 'Todas' or
            (state['status'] == 'Concluídas' and b['unlocked']) or
            (state['status'] == 'Bloqueadas' and not b['unlocked'])) and
            (state['category'] == 'Todas' or badge_category(b) == state['category'])]
        results.controls = []
        for category in CATEGORIES[1:]:
            group = [b for b in filtered if badge_category(b) == category]
            if group:
                results.controls.append(title(category, 17, p.accent))
                results.controls.extend(badge_card(b) for b in group)
        if results.controls and count == 0 and state['status'] == 'Todas':
            results.controls.insert(0, luna_empty_state(page, 'Suas primeiras estrelinhas',
                'Cada sessão aproxima você de uma conquista.'))
        if not results.controls:
            results.controls = [luna_empty_state(page,
                'Suas primeiras estrelinhas' if not count else 'Nenhuma conquista neste filtro.',
                'Cada sessão aproxima você de uma conquista. Veja as medalhas em Todas.'
                if not count and state['status'] == 'Concluídas' else
                'Experimente outra categoria ou filtro.')]

    async def show_preview(e):
        preview_celebration(page)

    render_filters()
    return ft.Column(expand=True, spacing=14, scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Row(spacing=3, controls=[ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, icon_color=p.accent, on_click=on_back),
                ft.Container(expand=True, content=title('Minha jornada lunar', 23))]),
            note('Pequenas vitórias iluminam grandes jornadas.', 13),
            hero,
            ft.TextButton(tr("Prévia da celebração"), on_click=show_preview),
            card([title('Fases lunares', 18), ft.Row(spacing=3, controls=phases)]),
            card([ft.Row(controls=[ft.Container(expand=True, content=title('Minhas conquistas', 19)),
                    title(f'{count}/{len(badges)}', 20, p.accent)]),
                progress(count / max(1, len(badges)), p.gold_fill),
                note('Cada medalha conta uma parte da sua história.'), status_row,
                note('Categorias', 11), category_row]),
            results,
            card([ft.Row(spacing=10, controls=[ft.Image(src=dressed_src('luna/luna_front.png'), width=76, height=76, fit=ft.BoxFit.CONTAIN),
                ft.Column(expand=True, spacing=5, controls=[title('No seu próprio ritmo', 17),
                    note('A Luna está feliz por acompanhar sua jornada. ♡', 12)])])], p.lavender),
            ft.Container(height=8),
        ])
