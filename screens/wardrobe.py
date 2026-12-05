# LUNARY_DARKMODE_SECUNDARIAS_V1
from styles.appearance import secondary_colors

import sqlite3
import flet as ft

from styles import colors
from components.luna import luna_avatar

from services.wardrobe import (
    get_wardrobe,
    equip_accessory,
)

from services.statistics import duration_label


def wardrobe_view(page: ft.Page, on_back):

    # ==========================
    # ELEMENTOS DINÂMICOS
    # ==========================

    colors = secondary_colors(page)

    preview = ft.Column(
        spacing=8,
        horizontal_alignment=(
            ft.CrossAxisAlignment.CENTER
        ),
    )

    accessories_list = ft.Column(
        spacing=12,
        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    unlocked_text = ft.Text(
        "",
        size=14,
        color=colors.TEXT_SECONDARY,
    )

    progress_bar = ft.ProgressBar(
        value=0,
        color=colors.GREEN_PROGRESS,
        bgcolor=colors.SECONDARY,
    )

    message = ft.Text(
        "",
        size=13,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
        visible=False,
    )

    # ==========================
    # EQUIPAR ACESSÓRIO
    # ==========================

    async def select_accessory(accessory_id):

        try:

            equip_accessory(accessory_id)

            message.value = (
                "Visual da Luna atualizado! ♡"
            )

            message.color = colors.PRIMARY

            render()

        except ValueError as error:

            message.value = str(error)
            message.color = colors.ERROR

        except sqlite3.Error:

            message.value = (
                "Não foi possível salvar "
                "o acessório."
            )

            message.color = colors.ERROR

        message.visible = True

        page.update()

    def accessory_handler(accessory_id):

        async def handler(e):

            await select_accessory(accessory_id)

        return handler

    # ==========================
    # CARTÃO DO ACESSÓRIO
    # ==========================

    def accessory_card(item, equipped_id):

        unlocked = item["unlocked"]

        equipped = (
            item["id"] == equipped_id
        )

        required = item["hours"] * 3600

        progress = (
            1.0

            if required == 0

            else min(
                (required - item["remaining"])
                / required,
                1,
            )
        )

        if equipped:

            button_label = "Equipado"

        elif unlocked:

            button_label = "Equipar"

        else:

            button_label = "Bloqueado"

        return ft.Container(
            expand=True,
            height=255,

            bgcolor=(
                colors.SECONDARY
                if equipped
                else colors.WHITE
            ),

            border_radius=20,
            padding=12,

            content=ft.Column(
                spacing=8,

                horizontal_alignment=(
                    ft.CrossAxisAlignment.STRETCH
                ),

                alignment=ft.MainAxisAlignment.START,

                controls=[

                    # Ícone do acessório

                    ft.Container(
                        height=65,
                        border_radius=16,

                        bgcolor=(
                            item["color"]

                            if unlocked

                            else colors.BACKGROUND
                        ),

                        alignment=ft.Alignment.CENTER,

                        content=ft.Text(
                            item["icon"],
                            size=34,

                            opacity=(
                                1.0
                                if unlocked
                                else 0.4
                            ),
                        ),
                    ),

                    # Nome do acessório

                    ft.Container(
                        height=38,
                        alignment=ft.Alignment.CENTER,

                        content=ft.Text(
                            item["name"],
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color=colors.TEXT_PRIMARY,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ),

                    # Requisito

                    ft.Text(

                        "Acessório inicial"

                        if item["hours"] == 0

                        else f'{item["hours"]}h de estudo',

                        size=12,
                        color=colors.TEXT_SECONDARY,
                        text_align=ft.TextAlign.CENTER,
                    ),

                    # Progresso

                    ft.ProgressBar(
                        value=progress,

                        color=(
                            colors.GREEN_PROGRESS

                            if unlocked

                            else colors.PRIMARY
                        ),

                        bgcolor=colors.BACKGROUND,
                    ),

                    ft.Text(

                        "Disponível!"

                        if unlocked

                        else (
                            "Faltam "
                            + duration_label(
                                item["remaining"]
                            )
                        ),

                        size=11,
                        color=colors.TEXT_SECONDARY,
                        text_align=ft.TextAlign.CENTER,
                    ),

                    # Botão do acessório

                    ft.Container(
                        height=36,
                        border_radius=12,
                        alignment=ft.Alignment.CENTER,

                        bgcolor=(
                            colors.SAGE_GREEN

                            if equipped

                            else colors.PRIMARY

                            if unlocked

                            else colors.BACKGROUND
                        ),

                        disabled=(
                            not unlocked or equipped
                        ),

                        content=ft.Row(
                            spacing=4,

                            alignment=(
                                ft.MainAxisAlignment.CENTER
                            ),

                            controls=[

                                ft.Icon(
                                    ft.Icons.CHECK

                                    if unlocked

                                    else ft.Icons.LOCK_OUTLINE,

                                    size=14,

                                    color=(
                                        colors.BUTTON_TEXT

                                        if unlocked
                                        and not equipped

                                        else colors.PRIMARY
                                    ),
                                ),

                                ft.Text(
                                    button_label,
                                    size=11,
                                    weight=ft.FontWeight.BOLD,

                                    color=(
                                        colors.BUTTON_TEXT

                                        if unlocked
                                        and not equipped

                                        else colors.PRIMARY
                                    ),
                                ),
                            ],
                        ),

                        on_click=accessory_handler(
                            item["id"]
                        ),
                    ),
                ],
            ),
        )

    # ==========================
    # RENDERIZAR GUARDA-ROUPA
    # ==========================

    def render():

        data = get_wardrobe()

        items = data["items"]

        equipped = data["equipped_item"]

        preview.controls = [

            luna_avatar(
                size=160,
                accessory=equipped,
            ),

            ft.Text(
                "Luna ♡",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=colors.PRIMARY,
            ),

            ft.Text(
                equipped["name"],
                size=14,
                color=colors.PRIMARY,
            ),

            ft.Text(
                duration_label(data["total"])
                + " de estudo",

                size=12,
                color=colors.TEXT_SECONDARY,
            ),
        ]

        unlocked_text.value = (
            f'{data["unlocked_count"]} de '
            f'{len(items)} acessórios desbloqueados'
        )

        progress_bar.value = (
            data["unlocked_count"] / len(items)
        )

        # Criar linhas com altura definida

        rows = []

        for index in range(0, len(items), 2):

            rows.append(

                ft.Row(
                    height=255,
                    spacing=12,

                    vertical_alignment=(
                        ft.CrossAxisAlignment.START
                    ),

                    controls=[

                        accessory_card(
                            item,
                            data["equipped"],
                        )

                        for item in items[index:index + 2]
                    ],
                )
            )

        accessories_list.controls = rows

    render()

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    return ft.Column(
        expand=True,
        spacing=14,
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
                        "Minha Luna",
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),

            ft.Text(
                "Uma companheira com seu jeitinho. ♡",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            # Prévia da Luna

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=28,
                padding=16,
                content=preview,
            ),

            message,

            # Guarda-roupa

            ft.Text(
                "Meu guarda-roupa",
                size=20,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            unlocked_text,

            progress_bar,

            accessories_list,

            # Mensagem motivacional

            ft.Container(
                bgcolor=colors.SAGE_GREEN,
                border_radius=20,
                padding=16,

                content=ft.Row(
                    spacing=12,

                    controls=[

                        ft.Icon(
                            ft.Icons.PETS,
                            size=30,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            "Todos os acessórios são "
                            "gratuitos. Continue estudando "
                            "no seu próprio ritmo! ♡",

                            size=13,
                            color=colors.TEXT_PRIMARY,
                            expand=True,
                        ),
                    ],
                ),
            ),
        ],
    )
