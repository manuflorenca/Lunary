
import asyncio
import flet as ft

from styles import colors
from styles.theme import configure_theme

from screens.home import home_view
from screens.splash import splash_view
from screens.focus import focus_view
from screens.history import history_view
from screens.statistics import statistics_view
from screens.placeholder import placeholder_view

from components.navbar import create_navbar

from services.database import init_db


async def main(page: ft.Page):

    page.title = "Lunary"

    page.window.width = 390
    page.window.height = 844

    # ==========================
    # CONFIGURAÇÃO VISUAL
    # ==========================

    configure_theme(page)

    page.padding = 0
    page.spacing = 0

    page.horizontal_alignment = (
        ft.CrossAxisAlignment.STRETCH
    )

    page.bgcolor = colors.SECONDARY

    # ==========================
    # SPLASH SCREEN
    # ==========================

    page.add(splash_view())
    page.update()

    init_db()

    await asyncio.sleep(2)

    page.controls.clear()

    page.bgcolor = colors.BACKGROUND

    # ==========================
    # ÁREA PRINCIPAL
    # ==========================

    content = ft.Container(
        expand=True,
        padding=24,
    )

    current_index = 0

    statistics_period = "Semana"

    # Guardar o filtro das estatísticas

    def set_statistics_period(period):

        nonlocal statistics_period

        statistics_period = period

    # ==========================
    # ATUALIZAR DADOS
    # ==========================

    def refresh_study_data():

        if current_index in [0, 2, 3]:

            navigate(current_index)

    # ==========================
    # TELA DE FOCO
    # ==========================

    focus_screen = focus_view(
        page,
        on_saved=refresh_study_data,
    )

    # ==========================
    # NAVEGAÇÃO
    # ==========================

    def navigate(index):

        nonlocal current_index

        current_index = index

        # HOME

        if index == 0:

            content.content = home_view(
                page,
                on_start=lambda e: navigate(1),
            )

        # FOCO

        elif index == 1:

            content.content = focus_screen

        # ESTATÍSTICAS

        elif index == 2:

            content.content = statistics_view(
                page,
                period=statistics_period,
                on_period_change=set_statistics_period,
            )

        # HISTÓRICO

        elif index == 3:

            content.content = history_view(page)

        # PERFIL

        elif index == 4:

            content.content = placeholder_view(
                "Meu perfil",
                ft.Icons.PERSON_OUTLINE,
                "Seu cantinho no Lunary.",
            )

        navbar.selected_index = index

        page.update()

    # Evento da barra de navegação

    def on_navigation_change(e):

        navigate(e.control.selected_index)

    navbar = create_navbar(
        on_navigation_change
    )

    # ==========================
    # TELA INICIAL
    # ==========================

    content.content = home_view(
        page,
        on_start=lambda e: navigate(1),
    )

    # ==========================
    # ESTRUTURA DO APLICATIVO
    # ==========================

    page.add(
        ft.Column(
            expand=True,
            spacing=0,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[
                content,
                navbar,
            ],
        )
    )

    page.update()


if __name__ == "__main__":

    ft.run(main, assets_dir="assets")
