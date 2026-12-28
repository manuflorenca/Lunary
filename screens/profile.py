# LUNARY_I18N_V1
from services.i18n import tr, verbatim
import asyncio
import sqlite3
from contextlib import closing
from io import BytesIO
from pathlib import Path

import flet as ft
from services.achievement_art import badge_image, phase_image

from components.animated_luna import animated_luna
from services.settings import (
    get_settings, validate_name, save_daily_goal, MIN_GOAL, MAX_GOAL,
)
from services.database import get_connection, get_today_duration, get_streak
from services.statistics import duration_label
from services.universe import get_universe
from services.lunar_collection import equip_title
from services.wardrobe import get_wardrobe

# Identidade visual do Lunary
PURPLE = "#79588F"
DEEP_PURPLE = "#493253"
LAVENDER = "#EDE0F2"
CREAM = "#F8F2F1"
WHITE = "#FFFCF9"
MUTED = "#71637A"
GREEN = "#DDE5D8"
GREEN_TEXT = "#526E50"
PINK = "#F2DEE5"
PINK_TEXT = "#965F60"
GOLD = "#F4D38E"
GOLD_BG = "#FFF5DE"
GOLD_TEXT = "#826339"
ERROR = "#AD6262"

PHOTO_LIMIT = 15 * 1024 * 1024
PHOTO_SIZE = 512


# ==========================
# FOTO DE PERFIL LOCAL
# ==========================

# LUNARY_DARKMODE_TELAS_V1
from styles.appearance import get_palette as _get_lunary_palette
from styles.premium import (
    STUDY_STREAK_ICON, STUDY_TIME_ICON, metric_tile, page_heading, surface_border,
)

_theme_dark = False
_theme_palette = _get_lunary_palette(False)
_light_colors = {'PURPLE': '#79588F', 'DEEP_PURPLE': '#493253', 'LAVENDER': '#EDE0F2', 'CREAM': '#F8F2F1', 'WHITE': '#FFFCF9', 'MUTED': '#71637A', 'GREEN': '#DDE5D8', 'GREEN_TEXT': '#526E50', 'PINK': '#F2DEE5', 'PINK_TEXT': '#965F60', 'GOLD': '#F4D38E', 'GOLD_BG': '#FFF5DE', 'GOLD_TEXT': '#826339', 'ERROR': '#AD6262'}
_palette_fields = {'PURPLE': 'accent', 'DEEP_PURPLE': 'text', 'LAVENDER': 'lavender', 'CREAM': 'background', 'WHITE': 'surface', 'MUTED': 'muted', 'GREEN': 'green', 'GREEN_TEXT': 'green_text', 'PINK': 'pink', 'PINK_TEXT': 'pink_text', 'GOLD': 'gold_text', 'GOLD_BG': 'gold_surface', 'GOLD_TEXT': 'gold_text', 'ERROR': 'pink_text'}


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
        return '#211B2B' if luminance > .22 else '#F4EDF7'
    except (ValueError, TypeError, IndexError):
        return _theme_palette.text


