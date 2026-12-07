# LUNARY_I18N_LIVE_V1
# LUNARY_TEMPERAMENTO_V1
# LUNARY_MOBILE_V1
# LUNARY_DARKMODE_SECUNDARIAS_V1
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
from styles.appearance import secondary_colors
from services.luna_mood import read_preferences as mood_preferences, set_gentle
from services.luna_mood_ui import open_mood_preview

import sqlite3
import flet as ft
from services.clock_input import format_clock_field

from styles import colors

from services.preferences import (
    get_preferences,
    save_preference,
)


def preferences_view(
    page: ft.Page,
    on_back,
    alerts,
    on_language_changed=None,
):

    colors = secondary_colors(page)

    preferences = get_preferences()

    message = ft.Text(
        tr(""),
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
            tr(text),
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
                    tr("Preferência salva! ♡")
                )

                message.color = colors.PRIMARY

                if key == "keep_awake":

                    alerts.refresh_wake()

            except (ValueError, sqlite3.Error):

                e.control.value = bool(previous)

                message.value = (
                    tr("Não foi possível salvar.")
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
                            tr(title),
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=colors.TEXT_PRIMARY,
                        ),

                        ft.Text(
                            tr(subtitle),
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
                    tr("Ative pelo menos um aviso.")
                )

            else:

                errors = await alerts.notify(
                    "A Luna está passando "
                    "para dizer oi! ♡"
                )

                if errors:

                    message.value = (
                        tr("Não foi possível testar: "
                        + ", ".join(errors))
                    )

                else:

                    message.value = (
                        tr("Teste enviado! ♡")
                    )

            message.color = colors.PRIMARY

        except Exception as error:

            print("Erro no teste:", error)

            message.value = (
                tr("Não foi possível testar os avisos.")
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
                    tr(label),
                    size=14,
                    color=colors.TEXT_SECONDARY,
                ),

                ft.Text(
                    tr(value),
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=colors.PRIMARY,
                ),
            ],
        )

    def temperament_card():
        state = mood_preferences()
        note = ft.Text(tr(''), size=12, color=colors.TEXT_SECONDARY)
        async def change(e):
            try:
                set_gentle(bool(e.control.value))
                note.value = tr('Preferência salva. ♡')
            except OSError as exc:
                print('Luna (preferências):', exc)
                e.control.value = mood_preferences()['gentle']
                note.value = tr('Não foi possível salvar.')
            page.update()
        async def preview(e):
            open_mood_preview(page)
        return card([
            section_title('Temperamento da Luna'),
            ft.Text(tr('A Luna reage à sua rotina, mas você sempre pode estudar no seu ritmo.'),
                    size=12, color=colors.TEXT_SECONDARY),
            ft.Row(controls=[ft.Column(expand=True, spacing=4, controls=[
                ft.Text(tr('Modo gentil'), weight=ft.FontWeight.BOLD, color=colors.TEXT_PRIMARY),
                ft.Text(tr('Desativa as expressões triste e bravinha.'), size=12,
                        color=colors.TEXT_SECONDARY)]),
                ft.Switch(value=state['gentle'], active_color=colors.PRIMARY, on_change=change)]),
            ft.TextButton(tr('Conhecer os temperamentos'), on_click=preview), note])

    # Lembrete opcional; o serviço nativo faz a entrega no Android.
    def reminder_card():
        native = alerts.native
        saved = native.saved_time()
        hour = ft.TextField(label=tr("Horário (HH:MM)"), value=saved or "19:00",
                            max_length=5, on_change=format_clock_field, border_radius=14, border_color=colors.SECONDARY)
        status = ft.Text(tr(f"Horário salvo: {saved}" if saved else "Nenhum lembrete configurado."),
                         color=colors.TEXT_SECONDARY, size=12)

        async def perform(e, action):
            e.control.disabled = True
            page.update()
            try:
                if action == "test":
                    await native.test()
                    status.value = tr("Teste enviado. Confira a central de notificações.")
                elif action == "alarm":
                    playing = await alerts.test_sound()
                    status.value = (tr("Reprodução avançou. Confira se ouve o alarme de 60 segundos."
                                    if playing else "O player não confirmou avanço. Confira o volume de mídia e os logs."))
                elif action == "silence":
                    await alerts.stop_sound()
                    status.value = tr("Alarme silenciado.")
                elif action == "save":
                    selected = await native.schedule_daily(hour.value or "")
                    status.value = tr(f"Lembrete diário agendado para aproximadamente {selected}.")
                else:
                    await native.cancel_daily()
                    status.value = tr("Lembrete cancelado.")
                status.color = colors.PRIMARY
            except Exception as exc:
                print("Notificações:", exc)
                status.value = tr(str(exc) if isinstance(exc, ValueError) else "Não foi possível configurar. Confira as permissões do Android.")
                status.color = colors.ERROR
            finally:
                e.control.disabled = False
                page.update()

        async def test(e):
            await perform(e, "test")
        async def alarm(e):
            await perform(e, "alarm")
        async def silence(e):
            await perform(e, "silence")
        async def save(e):
            await perform(e, "save")
        async def cancel(e):
            await perform(e, "cancel")
        return card([
            section_title("Lembretes de estudo"),
            ft.Text(tr("Receba um convite gentil da Luna no horário escolhido. "
                    "O humor muda as mensagens. Os próximos 30 dias são programados "
                    "e renovados ao abrir o app. O Android pode atrasar a entrega."),
                    color=colors.TEXT_SECONDARY, size=12),
            hour,
            ft.TextButton(tr("Ativar lembrete diário"), on_click=save),
            ft.TextButton(tr("Cancelar lembrete"), on_click=cancel),
            ft.TextButton(tr("Testar notificação do Android"), on_click=test),
            ft.TextButton(tr("Testar alarme de 60 segundos"), on_click=alarm),
            ft.TextButton(tr("Silenciar alarme"), on_click=silence),
            status,
        ])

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
                        tr("Configurações"),
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),

            ft.Text(
                tr("Deixe o Lunary do seu jeitinho. ♡"),
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            language_card(page, on_changed=on_language_changed),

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
                            tr("Testar avisos"),
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),
                    ],
                ),
            ),

            message,

            temperament_card(),
            *([reminder_card()] if alerts is not None and alerts.native.supported else []),

            *([ft.TextButton(tr("Silenciar alarme"), on_click=alerts.stop_sound)]
              if alerts is not None and not alerts.native.supported else []),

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
                    tr("Altere esses valores na aba Foco. "
                    "Suas escolhas serão salvas "
                    "automaticamente."),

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
                            tr("Suas preferências e seus "
                            "registros de estudo ficam "
                            "armazenados localmente."),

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
                            tr("lunary."),
                            size=24,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),

                        ft.Text(
                            tr("Versão em desenvolvimento"),
                            size=12,
                            color=colors.TEXT_SECONDARY,
                        ),

                        ft.Text(
                            tr("Transforme tempo em progresso."),
                            size=13,
                            color=colors.PRIMARY,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
            ),
        ],
    )
