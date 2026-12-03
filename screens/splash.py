
import flet as ft

from styles import colors


def splash_view():

    return ft.Container(
        expand=True,
        bgcolor=colors.SECONDARY,
        alignment=ft.Alignment.CENTER,

        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,

            controls=[
                # Logo provisório
                ft.Icon(
                    ft.Icons.DARK_MODE_ROUNDED,
                    size=100,
                    color=colors.PRIMARY,
                ),

                # Nome do aplicativo
                ft.Text(
                    "lunary.",
                    size=48,
                    font_family="NunitoBold",
                    color=colors.PRIMARY,
                ),

                # Slogan
                ft.Text(
                    "Transforme tempo em progresso.",
                    size=16,
                    color=colors.PRIMARY,
                    text_align=ft.TextAlign.CENTER,
                ),

                # Espaçamento
                ft.Container(height=24),

                # Animação de carregamento
                ft.ProgressRing(
                    width=28,
                    height=28,
                    stroke_width=3,
                    color=colors.PRIMARY,
                ),
            ],
        ),
    )