def ensure_photo_table(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS profile_photo (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            image BLOB NOT NULL
        )
    """)


def get_profile_photo():
    with closing(get_connection()) as db:
        try:
            row = db.execute(
                "SELECT image FROM profile_photo WHERE id = 1"
            ).fetchone()
        except sqlite3.OperationalError:
            return None
        return bytes(row[0]) if row else None


def save_profile(name, photo):
    name = validate_name(name)
    # Nome e foto são gravados na mesma transação.
    with closing(get_connection()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        ensure_photo_table(db)
        db.execute("UPDATE app_settings SET display_name = ? WHERE id = 1", (name,))
        if photo is None:
            db.execute("DELETE FROM profile_photo WHERE id = 1")
        else:
            db.execute("""
                INSERT INTO profile_photo (id, image) VALUES (1, ?)
                ON CONFLICT(id) DO UPDATE SET image = excluded.image
            """, (photo,))
    return name


def prepare_photo(raw):
    from PIL import Image, ImageOps, UnidentifiedImageError

    if not isinstance(raw, (bytes, bytearray)) or not raw or len(raw) > PHOTO_LIMIT:
        raise ValueError("Escolha uma imagem de até 15 MB.")
    try:
        with Image.open(BytesIO(raw)) as probe:
            if probe.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Escolha uma imagem JPG, PNG ou WebP.")
            if (
                probe.width <= 0
                or probe.height <= 0
                or probe.width > 12_000
                or probe.height > 12_000
                or probe.width * probe.height > 25_000_000
            ):
                raise ValueError("A imagem é muito grande. Escolha uma menor.")
            probe.verify()
        with Image.open(BytesIO(raw)) as source:
            if source.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Escolha uma imagem JPG, PNG ou WebP.")
            oriented = ImageOps.exif_transpose(source).convert("RGBA")
            square = ImageOps.fit(oriented, (PHOTO_SIZE, PHOTO_SIZE),
                                  method=Image.Resampling.LANCZOS)
            # Fundo neutro para imagens transparentes; sem metadados EXIF.
            result = Image.new("RGB", square.size, CREAM)
            result.paste(square, mask=square.getchannel("A"))
            output = BytesIO()
            result.save(output, format="JPEG", quality=90, optimize=True)
            return output.getvalue()
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError, RuntimeError) as exc:
        raise ValueError("Não foi possível abrir essa imagem.") from exc


def read_selected_photo(file):
    import os, stat
    size = getattr(file, "size", None)
    if size is not None and size > PHOTO_LIMIT:
        raise ValueError("Escolha uma imagem de até 15 MB.")
    raw = getattr(file, "bytes", None)
    path = getattr(file, "path", None)
    if raw is None and path:
        target = Path(path)
        try:
            st = os.lstat(target)
        except OSError as exc:
            raise ValueError("Não foi possível abrir essa imagem.") from exc
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise ValueError("Não foi possível abrir essa imagem.")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(target, flags)
        try:
            stream = os.fdopen(fd, "rb")
        except Exception:
            os.close(fd)
            raise
        with stream:
            raw = stream.read(PHOTO_LIMIT + 1)
    return prepare_photo(raw)


def register_font(page):
    fonts = dict(page.fonts or {})
    if fonts.get("Fredoka") != "fonts/Fredoka.ttf":
        fonts["Fredoka"] = "fonts/Fredoka.ttf"
        page.fonts = fonts


def title(value, size=20, color=None, **kwargs):
    if color is None:
        color = PURPLE
    return ft.Text(tr(value), size=size, color=color,
                   font_family="Fredoka", weight=ft.FontWeight.BOLD, **kwargs)


def note(value, size=12, color=None, **kwargs):
    if color is None:
        color = MUTED
    return ft.Text(tr(value), size=size, color=color, **kwargs)


def column(controls, spacing=10):
    return ft.Column(controls=controls, spacing=spacing,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def card(controls, background=None, padding=15):
    if background is None:
        background = WHITE
    return ft.Container(bgcolor=background, border_radius=26,
                        padding=padding, content=column(controls))


def icon_box(icon, bg=None, fg=None, size=44):
    if bg is None:
        bg = LAVENDER
    if fg is None:
        fg = PURPLE
    return ft.Container(width=size, height=size, border_radius=16,
                        bgcolor=bg, alignment=ft.Alignment.CENTER,
                        content=ft.Icon(icon, size=22, color=fg))


def progress_bar(value, color=None, background=None):
    if color is None:
        color = PURPLE
    if background is None:
        background = LAVENDER
    return ft.ProgressBar(value=max(0, min(1, value)), height=9,
                          bar_height=9, border_radius=12, track_gap=0,
                          color=color, bgcolor=background)


def primary_button(label, action):
    return ft.Container(bgcolor=PURPLE, border_radius=22, padding=14,
        alignment=ft.Alignment.CENTER, on_click=action,
        content=title(label, 16, _button_ink(), text_align=ft.TextAlign.CENTER))


# O main.py usa esta função para inserir atalhos extras.
def menu_card(title_text, subtitle, icon, action):
    return ft.Container(bgcolor=WHITE, border_radius=16, padding=11, on_click=action,
                        border=surface_border(_theme_palette),
        content=ft.Row(spacing=10, controls=[
            ft.Icon(icon, size=20, color=PURPLE),
            ft.Column(expand=True, spacing=3, controls=[
                title(title_text, 16, DEEP_PURPLE), note(subtitle, 11)]),
            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=17, color=PURPLE),
        ]))


def avatar(name, photo, size=134):
    initial = (name.strip() or "Estudante")[0].upper()
    fallback = ft.Container(bgcolor=_shade('#E5D7ED', '#403452'), alignment=ft.Alignment.CENTER,
                            content=title(initial, int(size * .48), DEEP_PURPLE))
    inside = (ft.Image(src=photo, width=size-8, height=size-8,
                       fit=ft.BoxFit.COVER, error_content=fallback)
              if photo else fallback)
    return ft.Container(width=size, height=size, border_radius=size/2,
        bgcolor=WHITE, padding=4, content=ft.Container(
            border_radius=size/2, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            bgcolor=_shade('#E5D7ED', '#403452'), alignment=ft.Alignment.CENTER, content=inside))


# ==========================
# TELA DE PERFIL
# ==========================
def profile_view(page: ft.Page, on_subjects, on_goals):
    _set_screen_palette(page)
    register_font(page)
    settings = get_settings()
    journey = get_universe()
    wardrobe = get_wardrobe()
    level_index = journey["level_index"]
    badges = journey["badges"]
    unlocked = sum(bool(badge["unlocked"]) for badge in badges)
    streak = get_streak()
    photo = get_profile_photo()
    profile_name = title(verbatim(settings["display_name"]) if settings["display_name"] else tr("Estudante"), 23,
                         DEEP_PURPLE)
    saved_message = note("", 12, GREEN_TEXT, visible=False,
                         text_align=ft.TextAlign.CENTER)
    portrait_size = 66 if (getattr(page, 'width', None) or 390) < 355 else 80
    portrait = ft.Container(alignment=ft.Alignment.CENTER,
                            content=avatar(profile_name.value, photo, portrait_size))

    async def edit_profile(e):
        nonlocal photo
        draft_photo = photo
        busy = False
        field = ft.TextField(label=tr("Como podemos chamar você?"),
            value=get_settings()["display_name"], max_length=40,
            color=DEEP_PURPLE, filled=True, fill_color=_shade('#F8F4FA', '#3C3048'),
            border=ft.OutlineInputBorder(border_radius=16,
                side=ft.BorderSide(width=1, color=_shade('#DFD5E8', '#60536E'))))
        preview = ft.Container(alignment=ft.Alignment.CENTER,
                               content=avatar(field.value or "", draft_photo, 112))
        error = note("", color=ERROR, visible=False)

        def refresh_preview():
            preview.content = avatar(field.value or "", draft_photo, 112)
            remove_button.visible = draft_photo is not None

        async def changed(e):
            if not draft_photo:
                refresh_preview()
                page.update()

        field.on_change = changed

        def set_busy(value):
            nonlocal busy
            busy = value
            choose_button.disabled = value
            remove_button.disabled = value
            save_button.disabled = value
            cancel_button.disabled = value

        async def choose(e):
            nonlocal draft_photo
            if busy:
                return
            set_busy(True)
            error.visible = False
            page.update()
            try:
                files = await ft.FilePicker().pick_files(
                    dialog_title="Escolha sua foto de perfil",
                    allow_multiple=False, with_data=True,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["jpg", "jpeg", "png", "webp"])
                if files:
                    draft_photo = await asyncio.to_thread(read_selected_photo, files[0])
                    refresh_preview()
            except Exception as exc:
                error.value = (tr(str(exc) if isinstance(exc, ValueError)
                               else "Não foi possível selecionar a foto. Tente novamente."))
                error.visible = True
            finally:
                set_busy(False)
                page.update()

        async def remove(e):
            nonlocal draft_photo
            if busy:
                return
            draft_photo = None
            error.visible = False
            refresh_preview()
            page.update()

        async def cancel(e):
            if not busy:
                page.pop_dialog()

        async def save(e):
            nonlocal photo
            if busy:
                return
            set_busy(True)
            try:
                name = save_profile(field.value or "", draft_photo)
            except (ValueError, sqlite3.Error) as exc:
                error.value = (tr(str(exc) if isinstance(exc, ValueError)
                               else "Não foi possível salvar seu perfil."))
                error.visible = True
                set_busy(False)
                page.update()
                return
            photo = draft_photo
            profile_name.value = name or tr("Estudante")
            portrait.content = avatar(profile_name.value, photo, portrait_size)
            saved_message.value = tr("Seu perfil foi atualizado!")
            saved_message.visible = True
            page.pop_dialog()
            page.update()

        choose_button = ft.TextButton(tr("Escolher foto"), icon=ft.Icons.PHOTO_LIBRARY_OUTLINED,
                                      on_click=choose)
        remove_button = ft.TextButton(tr("Remover foto"), on_click=remove,
                                      visible=draft_photo is not None)
        cancel_button = ft.TextButton(tr("Cancelar"), on_click=cancel)
        save_button = ft.TextButton(tr("Salvar"), on_click=save)
        page.show_dialog(ft.AlertDialog(modal=True, bgcolor=CREAM,
            title=title("Editar perfil", 24),
            content=ft.Container(width=270, content=ft.Column(
                tight=True, spacing=10, scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                    preview,
                    ft.Row(wrap=True, alignment=ft.MainAxisAlignment.CENTER,
                           controls=[choose_button, remove_button]),
                    note("JPG, PNG ou WebP · até 15 MB", 11, text_align=ft.TextAlign.CENTER),
                    field, error,
                    note("A foto é salva somente neste dispositivo.", 11,
                         text_align=ft.TextAlign.CENTER),
                ])), actions=[cancel_button, save_button]))

    selected = note(tr(journey['titles'].get(journey['title'], 'Sem título')), 14, PURPLE)

    def choose_title(key):
        async def save(e):
            try:
                equip_title(key)
            except (ValueError, sqlite3.Error):
                page.pop_dialog()
                page.update()
                return
            selected.value = tr(journey['titles'].get(key, 'Sem título'))
            page.pop_dialog()
            page.update()
        return save

    async def open_titles(e):
        choices = {'': 'Sem título', **journey['titles']}
        page.show_dialog(ft.AlertDialog(title=title('Título do perfil', 21), scrollable=True,
            content=ft.Column(tight=True, controls=[
                note('Ganhe títulos com as insígnias da Luna.', 13),
                *[ft.TextButton(tr(label), on_click=choose_title(key)) for key, label in choices.items()]]),
            actions=[ft.TextButton(tr('Fechar'), on_click=lambda e: page.pop_dialog())]))

    identity = ft.Column(spacing=7, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        ft.Row(spacing=9, controls=[
            portrait,
            ft.Column(expand=True, spacing=4, controls=[
                profile_name, selected,
                ft.Container(border_radius=13, bgcolor=LAVENDER, on_click=open_titles,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=7),
                    content=ft.Row(tight=True, spacing=3, controls=[
                        ft.Text(tr("Título do perfil"), size=12, color=DEEP_PURPLE),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT, color=PURPLE, size=14),
                    ])),
            ]),
            ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, icon_color=PURPLE, icon_size=18,
                          bgcolor=LAVENDER, width=44, height=44,
                          tooltip=tr("Editar perfil"), on_click=edit_profile),
        ]),
        saved_message,
        ft.Divider(color=_theme_palette.track, height=9),
    ])

    next_level = journey["next_level"]
    remaining_text = (f'Faltam {duration_label(journey["remaining"])} para {next_level["name"]}.'
                      if next_level else "Você chegou à Lua cheia!")
    level_bar = progress_bar(journey["progress"], _theme_palette.progress, CREAM)
    level_bar.height = level_bar.bar_height = 5
    lunar_card = card([
        ft.Text(tr(f"MINHA JORNADA · NÍVEL {level_index + 1}"), size=11, color=PURPLE),
        ft.Row(spacing=10, controls=[
            ft.Container(width=51, height=51, bgcolor=WHITE, border_radius=16,
                         alignment=ft.Alignment.CENTER, content=phase_image(level_index, 45)),
            ft.Column(expand=True, spacing=3, controls=[
                title(journey["level"]["name"], 21, DEEP_PURPLE), note(remaining_text, 11)]),
        ]),
        ft.Row(spacing=8, controls=[
            ft.Container(expand=True, content=level_bar),
            note(f'{int(journey["progress"] * 100)}%', 12, PURPLE)]),
        note("Próxima fase" if next_level else "Nível máximo", 11, PURPLE),
    ], LAVENDER, padding=13)
    lunar_card.border = surface_border(_theme_palette)
    lunar_card.border_radius = 20

    medals = []
    for badge in badges[:5]:
        earned = badge['unlocked']
        medals.append(ft.Container(tooltip=tr(f'{badge["name"]} — {badge["description"]}'),
            content=ft.Column(spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[badge_image(badge, 43),
                    ft.Icon(ft.Icons.CHECK if earned else ft.Icons.LOCK_OUTLINE,
                            size=12, color=GOLD_TEXT if earned else _shade('#AFA4B1', '#C0B2CA'))])))
    collection = card([
        ft.Row(controls=[ft.Container(expand=True, content=title("Minhas estrelinhas", 19)),
                         title(f"{unlocked}/{len(badges)}", 16)]),
        ft.Row(spacing=6, wrap=True, alignment=ft.MainAxisAlignment.CENTER, controls=medals),
        progress_bar(unlocked / max(len(badges), 1), _shade('#A894BB', '#C8A3E0'), _shade('#EBE1EC', '#504159')),
        note(f'{wardrobe["unlocked_count"]} de {len(wardrobe["items"])} acessórios desbloqueados.'),
        note("Explore sua coleção nos atalhos abaixo.", 11)])

    # O main.py insere os atalhos extras antes do último controle.
    privacy = ft.Container(bgcolor=GREEN, border_radius=20, padding=14,
        content=ft.Row(spacing=10, controls=[
            ft.Icon(ft.Icons.LOCK_OUTLINE, color=GREEN_TEXT, size=22),
            note("Seus registros e sua foto ficam neste dispositivo. Exporte seus registros em Meus dados.",
                 12, GREEN_TEXT, expand=True)]))
    return ft.Column(expand=True, spacing=12, scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            page_heading(title("Meu perfil", 27, DEEP_PURPLE), _theme_palette, _theme_dark),
            identity, lunar_card,
            ft.Row(spacing=8, intrinsic_height=True, controls=[
                metric_tile(STUDY_TIME_ICON, title(duration_label(journey["total"]), 20),
                            note("Tempo acumulado", 12), _theme_palette,
                            _shade("#F4F6F1", "#303930"), GREEN_TEXT),
                metric_tile(STUDY_STREAK_ICON, title(f"{streak} {'dia' if streak == 1 else 'dias'}", 20),
                            note("Minha sequência", 12), _theme_palette,
                            _shade("#F8EFF1", "#41313E"), PINK_TEXT),
            ]),
            collection, title("Minha organização", 22),
            menu_card("Minhas matérias", "Organize suas disciplinas", ft.Icons.BOOK_OUTLINED, on_subjects),
            menu_card("Minhas metas", "Meta diária: " + duration_label(settings["daily_goal_minutes"] * 60), ft.Icons.TRACK_CHANGES, on_goals),
            privacy])


# ==========================
# TELA DE METAS (PRESERVADA)
# ==========================
def goals_view(page: ft.Page, on_back, on_saved=None):
    _set_screen_palette(page)
    register_font(page)
    selected_minutes = get_settings()["daily_goal_minutes"]
    saved_minutes = selected_minutes
    goal_text = title("", 38, GOLD_TEXT)
    percentage_text = title("0%", 22, GREEN_TEXT)
    studied_text = note("", 13, GREEN_TEXT)
    motivation = note("", 13, PURPLE, expand=True)
    message = note("", 12, PURPLE, visible=False, text_align=ft.TextAlign.CENTER)
    bar = progress_bar(0, _shade('#91AD8A', '#B3D0AE'), _shade('#D5E0D0', '#40554A'))
    presets = ft.Row(spacing=5)

    def show_message(value, error=False):
        message.value = tr(value)
        message.visible = bool(value)
        message.color = ERROR if error else PURPLE

    def refresh_preview():
        seconds = get_today_duration()
        goal_seconds = selected_minutes * 60
        fraction = min(seconds / goal_seconds, 1)
        goal_text.value = duration_label(goal_seconds)
        percentage_text.value = f"{int(fraction * 100)}%"
        bar.value = fraction
        studied_text.value = tr(f"{duration_label(seconds)} de {duration_label(goal_seconds)}")
        motivation.value = (tr("Você atingiu essa meta hoje! Aproveite para descansar."
                            if fraction >= 1 else "Cada pequeno passo conta. Estude no seu próprio ritmo."))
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
        active_color=_shade('#C8A361', '#E2BD75'), inactive_color=_shade('#EEDDBB', '#5C4D38'), on_change=slider_changed)

    def preset_handler(minutes):
        async def handler(e):
            await change_goal(minutes)
        return handler

    def render_presets():
        presets.controls = [ft.Container(expand=True, padding=9, border_radius=14,
            bgcolor=GOLD_TEXT if value == selected_minutes else WHITE,
            alignment=ft.Alignment.CENTER, on_click=preset_handler(value),
            content=title(label, 13, _button_ink() if value == selected_minutes else GOLD_TEXT))
            for value, label in [(30, "30 min"), (60, "1h"), (120, "2h"), (240, "4h")]]

    async def save_goal(e):
        nonlocal saved_minutes
        try:
            save_daily_goal(selected_minutes)
            saved_minutes = selected_minutes
            show_message("Sua meta foi salva com sucesso!")
            refresh_preview()
            if on_saved is not None:
                on_saved()
        except ValueError as exc:
            show_message(str(exc), True)
        except sqlite3.Error:
            show_message("Não foi possível salvar sua meta.", True)
        page.update()

    refresh_preview()
    return ft.Column(expand=True, spacing=12, scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Row(spacing=4, controls=[ft.IconButton(icon=ft.Icons.CHEVRON_LEFT,
                icon_color=PURPLE, on_click=on_back, tooltip=tr("Voltar")),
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
                    note(duration_label(MAX_GOAL * 60), 11, GOLD_TEXT)]), presets,
            ], GOLD_BG),
            card([ft.Row(controls=[ft.Container(expand=True, content=title("Progresso de hoje", 20, GREEN_TEXT)),
                                    percentage_text]), bar, studied_text,
                  note("Prévia da meta selecionada", 11, GREEN_TEXT)], GREEN),
            primary_button("Salvar minha meta", save_goal), message,
            ft.Container(bgcolor=LAVENDER, border_radius=25, padding=12,
                content=ft.Row(spacing=12, controls=[animated_luna(size=86), motivation])),
        ])