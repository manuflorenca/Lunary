
import flet as ft
from styles import colors


def main(page: ft.Page):

    # Configurações do aplicativo
    page.title = "Lunary"
    page.bgcolor = colors.BACKGROUND
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 24

    # Dimensões para simular um celular
    page.window.width = 390
    page.window.height = 844

    # Alinhamento dos elementos
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    # Tema
    page.theme = ft.Theme(
        color_scheme_seed=colors.PRIMARY
    )

    # Conteúdo da primeira tela
    page.add(
        ft.Icon(
            ft.Icons.DARK_MODE_ROUNDED,
            size=100,
            color=colors.PRIMARY
        ),

        ft.Text(
            "lunary.",
            size=48,
            weight=ft.FontWeight.BOLD,
            color=colors.PRIMARY
        ),

        ft.Text(
            "Transforme tempo em progresso.",
            size=16,
            color=colors.TEXT_SECONDARY
        ),

        ft.Text(
            "Sua nova companhia de estudos!",
            size=14,
            color=colors.TEXT_PRIMARY
        )
    )


if __name__ == "__main__":
    ft.run(main)
