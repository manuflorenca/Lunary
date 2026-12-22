"""Elementos visuais compartilhados, sem estado de sessão ou persistência."""
import flet as ft


def surface_border(palette):
    return ft.Border.all(1, palette.track)


def soft_shadow(dark):
    return ft.BoxShadow(blur_radius=15, offset=ft.Offset(0, 5),
                        color='#28130E1D' if dark else '#1B664471')


def button_gradient(palette):
    return ft.LinearGradient(begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                             colors=[palette.button_start, palette.button_end])


def room_source(night):
    return 'scenes/lunar-room-night.webp' if night else 'scenes/lunar-room-day.webp'


def room_art(night):
    return ft.Image(src=room_source(night), fit=ft.BoxFit.COVER,
                    gapless_playback=True, exclude_from_semantics=True)


def room_fade(background, night=False):
    return ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                             colors=['#30211B2B' if night else '#00FFFFFF',
                                     '#00FFFFFF', background],
                             stops=[0, .71, 1])


# Mesmos identificadores dos indicadores aprovados da tela Início.
STUDY_TIME_ICON = ft.Icons.ACCESS_TIME
STUDY_SESSIONS_ICON = ft.Icons.LAYERS_OUTLINED
STUDY_STREAK_ICON = ft.Icons.LOCAL_FIRE_DEPARTMENT_OUTLINED


def page_heading(title, palette, dark, icon=None):
    controls = [ft.Container(expand=True, content=title)]
    if icon is not None:
        controls.append(ft.Icon(icon, color=palette.accent, size=22))
    return ft.Column(spacing=5, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        ft.Row(controls=[ft.Image(
            src='brand/lunary_horizontal_dark.png' if dark else 'brand/lunary_horizontal.png',
            width=126, height=41, fit=ft.BoxFit.CONTAIN)]),
        ft.Row(spacing=8, controls=controls),
    ])


def metric_tile(icon, value, label, palette, background, icon_color):
    return ft.Container(expand=True, bgcolor=background, border_radius=17,
        border=surface_border(palette), padding=10,
        content=ft.Column(spacing=4, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[ft.Row(controls=[ft.Icon(icon, color=icon_color, size=19)]), value, label],
            alignment=ft.MainAxisAlignment.CENTER))
