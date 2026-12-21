
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import math
from datetime import date, timedelta
import flet as ft
from components.empty_state import luna_empty_state

from styles import colors

from services.statistics import (
    get_statistics, activity_weeks, activity_level, exact_duration,
    duration_label,
)

from services.subjects import list_subjects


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

GOLD = "#F4D38E"
GOLD_TEXT = "#826339"
CREAM_GOLD = "#FFF5DE"

MUTED = "#81728C"
WHITE = "#FFFDF9"

TITLE_FONT = "Fredoka"

FALLBACK_COLORS = [
    "#A994BB",
    "#9DB496",
    "#E8A7A2",
    "#E5C17B",
    "#A6B9DB",
]


# ==========================
# TIPOGRAFIA
# ==========================

# LUNARY_DARKMODE_TELAS_V1
from styles.appearance import get_palette as _get_lunary_palette

_theme_dark = False
_theme_palette = _get_lunary_palette(False)
_light_colors = {'PURPLE': '#756587', 'DEEP_PURPLE': '#59466D', 'LAVENDER': '#E8DEEF', 'GREEN': '#E3EBDC', 'GREEN_TEXT': '#526E50', 'PINK': '#F4E0E3', 'PINK_TEXT': '#965F60', 'GOLD': '#F4D38E', 'GOLD_TEXT': '#826339', 'CREAM_GOLD': '#FFF5DE', 'MUTED': '#81728C', 'WHITE': '#FFFDF9'}
_palette_fields = {'PURPLE': 'accent', 'DEEP_PURPLE': 'text', 'LAVENDER': 'lavender', 'GREEN': 'green', 'GREEN_TEXT': 'green_text', 'PINK': 'pink', 'PINK_TEXT': 'pink_text', 'GOLD': 'gold_text', 'GOLD_TEXT': 'gold_text', 'CREAM_GOLD': 'gold_surface', 'MUTED': 'muted', 'WHITE': 'surface'}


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


def small_text(text, color=None, size=12):

    if color is None:
        color = MUTED
    return ft.Text(
        tr(text),
        size=size,
        color=color,
    )


# ==========================
# CARTÕES REUTILIZÁVEIS
# ==========================

def cozy_card(controls, background=None, padding=16):

    if background is None:
        background = WHITE
    return ft.Container(
        bgcolor=background,
        border_radius=28,
        padding=padding,

        content=ft.Column(
            spacing=12,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=controls,
        ),
    )


def icon_circle(icon, color, background, size=42):

    return ft.Container(
        width=size,
        height=size,
        bgcolor=background,
        border_radius=size / 2,

        alignment=ft.Alignment.CENTER,

        content=ft.Icon(
            icon,
            size=size * 0.52,
            color=color,
        ),
    )


def section_header(title, icon, color=None):

    if color is None:
        color = PURPLE
    return ft.Row(
        spacing=8,

        controls=[

            ft.Container(
                expand=True,

                content=cozy_title(
                    title,
                    size=21,
                    color=color,
                ),
            ),

            ft.Icon(
                icon,
                size=22,
                color=color,
            ),
        ],
    )


# ==========================
# BARRA DE PROGRESSO
# ==========================

def cozy_progress(value, color, background):

    return ft.ProgressBar(
        value=max(0, min(value, 1)),
        height=8,
        bar_height=8,
        border_radius=12,
        track_gap=0,
        color=color,
        bgcolor=background,
    )


# ==========================
# GRÁFICO CIRCULAR SVG
# ==========================

