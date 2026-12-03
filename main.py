
import asyncio
import flet as ft

from styles import colors
from styles.theme import configure_theme

from screens.home import home_view
from screens.splash import splash_view
from screens.focus import focus_view
from screens.placeholder import placeholder_view

from components.navbar import create_navbar


async def main(page: ft.Page):

    page.title = "Lunary"

    # Dimensões para desenvolvimento
    page.window.width = 390
    page.window.height = 844

    # Configuração visual
    configure_theme(page)

    page.padding = 0
    page.spacing = 0
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.bgcolor = colors.SECONDARY

    # Splash Screen
    page.add(splash_view())
    page.update()

    await asyncio.sleep(2)

    # Remover a Splash Screen
    page.controls.clear()
    page.bgcolor = colors.BACKGROUND

    # Criar a tela de foco uma única vez
    focus_screen = focus_view(page)

    # Área principal do aplicativo
    content = ft.Container(
        expand=True,
        padding=24,
    )

    # Navegação entre telas
    def navigate(index):

        # Tela inicial
        if index == 0:
            content.content = home_view(
                page,
                on_start=lambda e: navigate(1),
            )

        # Tela de foco
        elif index == 1:
            content.content = focus_screen

        # Tela de estatísticas
        elif index == 2:
            content.content = placeholder_view(
                "Seu progresso",
                ft.Icons.BAR_CHART,
                "Acompanhe sua evolução nos estudos.",
            )

        # Tela de amigos
        elif index == 3:
            content.content = placeholder_view(
                "Meus amigos",
                ft.Icons.PEOPLE_OUTLINE,
                "Estudar é melhor em companhia.",
            )

        # Tela de perfil
        elif index == 4:
            content.content = placeholder_view(
                "Meu perfil",
                ft.Icons.PERSON_OUTLINE,
                "Seu cantinho no Lunary.",
            )

        # Atualizar a aba selecionada
        navbar.selected_index = index
        page.update()

    # Evento da barra de navegação
    def on_navigation_change(e):
        navigate(e.control.selected_index)

    # Criar a barra de navegação
    navbar = create_navbar(on_navigation_change)

    # Definir a Home como tela inicial
    content.content = home_view(
        page,
        on_start=lambda e: navigate(1),
    )

    # Estrutura principal do aplicativo
    page.add(
        ft.Column(
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                content,
                navbar,
            ],
        )
    )

    page.update()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
