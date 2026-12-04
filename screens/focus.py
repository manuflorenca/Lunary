
import asyncio
import sqlite3
import flet as ft

from styles import colors

from services.timer import StudyTimer
from services.pomodoro import PomodoroCycle
from services.database import save_session

from services.subjects import (
    list_subjects,
    get_subject_name,
)

from services.preferences import (
    get_preferences,
    save_preference,
)


def focus_view(
    page: ft.Page,
    on_saved=None,
    alerts=None,
):

    timer = StudyTimer()

    mode = "Pomodoro"

    preferences = get_preferences()

    config = {
        key: preferences[key]
        for key in [
            "focus",
            "short",
            "long",
            "cycles",
        ]
    }

    cycle = None
    active = False
    phase_started = False
    subject_id = None
    task_id = 0
    pending = None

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
            padding=14,
            alignment=ft.Alignment.CENTER,
            on_click=action,

            content=ft.Text(
                label,
                size=15,
                weight=ft.FontWeight.BOLD,
                color=(
                    colors.WHITE
                    if primary
                    else colors.PRIMARY
                ),
                text_align=ft.TextAlign.CENTER,
            ),
        )

    # ==========================
    # EXPRESSÕES DA LUNA
    # ==========================

    expressions = {
        "default": "luna/luna_default.png",
        "studying": "luna/luna_studying.png",
        "sleeping": "luna/luna_sleeping.png",
        "celebrating": "luna/luna_celebrating.png",
    }

    luna_image = ft.Image(
        src=expressions["default"],
        width=120,
        height=120,
    )

    luna_message = ft.Text(
        "Vamos focar juntinhos? ♡",
        size=14,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    def set_luna(expression, message):

        luna_image.src = expressions.get(
            expression,
            expressions["default"],
        )

        luna_message.value = message

    # ==========================
    # ELEMENTOS DO CRONÔMETRO
    # ==========================

    heading = ft.Text(
        "Hora de focar",
        size=28,
        weight=ft.FontWeight.BOLD,
        color=colors.TEXT_PRIMARY,
    )

    timer_text = ft.Text(
        "25:00",
        size=42,
        weight=ft.FontWeight.BOLD,
        color=colors.TEXT_PRIMARY,
    )

    status_text = ft.Text(
        "Pronta para começar?",
        size=14,
        color=colors.TEXT_SECONDARY,
        text_align=ft.TextAlign.CENTER,
    )

    phase_text = ft.Text(
        "Tempo de foco",
        size=12,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    cycle_text = ft.Text(
        "",
        size=13,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    cycle_dots = ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=8,
    )

    progress = ft.ProgressRing(
        width=180,
        height=180,
        stroke_width=7,
        value=0,
        color=colors.PRIMARY,
        bgcolor=colors.SECONDARY,
    )

    # ==========================
    # SELEÇÃO DE MATÉRIAS
    # ==========================

    async def on_subject_select(e):

        subject.value = e.control.value

        render()

        page.update()

    subject = ft.Dropdown(
        label="O que vamos estudar?",
        options=[],
        border_radius=16,
        border_color=colors.SECONDARY,
        bgcolor=colors.WHITE,
        on_select=on_subject_select,
    )

    def refresh_subjects():

        if active:
            return

        items = list_subjects(
            active_only=True
        )

        ids = [
            item["id"]
            for item in items
        ]

        subject.options = [

            ft.DropdownOption(
                key=item["id"],
                text=item["name"],
            )

            for item in items
        ]

        if subject.value not in ids:

            default = next(
                (
                    item["id"]
                    for item in items

                    if item["name"] == "Programação"
                ),
                None,
            )

            subject.value = (
                default
                or (ids[0] if ids else None)
            )

        if not ids:

            status_text.value = (
                "Nenhuma matéria ativa"
            )

            set_luna(
                "default",
                "Crie ou restaure uma matéria "
                "na aba Perfil. ♡",
            )

        elif status_text.value == "Nenhuma matéria ativa":

            status_text.value = (
                "Pronta para começar?"
            )

            set_luna(
                "default",
                "Vamos focar juntinhos? ♡",
            )

        render()

    # ==========================
    # ETAPA ATUAL
    # ==========================

    def phase_kind():

        if mode == "Livre":
            return "free"

        if cycle is not None:
            return cycle.current.kind

        return "focus"

    def phase_limit():

        if mode == "Livre":
            return None

        if cycle is not None:
            return cycle.current.seconds

        return config["focus"] * 60

    # ==========================
    # ATUALIZAR TEMPO
    # ==========================

    def refresh_clock():

        target = phase_limit()

        elapsed = timer.elapsed()

        if target is not None:

            timer_text.value = timer.format_time(
                max(0, target - elapsed)
            )

            progress.value = min(
                elapsed / target,
                1,
            )

        else:

            timer_text.value = timer.format_time(
                elapsed
            )

            progress.value = 0

    # ==========================
    # ATUALIZAR INTERFACE
    # ==========================

    def render():

        kind = phase_kind()

        is_break = kind in [
            "short", "long"
        ]

        accent = (
            "#678565"
            if is_break
            else colors.PRIMARY
        )

        phase_background = (
            colors.MOON_GOLD
            if kind == "long"

            else colors.SAGE_GREEN
            if kind == "short"

            else colors.SECONDARY
        )

        heading.value = (
            "Hora de descansar"
            if is_break
            else "Hora de focar"
        )

        luna_card.bgcolor = phase_background

        progress.color = accent
        progress.bgcolor = phase_background

        refresh_clock()

        phase_text.value = {
            "free": "Cronômetro livre",
            "focus": "Tempo de foco",
            "short": "Descanso curto",
            "long": "Descanso longo",
        }[kind]

        cycle_text.visible = (
            mode == "Pomodoro"
        )

        cycle_dots.visible = (
            mode == "Pomodoro"
        )

        if cycle is not None:

            number = cycle.current.number

            count = cycle.cycles

            completed_focus = (
                number
                if is_break
                else number - 1
            )

            cycle_text.value = (
                f"Descanso após foco {number} de {count}"
                if is_break
                else f"Foco {number} de {count}"
            )

        else:

            number = 0
            completed_focus = 0
            count = config["cycles"]

            cycle_text.value = (
                f"{count} etapas de foco"
            )

        cycle_dots.controls = [

            ft.Container(
                width=13,
                height=13,
                border_radius=7,

                bgcolor=(
                    "#91AD8A"
                    if n <= completed_focus

                    else colors.PRIMARY
                    if n == number

                    else colors.SECONDARY
                ),
            )

            for n in range(1, count + 1)
        ]

        subject.disabled = active

        free_button.disabled = active

        pomodoro_button.disabled = active

        settings_card.visible = (
            mode == "Pomodoro"
            and not active
        )

        for control, selected in [
            (free_button, mode == "Livre"),
            (pomodoro_button, mode == "Pomodoro"),
        ]:

            control.bgcolor = (
                colors.PRIMARY
                if selected
                else colors.SECONDARY
            )

            control.content.color = (
                colors.WHITE
                if selected
                else colors.PRIMARY
            )

        if pending is not None:

            label = "Tentar salvar novamente"

        elif timer.running:

            label = "Pausar"

        elif active and phase_started:

            label = "Continuar"

        elif active and is_break:

            label = "Iniciar descanso"

        elif active:

            label = "Iniciar próximo foco"

        else:

            label = (
                "Iniciar ciclo"
                if mode == "Pomodoro"
                else "Iniciar sessão"
            )

        start_button.content.value = label

        start_button.disabled = (
            not active
            and not subject.value
        )

        start_button.bgcolor = (
            colors.SECONDARY
            if start_button.disabled
            else accent
        )

        start_button.content.color = (
            colors.PRIMARY
            if start_button.disabled
            else colors.WHITE
        )

        finish_button.visible = active

        finish_button.disabled = (
            pending is not None
        )

        finish_button.content.value = (
            "Encerrar ciclo"
            if mode == "Pomodoro"
            else "Encerrar sessão"
        )

        skip_button.visible = (
            active
            and is_break
            and pending is None
        )

    # ==========================
    # CONTROLAR AVISOS E TELA
    # ==========================

    def update_running(running):

        if alerts is not None:

            alerts.set_running(running)

    def notify(message):

        if alerts is not None:

            page.run_task(
                alerts.notify,
                message,
            )

    # ==========================
    # ALTERAR MODO
    # ==========================

    async def change_mode(new_mode):

        nonlocal mode

        if active:
            return

        mode = new_mode

        timer.reset()

        status_text.value = (
            "Pronta para começar?"
        )

        set_luna(
            "default",
            "Vamos focar juntinhos? ♡",
        )

        refresh_subjects()

        page.update()

    async def select_free(e):

        await change_mode("Livre")

    async def select_pomodoro(e):

        await change_mode("Pomodoro")

    # ==========================
    # ENCERRAR ETAPA
    # ==========================

    def finish_phase(action="advance"):

        nonlocal active
        nonlocal cycle
        nonlocal phase_started
        nonlocal subject_id
        nonlocal task_id
        nonlocal pending

        if not active:
            return

        timer.pause()

        update_running(False)

        task_id += 1

        kind = phase_kind()

        target = phase_limit()

        elapsed = timer.elapsed()

        if target is not None:

            elapsed = min(
                elapsed,
                target,
            )

        natural_finish = (
            action == "advance"
            and target is not None
            and elapsed >= target
        )

        saved = False

        # Salvar apenas tempo de estudo

        if (
            kind in ["focus", "free"]
            and elapsed > 0
        ):

            try:

                name = get_subject_name(
                    subject_id
                )

                completed = (
                    kind == "focus"
                    and target is not None
                    and elapsed >= target
                )

                save_session(
                    subject=name,
                    duration=elapsed,
                    mode=mode,
                    completed=completed,
                )

                saved = True

            except (sqlite3.Error, ValueError) as error:

                print(
                    "Erro ao salvar:",
                    error
                )

                pending = action

                status_text.value = (
                    "Não foi possível salvar."
                )

                set_luna(
                    "default",
                    "Tente salvar novamente. "
                    "Seu tempo foi preservado. ♡",
                )

                render()

                page.update()

                return

        pending = None

        timer.reset()

        phase_started = False

        # Encerramento manual

        if action == "end" or mode == "Livre":

            active = False
            cycle = None
            subject_id = None

            status_text.value = (
                "Sessão salva!"
                if saved
                else "Sessão encerrada."
            )

            if saved:

                set_luna(
                    "celebrating",
                    f"Parabéns! Você estudou "
                    f"{timer.format_time(elapsed)} "
                    f"nesta etapa! ♡",
                )

            else:

                set_luna(
                    "default",
                    "Cada pequeno passo importa. ♡",
                )

        # Avançar no Pomodoro

        else:

            next_phase = cycle.advance()

            if next_phase is None:

                active = False
                cycle = None
                subject_id = None

                status_text.value = (
                    "Ciclo concluído!"
                )

                set_luna(
                    "celebrating",
                    "Parabéns por completar "
                    "seu ciclo de estudos! ♡",
                )

            elif next_phase.kind == "short":

                status_text.value = (
                    "Foco concluído!"
                )

                set_luna(
                    "celebrating",
                    "Você conseguiu! "
                    "Agora merece uma pausa. ♡",
                )

            elif next_phase.kind == "long":

                status_text.value = (
                    "Todos os focos concluídos!"
                )

                set_luna(
                    "celebrating",
                    "Você foi incrível! "
                    "Hora de descansar. ♡",
                )

            else:

                status_text.value = (
                    "Próximo foco disponível"
                )

                set_luna(
                    "default",
                    "Vamos continuar quando "
                    "você estiver pronta. ♡",
                )

        if not active:

            refresh_subjects()

        render()

        if saved and on_saved is not None:

            on_saved()

        page.update()

        # Avisar somente quando o tempo
        # programado terminar naturalmente

        if natural_finish:

            if not active:

                notify(
                    "Ciclo Pomodoro concluído! ♡"
                )

            elif kind == "focus":

                notify(
                    "Foco concluído! "
                    "Hora de descansar. ♡"
                )

            else:

                notify(
                    "Descanso concluído! "
                    "Vamos continuar? ♡"
                )

    # ==========================
    # LOOP DO CRONÔMETRO
    # ==========================

    async def update_timer(current_task):

        while (
            active
            and timer.running
            and current_task == task_id
        ):

            target = phase_limit()

            if (
                target is not None
                and timer.elapsed() >= target
            ):

                finish_phase("advance")

                return

            refresh_clock()

            page.update()

            await asyncio.sleep(0.25)

    # ==========================
    # INICIAR OU PAUSAR
    # ==========================

    async def toggle_timer(e):

        nonlocal active
        nonlocal cycle
        nonlocal subject_id
        nonlocal phase_started
        nonlocal task_id

        if pending is not None:

            finish_phase(pending)

            return

        if timer.running:

            target = phase_limit()

            if (
                target is not None
                and timer.elapsed() >= target
            ):

                finish_phase("advance")

                return

            timer.pause()

            update_running(False)

            task_id += 1

            status_text.value = (
                "Etapa pausada"
            )

            set_luna(
                "sleeping",
                "A Luna vai descansar um pouquinho. ♡",
            )

            render()

            page.update()

            return

        # Criar sessão

        if not active:

            if not subject.value:
                return

            subject_id = subject.value

            if mode == "Pomodoro":

                cycle = PomodoroCycle(
                    focus_minutes=config["focus"],
                    short_minutes=config["short"],
                    long_minutes=config["long"],
                    cycles=config["cycles"],
                )

            else:

                cycle = None

            active = True

        phase_started = True

        timer.start()

        update_running(True)

        task_id += 1

        if phase_kind() in ["short", "long"]:

            status_text.value = (
                "Descanso em andamento"
            )

            set_luna(
                "sleeping",
                "Hora de recarregar "
                "nossas energias. ♡",
            )

        else:

            status_text.value = (
                "Sessão em andamento"
            )

            set_luna(
                "studying",
                "A Luna está estudando com você!",
            )

        render()

        page.update()

        page.run_task(
            update_timer,
            task_id,
        )

    # ==========================
    # ENCERRAR OU PULAR
    # ==========================

    async def stop_timer(e):

        if pending is None:

            finish_phase("end")

    async def skip_break(e):

        if (
            active
            and pending is None
            and phase_kind() in ["short", "long"]
        ):

            finish_phase("advance")

    # ==========================
    # MODOS DE ESTUDO
    # ==========================

    free_button = button(
        "Cronômetro",
        select_free,
        primary=False,
    )

    free_button.expand = True

    pomodoro_button = button(
        "Pomodoro",
        select_pomodoro,
    )

    pomodoro_button.expand = True

    # ==========================
    # CONFIGURAÇÕES PERSISTENTES
    # ==========================

    settings_message = ft.Text(
        "",
        size=12,
        color=colors.PRIMARY,
    )

    def setting_slider(
        key,
        label,
        minimum,
        maximum,
        unit,
    ):

        value_text = ft.Text(
            f"{config[key]} {unit}",
            color=colors.PRIMARY,
            weight=ft.FontWeight.BOLD,
        )

        async def on_change(e):

            if active:
                return

            value = int(
                round(e.control.value)
            )

            value = max(
                minimum,
                min(maximum, value),
            )

            value_text.value = (
                f"{value} {unit}"
            )

            page.update()

        async def on_change_end(e):

            if active:
                return

            previous = config[key]

            value = int(
                round(e.control.value)
            )

            value = max(
                minimum,
                min(maximum, value),
            )

            try:

                save_preference(
                    key,
                    value,
                )

                config[key] = value

                settings_message.value = (
                    "Configurações salvas! ♡"
                )

                settings_message.color = (
                    colors.PRIMARY
                )

            except (ValueError, sqlite3.Error):

                e.control.value = previous

                settings_message.value = (
                    "Não foi possível salvar "
                    "esta configuração."
                )

                settings_message.color = "#AD6262"

            value_text.value = (
                f"{config[key]} {unit}"
            )

            render()

            page.update()

        return ft.Column(
            spacing=4,

            controls=[

                ft.Row(
                    alignment=(
                        ft.MainAxisAlignment.SPACE_BETWEEN
                    ),

                    controls=[

                        ft.Text(
                            label,
                            size=14,
                            color=colors.TEXT_PRIMARY,
                        ),

                        value_text,
                    ],
                ),

                ft.Slider(
                    min=minimum,
                    max=maximum,
                    divisions=maximum - minimum,
                    value=config[key],
                    active_color=colors.PRIMARY,
                    inactive_color=colors.SECONDARY,

                    on_change=on_change,

                    on_change_end=on_change_end,
                ),
            ],
        )

    settings_card = ft.Container(
        bgcolor=colors.WHITE,
        border_radius=24,
        padding=16,

        content=ft.Column(
            spacing=12,

            controls=[

                ft.Text(
                    "Personalizar Pomodoro",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY,
                ),

                setting_slider(
                    "focus",
                    "Tempo de foco",
                    1,
                    90,
                    "min",
                ),

                setting_slider(
                    "short",
                    "Descanso curto",
                    1,
                    30,
                    "min",
                ),

                setting_slider(
                    "long",
                    "Descanso longo",
                    1,
                    60,
                    "min",
                ),

                setting_slider(
                    "cycles",
                    "Ciclos de foco",
                    1,
                    8,
                    "x",
                ),

                settings_message,

                ft.Text(
                    "Suas preferências são salvas "
                    "automaticamente. Os descansos "
                    "não contam como estudo.",

                    size=12,
                    color=colors.TEXT_SECONDARY,
                ),
            ],
        ),
    )

    # ==========================
    # CARTÃO DA LUNA
    # ==========================

    luna_card = ft.Container(
        bgcolor=colors.SECONDARY,
        border_radius=24,
        padding=10,

        content=ft.Column(
            spacing=6,

            horizontal_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),

            controls=[
                luna_image,
                luna_message,
            ],
        ),
    )

    # ==========================
    # BOTÕES
    # ==========================

    start_button = button(
        "Iniciar ciclo",
        toggle_timer,
    )

    finish_button = button(
        "Encerrar ciclo",
        stop_timer,
        primary=False,
    )

    skip_button = button(
        "Pular descanso",
        skip_break,
        primary=False,
    )

    refresh_subjects()

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    view = ft.Column(
        expand=True,
        spacing=14,
        scroll=ft.ScrollMode.AUTO,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            heading,

            ft.Text(
                "Um pequeno passo de cada vez. ♡",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            ft.Row(
                controls=[
                    free_button,
                    pomodoro_button,
                ],
            ),

            cycle_dots,

            cycle_text,

            luna_card,

            subject,

            ft.Container(
                alignment=ft.Alignment.CENTER,

                content=ft.Stack(
                    width=200,
                    height=200,
                    alignment=ft.Alignment.CENTER,

                    controls=[

                        progress,

                        ft.Column(
                            alignment=(
                                ft.MainAxisAlignment.CENTER
                            ),

                            horizontal_alignment=(
                                ft.CrossAxisAlignment.CENTER
                            ),

                            spacing=4,

                            controls=[

                                ft.Icon(
                                    ft.Icons.DARK_MODE_ROUNDED,
                                    color=colors.PRIMARY,
                                    size=24,
                                ),

                                timer_text,

                                phase_text,
                            ],
                        ),
                    ],
                ),
            ),

            status_text,

            start_button,

            skip_button,

            finish_button,

            settings_card,
        ],
    )

    return view, refresh_subjects