def donut_chart(items, total):

    radius = 55

    circumference = 2 * math.pi * radius

    segments = []

    offset = 0

    if total > 0:

        for name, duration, color in items:

            if duration <= 0:
                continue

            fraction = duration / total

            length = circumference * fraction

            if fraction >= 1:

                segments.append(
                    f"""
                    <circle cx="80" cy="80"
                        r="{radius}"
                        fill="none"
                        stroke="{color}"
                        stroke-width="17"/>
                    """
                )

            else:

                segments.append(
                    f"""
                    <circle cx="80" cy="80"
                        r="{radius}"
                        fill="none"
                        stroke="{color}"
                        stroke-width="17"
                        stroke-dasharray="
                            {length}
                            {circumference - length}"
                        stroke-dashoffset="{-offset}"
                        transform="rotate(-90 80 80)"/>
                    """
                )

            offset += length

    svg = f"""
        <svg xmlns="http://www.w3.org/2000/svg"
            width="160"
            height="160"
            viewBox="0 0 160 160">

            <circle cx="80" cy="80"
                r="{radius}"
                fill="none"
                stroke="{_theme_palette.track}"
                stroke-width="17"/>

            {''.join(segments)}

        </svg>
    """.strip()

    total_text = duration_label(total)

    return ft.Container(
        alignment=ft.Alignment.CENTER,

        content=ft.Stack(
            width=175,
            height=175,

            alignment=ft.Alignment.CENTER,

            controls=[

                ft.Image(
                    src=svg,
                    width=175,
                    height=175,
                    fit=ft.BoxFit.CONTAIN,
                ),

                ft.Column(
                    spacing=3,

                    alignment=(
                        ft.MainAxisAlignment.CENTER
                    ),

                    horizontal_alignment=(
                        ft.CrossAxisAlignment.CENTER
                    ),

                    controls=[

                        ft.Icon(
                            ft.Icons.DARK_MODE_ROUNDED,
                            color=PURPLE,
                            size=19,
                        ),

                        cozy_title(
                            total_text,
                            size=(
                                19
                                if len(total_text) <= 9
                                else 15
                            ),
                            color=DEEP_PURPLE,
                        ),

                        small_text(
                            "Tempo total",
                            size=10,
                        ),
                    ],
                ),
            ],
        ),
    )


# ==========================
# TELA DE ESTATÍSTICAS
# ==========================

def activity_calendar(page, today):
    weeks = activity_weeks(today)
    p = _get_lunary_palette(page.theme_mode == ft.ThemeMode.DARK)
    shades = ([p.lavender, "#57476E", "#80679F", "#A78ACA", "#D8BEF5"]
              if page.theme_mode == ft.ThemeMode.DARK else
              ["#F1ECF5", "#DED0ED", "#BDA2D8", "#9774B8", "#70508C"])
    months = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
    weekdays = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")
    grid = ft.Column(spacing=0)
    detail = small_text("", color=p.text, size=13)
    detail.text_align = ft.TextAlign.CENTER
    position = 6
    selected = today

    def description(day, seconds):
        name = tr(f"{day.day} de {months[day.month-1]} de {day.year}")
        return f"{name}\n{exact_duration(seconds)}"

    def choose(day, seconds):
        async def select(event):
            nonlocal selected
            selected = day
            detail.value = description(day, seconds)
            for cell in cells:
                cell.content.border = outline(cell.data)
            page.update()
        return select

    def outline(day):
        if day == selected:
            return ft.Border.all(2, p.text)
        if day == today:
            return ft.Border.all(1, p.accent)
        return None

    cells = []

    def change(offset):
        async def move(event):
            nonlocal position, selected
            position = max(0, min(6, position + offset))
            selected = min(today, weeks[position + 5][-1][0])
            draw()
            page.update()
        return move

    previous = ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, icon_color=p.accent,
                             tooltip=tr("Anterior"), on_click=change(-6))
    following = ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, icon_color=p.accent,
                              tooltip=tr("Próxima"), on_click=change(6))
    period = ft.Text(expand=True, size=13, weight=ft.FontWeight.BOLD,
                     text_align=ft.TextAlign.CENTER, color=p.text)

    def draw():
        cells.clear()
        previous.disabled = position == 0
        following.disabled = position == 6
        previous.opacity = 0.28 if previous.disabled else 1
        following.opacity = 0.28 if following.disabled else 1
        visible = weeks[position:position+6]
        start, end = visible[0][0][0], min(today, visible[-1][-1][0])
        period.value = f"{start:%d/%m} – {end:%d/%m}"
        headings = [ft.Container(width=30)]
        for i, week in enumerate(visible):
            monday = week[0][0]
            label = tr(months[monday.month-1])[:3].capitalize() if not i or monday.day <= 7 else ""
            headings.append(ft.Text(label, expand=True, size=11, color=p.accent,
                                    text_align=ft.TextAlign.CENTER))
        rows = [ft.Row(spacing=0, controls=headings)]
        for index, label in enumerate(weekdays):
            row = [ft.Container(width=30, content=small_text(label, size=11))]
            for week in visible:
                day, seconds = week[index]
                if seconds is None:
                    row.append(ft.Container(expand=True, height=35))
                    continue
                if selected == day:
                    detail.value = description(day, seconds)
                square = ft.Container(width=27, height=27, border_radius=7,
                                      bgcolor=shades[activity_level(seconds)], border=outline(day))
                cell = ft.Container(expand=True, height=35, alignment=ft.Alignment.CENTER,
                    data=day, content=square, tooltip=description(day, seconds),
                    on_click=choose(day, seconds))
                cells.append(cell)
                row.append(cell)
            rows.append(ft.Row(spacing=0, controls=row))
        grid.controls = rows

    draw()
    return cozy_card([
        section_header("Calendário de estudos", ft.Icons.CALENDAR_MONTH_ROUNDED),
        ft.Row(spacing=0, controls=[previous, period, following]),
        grid,
        ft.Row(spacing=5, alignment=ft.MainAxisAlignment.CENTER, wrap=True, controls=[
            small_text("Menos", size=11),
            *(ft.Container(width=14, height=14, border_radius=4, bgcolor=c) for c in shades),
            small_text("Mais", size=11)]),
        ft.Container(content=detail, bgcolor=p.lavender, padding=10, border_radius=14),
    ])


