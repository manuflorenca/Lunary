
import flet as ft

from styles import colors


def placeholder_view(title, icon, description):

    return ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,

        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=16,

            controls=[
                ft.Icon(
                    icon,
                    size=80,
                    color=colors.PRIMARY,
                ),

                ft.Text(
                    title,
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY,
                ),

                ft.Text(
                    description,
                    size=16,
                    color=colors.TEXT_SECONDARY,
                    text_align=ft.TextAlign.CENTER,
                ),

                ft.Text(
                    "Em desenvolvimento ♡",
                    size=14,
                    color=colors.PRIMARY,
                ),
            ],
        ),
    )
