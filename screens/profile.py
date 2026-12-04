import sqlite3
import flet as ft

from components.animated_luna import animated_luna
from services.settings import (
    get_settings, save_name, save_daily_goal, MIN_GOAL, MAX_GOAL,
)
from services.database import get_today_duration, get_streak
from services.statistics import duration_label
from services.achievements import get_achievements
from services.wardrobe import get_wardrobe

# Identidade visual do Lunary
PURPLE = "#756587"
DEEP_PURPLE = "#59466D"
LAVENDER = "#E8DEEF"
CREAM = "#F7F4EE"
WHITE = "#FFFDF9"
MUTED = "#81728C"
GREEN = "#E3EBDC"
GREEN_TEXT = "#526E50"
PINK = "#F4E0E3"
PINK_TEXT = "#965F60"
GOLD = "#F4D38E"
GOLD_BG = "#FFF5DE"
GOLD_TEXT = "#826339"
ERROR = "#AD6262"


def register_font(page):
    fonts = dict(page.fonts or {})
    if fonts.get("Fredoka") != "fonts/Fredoka.ttf":
        fonts["Fredoka"] = "fonts/Fredoka.ttf"
        page.fonts = fonts


def title(value, size=20, color=PURPLE, **kwargs):
    return ft.Text(value, size=size, color=color,
                   font_family="Fredoka", weight=ft.FontWeight.BOLD,
                   **kwargs)


def note(value, size=12, color=MUTED, **kwargs):
    return ft.Text(value, size=size, color=color, **kwargs)


def column(controls, spacing=10):
    return ft.Column(controls=controls, spacing=spacing,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def card(controls, background=WHITE, padding=15):
    return ft.Container(bgcolor=background, border_radius=26,
                        padding=padding, content=column(controls))


def icon_box(icon, bg=LAVENDER, fg=PURPLE, size=44):
    return ft.Container(width=size, height=size, border_radius=16,
                        bgcolor=bg, alignment=ft.Alignment.CENTER,
                        content=ft.Icon(icon, size=22, color=fg))


def progress_bar(value, color=PURPLE, background=LAVENDER):
    return ft.ProgressBar(value=max(0, min(1, value)), height=9,
                          bar_height=9, border_radius=12, track_gap=0,
                          color=color, bgcolor=background)


# Mantém a assinatura original usada pelo main.py.
def primary_button(label, action):
    return ft.Container(
        bgcolor=PURPLE, border_radius=22, padding=14,
        alignment=ft.Alignment.CENTER, on_click=action,
        content=title(label, 16, WHITE, text_align=ft.TextAlign.CENTER),
    )


# O main.py também usa esta função para inserir seus próprios atalhos.
def menu_card(title_text, subtitle, icon, action):
    accents = {
        "Minhas matérias": (GREEN, GREEN_TEXT),
        "Minhas metas": (GOLD_BG, GOLD_TEXT),
        "Minha jornada lunar": (LAVENDER, PURPLE),
        "Minha Luna": (PINK, PINK_TEXT),
        "Configurações": (LAVENDER, PURPLE),
        "Meus dados": (GREEN, GREEN_TEXT),
    }
    bg, fg = accents.get(title_text, (LAVENDER, PURPLE))
    return ft.Container(
        bgcolor=WHITE, border_radius=22, padding=12, on_click=action,
        content=ft.Row(spacing=11, controls=[
            icon_box(icon, bg, fg),
            ft.Column(expand=True, spacing=3, controls=[
                title(title_text, 17, DEEP_PURPLE),
                note(subtitle, 11),
            ]),
            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=20, color=PURPLE),
        ]),
    )


def metric(value, label, icon, bg, fg):
    return ft.Container(
        expand=True, bgcolor=bg, border_radius=23, padding=12,
        content=ft.Column(spacing=6, controls=[
            icon_box(icon, WHITE, fg, 36),
            title(value, 21 if len(value) < 10 else 16, fg),
            note(label, 11, fg),
        ]),
    )


