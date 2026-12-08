"""Estado vazio compartilhado, com a Luna e a paleta do tema atual."""
import flet as ft
from services.i18n import tr
from services.luna_accessories import dressed_src
from styles.appearance import get_palette


def luna_empty_state(page, title, description):
    p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
    return ft.Container(bgcolor=p.lavender, border_radius=20, padding=16,
        content=ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Image(src=dressed_src('luna/luna_idle.webp'), width=100, height=100,
                         fit=ft.BoxFit.CONTAIN, error_content=ft.Image(
                             src='luna/luna_front.png', width=100, height=100)),
                ft.Text(tr(title), size=17, weight=ft.FontWeight.BOLD,
                        color=p.accent, text_align=ft.TextAlign.CENTER),
                ft.Text(tr(description), size=13, color=p.text,
                        text_align=ft.TextAlign.CENTER),
            ]))
