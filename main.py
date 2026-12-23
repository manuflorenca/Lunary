# LUNARY_I18N_LIVE_V1
# LUNARY_TEMPERAMENTO_V1
# LUNARY_DARKMODE_SECUNDARIAS_V1
# LUNARY_DARKMODE_TELAS_V1
# LUNARY_I18N_V1
from services.i18n import tr
import asyncio
import sqlite3
import sys
from pathlib import Path

import flet as ft

from styles import colors
from styles.theme import configure_theme
from styles.appearance import (
    apply_appearance, configure_dark_theme, load_dark_mode, save_dark_mode, secondary_colors,
)

from screens.splash import splash_view

from components.navbar import create_navbar, session_shortcut
from services.database import init_db
from services.subjects import init_subjects
from services.wardrobe import init_wardrobe
from services.preferences import init_preferences
from services.history import ensure_history_schema
from services.recovery import init_recovery, recover_interrupted, confirm_review
from services.timer import StudyTimer
from datetime import datetime
from services.backup import apply_pending_restore, restore_incomplete, restore_from_interface
from services.data_management import manage_data, RESET_SUCCESS, DELETE_SUCCESS, INCOMPLETE
from services import i18n
from services.alerts import AlertService
from services.ads import StudyAds
from services.ambient import AmbientSounds, read_preferences as read_ambient_preferences
from services.settings import init_settings, is_onboarding_completed


def home_view(*args, **kwargs):
    from screens.home import home_view as _view
    return _view(*args, **kwargs)


def focus_view(*args, **kwargs):
    from screens.focus import focus_view as _view
    return _view(*args, **kwargs)


def history_view(*args, **kwargs):
    from screens.history import history_view as _view
    return _view(*args, **kwargs)


def statistics_view(*args, **kwargs):
    from screens.statistics import statistics_view as _view
    return _view(*args, **kwargs)


def subjects_view(*args, **kwargs):
    from screens.subjects import subjects_view as _view
    return _view(*args, **kwargs)


def onboarding_view(*args, **kwargs):
    from screens.onboarding import onboarding_view as _view
    return _view(*args, **kwargs)


def achievements_view(*args, **kwargs):
    from screens.achievements import achievements_view as _view
    return _view(*args, **kwargs)


def wardrobe_view(*args, **kwargs):
    from screens.wardrobe import wardrobe_view as _view
    return _view(*args, **kwargs)


def preferences_view(*args, **kwargs):
    from screens.preferences import preferences_view as _view
    return _view(*args, **kwargs)


def backup_view(*args, **kwargs):
    from screens.backup import backup_view as _view
    return _view(*args, **kwargs)


def profile_view(*args, **kwargs):
    from screens.profile import profile_view as _view
    return _view(*args, **kwargs)


def goals_view(*args, **kwargs):
    from screens.profile import goals_view as _view
    return _view(*args, **kwargs)


def menu_card(*args, **kwargs):
    from screens.profile import menu_card as _card
    return _card(*args, **kwargs)