def statistics_view(
    page: ft.Page,
    period="Semana",
    on_period_change=None,
):

    # Registrar Fredoka sem remover Nunito

    _set_screen_palette(page)
    fonts = dict(page.fonts or {})

    if fonts.get(TITLE_FONT) != "fonts/Fredoka.ttf":

        fonts[TITLE_FONT] = "fonts/Fredoka.ttf"

        page.fonts = fonts

    periods = [
        "Dia",
        "Semana",
        "Mês",
        "Ano",
    ]

    selected_period = (
        period if period in periods else "Semana"
    )

    # ==========================
    # ELEMENTOS DINÂMICOS
    # ==========================

    filters = ft.Row(spacing=4)

    dashboard = ft.AnimatedSwitcher(
        content=ft.Container(),

        transition=(
            ft.AnimatedSwitcherTransition.FADE
        ),

        duration=280,
        reverse_duration=180,

        switch_in_curve=(
            ft.AnimationCurve.EASE_OUT
        ),

        switch_out_curve=(
            ft.AnimationCurve.EASE_IN
        ),
    )

    # ==========================
    # ALTERAR PERÍODO
    # ==========================

    def period_handler(new_period):

        async def handler(e):

            nonlocal selected_period

            if selected_period == new_period:
                return

            selected_period = new_period

            if on_period_change is not None:

                on_period_change(new_period)

            render_dashboard()

            page.update()

        return handler

    def render_filters():

        filters.controls = [

            ft.Container(
                expand=True,
                padding=11,
                border_radius=18,

                alignment=ft.Alignment.CENTER,

                bgcolor=(
                    PURPLE
                    if p == selected_period
                    else LAVENDER
                ),

                animate=200,

                on_click=period_handler(p),

                content=cozy_title(
                    p,
                    size=14,

                    color=(
                        _button_ink()
                        if p == selected_period
                        else PURPLE
                    ),
                ),
            )

            for p in periods
        ]

    # ==========================
    # RESUMO DO PERÍODO
    # ==========================

    def summary_card(total, date_range):

        return ft.Container(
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
                        alignment=(
                            ft.MainAxisAlignment
                            .SPACE_BETWEEN
                        ),

                        controls=[

                            small_text(
                                "Meu tempo de estudo",
                                color=PURPLE,
                                size=13,
                            ),

                            icon_circle(
                                ft.Icons.DARK_MODE_ROUNDED,
                                PURPLE,
                                _shade('#F8F1E9', '#2C2838'),
                                size=40,
                            ),
                        ],
                    ),

                    cozy_title(
                        duration_label(total),
                        size=38,
                        color=DEEP_PURPLE,
                    ),

                    ft.Row(
                        spacing=6,

                        controls=[

                            ft.Icon(
                                ft.Icons.CALENDAR_TODAY,
                                size=14,
                                color=PURPLE,
                            ),

                            ft.Text(
                                tr(date_range),
                                size=11,
                                color=PURPLE,
                                expand=True,
                            ),
                        ],
                    ),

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
                                tr("Seu esforço ilumina "
                                "sua jornada."),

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
    # CARTÕES DE ESTATÍSTICAS
    # ==========================

    def metric_card(
        icon,
        value,
        label,
        background,
        foreground,
    ):

        return ft.Container(
            expand=True,
            bgcolor=background,
            border_radius=26,
            padding=13,

            content=ft.Column(
                spacing=8,

                controls=[

                    ft.Row(
                        alignment=(
                            ft.MainAxisAlignment
                            .SPACE_BETWEEN
                        ),

                        controls=[

                            icon_circle(
                                icon,
                                foreground,
                                WHITE,
                            ),

                            ft.Text(
                                tr("✧"),
                                size=22,
                                color=foreground,
                                opacity=0.5,
                            ),
                        ],
                    ),

                    cozy_title(
                        value,
                        size=25,
                        color=foreground,
                    ),

                    ft.Text(
                        tr(label),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=foreground,
                    ),
                ],
            ),
        )

    # ==========================
    # GRÁFICO DE BARRAS
    # ==========================

    def study_chart(labels, values, period, start):
        # LUNARY_CHART_V2 — uma escala comum; zero não tem barra preenchida.
        from services.study_chart import chart_step, axis_label

        maximum = max(values, default=0)
        total = sum(values)
        step = chart_step(values)
        ceiling = step * 4
        plot_height = 144
        top_space = 9
        plot_bottom = top_space + plot_height
        label_height = 28
        graph_height = plot_bottom + label_height
        selected_index = values.index(maximum) if maximum > 0 else None
        # Na tela padrão, todos os dias cabem; no ano, permita rolar sem
        # apertar as legendas. Em janelas grandes, mostre todos os meses.
        available = max(1, float(page.width or 390) - 48 - 32 - 49)
        weekly = period == "Semana"
        wide_chart = len(labels) > 8 and available < len(labels) * 31
        compact = weekly and available < 218

        def column_label(i):
            name = tr(labels[i])
            if weekly:
                return f"{name} · {start + timedelta(days=i):%d/%m}"
            return name
        bar_color = _shade('#B9A5CF', '#A994BB')
        selected_color = PURPLE
        grid_color = _shade('#E4DBEA', '#494056')
        fills, label_controls, markers, bars = [], [], [], []
        detail_name = ft.Text('', size=12, color=MUTED, text_align=ft.TextAlign.CENTER)
        detail_value = cozy_title('', size=20, color=DEEP_PURPLE)

        def update_detail(index):
            if index is None:
                detail_name.value = tr('Nenhum estudo neste período.')
                detail_value.value = duration_label(0)
            else:
                detail_name.value = column_label(index)
                detail_value.value = exact_duration(values[index])

        update_detail(selected_index)

        def bar_handler(index):
            async def handler(e):
                nonlocal selected_index
                selected_index = index
                for i, fill in enumerate(fills):
                    fill.bgcolor = selected_color if i == index else bar_color
                    label_controls[i].color = DEEP_PURPLE if i == index else MUTED
                    label_controls[i].weight = (ft.FontWeight.BOLD if i == index
                                                else ft.FontWeight.NORMAL)
                    markers[i].bgcolor = selected_color if i == index else 'transparent'
                update_detail(index)
                page.update()
            return handler

        for index, (label, value) in enumerate(zip(labels, values)):
            height = plot_height * value / ceiling
            # Sem altura mínima artificial: o comprimento expressa o valor real.
            fill = ft.Container(left=0, right=0, bottom=0, height=height,
                bgcolor=selected_color if index == selected_index else bar_color,
                border_radius=ft.BorderRadius.only(top_left=7, top_right=7), visible=value > 0)
            fills.append(fill)
            label_control = ft.Text(tr(label), size=9 if compact or len(label) > 3 else 11,
                text_align=ft.TextAlign.CENTER, no_wrap=True,
                color=DEEP_PURPLE if index == selected_index else MUTED,
                weight=ft.FontWeight.BOLD if index == selected_index else ft.FontWeight.NORMAL)
            label_controls.append(label_control)
            # A marca de seleção também permite explorar intervalos vazios.
            marker = ft.Container(width=12, height=3, border_radius=2,
                bgcolor=selected_color if index == selected_index else 'transparent')
            markers.append(marker)
            bars.append(ft.Container(width=33 if wide_chart else None,
                expand=None if wide_chart else True,
                on_click=bar_handler(index),
                tooltip=f'{column_label(index)} · {exact_duration(value)}',
                content=ft.Column(spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(height=top_space),
                        ft.Stack(width=16 if compact else 18 if len(labels)>8 else 23, height=plot_height,
                                 controls=[fill]),
                        ft.Container(height=18, alignment=ft.Alignment.CENTER, content=label_control),
                        marker,
                    ])))

        # O eixo fica fixo e as linhas atravessam o gráfico, inclusive no ano.
        axis = ft.Stack(width=42, height=graph_height, controls=[
            ft.Container(top=top_space + plot_height - i*plot_height/4 - 7,
                left=0, right=3, height=14, alignment=ft.Alignment.CENTER_RIGHT,
                content=ft.Text(axis_label(step*i), size=10, color=MUTED, no_wrap=True))
            for i in range(5)])
        lines = [ft.Container(top=top_space+i*plot_height/4, left=0, right=0,
                    height=1, bgcolor=grid_color) for i in range(5)]
        chart_row = ft.Row(spacing=0 if compact else 4, scroll=ft.ScrollMode.AUTO if wide_chart else None,
                           vertical_alignment=ft.CrossAxisAlignment.START, controls=bars)
        plot = ft.Container(expand=True, height=graph_height,
            content=ft.Stack(height=graph_height, controls=[*lines,
                ft.Container(top=0, left=0, right=0, bottom=0, content=chart_row)]))

        chart_subtitle = {
            'Dia': 'Sessões agrupadas pelo horário de término.',
            'Semana': 'Sua evolução ao longo da semana.',
            'Mês': 'Seu ritmo em intervalos de sete dias.',
            'Ano': 'Sua evolução ao longo dos meses.',
        }[period]

        def mini_summary(label, value, background, foreground, extra=None):
            children = [small_text(label, color=foreground, size=11),
                        cozy_title(duration_label(value), size=18, color=foreground)]
            if extra is not None:
                children.append(small_text(extra, color=foreground, size=10))
            return ft.Container(expand=True, bgcolor=background, border_radius=16,
                padding=10, content=ft.Column(spacing=4, controls=children))

        best_label = tr(labels[values.index(maximum)]) if maximum > 0 else '—'
        if weekly and maximum:
            chart_subtitle = f"{tr('Melhor dia')} · {best_label} · {duration_label(maximum)}"
        return cozy_card([
            section_header('Estudos da semana' if weekly else 'Meu ritmo de estudo', ft.Icons.BAR_CHART),
            small_text(chart_subtitle),
            *([] if weekly else [ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                mini_summary('Total no período', total, LAVENDER, DEEP_PURPLE),
                mini_summary('Melhor intervalo', maximum, CREAM_GOLD, GOLD_TEXT, best_label),
            ])]),
            ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.START,
                   controls=[axis, plot]),
            ft.Container(bgcolor=LAVENDER, border_radius=15, padding=10,
                content=ft.Column(spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                  controls=[detail_name, detail_value])),
            small_text('Deslize para ver todos os meses.' if wide_chart
                       else 'Toque em uma barra para ver o tempo.', size=10),
        ])


    # ==========================
    # ESTATÍSTICAS POR MATÉRIA
    # ==========================

    def subjects_chart(subjects, total):

        # Inclui matérias arquivadas para
        # preservar as cores do histórico.

        registered_subjects = list_subjects(
            active_only=False
        )

        color_map = {

            item["name"]: item["color"]

            for item in registered_subjects
        }

        items = []

        for index, (name, duration) in enumerate(
            subjects
        ):

            subject_color = color_map.get(
                name,

                FALLBACK_COLORS[
                    index % len(FALLBACK_COLORS)
                ],
            )

            items.append(
                (name, duration, subject_color)
            )

        controls = [

            section_header(
                "Minhas matérias",
                ft.Icons.BOOK_OUTLINED,
            ),

            small_text(
                "Como você distribuiu seu tempo."
            ),

            donut_chart(items, total),
        ]

        if not items:
            controls.append(small_text('Nenhuma matéria estudada neste período.'))

        else:

            for name, duration, subject_color in items:

                percentage = (
                    duration / total
                    if total > 0
                    else 0
                )

                percent_label = (
                    f"{percentage * 100:.1f}%"
                    .replace(".", ",")
                )

                controls.append(

                    ft.Container(
                        bgcolor=_shade('#F8F5F5', '#352D44'),
                        border_radius=19,
                        padding=12,

                        content=ft.Column(
                            spacing=8,

                            horizontal_alignment=(
                                ft.CrossAxisAlignment.STRETCH
                            ),

                            controls=[

                                ft.Row(
                                    spacing=8,

                                    controls=[

                                        ft.Container(
                                            width=13,
                                            height=13,
                                            bgcolor=subject_color,
                                            border_radius=8,
                                        ),

                                        ft.Text(
                                            name,
                                            size=14,
                                            weight=ft.FontWeight.BOLD,
                                            color=DEEP_PURPLE,
                                            expand=True,
                                        ),

                                        cozy_title(
                                            percent_label,
                                            size=16,
                                        ),
                                    ],
                                ),

                                cozy_progress(
                                    percentage,
                                    subject_color,
                                    _shade('#EDE8EE', '#494056'),
                                ),

                                small_text(
                                    duration_label(duration)
                                    + " de estudo",
                                    size=11,
                                ),
                            ],
                        ),
                    )
                )

        return cozy_card(controls)

    # ==========================
    # MENSAGEM DA LUNA
    # ==========================

    def luna_card(total):

        return ft.Container(
            bgcolor=CREAM_GOLD,
            border_radius=26,
            padding=14,

            content=ft.Row(
                spacing=12,

                controls=[

                    ft.Image(
                        src="luna/luna_idle.webp",
                        width=85,
                        height=85,
                        fit=ft.BoxFit.CONTAIN,

                        error_content=ft.Image(
                            src="luna/luna_front.png",
                            width=85,
                            height=85,
                            fit=ft.BoxFit.CONTAIN,
                        ),
                    ),

                    ft.Column(
                        expand=True,
                        spacing=6,

                        controls=[

                            cozy_title(
                                "Pequenas vitórias",
                                size=18,
                                color=GOLD_TEXT,
                            ),

                            ft.Text(

                                tr("Todo minuto de dedicação "
                                "faz parte da sua jornada."

                                if total > 0

                                else

                                "Uma nova oportunidade "
                                "de aprender está esperando "
                                "por você."),

                                size=12,
                                color=GOLD_TEXT,
                            ),
                        ],
                    ),
                ],
            ),
        )

    # ==========================
    # RENDERIZAR PAINEL
    # ==========================

    def render_dashboard():

        data = get_statistics(
            selected_period
        )

        total = data["total"]
        count = data["count"]

        average = (
            total // count
            if count > 0
            else 0
        )

        date_range = (
            f'{data["start"]:%d/%m/%Y}'
            f' — '
            f'{data["end"]:%d/%m/%Y}'
        )

        if selected_period == "Dia":

            date_range = (
                f'{data["start"]:%d/%m/%Y}'
            )

        render_filters()

        dashboard.content = ft.Column(
            key=f"dashboard-{selected_period}",

            spacing=12,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                # Total estudado

                summary_card(
                    total,
                    date_range,
                ),

                # Sessões e média

                ft.Row(
                    spacing=10,

                    controls=[

                        metric_card(
                            ft.Icons.BOOK_OUTLINED,
                            str(count),
                            "Sessões de estudo",
                            GREEN,
                            GREEN_TEXT,
                        ),

                        metric_card(
                            ft.Icons.ACCESS_TIME,

                            duration_label(average),

                            "Média por sessão",
                            PINK,
                            PINK_TEXT,
                        ),
                    ],
                ),

                activity_calendar(page, date.today()),

                # Orientação quando não há sessões no período.
                *([luna_empty_state(page, 'Uma nova semana com a Luna' if selected_period == 'Semana' else 'Seu progresso começa aqui',
                    'Registre um estudo ou escolha outro período para ver suas estatísticas.')]
                    if count == 0 else []),

                # Gráfico de barras

                study_chart(
                    data["labels"],
                    data["values"],
                    selected_period,
                    data["start"],
                ),

                # Distribuição por matéria

                subjects_chart(
                    data["subjects"],
                    total,
                ),

                # Pequena mensagem motivacional

                luna_card(total),

                ft.Container(height=8),
            ],
        )

    # Primeira renderização

    render_dashboard()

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

            # Cabeçalho

            ft.Row(
                spacing=8,

                controls=[

                    ft.Column(
                        expand=True,
                        spacing=4,

                        controls=[

                            cozy_title(
                                "Seu progresso",
                                size=30,
                            ),

                            small_text(
                                "Cada pequeno passo importa.",
                                size=13,
                            ),
                        ],
                    ),

                    ft.Icon(
                        ft.Icons.AUTO_AWESOME,
                        size=28,
                        color=_shade('#C9A665', '#F4D38E'),
                    ),
                ],
            ),

            # Filtros

            ft.Container(
                bgcolor=LAVENDER,
                border_radius=24,
                padding=5,
                content=filters,
            ),

            # Conteúdo das estatísticas

            dashboard,
        ],
    )
