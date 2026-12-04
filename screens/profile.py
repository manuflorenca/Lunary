
import sqlite3
import flet as ft

from styles import colors

from services.settings import (
    get_settings,
    save_name,
    save_daily_goal,
    MIN_GOAL,
    MAX_GOAL,
)

from services.database import get_today_duration

from services.statistics import duration_label


# ==========================
# COMPONENTES REUTILIZÁVEIS
# ==========================

def primary_button(label, action):

    return ft.Container(
        bgcolor=colors.PRIMARY,
        border_radius=16,
        padding=14,
        alignment=ft.Alignment.CENTER,
        on_click=action,

        content=ft.Text(
            label,
            size=15,
            weight=ft.FontWeight.BOLD,
            color=colors.WHITE,
            text_align=ft.TextAlign.CENTER,
        ),
    )


def menu_card(title, subtitle, icon, action):

    return ft.Container(
        bgcolor=colors.WHITE,
        border_radius=20,
        padding=16,
        on_click=action,

        content=ft.Row(
            spacing=12,

            controls=[

                ft.Container(
                    bgcolor=colors.SECONDARY,
                    border_radius=12,
                    padding=10,

                    content=ft.Icon(
                        icon,
                        color=colors.PRIMARY,
                    ),
                ),

                ft.Column(
                    expand=True,
                    spacing=4,

                    controls=[

                        ft.Text(
                            title,
                            size=16,
                            weight=ft.FontWeight.BOLD,
                            color=colors.TEXT_PRIMARY,
                        ),

                        ft.Text(
                            subtitle,
                            size=12,
                            color=colors.TEXT_SECONDARY,
                        ),
                    ],
                ),

                ft.Icon(
                    ft.Icons.CHEVRON_RIGHT,
                    color=colors.PRIMARY,
                ),
            ],
        ),
    )


# ==========================
# TELA DE PERFIL
# ==========================

