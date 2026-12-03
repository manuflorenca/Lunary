
import asyncio
import flet as ft

from styles import colors
from styles.theme import configure_theme
from screens.home import home_view
from screens.splash import splash_view


async def main(page: ft.Page):

    page.title = "Lunary"

    # Dimensões para desenvolvimento
    page.window.width = 390
    page.window.height = 844

    # Configuração visual
    configure_theme(page)

    # Exibir a Splash Screen
    page.padding = 0
    page.bgcolor = colors.SECONDARY

    page.add(splash_view())
    page.update()

    # Aguardar 2 segundos
    await asyncio.sleep(2)

    # Remover a Splash Screen
    page.controls.clear()

    # Restaurar o visual da Home
    page.padding = 24
    page.bgcolor = colors.BACKGROUND

    # Exibir a tela inicial
    page.add(home_view(page))
    page.update()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
