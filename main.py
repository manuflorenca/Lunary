
import asyncio
import sys

from pathlib import Path

import flet as ft

from styles import colors
from styles.theme import configure_theme

from screens.home import home_view
from screens.splash import splash_view
from screens.focus import focus_view
from screens.history import history_view
from screens.statistics import statistics_view
from screens.subjects import subjects_view
from screens.onboarding import onboarding_view
from screens.achievements import achievements_view
from screens.wardrobe import wardrobe_view
from screens.preferences import preferences_view
from screens.backup import backup_view

from screens.profile import (
    profile_view,
    goals_view,
    menu_card,
)

from components.navbar import create_navbar

from services.database import init_db
from services.subjects import init_subjects
from services.wardrobe import init_wardrobe
from services.preferences import init_preferences

from services.history import ensure_history_schema
from services.backup import apply_pending_restore

from services.alerts import AlertService

from services.settings import (
    init_settings,
    is_onboarding_completed,
)


async def main(page: ft.Page):

    page.title = "Lunary"

    page.window.width = 390
    page.window.height = 844

    # ==========================
    # ÍCONE PERSONALIZADO
    # ==========================

    if sys.platform == "win32":

        icon_path = (
            Path(__file__).resolve().parent
            / "assets"
            / "lunary_windows.ico"
        )

        if icon_path.exists():

            page.window.icon = str(icon_path)

    # ==========================
    # CONFIGURAÇÃO VISUAL
    # ==========================

    configure_theme(page)

    page.padding = 0
    page.spacing = 0

    page.horizontal_alignment = (
        ft.CrossAxisAlignment.STRETCH
    )

    page.bgcolor = colors.BACKGROUND

    # ==========================
    # NOVA SPLASH ANIMADA
    # ==========================

    splash, play_splash = splash_view(page)

    page.add(splash)

    page.update()

    # ==========================
    # INICIALIZAR BANCO
    # ==========================

    init_db()

    init_subjects()

    init_settings()

    init_wardrobe()

    init_preferences()

    ensure_history_schema()

    # Restaurar backup, se necessário

    restore_message = apply_pending_restore()

    # ==========================
    # INICIALIZAR SERVIÇOS
    # ==========================

    alerts = AlertService(page)

    picker = ft.FilePicker()

    page.services.append(picker)

    page.update()

    # Executar animação de entrada

    await play_splash()

    page.controls.clear()

    page.bgcolor = colors.BACKGROUND

    # ==========================
    # ÁREA PRINCIPAL
    # ==========================

    content = ft.Container(
        expand=True,
        padding=24,
    )

    current_index = 0

    statistics_period = "Semana"

    profile_section = None

    def set_statistics_period(period):

        nonlocal statistics_period

        statistics_period = period

    # ==========================
    # ATUALIZAR DADOS
    # ==========================

    def refresh_study_data():

        if current_index in [0, 2, 3]:

            navigate(current_index)

        elif current_index == 4:

            if profile_section == "achievements":

                content.content = achievements_view(
                    page,
                    on_back=back_to_profile,
                )

                page.update()

            elif profile_section == "wardrobe":

                content.content = wardrobe_view(
                    page,
                    on_back=back_to_profile,
                )

                page.update()

    # ==========================
    # TELA DE FOCO
    # ==========================

    focus_screen, refresh_subjects = focus_view(
        page,
        on_saved=refresh_study_data,
        alerts=alerts,
    )

    # ==========================
    # NAVEGAÇÃO INTERNA
    # ==========================

    async def open_subjects(e):

        nonlocal profile_section

        profile_section = "subjects"

        content.content = subjects_view(
            page,
            on_back=back_to_profile,
        )

        page.update()

    async def open_goals(e):

        nonlocal profile_section

        profile_section = "goals"

        content.content = goals_view(
            page,
            on_back=back_to_profile,
        )

        page.update()

    async def open_achievements(e):

        nonlocal profile_section

        profile_section = "achievements"

        content.content = achievements_view(
            page,
            on_back=back_to_profile,
        )

        page.update()

    async def open_wardrobe(e):

        nonlocal profile_section

        profile_section = "wardrobe"

        content.content = wardrobe_view(
            page,
            on_back=back_to_profile,
        )

        page.update()

    async def open_preferences(e):

        nonlocal profile_section

        profile_section = "preferences"

        content.content = preferences_view(
            page,
            on_back=back_to_profile,
            alerts=alerts,
        )

        page.update()

    async def open_backup(e):

        nonlocal profile_section

        profile_section = "backup"

        content.content = backup_view(
            page,
            on_back=back_to_profile,
            picker=picker,
        )

        page.update()

    async def back_to_profile(e):

        navigate(4)

    async def start_from_home(e):

        navigate(1)

    # ==========================
    # NAVEGAÇÃO PRINCIPAL
    # ==========================

    def navigate(index):

        nonlocal current_index
        nonlocal profile_section

        current_index = index
        profile_section = None
        content.padding = 0 if index == 0 else 24

        # HOME

        if index == 0:

            content.content = home_view(
                page,
                on_start=start_from_home,
            )

        # FOCO

        elif index == 1:

            refresh_subjects()

            content.content = focus_screen

        # ESTATÍSTICAS

        elif index == 2:

            content.content = statistics_view(
                page,
                period=statistics_period,
                on_period_change=set_statistics_period,
            )

        # HISTÓRICO

        elif index == 3:

            content.content = history_view(page)

        # PERFIL

        elif index == 4:

            profile = profile_view(
                page,
                on_subjects=open_subjects,
                on_goals=open_goals,
            )

            profile.controls.insert(

                -1,

                menu_card(
                    "Minha jornada lunar",
                    "Acompanhe seus níveis e conquistas",
                    ft.Icons.DARK_MODE_ROUNDED,
                    open_achievements,
                ),
            )

            profile.controls.insert(

                -1,

                menu_card(
                    "Minha Luna",
                    "Personalize sua companheira",
                    ft.Icons.PETS,
                    open_wardrobe,
                ),
            )

            profile.controls.insert(

                -1,

                menu_card(
                    "Configurações",
                    "Personalize sua experiência",
                    ft.Icons.SETTINGS_OUTLINED,
                    open_preferences,
                ),
            )

            profile.controls.insert(

                -1,

                menu_card(
                    "Meus dados",
                    "Exporte ou restaure seu progresso",
                    ft.Icons.STORAGE,
                    open_backup,
                ),
            )

            content.content = profile

        navbar.selected_index = index

        page.update()

    # ==========================
    # BARRA DE NAVEGAÇÃO
    # ==========================

    async def on_navigation_change(e):

        navigate(
            e.control.selected_index
        )

    navbar = create_navbar(
        on_navigation_change
    )

    # ==========================
    # ABRIR APLICATIVO PRINCIPAL
    # ==========================

    def show_app():

        nonlocal current_index
        nonlocal profile_section

        current_index = 0

        profile_section = None

        page.controls.clear()

        page.bgcolor = colors.BACKGROUND

        navbar.selected_index = 0
        content.padding = 0

        content.content = home_view(
            page,
            on_start=start_from_home,
        )

        page.add(

            ft.Column(
                expand=True,
                spacing=0,

                horizontal_alignment=(
                    ft.CrossAxisAlignment.STRETCH
                ),

                controls=[
                    content,
                    navbar,
                ],
            )
        )

        page.update()

    # ==========================
    # VERIFICAR PRIMEIRO ACESSO
    # ==========================

    if is_onboarding_completed():

        show_app()

    else:

        page.add(

            onboarding_view(
                page,
                on_finished=show_app,
            )
        )

        page.update()

    # ==========================
    # AVISO DE RESTAURAÇÃO
    # ==========================

    if restore_message:

        try:

            page.show_dialog(

                ft.SnackBar(
                    content=ft.Text(
                        restore_message
                    ),

                    bgcolor=colors.PRIMARY,
                )
            )

        except Exception as error:

            print(
                restore_message,
                error,
            )


if __name__ == "__main__":

    ft.run(main, assets_dir="assets")
