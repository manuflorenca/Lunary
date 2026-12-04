
import flet as ft

from styles import colors
from components.luna import luna_avatar

from services.database import (
    get_today_duration,
    get_streak,
)

from services.settings import get_settings
from services.statistics import duration_label
from services.wardrobe import get_wardrobe


def home_view(page: ft.Page, on_start=None):

    # ==========================
    # CONFIGURAÇÕES DO USUÁRIO
    # ==========================

    settings = get_settings()

    user_name = (
        settings["display_name"]
        or "estudante"
    )

    daily_goal_seconds = (
        settings["daily_goal_minutes"] * 60
    )

    # ==========================
    # DADOS DE ESTUDOS
    # ==========================

    today_seconds = get_today_duration()

    streak = get_streak()

    progress = min(
        today_seconds / daily_goal_seconds,
        1,
    )

    percentage = int(progress * 100)

    remaining_seconds = max(
        daily_goal_seconds - today_seconds,
        0,
    )

    # ==========================
    # PERSONALIZAÇÃO DA LUNA
    # ==========================

    wardrobe = get_wardrobe()

    accessory = wardrobe["equipped_item"]

    if progress >= 1:

        luna_message = (
            "Você alcançou sua meta! Parabéns! ♡"
        )

    elif today_seconds == 0:

        luna_message = (
            "Vamos estudar juntinhos?"
        )

    else:

        luna_message = (
            "Você está indo muito bem! ♡"
        )

    # ==========================
    # CARTÕES DE RESUMO
    # ==========================

    def summary_card(icon, icon_color, label, value):

        return ft.Container(
            expand=True,
            bgcolor=colors.WHITE,
            border_radius=20,
            padding=16,

            content=ft.Column(
                spacing=8,

                controls=[

                    ft.Icon(
                        icon,
                        color=icon_color,
                    ),

                    ft.Text(
                        label,
                        size=14,
                        color=colors.TEXT_SECONDARY,
                    ),

                    ft.Text(
                        value,
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                    ),
                ],
            ),
        )

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    return ft.Column(
        spacing=16,
        expand=True,
        scroll=ft.ScrollMode.AUTO,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            # NOVO CABEÇALHO

            ft.Row(
                alignment=(
                    ft.MainAxisAlignment.SPACE_BETWEEN
                ),

                vertical_alignment=(
                    ft.CrossAxisAlignment.CENTER
                ),

                controls=[

                    ft.Image(
                        src="brand/lunary_horizontal.png",
                        width=185,
                        height=60,
                        fit=ft.BoxFit.CONTAIN,
                    ),

                    ft.Icon(
                        ft.Icons.NOTIFICATIONS_NONE,
                        color=colors.PRIMARY,
                        size=25,
                    ),
                ],
            ),

            ft.Text(
                "Seu cantinho de estudos",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            ft.Text(
                f"Olá, {user_name}! ♡",
                size=28,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            # CARTÃO DA LUNA

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=16,

                content=ft.Column(
                    spacing=8,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Text(
                            luna_message,
                            size=16,
                            color=colors.PRIMARY,
                            text_align=ft.TextAlign.CENTER,
                        ),

                        luna_avatar(
                            size=150,
                            accessory=accessory,
                        ),

                        ft.Text(
                            "Luna ♡",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            accessory["name"],
                            size=12,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            # RESUMO DOS ESTUDOS

            ft.Row(
                spacing=12,

                controls=[

                    summary_card(
                        ft.Icons.ACCESS_TIME,
                        colors.PRIMARY,
                        "Estudado hoje",
                        duration_label(today_seconds),
                    ),

                    summary_card(
                        ft.Icons.LOCAL_FIRE_DEPARTMENT,
                        colors.DUSTY_ROSE,
                        "Sequência",
                        f"{streak} "
                        f"{'dia' if streak == 1 else 'dias'}",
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
                    alignment=(
                        ft.MainAxisAlignment.CENTER
                    ),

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
                                ft.MainAxisAlignment
                                .SPACE_BETWEEN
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
                                    weight=ft.FontWeight.BOLD,
                                    color=colors.PRIMARY,
                                ),
                            ],
                        ),

                        ft.ProgressBar(
                            value=progress,
                            color="#91AD8A",
                            bgcolor=colors.SECONDARY,
                        ),

                        ft.Text(
                            f"{duration_label(today_seconds)} "
                            f"de {duration_label(daily_goal_seconds)}",

                            size=13,
                            color=colors.TEXT_SECONDARY,
                        ),

                        ft.Text(

                            "Meta concluída! "
                            "Você merece descansar. ♡"

                            if progress >= 1

                            else

                            f"Faltam "
                            f"{duration_label(remaining_seconds)} "
                            f"para sua meta.",

                            size=12,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),
        ],
    )
