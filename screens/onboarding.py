# LUNARY_I18N_LIVE_V1

# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card, LiveTranslations
import sqlite3
import flet as ft

from styles import colors

from services.settings import (
    get_settings,
    complete_onboarding,
    skip_onboarding,
    validate_name,
    MIN_GOAL,
    MAX_GOAL,
)

from services.statistics import duration_label


def onboarding_view(page: ft.Page, on_finished, on_language_changed=None):
    live = LiveTranslations()

    def refresh_intro_language():
        live.refresh()
        if on_language_changed is not None:
            on_language_changed()
        else:
            page.update()

    settings = get_settings()

    current_step = 0

    selected_goal = settings[
        "daily_goal_minutes"
    ]

    finished = False

    # ==========================
    # COMPONENTES AUXILIARES
    # ==========================

    def button(label, action, primary=True):

        return ft.Container(
            bgcolor=(
                colors.PRIMARY
                if primary
                else colors.SECONDARY
            ),

            border_radius=16,
            padding=16,
            alignment=ft.Alignment.CENTER,
            on_click=action,

            content=live.make(ft.Text, 'value', 
                live.source(label),
                size=16,
                weight=ft.FontWeight.BOLD,

                color=(
                    colors.WHITE
                    if primary
                    else colors.PRIMARY
                ),

                text_align=ft.TextAlign.CENTER,
            ),
        )

    def title(text):

        return live.make(ft.Text, 'value', 
            live.source(text),
            size=28,
            weight=ft.FontWeight.BOLD,
            color=colors.TEXT_PRIMARY,
            text_align=ft.TextAlign.CENTER,
        )

    def description(text):

        return live.make(ft.Text, 'value', 
            live.source(text),
            size=15,
            color=colors.TEXT_SECONDARY,
            text_align=ft.TextAlign.CENTER,
        )

    # ==========================
    # ELEMENTOS DINÂMICOS
    # ==========================

    step_text = live.make(ft.Text, 'value', 
        live.source("1 de 3"),
        size=12,
        color=colors.TEXT_SECONDARY,
    )

    dots = ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=6,
    )

    message = live.make(ft.Text, 'value', 
        live.source(""),
        size=13,
        color="#AD6262",
        text_align=ft.TextAlign.CENTER,
        visible=False,
    )

    def show_error(text):

        live.set(message, 'value', text)

        message.visible = bool(text)

    # ==========================
    # CAMPO DO NOME
    # ==========================

    name_field = live.make(ft.TextField, None, 
        label=live.source("Seu nome ou apelido"),

        value=settings["display_name"],

        max_length=40,
        border_radius=16,
        border_color=colors.SECONDARY,
        bgcolor=colors.WHITE,
    )

    # ==========================
    # CONFIGURAÇÃO DA META
    # ==========================

    goal_text = live.make(ft.Text, 'value', 
        live.source(duration_label(selected_goal * 60)),
        size=38,
        weight=ft.FontWeight.BOLD,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    presets = ft.Row(
        spacing=8,
    )

    def render_presets():

        presets.controls = [

            ft.Container(
                expand=True,
                padding=10,
                border_radius=12,
                alignment=ft.Alignment.CENTER,

                bgcolor=(
                    colors.PRIMARY

                    if value == selected_goal

                    else colors.SECONDARY
                ),

                content=live.make(ft.Text, 'value', 
                    live.source(label),
                    size=12,
                    weight=ft.FontWeight.BOLD,

                    color=(
                        colors.WHITE

                        if value == selected_goal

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

    # Alterar tempo da meta

    async def change_goal(value):

        nonlocal selected_goal

        selected_goal = int(
            round(value)
        )

        goal_slider.value = selected_goal

        goal_text.value = duration_label(
            selected_goal * 60
        )

        render_presets()

        show_error("")

        page.update()

    async def slider_changed(e):

        await change_goal(
            e.control.value
        )

    def preset_handler(value):

        async def handler(e):

            await change_goal(value)

        return handler

    goal_slider = ft.Slider(
        min=MIN_GOAL,
        max=MAX_GOAL,
        divisions=31,
        value=selected_goal,
        active_color=colors.PRIMARY,
        inactive_color=colors.SECONDARY,
        on_change=slider_changed,
    )

    # ==========================
    # ETAPA 1: CONHECER A LUNA
    # ==========================

    welcome_step = ft.Column(
        spacing=16,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            title("Conheça a Luna!"),

            description(
                "Sua nova companheira de estudos, "
                "pronta para acompanhar cada "
                "pequeno passo da sua jornada."
            ),

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=20,
                padding=16,

                content=ft.Column(
                    spacing=16,

                    controls=[

                        ft.Row(
                            spacing=12,

                            controls=[

                                ft.Icon(
                                    ft.Icons.TIMER_OUTLINED,
                                    color=colors.PRIMARY,
                                ),

                                live.make(ft.Text, 'value', 
                                    live.source("Organize seu tempo de estudo."),
                                    expand=True,
                                    color=colors.TEXT_PRIMARY,
                                ),
                            ],
                        ),

                        ft.Row(
                            spacing=12,

                            controls=[

                                ft.Icon(
                                    ft.Icons.BAR_CHART,
                                    color=colors.PRIMARY,
                                ),

                                live.make(ft.Text, 'value', 
                                    live.source("Acompanhe sua evolução."),
                                    expand=True,
                                    color=colors.TEXT_PRIMARY,
                                ),
                            ],
                        ),

                        ft.Row(
                            spacing=12,

                            controls=[

                                ft.Icon(
                                    ft.Icons.PETS,
                                    color=colors.PRIMARY,
                                ),

                                live.make(ft.Text, 'value', 
                                    live.source("Tenha a Luna sempre ao seu lado."),
                                    expand=True,
                                    color=colors.TEXT_PRIMARY,
                                ),
                            ],
                        ),
                    ],
                ),
            ),

            live.make(ft.Text, 'value', 
                live.source("Transforme tempo em progresso."),
                size=14,
                italic=True,
                color=colors.PRIMARY,
                text_align=ft.TextAlign.CENTER,
            ),
        ],
    )

    # ==========================
    # ETAPA 2: NOME DO USUÁRIO
    # ==========================

    name_step = ft.Column(
        spacing=16,
        visible=False,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            title("Vamos nos conhecer?"),

            description(
                "Como podemos chamar você?"
            ),

            name_field,

            live.make(ft.Text, 'value', 
                live.source("Pode ser seu nome, apelido "
                "ou qualquer nome que preferir."),

                size=13,
                color=colors.TEXT_SECONDARY,
                text_align=ft.TextAlign.CENTER,
            ),

            ft.Container(
                bgcolor=colors.SAGE_GREEN,
                border_radius=20,
                padding=16,

                content=ft.Row(
                    spacing=12,

                    controls=[

                        ft.Icon(
                            ft.Icons.LOCK_OUTLINE,
                            color=colors.PRIMARY,
                        ),

                        live.make(ft.Text, 'value', 
                            live.source("Não é necessário criar "
                            "uma conta. Seus dados "
                            "ficam neste dispositivo."),

                            size=13,
                            color=colors.TEXT_PRIMARY,
                            expand=True,
                        ),
                    ],
                ),
            ),
        ],
    )

    # ==========================
    # ETAPA 3: META DIÁRIA
    # ==========================

    goal_step = ft.Column(
        spacing=16,
        visible=False,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            title("No seu próprio ritmo"),

            description(
                "Escolha quanto tempo gostaria "
                "de estudar diariamente."
            ),

            ft.Container(
                bgcolor=colors.WHITE,
                border_radius=24,
                padding=16,

                content=ft.Column(
                    spacing=10,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Icon(
                            ft.Icons.TRACK_CHANGES,
                            size=32,
                            color=colors.PRIMARY,
                        ),

                        live.make(ft.Text, 'value', 
                            live.source("Minha meta diária"),
                            color=colors.TEXT_SECONDARY,
                        ),

                        goal_text,

                        goal_slider,

                        ft.Row(
                            alignment=(
                                ft.MainAxisAlignment
                                .SPACE_BETWEEN
                            ),

                            controls=[

                                live.make(ft.Text, 'value', 
                                    live.source("15 min"),
                                    size=12,
                                    color=colors.PRIMARY,
                                ),

                                live.make(ft.Text, 'value', 
                                    live.source("8 horas"),
                                    size=12,
                                    color=colors.PRIMARY,
                                ),
                            ],
                        ),

                        presets,
                    ],
                ),
            ),

            live.make(ft.Text, 'value', 
                live.source("Você poderá alterar sua meta "
                "a qualquer momento no Perfil. ♡"),

                size=13,
                color=colors.TEXT_SECONDARY,
                text_align=ft.TextAlign.CENTER,
            ),
        ],
    )

    steps = [
        welcome_step,
        name_step,
        goal_step,
    ]

    # ==========================
    # ATUALIZAR ETAPA
    # ==========================

    def render():

        for index, control in enumerate(steps):

            control.visible = (
                index == current_step
            )

        live.set(step_text, 'value', f"{current_step + 1} de 3")

        dots.controls = [

            ft.Container(
                height=8,

                width=(
                    24
                    if index == current_step
                    else 8
                ),

                border_radius=8,

                bgcolor=(
                    colors.PRIMARY

                    if index == current_step

                    else colors.SECONDARY
                ),
            )

            for index in range(3)
        ]

        live.set(next_button.content, 'value', "Começar minha jornada"

            if current_step == 2

            else "Continuar")

        back_button.visible = (
            current_step > 0
        )

        skip_button.visible = (
            current_step == 0
        )

    # ==========================
    # AVANÇAR
    # ==========================

    async def next_step(e):

        nonlocal current_step
        nonlocal finished

        if finished:
            return

        show_error("")

        try:

            # Validar nome antes de avançar

            if current_step == 1:

                name_field.value = validate_name(
                    name_field.value or ""
                )

            # Finalizar apresentação

            if current_step == 2:

                complete_onboarding(
                    name_field.value or "",
                    selected_goal,
                )

                finished = True

                on_finished()

                return

            current_step += 1

            render()

        except ValueError as error:

            show_error(str(error))

        except sqlite3.Error:

            show_error(
                "Não foi possível salvar "
                "suas preferências. "
                "Tente novamente."
            )

        page.update()

    # ==========================
    # VOLTAR
    # ==========================

    async def previous_step(e):

        nonlocal current_step

        if current_step > 0:

            current_step -= 1

            show_error("")

            render()

            page.update()

    # ==========================
    # PULAR APRESENTAÇÃO
    # ==========================

    async def skip_intro(e):

        nonlocal finished

        if finished:
            return

        try:

            skip_onboarding()

        except sqlite3.Error:

            show_error(
                "Não foi possível salvar "
                "a configuração."
            )

            page.update()

            return

        finished = True

        on_finished()

    # ==========================
    # BOTÕES
    # ==========================

    next_button = button(
        "Continuar",
        next_step,
    )

    back_button = button(
        "Voltar",
        previous_step,
        primary=False,
    )

    skip_button = ft.Container(
        padding=12,
        alignment=ft.Alignment.CENTER,
        on_click=skip_intro,

        content=live.make(ft.Text, 'value', 
            live.source("Pular apresentação"),
            size=14,
            color=colors.TEXT_SECONDARY,
        ),
    )

    # ==========================
    # CARTÃO DA LUNA
    # ==========================

    luna_card = ft.Container(
        bgcolor=colors.SECONDARY,
        border_radius=28,
        padding=16,

        content=ft.Column(
            spacing=8,

            horizontal_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),

            controls=[

                ft.Image(
                    src="luna/luna_default.png",
                    width=180,
                    height=180,
                ),

                live.make(ft.Text, 'value', 
                    live.source("Luna ♡"),
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color=colors.PRIMARY,
                ),
            ],
        ),
    )

    # Preparar interface

    render_presets()

    render()

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    return ft.Container(
        expand=True,
        bgcolor=colors.BACKGROUND,
        padding=24,

        content=ft.Column(
            spacing=16,
            scroll=ft.ScrollMode.AUTO,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                # Cabeçalho

                ft.Row(
                    alignment=(
                        ft.MainAxisAlignment
                        .SPACE_BETWEEN
                    ),

                    controls=[

                        live.make(ft.Text, 'value', 
                            live.source("lunary."),
                            size=26,
                            weight=ft.FontWeight.BOLD,
                            color=colors.PRIMARY,
                        ),

                        step_text,
                    ],
                ),

                language_card(page, on_changed=refresh_intro_language),
                luna_card,

                *steps,

                dots,

                message,

                next_button,

                back_button,

                skip_button,
            ],
        ),
    )
