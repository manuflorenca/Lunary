
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import flet as ft

from styles import colors


def create_navbar(on_change):

    return ft.NavigationBar(
        selected_index=0,
        bgcolor=colors.WHITE,
        indicator_color=colors.SECONDARY,
        height=72,
        on_change=on_change,

        destinations=[

            ft.NavigationBarDestination(
                icon=ft.Icons.HOME_OUTLINED,
                selected_icon=ft.Icons.HOME,
                label=tr("Início"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.TIMER_OUTLINED,
                selected_icon=ft.Icons.TIMER,
                label=tr("Foco"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.BAR_CHART,
                label=tr("Dados"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.HISTORY,
                label=tr("Histórico"),
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.PERSON_OUTLINE,
                selected_icon=ft.Icons.PERSON,
                label=tr("Perfil"),
            ),
        ],
    )
