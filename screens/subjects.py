# LUNARY_DARKMODE_SECUNDARIAS_V1
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
from styles.appearance import secondary_colors

import sqlite3
import flet as ft
from components.empty_state import luna_empty_state

from styles import colors

from services.subjects import (
    PALETTE,
    list_subjects,
    save_subject,
    set_subject_active,
)

from services.statistics import duration_label


# ==========================
# TELA DE PERFIL
# ==========================

def profile_view(page, on_subjects):

    return ft.Column(
        expand=True,
        spacing=16,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,

        controls=[

            ft.Text(
                tr("Meu perfil"),
                size=28,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=20,

                content=ft.Column(
                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Image(
                            src="luna/luna_default.png",
                            width=130,
                            height=130,
                        ),

                        ft.Text(
                            tr("Meu cantinho ♡"),
                            size=22,
                            weight=ft.FontWeight.BOLD,
                        ),

                        ft.Text(
                            tr("Sua jornada de estudos"),
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=18,
                padding=16,
                on_click=on_subjects,

                content=ft.Row(
                    controls=[

                        ft.Icon(
                            ft.Icons.BOOK_OUTLINED,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            tr("Minhas matérias"),
                            expand=True,
                            weight=ft.FontWeight.BOLD,
                        ),

                        ft.Icon(
                            ft.Icons.CHEVRON_RIGHT,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            ft.Text(
                tr("Mais configurações em breve."),
                size=13,
                color=colors.TEXT_SECONDARY,
            ),
        ],
    )


# ==========================
# TELA DE MATÉRIAS
# ==========================

def subjects_view(page, on_back):

    colors = secondary_colors(page)

    editing_id = None

    selected_color = PALETTE[0]

    name_field = ft.TextField(
        label=tr("Nome da matéria"),
        max_length=40,
        border_radius=16,
        border_color=colors.SECONDARY,
    )

    heading = ft.Text(
        tr("Nova matéria"),
        size=18,
        weight=ft.FontWeight.BOLD,
    )

    message = ft.Text(
        tr(""),
        size=13,
        color=colors.PRIMARY,
    )

    palette = ft.Row(
        spacing=8,
        wrap=True,
    )

    cards = ft.Column(
        spacing=10,
        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    save_label = ft.Text(
        tr("Criar matéria"),
        color=colors.BUTTON_TEXT,
        weight=ft.FontWeight.BOLD,
    )

    # Eventos dos botões

    def handler_for(action, value):

        async def handler(e):

            await action(value)

        return handler

    # ==========================
    # PALETA DE CORES
    # ==========================

    def render_palette():

        palette.controls = [

            ft.Container(
                width=36,
                height=36,
                bgcolor=c,
                border_radius=18,
                alignment=ft.Alignment.CENTER,

                content=(
                    ft.Icon(
                        ft.Icons.CHECK,
                        color=colors.SUBJECT_INK,
                        size=20,
                    )

                    if c == selected_color

                    else None
                ),

                on_click=handler_for(
                    choose_color, c
                ),
            )

            for c in PALETTE
        ]

    async def choose_color(c):

        nonlocal selected_color

        selected_color = c

        render_palette()

        page.update()

    # ==========================
    # LIMPAR FORMULÁRIO
    # ==========================

    def reset_form():

        nonlocal editing_id, selected_color

        editing_id = None
        selected_color = PALETTE[0]

        name_field.value = ""

        heading.value = tr("Nova matéria")

        save_label.value = tr("Criar matéria")

        cancel_button.visible = False

        render_palette()

    async def cancel(e):

        reset_form()

        message.value = tr("")

        page.update()

    # ==========================
    # EDITAR MATÉRIA
    # ==========================

    async def edit(item):

        nonlocal editing_id, selected_color

        editing_id = item["id"]

        selected_color = item["color"]

        name_field.value = item["name"]

        heading.value = tr("Editar matéria")

        save_label.value = tr("Salvar alterações")

        cancel_button.visible = True

        message.value = (
            tr("Edite o formulário acima.")
        )

        render_palette()

        page.update()

    # ==========================
    # ARQUIVAR OU RESTAURAR
    # ==========================

    async def toggle_archive(item):

        try:

            set_subject_active(
                item["id"],
                not item["active"],
            )

            if editing_id == item["id"]:
                reset_form()

            message.value = (
                tr("Matéria arquivada. Histórico preservado."

                if item["active"]

                else "Matéria restaurada!")
            )

            render_cards()

        except sqlite3.Error:

            message.value = (
                tr("Não foi possível atualizar "
                "a matéria. Tente novamente.")
            )

        page.update()

    # ==========================
    # SALVAR MATÉRIA
    # ==========================

    async def save(e):

        try:

            save_subject(
                name_field.value or "",
                selected_color,
                editing_id,
            )

            message.value = (
                tr("Matéria atualizada!"

                if editing_id

                else "Matéria criada! ♡")
            )

            reset_form()

            render_cards()

        except (ValueError, sqlite3.Error) as error:

            message.value = (
                tr(str(error)

                if isinstance(error, ValueError)

                else "Não foi possível salvar. "
                     "Tente novamente.")
            )

        page.update()

    # ==========================
    # LISTAR MATÉRIAS
    # ==========================

    def render_cards():

        items = list_subjects()

        controls = []

        for active, label in [
            (True, "Minhas matérias"),
            (False, "Arquivadas"),
        ]:

            group = [
                item for item in items
                if bool(item["active"]) == active
            ]

            if not group and not active:
                continue

            controls.append(

                ft.Text(
                    tr(label),
                    size=18,
                    weight=ft.FontWeight.BOLD,
                )
            )

            if not group:

                controls.append(

                    luna_empty_state(page, "Vamos organizar seus estudos?",
                                     "Crie ou reative uma matéria para começar.")
                )

            for item in group:

                controls.append(

                    ft.Container(
                        bgcolor=colors.WHITE,
                        border_radius=16,
                        padding=10,

                        content=ft.Column(
                            spacing=4,

                            controls=[

                                ft.Row(
                                    spacing=10,

                                    controls=[

                                        ft.Container(
                                            bgcolor=item["color"],
                                            border_radius=12,
                                            padding=10,

                                            content=ft.Icon(
                                                ft.Icons.BOOK_OUTLINED,
                                                color=colors.SUBJECT_INK,
                                            ),
                                        ),

                                        ft.Column(
                                            expand=True,
                                            spacing=4,

                                            controls=[

                                                ft.Text(
                                                    item["name"],
                                                    weight=ft.FontWeight.BOLD,
                                                    color=colors.TEXT_PRIMARY,
                                                ),

                                                ft.Text(
                                                    tr(duration_label(
                                                        item["total_seconds"]
                                                    ) + " estudados"),

                                                    size=12,
                                                    color=colors.TEXT_SECONDARY,
                                                ),
                                            ],
                                        ),

                                        ft.IconButton(
                                            icon=ft.Icons.EDIT,
                                            icon_color=colors.PRIMARY,
                                            tooltip=tr("Editar"),

                                            on_click=handler_for(
                                                edit, item
                                            ),
                                        ),
                                    ],
                                ),

                                ft.Container(
                                    alignment=ft.Alignment.CENTER,
                                    padding=8,
                                    border_radius=10,
                                    bgcolor=colors.BACKGROUND,

                                    content=ft.Text(
                                        tr("Arquivar"

                                        if active

                                        else "Restaurar"),

                                        size=13,
                                        color=colors.PRIMARY,
                                    ),

                                    on_click=handler_for(
                                        toggle_archive,
                                        item,
                                    ),
                                ),
                            ],
                        ),
                    )
                )

        cards.controls = controls

    # ==========================
    # BOTÃO CANCELAR
    # ==========================

    cancel_button = ft.Container(
        visible=False,
        padding=10,
        alignment=ft.Alignment.CENTER,

        content=ft.Text(
            tr("Cancelar edição"),
            color=colors.PRIMARY,
        ),

        on_click=cancel,
    )

    render_palette()

    render_cards()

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
                        on_click=on_back,
                        icon_color=colors.PRIMARY,
                    ),

                    ft.Text(
                        tr("Minhas matérias"),
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        expand=True,
                    ),
                ],
            ),

            ft.Text(
                tr("Organize seus estudos do seu jeitinho. ♡"),
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=24,
                padding=16,

                content=ft.Column(
                    spacing=12,

                    controls=[

                        heading,

                        name_field,

                        ft.Text(
                            tr("Escolha uma cor"),
                            color=colors.TEXT_SECONDARY,
                        ),

                        palette,

                        ft.Container(
                            bgcolor=colors.PRIMARY,
                            border_radius=16,
                            padding=14,
                            alignment=ft.Alignment.CENTER,
                            content=save_label,
                            on_click=save,
                        ),

                        cancel_button,

                        message,
                    ],
                ),
            ),

            cards,
        ],
    )
