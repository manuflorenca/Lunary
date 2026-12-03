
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
                label="Início",
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.TIMER_OUTLINED,
                selected_icon=ft.Icons.TIMER,
                label="Foco",
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.BAR_CHART,
                label="Dados",
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.PEOPLE_OUTLINE,
                selected_icon=ft.Icons.PEOPLE,
                label="Amigos",
            ),

            ft.NavigationBarDestination(
                icon=ft.Icons.PERSON_OUTLINE,
                selected_icon=ft.Icons.PERSON,
                label="Perfil",
            ),
        ],
    )
