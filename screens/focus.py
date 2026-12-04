
import asyncio
import sqlite3
from datetime import datetime

import flet as ft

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


# ==========================
# IDENTIDADE VISUAL
# ==========================

PURPLE = "#756587"
DEEP_PURPLE = "#59466D"
LAVENDER = "#E8DEEF"

GREEN = "#E3EBDC"
GREEN_TEXT = "#526E50"

GOLD = "#F4D38E"
GOLD_TEXT = "#826339"
CREAM_GOLD = "#FFF5DE"

MUTED = "#81728C"
WHITE = "#FFFDF9"

TITLE_FONT = "Fredoka"

LUNA_SIZE = 250
SCENE_HEIGHT = 245


def cozy_title(text, size=20, color=PURPLE):

    return ft.Text(
        text,
        font_family=TITLE_FONT,
        size=size,
        weight=ft.FontWeight.BOLD,
        color=color,
    )


# ==========================
# HORÁRIO DO DISPOSITIVO
# ==========================

def is_night_time():

    hour = datetime.now().hour

    return hour >= 18 or hour < 6


# ==========================
# TELA DE FOCO
# ==========================

def focus_view(page: ft.Page, on_saved=None, alerts=None):

    fonts = dict(page.fonts or {})
    fonts[TITLE_FONT] = "fonts/Fredoka.ttf"
    page.fonts = fonts

    timer = StudyTimer()

    mode = "Pomodoro"

    preferences = get_preferences()

    config = {
        key: preferences[key]
        for key in ["focus", "short", "long", "cycles"]
    }

    cycle = None
    active = False
    phase_started = False
    subject_id = None
    selected_subject = None
    subject_items = []

    task_id = 0
    pending = None
    settings_open = False

    expression = "default"
    motion_tick = 0
    last_night = None

    # ==========================
    # EXPRESSÕES DA LUNA
    # ==========================

    expressions = {
        "default": "luna/luna_idle.webp",
        "studying": "luna/luna_studying.png",
        "sleeping": "luna/luna_sleeping.png",
        "celebrating": "luna/luna_celebrating.png",
    }

    luna_image = ft.Image(
        src=expressions["default"],
        width=LUNA_SIZE,
        height=LUNA_SIZE,
        fit=ft.BoxFit.CONTAIN,

        error_content=ft.Image(
            src="luna/luna_front.png",
            width=LUNA_SIZE,
            height=LUNA_SIZE,
            fit=ft.BoxFit.CONTAIN,
        ),
    )

    luna_motion = ft.Container(
        width=LUNA_SIZE,
        height=LUNA_SIZE,

        scale=1.0,
        offset=ft.Offset(0, 0),

        animate_scale=ft.Animation(
            1400,
            ft.AnimationCurve.EASE_IN_OUT,
        ),

        animate_offset=ft.Animation(
            1400,
            ft.AnimationCurve.EASE_IN_OUT,
        ),

        content=luna_image,
    )

    luna_message = ft.Text(
        "Vamos focar juntinhos?",
        size=13,
        color=DEEP_PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    def set_luna(new_expression, message):

        nonlocal expression
        nonlocal motion_tick

        expression = new_expression
        motion_tick = 0

        luna_image.src = expressions.get(
            expression,
            expressions["default"],
        )

        # tamanhos diferentes por pose
        size_map = {
            "default": 250,
            "studying": 270,
            "sleeping": 260,
            "celebrating": 265,
        }

        current_size = size_map.get(expression, 250)

        luna_image.width = current_size
        luna_image.height = current_size

        luna_motion.width = current_size
        luna_motion.height = current_size

        luna_motion.scale = 1.0
        luna_motion.offset = ft.Offset(0, 0)

        luna_message.value = message

    # ==========================
    # ELEMENTOS DECORATIVOS
    # ==========================

    def star(top, left=None, right=None, size=15):

        return ft.Container(
            top=top,
            left=left,
            right=right,

            content=ft.Text(
                "✦",
                size=size,
                color=GOLD,
            ),
        )

    stars = [
        star(top=15, right=25, size=22),
        star(top=55, right=45, size=12),
        star(top=100, left=23, size=15),
        star(top=145, right=18, size=13),
        star(top=9, left=106, size=10),
    ]

    sun_icon = ft.Icon(
        ft.Icons.WB_SUNNY_ROUNDED,
        size=48,
        color="#E8B958",
        visible=False,
    )

    moon_icon = ft.Icon(
        ft.Icons.DARK_MODE_ROUNDED,
        size=50,
        color="#FFF0C6",
        visible=True,
    )

    sky_clouds = ft.Image(
        src="brand/lunary_clouds.png",
        fit=ft.BoxFit.FILL,
        opacity=0.45,
    )

    # ==========================
    # CENÁRIO DIA E NOITE
    # ==========================

    def apply_sky():

        nonlocal last_night

        night = is_night_time()

        if night == last_night:
            return False

        last_night = night

        if night:

            top_color = "#9484B5"
            bottom_color = "#E8DEEF"

            moon_icon.visible = True
            sun_icon.visible = False

            sky_clouds.opacity = 0.45

        else:

            top_color = "#C5DDEB"
            bottom_color = "#F8E9D1"

            moon_icon.visible = False
            sun_icon.visible = True

            sky_clouds.opacity = 0.30

        scene.gradient = ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER,
            end=ft.Alignment.BOTTOM_CENTER,

            colors=[
                top_color,
                bottom_color,
            ],
        )

        for item in stars:
            item.visible = night

        return True

    # ==========================
    # ANIMAÇÕES DA MASCOTE
    # ==========================

    @ft.control
    class LivingScene(ft.Container):

        def did_mount(self):

            self._task = self.page.run_task(
                self.animate_scene
            )

        def will_unmount(self):

            task = getattr(self, "_task", None)

            if task is not None:
                task.cancel()

        async def animate_scene(self):

            nonlocal motion_tick

            try:

                while True:

                    changed = apply_sky()

                    if expression != "default":

                        motion_tick += 1

                        pulse = motion_tick % 2 == 1

                        # Respiração durante o estudo

                        if expression == "studying":

                            luna_motion.scale = ft.Scale(
                                scale_x=1.01 if pulse else 1.0,
                                scale_y=1.025 if pulse else 1.0,
                                alignment=ft.Alignment.BOTTOM_CENTER,
                            )

                            luna_motion.offset = ft.Offset(0, 0)

                            changed = True

                        # Respiração durante o sono

                        elif expression == "sleeping":

                            luna_motion.scale = ft.Scale(
                                scale_x=1.02 if pulse else 1.0,
                                scale_y=1.035 if pulse else 1.0,
                                alignment=ft.Alignment.BOTTOM_CENTER,
                            )

                            luna_motion.offset = ft.Offset(0, 0)

                            changed = True

                        # Comemoração suave

                        elif expression == "celebrating":

                            if motion_tick <= 4:

                                luna_motion.scale = (
                                    1.065 if pulse else 1.0
                                )

                                luna_motion.offset = ft.Offset(
                                    0,
                                    -0.025 if pulse else 0,
                                )

                                changed = True

                    if changed:
                        self.update()

                    await asyncio.sleep(1.5)

            except asyncio.CancelledError:

                return

    # ==========================
    # CENÁRIO ILUSTRADO
    # ==========================

    scene = LivingScene(
        height=SCENE_HEIGHT,

        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER,
            end=ft.Alignment.BOTTOM_CENTER,
            colors=["#BBA7D0", LAVENDER],
        ),

        content=ft.Stack(
            height=SCENE_HEIGHT,

            controls=[

                ft.Container(
                    top=15,
                    left=20,
                    content=ft.Stack(
                        width=52,
                        height=52,
                        controls=[
                            sun_icon,
                            moon_icon,
                        ],
                    ),
                ),

                *stars,

                # Nuvens

                ft.Container(
                    left=0,
                    right=0,
                    bottom=0,
                    height=75,
                    content=sky_clouds,
                ),

                # Sombra da Luna

                ft.Container(
                    left=0,
                    right=0,
                    bottom=13,
                    height=12,

                    alignment=ft.Alignment.CENTER,

                    content=ft.Container(
                        width=150,
                        height=14,
                        bgcolor="#A797B9",
                        border_radius=20,
                        opacity=0.20,
                    ),
                ),

                # Mascote maior

                ft.Container(
                    top=0,
                    left=0,
                    right=0,
                    height=SCENE_HEIGHT - 25,
                    alignment=ft.Alignment.CENTER,
                    content=luna_motion,
                ),
            ],
        ),
    )

    apply_sky()

    # ==========================
    # ELEMENTOS DO CRONÔMETRO
    # ==========================

    heading = cozy_title(
        "Hora de focar",
        size=30,
    )

    subtitle = ft.Text(
        "Um pequeno passo de cada vez.",
        size=13,
        color=MUTED,
    )

    timer_text = cozy_title(
        "25:00",
        size=38,
        color=DEEP_PURPLE,
    )

    phase_text = ft.Text(
        "Tempo de foco",
        size=12,
        color=PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    status_text = ft.Text(
        "Tudo pronto para começar?",
        size=12,
        color=PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    cycle_text = ft.Text(
        "",
        size=12,
        color=PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    cycle_dots = ft.Row(
        spacing=7,
        alignment=ft.MainAxisAlignment.CENTER,
    )

    clock_icon = ft.Icon(
        ft.Icons.DARK_MODE_ROUNDED,
        size=23,
        color=PURPLE,
    )

    progress = ft.ProgressRing(
        width=165,
        height=165,
        stroke_width=6,
        stroke_cap=ft.StrokeCap.ROUND,
        track_gap=0,

        value=0,
        color=PURPLE,
        bgcolor="#D1C2DF",
    )

    # ==========================
    # BOTÕES PERSONALIZADOS
    # ==========================

    def make_button(label, icon, action, primary=True):

        button_icon = ft.Icon(
            icon,
            size=20,
            color=WHITE if primary else PURPLE,
        )

        button_text = cozy_title(
            label,
            size=16,
            color=WHITE if primary else PURPLE,
        )

        button = ft.Container(
            bgcolor=PURPLE if primary else WHITE,
            border_radius=22,
            padding=12,

            alignment=ft.Alignment.CENTER,
            on_click=action,

            content=ft.Row(
                spacing=7,
                alignment=ft.MainAxisAlignment.CENTER,

                controls=[
                    button_icon,
                    button_text,
                ],
            ),
        )

        return button, button_text, button_icon

    # ==========================
    # NOVO SELETOR DE MATÉRIAS
    # ==========================

    subject_display = cozy_title(
        "Selecionar matéria",
        size=18,
        color=DEEP_PURPLE,
    )

    subject_dot = ft.Container(
        width=11,
        height=11,
        border_radius=10,
        bgcolor=PURPLE,
    )

    subject_arrow = ft.Icon(
        ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED,
        color=PURPLE,
        size=25,
    )

    async def close_picker(e):

        page.pop_dialog()

    def subject_handler(item):

        async def handler(e):

            nonlocal selected_subject

            if active:
                page.pop_dialog()
                return

            selected_subject = item["id"]

            update_subject_display()

            page.pop_dialog()

            render()

            page.update()

        return handler

    async def open_subject_picker(e):

        if active:
            return

        refresh_subjects()

        rows = []

        for item in subject_items:

            selected = item["id"] == selected_subject

            rows.append(

                ft.Container(
                    bgcolor=LAVENDER if selected else WHITE,
                    border_radius=16,
                    padding=12,

                    on_click=subject_handler(item),

                    content=ft.Row(
                        spacing=12,

                        controls=[

                            ft.Container(
                                width=36,
                                height=36,
                                border_radius=13,
                                bgcolor=item.get("color") or LAVENDER,

                                alignment=ft.Alignment.CENTER,

                                content=ft.Icon(
                                    ft.Icons.BOOK_OUTLINED,
                                    size=19,
                                    color=DEEP_PURPLE,
                                ),
                            ),

                            ft.Text(
                                item["name"],
                                size=14,
                                color=DEEP_PURPLE,
                                weight=ft.FontWeight.BOLD,
                                expand=True,
                            ),

                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE_OUTLINE
                                if selected
                                else ft.Icons.RADIO_BUTTON_UNCHECKED,

                                color=PURPLE,
                                size=20,
                            ),
                        ],
                    ),
                )
            )

        if not rows:

            rows.append(
                ft.Text(
                    "Crie uma matéria no Perfil.",
                    color=MUTED,
                )
            )

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor="#F7F4EE",

            title=cozy_title(
                "Vamos estudar o quê?",
                size=23,
            ),

            content=ft.Container(
                width=300,

                content=ft.Column(
                    tight=True,
                    height=min(320, max(70, len(rows) * 68)),
                    scroll=ft.ScrollMode.AUTO,
                    spacing=8,
                    controls=rows,
                ),
            ),

            actions=[

                ft.TextButton(
                    "Cancelar",
                    on_click=close_picker,
                ),
            ],
        )

        page.show_dialog(dialog)

    subject_selector = ft.Container(
        bgcolor=WHITE,
        border_radius=23,
        padding=12,

        on_click=open_subject_picker,

        content=ft.Row(
            spacing=12,

            controls=[

                ft.Container(
                    width=44,
                    height=44,
                    bgcolor=LAVENDER,
                    border_radius=17,

                    alignment=ft.Alignment.CENTER,

                    content=ft.Icon(
                        ft.Icons.BOOK_OUTLINED,
                        color=PURPLE,
                        size=23,
                    ),
                ),

                ft.Column(
                    expand=True,
                    spacing=3,

                    controls=[

                        ft.Text(
                            "O que vamos estudar?",
                            size=11,
                            color=MUTED,
                        ),

                        subject_display,
                    ],
                ),

                subject_dot,

                subject_arrow,
            ],
        ),
    )

    def update_subject_display():

        item = next(
            (
                item
                for item in subject_items
                if item["id"] == selected_subject
            ),
            None,
        )

        if item:

            subject_display.value = item["name"]

            subject_dot.bgcolor = (
                item.get("color") or PURPLE
            )

            subject_dot.visible = True

        else:

            subject_display.value = "Selecionar matéria"
            subject_dot.visible = False

    def refresh_subjects():

        nonlocal subject_items
        nonlocal selected_subject

        if active:
            return

        subject_items = list_subjects(
            active_only=True
        )

        ids = [
            item["id"]
            for item in subject_items
        ]

        if selected_subject not in ids:

            default = next(
                (
                    item["id"]
                    for item in subject_items
                    if item["name"] == "Programação"
                ),
                None,
            )

            selected_subject = (
                default or (ids[0] if ids else None)
            )

        update_subject_display()

        if not ids:

            status_text.value = "Nenhuma matéria ativa"

            set_luna(
                "default",
                "Crie ou restaure uma matéria no Perfil.",
            )

        elif status_text.value == "Nenhuma matéria ativa":

            status_text.value = "Tudo pronto para começar?"

            set_luna(
                "default",
                "Vamos focar juntinhos?",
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
    # ATUALIZAR CONTAGEM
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

        timer_text.size = (
            30 if len(timer_text.value) > 5 else 38
        )

    # ==========================
    # ATUALIZAR INTERFACE
    # ==========================

    def render():

        kind = phase_kind()

        is_break = kind in ["short", "long"]

        if kind == "short":

            background = GREEN
            accent = GREEN_TEXT
            track = "#C0D1BA"

        elif kind == "long":

            background = CREAM_GOLD
            accent = GOLD_TEXT
            track = "#E7D5AB"

        else:

            background = LAVENDER
            accent = PURPLE
            track = "#D1C2DF"

        heading.value = (
            "Hora de descansar"
            if is_break
            else "Hora de focar"
        )

        heading.color = accent

        subtitle.value = (
            "Descansar também faz parte da jornada."
            if is_break
            else "Um pequeno passo de cada vez."
        )

        focus_card.bgcolor = background

        apply_sky()

        luna_message.color = accent

        progress.color = accent
        progress.bgcolor = track

        timer_text.color = accent
        clock_icon.color = accent
        phase_text.color = accent
        status_text.color = accent
        cycle_text.color = accent

        refresh_clock()

        phase_text.value = {
            "free": "Cronômetro livre",
            "focus": "Tempo de foco",
            "short": "Descanso curto",
            "long": "Descanso longo",
        }[kind]

        # Indicadores dos ciclos

        cycle_text.visible = mode == "Pomodoro"
        cycle_dots.visible = mode == "Pomodoro"

        if cycle is not None:

            number = cycle.current.number
            count = cycle.cycles

            completed_focus = (
                number if is_break else number - 1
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
                width=11,
                height=11,
                border_radius=10,

                bgcolor=(
                    "#91AD8A"
                    if n <= completed_focus
                    else accent
                    if n == number
                    else track
                ),
            )

            for n in range(1, count + 1)
        ]

        # Bloquear matéria durante o estudo

        subject_selector.disabled = active
        subject_selector.opacity = 0.8 if active else 1

        subject_arrow.name = (
            ft.Icons.LOCK_OUTLINE
            if active
            else ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED
        )

        free_button.disabled = active
        pomodoro_button.disabled = active

        for control, label, selected in [

            (free_button, free_label, mode == "Livre"),

            (pomodoro_button, pomodoro_label, mode == "Pomodoro"),

        ]:

            control.bgcolor = (
                PURPLE if selected else LAVENDER
            )

            label.color = (
                WHITE if selected else PURPLE
            )

        # Configurações recolhíveis

        settings_card.visible = (
            mode == "Pomodoro" and not active
        )

        settings_body.visible = settings_open

        settings_arrow.name = (
            ft.Icons.EXPAND_LESS
            if settings_open
            else ft.Icons.EXPAND_MORE
        )

        settings_summary.value = (
            f'{config["focus"]} min de foco'
            f' · {config["short"]} min de pausa'
            f' · {config["cycles"]} ciclos'
        )

        # Botão principal

        if pending is not None:

            label = "Tentar salvar novamente"
            icon = ft.Icons.REFRESH

        elif timer.running:

            label = "Pausar"
            icon = ft.Icons.PAUSE_ROUNDED

        elif active and phase_started:

            label = "Continuar"
            icon = ft.Icons.PLAY_ARROW_ROUNDED

        elif active and is_break:

            label = "Iniciar descanso"
            icon = ft.Icons.PLAY_ARROW_ROUNDED

        elif active:

            label = "Iniciar próximo foco"
            icon = ft.Icons.PLAY_ARROW_ROUNDED

        else:

            label = (
                "Iniciar ciclo"
                if mode == "Pomodoro"
                else "Iniciar sessão"
            )

            icon = ft.Icons.PLAY_ARROW_ROUNDED

        start_label.value = label
        start_icon.name = icon

        start_button.disabled = (
            not active and not selected_subject
        )

        start_button.bgcolor = (
            "#D5C9DF"
            if start_button.disabled
            else accent
        )

        finish_button.visible = active

        finish_button.disabled = pending is not None

        finish_label.value = (
            "Encerrar ciclo"
            if mode == "Pomodoro"
            else "Encerrar sessão"
        )

        skip_button.visible = (
            active and is_break and pending is None
        )

    # ==========================
    # AVISOS E TELA LIGADA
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
        nonlocal settings_open

        if active:
            return

        mode = new_mode
        settings_open = False

        timer.reset()

        status_text.value = "Tudo pronto para começar?"

        set_luna(
            "default",
            "Vamos focar juntinhos?",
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

            elapsed = min(elapsed, target)

        natural_finish = (
            action == "advance"
            and target is not None
            and elapsed >= target
        )

        saved = False

        # Salvar somente tempo de estudo

        if kind in ["focus", "free"] and elapsed > 0:

            try:

                name = get_subject_name(subject_id)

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

                print("Erro ao salvar:", error)

                pending = action

                status_text.value = "Não foi possível salvar."

                set_luna(
                    "default",
                    "Tente novamente. Seu tempo foi preservado.",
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
                    "Parabéns! Você estudou "
                    f"{timer.format_time(elapsed)}!",
                )

            else:

                set_luna(
                    "default",
                    "Cada pequeno passo importa.",
                )

        # Próxima etapa do Pomodoro

        else:

            next_phase = cycle.advance()

            if next_phase is None:

                active = False
                cycle = None
                subject_id = None

                status_text.value = "Ciclo concluído!"

                set_luna(
                    "celebrating",
                    "Parabéns por completar seu ciclo!",
                )

            elif next_phase.kind == "short":

                status_text.value = "Foco concluído!"

                set_luna(
                    "celebrating",
                    "Você conseguiu! Agora merece uma pausa.",
                )

            elif next_phase.kind == "long":

                status_text.value = "Todos os focos concluídos!"

                set_luna(
                    "celebrating",
                    "Você foi incrível! Hora de descansar.",
                )

            else:

                status_text.value = "Próximo foco disponível"

                set_luna(
                    "default",
                    "Vamos continuar quando quiser.",
                )

        if not active:

            refresh_subjects()

        render()

        if saved and on_saved is not None:

            on_saved()

        page.update()

        if natural_finish:

            if not active:

                notify("Ciclo Pomodoro concluído!")

            elif kind == "focus":

                notify(
                    "Foco concluído! Hora de descansar."
                )

            else:

                notify(
                    "Descanso concluído! Vamos continuar?"
                )

    # ==========================
    # LOOP DO CRONÔMETRO
    # ==========================

    async def update_timer(current_task):

        last_elapsed = -1

        while (
            active
            and timer.running
            and current_task == task_id
        ):

            target = phase_limit()
            elapsed = timer.elapsed()

            if target is not None and elapsed >= target:

                finish_phase("advance")

                return

            if elapsed != last_elapsed:

                refresh_clock()

                page.update()

                last_elapsed = elapsed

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
        nonlocal settings_open

        if pending is not None:

            finish_phase(pending)

            return

        if timer.running:

            target = phase_limit()

            if target is not None and timer.elapsed() >= target:

                finish_phase("advance")

                return

            timer.pause()

            update_running(False)

            task_id += 1

            status_text.value = "Etapa pausada"

            set_luna(
                "sleeping",
                "A Luna vai descansar um pouquinho.",
            )

            render()
            page.update()

            return

        # Nova sessão

        if not active:

            if not selected_subject:
                return

            subject_id = selected_subject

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
            settings_open = False

        phase_started = True

        timer.start()

        update_running(True)

        task_id += 1

        if phase_kind() in ["short", "long"]:

            status_text.value = "Descanso em andamento"

            set_luna(
                "sleeping",
                "Hora de recarregar nossas energias.",
            )

        else:

            status_text.value = "Sessão em andamento"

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
    # ENCERRAR E PULAR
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

    free_label = cozy_title(
        "Cronômetro",
        size=16,
    )

    pomodoro_label = cozy_title(
        "Pomodoro",
        size=16,
        color=WHITE,
    )

    free_button = ft.Container(
        expand=True,
        padding=11,
        border_radius=18,
        bgcolor=LAVENDER,
        alignment=ft.Alignment.CENTER,
        content=free_label,
        on_click=select_free,
    )

    pomodoro_button = ft.Container(
        expand=True,
        padding=11,
        border_radius=18,
        bgcolor=PURPLE,
        alignment=ft.Alignment.CENTER,
        content=pomodoro_label,
        on_click=select_pomodoro,
    )

    mode_selector = ft.Container(
        bgcolor=LAVENDER,
        border_radius=24,
        padding=5,

        content=ft.Row(
            spacing=5,

            controls=[
                free_button,
                pomodoro_button,
            ],
        ),
    )

    # ==========================
    # CONFIGURAÇÕES DO POMODORO
    # ==========================

    settings_message = ft.Text(
        "",
        size=12,
        color=GOLD_TEXT,
    )

    settings_summary = ft.Text(
        "",
        size=11,
        color=GOLD_TEXT,
    )

    settings_arrow = ft.Icon(
        ft.Icons.EXPAND_MORE,
        color=GOLD_TEXT,
    )

    async def toggle_settings(e):

        nonlocal settings_open

        if active:
            return

        settings_open = not settings_open

        render()
        page.update()

    def setting_slider(key, label, minimum, maximum, unit):

        value_text = cozy_title(
            f"{config[key]} {unit}",
            size=16,
            color=GOLD_TEXT,
        )

        async def on_change(e):

            if active:
                return

            value = int(round(e.control.value))

            value_text.value = f"{value} {unit}"

            page.update()

        async def on_change_end(e):

            if active:
                return

            previous = config[key]

            value = max(
                minimum,
                min(maximum, int(round(e.control.value))),
            )

            try:

                save_preference(key, value)

                config[key] = value

                settings_message.value = "Preferências salvas!"
                settings_message.color = GOLD_TEXT

            except (ValueError, sqlite3.Error):

                e.control.value = previous

                settings_message.value = "Não foi possível salvar."
                settings_message.color = "#AD6262"

            value_text.value = f"{config[key]} {unit}"

            render()
            page.update()

        return ft.Column(
            spacing=2,

            controls=[

                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,

                    controls=[

                        ft.Text(
                            label,
                            size=13,
                            color=GOLD_TEXT,
                        ),

                        value_text,
                    ],
                ),

                ft.Slider(
                    min=minimum,
                    max=maximum,
                    divisions=maximum - minimum,
                    value=config[key],

                    active_color="#B99A60",
                    inactive_color="#EADCB9",

                    on_change=on_change,
                    on_change_end=on_change_end,
                ),
            ],
        )

    settings_body = ft.Column(
        visible=False,
        spacing=8,

        controls=[

            ft.Divider(
                color="#EADCB9",
                height=8,
            ),

            setting_slider(
                "focus", "Tempo de foco", 1, 90, "min"
            ),

            setting_slider(
                "short", "Descanso curto", 1, 30, "min"
            ),

            setting_slider(
                "long", "Descanso longo", 1, 60, "min"
            ),

            setting_slider(
                "cycles", "Ciclos de foco", 1, 8, "x"
            ),

            settings_message,

            ft.Text(
                "As preferências são salvas automaticamente. "
                "Os descansos não contam como estudo.",

                size=11,
                color=GOLD_TEXT,
            ),
        ],
    )

    settings_card = ft.Container(
        bgcolor=CREAM_GOLD,
        border_radius=24,
        padding=14,

        content=ft.Column(
            spacing=8,

            controls=[

                ft.Container(
                    on_click=toggle_settings,

                    content=ft.Row(
                        spacing=10,

                        controls=[

                            ft.Container(
                                width=38,
                                height=38,
                                bgcolor="#F1E1BC",
                                border_radius=18,
                                alignment=ft.Alignment.CENTER,

                                content=ft.Icon(
                                    ft.Icons.TUNE,
                                    size=21,
                                    color=GOLD_TEXT,
                                ),
                            ),

                            ft.Column(
                                expand=True,
                                spacing=3,

                                controls=[

                                    cozy_title(
                                        "Personalizar Pomodoro",
                                        size=17,
                                        color=GOLD_TEXT,
                                    ),

                                    settings_summary,
                                ],
                            ),

                            settings_arrow,
                        ],
                    ),
                ),

                settings_body,
            ],
        ),
    )

    # ==========================
    # CRONÔMETRO CIRCULAR
    # ==========================

    clock = ft.Container(
        alignment=ft.Alignment.CENTER,

        content=ft.Stack(
            width=180,
            height=180,

            alignment=ft.Alignment.CENTER,

            controls=[

                ft.Container(
                    width=180,
                    height=180,
                    bgcolor=WHITE,
                    border_radius=100,
                    opacity=0.78,
                ),

                progress,

                ft.Column(
                    spacing=4,

                    alignment=ft.MainAxisAlignment.CENTER,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[
                        clock_icon,
                        timer_text,
                        phase_text,
                    ],
                ),
            ],
        ),
    )

    # ==========================
    # BOTÕES DO CRONÔMETRO
    # ==========================

    start_button, start_label, start_icon = make_button(
        "Iniciar ciclo",
        ft.Icons.PLAY_ARROW_ROUNDED,
        toggle_timer,
    )

    finish_button, finish_label, finish_icon = make_button(
        "Encerrar ciclo",
        ft.Icons.STOP_ROUNDED,
        stop_timer,
        primary=False,
    )

    skip_button, skip_label, skip_icon = make_button(
        "Pular descanso",
        ft.Icons.SKIP_NEXT_ROUNDED,
        skip_break,
        primary=False,
    )

    # ==========================
    # CARTÃO PRINCIPAL
    # ==========================

    focus_card = ft.Container(
        bgcolor=LAVENDER,
        border_radius=30,

        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,

        content=ft.Column(
            spacing=0,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                scene,

                ft.Container(
                    padding=12,

                    content=ft.Column(
                        spacing=8,

                        horizontal_alignment=(
                            ft.CrossAxisAlignment.STRETCH
                        ),

                        controls=[

                            luna_message,
                            clock,
                            cycle_dots,
                            cycle_text,
                            status_text,
                            start_button,
                            skip_button,
                            finish_button,
                        ],
                    ),
                ),
            ],
        ),
    )

    refresh_subjects()

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    view = ft.Column(
        expand=True,
        spacing=12,
        scroll=ft.ScrollMode.AUTO,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            ft.Row(
                spacing=8,

                controls=[

                    ft.Column(
                        expand=True,
                        spacing=3,

                        controls=[
                            heading,
                            subtitle,
                        ],
                    ),

                    ft.Icon(
                        ft.Icons.AUTO_AWESOME,
                        size=28,
                        color="#C9A665",
                    ),
                ],
            ),

            mode_selector,

            subject_selector,

            focus_card,

            settings_card,

            ft.Container(height=8),
        ],
    )

    return view, refresh_subjects
