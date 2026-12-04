
import flet as ft

from datetime import date

from styles import colors

from services.database import (
    get_sessions,
    get_total_duration,
    format_duration,
)


def history_view(page: ft.Page):

    sessions = get_sessions()

    total = get_total_duration()

    session_cards = []

    # ==========================
    # CARTÕES DE ESTUDO
    # ==========================

    for session in sessions:

        formatted_date = date.fromisoformat(
            session["study_date"]
        ).strftime("%d/%m/%Y")

        mode_label = (
            "Cronômetro"
            if session["mode"] == "Livre"
            else session["mode"]
        )

        session_cards.append(

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=16,
                padding=14,

                content=ft.Row(
                    spacing=12,

                    controls=[

                        ft.Container(
                            bgcolor=colors.SECONDARY,
                            border_radius=12,
                            padding=12,

                            content=ft.Icon(
                                ft.Icons.BOOK_OUTLINED,
                                color=colors.PRIMARY,
                            ),
                        ),

                        ft.Column(
                            expand=True,
                            spacing=4,

                            controls=[
                                ft.Text(
                                    session["subject"],
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                    color=colors.TEXT_PRIMARY,
                                ),

                                ft.Text(
                                    f"{formatted_date} · "
                                    f"{mode_label}",
                                    size=12,
                                    color=colors.TEXT_SECONDARY,
                                ),
                            ],
                        ),

                        ft.Text(
                            format_duration(
                                session["duration"]
                            ),
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            )
        )

    # ==========================
    # HISTÓRICO VAZIO
    # ==========================

    if not sessions:

        session_cards.append(

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=24,

                content=ft.Column(
                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),
                    spacing=12,

                    controls=[

                        ft.Image(
                            src="luna/luna_default.png",
                            width=130,
                            height=130,
                        ),

                        ft.Text(
                            "Sua jornada começa aqui!",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                            text_align=ft.TextAlign.CENTER,
                        ),

                        ft.Text(
                            "Conclua sua primeira sessão "
                            "de estudos para vê-la aqui. ♡",
                            size=14,
                            color=colors.TEXT_SECONDARY,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
            )
        )

    # ==========================
    # INTERFACE
    # ==========================

    return ft.Column(
        expand=True,
        spacing=16,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,

        controls=[

            ft.Text(
                "Meu histórico",
                size=28,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            ft.Text(
                "Cada sessão faz parte da sua jornada. ♡",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            # Resumo geral

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=20,

                content=ft.Column(
                    spacing=8,

                    controls=[

                        ft.Text(
                            "Tempo total estudado",
                            size=14,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            format_duration(total),
                            size=36,
                            weight=ft.FontWeight.BOLD,
                            color=colors.TEXT_PRIMARY,
                        ),

                        ft.Text(
                            f"{len(sessions)} sessões registradas",
                            size=14,
                            color=colors.TEXT_SECONDARY,
                        ),
                    ],
                ),
            ),

            ft.Text(
                "Sessões recentes",
                size=18,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            *session_cards,
        ],
    )
