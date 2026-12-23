
# LUNARY_I18N_V1
from services.i18n import tr
import flet as ft

from styles import colors
from styles.appearance import get_palette
from services.timer import StudyTimer


def create_navbar(on_change):

    return ft.NavigationBar(
        selected_index=0,
        bgcolor=colors.WHITE,
        indicator_color=colors.SECONDARY,
        height=68,
        label_padding=ft.Padding.symmetric(horizontal=1, vertical=3),
        animation_duration=160,
        on_change=on_change,

        destinations=[

            ft.NavigationBarDestination(
                icon=ft.Icons.HOME_OUTLINED,
                selected_icon=ft.Icons.HOME,
                label=tr("Início"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.TIMER_OUTLINED,
                selected_icon=ft.Icons.TIMER_OUTLINED,
                label=tr("Foco"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.BAR_CHART_ROUNDED,
                label=tr("Dados"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.HISTORY,
                label=tr("Histórico"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.PERSON_OUTLINE,
                selected_icon=ft.Icons.PERSON_OUTLINE,
                label=tr("Perfil"),
            ),
        ],
    )

def session_time(state):
    """Home and the return shortcut use the same clock as the notification."""
    elapsed = state.mode != "Pomodoro"
    seconds = state.seconds
    if state.mode == "Contínuo" and state.target:
        seconds = max(0, state.target - seconds)
    return StudyTimer.format_time(seconds), elapsed


def session_shortcut(on_return):
    status = ft.Text(expand=True, size=13, weight=ft.FontWeight.BOLD)
    clock = ft.Text(size=18, weight=ft.FontWeight.BOLD, font_family="Fredoka")
    icon = ft.Icon(ft.Icons.TIMER_OUTLINED, size=19)
    direction = ft.Icon(ft.Icons.ARROW_UPWARD_ROUNDED, size=15)
    arrow = ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, size=20)
    bar = ft.Container(
        visible=False, on_click=on_return, border_radius=18,
        margin=ft.Margin.symmetric(horizontal=14, vertical=4),
        padding=ft.Padding.symmetric(horizontal=12, vertical=12),
        content=ft.Row(spacing=7, controls=[icon, status, direction, clock, arrow]),
    )

    def refresh(state, dark, tick=False):
        bar.visible = state is not None
        if state is not None:
            clock.value, elapsed = session_time(state)
            if not tick:
                p = get_palette(dark)
                paused = state.status == "Pausado"
                rest = state.status == "Descansando"
                bar.bgcolor = p.gold_surface if paused else p.green if rest else p.lavender
                status.color = clock.color = icon.color = arrow.color = (
                    p.gold_text if paused else p.green_text if rest else p.accent)
                icon.icon = (ft.Icons.PAUSE_ROUNDED if paused else
                             ft.Icons.DARK_MODE_ROUNDED if rest else ft.Icons.TIMER_OUTLINED)
                direction.color = clock.color
                direction.icon = ft.Icons.ARROW_UPWARD_ROUNDED if elapsed else ft.Icons.ARROW_DOWNWARD_ROUNDED
                status.value = tr(state.status)
                bar.tooltip = " · ".join((tr("Voltar ao estudo"), tr(state.mode),
                                          tr("Tempo decorrido" if elapsed else "Tempo restante")))
            if tick:
                try:
                    clock.update()
                except RuntimeError:
                    pass

    return bar, refresh
