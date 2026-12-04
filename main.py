
import asyncio
import flet as ft

from styles import colors
from styles.theme import configure_theme

from screens.home import home_view
from screens.splash import splash_view
from screens.focus import focus_view
from screens.history import history_view
from screens.placeholder import placeholder_view

from components.navbar import create_navbar

from services.database import init_db


async def main(page: ft.Page):

    page.title = "Lunary"

    page.window.width = 390
    page.window.height = 844

    # Configuração visual

    configure_theme(page)

    page.padding = 0
    page.spacing = 0
    page.horizontal_alignment = (
        ft.CrossAxisAlignment.STRETCH
    )

    page.bgcolor = colors.SECONDARY

    # Splash Screen

    page.add(splash_view())
    page.update()

    # Inicializar banco de dados

    init_db()

    await asyncio.sleep(2)

    page.controls.clear()
    page.bgcolor = colors.BACKGROUND

    # Área principal

    content = ft.Container(
        expand=True,
        padding=24,
    )

    current_index = 0

    # Atualizar dados após salvar sessão

    def refresh_study_data():

        if current_index == 0:

            content.content = home_view(
                page,
                on_start=lambda e: navigate(1),
            )

        elif current_index == 3:

            content.content = history_view(page)

        page.update()

    # Criar a tela de foco uma única vez

    focus_screen = focus_view(
        page,
        on_saved=refresh_study_data,
    )

    # Navegação entre telas

    def navigate(index):

        nonlocal current_index

        current_index = index

        # Home

        if index == 0:

            content.content = home_view(
                page,
                on_start=lambda e: navigate(1),
            )

        # Foco

        elif index == 1:

            content.content = focus_screen

        # Estatísticas

        elif index == 2:

            content.content = placeholder_view(
                "Seu progresso",
                ft.Icons.BAR_CHART,
                "Acompanhe sua evolução nos estudos.",
            )

        # Histórico

        elif index == 3:

            content.content = history_view(page)

        # Perfil

        elif index == 4:

            content.content = placeholder_view(
                "Meu perfil",
                ft.Icons.PERSON_OUTLINE,
                "Seu cantinho no Lunary.",
            )

        navbar.selected_index = index

        page.update()

    # Evento de navegação

    def on_navigation_change(e):

        navigate(e.control.selected_index)

    navbar = create_navbar(
        on_navigation_change
    )

    # Tela inicial

    content.content = home_view(
        page,
        on_start=lambda e: navigate(1),
    )

    # Estrutura principal do aplicativo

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