async def review_interruption(page, item):
    """Wait before starting a new timer or applying a pending database restore."""
    done = asyncio.Event()
    english = i18n.LANGUAGE == "en"

    def label(pt, en):
        return en if english else pt

    fmt = StudyTimer.format_time
    try:
        stamp = datetime.fromisoformat(item["stamp"]).astimezone().strftime("%d/%m/%Y %H:%M:%S")
    except (ValueError, TypeError, OverflowError, OSError):
        stamp = "--"
    safe = fmt(item["safe"])
    extra = fmt(item["extra"])
    phase = f" · {tr('Foco')} {item['number']}" if item["number"] else ""
    error = ft.Text("")
    field = ft.TextField(value="00:00:00", label=label("Adicionar (hh:mm:ss)", "Add (hh:mm:ss)"),
                         visible=bool(item["extra"]))

    async def save(event):
        if done.is_set():
            return
        try:
            hours, minutes, seconds = map(int, (field.value or "").strip().split(":"))
            if hours < 0 or not 0 <= minutes < 60 or not 0 <= seconds < 60:
                raise ValueError
            amount = hours * 3600 + minutes * 60 + seconds
            if amount > item["extra"]:
                raise ValueError
        except ValueError:
            error.value = label("Use hh:mm:ss, até ", "Use hh:mm:ss, up to ") + extra
            page.update()
            return
        try:
            confirm_review(item["id"], amount)
        except (sqlite3.Error, ValueError):
            error.value = label("Falha ao salvar. Tente novamente.", "Save failed. Try again.")
            page.update()
            return
        page.pop_dialog()
        done.set()

    note = (label("Relógio alterado ou aparelho reiniciado. Confira o histórico e registre manualmente o que faltar.",
                  "Clock changed or device restarted. Check history and manually log any missing time.")
            if item["changed"] else
            label("Tempo adicional possível, sem confirmação de estudo: ",
                  "Possible extra time, not confirmed study: ") + extra)
    if item["legacy"]:
        note = label("Versão anterior sem estado de pausa. Confira o histórico e registre manualmente o que faltar.",
                     "Previous version without pause state. Check history and manually log any missing time.")
    page.show_dialog(ft.AlertDialog(
        modal=True, scrollable=True,
        title=ft.Text(label("Revisar estudo interrompido", "Review interrupted study")),
        content=ft.Column(tight=True, controls=[
            ft.Text(f"{item['subject']} · {tr(item['mode'])}{phase}"),
            ft.Text(label("Tempo protegido", "Saved time") + f" · {safe} ({stamp})"),
            ft.Text(note), field,
            ft.Text(label("Confirme apenas o que estudou. Zero salva só o tempo protegido e encerra a sessão.",
                          "Confirm only time studied. Zero saves only the protected time and ends the session.")),
            error]),
        actions=[ft.TextButton(label("Confirmar e encerrar", "Confirm and finish"), on_click=save)]))
    await done.wait()


