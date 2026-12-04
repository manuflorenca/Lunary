
import asyncio
import flet as ft

from styles import colors
from components.animated_luna import animated_luna

from services.database import (
    get_today_duration,
    get_streak,
)

from services.settings import get_settings
from services.statistics import duration_label
from services.wardrobe import get_wardrobe
from services.achievements import get_achievements


# ==========================
# PALETA VISUAL
# ==========================

LAVENDER = "#E8DEEF"
PURPLE = "#756587"
DEEP_PURPLE = "#59466D"

PINK = "#F4E0E3"
PINK_TEXT = "#965F60"

GREEN = "#E3EBDC"
GREEN_TEXT = "#526E50"

GOLD = "#F4D38E"
GOLD_TEXT = "#826339"
CREAM_GOLD = "#FFF5DE"

MUTED = "#81728C"

TITLE_FONT = "Fredoka"


# ==========================
# SAUDAÇÃO ANIMADA
# ==========================

@ft.control
class AnimatedGreeting(ft.Container):

    def did_mount(self):

        self._task = self.page.run_task(
            self.play_animation
        )

    def will_unmount(self):

        task = getattr(self, "_task", None)

        if task is not None:
            task.cancel()

    async def play_animation(self):

        try:

            await asyncio.sleep(0.15)

            self.opacity = 1
            self.offset = ft.Offset(0, 0)
            self.scale = 1

            self.update()

        except asyncio.CancelledError:
            return


# ==========================
# TIPOGRAFIA
# ==========================

def cozy_title(
    text,
    size=20,
    color=DEEP_PURPLE,
):

    return ft.Text(
        text,
        font_family=TITLE_FONT,
        size=size,
        weight=ft.FontWeight.BOLD,
        color=color,
    )


# ==========================
# ÍCONES MINIMALISTAS
# ==========================

def minimal_icon(
    kind,
    size=36,
    color=PURPLE,
):

    drawings = {

        "clock": """
            <circle cx="32" cy="32" r="22"/>
            <path d="M32 17 V32 L43 38"/>
            <path d="M32 10 V13 M54 32 H51
                     M32 54 V51 M10 32 H13"/>
        """,

        "flame": """
            <path d="M34 5
                C30 20 53 24 53 40
                A21 21 0 1 1 11 40
                C11 29 20 22 23 16
                Q24 30 31 27
                Q40 18 34 5Z"/>

            <path d="M33 32
                Q49 48 33 56
                Q18 48 33 32Z"/>
        """,

        "star": """
            <path d="M32 5 L40 23
                L59 26 L45 40
                L48 59 L32 50
                L16 59 L19 40
                L5 26 L24 23Z"/>
        """,

        "sparkle": """
            <path d="M30 5
                Q30 30 55 30
                Q30 30 30 55
                Q30 30 5 30
                Q30 30 30 5Z"/>

            <path d="M54 4 V16 M48 10 H60"/>
        """,

        "paw": """
            <ellipse cx="13" cy="24"
                rx="6" ry="8"/>

            <ellipse cx="25" cy="13"
                rx="6" ry="9"/>

            <ellipse cx="40" cy="13"
                rx="6" ry="9"/>

            <ellipse cx="52" cy="24"
                rx="6" ry="8"/>

            <path d="M32 29
                C23 29 12 42 12 49
                Q12 64 32 54
                Q52 64 52 49
                C52 42 41 29 32 29Z"/>
        """,

        "moon": """
            <path d="M36 7
                A25 25 0 1 0 57 46
                A24 24 0 0 1 36 7Z"/>
        """,

        "book": """
            <path d="M32 15
                Q18 6 5 13
                V49
                Q18 42 32 51
                Q46 42 59 49
                V13
                Q46 6 32 15Z"/>

            <path d="M32 15 V51"/>
            <path d="M13 23 Q22 21 26 25"/>
            <path d="M38 25 Q45 21 51 23"/>
        """,

        "timer": """
            <circle cx="32" cy="36" r="22"/>
            <path d="M32 14 V6 M24 6 H40"/>
            <path d="M32 23 V36 L42 42"/>
            <path d="M49 13 L54 18"/>
        """,

        "trophy": """
            <path d="M17 8 H47 V26
                Q47 43 32 43
                Q17 43 17 26Z"/>

            <path d="M17 13 H7 V21
                Q7 32 19 32"/>

            <path d="M47 13 H57 V21
                Q57 32 45 32"/>

            <path d="M32 43 V56 M19 56 H45"/>
        """,
    }

    svg = f"""
        <svg xmlns="http://www.w3.org/2000/svg"
            width="64"
            height="64"
            viewBox="0 0 64 64">

            <g fill="none"
                stroke="{color}"
                stroke-width="3.2"
                stroke-linecap="round"
                stroke-linejoin="round">

                {drawings[kind]}

            </g>
        </svg>
    """.strip()

    return ft.Image(
        src=svg,
        width=size,
        height=size,
        fit=ft.BoxFit.CONTAIN,
    )


