import flet as ft

from styles import colors
from styles.appearance import LIGHT, interface_theme


def configure_theme(page: ft.Page):

    page.fonts = {
        "Fredoka": "fonts/Fredoka.ttf",
    }

    page.theme_mode = ft.ThemeMode.LIGHT

    page.theme = interface_theme(LIGHT)

    page.bgcolor = colors.BACKGROUND
    page.padding = 24
    page.spacing = 16
