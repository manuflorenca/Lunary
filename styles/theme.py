import flet as ft

from styles import colors
from styles import typography


def configure_theme(page: ft.Page):

    page.fonts = {
        "Nunito": "fonts/Nunito-Regular.ttf",
        "NunitoBold": "fonts/Nunito-Bold.ttf",
        "NunitoMedium": "fonts/Nunito-Medium.ttf",
    }

    page.theme_mode = ft.ThemeMode.LIGHT

    page.theme = ft.Theme(
        font_family=typography.FONT_FAMILY,
        color_scheme_seed=colors.PRIMARY,
    )

    page.bgcolor = colors.BACKGROUND
    page.padding = 24
    page.spacing = 16