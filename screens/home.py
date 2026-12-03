
import flet as ft

from styles import colors


def home_view(page: ft.Page):

    return ft.Column(
        spacing=16,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        controls=[

            # Cabeçalho
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        "lunary.",
                        size=26,
                        font_family="NunitoBold",
                        color=colors.PRIMARY,
                    ),
                    ft.Icon(
                        ft.Icons.NOTIFICATIONS_NONE,
                        color=colors.PRIMARY,
                    ),
                ],
            ),

            ft.Text(
                "Seu cantinho de estudos",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            ft.Text(
                "Olá, estudante! ♡",
                size=28,
                font_family="NunitoBold",
                color=colors.TEXT_PRIMARY,
            ),

            # Cartão da Luna
            # Cartão da Luna
            ft.Container(
                width=float("inf"),
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=20,
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            "Vamos estudar juntinhos?",
                            size=16,
                            color=colors.PRIMARY,
                        ),

                        # Mascote provisória
                        ft.Icon(
                            ft.Icons.PETS,
                            size=100,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            "Luna ♡",
                            size=18,
                            font_family="NunitoBold",
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            # Resumo dos estudos
            ft.Row(
                controls=[
                    ft.Container(
                        expand=True,
                        bgcolor=colors.WHITE,
                        border_radius=20,
                        padding=16,
                        content=ft.Column(
                            controls=[
                                ft.Icon(
                                    ft.Icons.ACCESS_TIME,
                                    color=colors.PRIMARY,
                                ),
                                ft.Text("Estudado hoje"),
                                ft.Text(
                                    "0h 00m",
                                    size=24,
                                    font_family="NunitoBold",
                                ),
                            ],
                        ),
                    ),

                    ft.Container(
                        expand=True,
                        bgcolor=colors.WHITE,
                        border_radius=20,
                        padding=16,
                        content=ft.Column(
                            controls=[
                                ft.Icon(
                                    ft.Icons.LOCAL_FIRE_DEPARTMENT,
                                    color=colors.DUSTY_ROSE,
                                ),
                                ft.Text("Sequência"),
                                ft.Text(
                                    "0 dias",
                                    size=24,
                                    font_family="NunitoBold",
                                ),
                            ],
                        ),
                    ),
                ],
            ),

            # Botão de estudos
            ft.Container(
                bgcolor=colors.PRIMARY,
                border_radius=16,
                padding=16,
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    "Começar a estudar",
                    size=16,
                    font_family="NunitoBold",
                    color=colors.WHITE,
                ),
            ),

            # Meta diária
            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=20,
                padding=16,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Meta diária",
                            font_family="NunitoBold",
                            size=18,
                        ),

                        ft.ProgressBar(
                            value=0,
                            color=colors.SAGE_GREEN,
                            bgcolor=colors.SECONDARY,
                        ),

                        ft.Text(
                            "0h de 4h estudadas",
                            size=12,
                            color=colors.TEXT_SECONDARY,
                        ),
                    ],
                ),
            ),
        ],
    )
