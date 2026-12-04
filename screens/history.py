
import sqlite3
import flet as ft

from datetime import date, datetime, timedelta

from styles import colors

from services.subjects import list_subjects

from services.statistics import duration_label

from services.history import (
    get_history_sessions,
    save_history_session,
    delete_history_session,
    session_end,
)


def history_view(page: ft.Page):

    editing_id = None

    subjects = list_subjects()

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
            border_radius=14,
            padding=12,
            alignment=ft.Alignment.CENTER,
            on_click=action,

            content=ft.Text(
                label,
                weight=ft.FontWeight.BOLD,
                color=(
                    colors.WHITE
                    if primary
                    else colors.PRIMARY
                ),
                text_align=ft.TextAlign.CENTER,
            ),
        )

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

    def handler_for(action, item):

        async def handler(e):
            await action(item)

        return handler

    # ==========================
    # ELEMENTOS DINÂMICOS
    # ==========================

    total_text = ft.Text(
        "0s",
        size=36,
        weight=ft.FontWeight.BOLD,
        color=colors.TEXT_PRIMARY,
    )

    count_text = ft.Text(
        "0 sessões registradas",
        size=14,
        color=colors.TEXT_SECONDARY,
    )

    message = ft.Text(
        "",
        size=13,
        color=colors.PRIMARY,
        visible=False,
    )

    cards = ft.Column(
        spacing=12,
        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    editor = ft.Column(
        visible=False,
        spacing=12,
        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    def show_message(text, error=False):

        message.value = text
        message.visible = bool(text)

        message.color = (
            "#AD6262"
            if error
            else colors.PRIMARY
        )

    # ==========================
    # FILTROS
    # ==========================

    async def select_filter(e):

        e.control.value = e.control.value

        exact_date.visible = (
            period_filter.value == "specific"
        )

        page.update()

    subject_filter = ft.Dropdown(
        label="Matéria",
        value="all",
        border_radius=14,
        on_select=select_filter,

        options=[
            ft.DropdownOption(
                key="all",
                text="Todas as matérias",
            ),

            *[
                ft.DropdownOption(
                    key=item["id"],
                    text=item["name"],
                )

                for item in subjects
            ],
        ],
    )

    period_filter = ft.Dropdown(
        label="Período",
        value="all",
        border_radius=14,
        on_select=select_filter,

        options=[
            ft.DropdownOption(
                key="all",
                text="Todos os dias",
            ),

            ft.DropdownOption(
                key="today",
                text="Hoje",
            ),

            ft.DropdownOption(
                key="week",
                text="Últimos 7 dias",
            ),

            ft.DropdownOption(
                key="month",
                text="Últimos 30 dias",
            ),

            ft.DropdownOption(
                key="specific",
                text="Data específica",
            ),
        ],
    )

    exact_date = ft.TextField(
        label="Data do filtro",
        hint_text="DD/MM/AAAA",
        value=date.today().strftime("%d/%m/%Y"),
        border_radius=14,
        visible=False,
    )

    # ==========================
    # APLICAR FILTROS
    # ==========================

    async def apply_filters(e):

        try:

            render_sessions()

            show_message("")

        except ValueError as error:

            show_message(str(error), error=True)

        page.update()

    async def clear_filters(e):

        subject_filter.value = "all"

        period_filter.value = "all"

        exact_date.visible = False

        render_sessions()

        show_message("")

        page.update()

    filter_area = card([

        ft.Text(
            "Filtrar sessões",
            size=16,
            weight=ft.FontWeight.BOLD,
        ),

        subject_filter,

        period_filter,

        exact_date,

        button(
            "Aplicar filtros",
            apply_filters,
        ),

        button(
            "Limpar filtros",
            clear_filters,
            primary=False,
        ),
    ])

    # ==========================
    # FECHAR FORMULÁRIO
    # ==========================

    def close_editor():

        editor.visible = False

        editor.controls = []

        body.visible = True

    async def cancel_editor(e):

        close_editor()

        show_message("")

        page.update()

    # ==========================
    # CRIAR OU EDITAR SESSÃO
    # ==========================

    async def open_form(session=None):

        nonlocal editing_id

        editing_id = (
            session["id"]
            if session
            else None
        )

        available_subjects = list_subjects()

        # Selecionar matéria da sessão

        initial_subject = next(
            (
                item["id"]
                for item in available_subjects

                if session
                and item["name"] == session["subject"]
            ),
            None,
        )

        if initial_subject is None and not session:

            initial_subject = next(
                (
                    item["id"]
                    for item in available_subjects
                    if item["active"]
                ),
                None,
            )

        async def select_subject(e):

            subject_field.value = e.control.value

            page.update()

        subject_field = ft.Dropdown(
            label="Matéria",
            value=initial_subject,
            border_radius=14,
            on_select=select_subject,

            options=[

                ft.DropdownOption(
                    key=item["id"],

                    text=(
                        item["name"]

                        if item["active"]

                        else item["name"] + " (arquivada)"
                    ),
                )

                for item in available_subjects
            ],
        )

        # Duração atual

        duration = (
            session["duration"]
            if session
            else 0
        )

        hours, remainder = divmod(
            duration, 3600
        )

        minutes, seconds = divmod(
            remainder, 60
        )

        hours_field = ft.TextField(
            label="Horas",
            value=str(hours),
            expand=True,
            border_radius=12,
            max_length=2,
        )

        minutes_field = ft.TextField(
            label="Min.",
            value=str(minutes),
            expand=True,
            border_radius=12,
            max_length=2,
        )

        seconds_field = ft.TextField(
            label="Seg.",
            value=str(seconds),
            expand=True,
            border_radius=12,
            max_length=2,
        )

        # Data e horário

        end = (
            session_end(session)
            if session
            else datetime.now().astimezone()
        )

        date_field = ft.TextField(
            label="Data do estudo",
            hint_text="DD/MM/AAAA",
            border_radius=14,

            value=(
                date.fromisoformat(
                    session["study_date"]
                ).strftime("%d/%m/%Y")

                if session

                else end.strftime("%d/%m/%Y")
            ),
        )

        time_field = ft.TextField(
            label="Horário de encerramento",
            hint_text="HH:MM",
            value=end.strftime("%H:%M"),
            border_radius=14,
        )

        # ==========================
        # SALVAR FORMULÁRIO
        # ==========================

        async def save_form(e):

            try:

                try:

                    h = int(hours_field.value or 0)
                    m = int(minutes_field.value or 0)
                    s = int(seconds_field.value or 0)

                except ValueError:

                    raise ValueError(
                        "Informe apenas números "
                        "nos campos de duração."
                    ) from None

                if not (
                    0 <= h <= 24
                    and 0 <= m <= 59
                    and 0 <= s <= 59
                ):

                    raise ValueError(
                        "Confira as horas, "
                        "os minutos e os segundos."
                    )

                total_seconds = (
                    h * 3600 + m * 60 + s
                )

                save_history_session(
                    subject_id=subject_field.value,
                    duration=total_seconds,
                    date_text=date_field.value or "",
                    time_text=time_field.value or "",
                    session_id=editing_id,
                )

                close_editor()

                # Remover filtros após salvar

                subject_filter.value = "all"
                period_filter.value = "all"
                exact_date.visible = False

                render_sessions()

                show_message(

                    "Sessão atualizada! ♡"

                    if editing_id

                    else "Estudo registrado! ♡"
                )

            except ValueError as error:

                show_message(
                    str(error),
                    error=True,
                )

            except sqlite3.Error:

                show_message(
                    "Não foi possível salvar a sessão.",
                    error=True,
                )

            page.update()

        # ==========================
        # EXIBIR FORMULÁRIO
        # ==========================

        editor.controls = [

            card([

                ft.Text(

                    "Editar sessão"

                    if session

                    else "Registrar estudo",

                    size=22,
                    weight=ft.FontWeight.BOLD,
                    color=colors.TEXT_PRIMARY,
                ),

                ft.Text(
                    "Todo aprendizado importa. ♡",
                    size=14,
                    color=colors.TEXT_SECONDARY,
                ),

                subject_field,

                ft.Text(
                    "Duração do estudo",
                    weight=ft.FontWeight.BOLD,
                ),

                ft.Row(
                    spacing=8,

                    controls=[
                        hours_field,
                        minutes_field,
                        seconds_field,
                    ],
                ),

                date_field,

                time_field,

                button(
                    "Salvar sessão",
                    save_form,
                ),

                button(
                    "Cancelar",
                    cancel_editor,
                    primary=False,
                ),
            ]),
        ]

        body.visible = False

        editor.visible = True

        show_message("")

        page.update()

    async def add_session(e):

        await open_form()

    async def edit_session(session):

        await open_form(session)

    # ==========================
    # CONFIRMAR EXCLUSÃO
    # ==========================

    async def confirm_delete(session):

        async def delete(e):

            try:

                delete_history_session(
                    session["id"]
                )

                close_editor()

                render_sessions()

                show_message(
                    "Sessão excluída."
                )

            except (sqlite3.Error, ValueError):

                show_message(
                    "Não foi possível excluir a sessão.",
                    error=True,
                )

            page.update()

        editor.controls = [

            card([

                ft.Icon(
                    ft.Icons.DELETE_OUTLINE,
                    color="#AD6262",
                    size=40,
                ),

                ft.Text(
                    "Excluir sessão?",
                    size=22,
                    weight=ft.FontWeight.BOLD,
                ),

                ft.Text(
                    f'{session["subject"]} — '
                    f'{duration_label(session["duration"])}',
                    color=colors.PRIMARY,
                ),

                ft.Text(
                    "Este registro será removido "
                    "do histórico e das estatísticas. "
                    "Essa ação não pode ser desfeita.",
                    size=14,
                    color=colors.TEXT_SECONDARY,
                ),

                ft.Container(
                    bgcolor="#AD6262",
                    border_radius=14,
                    padding=14,
                    alignment=ft.Alignment.CENTER,
                    on_click=delete,

                    content=ft.Text(
                        "Confirmar exclusão",
                        color=colors.WHITE,
                        weight=ft.FontWeight.BOLD,
                    ),
                ),

                button(
                    "Cancelar",
                    cancel_editor,
                    primary=False,
                ),
            ]),
        ]

        show_message("")

        body.visible = False

        editor.visible = True

        page.update()

    # ==========================
    # LISTAR SESSÕES
    # ==========================

    def render_sessions():

        sessions = get_history_sessions()

        today = date.today()

        selected_period = period_filter.value

        subject_names = {
            item["id"]: item["name"]
            for item in list_subjects()
        }

        subject_colors = {
            item["name"]: item["color"]
            for item in list_subjects()
        }

        if selected_period == "specific":

            try:

                chosen_date = datetime.strptime(
                    exact_date.value or "",
                    "%d/%m/%Y",
                ).date()

            except ValueError:

                raise ValueError(
                    "Informe uma data válida no filtro."
                ) from None

        filtered = []

        for session in sessions:

            study_day = date.fromisoformat(
                session["study_date"]
            )

            # Filtro por matéria

            if subject_filter.value != "all":

                selected_name = subject_names.get(
                    subject_filter.value
                )

                if session["subject"] != selected_name:
                    continue

            # Filtro por período

            if selected_period == "today":

                if study_day != today:
                    continue

            elif selected_period == "week":

                if not (
                    today - timedelta(days=6)
                    <= study_day <= today
                ):
                    continue

            elif selected_period == "month":

                if not (
                    today - timedelta(days=29)
                    <= study_day <= today
                ):
                    continue

            elif selected_period == "specific":

                if study_day != chosen_date:
                    continue

            filtered.append(session)

        # Atualizar resumo

        total = sum(
            item["duration"]
            for item in filtered
        )

        total_text.value = duration_label(total)

        count_text.value = (
            f"{len(filtered)} "
            f"{'sessão registrada' if len(filtered) == 1 else 'sessões registradas'}"
        )

        result = []

        # Criar cartões

        for session in filtered:

            formatted_date = date.fromisoformat(
                session["study_date"]
            ).strftime("%d/%m/%Y")

            end_time = session_end(
                session
            ).strftime("%H:%M")

            mode_label = (
                "Cronômetro"

                if session["mode"] == "Livre"

                else session["mode"]
            )

            subject_color = subject_colors.get(
                session["subject"],
                colors.SECONDARY,
            )

            result.append(

                card([

                    ft.Row(
                        spacing=10,

                        controls=[

                            ft.Container(
                                bgcolor=subject_color,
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
                                        f"{end_time}",
                                        size=11,
                                        color=colors.TEXT_SECONDARY,
                                    ),

                                    ft.Text(
                                        mode_label,
                                        size=12,
                                        color=colors.PRIMARY,
                                    ),
                                ],
                            ),

                            ft.Text(
                                duration_label(
                                    session["duration"]
                                ),
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                color=colors.PRIMARY,
                            ),
                        ],
                    ),

                    ft.Divider(
                        height=1,
                        color=colors.SECONDARY,
                    ),

                    ft.Row(
                        alignment=(
                            ft.MainAxisAlignment.CENTER
                        ),

                        controls=[

                            ft.IconButton(
                                icon=ft.Icons.EDIT,
                                icon_color=colors.PRIMARY,
                                tooltip="Editar sessão",

                                on_click=handler_for(
                                    edit_session,
                                    session,
                                ),
                            ),

                            ft.Text(
                                "Editar",
                                size=12,
                                color=colors.PRIMARY,
                            ),

                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color="#AD6262",
                                tooltip="Excluir sessão",

                                on_click=handler_for(
                                    confirm_delete,
                                    session,
                                ),
                            ),

                            ft.Text(
                                "Excluir",
                                size=12,
                                color="#AD6262",
                            ),
                        ],
                    ),
                ])
            )

        # Histórico vazio

        if not filtered:

            result.append(

                ft.Container(
                    bgcolor=colors.SECONDARY,
                    border_radius=24,
                    padding=20,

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

                            ft.Text(
                                "Nenhuma sessão encontrada",
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=colors.PRIMARY,
                                text_align=ft.TextAlign.CENTER,
                            ),

                            ft.Text(
                                "Registre um estudo ou "
                                "altere os filtros. ♡",
                                size=14,
                                color=colors.TEXT_SECONDARY,
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                    ),
                )
            )

        cards.controls = result

    # ==========================
    # RESUMO
    # ==========================

    summary = ft.Container(
        bgcolor=colors.SECONDARY,
        border_radius=24,
        padding=20,

        content=ft.Column(
            spacing=8,

            controls=[

                ft.Text(
                    "Tempo estudado no período",
                    size=14,
                    color=colors.PRIMARY,
                ),

                total_text,

                count_text,
            ],
        ),
    )

    # ==========================
    # CONTEÚDO PRINCIPAL
    # ==========================

    body = ft.Column(
        spacing=16,
        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            summary,

            button(
                "+ Registrar estudo",
                add_session,
            ),

            filter_area,

            ft.Text(
                "Sessões recentes",
                size=18,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),

            cards,
        ],
    )

    render_sessions()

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

            message,

            editor,

            body,
        ],
    )
