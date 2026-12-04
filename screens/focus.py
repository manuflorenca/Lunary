
import asyncio
import sqlite3
import flet as ft

from styles import colors

from services.timer import StudyTimer
from services.database import save_session

from services.subjects import (
    list_subjects,
    get_subject_name,
)


def focus_view(page: ft.Page, on_saved=None):

    timer = StudyTimer()

    mode = "Pomodoro"
    minutes = 25
    session_started = False
    task_id = 0
    subject_id = None

    # ==========================
    # ELEMENTOS DA INTERFACE
    # ==========================

    timer_text = ft.Text(
        "25:00",
        size=44,
        weight=ft.FontWeight.BOLD,
        color=colors.TEXT_PRIMARY,
    )

    status_text = ft.Text(
        "Pronta para começar?",
        size=14,
        color=colors.TEXT_SECONDARY,
        text_align=ft.TextAlign.CENTER,
    )

    luna_message = ft.Text(
        "Vamos focar juntinhos? ♡",
        size=14,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    minutes_text = ft.Text(
        "25 minutos",
        size=16,
        weight=ft.FontWeight.BOLD,
    )

    progress = ft.ProgressRing(
        width=210,
        height=210,
        stroke_width=7,
        value=0,
        color=colors.PRIMARY,
        bgcolor=colors.SECONDARY,
    )

    # Identificar a matéria selecionada
    async def on_subject_select(e):

        subject.value = e.control.value

        if subject.value:
            name = get_subject_name(subject.value)

            status_text.value = f"Matéria: {name}"

            print(f"Matéria selecionada: {name}")

        page.update()

    # Seletor de matérias
    subject = ft.Dropdown(
        label="O que vamos estudar?",
        options=[],
        border_radius=16,
        border_color=colors.SECONDARY,
        bgcolor=colors.WHITE,
        on_select=on_subject_select,
    )

    # ==========================
    # ATUALIZAR CRONÔMETRO
    # ==========================

    def refresh_timer():

        elapsed = timer.elapsed()

        if mode == "Pomodoro":

            timer_text.value = timer.format_time(
                max(0, minutes * 60 - elapsed)
            )

            progress.value = min(
                elapsed / (minutes * 60), 1
            )

        else:

            timer_text.value = timer.format_time(
                elapsed
            )

            progress.value = 0

    # ==========================
    # ATUALIZAR MATÉRIAS
    # ==========================

    def refresh_subjects():

        # Preservar a matéria da sessão atual

        if session_started:
            return

        items = list_subjects(active_only=True)

        ids = [
            item["id"] for item in items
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
                default or (ids[0] if ids else None)
            )

        start_button.disabled = not bool(ids)

        start_button.bgcolor = (
            colors.PRIMARY

            if ids

            else colors.SECONDARY
        )

        if not ids:

            status_text.value = (
                "Nenhuma matéria ativa"
            )

            luna_message.value = (
                "Crie ou restaure uma matéria em Perfil. ♡"
            )

        elif status_text.value == "Nenhuma matéria ativa":

            status_text.value = (
                "Pronta para começar?"
            )

            luna_message.value = (
                "Vamos focar juntinhos? ♡"
            )

    # ==========================
    # ALTERAR MODO
    # ==========================

    async def change_mode(new_mode):

        nonlocal mode

        if session_started:
            return

        mode = new_mode

        timer.reset()

        duration_controls.visible = (
            mode == "Pomodoro"
        )

        pomodoro_button.bgcolor = (
            colors.PRIMARY
            if mode == "Pomodoro"
            else colors.SECONDARY
        )

        free_button.bgcolor = (
            colors.PRIMARY
            if mode == "Livre"
            else colors.SECONDARY
        )

        pomodoro_label.color = (
            colors.WHITE
            if mode == "Pomodoro"
            else colors.PRIMARY
        )

        free_label.color = (
            colors.WHITE
            if mode == "Livre"
            else colors.PRIMARY
        )

        refresh_timer()

        page.update()

    # ==========================
    # ALTERAR DURAÇÃO
    # ==========================

    async def change_duration(value):

        nonlocal minutes

        if session_started:
            return

        minutes = max(1, min(180, value))

        minutes_text.value = (
            f"{minutes} minutos"
        )

        refresh_timer()

        page.update()

    # ==========================
    # ENCERRAR E SALVAR
    # ==========================

    async def finish_session(completed=False):

        nonlocal session_started
        nonlocal task_id
        nonlocal subject_id

        if not session_started:
            return

        timer.pause()

        task_id += 1

        elapsed = timer.elapsed()

        if mode == "Pomodoro":

            elapsed = min(
                elapsed, minutes * 60
            )

            completed = (
                completed or elapsed >= minutes * 60
            )

        saved = False

        if elapsed > 0:

            try:

                # Buscar o nome atualizado da matéria

                name = get_subject_name(subject_id)

                save_session(
                    subject=name,
                    duration=elapsed,
                    mode=mode,
                    completed=completed,
                )

                saved = True

            except (sqlite3.Error, ValueError) as error:

                print(
                    f"Erro ao salvar sessão: {error}"
                )

                status_text.value = (
                    "Não foi possível salvar."
                )

                luna_message.value = (
                    "Tente encerrar a sessão novamente."
                )

                start_label.value = "Continuar"

                page.update()

                return

        status_text.value = (
            "Sessão salva!"

            if saved

            else "Sessão encerrada."
        )

        luna_message.value = (

            f"Parabéns! Você estudou "
            f"{timer.format_time(elapsed)} ♡"

            if saved

            else "Vamos tentar novamente?"
        )

        session_started = False

        subject_id = None

        timer.reset()

        start_label.value = "Iniciar sessão"

        finish_button.visible = False

        subject.disabled = False

        duration_controls.disabled = False

        free_button.disabled = False

        pomodoro_button.disabled = False

        refresh_subjects()

        refresh_timer()

        if saved and on_saved is not None:

            on_saved()

        page.update()

    # ==========================
    # LOOP DO CRONÔMETRO
    # ==========================

    async def update_timer(current_task):

        while (
            timer.running
            and current_task == task_id
        ):

            refresh_timer()

            if (
                mode == "Pomodoro"
                and timer.elapsed() >= minutes * 60
            ):

                await finish_session(
                    completed=True
                )

                return

            page.update()

            await asyncio.sleep(0.2)

    # ==========================
    # INICIAR E PAUSAR
    # ==========================

    async def toggle_timer(e):

        nonlocal session_started
        nonlocal task_id
        nonlocal subject_id

        if timer.running:

            timer.pause()

            task_id += 1

            start_label.value = "Continuar"

            status_text.value = "Sessão pausada"

            luna_message.value = (
                "Faça uma pequena pausa. ♡"
            )

        else:

            if not session_started:

                if not subject.value:
                    return

                subject_id = subject.value

            session_started = True

            timer.start()

            task_id += 1

            start_label.value = "Pausar"

            status_text.value = (
                "Sessão em andamento"
            )

            luna_message.value = (
                "A Luna está estudando com você!"
            )

            finish_button.visible = True

            subject.disabled = True

            duration_controls.disabled = True

            free_button.disabled = True

            pomodoro_button.disabled = True

            page.run_task(
                update_timer, task_id
            )

        refresh_timer()

        page.update()

    # ==========================
    # EVENTOS DOS BOTÕES
    # ==========================

    async def stop_timer(e):

        await finish_session()

    async def free_click(e):

        await change_mode("Livre")

    async def pomodoro_click(e):

        await change_mode("Pomodoro")

    async def minus(e):

        await change_duration(minutes - 5)

    async def plus(e):

        await change_duration(minutes + 5)

    def preset_handler(value):

        async def handler(e):

            await change_duration(value)

        return handler

    # ==========================
    # MODOS DE ESTUDO
    # ==========================

    free_label = ft.Text(
        "Cronômetro",
        color=colors.PRIMARY,
        weight=ft.FontWeight.BOLD,
    )

    pomodoro_label = ft.Text(
        "Pomodoro",
        color=colors.WHITE,
        weight=ft.FontWeight.BOLD,
    )

    free_button = ft.Container(
        expand=True,
        padding=12,
        border_radius=16,
        bgcolor=colors.SECONDARY,
        alignment=ft.Alignment.CENTER,
        content=free_label,
        on_click=free_click,
    )

    pomodoro_button = ft.Container(
        expand=True,
        padding=12,
        border_radius=16,
        bgcolor=colors.PRIMARY,
        alignment=ft.Alignment.CENTER,
        content=pomodoro_label,
        on_click=pomodoro_click,
    )

    # ==========================
    # CONFIGURAÇÃO DO TEMPO
    # ==========================

    duration_controls = ft.Column(
        horizontal_alignment=(
            ft.CrossAxisAlignment.CENTER
        ),
        spacing=8,

        controls=[

            ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,

                controls=[

                    ft.IconButton(
                        icon=ft.Icons.REMOVE,
                        icon_color=colors.PRIMARY,
                        on_click=minus,
                    ),

                    minutes_text,

                    ft.IconButton(
                        icon=ft.Icons.ADD,
                        icon_color=colors.PRIMARY,
                        on_click=plus,
                    ),
                ],
            ),

            ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,

                controls=[

                    ft.Container(
                        padding=8,
                        border_radius=12,
                        bgcolor=colors.SECONDARY,

                        content=ft.Text(
                            f"{v} min",
                            color=colors.PRIMARY,
                            size=12,
                        ),

                        on_click=preset_handler(v),
                    )

                    for v in [15, 25, 45, 60]
                ],
            ),
        ],
    )

    # ==========================
    # BOTÕES DA SESSÃO
    # ==========================

    start_label = ft.Text(
        "Iniciar sessão",
        color=colors.WHITE,
        size=16,
        weight=ft.FontWeight.BOLD,
    )

    start_button = ft.Container(
        bgcolor=colors.PRIMARY,
        border_radius=16,
        padding=16,
        alignment=ft.Alignment.CENTER,
        content=start_label,
        on_click=toggle_timer,
    )

    finish_button = ft.Container(
        visible=False,
        bgcolor=colors.SECONDARY,
        border_radius=16,
        padding=14,
        alignment=ft.Alignment.CENTER,
        on_click=stop_timer,

        content=ft.Text(
            "Encerrar sessão",
            color=colors.PRIMARY,
            weight=ft.FontWeight.BOLD,
        ),
    )

    refresh_subjects()

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    view = ft.Column(
        expand=True,
        spacing=16,
        scroll=ft.ScrollMode.AUTO,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            ft.Text(
                "Hora de focar",
                size=28,
                color=colors.TEXT_PRIMARY,
                weight=ft.FontWeight.BOLD,
            ),

            ft.Text(
                "Um pequeno passo de cada vez.",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            ft.Row(
                controls=[
                    free_button,
                    pomodoro_button,
                ],
            ),

            # Cartão da Luna

            ft.Container(
                bgcolor=colors.SECONDARY,
                border_radius=24,
                padding=12,

                content=ft.Column(
                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Image(
                            src="luna/luna_default.png",
                            width=100,
                            height=100,
                        ),

                        luna_message,
                    ],
                ),
            ),

            # Cronômetro circular

            ft.Container(
                alignment=ft.Alignment.CENTER,
                padding=8,

                content=ft.Stack(
                    width=230,
                    height=230,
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

                            controls=[

                                ft.Icon(
                                    ft.Icons.DARK_MODE_ROUNDED,
                                    color=colors.PRIMARY,
                                    size=24,
                                ),

                                timer_text,

                                status_text,
                            ],
                        ),
                    ],
                ),
            ),

            duration_controls,

            subject,

            start_button,

            finish_button,
        ],
    )

    return view, refresh_subjects