def profile_view(
    page: ft.Page,
    on_subjects,
    on_goals,
):

    settings = get_settings()

    current_name = settings["display_name"]

    current_goal = settings["daily_goal_minutes"]

    profile_name = ft.Text(
        current_name or "Meu cantinho ♡",
        size=24,
        weight=ft.FontWeight.BOLD,
        color=colors.TEXT_PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    name_field = ft.TextField(
        label="Como podemos chamar você?",
        value=current_name,
        max_length=40,
        border_radius=16,
        border_color=colors.SECONDARY,
    )

    message = ft.Text(
        "",
        size=13,
        color=colors.PRIMARY,
    )

    # Salvar nome do usuário

    async def update_name(e):

        try:

            save_name(
                name_field.value or ""
            )

            updated_name = get_settings()[
                "display_name"
            ]

            name_field.value = updated_name

            profile_name.value = (
                updated_name or "Meu cantinho ♡"
            )

            message.value = (
                "Seu perfil foi atualizado! ♡"
            )

            message.color = colors.PRIMARY

        except ValueError as error:

            message.value = str(error)
            message.color = "#AD6262"

        except sqlite3.Error:

            message.value = (
                "Não foi possível salvar seu nome."
            )

            message.color = "#AD6262"

        page.update()

    # Interface do perfil

    return ft.Column(
        expand=True,
        spacing=16,
        scroll=ft.ScrollMode.AUTO,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            ft.Text(
                "Meu perfil",
                size=28,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            ft.Text(
                "Seu cantinho no Lunary. ♡",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            # Cartão do perfil

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=20,

                content=ft.Column(
                    spacing=8,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Image(
                            src="luna/luna_default.png",
                            width=140,
                            height=140,
                        ),

                        profile_name,

                        ft.Text(
                            "Sua jornada de estudos",
                            size=14,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            # Editar nome

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=24,
                padding=16,

                content=ft.Column(
                    spacing=12,

                    controls=[

                        ft.Text(
                            "Personalize seu perfil",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=colors.TEXT_PRIMARY,
                        ),

                        name_field,

                        primary_button(
                            "Salvar nome",
                            update_name,
                        ),

                        message,
                    ],
                ),
            ),

            ft.Text(
                "Minha organização",
                size=18,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            # Acesso às matérias

            menu_card(
                "Minhas matérias",
                "Organize suas disciplinas",
                ft.Icons.BOOK_OUTLINED,
                on_subjects,
            ),

            # Acesso às metas

            menu_card(
                "Minhas metas",
                "Meta diária: " + duration_label(
                    current_goal * 60
                ),
                ft.Icons.TRACK_CHANGES,
                on_goals,
            ),

            # Informações de privacidade

            ft.Container(
                bgcolor=colors.SAGE_GREEN,
                border_radius=18,
                padding=14,

                content=ft.Row(
                    spacing=10,

                    controls=[

                        ft.Icon(
                            ft.Icons.LOCK_OUTLINE,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            "Seus dados ficam armazenados "
                            "somente neste dispositivo.",
                            size=12,
                            color=colors.TEXT_PRIMARY,
                            expand=True,
                        ),
                    ],
                ),
            ),
        ],
    )


# ==========================
# TELA DE METAS
# ==========================

def goals_view(page: ft.Page, on_back):

    settings = get_settings()

    selected_minutes = settings[
        "daily_goal_minutes"
    ]

    saved_minutes = selected_minutes

    goal_text = ft.Text(
        duration_label(selected_minutes * 60),
        size=38,
        weight=ft.FontWeight.BOLD,
        color=colors.TEXT_PRIMARY,
    )

    percentage_text = ft.Text(
        "0%",
        size=20,
        weight=ft.FontWeight.BOLD,
        color=colors.PRIMARY,
    )

    studied_text = ft.Text(
        "",
        size=14,
        color=colors.TEXT_SECONDARY,
    )

    motivation = ft.Text(
        "",
        size=14,
        color=colors.TEXT_PRIMARY,
        expand=True,
    )

    message = ft.Text(
        "",
        size=13,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    progress_bar = ft.ProgressBar(
        value=0,
        color="#91AD8A",
        bgcolor=colors.SECONDARY,
    )

    presets = ft.Row(
        spacing=8,
    )

    # ==========================
    # ATUALIZAR PRÉVIA
    # ==========================

    def refresh_preview():

        today_seconds = get_today_duration()

        goal_seconds = selected_minutes * 60

        progress = min(
            today_seconds / goal_seconds,
            1,
        )

        percentage = int(progress * 100)

        goal_text.value = duration_label(
            goal_seconds
        )

        percentage_text.value = (
            f"{percentage}%"
        )

        progress_bar.value = progress

        studied_text.value = (
            f"{duration_label(today_seconds)} "
            f"de {duration_label(goal_seconds)}"
        )

        if progress >= 1:

            motivation.value = (
                "Você atingiu essa meta hoje! "
                "Aproveite para descansar. ♡"
            )

        else:

            motivation.value = (
                "Não importa o tamanho da meta. "
                "Cada pequeno passo conta! ♡"
            )

        render_presets()

    # ==========================
    # ALTERAR META
    # ==========================

    async def change_goal(value):

        nonlocal selected_minutes

        selected_minutes = int(round(value))

        goal_slider.value = selected_minutes

        message.value = (
            "Salve para aplicar sua nova meta."

            if selected_minutes != saved_minutes

            else ""
        )

        message.color = colors.PRIMARY

        refresh_preview()

        page.update()

    async def slider_changed(e):

        await change_goal(
            e.control.value
        )

    goal_slider = ft.Slider(
        min=MIN_GOAL,
        max=MAX_GOAL,
        divisions=31,
        value=selected_minutes,
        active_color=colors.PRIMARY,
        inactive_color=colors.WHITE,
        on_change=slider_changed,
    )

    # ==========================
    # METAS PREDEFINIDAS
    # ==========================

    def preset_handler(value):

        async def handler(e):

            await change_goal(value)

        return handler

    def render_presets():

        presets.controls = [

            ft.Container(
                expand=True,
                padding=10,
                border_radius=12,

                bgcolor=(
                    colors.PRIMARY
                    if value == selected_minutes
                    else colors.WHITE
                ),

                alignment=ft.Alignment.CENTER,

                content=ft.Text(
                    label,
                    size=12,
                    weight=ft.FontWeight.BOLD,

                    color=(
                        colors.WHITE
                        if value == selected_minutes
                        else colors.PRIMARY
                    ),
                ),

                on_click=preset_handler(value),
            )

            for value, label in [
                (30, "30 min"),
                (60, "1h"),
                (120, "2h"),
                (240, "4h"),
            ]
        ]

    # ==========================
    # SALVAR META
    # ==========================

    async def save_goal(e):

        nonlocal saved_minutes

        try:

            save_daily_goal(
                selected_minutes
            )

            saved_minutes = selected_minutes

            message.value = (
                "Sua meta foi salva com sucesso! ♡"
            )

            message.color = colors.PRIMARY

            refresh_preview()

        except ValueError as error:

            message.value = str(error)
            message.color = "#AD6262"

        except sqlite3.Error:

            message.value = (
                "Não foi possível salvar sua meta."
            )

            message.color = "#AD6262"

        page.update()

    refresh_preview()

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

            ft.Row(
                controls=[

                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_LEFT,
                        icon_color=colors.PRIMARY,
                        on_click=on_back,
                    ),

                    ft.Text(
                        "Minhas metas",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),

            ft.Text(
                "Evolua no seu próprio ritmo. ♡",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            # Configuração da meta

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=20,

                content=ft.Column(
                    spacing=12,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Icon(
                            ft.Icons.TRACK_CHANGES,
                            size=44,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            "Minha meta diária",
                            size=16,
                            color=colors.PRIMARY,
                        ),

                        goal_text,

                        goal_slider,

                        ft.Row(
                            alignment=(
                                ft.MainAxisAlignment.SPACE_BETWEEN
                            ),

                            controls=[

                                ft.Text(
                                    "15 min",
                                    size=12,
                                    color=colors.PRIMARY,
                                ),

                                ft.Text(
                                    "8 horas",
                                    size=12,
                                    color=colors.PRIMARY,
                                ),
                            ],
                        ),

                        presets,
                    ],
                ),
            ),

            # Progresso de hoje

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=24,
                padding=16,

                content=ft.Column(
                    spacing=12,

                    controls=[

                        ft.Row(
                            alignment=(
                                ft.MainAxisAlignment.SPACE_BETWEEN
                            ),

                            controls=[

                                ft.Text(
                                    "Progresso de hoje",
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                ),

                                percentage_text,
                            ],
                        ),

                        progress_bar,

                        studied_text,

                        ft.Text(
                            "Prévia da meta selecionada",
                            size=12,
                            color=colors.TEXT_SECONDARY,
                        ),
                    ],
                ),
            ),

            primary_button(
                "Salvar minha meta",
                save_goal,
            ),

            message,

            # Mensagem da Luna

            ft.Container(
                bgcolor=colors.SAGE_GREEN,
                border_radius=20,
                padding=14,

                content=ft.Row(
                    spacing=12,

                    controls=[

                        ft.Image(
                            src="luna/luna_default.png",
                            width=75,
                            height=75,
                        ),

                        motivation,
                    ],
                ),
            ),
        ],
    )
