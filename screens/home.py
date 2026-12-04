
import flet as ft

from styles import colors

from services.database import (
    get_today_duration,
    get_streak,
    format_duration,
)


def home_view(page: ft.Page, on_start=None):

    # ==========================
    # DADOS REAIS DE ESTUDO
    # ==========================

    today_seconds = get_today_duration()

    streak = get_streak()

    daily_goal_hours = 4

    daily_goal_seconds = daily_goal_hours * 3600

    progress = min(
        today_seconds / daily_goal_seconds, 1
    )

    percentage = int(progress * 100)

    # ==========================
    # INTERFACE
    # ==========================

    return ft.Column(
        spacing=16,
        expand=True,
        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
        scroll=ft.ScrollMode.AUTO,

        controls=[

            # CABEÇALHO

            ft.Row(
                alignment=(
                    ft.MainAxisAlignment.SPACE_BETWEEN
                ),

                controls=[

                    ft.Text(
                        "lunary.",
                        size=26,
                        weight=ft.FontWeight.BOLD,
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
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            # CARTÃO DA LUNA

            ft.Container(
                width=float("inf"),
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=20,

                content=ft.Column(
                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Text(
                            "Vamos estudar juntinhos?"
                            if today_seconds == 0
                            else "Você está indo muito bem! ♡",

                            size=16,
                            color=colors.PRIMARY,
                            text_align=ft.TextAlign.CENTER,
                        ),

                        ft.Image(
                            src="luna/luna_default.png",
                            width=190,
                            height=190,
                        ),

                        ft.Text(
                            "Luna ♡",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            # RESUMO DOS ESTUDOS

            ft.Row(
                spacing=12,

                controls=[

                    # Tempo estudado hoje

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

                                ft.Text(
                                    "Estudado hoje",
                                    size=14,
                                    color=colors.TEXT_SECONDARY,
                                ),

                                ft.Text(
                                    format_duration(
                                        today_seconds
                                    ),
                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=colors.TEXT_PRIMARY,
                                ),
                            ],
                        ),
                    ),

                    # Sequência de estudos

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

                                ft.Text(
                                    "Sequência",
                                    size=14,
                                    color=colors.TEXT_SECONDARY,
                                ),

                                ft.Text(
                                    f"{streak} "
                                    f"{'dia' if streak == 1 else 'dias'}",

                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=colors.TEXT_PRIMARY,
                                ),
                            ],
                        ),
                    ),
                ],
            ),

            # BOTÃO DE ESTUDOS

            ft.Container(
                bgcolor=colors.PRIMARY,
                border_radius=16,
                padding=16,
                alignment=ft.Alignment.CENTER,
                on_click=on_start,

                content=ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=8,

                    controls=[

                        ft.Icon(
                            ft.Icons.PLAY_ARROW_ROUNDED,
                            color=colors.WHITE,
                            size=22,
                        ),

                        ft.Text(
                            "Começar a estudar",
                            size=16,
                            weight=ft.FontWeight.BOLD,
                            color=colors.WHITE,
                        ),
                    ],
                ),
            ),

            # META DIÁRIA

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=20,
                padding=16,

                content=ft.Column(
                    spacing=10,

                    controls=[

                        ft.Row(
                            alignment=(
                                ft.MainAxisAlignment.SPACE_BETWEEN
                            ),

                            controls=[

                                ft.Text(
                                    "Meta diária",
                                    weight=ft.FontWeight.BOLD,
                                    size=18,
                                    color=colors.TEXT_PRIMARY,
                                ),

                                ft.Text(
                                    f"{percentage}%",
                                    size=14,
                                    color=colors.PRIMARY,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ],
                        ),

                        ft.ProgressBar(
                            value=progress,
                            color="#91AD8A",
                            bgcolor=colors.SECONDARY,
                        ),

                        ft.Text(
                            f"{format_duration(today_seconds)} "
                            f"de {daily_goal_hours}h estudadas",

                            size=12,
                            color=colors.TEXT_SECONDARY,
                        ),

                        ft.Text(
                            "Meta concluída! Parabéns! ♡"
                            if progress >= 1
                            else "Cada pequeno passo importa.",

                            size=12,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),
        ],
    )
