# LUNARY_I18N_LIVE_V1
# LUNARY_TEMPERAMENTO_V1
# LUNARY_MOBILE_V1
# LUNARY_DARKMODE_SECUNDARIAS_V1
# LUNARY_I18N_V1
from services.i18n import tr, language_card
from styles.appearance import secondary_colors
from services.luna_mood import read_preferences as mood_preferences, set_gentle
from services.luna_mood_ui import open_mood_preview

import sqlite3
import flet as ft
from datetime import time
from services.version import APP_VERSION
from services import i18n
from services.privacy import privacy_controls, SUPPORT_EMAIL

from services.preferences import (
    get_preferences,
    save_preference,
)


def preferences_view(
    page: ft.Page,
    on_back,
    alerts,
    on_language_changed=None,
    ads=None,
    can_edit_ads=None,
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
            border=ft.Border.all(1, colors.DIVIDER),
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

                if key == "sound" and not value and alerts is not None:
                    alerts.request_stop_sound()

                message.value = (
                    tr("Preferência salva! ♡")
                )

                message.color = colors.PRIMARY

                if (key in ("visual_alerts", "sound") and alerts is not None
                        and alerts.native.supported and alerts.native.refresh_session):
                    alerts.native.refresh_session()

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

    # Lembrete opcional; mantém o agendamento nativo existente.
    def android_alert_card():
        native = alerts.native
        status = ft.Text("", size=12, color=colors.TEXT_SECONDARY)
        diag_column = ft.Column(spacing=6, visible=False)

        def diag_line(label, value, ok=True):
            tone = colors.SUCCESS if ok is True else (colors.ERROR if ok is False else colors.TEXT_SECONDARY)
            return ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(tr(label), size=12, color=colors.TEXT_SECONDARY),
                    ft.Text(value, size=12, weight=ft.FontWeight.W_600, color=tone),
                ],
            )

        async def load_diagnostics(e=None):
            try:
                info = await native.get_alarm_diagnostics()
                rows = []
                notif_ok = info.get("notifications_enabled")
                rows.append(diag_line(
                    "Notificações",
                    tr("Ativadas" if notif_ok else ("Desativadas" if notif_ok is False else "Indisponível")),
                    notif_ok,
                ))
                exact_ok = info.get("exact_alarms_allowed")
                rows.append(diag_line(
                    "Alarmes exatos",
                    tr("Permitidos" if exact_ok else ("Restritos" if exact_ok is False else "Indisponível")),
                    exact_ok,
                ))
                ch_blocked = info.get("alarm_channel_blocked")
                ch_muted = info.get("alarm_channel_muted") and not info.get("native_engine")
                ch_ok = None if ch_blocked is None else (not ch_blocked and not ch_muted)
                ch_text = (
                    "Bloqueado" if ch_blocked
                    else ("Silenciado" if ch_muted
                          else ("Ativo" if ch_ok else "Indisponível"))
                )
                rows.append(diag_line("Canal de alarmes", tr(ch_text), ch_ok))

                vol = info.get("alarm_volume")
                max_vol = info.get("alarm_max_volume")
                if vol is not None and max_vol:
                    pct = round((vol / max_vol) * 100)
                    rows.append(diag_line(
                        "Volume de alarmes",
                        tr("Zerado") if vol == 0 else f"{pct}%",
                        vol > 0,
                    ))
                else:
                    rows.append(diag_line("Volume de alarmes", tr("Indisponível"), None))

                if info.get("dnd_blocks_alarms"):
                    rows.append(diag_line("Não Perturbe", tr("Bloqueia alarmes"), False))

                batt = info.get("ignoring_battery_optimizations")
                if batt is not None:
                    rows.append(diag_line(
                        "Bateria em segundo plano",
                        tr("Sem restrição" if batt else "Otimizado"),
                        True if batt else None,
                    ))
                else:
                    rows.append(diag_line("Bateria em segundo plano", tr("Indisponível"), None))

                diag_column.controls = [
                    ft.Container(
                        bgcolor=colors.SECONDARY,
                        border_radius=12,
                        padding=10,
                        content=ft.Column(spacing=5, controls=rows),
                    )
                ]
                diag_column.visible = True
                issues = info.get("issues") or []
                status.value = (
                    " ".join(tr(item) for item in issues)
                    if issues
                    else tr("Configurações verificáveis prontas para alarmes.")
                )
                status.color = colors.ERROR if any(
                    flag for flag in (notif_ok is False, exact_ok is False, ch_blocked is True,
                                      vol == 0, info.get("dnd_blocks_alarms"))
                ) else colors.SUCCESS
            except Exception:
                status.value = tr("Confira as permissões nas configurações do Android.")
                status.color = colors.TEXT_SECONDARY
            try:
                page.update()
            except RuntimeError:
                pass

        async def exact(e):
            try:
                enabled = await native.exact_available(user_request=True)
                status.value = tr("Alarmes exatos permitidos." if enabled else
                                  "Sem acesso exato, o aviso pode atrasar.")
                if native.refresh_session:
                    native.refresh_session()
                issue = await native.channel_issue()
                if issue:
                    status.value += " " + tr(issue)
                await load_diagnostics()
                return
            except Exception:
                status.value = tr("Confira as permissões nas configurações do Android.")
            try:
                page.update()
            except RuntimeError:
                pass

        async def settings(e):
            try:
                await native.open_notification_settings()
            except Exception:
                status.value = tr("Confira as permissões nas configurações do Android.")
                try:
                    page.update()
                except RuntimeError:
                    pass

        async def battery(e):
            try:
                await native.open_battery_settings()
            except Exception:
                status.value = tr("Confira as configurações de bateria do Android.")
                try:
                    page.update()
                except RuntimeError:
                    pass

        return card([
            ft.Text(tr("Alarmes e lembretes"), weight=ft.FontWeight.BOLD, color=colors.TEXT_PRIMARY),
            ft.Text(tr("Permita alarmes exatos para reduzir atrasos com a tela bloqueada. Confira também o volume de alarmes, os canais de notificação e a economia de bateria."),
                    size=13, color=colors.TEXT_SECONDARY),
            diag_column,
            ft.TextButton(tr("Diagnóstico de alarmes"), on_click=load_diagnostics),
            ft.TextButton(tr("Verificar alarmes exatos"), on_click=exact),
            ft.TextButton(tr("Notificações do Android"), on_click=settings),
            ft.TextButton(tr("Bateria em segundo plano"), on_click=battery),
            status,
            ft.Text(
                tr("Restrições exclusivas de alguns fabricantes (como suspensão profunda ou início automático) não podem ser consultadas pelo aplicativo e dependem das configurações do aparelho."),
                size=11,
                color=colors.TEXT_SECONDARY,
            ),
        ])

    def reminder_card():
        native = alerts.native
        try:
            initial = native._clock(native.saved_time())
        except ValueError:
            initial = time(19, 0)
        selected = initial.strftime('%H:%M')
        busy = False
        status = ft.Text('', color=colors.TEXT_SECONDARY, size=12)
        feedback = ft.Text('', color=colors.TEXT_SECONDARY, size=12)
        clock_label = ft.Text(selected, size=32, weight=ft.FontWeight.BOLD,
                              color=colors.PRIMARY)

        def render():
            saved = native.saved_time()
            active = bool(saved)
            status.value = (tr('Lembrete diário configurado') + ' · ' + saved
                            if active else tr('Lembrete desativado'))
            status.color = colors.SUCCESS if active else colors.TEXT_SECONDARY
            clock_label.value = selected
            save_label.value = tr('Salvar novo horário' if active else 'Ativar lembrete diário')
            save_button.disabled = busy or (active and saved == selected and not retry_cancel)
            cancel_button.disabled = busy
            cancel_button.visible = active or retry_cancel
            clock_button.disabled = busy

        async def pick(e):
            if busy:
                return

            async def chosen(event):
                nonlocal selected
                value = event.control.value
                if value is not None:
                    selected = value.strftime('%H:%M')
                    feedback.value = tr('Confirme abaixo para salvar o horário.')
                    feedback.color = colors.TEXT_SECONDARY
                    render()
                    page.update()

            page.show_dialog(ft.TimePicker(value=native._clock(selected),
                help_text=tr('Escolher horário'), cancel_text=tr('Cancelar'),
                confirm_text=tr('Confirmar'), on_change=chosen))

        retry_cancel = False

        async def perform(action):
            nonlocal busy, retry_cancel
            if busy:
                return
            busy = True
            feedback.value = ''
            render()
            page.update()
            try:
                if action == 'save':
                    result = await native.schedule_daily(selected)
                    feedback.value = tr(f'Lembrete diário agendado para aproximadamente {result}.')
                else:
                    await native.cancel_daily()
                    feedback.value = tr('Lembrete cancelado.')
                retry_cancel = False
                feedback.color = colors.SUCCESS
            except Exception as exc:
                print('Notificações:', exc)
                retry_cancel = True  # permite limpar um agendamento parcialmente aplicado
                feedback.value = tr(str(exc) if isinstance(exc, ValueError) else
                                    'Não foi possível configurar. Confira as permissões do Android.')
                feedback.color = colors.ERROR
            finally:
                busy = False
                render()
                page.update()

        async def save(e):
            await perform('save')

        async def cancel(e):
            await perform('cancel')

        clock_button = ft.TextButton(tr('Escolher horário'), on_click=pick)
        save_label = ft.Text(tr('Ativar lembrete diário'))
        save_button = ft.TextButton(save_label, on_click=save)
        cancel_button = ft.TextButton(tr('Cancelar lembrete'), on_click=cancel)
        render()
        return card([
            section_title('Lembretes de estudo'),
            status,
            ft.Container(bgcolor=colors.SECONDARY, border_radius=16, padding=12,
                content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4, controls=[clock_label, clock_button])),
            save_button, cancel_button, feedback,
            ft.Text(tr('Receba um convite gentil da Luna no horário escolhido. '
                    'Ao cumprir 100% da meta diária, os lembretes restantes do dia '
                    'são cancelados automaticamente e retomam no dia seguinte.'),
                    color=colors.TEXT_SECONDARY, size=12),
        ])

    def ad_privacy_card():
        english = i18n.LANGUAGE == "en"

        def label(pt, en):
            return en if english else pt

        status = ft.Text(
            "",
            size=12,
            color=colors.TEXT_SECONDARY,
        )

        async def open_options(e):
            if can_edit_ads is None or not can_edit_ads():
                status.value = label(
                    "Encerre o estudo antes de alterar estas op\u00e7\u00f5es.",
                    "Finish your study session before changing these options.",
                )
                page.update()
                return

            button.disabled = True
            page.update()

            try:
                result = await ads.privacy_options(can_edit_ads)

                messages = {
                    "updated": label(
                        "Prefer\u00eancias atualizadas.",
                        "Preferences updated.",
                    ),
                    "not_required": label(
                        "Nenhum formul\u00e1rio adicional necess\u00e1rio.",
                        "No additional privacy form is required.",
                    ),
                    "busy": label(
                        "Encerre a sess\u00e3o e tente novamente.",
                        "Finish your session and try again.",
                    ),
                }

                status.value = messages.get(
                    result,
                    label(
                        "Op\u00e7\u00f5es indispon\u00edveis. Tente novamente com internet.",
                        "Options unavailable. Try again when online.",
                    ),
                )

            finally:
                button.disabled = False
                page.update()

        button = ft.TextButton(
            label(
                "Gerenciar op\u00e7\u00f5es de privacidade",
                "Manage privacy options",
            ),
            on_click=open_options,
        )

        return card([
            ft.Text(
                label(
                    "Privacidade dos an\u00fancios",
                    "Advertising privacy",
                ),
                size=18,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),
            ft.Text(
                label(
                    "Gerencie suas prefer\u00eancias de publicidade e consentimento.",
                    "Manage your advertising and consent preferences.",
                ),
                size=12,
                color=colors.TEXT_SECONDARY,
            ),
            button,
            status,
        ])

    def about_card():
        link_feedback = ft.Text('', color=colors.TEXT_SECONDARY, size=12, visible=False)

        async def open_instagram(e):
            try:
                opened = await ft.UrlLauncher().launch_url('https://www.instagram.com/manuflorenca/')
                if opened is False:
                    raise RuntimeError('URL not opened')
                link_feedback.visible = False
            except Exception:
                link_feedback.value = tr('Não foi possível abrir o Instagram. Procure por @manuflorenca.')
                link_feedback.visible = True
            page.update()

        async def open_diagnostics(e):
            from services.diagnostics import export_anonymized_report
            report = export_anonymized_report()
            copied_note = ft.Text('', size=12, color=colors.PRIMARY, visible=False)

            async def copy_report(ev):
                try:
                    if hasattr(ft, 'Clipboard'):
                        await ft.Clipboard().set(report)
                    elif hasattr(page, 'set_clipboard'):
                        page.set_clipboard(report)
                    copied_note.value = tr('Diagnóstico copiado!')
                    copied_note.visible = True
                    page.update()
                except Exception:
                    pass

            async def close_diag(ev):
                page.pop_dialog()

            page.show_dialog(ft.AlertDialog(
                modal=True,
                title=ft.Text(tr('Diagnóstico técnico'), weight=ft.FontWeight.BOLD, color=colors.TEXT_PRIMARY),
                content=ft.Container(
                    width=320,
                    content=ft.Column(
                        tight=True,
                        spacing=8,
                        controls=[
                            ft.Text(
                                tr('Relatório técnico sem dados pessoais (sem nome, matérias ou credenciais).'),
                                size=12, color=colors.TEXT_SECONDARY,
                            ),
                            ft.Container(
                                height=220,
                                bgcolor=colors.SECONDARY,
                                border_radius=12,
                                padding=10,
                                content=ft.Column(
                                    scroll=ft.ScrollMode.AUTO,
                                    controls=[ft.Text(report, size=11, selectable=True, color=colors.TEXT_PRIMARY)],
                                ),
                            ),
                            copied_note,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton(tr('Copiar diagnóstico'), on_click=copy_report),
                    ft.TextButton(tr('Fechar'), on_click=close_diag),
                ],
            ))

        return card([
            ft.Container(alignment=ft.Alignment.CENTER, content=ft.Image(
                src='luna/luna_idle.webp', width=100, height=100, fit=ft.BoxFit.CONTAIN,
                error_content=ft.Image(src='luna/luna_front.png', width=100, height=100))),
            ft.Text('Lunary', size=26, weight=ft.FontWeight.BOLD, color=colors.PRIMARY,
                    text_align=ft.TextAlign.CENTER),
            ft.Text(tr('Versão') + ' ' + APP_VERSION, color=colors.TEXT_SECONDARY,
                    text_align=ft.TextAlign.CENTER),
            ft.Text(tr('Transforme tempo em progresso.'), color=colors.PRIMARY,
                    text_align=ft.TextAlign.CENTER, italic=True),
            ft.Divider(color=colors.SECONDARY),
            section_title('Desenvolvimento'),
            ft.Text('Manu Florença', color=colors.TEXT_PRIMARY),
            ft.TextButton('@manuflorenca', icon=ft.Icons.OPEN_IN_NEW, on_click=open_instagram,
                          tooltip=tr('Instagram da desenvolvedora')),
            link_feedback,
            ft.Text(
                ('Support: ' if i18n.LANGUAGE == 'en' else 'Suporte: ') + SUPPORT_EMAIL,
                color=colors.TEXT_SECONDARY, size=12,
            ),
            ft.Text(tr('Desenvolvido com dedicação, criatividade e muitas estrelinhas.'),
                    color=colors.TEXT_SECONDARY, size=12),
            section_title('Privacidade'),
            ft.Text(tr('Suas preferências e seus registros de estudo ficam armazenados localmente.'),
                    color=colors.TEXT_SECONDARY, size=12),
            *privacy_controls(ft, page, colors, i18n.LANGUAGE),
            ft.TextButton(
                tr('Ver diagnóstico técnico (anonimizado)'),
                icon=ft.Icons.BUG_REPORT_OUTLINED,
                on_click=open_diagnostics,
            ),
            section_title('Créditos'),
            ft.Text('Python · Flet · SQLite · Pillow', color=colors.TEXT_SECONDARY, size=12),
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

            message,

            temperament_card(),
            *([android_alert_card(), reminder_card()] if alerts is not None and alerts.native.supported else []),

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

            section_title('Sobre o Lunary'),
            *([ad_privacy_card()] if ads is not None and ads.supported else []),
            about_card(),
        ],
    )
