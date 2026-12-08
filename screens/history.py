# LUNARY_MOBILE_V1

# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import sqlite3
import flet as ft
from services.clock_input import format_clock_field

from datetime import date, datetime, timedelta
from itertools import groupby

from services.subjects import list_subjects
from services.statistics import duration_label
from services.celebrations import snapshot, celebrate_new

from services.history import (
    get_history_page,
    save_history_session,
    delete_history_session,
    session_end,
)


# ==========================
# IDENTIDADE VISUAL
# ==========================

PURPLE = "#756587"
DEEP_PURPLE = "#59466D"
LAVENDER = "#E8DEEF"

GREEN = "#E3EBDC"
GREEN_TEXT = "#526E50"

PINK = "#F4E0E3"
PINK_TEXT = "#965F60"

CREAM_GOLD = "#FFF5DE"
GOLD_TEXT = "#826339"

MUTED = "#81728C"
WHITE = "#FFFDF9"
BACKGROUND = "#F7F4EE"

ERROR = "#AD6262"

TITLE_FONT = "Fredoka"
HISTORY_PAGE_SIZE = 20


# ==========================
# TIPOGRAFIA
# ==========================

# LUNARY_DARKMODE_TELAS_V1
from styles.appearance import get_palette as _get_lunary_palette

_theme_dark = False
_theme_palette = _get_lunary_palette(False)
_light_colors = {'PURPLE': '#756587', 'DEEP_PURPLE': '#59466D', 'LAVENDER': '#E8DEEF', 'GREEN': '#E3EBDC', 'GREEN_TEXT': '#526E50', 'PINK': '#F4E0E3', 'PINK_TEXT': '#965F60', 'CREAM_GOLD': '#FFF5DE', 'GOLD_TEXT': '#826339', 'MUTED': '#81728C', 'WHITE': '#FFFDF9', 'BACKGROUND': '#F7F4EE', 'ERROR': '#AD6262'}
_palette_fields = {'PURPLE': 'accent', 'DEEP_PURPLE': 'text', 'LAVENDER': 'lavender', 'GREEN': 'green', 'GREEN_TEXT': 'green_text', 'PINK': 'pink', 'PINK_TEXT': 'pink_text', 'CREAM_GOLD': 'gold_surface', 'GOLD_TEXT': 'gold_text', 'MUTED': 'muted', 'WHITE': 'surface', 'BACKGROUND': 'background', 'ERROR': 'pink_text'}


def _set_screen_palette(page):
    global _theme_dark, _theme_palette
    _theme_dark = page.theme_mode == ft.ThemeMode.DARK
    _theme_palette = _get_lunary_palette(_theme_dark)
    for name, field in _palette_fields.items():
        globals()[name] = (getattr(_theme_palette, field) if _theme_dark else _light_colors[name])


def _shade(light, dark):
    return dark if _theme_dark else light


def _button_ink():
    return _theme_palette.button_text if _theme_dark else _light_colors['WHITE']


def _subject_ink(background):
    # Ícone legível sobre a cor escolhida pelo usuário, sem recolorir a matéria.
    if not _theme_dark:
        return DEEP_PURPLE
    try:
        rgb = [int(background[i:i+2], 16)/255 for i in (1, 3, 5)]
        linear = [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in rgb]
        luminance = sum(x*w for x,w in zip(linear, (.2126,.7152,.0722)))
        return '#211E2C' if luminance > .22 else '#F0E5F6'
    except (ValueError, TypeError, IndexError):
        return _theme_palette.text


def cozy_title(text, size=20, color=None):

    if color is None:
        color = PURPLE
    return ft.Text(
        tr(text),
        font_family=TITLE_FONT,
        size=size,
        weight=ft.FontWeight.BOLD,
        color=color,
    )


def small_text(text, size=12, color=None):

    if color is None:
        color = MUTED
    return ft.Text(
        tr(text),
        size=size,
        color=color,
    )


# ==========================
# COMPONENTES REUTILIZÁVEIS
# ==========================

def cozy_card(controls, background=None, padding=15):

    if background is None:
        background = WHITE
    return ft.Container(
        bgcolor=background,
        border_radius=26,
        padding=padding,

        content=ft.Column(
            spacing=12,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=controls,
        ),
    )