# ==========================
# FASES LUNARES
# ==========================

def moon_illustration(level_index, size=58):

    illuminated = [

        "",

        """
        <path d="M32 6
            A26 26 0 0 1 32 58
            A20 26 0 0 0 32 6Z"
            fill="#F4D38E"/>
        """,

        """
        <path d="M32 6
            A26 26 0 0 1 32 58Z"
            fill="#F4D38E"/>
        """,

        """
        <path d="M32 6
            A26 26 0 0 1 32 58
            A14 26 0 0 1 32 6Z"
            fill="#F4D38E"/>
        """,

        """
        <circle cx="32" cy="32"
            r="26"
            fill="#F4D38E"/>
        """,
    ]

    index = max(0, min(level_index, 4))

    svg = f"""
        <svg xmlns="http://www.w3.org/2000/svg"
            width="64"
            height="64"
            viewBox="0 0 64 64">

            <circle cx="32" cy="32"
                r="26"
                fill="#756587"/>

            {illuminated[index]}

            <circle cx="23" cy="21"
                r="5"
                fill="#59466D"
                opacity="0.20"/>

            <circle cx="40" cy="35"
                r="7"
                fill="#59466D"
                opacity="0.20"/>

            <circle cx="24" cy="45"
                r="3"
                fill="#59466D"
                opacity="0.20"/>

            <path d="M53 0
                Q53 9 62 9
                Q53 9 53 18
                Q53 9 44 9Z"
                fill="#F4D38E"/>

        </svg>
    """.strip()

    return ft.Image(
        src=svg,
        width=size,
        height=size,
        fit=ft.BoxFit.CONTAIN,
    )


# ==========================
# BARRA DE PROGRESSO
# ==========================

def cozy_progress(value, color, background):

    return ft.ProgressBar(
        value=max(0, min(value, 1)),
        height=10,
        bar_height=10,
        border_radius=12,
        track_gap=0,
        color=color,
        bgcolor=background,
    )


# ==========================
# HOME
# ==========================

