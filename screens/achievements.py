# LUNARY_DARKMODE_SECUNDARIAS_V1
from styles.appearance import secondary_colors

import flet as ft

from styles import colors

from services.achievements import (
    LEVELS,
    get_achievements,
)

from services.statistics import duration_label


def achievements_view(page: ft.Page, on_back):

    colors = secondary_colors(page)

    data = get_achievements()

    level = data["level"]

    next_level = data["next_level"]

    progress = data["progress"]

    badges = data["badges"]

    unlocked_count = sum(
        badge["unlocked"]
        for badge in badges
    )

    # ==========================
    # COMPONENTES AUXILIARES
    # ==========================

    def section_title(text):

        return ft.Text(
            text,
            size=18,
            weight=ft.FontWeight.BOLD,
            color=colors.TEXT_PRIMARY,
        )

    # ==========================
    # CARTÃO DO NÍVEL ATUAL
    # ==========================

    level_card = ft.Container(
        bgcolor=colors.SECONDARY,
        border_radius=28,
        padding=24,

        content=ft.Column(
            spacing=10,

            horizontal_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),

            controls=[

                ft.Text(
                    level["moon"],
                    size=88,
                    text_align=ft.TextAlign.CENTER,
                ),

                ft.Text(
                    f'NÍVEL {data["level_index"] + 1}',
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=colors.PRIMARY,
                ),

                ft.Text(
                    level["name"],
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY,
                    text_align=ft.TextAlign.CENTER,
                ),

                ft.Text(
                    duration_label(data["total"])
                    + " de estudo",

                    size=15,
                    color=colors.PRIMARY,
                ),

                ft.Container(height=8),

                ft.ProgressBar(
                    value=progress,
                    color=colors.PRIMARY,
                    bgcolor=colors.WHITE,
                ),

                ft.Text(
                    f"{int(progress * 100)}%",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=colors.PRIMARY,
                ),

                ft.Text(

                    (
                        f'Faltam '
                        f'{duration_label(data["remaining"])} '
                        f'para {next_level["name"]}.'
                    )

                    if next_level

                    else

                    "Você alcançou a última fase! ♡",

                    size=13,
                    color=colors.TEXT_SECONDARY,
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
        ),
    )

    # ==========================
    # FASES LUNARES
    # ==========================

    phase_controls = []

    for index, phase in enumerate(LEVELS):

        unlocked = (
            index <= data["level_index"]
        )

        is_current = (
            index == data["level_index"]
        )

        phase_controls.append(

            ft.Container(
                bgcolor=(
                    colors.SECONDARY

                    if is_current

                    else colors.WHITE
                ),

                border_radius=16,
                padding=12,

                content=ft.Row(
                    spacing=12,

                    controls=[

                        ft.Container(
                            width=50,
                            height=50,

                            bgcolor=(
                                colors.MOON_GOLD

                                if unlocked

                                else colors.BACKGROUND
                            ),

                            border_radius=16,

                            alignment=ft.Alignment.CENTER,

                            content=ft.Text(
                                phase["moon"],
                                size=28,
                            ),
                        ),

                        ft.Column(
                            expand=True,
                            spacing=4,

                            controls=[

                                ft.Text(
                                    phase["name"],
                                    size=15,
                                    weight=ft.FontWeight.BOLD,
                                    color=colors.TEXT_PRIMARY,
                                ),

                                ft.Text(

                                    "Seu nível atual"

                                    if is_current

                                    else

                                    f'{phase["hours"]}h de estudo',

                                    size=12,
                                    color=colors.TEXT_SECONDARY,
                                ),
                            ],
                        ),

                        ft.Icon(

                            ft.Icons.CHECK_CIRCLE_OUTLINE

                            if unlocked

                            else ft.Icons.LOCK_OUTLINE,

                            color=(
                                colors.SUCCESS

                                if unlocked

                                else colors.TEXT_SECONDARY
                            ),

                            size=22,
                        ),
                    ],
                ),
            )
        )

    # ==========================
    # CARTÕES DE CONQUISTAS
    # ==========================

    def badge_card(badge):

        unlocked = badge["unlocked"]

        badge_progress = min(
            badge["value"] / badge["target"],
            1,
        )

        return ft.Container(
            expand=True,
            bgcolor=colors.WHITE,
            border_radius=20,
            padding=12,

            content=ft.Column(
                spacing=8,

                horizontal_alignment=(
                    ft.CrossAxisAlignment.CENTER
                ),

                controls=[

                    ft.Container(
                        width=64,
                        height=64,

                        bgcolor=(
                            colors.MOON_GOLD

                            if unlocked

                            else colors.BACKGROUND
                        ),

                        border_radius=32,

                        alignment=ft.Alignment.CENTER,

                        content=ft.Text(
                            badge["icon"],
                            size=32,

                            opacity=(
                                1.0
                                if unlocked
                                else 0.4
                            ),
                        ),
                    ),

                    ft.Text(
                        badge["name"],
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                        text_align=ft.TextAlign.CENTER,
                    ),

                    ft.Text(
                        badge["description"],
                        size=12,
                        color=colors.TEXT_SECONDARY,
                        text_align=ft.TextAlign.CENTER,
                    ),

                    ft.ProgressBar(
                        value=badge_progress,

                        color=(
                            colors.GREEN_PROGRESS

                            if unlocked

                            else colors.PRIMARY
                        ),

                        bgcolor=colors.SECONDARY,
                    ),

                    ft.Icon(

                        ft.Icons.CHECK_CIRCLE_OUTLINE

                        if unlocked

                        else ft.Icons.LOCK_OUTLINE,

                        color=(
                            colors.SUCCESS

                            if unlocked

                            else colors.TEXT_SECONDARY
                        ),

                        size=20,
                    ),

                    ft.Text(

                        "Desbloqueada!"

                        if unlocked

                        else f"{int(badge_progress * 100)}%",

                        size=11,
                        color=colors.PRIMARY,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

    # Organizar conquistas em duas colunas

    badge_rows = []

    for index in range(0, len(badges), 2):

        badge_rows.append(

            ft.Row(
                spacing=12,

                vertical_alignment=(
                    ft.CrossAxisAlignment.STRETCH
                ),

                controls=[

                    badge_card(badge)

                    for badge in badges[index:index + 2]
                ],
            )
        )

    # ==========================
    # MENSAGEM DA LUNA
    # ==========================

    luna_card = ft.Container(
        bgcolor=colors.SAGE_GREEN,
        border_radius=24,
        padding=16,

        content=ft.Column(
            spacing=10,

            horizontal_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),

            controls=[

                ft.Image(
                    src="luna/luna_default.png",
                    width=110,
                    height=110,
                ),

                ft.Text(
                    "Cada pequeno passo importa. ♡",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY,
                    text_align=ft.TextAlign.CENTER,
                ),

                ft.Text(
                    "A Luna está feliz por acompanhar "
                    "sua jornada. Continue evoluindo "
                    "no seu próprio ritmo!",

                    size=13,
                    color=colors.TEXT_PRIMARY,
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
        ),
    )

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    return ft.Column(
        expand=True,
        spacing=16,
        scroll=ft.ScrollMode.AUTO,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            # Cabeçalho

            ft.Row(
                spacing=4,

                controls=[

                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_LEFT,
                        icon_color=colors.PRIMARY,
                        on_click=on_back,
                    ),

                    ft.Text(
                        "Minha jornada lunar",
                        size=23,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),

            ft.Text(
                "Cada hora faz você brilhar "
                "um pouco mais. ♡",

                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            level_card,

            # Fases lunares

            section_title(
                "Fases da minha jornada"
            ),

            *phase_controls,

            # Conquistas

            section_title(
                "Minhas conquistas"
            ),

            ft.Text(
                f"{unlocked_count} de {len(badges)} "
                f"conquistas desbloqueadas",

                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            ft.ProgressBar(
                value=unlocked_count / len(badges),
                color=colors.GREEN_PROGRESS,
                bgcolor=colors.SECONDARY,
            ),

            *badge_rows,

            luna_card,
        ],
    )