async def main(page: ft.Page):
    page.title = "Lunary"
    page.window.width = 390
    page.window.height = 844

    if sys.platform == "win32":
        icon_path = Path(__file__).resolve().parent / "assets" / "lunary_windows.ico"
        if icon_path.exists():
            page.window.icon = str(icon_path)

    configure_theme(page)
    configure_dark_theme(page)
    page.padding = 0
    page.spacing = 0
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.bgcolor = colors.BACKGROUND

    # Abertura original, ainda no tema claro.
    splash, play_splash = splash_view(page)
    page.add(splash)
    page.update()

    try:
        init_db()
        init_subjects()
        init_settings()
        init_wardrobe()
        init_preferences()
        ensure_history_schema()
    except (sqlite3.DatabaseError, OSError) as error:
        # Never silently delete or overwrite a corrupted database; preserve the original file intact.
        print("Lunary (banco de dados):", type(error).__name__)
        page.controls.clear()
        page.add(ft.SafeArea(expand=True, content=ft.Container(
            padding=24, alignment=ft.Alignment.CENTER,
            content=ft.Column(spacing=16, tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.STORAGE, size=54, color=secondary_colors(page).PRIMARY),
                    ft.Text(tr("Não foi possível abrir o banco de dados local."),
                            size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                    ft.Text(tr("O arquivo original foi preservado sem alterações para proteger seus registros. Feche o aplicativo, faça uma cópia de segurança do arquivo de dados antes de tentar restaurar um backup."),
                            size=14, text_align=ft.TextAlign.CENTER),
                ]))))
        page.update()
        return

    # Recover before restoring so the pre-restore safety copy contains the study.
    reviews = []
    recovered_count = 0
    recovery_error = False
    try:
        init_recovery()
        recovered_count = recover_interrupted(reviews)
    except (sqlite3.Error, ValueError, TypeError, KeyError) as error:
        print("Lunary (recuperação):", error)
        recovery_error = True
    # Do not replace the database while an interrupted phase could not be recovered.
    alerts = AlertService(page)
    if reviews:
        if alerts.native.supported:
            page.update()
            await alerts.native.sync_background_phase()
            alerts.native.request_study_notification(running=False)
        i18n.LANGUAGE = i18n.saved_language()
        for item in reviews:
            await review_interruption(page, item)
    restore_message = None if recovery_error else apply_pending_restore()

    if restore_incomplete():
        page.controls.clear()
        page.add(ft.Text(tr("Restauração incompleta. Reinicie o Lunary para concluir com segurança.")))
        page.update()
        return
    i18n.LANGUAGE = i18n.saved_language()
    dark_enabled = load_dark_mode()
    picker = ft.FilePicker()
    page.services.append(picker)
    page.update()

    await play_splash()
    reminder_task = page.run_task(alerts.native.watch_reminders)
    page.controls.clear()
    # A animação de abertura não é reutilizada durante a sessão.
    del splash, play_splash
    page.bgcolor = colors.BACKGROUND

    content = ft.Container(expand=True, padding=24)
    current_index = 0
    statistics_period = "Semana"
    profile_section = None
    app_visible = False
    tab_history = []

    def set_statistics_period(period):
        nonlocal statistics_period
        statistics_period = period

    # Atualiza os dados sem recriar o cronômetro em andamento.
    def refresh_study_data():
        if current_index in [0, 2, 3]:
            navigate(current_index)
        elif current_index == 4:
            if profile_section == "achievements":
                content.content = achievements_view(page, on_back=back_to_profile)
                page.update()
            elif profile_section == "wardrobe":
                content.content = wardrobe_view(page, on_back=back_to_profile)
                page.update()

    home_update = None

    def bind_home(callback):
        nonlocal home_update
        home_update = callback

    async def return_to_focus(event):
        open_running_focus()

    shortcut, update_shortcut = session_shortcut(return_to_focus)

    def refresh_session_clock(state, tick):
        if current_index == 0 and home_update is not None:
            home_update(state, tick)
        elif current_index in (2, 3, 4) and app_visible:
            update_shortcut(state, dark_enabled, tick)

    study_ads = StudyAds(page)
    ambient = AmbientSounds(page)
    focus_screen, refresh_subjects, set_focus_appearance, refresh_focus_language, study_active, get_focus_state = focus_view(
        page, on_saved=refresh_study_data, alerts=alerts, ambient=ambient,
            ads=study_ads, on_tick=refresh_session_clock, focus_visible=lambda: app_visible and current_index == 1,
    )

    # Seções do perfil: assinaturas originais preservadas.
    async def open_subjects(e):
        nonlocal profile_section
        profile_section = "subjects"
        apply_appearance(page, navbar, dark_enabled)
        content.content = subjects_view(page, on_back=back_to_profile)
        page.update()

    async def open_goals(e):
        nonlocal profile_section
        profile_section = "goals"
        apply_appearance(page, navbar, dark_enabled)
        content.content = goals_view(page, on_back=back_to_profile)
        page.update()

    async def open_achievements(e):
        nonlocal profile_section
        profile_section = "achievements"
        apply_appearance(page, navbar, dark_enabled)
        content.content = achievements_view(page, on_back=back_to_profile)
        page.update()

    async def open_wardrobe(e):
        nonlocal profile_section
        profile_section = "wardrobe"
        apply_appearance(page, navbar, dark_enabled)
        content.content = wardrobe_view(page, on_back=back_to_profile)
        page.update()

    def can_edit_ad_privacy():
        return (
            app_visible
            and profile_section == "preferences"
            and not study_active()
        )

    async def open_preferences(e):
        nonlocal profile_section
        profile_section = "preferences"
        apply_appearance(page, navbar, dark_enabled)
        content.content = preferences_view(
            page, on_back=back_to_profile, alerts=alerts,
            on_language_changed=refresh_language,
            ads=study_ads, can_edit_ads=can_edit_ad_privacy,
        )
        page.update()

    async def sync_backup_reminder():
        try:
            await alerts.native.sync_restored_reminder()
        except Exception as error:
            # The existing watcher will retry on Android; do not report a DB failure.
            print("Lunary (lembrete restaurado):", error)

    def reload_restored_ui():
        nonlocal dark_enabled, focus_screen, refresh_subjects, set_focus_appearance
        nonlocal refresh_focus_language, study_active, get_focus_state, statistics_period, app_visible
        # Restore is only allowed with an idle study. Reuse all audio services,
        # but rebuild the focus controls, which cache timers and subject choices.
        i18n.LANGUAGE = i18n.saved_language()
        dark_enabled = load_dark_mode()
        statistics_period = "Semana"
        tab_history.clear()
        alerts.request_stop_sound()
        alerts.set_running(False)
        ambient.preferences = read_ambient_preferences()
        ambient.set_studying(False)
        focus_screen, refresh_subjects, set_focus_appearance, refresh_focus_language, study_active, get_focus_state = focus_view(
            page, on_saved=refresh_study_data, alerts=alerts, ambient=ambient,
            ads=study_ads, on_tick=refresh_session_clock, focus_visible=lambda: app_visible and current_index == 1,
        )
        for destination, label in zip(navbar.destinations, ("Início", "Foco", "Dados", "Histórico", "Perfil")):
            destination.label = tr(label)
        if is_onboarding_completed():
            navigate(0)
        else:
            # A backup can contain an unfinished first-run profile.
            app_visible = False
            apply_appearance(page, navbar, dark_enabled)
            page.controls.clear()
            page.add(onboarding_view(page, on_finished=show_app, on_language_changed=refresh_language))
            page.update()
        page.run_task(sync_backup_reminder)

    def restore_restart_screen(result, success):
        nonlocal app_visible
        app_visible = False
        navbar.disabled = True
        if reminder_task is not None:
            reminder_task.cancel()
        page.controls.clear()
        page.add(ft.SafeArea(expand=True, content=ft.Container(
            padding=24, alignment=ft.Alignment.CENTER,
            content=ft.Column(spacing=16, tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE if success else ft.Icons.STORAGE,
                            size=54, color=secondary_colors(page).SUCCESS if success else secondary_colors(page).PRIMARY),
                    ft.Text(tr(result), size=24, weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER),
                    ft.Text(tr("Dados gravados. Feche e reabra o Lunary para carregar todas as preferências." if success else
                               "Feche e reabra o Lunary para concluir a restauração. Não inicie novos estudos."),
                            size=14, text_align=ft.TextAlign.CENTER),
                ]))))
        page.update()

    def restore_now(raw):
        if recovery_error:
            raise ValueError("Não foi possível recuperar o estudo anterior. Reinicie o Lunary para tentar novamente.")
        result = restore_from_interface(raw, study_active=study_active())
        success = result == "Backup restaurado com sucesso! ♡"
        if success:
            try:
                reload_restored_ui()
            except Exception as error:
                print("Lunary (atualizar interface após restaurar):", error)
                # The database is already committed. Never invite a second import
                # or allow use of stale controls after an unexpected UI failure.
                restore_restart_screen(result, True)
            else:
                try:
                    page.show_dialog(ft.SnackBar(content=ft.Text(tr(result)),
                                                 bgcolor=colors.PRIMARY))
                except Exception as error:
                    print("Lunary (aviso de restauração):", error)
        elif restore_incomplete():
            restore_restart_screen(result, False)
        return result

    def manage_now(operation, confirmation):
        if recovery_error:
            raise ValueError("Não foi possível recuperar o estudo anterior. Reinicie o Lunary para tentar novamente.")
        result = manage_data(operation, study_active=study_active(), confirmation=confirmation)
        if result in (RESET_SUCCESS, DELETE_SUCCESS):
            try:
                reload_restored_ui()
            except Exception as error:
                print("Lunary (atualizar após gerenciamento de dados):", error)
                restore_restart_screen(result, True)
            else:
                try:
                    page.show_dialog(ft.SnackBar(content=ft.Text(tr(result)), bgcolor=colors.PRIMARY))
                except Exception as error:
                    print("Lunary (aviso de gerenciamento):", error)
        elif result == INCOMPLETE or restore_incomplete():
            restore_restart_screen(result, False)
        return result

    async def open_backup(e):
        nonlocal profile_section
        profile_section = "backup"
        apply_appearance(page, navbar, dark_enabled)
        content.content = backup_view(page, on_back=back_to_profile, picker=picker, on_restore=restore_now, on_manage=manage_now)
        page.update()

    async def back_to_profile(e):
        navigate(4)

    async def start_from_home(e):
        navigate(1, remember=True)

    # Tema salvo localmente. A troca não reinicia a sessão de foco.
    async def toggle_theme(e):
        nonlocal dark_enabled
        new_value = not dark_enabled
        try:
            save_dark_mode(new_value)
        except OSError:
            page.show_dialog(ft.SnackBar(content=ft.Text(
                tr("Não foi possível salvar a aparência. Tente novamente.")
            )))
            return
        dark_enabled = new_value
        if current_index == 0:
            navigate(0)

    def build_home():
        return home_view(page, on_start=start_from_home, state=get_focus_state(), bind_home=bind_home,
                         dark=dark_enabled, on_toggle_theme=toggle_theme)

    # Nesta etapa, apenas as telas já adaptadas recebem a paleta noturna.
    # Ampliaremos este conjunto à medida que migrarmos as outras telas.
    dark_ready_tabs = {0, 1, 2, 3, 4}

    def navigate(index, remember=False):
        nonlocal current_index, profile_section
        if remember and index != current_index:
            if index == 0:
                tab_history.clear()
            elif index in tab_history:
                del tab_history[tab_history.index(index):]
            else:
                tab_history.append(current_index)
        bind_home(None)
        current_index = index
        profile_section = None
        content.padding = 0 if index == 0 else 24
        apply_appearance(page, navbar, dark_enabled and index in dark_ready_tabs)

        if index == 0:
            content.content = build_home()
        elif index == 1:
            set_focus_appearance(dark_enabled)
            refresh_subjects()
            content.content = focus_screen
        elif index == 2:
            content.content = statistics_view(page, period=statistics_period,
                                              on_period_change=set_statistics_period)
        elif index == 3:
            content.content = history_view(page)
        elif index == 4:
            profile = profile_view(page, on_subjects=open_subjects, on_goals=open_goals)
            profile.controls.insert(-1, menu_card(
                "Minha jornada lunar", "Acompanhe seus níveis e conquistas",
                ft.Icons.DARK_MODE_ROUNDED, open_achievements,
            ))
            profile.controls.insert(-1, menu_card(
                "Minha Luna", "Personalize sua companheira", ft.Icons.PETS, open_wardrobe,
            ))
            profile.controls.insert(-1, menu_card(
                "Configurações", "Personalize sua experiência",
                ft.Icons.SETTINGS_OUTLINED, open_preferences,
            ))
            profile.controls.insert(-1, menu_card(
                "Meus dados", "Exporte ou restaure seu progresso", ft.Icons.STORAGE, open_backup,
            ))
            content.content = profile

        update_shortcut(get_focus_state() if index in (2, 3, 4) else None, dark_enabled)
        navbar.selected_index = index
        page.update()

    async def refresh_language_reminders():
        try:
            await alerts.native.refresh_daily()
        except Exception as exc:
            print("Lunary (idioma dos lembretes):", exc)

    def refresh_language():
        for destination, label in zip(navbar.destinations, ("Início", "Foco", "Dados", "Histórico", "Perfil")):
            destination.label = tr(label)
        refresh_focus_language()
        if app_visible:
            if profile_section == "preferences":
                update_shortcut(get_focus_state(), dark_enabled)
                # Mantém as Configurações abertas e o cronômetro existente.
                content.content = preferences_view(
                    page, on_back=back_to_profile, alerts=alerts,
                    on_language_changed=refresh_language,
                    ads=study_ads, can_edit_ads=can_edit_ad_privacy,
                )
            else:
                navigate(current_index)
        page.update()
        if alerts.native.supported:
            page.run_task(refresh_language_reminders)

    async def on_navigation_change(e):
        if not app_visible:
            return
        index = e.control.selected_index
        if index == current_index and profile_section is None:
            return
        # A navegação só interrompe o alarme pendente; nunca pausa o estudo
        # nem interfere no mixer de sons ambientes.
        if current_index == 1 and index != 1:
            alerts.request_stop_sound()
        navigate(index, remember=True)

    def open_running_focus():
        if app_visible and current_index != 1 and get_focus_state() is not None:
            navigate(1, remember=True)

    alerts.native.open_focus = open_running_focus
    navbar = create_navbar(on_navigation_change)

    async def android_back(e):
        # Keep one root View and route back within the existing controls.
        # This avoids rebuilding the running focus timer or its services.
        view = e.control
        if not app_visible:
            await view.confirm_pop(True)
            return
        if profile_section is not None:
            await view.confirm_pop(False)
            navigate(4)
            return
        if current_index != 0:
            await view.confirm_pop(False)
            if current_index == 1:
                alerts.request_stop_sound()
            navigate(tab_history.pop() if tab_history else 0)
            return
        if study_active():
            await view.confirm_pop(False)
            page.show_dialog(ft.SnackBar(content=ft.Text(tr(
                "Há um estudo em andamento. Use o botão Início do Android para minimizar o Lunary."
            )), bgcolor=colors.PRIMARY))
            return
        # Resolve the pending platform request on either choice (or dismissal).
        answered = False
        async def answer(leave):
            nonlocal answered
            if answered:
                return
            answered = True
            await view.confirm_pop(leave)
        async def stay(event):
            await answer(False)
            page.pop_dialog()
        async def leave(event):
            nonlocal answered
            if answered:
                return
            answered = True
            # Close the dialog before allowing the underlying View to pop.
            page.pop_dialog()
            await view.confirm_pop(True)
        async def dismissed(event):
            await answer(False)
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(tr("Sair do Lunary?")),
            content=ft.Text(tr("Você pode voltar quando quiser.")),
            actions=[ft.TextButton(tr("Cancelar"), on_click=stay),
                     ft.TextButton(tr("Sair"), on_click=leave)],
            on_dismiss=dismissed,
        ))

    if alerts.native.supported and page.views:
        root_view = page.views[0]
        root_view.can_pop = False
        root_view.on_confirm_pop = android_back

    async def configure_default_reminder():
        await alerts.native.ensure_default_reminder()

    def show_app():
        nonlocal current_index, profile_section, app_visible
        app_visible = True
        tab_history.clear()
        current_index = 0
        profile_section = None
        page.controls.clear()
        apply_appearance(page, navbar, dark_enabled)
        shortcut.visible = False
        navbar.selected_index = 0
        content.padding = 0
        content.content = build_home()
        page.add(
            ft.SafeArea(
                expand=True,
                content=ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        content,
                        shortcut,
                        navbar,
                    ],
                ),
            )
        )

        page.update()
        # Solicita permissão apenas depois de mostrar a interface principal.
        if alerts.native.supported:
            alerts.native.request_phase()
            alerts.native.request_study_notification(running=False)
            page.run_task(configure_default_reminder)

        if study_ads.supported:
            page.run_task(study_ads.refresh_consent_info)

    if is_onboarding_completed():
        show_app()
    else:
        page.add(onboarding_view(page, on_finished=show_app, on_language_changed=refresh_language))
        page.update()

    if recovery_error:
        page.show_dialog(ft.SnackBar(content=ft.Text(tr(
            "Não foi possível recuperar o estudo anterior. Reinicie o Lunary para tentar novamente."
        )), bgcolor=colors.PRIMARY))
    elif recovered_count and not restore_message:
        page.show_dialog(ft.SnackBar(content=ft.Text(tr(
            "Estudo recuperado! Confira o tempo salvo no Histórico."
        )), bgcolor=colors.PRIMARY))
    elif recovered_count and restore_message:
        # A successful restore replaces current history, but the safety copy
        # contains the recovered study. Do not claim it is in current history.
        print("Lunary: estudo recuperado antes da tentativa de restauração.")

    if restore_message:
        try:
            page.show_dialog(ft.SnackBar(content=ft.Text(tr(restore_message)),
                                         bgcolor=colors.PRIMARY))
        except Exception as error:
            print(restore_message, error)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")