def home_view(page: ft.Page, on_start=None):

    # Registrar fonte Fredoka

    fonts = dict(page.fonts or {})

    if fonts.get(TITLE_FONT) != "fonts/Fredoka.ttf":

        fonts[TITLE_FONT] = "fonts/Fredoka.ttf"

        page.fonts = fonts

    # ==========================
    # DADOS REAIS
    # ==========================

    settings = get_settings()

    user_name = (
        settings["display_name"]
        or "estudante"
    )

    today_seconds = get_today_duration()

    streak = get_streak()

    goal_seconds = (
        settings["daily_goal_minutes"] * 60
    )

    progress = min(
        today_seconds / goal_seconds,
        1,
    )

    percentage = int(progress * 100)

    remaining = max(
        goal_seconds - today_seconds,
        0,
    )

    journey = get_achievements()

    level = journey["level"]
    next_level = journey["next_level"]

    accessory = get_wardrobe()[
        "equipped_item"
    ]

    # ==========================
    # SAUDAÇÃO
    # ==========================

    greeting = AnimatedGreeting(
        opacity=0,
        scale=0.96,
        offset=ft.Offset(0, 0.20),

        animate_opacity=650,

        animate_offset=ft.Animation(
            750,
            ft.AnimationCurve.EASE_OUT_CUBIC,
        ),

        animate_scale=ft.Animation(
            750,
            ft.AnimationCurve.EASE_OUT_BACK,
        ),

        content=ft.Column(
            spacing=4,

            controls=[

                ft.Row(
                    spacing=8,

                    controls=[

                        ft.Container(
                            expand=True,

                            content=cozy_title(
                                f"Olá, {user_name}!",
                                size=30,
                                color=PURPLE,
                            ),
                        ),

                        minimal_icon(
                            "sparkle",
                            size=27,
                            color="#C9A665",
                        ),
                    ],
                ),

                ft.Text(
                    "Mais um dia para brilhar.",
                    size=13,
                    color=MUTED,
                ),
            ],
        ),
    )

    # ==========================
    # MENSAGENS DA LUNA
    # ==========================

    if progress >= 1:

        initial_message = (
            "Você alcançou sua meta!"
        )

    elif today_seconds == 0:

        initial_message = (
            "Vamos estudar juntinhos?"
        )

    else:

        initial_message = (
            "Vamos conquistar mais uma estrelinha?"
        )

    luna_message = ft.Text(
        initial_message,
        size=13,
        color=DEEP_PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    messages = [

        "Au au! Vamos estudar?",

        "Você está indo muito bem!",

        "Cada pequeno passo importa.",

        "Já bebeu água hoje?",

        "Vamos conquistar uma estrelinha?",

        "Também é importante descansar.",

        "Adoro estudar com você!",
    ]

    message_index = 0

    async def pet_luna(e):

        nonlocal message_index

        luna_message.value = messages[
            message_index
        ]

        message_index = (
            message_index + 1
        ) % len(messages)

        luna_message.update()

    # ==========================
    # ESTRELAS DECORATIVAS
    # ==========================

    def star(
        top,
        left=None,
        right=None,
        size=16,
        color="#FFFFFF",
    ):

        return ft.Container(
            top=top,
            left=left,
            right=right,

            content=ft.Text(
                "✦",
                size=size,
                color=color,
            ),
        )

    # ==========================
    # NOVO CENÁRIO DA LUNA
    # ==========================

    lunar_scene = ft.Container(

        border_radius=30,

        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,

        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER,
            end=ft.Alignment.BOTTOM_CENTER,

            colors=[
                "#BBA7D0",
                "#F1E5F0",
            ],
        ),

        content=ft.Column(
            spacing=0,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                ft.Stack(
                    height=230,

                    controls=[

                        # Lua do cenário

                        ft.Container(
                            top=17,
                            left=20,

                            content=ft.Icon(
                                ft.Icons.DARK_MODE_ROUNDED,
                                size=53,
                                color="#FFF0C6",
                            ),
                        ),

                        # Estrelas

                        star(
                            top=17,
                            right=25,
                            size=21,
                            color=GOLD,
                        ),

                        star(
                            top=59,
                            right=39,
                            size=13,
                        ),

                        star(
                            top=94,
                            left=19,
                            size=13,
                        ),

                        star(
                            top=144,
                            right=19,
                            size=15,
                            color=GOLD,
                        ),

                        star(
                            top=7,
                            left=108,
                            size=10,
                        ),

                        # Nuvens

                        ft.Container(
                            left=0,
                            right=0,
                            bottom=0,
                            height=83,

                            content=ft.Image(
                                src="brand/lunary_clouds.png",
                                fit=ft.BoxFit.FILL,
                                opacity=0.7,
                            ),
                        ),

                        # Sombra no chão

                        ft.Container(
                            left=0,
                            right=0,
                            bottom=15,
                            height=12,

                            alignment=(
                                ft.Alignment.CENTER
                            ),

                            content=ft.Container(
                                width=135,
                                height=12,
                                bgcolor="#B9A7CE",
                                border_radius=20,
                                opacity=0.35,
                            ),
                        ),

                        # LUNA FRONTAL ANIMADA

                        ft.Container(
                            top=0,
                            left=0,
                            right=0,
                            height=230,

                            alignment=(
                                ft.Alignment.CENTER
                            ),

                            on_click=pet_luna,

                            content=animated_luna(
                                size=220,
                                accessory=accessory,
                            ),
                        ),
                    ],
                ),

                # Mensagem da mascote

                ft.Container(
                    bgcolor="#F1E5F0",
                    padding=12,

                    content=ft.Column(
                        spacing=5,

                        horizontal_alignment=(
                            ft.CrossAxisAlignment.CENTER
                        ),

                        controls=[

                            cozy_title(
                                "Luna",
                                size=23,
                                color=PURPLE,
                            ),

                            luna_message,

                            ft.Container(
                                bgcolor="#E5D7ED",
                                border_radius=20,
                                padding=7,

                                content=ft.Row(
                                    spacing=6,
                                    tight=True,

                                    controls=[

                                        minimal_icon(
                                            "paw",
                                            size=13,
                                        ),

                                        ft.Text(
                                            accessory["name"],
                                            size=10,
                                            color=PURPLE,
                                        ),
                                    ],
                                ),
                            ),

                            ft.Text(
                                "Toque na Luna para interagir",
                                size=10,
                                color=MUTED,
                                italic=True,
                            ),
                        ],
                    ),
                ),
            ],
        ),
    )

    # ==========================
    # BOTÃO DE ESTUDOS
    # ==========================

    start_button = ft.Container(

        border_radius=26,
        padding=15,

        gradient=ft.LinearGradient(
            begin=ft.Alignment.CENTER_LEFT,
            end=ft.Alignment.CENTER_RIGHT,

            colors=[
                "#756587",
                "#9780AD",
            ],
        ),

        on_click=on_start,

        content=ft.Row(
            spacing=9,

            alignment=(
                ft.MainAxisAlignment.CENTER
            ),

            controls=[

                ft.Icon(
                    ft.Icons.PLAY_ARROW_ROUNDED,
                    color=colors.WHITE,
                    size=25,
                ),

                cozy_title(
                    "Começar a estudar",
                    size=18,
                    color=colors.WHITE,
                ),
            ],
        ),
    )

    # ==========================
    # CARTÕES MINIMALISTAS
    # ==========================

    def summary_card(
        kind,
        title,
        value,
        subtitle,
        background,
        foreground,
    ):

        return ft.Container(
            expand=True,
            bgcolor=background,
            border_radius=26,
            padding=13,

            content=ft.Column(
                spacing=7,

                controls=[

                    ft.Row(
                        alignment=(
                            ft.MainAxisAlignment
                            .SPACE_BETWEEN
                        ),

                        controls=[

                            ft.Container(
                                width=44,
                                height=44,
                                bgcolor="#FFFDF7",
                                border_radius=22,

                                alignment=(
                                    ft.Alignment.CENTER
                                ),

                                content=minimal_icon(
                                    kind,
                                    size=29,
                                    color=foreground,
                                ),
                            ),

                            ft.Text(
                                "✧",
                                size=24,
                                color=foreground,
                                opacity=0.5,
                            ),
                        ],
                    ),

                    cozy_title(
                        value,
                        size=24,
                        color=foreground,
                    ),

                    ft.Text(
                        title,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=foreground,
                    ),

                    ft.Text(
                        subtitle,
                        size=10,
                        color=foreground,
                        max_lines=1,
                    ),
                ],
            ),
        )

    study_summary = ft.Row(
        spacing=10,

        controls=[

            summary_card(
                "clock",
                "Estudado hoje",
                duration_label(today_seconds),
                "Seu tempo floresce",
                GREEN,
                GREEN_TEXT,
            ),

            summary_card(
                "flame",
                "Minha sequência",

                f"{streak} "
                f"{'dia' if streak == 1 else 'dias'}",

                "Cultivando hábitos",
                PINK,
                PINK_TEXT,
            ),
        ],
    )

    # ==========================
    # EVOLUÇÃO LUNAR
    # ==========================

    if next_level:

        level_message = (
            "Faltam "
            + duration_label(journey["remaining"])
            + " para "
            + next_level["name"]
            + "."
        )

    else:

        level_message = (
            "Você alcançou a Lua cheia!"
        )

    level_card = ft.Container(
        bgcolor=LAVENDER,
        border_radius=28,
        padding=16,

        content=ft.Column(
            spacing=11,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                ft.Row(
                    spacing=12,

                    controls=[

                        ft.Container(
                            width=68,
                            height=68,
                            bgcolor="#F9F0DB",
                            border_radius=36,

                            alignment=(
                                ft.Alignment.CENTER
                            ),

                            content=moon_illustration(
                                journey["level_index"],
                                size=54,
                            ),
                        ),

                        ft.Column(
                            expand=True,
                            spacing=4,

                            controls=[

                                ft.Text(
                                    "MINHA JORNADA LUNAR",
                                    size=10,
                                    weight=ft.FontWeight.BOLD,
                                    color=PURPLE,
                                ),

                                cozy_title(
                                    level["name"],
                                    size=23,
                                ),

                                ft.Text(
                                    f'Nível '
                                    f'{journey["level_index"] + 1}'
                                    f' · '
                                    f'{duration_label(journey["total"])}',

                                    size=12,
                                    color=MUTED,
                                ),
                            ],
                        ),

                        minimal_icon(
                            "sparkle",
                            size=22,
                            color="#C9A665",
                        ),
                    ],
                ),

                cozy_progress(
                    journey["progress"],
                    "#9B89B3",
                    "#F7F4EE",
                ),

                ft.Row(
                    alignment=(
                        ft.MainAxisAlignment
                        .SPACE_BETWEEN
                    ),

                    controls=[

                        ft.Text(
                            "Próxima fase"

                            if next_level

                            else "Nível máximo",

                            size=11,
                            color=PURPLE,
                        ),

                        cozy_title(
                            f'{int(journey["progress"] * 100)}%',
                            size=15,
                            color=PURPLE,
                        ),
                    ],
                ),

                ft.Text(
                    level_message,
                    size=12,
                    color=DEEP_PURPLE,
                ),
            ],
        ),
    )

    # ==========================
    # META DIÁRIA
    # ==========================

    goal_card = ft.Container(

        bgcolor=CREAM_GOLD,
        border_radius=28,
        padding=16,

        content=ft.Column(
            spacing=11,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                ft.Row(
                    spacing=9,

                    controls=[

                        minimal_icon(
                            "star",
                            size=33,
                            color="#AA8546",
                        ),

                        ft.Container(
                            expand=True,

                            content=cozy_title(
                                "Minha meta diária",
                                size=19,
                                color=GOLD_TEXT,
                            ),
                        ),

                        cozy_title(
                            f"{percentage}%",
                            size=22,
                            color=GOLD_TEXT,
                        ),
                    ],
                ),

                cozy_progress(
                    progress,
                    "#C8A361",
                    "#EEDDBB",
                ),

                ft.Text(
                    f"{duration_label(today_seconds)} "
                    f"de {duration_label(goal_seconds)}",

                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=GOLD_TEXT,
                ),

                ft.Text(

                    "Meta concluída! Parabéns!"

                    if progress >= 1

                    else (
                        "Faltam "
                        + duration_label(remaining)
                        + " para sua meta."
                    ),

                    size=12,
                    color=GOLD_TEXT,
                ),
            ],
        ),
    )

    # ==========================
    # CONQUISTAS MINIMALISTAS
    # ==========================

    badge_styles = {

        "Primeiros passos": (
            "paw",
            "#E8DEEF",
            PURPLE,
        ),

        "Ao luar": (
            "moon",
            "#F9EDD4",
            "#AA8546",
        ),

        "Constelação": (
            "sparkle",
            "#F4E0E3",
            "#B87572",
        ),

        "Mente curiosa": (
            "book",
            "#E3EBDC",
            GREEN_TEXT,
        ),

        "Ritual de foco": (
            "timer",
            "#E1E8F2",
            "#7188A3",
        ),

        "Brilho lunar": (
            "trophy",
            "#F9EDD4",
            "#AA8546",
        ),
    }

    def badge_medal(badge):

        unlocked = badge["unlocked"]

        kind, background, foreground = (
            badge_styles.get(
                badge["name"],
                (
                    "star",
                    LAVENDER,
                    PURPLE,
                ),
            )
        )

        return ft.Container(

            tooltip=(
                badge["name"]
                + " — "
                + badge["description"]
            ),

            content=ft.Column(
                spacing=5,

                horizontal_alignment=(
                    ft.CrossAxisAlignment.CENTER
                ),

                controls=[

                    ft.Container(
                        width=40,
                        height=40,
                        padding=2,

                        border_radius=22,

                        bgcolor=(
                            "#D5B980"

                            if unlocked

                            else "#E7E0DB"
                        ),

                        content=ft.Container(
                            border_radius=22,

                            bgcolor=(
                                background

                                if unlocked

                                else "#F2EEE9"
                            ),

                            alignment=(
                                ft.Alignment.CENTER
                            ),

                            content=minimal_icon(
                                kind,
                                size=22,

                                color=(
                                    foreground

                                    if unlocked

                                    else "#BDB3BC"
                                ),
                            ),
                        ),
                    ),

                    ft.Icon(

                        ft.Icons.CHECK

                        if unlocked

                        else ft.Icons.LOCK_OUTLINE,

                        size=12,

                        color=(
                            "#B29A64"

                            if unlocked

                            else "#BDB3BC"
                        ),
                    ),
                ],
            ),
        )

    badges = journey["badges"]

    unlocked_count = sum(
        badge["unlocked"]
        for badge in badges
    )

    achievements_card = ft.Container(

        bgcolor="#FFFDF9",
        border_radius=28,
        padding=15,

        content=ft.Column(
            spacing=13,

            horizontal_alignment=(
                ft.CrossAxisAlignment.STRETCH
            ),

            controls=[

                ft.Row(
                    spacing=8,

                    controls=[

                        minimal_icon(
                            "paw",
                            size=26,
                        ),

                        ft.Container(
                            expand=True,

                            content=cozy_title(
                                "Minhas estrelinhas",
                                size=19,
                            ),
                        ),

                        ft.Container(
                            bgcolor=LAVENDER,
                            border_radius=15,
                            padding=7,

                            content=ft.Text(
                                f"{unlocked_count}/{len(badges)}",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=PURPLE,
                            ),
                        ),
                    ],
                ),

                ft.Row(
                    spacing=7,
                    wrap=True,

                    alignment=(
                        ft.MainAxisAlignment.CENTER
                    ),

                    controls=[

                        badge_medal(badge)

                        for badge in badges
                    ],
                ),

                cozy_progress(
                    unlocked_count / max(len(badges), 1),
                    "#A894BB",
                    "#EEE7F1",
                ),

                ft.Text(
                    "Pequenas vitórias, grandes jornadas.",
                    size=12,
                    color=PURPLE,
                ),

                ft.Text(
                    "Veja sua coleção em Perfil → "
                    "Minha jornada lunar.",
                    size=10,
                    color=MUTED,
                ),
            ],
        ),
    )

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

            # Logo

            ft.Row(
                alignment=(
                    ft.MainAxisAlignment
                    .SPACE_BETWEEN
                ),

                controls=[

                    ft.Image(
                        src="brand/lunary_horizontal.png",
                        width=180,
                        height=53,
                        fit=ft.BoxFit.CONTAIN,
                    ),

                    ft.Container(
                        width=42,
                        height=42,
                        bgcolor=LAVENDER,
                        border_radius=24,

                        alignment=(
                            ft.Alignment.CENTER
                        ),

                        content=minimal_icon(
                            "moon",
                            size=24,
                        ),
                    ),
                ],
            ),

            greeting,

            lunar_scene,

            start_button,

            study_summary,

            level_card,

            goal_card,

            achievements_card,

            ft.Container(height=8),
        ],
    )
