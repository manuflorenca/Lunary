
import flet as ft

from styles import colors

from services.statistics import (
    get_statistics,
    duration_label,
)


def statistics_view(
    page: ft.Page,
    period="Semana",
    on_period_change=None,
):

    selected_period = period

    periods = ["Dia", "Semana", "Mês", "Ano"]

    subject_colors = [
        "#A994BB",
        "#9DB496",
        "#E8A7A2",
        "#E5C17B",
        "#A6B9DB",
    ]

    # ==========================
    # ELEMENTOS DINÂMICOS
    # ==========================

    filters = ft.Row(spacing=8)

    dashboard = ft.Column(
        spacing=16,
        horizontal_alignment=(
            ft.CrossAxisAlignment.STRETCH
        ),
    )

    # ==========================
    # ALTERAR PERÍODO
    # ==========================

    def change_period(new_period):

        nonlocal selected_period

        selected_period = new_period

        if on_period_change is not None:
            on_period_change(new_period)

        render_dashboard()

        page.update()

    # ==========================
    # RENDERIZAR ESTATÍSTICAS
    # ==========================

    def render_dashboard():

        data = get_statistics(selected_period)

        total = data["total"]
        count = data["count"]

        labels = data["labels"]
        values = data["values"]

        maximum = max(values, default=0)

        date_range = (
            f'{data["start"]:%d/%m/%Y} — '
            f'{data["end"]:%d/%m/%Y}'
        )

        if selected_period == "Dia":
            date_range = (
                f'{data["start"]:%d/%m/%Y}'
            )

        # ==========================
        # FILTROS
        # ==========================

        filters.controls = [

            ft.Container(
                expand=True,
                padding=10,
                border_radius=12,

                alignment=ft.Alignment.CENTER,

                bgcolor=(
                    colors.PRIMARY
                    if p == selected_period
                    else colors.SECONDARY
                ),

                content=ft.Text(
                    p,
                    size=14,
                    weight=ft.FontWeight.BOLD,

                    color=(
                        colors.WHITE
                        if p == selected_period
                        else colors.PRIMARY
                    ),
                ),

                on_click=lambda e, p=p:
                    change_period(p),
            )

            for p in periods
        ]

        # ==========================
        # RESUMO DO PERÍODO
        # ==========================

        summary = ft.Container(
            bgcolor=colors.SECONDARY,
            border_radius=24,
            padding=20,

            content=ft.Column(
                spacing=8,

                controls=[

                    ft.Text(
                        "Tempo estudado",
                        size=14,
                        color=colors.PRIMARY,
                    ),

                    ft.Text(
                        duration_label(total),
                        size=36,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                    ),

                    ft.Row(
                        spacing=6,

                        controls=[

                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE_OUTLINE,
                                size=18,
                                color=colors.PRIMARY,
                            ),

                            ft.Text(
                                f"{count} sessões registradas",
                                size=14,
                                color=colors.PRIMARY,
                            ),
                        ],
                    ),

                    ft.Text(
                        date_range,
                        size=12,
                        color=colors.TEXT_SECONDARY,
                    ),
                ],
            ),
        )

        # ==========================
        # GRÁFICO DE BARRAS
        # ==========================

        bars = []

        chart_detail = ft.Text(
            "Toque em uma barra para ver o tempo.",
            size=12,
            color=colors.TEXT_SECONDARY,
            text_align=ft.TextAlign.CENTER,
        )

        def select_bar(index):

            chart_detail.value = (
                f"{labels[index]}: "
                f"{duration_label(values[index])}"
            )

            page.update()

        for index, (label, value) in enumerate(
            zip(labels, values)
        ):

            bar_height = (
                value / maximum * 140
                if maximum > 0
                else 0
            )

            bar_color = (
                colors.PRIMARY
                if value == maximum and value > 0
                else "#C6B8D7"
            )

            bars.append(

                ft.Container(
                    expand=True,

                    on_click=lambda e, i=index:
                        select_bar(i),

                    content=ft.Column(
                        spacing=8,

                        horizontal_alignment=(
                            ft.CrossAxisAlignment.STRETCH
                        ),

                        controls=[

                            ft.Column(
                                height=140,
                                spacing=0,

                                alignment=(
                                    ft.MainAxisAlignment.END
                                ),

                                horizontal_alignment=(
                                    ft.CrossAxisAlignment.STRETCH
                                ),

                                controls=[

                                    ft.Container(
                                        height=bar_height,
                                        bgcolor=bar_color,
                                        border_radius=6,
                                    ),
                                ],
                            ),

                            ft.Text(
                                label,

                                size=(
                                    9
                                    if selected_period in [
                                        "Ano", "Dia"
                                    ]
                                    else 11
                                ),

                                color=colors.TEXT_SECONDARY,

                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                    ),
                )
            )

        chart = ft.Container(
            bgcolor=colors.WHITE,
            border_radius=24,
            padding=14,

            content=ft.Column(
                spacing=12,

                controls=[

                    ft.Text(
                        "Tempo de estudo",
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                    ),

                    ft.Text(
                        f"Maior intervalo: "
                        f"{duration_label(maximum)}",

                        size=12,
                        color=colors.TEXT_SECONDARY,
                    ),

                    ft.Row(
                        spacing=4,
                        vertical_alignment=(
                            ft.CrossAxisAlignment.END
                        ),
                        controls=bars,
                    ),

                    ft.Divider(
                        color=colors.SECONDARY,
                        height=1,
                    ),

                    chart_detail,
                ],
            ),
        )

        # ==========================
        # TEMPO POR MATÉRIA
        # ==========================

        subject_controls = [

            ft.Text(
                "Tempo por matéria",
                size=18,
                weight=ft.FontWeight.BOLD,
                color=colors.TEXT_PRIMARY,
            ),
        ]

        for index, (name, duration) in enumerate(
            data["subjects"]
        ):

            percentage = (
                duration / total
                if total > 0
                else 0
            )

            subject_color = subject_colors[
                index % len(subject_colors)
            ]

            subject_controls.append(

                ft.Column(
                    spacing=6,

                    controls=[

                        ft.Row(
                            alignment=(
                                ft.MainAxisAlignment.SPACE_BETWEEN
                            ),

                            controls=[

                                ft.Text(
                                    name,
                                    size=14,
                                    weight=ft.FontWeight.BOLD,
                                    color=colors.TEXT_PRIMARY,
                                    expand=True,
                                ),

                                ft.Text(
                                    duration_label(duration),
                                    size=12,
                                    color=colors.PRIMARY,
                                ),
                            ],
                        ),

                        ft.ProgressBar(
                            value=percentage,
                            color=subject_color,
                            bgcolor=colors.BACKGROUND,
                        ),

                        ft.Text(
                            f"{percentage:.1%} do tempo total",
                            size=12,
                            color=colors.TEXT_SECONDARY,
                        ),
                    ],
                )
            )

        if not data["subjects"]:

            subject_controls.append(

                ft.Text(
                    "Nenhuma matéria estudada "
                    "neste período.",

                    size=14,
                    color=colors.TEXT_SECONDARY,
                )
            )

        subjects_card = ft.Container(
            bgcolor=colors.WHITE,
            border_radius=24,
            padding=16,

            content=ft.Column(
                spacing=16,
                controls=subject_controls,
            ),
        )

        # ==========================
        # MENSAGEM DA LUNA
        # ==========================

        luna_card = ft.Container(
            bgcolor=colors.SAGE_GREEN,
            border_radius=20,
            padding=12,

            content=ft.Row(
                spacing=12,

                controls=[

                    ft.Image(
                        src="luna/luna_default.png",
                        width=65,
                        height=65,
                    ),

                    ft.Text(
                        "A Luna está orgulhosa "
                        "do seu progresso! ♡"

                        if total > 0

                        else

                        "Vamos começar nossa "
                        "jornada de estudos? ♡",

                        size=14,
                        color=colors.TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),
        )

        # Atualizar o painel

        dashboard.controls = [
            summary,
            chart,
            subjects_card,
            luna_card,
        ]

    # Primeira renderização

    render_dashboard()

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
                alignment=(
                    ft.MainAxisAlignment.SPACE_BETWEEN
                ),

                controls=[

                    ft.Text(
                        "Seu progresso",
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        color=colors.TEXT_PRIMARY,
                    ),

                    ft.Icon(
                        ft.Icons.BAR_CHART,
                        color=colors.PRIMARY,
                    ),
                ],
            ),

            ft.Text(
                "Cada pequeno passo importa. ♡",
                size=14,
                color=colors.TEXT_SECONDARY,
            ),

            filters,

            dashboard,
        ],
    )
