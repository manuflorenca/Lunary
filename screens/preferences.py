# LUNARY_DARKMODE_SECUNDARIAS_V1
from styles.appearance import secondary_colors

import sqlite3
import flet as ft

from styles import colors

from services.preferences import (
    get_preferences,
    save_preference,
)


def preferences_view(
    page: ft.Page,
    on_back,
    alerts,
):

    colors = secondary_colors(page)

    preferences = get_preferences()

    message = ft.Text(
        "",
        size=13,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    # ==========================
    # COMPONENTES AUXILIARES
    # ==========================

    def card(controls):

        return ft.Container(
            bgcolor=colors.WHITE,
            border_radius=20,
            padding=16,

            content=ft.Column(
                spacing=12,
                controls=controls,
            ),
        )

    def section_title(text):

        return ft.Text(
            text,
            size=18,
            weight=ft.FontWeight.BOLD,
            color=colors.TEXT_PRIMARY,
        )

    # ==========================
    # INTERRUPTORES
    # ==========================

    def switch_row(
        key,
        title,
        subtitle,
        icon,
    ):

        async def on_change(e):

            previous = preferences[key]

            try:

                value = int(
                    bool(e.control.value)
                )

                save_preference(
                    key,
                    value,
                )

                preferences[key] = value

                message.value = (
                    "Preferência salva! ♡"
                )

                message.color = colors.PRIMARY

                if key == "keep_awake":

                    alerts.refresh_wake()

            except (ValueError, sqlite3.Error):

                e.control.value = bool(previous)

                message.value = (
                    "Não foi possível salvar."
                )

                message.color = colors.ERROR

            page.update()

        return ft.Row(
            spacing=10,

            controls=[

                ft.Icon(
                    icon,
                    color=colors.PRIMARY,
                    size=23,
                ),

                ft.Column(
                    expand=True,
                    spacing=4,

                    controls=[

                        ft.Text(
                            title,
                            size=15,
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

                ft.Switch(
                    value=bool(
                        preferences[key]
                    ),

                    active_color=colors.PRIMARY,

                    on_change=on_change,
                ),
            ],
        )

    # ==========================
    # TESTAR AVISOS
    # ==========================

    async def test_alerts(e):

        e.control.disabled = True

        page.update()

        try:

            current = get_preferences()

            if not any([
                current["sound"],
                current["vibration"],
                current["visual_alerts"],
            ]):

                message.value = (
                    "Ative pelo menos um aviso."
                )

            else:

                errors = await alerts.notify(
                    "A Luna está passando "
                    "para dizer oi! ♡"
                )

                if errors:

                    message.value = (
                        "Não foi possível testar: "
                        + ", ".join(errors)
                    )

                else:

                    message.value = (
                        "Teste enviado! ♡"
                    )

            message.color = colors.PRIMARY

        except Exception as error:

            print("Erro no teste:", error)

            message.value = (
                "Não foi possível testar os avisos."
            )

            message.color = colors.ERROR

        finally:

            e.control.disabled = False

            page.update()

    # ==========================
    # RESUMO DO POMODORO
    # ==========================

    def info_row(label, value):

        return ft.Row(
            alignment=(
                ft.MainAxisAlignment.SPACE_BETWEEN
            ),

            controls=[

                ft.Text(
                    label,
                    size=14,
                    color=colors.TEXT_SECONDARY,
                ),

                ft.Text(
                    value,
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=colors.PRIMARY,
                ),
            ],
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

            ft.Row(
                spacing=4,

                controls=[

                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_LEFT,
                        icon_color=colors.PRIMARY,
                        on_click=on_back,
                    ),

                    ft.Text(
                        "Configurações",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),

            ft.Text(
                "Deixe o Lunary do seu jeitinho. ♡",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            section_title(
                "Preferências de estudo"
            ),

            card([

                switch_row(
                    "sound",
                    "Som ao concluir",
                    "Aviso sonoro ao finalizar uma etapa",
                    ft.Icons.VOLUME_UP,
                ),

                ft.Divider(
                    color=colors.SECONDARY,
                    height=1,
                ),

                switch_row(
                    "vibration",
                    "Vibração",
                    "Em dispositivos compatíveis",
                    ft.Icons.VIBRATION,
                ),

                ft.Divider(
                    color=colors.SECONDARY,
                    height=1,
                ),

                switch_row(
                    "visual_alerts",
                    "Avisos na tela",
                    "Conclusão de foco ou descanso",
                    ft.Icons.NOTIFICATIONS_NONE,
                ),

                ft.Divider(
                    color=colors.SECONDARY,
                    height=1,
                ),

                switch_row(
                    "keep_awake",
                    "Manter tela ligada",
                    "Durante a contagem do cronômetro",
                    ft.Icons.SMARTPHONE,
                ),
            ]),

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=16,
                padding=14,
                alignment=ft.Alignment.CENTER,
                on_click=test_alerts,

                content=ft.Row(
                    alignment=(
                        ft.MainAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Icon(
                            ft.Icons.VOLUME_UP,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            "Testar avisos",
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            message,

            section_title("Pomodoro"),

            card([

                info_row(
                    "Tempo de foco",
                    f'{preferences["focus"]} min',
                ),

                info_row(
                    "Descanso curto",
                    f'{preferences["short"]} min',
                ),

                info_row(
                    "Descanso longo",
                    f'{preferences["long"]} min',
                ),

                info_row(
                    "Ciclos",
                    str(preferences["cycles"]),
                ),

                ft.Text(
                    "Altere esses valores na aba Foco. "
                    "Suas escolhas serão salvas "
                    "automaticamente.",

                    size=12,
                    color=colors.TEXT_SECONDARY,
                ),
            ]),

            section_title("Privacidade"),

            ft.Container(
                bgcolor=colors.SAGE_GREEN,
                border_radius=20,
                padding=16,

                content=ft.Row(
                    spacing=10,

                    controls=[

                        ft.Icon(
                            ft.Icons.LOCK_OUTLINE,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            "Suas preferências e seus "
                            "registros de estudo ficam "
                            "armazenados localmente.",

                            size=13,
                            expand=True,
                            color=colors.TEXT_PRIMARY,
                        ),
                    ],
                ),
            ),

            # Sobre o aplicativo

            ft.Container(
                padding=16,

                content=ft.Column(
                    spacing=6,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Image(
                            src="luna/luna_default.png",
                            width=95,
                            height=95,
                        ),

                        ft.Text(
                            "lunary.",
                            size=24,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            "Versão em desenvolvimento",
                            size=12,
                            color=colors.TEXT_SECONDARY,
                        ),

                        ft.Text(
                            "Transforme tempo em progresso.",
                            size=13,
                            color=colors.PRIMARY,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
            ),
        ],
    )
