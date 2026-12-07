# LUNARY_BOW_V1
"""Cores e prévia dos estados da Luna, com as artes do app."""
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import flet as ft
from services.luna_accessories import dressed_src
from services.luna_mood import MOODS
from datetime import date
from styles.appearance import get_palette


def mood_colors(key, p):
    return {
        'feliz': (p.green, p.green_text),
        'carente': (p.gold_surface, p.gold_text),
        'triste': (p.lavender, p.accent),
        'bravinha': (p.pink, p.pink_text),
        'esperancosa': (p.lavender, p.accent),
        'animada': (p.gold_surface, p.gold_text),
    }.get(key, (p.lavender, p.accent))


def open_mood_preview(page):
    p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
    moods = list(MOODS.values())
    index = 0
    art = ft.Image(src=dressed_src(moods[0].asset), width=190, height=190, fit=ft.BoxFit.CONTAIN,
                   error_content=ft.Image(src='luna/luna_front.png', width=190, height=190))
    heading = ft.Text(tr(''), size=23, font_family='Fredoka', weight=ft.FontWeight.BOLD,
                      text_align=ft.TextAlign.CENTER, color=p.accent)
    line = ft.Text(tr(''), size=13, color=p.text, text_align=ft.TextAlign.CENTER)
    example = ft.Text(tr(''), size=12, color=p.muted, text_align=ft.TextAlign.CENTER)
    count = ft.Text(tr(''), size=11, color=p.muted)
    surface = ft.Container(border_radius=22, padding=8, content=art)

    def refresh():
        mood = moods[index]
        bg, fg = mood_colors(mood.key, p)
        art.src = dressed_src(mood.asset)
        surface.bgcolor = bg
        heading.value, heading.color = tr(mood.label), fg
        line.value = tr(mood.home)
        title, body = mood.notifications[date.today().toordinal() % len(mood.notifications)]
        example.value = tr('Prévia de notificação:') + ' ' + tr(title) + '\n' + tr(body)
        count.value = f'{index + 1} / {len(moods)}'

    async def previous(e):
        nonlocal index
        index = (index - 1) % len(moods)
        refresh()
        page.update()

    async def next_mood(e):
        nonlocal index
        index = (index + 1) % len(moods)
        refresh()
        page.update()

    async def close(e):
        dialog.open = False
        dialog.update()

    refresh()
    dialog = ft.AlertDialog(modal=True, bgcolor=p.background,
        title=ft.Text(tr('Conheça a Luna'), font_family='Fredoka', color=p.accent, size=22),
        content=ft.Container(width=285, content=ft.Column(height=365, scroll=ft.ScrollMode.AUTO,
            spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                surface, heading, line, example,
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
                    ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, icon_color=p.accent, on_click=previous),
                    count,
                    ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, icon_color=p.accent, on_click=next_mood)]),
                ft.Text(tr('Apenas demonstração. Não altera o seu progresso.'), color=p.muted,
                        text_align=ft.TextAlign.CENTER, size=11)])),
        actions=[ft.TextButton(tr('Fechar'), on_click=close)])
    page.show_dialog(dialog)