def moon_image(level_index, size=51):
    lit = ["", '<path d="M32 6 A26 26 0 0 1 32 58 A20 26 0 0 0 32 6Z"/>',
           '<path d="M32 6 A26 26 0 0 1 32 58Z"/>',
           '<path d="M32 6 A26 26 0 0 1 32 58 A14 26 0 0 1 32 6Z"/>',
           '<circle cx="32" cy="32" r="26"/>']
    index = max(0, min(level_index, 4))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
    <circle cx="32" cy="32" r="26" fill="#756587"/>
    <g fill="#F4D38E">{lit[index]}</g>
    <g fill="#59466D" opacity=".2"><circle cx="23" cy="21" r="5"/>
    <circle cx="40" cy="35" r="7"/><circle cx="24" cy="45" r="3"/></g>
    <path d="M53 0 Q53 9 62 9 Q53 9 53 18 Q53 9 44 9Z" fill="#F4D38E"/>
    </svg>'''
    return ft.Image(src=svg, width=size, height=size, fit=ft.BoxFit.CONTAIN)


# ==========================
# TELA DE PERFIL
# ==========================
def profile_view(page: ft.Page, on_subjects, on_goals):
    register_font(page)
    settings = get_settings()
    journey = get_achievements()
    wardrobe = get_wardrobe()
    accessory = wardrobe["equipped_item"]
    level_index = journey["level_index"]
    badges = journey["badges"]
    unlocked = sum(bool(badge["unlocked"]) for badge in badges)
    streak = get_streak()
    profile_name = title(settings["display_name"] or "Estudante", 29,
                         DEEP_PURPLE, text_align=ft.TextAlign.CENTER)
    saved_message = note("", 12, GREEN_TEXT, visible=False,
                         text_align=ft.TextAlign.CENTER)

    async def edit_name(e):
        field = ft.TextField(
            label="Como podemos chamar você?",
            value=get_settings()["display_name"], max_length=40,
            color=DEEP_PURPLE, filled=True, fill_color="#F8F4FA",
            border=ft.OutlineInputBorder(
                border_radius=16, side=ft.BorderSide(width=1, color="#DFD5E8")
            ),
        )
        error = note("", color=ERROR, visible=False)

        async def cancel(e):
            page.pop_dialog()

        async def save(e):
            e.control.disabled = True
            try:
                save_name(field.value or "")
                name = get_settings()["display_name"]
            except (ValueError, sqlite3.Error) as exc:
                error.value = (str(exc) if isinstance(exc, ValueError)
                               else "Não foi possível salvar seu nome.")
                error.visible = True
                e.control.disabled = False
                page.update()
                return
            profile_name.value = name or "Estudante"
            saved_message.value = "Seu perfil foi atualizado!"
            saved_message.visible = True
            page.pop_dialog()
            page.update()

        page.show_dialog(ft.AlertDialog(
            modal=True, bgcolor=CREAM,
            title=title("Editar perfil", 24),
            content=ft.Container(width=270, content=ft.Column(
                tight=True, spacing=12, controls=[field, error]
            )),
            actions=[ft.TextButton("Cancelar", on_click=cancel),
                     ft.TextButton("Salvar", on_click=save)],
        ))

    # O cenário usa a ilustração animada original da Home.
    scene = ft.Container(
        height=190, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER,
                                   end=ft.Alignment.BOTTOM_CENTER,
                                   colors=["#BBA7D0", "#F1E5F0"]),
        content=ft.Stack(height=190, controls=[
            ft.Container(top=15, left=19, content=ft.Icon(
                ft.Icons.DARK_MODE_ROUNDED, size=46, color="#FFF0C6")),
            ft.Container(top=13, right=24, content=note("✦", 22, GOLD)),
            ft.Container(top=62, right=35, content=note("✦", 13, WHITE)),
            ft.Container(top=94, left=23, content=note("✦", 14, WHITE)),
            ft.Container(left=0, right=0, bottom=0, height=70,
                         content=ft.Image(src="brand/lunary_clouds.png",
                                          fit=ft.BoxFit.FILL, opacity=.65)),
            ft.Container(left=0, right=0, top=0, height=190,
                         alignment=ft.Alignment.CENTER,
                         content=animated_luna(size=184, accessory=accessory)),
            ft.Container(top=5, right=5, content=ft.IconButton(
                icon=ft.Icons.EDIT_OUTLINED, icon_color=DEEP_PURPLE,
                tooltip="Editar nome", on_click=edit_name)),
        ]),
    )
    identity = ft.Container(
        bgcolor="#F1E5F0", border_radius=30,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        content=column([
            scene,
            ft.Container(padding=14, content=ft.Column(
                spacing=5, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[profile_name, note("Minha jornada de estudos", 13, PURPLE),
                          ft.Container(bgcolor=LAVENDER, border_radius=18,
                              padding=8, content=ft.Row(tight=True, spacing=5,
                                  controls=[ft.Icon(ft.Icons.PETS, size=14, color=PURPLE),
                                            note(accessory["name"], 11, PURPLE)])),
                          saved_message],
            )),
        ], spacing=0),
    )

    next_level = journey["next_level"]
    remaining_text = (f'Faltam {duration_label(journey["remaining"])} para {next_level["name"]}.'
                      if next_level else "Você chegou à Lua cheia!")
    lunar_card = card([
        ft.Row(spacing=12, controls=[
            ft.Container(width=66, height=66, bgcolor=GOLD_BG, border_radius=33,
                         alignment=ft.Alignment.CENTER, content=moon_image(level_index)),
            ft.Column(expand=True, spacing=3, controls=[
                note(f"MINHA JORNADA · NÍVEL {level_index + 1}", 10, PURPLE),
                title(journey["level"]["name"], 23, DEEP_PURPLE),
                note(remaining_text, 11, PURPLE),
            ]),
        ]),
        progress_bar(journey["progress"], "#9B89B3", CREAM),
        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
            note("Próxima fase" if next_level else "Nível máximo", 11, PURPLE),
            title(f'{int(journey["progress"] * 100)}%', 15),
        ]),
    ], LAVENDER)

    badge_icons = {
        "Primeiros passos": ft.Icons.PETS,
        "Ao luar": ft.Icons.DARK_MODE_ROUNDED,
        "Constelação": ft.Icons.AUTO_AWESOME,
        "Mente curiosa": ft.Icons.BOOK_OUTLINED,
        "Ritual de foco": ft.Icons.TIMER_OUTLINED,
        "Brilho lunar": ft.Icons.EMOJI_EVENTS,
    }
    badge_colors = [(LAVENDER, PURPLE), (GOLD_BG, GOLD_TEXT), (PINK, PINK_TEXT),
                    (GREEN, GREEN_TEXT), ("#E1E8F2", "#7188A3"), (GOLD_BG, GOLD_TEXT)]
    medals = []
    for i, badge in enumerate(badges):
        earned = badge["unlocked"]
        bg, fg = badge_colors[i % len(badge_colors)]
        medals.append(ft.Container(
            tooltip=f'{badge["name"]} — {badge["description"]}',
            content=ft.Column(spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ft.Container(width=39, height=39, padding=2, border_radius=22,
                    bgcolor="#D5B980" if earned else "#E7E0DB",
                    content=ft.Container(border_radius=22, bgcolor=bg if earned else "#F2EEE9",
                        alignment=ft.Alignment.CENTER, content=ft.Icon(
                            badge_icons.get(badge["name"], ft.Icons.STAR_ROUNDED),
                            size=20, color=fg if earned else "#AFA4B1"))),
                    ft.Icon(ft.Icons.CHECK if earned else ft.Icons.LOCK_OUTLINE,
                            size=12, color=GOLD_TEXT if earned else "#AFA4B1")]),
        ))
    collection = card([
        ft.Row(controls=[ft.Container(expand=True, content=title("Minhas estrelinhas", 19)),
                         title(f"{unlocked}/{len(badges)}", 16)]),
        ft.Row(spacing=6, wrap=True, alignment=ft.MainAxisAlignment.CENTER, controls=medals),
        progress_bar(unlocked / max(len(badges), 1), "#A894BB", "#EEE7F1"),
        note(f'{wardrobe["unlocked_count"]} de {len(wardrobe["items"])} acessórios desbloqueados.'),
        note("Explore sua coleção nos atalhos abaixo.", 11),
    ])

    # A privacidade precisa continuar sendo o último controle:
    # o main.py insere os quatro atalhos extras imediatamente antes dele.
    privacy = ft.Container(bgcolor=GREEN, border_radius=20, padding=14,
        content=ft.Row(spacing=10, controls=[
            ft.Icon(ft.Icons.LOCK_OUTLINE, color=GREEN_TEXT, size=22),
            note("Seus registros ficam neste dispositivo. Você pode exportar uma cópia em Meus dados.",
                 12, GREEN_TEXT, expand=True),
        ]))
    return ft.Column(expand=True, spacing=12, scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Row(controls=[ft.Column(expand=True, spacing=3, controls=[
                title("Meu perfil", 30), note("Seu cantinho no Lunary.", 13)]),
                ft.Icon(ft.Icons.AUTO_AWESOME, size=27, color="#C9A665")]),
            identity,
            lunar_card,
            ft.Row(spacing=10, controls=[
                metric(duration_label(journey["total"]), "Tempo acumulado", ft.Icons.ACCESS_TIME, GREEN, GREEN_TEXT),
                metric(f"{streak} {'dia' if streak == 1 else 'dias'}", "Minha sequência", ft.Icons.LOCAL_FIRE_DEPARTMENT, PINK, PINK_TEXT),
            ]),
            collection,
            title("Minha organização", 22),
            menu_card("Minhas matérias", "Organize suas disciplinas", ft.Icons.BOOK_OUTLINED, on_subjects),
            menu_card("Minhas metas", "Meta diária: " + duration_label(settings["daily_goal_minutes"] * 60), ft.Icons.TRACK_CHANGES, on_goals),
            privacy,
        ])


# ==========================
# TELA DE METAS
# ==========================
def goals_view(page: ft.Page, on_back):
    register_font(page)
    selected_minutes = get_settings()["daily_goal_minutes"]
    saved_minutes = selected_minutes
    goal_text = title("", 38, GOLD_TEXT)
    percentage_text = title("0%", 22, GREEN_TEXT)
    studied_text = note("", 13, GREEN_TEXT)
    motivation = note("", 13, PURPLE, expand=True)
    message = note("", 12, PURPLE, visible=False, text_align=ft.TextAlign.CENTER)
    bar = progress_bar(0, "#91AD8A", "#D5E0D0")
    presets = ft.Row(spacing=5)

    def show_message(value, error=False):
        message.value = value
        message.visible = bool(value)
        message.color = ERROR if error else PURPLE

    def refresh_preview():
        seconds = get_today_duration()
        goal_seconds = selected_minutes * 60
        fraction = min(seconds / goal_seconds, 1)
        goal_text.value = duration_label(goal_seconds)
        percentage_text.value = f"{int(fraction * 100)}%"
        bar.value = fraction
        studied_text.value = f"{duration_label(seconds)} de {duration_label(goal_seconds)}"
        motivation.value = ("Você atingiu essa meta hoje! Aproveite para descansar."
                            if fraction >= 1 else "Cada pequeno passo conta. Estude no seu próprio ritmo.")
        render_presets()

    async def change_goal(value):
        nonlocal selected_minutes
        selected_minutes = max(MIN_GOAL, min(MAX_GOAL, int(round(value / 15)) * 15))
        slider.value = selected_minutes
        show_message("Salve para aplicar sua nova meta." if selected_minutes != saved_minutes else "")
        refresh_preview()
        page.update()

    async def slider_changed(e):
        await change_goal(e.control.value)

    slider = ft.Slider(min=MIN_GOAL, max=MAX_GOAL,
        divisions=(MAX_GOAL - MIN_GOAL) // 15, value=selected_minutes,
        active_color="#C8A361", inactive_color="#EEDDBB", on_change=slider_changed)

    def preset_handler(minutes):
        async def handler(e):
            await change_goal(minutes)
        return handler

    def render_presets():
        presets.controls = [ft.Container(expand=True, padding=9, border_radius=14,
            bgcolor=GOLD_TEXT if value == selected_minutes else WHITE,
            alignment=ft.Alignment.CENTER, on_click=preset_handler(value),
            content=title(label, 13, WHITE if value == selected_minutes else GOLD_TEXT))
            for value, label in [(30, "30 min"), (60, "1h"), (120, "2h"), (240, "4h")]]

    async def save_goal(e):
        nonlocal saved_minutes
        try:
            save_daily_goal(selected_minutes)
            saved_minutes = selected_minutes
            show_message("Sua meta foi salva com sucesso!")
            refresh_preview()
        except ValueError as exc:
            show_message(str(exc), True)
        except sqlite3.Error:
            show_message("Não foi possível salvar sua meta.", True)
        page.update()

    refresh_preview()
    return ft.Column(expand=True, spacing=12, scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Row(spacing=4, controls=[ft.IconButton(icon=ft.Icons.CHEVRON_LEFT,
                icon_color=PURPLE, on_click=on_back, tooltip="Voltar"),
                ft.Container(expand=True, content=title("Minhas metas", 29))]),
            note("Evolua no seu próprio ritmo.", 13),
            card([
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
                    icon_box(ft.Icons.STAR_OUTLINE, WHITE, GOLD_TEXT, 48)]),
                note("Minha meta diária", 15, GOLD_TEXT, text_align=ft.TextAlign.CENTER),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[goal_text]),
                slider,
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    note(duration_label(MIN_GOAL * 60), 11, GOLD_TEXT),
                    note(duration_label(MAX_GOAL * 60), 11, GOLD_TEXT)]),
                presets,
            ], GOLD_BG),
            card([ft.Row(controls=[ft.Container(expand=True, content=title("Progresso de hoje", 20, GREEN_TEXT)),
                                    percentage_text]), bar, studied_text,
                  note("Prévia da meta selecionada", 11, GREEN_TEXT)], GREEN),
            primary_button("Salvar minha meta", save_goal), message,
            ft.Container(bgcolor=LAVENDER, border_radius=25, padding=12,
                content=ft.Row(spacing=12, controls=[animated_luna(size=86), motivation])),
        ])