def icon_box(icon, background=None, color=None, size=44):

    if background is None:
        background = LAVENDER
    if color is None:
        color = PURPLE
    return ft.Container(
        width=size,
        height=size,
        bgcolor=background,
        border_radius=16,

        alignment=ft.Alignment.CENTER,

        content=ft.Icon(
            icon,
            size=22,
            color=color,
        ),
    )


def cozy_button(
    label,
    icon,
    action,
    primary=True,
    background=None,
    foreground=None,
):

    background = background or (
        PURPLE if primary else LAVENDER
    )

    foreground = foreground or (
        _button_ink() if primary else PURPLE
    )

    return ft.Container(
        bgcolor=background,
        border_radius=22,
        padding=13,

        alignment=ft.Alignment.CENTER,

        on_click=action,

        content=ft.Row(
            spacing=8,

            alignment=ft.MainAxisAlignment.CENTER,

            controls=[

                ft.Icon(
                    icon,
                    size=20,
                    color=foreground,
                ),

                cozy_title(
                    label,
                    size=16,
                    color=foreground,
                ),
            ],
        ),
    )


# ==========================
# CAMPOS DE FORMULÁRIO
# ==========================

def input_border():

    return ft.OutlineInputBorder(
        border_radius=16,

        side=ft.BorderSide(
            width=1,
            color=_shade('#DFD5E8', '#60536E'),
        ),
    )


def cozy_input(label, value="", **kwargs):

    return ft.TextField(
        label=tr(label),
        value=value,
        color=DEEP_PURPLE,
        filled=True,
        fill_color=_shade('#F8F4FA', '#352D44'),
        border=input_border(),
        **kwargs,
    )


# ==========================
# SELETOR PERSONALIZADO
# ==========================

class CozyPicker:
    def __init__(self, page, label, options, value=None, on_select=None):
        self.page = page
        self.label = label
        self.options = options
        self.on_select = on_select
        self._value = value
        self.is_subject = label == "Matéria"
        self.icon = (
            ft.Icons.BOOK_OUTLINED if self.is_subject
            else ft.Icons.CALENDAR_TODAY
        )
        self.display = ft.Text(
            tr(""), font_family=TITLE_FONT, size=17,
            weight=ft.FontWeight.BOLD, color=DEEP_PURPLE,
        )
        self.control = ft.Container(
            bgcolor=_shade('#F3EDF6', '#352D44'), border_radius=22, padding=12,
            on_click=self.open_picker,
            content=ft.Row(
                spacing=10,
                controls=[
                    icon_box(self.icon, background=_shade('#E5D9EE', '#403452'), size=42),
                    ft.Column(
                        expand=True, spacing=3,
                        controls=[small_text(label, size=11), self.display],
                    ),
                    ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED,
                            color=PURPLE, size=23),
                ],
            ),
        )
        self.refresh_display()

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, new_value):
        self._value = new_value
        self.refresh_display()

    def refresh_display(self):
        selected = next(
            (option for option in self.options if option.key == self._value),
            None,
        )
        self.display.value = (
            (selected.text or selected.key) if selected is not None
            else "Selecionar"
        )

    async def open_picker(self, e):
        # A página é recebida explicitamente ao criar o seletor.
        page = self.page
        subject_colors = {}
        if self.is_subject:
            subject_colors = {
                item["id"]: item.get("color") or LAVENDER
                for item in list_subjects(active_only=False)
            }

        def choose_option(option):
            async def handler(e):
                self.value = option.key
                page.pop_dialog()
                if self.on_select is not None:
                    await self.on_select(e)
                page.update()
            return handler

        rows = []
        for option in self.options:
            selected = option.key == self.value
            rows.append(
                ft.Container(
                    bgcolor=LAVENDER if selected else WHITE,
                    border_radius=18, padding=10,
                    on_click=choose_option(option),
                    content=ft.Row(
                        spacing=10,
                        controls=[
                            icon_box(
                                self.icon,
                                background=subject_colors.get(option.key, LAVENDER),
                                color=_subject_ink(subject_colors.get(option.key, LAVENDER)), size=37,
                            ),
                            ft.Text(
                                option.text or option.key,
                                size=14, color=DEEP_PURPLE, expand=True,
                                weight=(ft.FontWeight.BOLD if selected
                                        else ft.FontWeight.NORMAL),
                            ),
                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE_OUTLINE if selected
                                else ft.Icons.RADIO_BUTTON_UNCHECKED,
                                size=20, color=PURPLE,
                            ),
                        ],
                    ),
                )
            )

        if not rows:
            rows.append(small_text("Nenhuma opção disponível."))

        async def cancel(e):
            page.pop_dialog()
            page.update()

        dialog = ft.AlertDialog(
            modal=True, bgcolor=BACKGROUND,
            title=cozy_title(
                "Escolha uma matéria" if self.is_subject else "Escolha um período",
                size=23,
            ),
            content=ft.Container(
                width=280,
                content=ft.Column(
                    height=min(310, max(70, len(rows) * 65)),
                    spacing=7, scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=rows,
                ),
            ),
            actions=[ft.TextButton(tr("Cancelar"), on_click=cancel)],
        )
        page.show_dialog(dialog)


def cozy_dropdown(page, label, options, value=None, on_select=None):
    return CozyPicker(page, label, options, value, on_select)


# ==========================
# TELA DE HISTÓRICO
# ==========================

def history_view(page: ft.Page):

    # Registrar fonte Fredoka

    _set_screen_palette(page)
    fonts = dict(page.fonts or {})

    fonts[TITLE_FONT] = "fonts/Fredoka.ttf"

    page.fonts = fonts

    subjects = list_subjects(
        active_only=False
    )

    filters_open = False

    # Filtros efetivamente aplicados

    applied_subject = "all"
    applied_period = "all"
    applied_date = None
    pagination = {"index": 0}

    # ==========================
    # ELEMENTOS DINÂMICOS
    # ==========================

    total_text = cozy_title(
        "0s",
        size=38,
        color=DEEP_PURPLE,
    )

    count_text = small_text(
        "0 sessões registradas",
        size=13,
        color=PURPLE,
    )

    records_text = small_text(
        "0 registros",
        size=11,
    )

    filter_summary = small_text(
        "Todas as matérias · Todos os dias",
        size=11,
    )

    message = ft.Text(
        tr(""),
        size=13,
        color=PURPLE,
    )

    message_box = ft.Container(
        visible=False,
        bgcolor=GREEN,
        border_radius=17,
        padding=12,
        content=message,
    )

    cards = ft.Column(
        spacing=10,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    # Paginação substitui os controles, sem acumular páginas em memória.
    # Os totais continuam abrangendo todos os registros filtrados.
    async def move_page(delta):
        pagination["index"] = max(0, pagination["index"] + delta)
        render_sessions()
        page.update()

    async def previous_page(e):
        await move_page(-1)

    async def next_page(e):
        await move_page(1)

    def pagination_bar():
        previous = ft.TextButton(tr("Anterior"), on_click=previous_page)
        label = small_text("", size=12)
        following = ft.TextButton(tr("Próxima"), on_click=next_page)
        bar = ft.Row(visible=False, alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                     controls=[previous, label, following])
        return bar, previous, label, following

    pagers = (pagination_bar(), pagination_bar())

    editor = ft.Column(
        visible=False,
        spacing=12,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    # ==========================
    # MENSAGENS
    # ==========================

    def show_message(text, error=False):

        message.value = tr(text)

        message_box.visible = bool(text)

        message_box.bgcolor = (
            PINK if error else GREEN
        )

        message.color = (
            ERROR if error else GREEN_TEXT
        )

    # ==========================
    # FILTROS RECOLHÍVEIS
    # ==========================

    period_names = {
        "all": "Todos os dias",
        "today": "Hoje",
        "week": "Últimos 7 dias",
        "month": "Últimos 30 dias",
        "specific": "Data específica",
    }

    async def select_filter(e):

        exact_date.visible = (
            period_filter.value == "specific"
        )

        page.update()

    subject_filter = cozy_dropdown(
        page,
        label="Matéria",
        value="all",

        options=[

            ft.DropdownOption(
                key="all",
                text=tr("Todas as matérias"),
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

    period_filter = cozy_dropdown(
        page,
        label="Período",
        value="all",

        options=[

            ft.DropdownOption(
                key=key,
                text=tr(name),
            )

            for key, name in period_names.items()
        ],

        on_select=select_filter,
    )

    exact_date = cozy_input(
        "Data do filtro",
        value=date.today().strftime("%d/%m/%Y"),
        hint_text="DD/MM/AAAA",
        visible=False,
    )

    filter_arrow = ft.Icon(
        ft.Icons.EXPAND_MORE,
        color=PURPLE,
    )

    def set_filters_open(value):

        nonlocal filters_open

        filters_open = value

        filter_body.visible = value

        filter_arrow.name = (
            ft.Icons.EXPAND_LESS
            if value
            else ft.Icons.EXPAND_MORE
        )

    async def toggle_filters(e):

        set_filters_open(
            not filters_open
        )

        page.update()

    def update_filter_summary():

        subject_name = next(

            (
                item["name"]
                for item in subjects

                if item["id"] == applied_subject
            ),

            "Todas as matérias",
        )

        period_name = period_names[
            applied_period
        ]

        if (
            applied_period == "specific"
            and applied_date is not None
        ):

            period_name = applied_date.strftime(
                "%d/%m/%Y"
            )

        filter_summary.value = (
            f"{tr(subject_name) if applied_subject == 'all' else subject_name} · {tr(period_name)}"
        )

    def reset_filters():

        nonlocal applied_subject
        nonlocal applied_period
        nonlocal applied_date

        applied_subject = "all"
        applied_period = "all"
        applied_date = None
        pagination["index"] = 0

        subject_filter.value = "all"
        period_filter.value = "all"

        exact_date.value = date.today().strftime(
            "%d/%m/%Y"
        )

        exact_date.visible = False

        update_filter_summary()

    async def apply_filters(e):

        nonlocal applied_subject
        nonlocal applied_period
        nonlocal applied_date

        try:

            chosen_date = None

            if period_filter.value == "specific":

                try:

                    chosen_date = datetime.strptime(
                        exact_date.value or "",
                        "%d/%m/%Y",
                    ).date()

                except ValueError:

                    raise ValueError(
                        "Informe uma data válida "
                        "no formato DD/MM/AAAA."
                    ) from None

            applied_subject = subject_filter.value
            applied_period = period_filter.value
            applied_date = chosen_date
            pagination["index"] = 0

            render_sessions()

            update_filter_summary()

            set_filters_open(False)

            show_message("")

        except ValueError as error:

            show_message(
                str(error),
                error=True,
            )

        except sqlite3.Error:

            show_message(
                "Não foi possível carregar as sessões.",
                error=True,
            )

        page.update()

    async def clear_filters(e):

        reset_filters()

        render_sessions()

        show_message("")

        page.update()

    filter_body = ft.Column(
        visible=False,
        spacing=12,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            ft.Divider(
                color=LAVENDER,
                height=8,
            ),

            subject_filter.control,

            period_filter.control,

            exact_date,

            cozy_button(
                "Aplicar filtros",
                ft.Icons.CHECK,
                apply_filters,
            ),

            cozy_button(
                "Limpar filtros",
                ft.Icons.REFRESH,
                clear_filters,
                primary=False,
            ),
        ],
    )

    filter_area = cozy_card([

        ft.Container(
            on_click=toggle_filters,

            content=ft.Row(
                spacing=10,

                controls=[

                    icon_box(
                        ft.Icons.TUNE,
                        size=42,
                    ),

                    ft.Column(
                        expand=True,
                        spacing=4,

                        controls=[

                            cozy_title(
                                "Filtrar sessões",
                                size=18,
                            ),

                            filter_summary,
                        ],
                    ),

                    filter_arrow,
                ],
            ),
        ),

        filter_body,
    ])

    # ==========================
    # FORMULÁRIO DE REGISTRO
    # ==========================

    def close_editor():

        editor.visible = False
        editor.controls = []

        body.visible = True

    async def cancel_editor(e):

        close_editor()

        show_message("")

        page.update()

    async def open_form(session=None):

        editing_id = (
            session["id"]
            if session
            else None
        )

        available_subjects = list_subjects(
            active_only=False
        )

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

        # Matérias disponíveis

        subject_field = cozy_dropdown(
            page,
            label="Matéria",
            value=initial_subject,

            options=[

                ft.DropdownOption(
                    key=item["id"],

                    text=(
                        tr(item["name"]

                        if item["active"]

                        else item["name"] + " (arquivada)")
                    ),
                )

                for item in available_subjects
            ],
        )

        # Duração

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

        hours_field = cozy_input(
            "Horas",
            value=str(hours),
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        minutes_field = cozy_input(
            "Min.",
            value=str(minutes),
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        seconds_field = cozy_input(
            "Seg.",
            value=str(seconds),
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        # Data e horário

        end = (
            session_end(session)
            if session
            else datetime.now().astimezone()
        )

        date_field = cozy_input(
            "Data do estudo",

            value=(
                date.fromisoformat(
                    session["study_date"]
                ).strftime("%d/%m/%Y")

                if session

                else end.strftime("%d/%m/%Y")
            ),

            hint_text="DD/MM/AAAA",
        )

        time_field = cozy_input(
            "Horário de encerramento",
            value=end.strftime("%H:%M"),
            hint_text="HH:MM",
            max_length=5,
            on_change=format_clock_field,
        )

        # ==========================
        # SALVAR REGISTRO
        # ==========================

        async def save_form(e):

            e.control.disabled = True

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
                        "Confira as horas, minutos "
                        "e segundos."
                    )

                total_seconds = (
                    h * 3600 + m * 60 + s
                )

                before_achievement = snapshot()
                save_history_session(
                    subject_id=subject_field.value,
                    duration=total_seconds,

                    date_text=date_field.value or "",
                    time_text=time_field.value or "",

                    session_id=editing_id,
                )

            except ValueError as error:

                show_message(
                    str(error),
                    error=True,
                )

                e.control.disabled = False

                page.update()

                return

            except sqlite3.Error:

                show_message(
                    "Não foi possível salvar a sessão.",
                    error=True,
                )

                e.control.disabled = False

                page.update()

                return

            close_editor()

            reset_filters()

            set_filters_open(False)

            render_sessions()

            show_message(

                "Sessão atualizada com sucesso!"

                if editing_id

                else "Estudo registrado com sucesso!"
            )

            page.update()
            celebrate_new(page, before_achievement)

        # ==========================
        # INTERFACE DO FORMULÁRIO
        # ==========================

        editor.controls = [

            cozy_card([

                ft.Row(
                    spacing=12,

                    controls=[

                        icon_box(
                            ft.Icons.EDIT

                            if session

                            else ft.Icons.BOOK_OUTLINED,

                            size=48,
                        ),

                        ft.Column(
                            expand=True,
                            spacing=4,

                            controls=[

                                cozy_title(

                                    "Editar sessão"

                                    if session

                                    else "Registrar estudo",

                                    size=23,
                                ),

                                small_text(
                                    "Todo aprendizado importa."
                                ),
                            ],
                        ),
                    ],
                ),

                ft.Divider(
                    color=LAVENDER,
                    height=10,
                ),

                cozy_title(
                    "O que você estudou?",
                    size=17,
                ),

                subject_field.control,

                cozy_title(
                    "Duração do estudo",
                    size=17,
                ),

                ft.Row(
                    spacing=8,

                    controls=[
                        hours_field,
                        minutes_field,
                        seconds_field,
                    ],
                ),

                small_text(
                    "Registre de 1 segundo a 24 horas, respeitando o total da data.",
                    size=10,
                ),

                cozy_title(
                    "Quando você estudou?",
                    size=17,
                ),

                date_field,

                time_field,

                cozy_button(
                    "Salvar sessão",
                    ft.Icons.CHECK,
                    save_form,
                ),

                cozy_button(
                    "Cancelar",
                    ft.Icons.CLOSE,
                    cancel_editor,
                    primary=False,
                ),
            ]),

            cozy_card(

                [

                    ft.Row(
                        spacing=12,

                        controls=[

                            ft.Image(
                                src="luna/luna_idle.webp",
                                width=75,
                                height=75,
                                fit=ft.BoxFit.CONTAIN,

                                error_content=ft.Image(
                                    src="luna/luna_front.png",
                                    width=75,
                                    height=75,
                                ),
                            ),

                            ft.Column(
                                expand=True,
                                spacing=4,

                                controls=[

                                    cozy_title(
                                        "Cada minuto conta",
                                        size=17,
                                        color=GOLD_TEXT,
                                    ),

                                    small_text(
                                        "Seu progresso merece "
                                        "ser lembrado.",

                                        color=GOLD_TEXT,
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],

                background=CREAM_GOLD,
            ),
        ]

        body.visible = False

        editor.visible = True

        show_message("")

        page.update()

    async def add_session(e):

        await open_form()

    def edit_handler(session):

        async def handler(e):

            await open_form(session)

        return handler

    # ==========================
    # EXCLUIR SESSÃO
    # ==========================

    async def confirm_delete(session):

        async def delete(e):

            e.control.disabled = True

            try:

                delete_history_session(
                    session["id"]
                )

            except (sqlite3.Error, ValueError):

                e.control.disabled = False

                show_message(
                    "Não foi possível excluir a sessão.",
                    error=True,
                )

                page.update()

                return

            close_editor()

            render_sessions()

            show_message(
                "Sessão excluída."
            )

            page.update()

        editor.controls = [

            cozy_card([

                ft.Row(
                    spacing=12,

                    controls=[

                        icon_box(
                            ft.Icons.DELETE_OUTLINE,
                            PINK,
                            ERROR,
                            size=48,
                        ),

                        ft.Container(
                            expand=True,

                            content=cozy_title(
                                "Excluir sessão?",
                                size=23,
                                color=ERROR,
                            ),
                        ),
                    ],
                ),

                ft.Container(
                    bgcolor=LAVENDER,
                    border_radius=20,
                    padding=15,

                    content=ft.Column(
                        spacing=7,

                        controls=[

                            cozy_title(
                                verbatim(session["subject"]),
                                size=20,
                            ),

                            small_text(
                                duration_label(
                                    session["duration"]
                                ),

                                size=15,
                                color=PURPLE,
                            ),

                            small_text(
                                date.fromisoformat(
                                    session["study_date"]
                                ).strftime("%d/%m/%Y")
                            ),
                        ],
                    ),
                ),

                small_text(
                    "Este registro será removido "
                    "do histórico e das estatísticas. "
                    "Essa ação não pode ser desfeita.",

                    size=13,
                ),

                cozy_button(
                    "Confirmar exclusão",
                    ft.Icons.DELETE_OUTLINE,
                    delete,
                    background=ERROR,
                    foreground=_button_ink(),
                ),

                cozy_button(
                    "Cancelar",
                    ft.Icons.CLOSE,
                    cancel_editor,
                    primary=False,
                ),
            ]),
        ]

        body.visible = False

        editor.visible = True

        show_message("")

        page.update()

    def delete_handler(session):

        async def handler(e):

            await confirm_delete(session)

        return handler

    # ==========================
    # IDENTIDADE DOS MODOS
    # ==========================

    mode_styles = {

        "Livre": (
            "Cronômetro",
            ft.Icons.ACCESS_TIME,
            GREEN,
            GREEN_TEXT,
        ),

        "Contínuo": (
            "Foco contínuo",
            ft.Icons.TIMER_OUTLINED,
            LAVENDER,
            PURPLE,
        ),

        "Pomodoro": (
            "Pomodoro",
            ft.Icons.TIMER_OUTLINED,
            LAVENDER,
            PURPLE,
        ),

        "Manual": (
            "Manual",
            ft.Icons.EDIT_OUTLINED,
            CREAM_GOLD,
            GOLD_TEXT,
        ),
    }

    # ==========================
    # CARTÃO INDIVIDUAL
    # ==========================

    def session_card(session, subject_color):

        mode_name, mode_icon, mode_bg, mode_fg = (

            mode_styles.get(
                session["mode"],

                (
                    session["mode"],
                    ft.Icons.BOOK_OUTLINED,
                    LAVENDER,
                    PURPLE,
                ),
            )
        )

        end_time = session_end(
            session
        ).strftime("%H:%M")

        mode_chip = ft.Container(
            bgcolor=mode_bg,
            border_radius=15,
            padding=7,

            content=ft.Row(
                tight=True,
                spacing=5,

                controls=[

                    ft.Icon(
                        mode_icon,
                        color=mode_fg,
                        size=14,
                    ),

                    ft.Text(
                        tr(mode_name),
                        size=11,
                        color=mode_fg,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
        )

        return cozy_card(

            [

                ft.Row(
                    spacing=10,

                    controls=[

                        icon_box(
                            ft.Icons.BOOK_OUTLINED,
                            subject_color,
                            _subject_ink(subject_color),
                            size=46,
                        ),

                        ft.Column(
                            expand=True,
                            spacing=4,

                            controls=[

                                cozy_title(
                                    verbatim(session["subject"]),
                                    size=18,
                                    color=DEEP_PURPLE,
                                ),

                                ft.Row(
                                    spacing=4,

                                    controls=[

                                        ft.Icon(
                                            ft.Icons.ACCESS_TIME,
                                            size=12,
                                            color=MUTED,
                                        ),

                                        small_text(
                                            end_time,
                                            size=11,
                                        ),
                                    ],
                                ),
                            ],
                        ),

                        cozy_title(
                            duration_label(
                                session["duration"]
                            ),

                            size=16,
                            color=PURPLE,
                        ),
                    ],
                ),

                ft.Divider(
                    color=_shade('#F0EAF2', '#494056'),
                    height=1,
                ),

                ft.Row(
                    spacing=6,

                    alignment=(
                        ft.MainAxisAlignment.SPACE_BETWEEN
                    ),

                    controls=[

                        mode_chip,

                        ft.Row(
                            spacing=2,

                            controls=[

                                ft.IconButton(
                                    icon=ft.Icons.EDIT_OUTLINED,
                                    icon_color=PURPLE,
                                    icon_size=19,

                                    tooltip=tr("Editar sessão"),

                                    on_click=edit_handler(
                                        session
                                    ),
                                ),

                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=ERROR,
                                    icon_size=19,

                                    tooltip=tr("Excluir sessão"),

                                    on_click=delete_handler(
                                        session
                                    ),
                                ),
                            ],
                        ),
                    ],
                ),
            ],

            padding=13,
        )

    # ==========================
    # ORGANIZAR POR DATA
    # ==========================

    month_names = [

        "janeiro",
        "fevereiro",
        "março",
        "abril",
        "maio",
        "junho",
        "julho",
        "agosto",
        "setembro",
        "outubro",
        "novembro",
        "dezembro",
    ]

    def date_label(day):

        today = date.today()

        formatted = (
            f"{day.day} de "
            f"{month_names[day.month - 1]}"
        )

        if day == today:

            return "Hoje, " + formatted

        if day == today - timedelta(days=1):

            return "Ontem, " + formatted

        if day.year != today.year:

            formatted += f" de {day.year}"

        return formatted

    def day_header(day, total):

        return ft.Container(
            padding=4,

            content=ft.Row(
                spacing=7,

                controls=[

                    ft.Icon(
                        ft.Icons.CALENDAR_TODAY,
                        color=PURPLE,
                        size=16,
                    ),

                    ft.Text(
                        tr(date_label(day)),
                        color=PURPLE,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        expand=True,
                    ),

                    cozy_title(
                        duration_label(total),
                        size=13,
                        color=PURPLE,
                    ),
                ],
            ),
        )

    # ==========================
    # HISTÓRICO VAZIO
    # ==========================

    def empty_state(has_sessions):

        return cozy_card(

            [

                ft.Column(
                    spacing=9,

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Image(
                            src="luna/luna_idle.webp",
                            width=125,
                            height=125,
                            fit=ft.BoxFit.CONTAIN,

                            error_content=ft.Image(
                                src="luna/luna_front.png",
                                width=125,
                                height=125,
                            ),
                        ),

                        ft.Text(

                            tr("Nenhuma sessão encontrada"

                            if has_sessions

                            else "Sua jornada começa aqui"),

                            font_family=TITLE_FONT,
                            size=21,
                            weight=ft.FontWeight.BOLD,
                            color=PURPLE,
                            text_align=ft.TextAlign.CENTER,
                        ),

                        ft.Text(

                            tr("Experimente alterar os filtros."

                            if has_sessions

                            else "Registre seu primeiro estudo "
                                 "para começar seu diário."),

                            size=13,
                            color=MUTED,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),

                cozy_button(

                    "Limpar filtros"

                    if has_sessions

                    else "Registrar estudo",

                    ft.Icons.REFRESH

                    if has_sessions

                    else ft.Icons.ADD,

                    clear_filters

                    if has_sessions

                    else add_session,

                    primary=False,
                ),
            ],

            background=LAVENDER,
        )

    # ==========================
    # CARREGAR SESSÕES REAIS
    # ==========================

    def render_sessions():

        registered_subjects = list_subjects(
            active_only=False
        )

        subject_names = {

            item["id"]: item["name"]

            for item in registered_subjects
        }

        subject_colors = {

            item["name"]: item["color"]

            for item in registered_subjects
        }

        data = get_history_page(
            pagination["index"], HISTORY_PAGE_SIZE,
            subject=subject_names.get(applied_subject),
            filter_subject=applied_subject != "all",
            period=applied_period, specific_date=applied_date,
        )
        total, count = data["total"], data["count"]

        total_text.value = duration_label(total)

        count_text.value = (

            tr(f"{count} "

            + (
                "sessão registrada"

                if count == 1

                else "sessões registradas"
            ))
        )

        records_text.value = (

            tr(f"{count} "

            + (
                "registro"
                if count == 1
                else "registros"
            ))
        )

        daily_totals = data["daily_totals"]
        page_count, index = data["page_count"], data["index"]
        pagination["index"] = index
        visible_sessions = data["sessions"]
        for bar, previous, label, following in pagers:
            bar.visible = page_count > 1
            previous.disabled = index == 0
            following.disabled = index == page_count - 1
            label.value = f'{tr("Página")} {tr(f"{index + 1} de {page_count}")}'

        result = []

        for day, group in groupby(

            visible_sessions,

            key=lambda item: item["study_date"],
        ):

            daily_sessions = list(group)

            daily_total = daily_totals[day]

            result.append(

                day_header(
                    date.fromisoformat(day),
                    daily_total,
                )
            )

            for session in daily_sessions:

                subject_color = subject_colors.get(
                    session["subject"],
                    LAVENDER,
                )

                result.append(

                    session_card(
                        session,
                        subject_color,
                    )
                )

            result.append(
                ft.Container(height=5)
            )

        if not visible_sessions:

            result.append(
                empty_state(data["has_sessions"])
            )

        cards.controls = result

    # ==========================
    # RESUMO PRINCIPAL
    # ==========================

    summary = ft.Container(
        border_radius=30,
        padding=18,

        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,

            colors=[
                _shade('#E4D8ED', '#403452'),
                _shade('#F0E6F2', '#352D44'),
            ],
        ),

        content=ft.Column(
            spacing=9,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                ft.Row(
                    spacing=8,

                    controls=[

                        ft.Text(
                            tr("Minha dedicação"),
                            size=14,
                            color=PURPLE,
                            expand=True,
                        ),

                        icon_box(
                            ft.Icons.ACCESS_TIME,
                            BACKGROUND,
                            PURPLE,
                            size=40,
                        ),
                    ],
                ),

                total_text,

                count_text,

                ft.Divider(
                    color=_shade('#D6C8E0', '#494056'),
                    height=10,
                ),

                ft.Row(
                    spacing=8,

                    controls=[

                        ft.Icon(
                            ft.Icons.AUTO_AWESOME,
                            size=18,
                            color=_shade('#B89A60', '#F4D38E'),
                        ),

                        ft.Text(
                            tr("Todo minuto faz parte "
                            "da sua jornada."),

                            size=12,
                            color=PURPLE,
                            expand=True,
                        ),
                    ],
                ),
            ],
        ),
    )

    # ==========================
    # CONTEÚDO PRINCIPAL
    # ==========================

    body = ft.Column(
        spacing=12,

        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),

        controls=[

            summary,

            cozy_button(
                "Registrar estudo",
                ft.Icons.ADD,
                add_session,
            ),

            filter_area,

            ft.Row(
                spacing=8,

                controls=[

                    ft.Container(
                        expand=True,

                        content=cozy_title(
                            "Meu diário",
                            size=23,
                        ),
                    ),

                    records_text,
                ],
            ),

            pagers[0][0],

            cards,

            pagers[1][0],

            ft.Container(height=8),
        ],
    )

    render_sessions()

    # ==========================
    # INTERFACE COMPLETA
    # ==========================

    return ft.Column(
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
                        spacing=4,

                        controls=[

                            cozy_title(
                                "Meu histórico",
                                size=30,
                            ),

                            small_text(
                                "Cada sessão, "
                                "uma pequena conquista.",

                                size=13,
                            ),
                        ],
                    ),

                    ft.Icon(
                        ft.Icons.BOOK_OUTLINED,
                        size=28,
                        color=_shade('#C9A665', '#F4D38E'),
                    ),
                ],
            ),

            message_box,

            editor,

            body,
        ],
    )
