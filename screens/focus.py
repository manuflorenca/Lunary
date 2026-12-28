# LUNARY_I18N_LIVE_V1
# LUNARY_BOW_V1
# LUNARY_TEMPERAMENTO_V1
# LUNARY_MOBILE_V1

# LUNARY_I18N_V1
from services.i18n import tr, LiveTranslations
import asyncio
import sqlite3
from datetime import datetime, timedelta

import flet as ft
from services.luna_accessories import dressed_src
from services.wardrobe import get_equipped_accessory, get_wardrobe
from services.ambient import AmbientSounds
from services.luna_mood import set_live_progress
from styles.appearance import get_palette
from styles.premium import room_art, room_fade, room_source

from services.timer import FocusState, StudyTimer, suspend_inclusive_clock
from services.pomodoro import PomodoroCycle
from services.recovery import (
    CHECKPOINT_SECONDS, start_checkpoint, checkpoint, finish_checkpoint,
)
from services.diagnostics import record_event
from services.celebrations import snapshot, celebrate_new

from services.subjects import (
    list_subjects,
    get_subject_name,
)

from services.preferences import (
    get_preferences,
    save_preference,
)

_DEFAULT_GET_WARDROBE = get_wardrobe


# ==========================
# IDENTIDADE VISUAL
# ==========================

PURPLE = "#79588F"
DEEP_PURPLE = "#493253"
LAVENDER = "#EDE0F2"

GREEN = "#DDE5D8"
GREEN_TEXT = "#526E50"

GOLD = "#F4D38E"
GOLD_TEXT = "#826339"
CREAM_GOLD = "#FFF5DE"

MUTED = "#71637A"
WHITE = "#FFFCF9"

TITLE_FONT = "Fredoka"

LUNA_SIZE = 250
SCENE_HEIGHT = 188


def cozy_title(text, size=20, color=PURPLE):

    return ft.Text(
        tr(text),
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

def completion_sound(mode, natural=True):
    """Pomodoro phases and Continuous sessions with a target duration alert on natural completion."""
    return natural and mode in ("Pomodoro", "Contínuo")


def resolve_restored_subject(restored_sid, restored_name, active_items, all_items_loader):
    """Resolve a matéria de uma sessão restaurada sem nunca falhar nem trocar indevidamente.

    Prioridade:
    1. Matéria ativa no SQLite (reflete renomeações e cor atualizadas).
    2. Matéria arquivada no SQLite (preserva ID e nome originais sem reatribuir).
    3. Snapshot salvo no registro de recuperação (matéria excluída ou versão anterior).
    4. Fallback seguro somente quando nem ID nem nome existem.
    """
    active_list = list(active_items or [])
    clean_sid = restored_sid if isinstance(restored_sid, str) and restored_sid.strip() else None
    clean_name = restored_name.strip() if isinstance(restored_name, str) and restored_name.strip() else ""

    if clean_sid:
        for item in active_list:
            if item.get("id") == clean_sid:
                return clean_sid, clean_sid, None, "active"
        all_items = []
        if callable(all_items_loader):
            try:
                all_items = list(all_items_loader() or [])
            except (sqlite3.Error, ValueError, TypeError):
                all_items = []
        for item in all_items:
            if item.get("id") == clean_sid:
                fallback = {
                    "id": clean_sid,
                    "name": item.get("name") or clean_name or tr("Matéria anterior"),
                    "color": item.get("color") or PURPLE,
                }
                return clean_sid, clean_sid, fallback, "archived"
        fallback = {
            "id": clean_sid,
            "name": clean_name or tr("Matéria anterior"),
            "color": PURPLE,
        }
        return clean_sid, clean_sid, fallback, "snapshot"

    if clean_name:
        key = " ".join(clean_name.split()).casefold()
        for item in active_list:
            if " ".join(str(item.get("name", "")).split()).casefold() == key:
                return item["id"], item["id"], None, "active_by_name"
        fallback = {"id": None, "name": clean_name, "color": PURPLE}
        return None, None, fallback, "name_only"

    if active_list:
        first_id = active_list[0]["id"]
        return first_id, first_id, None, "default"

    return None, None, None, "empty"


def focus_view(page: ft.Page, on_saved=None, alerts=None, ambient=None, ads=None, focus_visible=None, on_tick=None):
    live = LiveTranslations()

    def cozy_title(text, size=20, color=PURPLE):

        return live.make(ft.Text, 'value', 
            live.source(text),
            font_family=TITLE_FONT,
            size=size,
            weight=ft.FontWeight.BOLD,
            color=color,
        )


    fonts = dict(page.fonts or {})
    fonts[TITLE_FONT] = "fonts/Fredoka.ttf"
    page.fonts = fonts

    dark_enabled = False
    palette = get_palette(False)

    # LUNARY_SOUNDS_V1
    if ambient is None:
        ambient = AmbientSounds(page)
    mobile_background = alerts is not None and alerts.native.supported
    timer = StudyTimer(clock=suspend_inclusive_clock() if mobile_background else None)
    ads_foreground = True
    background = False

    mode = "Pomodoro"

    preferences = get_preferences()

    config = {
        key: preferences[key]
        for key in ["focus", "short", "long", "cycles", "continuous"]
    }

    cycle = None
    active = False
    phase_started = False
    recovery_id = None
    subject_id = None
    selected_subject = None
    subject_items = []
    restored_subject_fallback = None
    restored_limit = None

    task_id = 0
    pending = None
    settings_open = False
    continuous_finished = False

    ad_session_seconds = 0
    ad_completion_seconds = 0

    expression = "default"
    motion_tick = 0
    last_night = None

    # ==========================
    # EXPRESSÕES DA LUNA
    # ==========================

    expressions = {
        "default": "luna/luna_idle.webp",
        "studying": "luna/luna_studying_animated.webp",
        "sleeping": "luna/luna_sleeping_animated.webp",
        "celebrating": "luna/luna_celebrating_animated.webp",
    }

    def read_accessory():
        try:
            if get_wardrobe is _DEFAULT_GET_WARDROBE:
                return get_equipped_accessory()
            return get_wardrobe()["equipped_item"]
        except (sqlite3.Error, KeyError, ValueError):
            return {"id": "none"}

    # Only the selected accessory, refreshed on every return from the wardrobe.
    accessory = read_accessory()
    luna_image = ft.Image(
        src=dressed_src(expressions["default"], accessory),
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

    luna_message = live.make(ft.Text, 'value', 
        live.source("Vamos focar juntinhos?"),
        size=13,
        color=DEEP_PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    def set_luna(new_expression, message):

        nonlocal expression
        nonlocal motion_tick

        expression = new_expression
        motion_tick = 0

        src = dressed_src(expressions.get(expression, expressions["default"]), accessory)
        if luna_image.src != src:
            luna_image.src = src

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

        live.set(luna_message, 'value', message)

    # ==========================
    # ELEMENTOS DECORATIVOS
    # ==========================

    room = room_art(is_night_time())
    room_overlay = ft.Container()

    def apply_sky():
        nonlocal last_night
        night = is_night_time()
        if (night, dark_enabled) == last_night:
            return False
        last_night = (night, dark_enabled)
        room.src = room_source(night)
        room_overlay.gradient = room_fade(LAVENDER, dark_enabled)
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

            try:

                while True:

                    changed = not background and apply_sky()

                    if changed:
                        try:
                            self.update()
                        except RuntimeError:
                            return

                    # O céu muda por horário, não por quadro da animação WebP.
                    await asyncio.sleep(30)

            except asyncio.CancelledError:

                return

    # ==========================
    # CENÁRIO ILUSTRADO
    # ==========================

    scene = LivingScene(
        height=SCENE_HEIGHT,

        content=ft.Stack(
            height=SCENE_HEIGHT,
            controls=[
                ft.Container(left=0, right=0, top=0, bottom=0, content=room),
                ft.Container(left=0, right=0, top=0, bottom=0, content=room_overlay),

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

    timer_text = cozy_title(
        "25:00",
        size=54,
        color=DEEP_PURPLE,
    )

    phase_text = live.make(ft.Text, 'value', 
        live.source("Tempo de foco"),
        size=15, weight=ft.FontWeight.BOLD,
        color=PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    status_text = live.make(ft.Text, 'value', 
        live.source("Tudo pronto para começar?"),
        size=14, weight=ft.FontWeight.BOLD,
        color=PURPLE,
        text_align=ft.TextAlign.CENTER,
    )

    cycle_text = live.make(ft.Text, 'value', 
        live.source(""),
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

    timer_text.text_align = ft.TextAlign.CENTER
    direction = ft.Text(size=13, text_align=ft.TextAlign.CENTER)
    progress = ft.ProgressRing(stroke_width=9, stroke_cap=ft.StrokeCap.ROUND,
                               track_gap=0, value=0, color=PURPLE, bgcolor=LAVENDER)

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

        button_text.text_align = ft.TextAlign.CENTER
        button = ft.Container(
            bgcolor=PURPLE if primary else WHITE,
            border_radius=22,
            padding=12,

            alignment=ft.Alignment.CENTER,
            on_click=action,

            content=ft.Row(
                spacing=7, wrap=True, run_spacing=2,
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
                    bgcolor=palette.lavender if selected else palette.surface,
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
                                bgcolor=item.get("color") or get_palette(False).lavender,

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
                                color=palette.text,
                                weight=ft.FontWeight.BOLD,
                                expand=True,
                            ),

                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE_OUTLINE
                                if selected
                                else ft.Icons.RADIO_BUTTON_UNCHECKED,

                                color=palette.accent,
                                size=20,
                            ),
                        ],
                    ),
                )
            )

        if not rows:

            rows.append(
                live.make(ft.Text, 'value', 
                    live.source("Crie uma matéria no Perfil."),
                    color=palette.muted,
                )
            )

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=palette.background,

            title=cozy_title(
                "Vamos estudar o quê?",
                size=23,
                color=palette.accent,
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

                live.make(ft.TextButton, 'content', 
                    live.source("Cancelar"),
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

                        live.make(ft.Text, 'value', 
                            live.source("O que vamos estudar?"),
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

        if item is None and restored_subject_fallback is not None:
            if restored_subject_fallback.get("id") == selected_subject:
                item = restored_subject_fallback

        if item:

            subject_display.value = item["name"]

            subject_dot.bgcolor = (
                item.get("color") or PURPLE
            )

            subject_dot.visible = True

        else:

            subject_display.value = tr("Selecionar matéria")
            subject_dot.visible = False

    def refresh_subjects():

        nonlocal subject_items
        nonlocal selected_subject

        if active:
            refresh_clock()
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

            live.set(status_text, 'value', "Nenhuma matéria ativa")

            set_luna(
                "default",
                "Crie ou restaure uma matéria no Perfil.",
            )

        elif status_text.value == tr("Nenhuma matéria ativa"):

            live.set(status_text, 'value', "Tudo pronto para começar?")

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

        if mode == "Contínuo":
            if active and restored_limit is not None:
                return restored_limit
            return config["continuous"] * 60

        if mode == "Livre":
            return None

        if cycle is not None:
            return cycle.current.seconds

        return config["focus"] * 60

    # ==========================
    # ATUALIZAR CONTAGEM
    # ==========================

    def get_focus_state():
        if not (active or continuous_finished or ad_completion_seconds or pending):
            return None
        target = phase_limit()
        elapsed = timer.elapsed()
        if pending:
            status = "Tentar salvar novamente"
        elif not active:
            status = "Concluir sessão"
            elapsed = target or ad_completion_seconds
        elif not timer.running and phase_started:
            status = "Pausado"
        elif phase_kind() in ("short", "long"):
            status = "Descansando" if timer.running else "Iniciar descanso"
        else:
            status = "Estudando" if timer.running else "Iniciar próximo foco"
        seconds = elapsed if target is None else max(0, target - elapsed)
        return FocusState(subject_display.value, mode, status, seconds, target, recovery_id)

    last_clock_layout = None

    def refresh_clock():
        nonlocal last_clock_layout

        target = phase_limit()
        elapsed = timer.elapsed()
        finished = mode == "Contínuo" and continuous_finished
        seconds = elapsed if target is None else max(0, target - elapsed)
        formatted = timer.format_time(0 if finished else seconds)
        if timer_text.value != formatted:
            timer_text.value = formatted
        # Leave room for both card margins and extra hour digits.
        width = getattr(page, "width", None) or 320
        layout_key = (width, len(formatted))
        if layout_key != last_clock_layout:
            last_clock_layout = layout_key
            diameter = max(144, min(244, width - 112))
            dial.width = dial.height = face.width = face.height = diameter
            progress.width = progress.height = diameter - 14
            available = diameter - 44
            timer_text.size = min(48, int(available / (0.72 * len(formatted))))
            phase_text.size = min(14, diameter / 16)
            direction.size = min(12, diameter / 18)
        show_progress = target is not None
        if progress.visible != show_progress:
            progress.visible = show_progress
        next_value = 1 if finished else (min(elapsed / target, 1) if target else 0)
        if progress.value != next_value:
            progress.value = next_value

    # ==========================
    # ATUALIZAR INTERFACE
    # ==========================

    banner_slot = ft.Container(
        visible=False,
        alignment=ft.Alignment.CENTER,
        padding=ft.Padding(left=0, right=0, top=16, bottom=16),
    )

    preparing_ads = False
    banner_failed = False
    banner_retry_at = 0
    banner_revision = None

    def ads_idle():
        return (
            ads is not None
            and ads.supported
            and focus_visible is not None
            and focus_visible()
            and not active
            and pending is None
            and recovery_id is None
            and not getattr(alerts, "alarm_busy", False)
            and not continuous_finished
            and not ad_completion_seconds
            and ads_foreground and not background
        )

    async def banner_error(e):
        nonlocal banner_failed, banner_retry_at

        if banner_slot.content is e.control:
            banner_failed = True
            banner_retry_at = asyncio.get_running_loop().time() + 30
            sync_banner()

            if focus_visible():
                page.update()

    def can_present_ad():
        return (
            ads is not None
            and ads.supported
            and ads.allowed
            and focus_visible is not None
            and focus_visible()
            and not active
            and pending is None
            and recovery_id is None
            and ads_foreground and not background
            and not getattr(alerts, "alarm_busy", False)
            and not preparing_ads
        )

    async def present_completed_ad(seconds):
        if seconds <= 0 or not can_present_ad():
            return

        if not ads.can_offer_interstitial(seconds):
            if not ads.interstitial_loaded:
                ads.preload_interstitial()
            return

        try:
            generation = task_id
            await ads.show_interstitial(seconds, lambda: generation == task_id and can_present_ad())
        except Exception as error:
            print("AdMob:", error)

    def banner_visible():
        return (
            ads is not None
            and ads.supported
            and focus_visible is not None
            and focus_visible()
            and ads_foreground and not background
            and not active
            and pending is None and recovery_id is None
            and (page.height or 0) >= 600
            and (page.width or 0) >= 368
        )

    def sync_banner():
        nonlocal banner_failed, banner_retry_at, banner_revision

        if ads is not None and ads.supported:
            if banner_revision != ads.privacy_revision:
                banner_revision = ads.privacy_revision
                banner_slot.content = None
                banner_failed = False

        if not banner_visible() or not ads.allowed:
            banner_slot.visible = False

            if ads is not None and not ads.allowed:
                banner_slot.content = None

            return

        if banner_failed:
            banner_slot.visible = False
            banner_slot.content = None
            return

        if banner_slot.content is None:
            try:
                banner_slot.content = ads.new_banner(on_error=banner_error)
            except Exception as error:
                banner_failed = True
                banner_retry_at = asyncio.get_running_loop().time() + 30
                print("AdMob banner:", error)

        banner_slot.visible = banner_slot.content is not None

    async def automatic_ads():
        nonlocal preparing_ads, banner_failed

        retry_at = 0

        try:
            while focus_visible is not None and focus_visible():
                if ads_foreground and not background:
                    if not ads.consent_ready and asyncio.get_running_loop().time() >= retry_at and ads_idle():
                        retry_at = asyncio.get_running_loop().time() + 60
                        preparing_ads = True
                        try:
                            await ads.prepare(can_present=ads_idle)
                        finally:
                            preparing_ads = False

                    if ads.allowed:
                        if banner_failed and asyncio.get_running_loop().time() >= banner_retry_at:
                            banner_failed = False
                        ads.preload_interstitial()

                    if not focus_visible():
                        return

                    old_content = banner_slot.content
                    old_visible = banner_slot.visible
                    sync_banner()
                    changed = (
                        old_content is not banner_slot.content
                        or old_visible != banner_slot.visible
                    )
                    if changed:
                        page.update()
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            print("AdMob automatic:", error)
        finally:
            preparing_ads = False

    def render():
        sync_banner()


        kind = phase_kind()

        is_break = kind in ["short", "long"]

        if kind == "short":

            card_color = palette.green
            accent = palette.green_text
            track = "#40584B" if dark_enabled else "#C0D1BA"

        elif kind == "long":

            card_color = palette.gold_surface
            accent = palette.gold_text
            track = palette.gold_track if dark_enabled else "#E7D5AB"

        else:

            card_color = palette.lavender
            accent = palette.accent
            track = palette.track if dark_enabled else "#D1C2DF"

        live.set(heading, 'value', "Hora de descansar"
            if is_break
            else "Hora de focar")

        heading.color = accent

        focus_card.bgcolor = card_color

        apply_sky()

        luna_message.color = accent

        progress.color = palette.accent
        progress.bgcolor = palette.track

        timer_text.color = accent
        clock_icon.color = accent
        clock_icon.icon = (ft.Icons.PAUSE_ROUNDED if active and phase_started and not timer.running
                           else ft.Icons.DARK_MODE_ROUNDED if is_break else ft.Icons.TIMER_OUTLINED)
        face.bgcolor = palette.surface
        face.border = ft.Border.all(2, palette.track) if kind == "free" else None
        direction.color = palette.muted
        live.set(direction, "value", "Tempo decorrido" if kind == "free" else "Tempo restante")
        phase_text.color = accent
        status_text.color = accent
        cycle_text.color = accent

        refresh_clock()

        live.set(phase_text, 'value', {
            "free": "Cronômetro livre",
            "focus": "Tempo de foco",
            "short": "Descanso curto",
            "long": "Descanso longo",
        }[kind])
        if mode == "Contínuo":
            live.set(phase_text, 'value', "Foco contínuo")

        # Indicadores dos ciclos

        cycle_text.visible = mode == "Pomodoro"
        cycle_dots.visible = mode == "Pomodoro"

        if cycle is not None:

            number = cycle.current.number
            count = cycle.cycles

            completed_focus = (
                number if is_break else number - 1
            )

            live.set(cycle_text, 'value', f"Descanso após foco {number} de {count}"
                if is_break
                else f"Foco {number} de {count}")

        else:

            number = 0
            completed_focus = 0
            count = config["cycles"]

            live.set(cycle_text, 'value', f"{count} etapas de foco")

        cycle_dots.controls = [

            ft.Container(
                width=11,
                height=11,
                border_radius=10,

                bgcolor=(
                    (palette.green_text if dark_enabled else "#91AD8A")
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

        subject_arrow.icon = (
            ft.Icons.LOCK_OUTLINE
            if active
            else ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED
        )

        hint = ("Encerre a sessão para trocar o modo ou a matéria." if active else
                "Escolha uma matéria para começar. Cadastre ou restaure uma no Perfil." if not selected_subject else "")
        if not hint:
            hint = {
                "Livre": "Conte o tempo até encerrar. As pausas não entram no total.",
                "Contínuo": "Escolha a duração. Ao concluir, o estudo é salvo e o alarme avisa você.",
                "Pomodoro": "Alterne foco e descanso. Só o foco conta como estudo.",
            }[mode]
        elif active and phase_started and not timer.running and not pending:
            hint = "O tempo está parado. Continue ou encerre para salvar o estudo."
        live.set(mode_hint, "value", hint)
        mode_hint.visible = bool(hint)
        mode_hint.color = palette.muted
        free_button.disabled = active
        pomodoro_button.disabled = active
        continuous_button.disabled = active

        for control, label, selected in [

            (free_button, free_label, mode == "Livre"),

            (pomodoro_button, pomodoro_label, mode == "Pomodoro"),
            (continuous_button, continuous_label, mode == "Contínuo"),

        ]:

            label.text_align = ft.TextAlign.CENTER
            control.border = ft.Border.all(1, palette.accent if selected else palette.lavender)
            control.bgcolor = (
                palette.accent if selected else palette.lavender
            )

            label.color = (
                palette.button_text if selected else palette.accent
            )

        # Configurações recolhíveis

        settings_card.visible = (
            mode == "Pomodoro" and not active
        )

        continuous_card.visible = (mode == "Contínuo" and not active
                                   and not continuous_finished)
        settings_body.visible = settings_open

        settings_arrow.icon = (
            ft.Icons.EXPAND_LESS
            if settings_open
            else ft.Icons.EXPAND_MORE
        )

        live.set(settings_summary, 'value', f'{config["focus"]} min de foco'
            f' · {config["short"]} min de pausa'
            f' · {config["cycles"]} ciclos')

        # Botão principal

        if pending is not None:

            label = "Tentar salvar novamente"
            icon = ft.Icons.REFRESH

        elif continuous_finished or ad_completion_seconds:

            label = "Concluir sessão" if not continuous_finished else "Confirmar conclusão"
            icon = ft.Icons.CHECK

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

        live.set(start_label, 'value', label)
        start_icon.icon = icon

        start_button.disabled = (
            not active and not selected_subject and not continuous_finished and not ad_completion_seconds
        )

        start_button.bgcolor = (
            (palette.track if dark_enabled else "#D5C9DF")
            if start_button.disabled
            else accent
        )

        start_label.color = palette.button_text
        start_icon.color = palette.button_text

        if on_tick and not background:
            on_tick(get_focus_state(), False)
        finish_button.border = ft.Border.all(1, palette.track)
        finish_button.visible = active

        finish_button.disabled = pending is not None

        live.set(finish_label, 'value', "Encerrar ciclo"
            if mode == "Pomodoro"
            else "Encerrar sessão")

        skip_button.visible = (
            active and is_break and pending is None
        )

    # ==========================
    # AVISOS E TELA LIGADA
    # ==========================

    def completion_text():
        if mode == "Contínuo":
            return "Foco contínuo concluído! Parabéns pelo seu estudo."
        if phase_kind() == "focus":
            return "Foco concluído! Hora de descansar."
        if cycle is not None and cycle.index == len(cycle.phases) - 1:
            return "Ciclo Pomodoro concluído!"
        return "Descanso concluído! Vamos continuar?"

    def sync_session(stopped=False):
        running = not stopped and active and timer.running and pending is None
        target = phase_limit()
        remaining = timer.remaining_seconds(target) if target is not None else None
        if running and remaining == 0:
            return  # Completion already owns this deadline.
        native = alerts.native
        try:
            prefs = get_preferences()
            want_sound = completion_sound(mode) and bool(prefs["sound"])
            if running and remaining is not None and (prefs["visual_alerts"] or want_sound):
                phase_job = native.request_phase(
                    datetime.now().astimezone() + timedelta(seconds=remaining),
                    completion_text(), want_sound,
                    rest=phase_kind() in ("short", "long"),
                    vibration=bool(prefs.get("vibration", False)),
                )
            else:
                phase_job = native.request_phase()
        except sqlite3.Error:
            phase_job = native.request_phase()
        name = ""
        paused = not stopped and active and not timer.running and phase_started and pending is None
        if (running or paused) and subject_id is not None:
            try:
                name = get_subject_name(subject_id)
            except (sqlite3.Error, ValueError):
                pass
            if not name:
                try:
                    if restored_subject_fallback is not None:
                        name = str(restored_subject_fallback.get("name") or "")
                except NameError:
                    pass
        kind = phase_kind()
        label = mode
        if mode == "Pomodoro" and kind == "focus":
            label = tr(mode) + " · " + tr("Foco")
        if kind in ("short", "long"):
            label = tr(mode) + " · " + tr("Descanso curto" if kind == "short" else "Descanso longo")
        native.request_study_notification(
            running=running, paused=paused, mode=label, subject=name, resting=kind in ("short", "long"),
            elapsed=(target - remaining if target is not None else timer.elapsed()),
            remaining=remaining)
        return phase_job

    def update_running(running, completed=False, stopped=False):
        studying = running and phase_kind() in ("free", "focus")
        paused = not running and not (completed or stopped) and phase_kind() in ("free", "focus")
        ambient.set_studying(studying, paused=paused)
        set_live_progress(timer.elapsed() if studying else 0, studying)
        if alerts is not None:
            alerts.set_running(running)
            if mobile_background:
                if completed:
                    alerts.native.request_study_notification(running=False)
                else:
                    sync_session(stopped=stopped)

    def notify(message, rest=False, manual=False):

        if alerts is not None:

            page.run_task(
                alerts.notify,
                message,
                rest,
                alerts.sound_epoch,
                completion_sound(mode, natural=not manual),
                None if manual else alerts.native.phase_revision,
            )

    # ==========================
    # ALTERAR MODO
    # ==========================

    async def change_mode(new_mode):
        nonlocal ad_completion_seconds

        nonlocal mode
        nonlocal settings_open
        nonlocal continuous_finished

        if active:
            return

        if alerts is not None:
            alerts.request_stop_sound()

        ad_completion_seconds = 0
        continuous_finished = False
        mode = new_mode
        settings_open = False

        timer.reset()

        live.set(status_text, 'value', "Tudo pronto para começar?")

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

    async def select_continuous(e):
        await change_mode("Contínuo")

    # ==========================
    # ENCERRAR ETAPA
    # ==========================

    def finish_phase(action="advance"):
        nonlocal ad_session_seconds
        nonlocal ad_completion_seconds

        nonlocal active
        nonlocal cycle
        nonlocal phase_started
        nonlocal subject_id
        nonlocal task_id
        nonlocal pending
        nonlocal continuous_finished
        nonlocal recovery_id
        nonlocal restored_subject_fallback
        nonlocal restored_limit

        if not active:
            return

        timer.pause()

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

        update_running(False, completed=natural_finish, stopped=True)
        saved = False
        before_achievement = None

        # Salvar somente tempo de estudo

        if kind in ["focus", "free"] and recovery_id is not None:

            try:

                completed = (
                    kind == "focus"
                    and target is not None
                    and elapsed >= target
                )

                # Persist even if the achievement snapshot subsequently fails.
                checkpoint(recovery_id, elapsed, running=False)
                if elapsed > 0:
                    before_achievement = snapshot()
                saved = finish_checkpoint(recovery_id, elapsed, completed)
                recovery_id = None

            except (sqlite3.Error, ValueError) as error:

                print("Erro ao salvar:", error)

                pending = action

                live.set(status_text, 'value', "Não foi possível salvar.")

                set_luna(
                    "default",
                    "Tente novamente. Seu tempo foi preservado.",
                )

                render()
                page.update()

                return

        if saved:
            ad_session_seconds += elapsed

        pending = None

        timer.reset()

        phase_started = False

        full_cycle = False
        # Encerramento manual

        if action == "end" or mode in ("Livre", "Contínuo"):

            active = False
            cycle = None
            subject_id = None

            live.set(status_text, 'value', "Sessão salva!"
                if saved
                else "Sessão encerrada.")

            if natural_finish and mode == "Contínuo" and saved:
                continuous_finished = True
                live.set(status_text, 'value', "Foco contínuo concluído!")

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

            next_phase = cycle.advance(completed=natural_finish)
            full_cycle = next_phase is None and cycle.all_completed

            if next_phase is None:

                active = False
                cycle = None
                subject_id = None

                live.set(status_text, 'value', "Ciclo concluído!")

                set_luna(
                    "celebrating",
                    "Parabéns por completar seu ciclo!",
                )

            elif next_phase.kind == "short":

                live.set(status_text, 'value', "Foco concluído!")

                set_luna(
                    "celebrating",
                    "Você conseguiu! Agora merece uma pausa.",
                )

            elif next_phase.kind == "long":

                live.set(status_text, 'value', "Todos os focos concluídos!")

                set_luna(
                    "celebrating",
                    "Você foi incrível! Hora de descansar.",
                )

            else:

                live.set(status_text, 'value', "Próximo foco disponível")

                set_luna(
                    "default",
                    "Vamos continuar quando quiser.",
                )

        finished_ad_seconds = 0

        if not active:
            restored_subject_fallback = None
            restored_limit = None
            finished_ad_seconds = ad_session_seconds
            ad_session_seconds = 0

            if (
                action == "advance"
                and can_present_ad()
                and ads.can_offer_interstitial(finished_ad_seconds)
            ):
                ad_completion_seconds = finished_ad_seconds

            refresh_subjects()

        render()

        if saved and on_saved is not None:

            on_saved()

        page.update()

        if natural_finish:

            if not active:

                if mode == "Contínuo":
                    notify("Foco contínuo concluído! Parabéns pelo seu estudo.")
                else:
                    notify("Ciclo Pomodoro concluído!", rest=kind in ("short", "long"))

            elif kind == "focus":

                notify(
                    "Foco concluído! Hora de descansar.", rest=False
                )

            else:

                notify(
                    "Descanso concluído! Vamos continuar?", rest=True
                )

        elif action == "end" and saved and mode == "Contínuo":
            notify("Sessão salva!", manual=True)

        celebrated = False

        if full_cycle:
            from services.celebrations import recognize_cycle
            recognize_cycle(page)
            if on_saved is not None:
                on_saved()
        if saved:
            celebrated = celebrate_new(page, before_achievement)

        if action == "end":
            if celebrated:
                if can_present_ad() and ads.can_offer_interstitial(finished_ad_seconds):
                    ad_completion_seconds = finished_ad_seconds
                    render()
                    page.update()
                return 0
            return finished_ad_seconds

        return 0

    # ==========================
    # LOOP DO CRONÔMETRO
    # ==========================

    async def update_timer(current_task):

        last_elapsed = -1
        last_checkpoint = timer.elapsed()

        while (
            active
            and timer.running
            and current_task == task_id
        ):

            target = phase_limit()
            elapsed = timer.elapsed()

            if target is not None and elapsed >= target:
                if background:
                    # No UI operations while Android may have detached the view.
                    # Cap the checkpoint at the planned study duration. The
                    # phase is finalized exactly once when the user returns.
                    if recovery_id is not None:
                        try:
                            checkpoint(recovery_id, target)
                        except (sqlite3.Error, ValueError) as error:
                            print("Erro no registro de segurança:", error)
                    update_running(False, completed=True)  # silencie o ambiente ao concluir a etapa
                    if alerts is not None and completion_sound(mode) and not alerts.native.phase_sound:
                        page.run_task(alerts.play_background_alarm,
                                      phase_kind() in ("short", "long"), alerts.sound_epoch)
                    return
                finish_phase("advance")
                return

            if recovery_id is not None and elapsed - last_checkpoint >= CHECKPOINT_SECONDS:
                try:
                    checkpoint(recovery_id, elapsed)
                except (sqlite3.Error, ValueError) as error:
                    print("Erro no registro de segurança:", error)
                    timer.pause()
                    update_running(False)
                    live.set(status_text, 'value', "Não foi possível proteger o progresso. Retome para tentar novamente.")
                    set_luna("default", "Tente novamente. Seu tempo foi preservado.")
                    if not background:
                        render()
                        page.update()
                    return
                last_checkpoint = elapsed

            if elapsed != last_elapsed:

                if phase_kind() in ("free", "focus"):
                    set_live_progress(elapsed, True)
                if not background:
                    try:
                        if focus_visible is None or focus_visible():
                            refresh_clock()
                            clock.update()
                        elif on_tick:
                            on_tick(get_focus_state(), True)
                    except RuntimeError:
                        # A removed control must not terminate checkpointing.
                        pass
                last_elapsed = elapsed

            delay = timer.next_tick_delay(elapsed)
            if background:
                # Não há segundos visíveis; mantenha checkpoints e o prazo.
                delay = CHECKPOINT_SECONDS if target is None else min(
                    CHECKPOINT_SECONDS, timer.remaining_seconds(target))
            await asyncio.sleep(delay)

    # ==========================
    # INICIAR OU PAUSAR
    # ==========================

    async def toggle_timer(e):
        nonlocal ad_session_seconds
        nonlocal ad_completion_seconds

        nonlocal active
        nonlocal cycle
        nonlocal subject_id
        nonlocal phase_started
        nonlocal task_id
        nonlocal settings_open
        nonlocal continuous_finished
        nonlocal recovery_id

        # A sessão já foi registrada na conclusão natural. Este toque só
        # reconhece o aviso, sem iniciar outro estudo ou gravar novamente.
        if ads is not None and getattr(ads, "interstitial_showing", False):
            return

        if continuous_finished or ad_completion_seconds:
            seconds = ad_completion_seconds
            ad_completion_seconds = 0
            continuous_finished = False
            if alerts is not None:
                alerts.request_stop_sound()
            live.set(status_text, 'value', "Tudo pronto para começar?")
            set_luna("default", "Vamos focar juntinhos?")
            render()
            page.update()
            await present_completed_ad(seconds)
            return

        if pending is not None:

            finish_phase(pending)

            return

        if timer.running:

            target = phase_limit()

            if target is not None and timer.elapsed() >= target:

                finish_phase("advance")

                return

            if alerts is not None:
                alerts.request_stop_sound()
            timer.pause()

            update_running(False)

            task_id += 1

            live.set(status_text, 'value', "Etapa pausada")
            if recovery_id is not None:
                try:
                    checkpoint(recovery_id, timer.elapsed(), running=False)
                except (sqlite3.Error, ValueError) as error:
                    print("Erro no registro de segurança:", error)
                    live.set(status_text, 'value', "Não foi possível proteger o progresso. Retome para tentar novamente.")

            set_luna(
                "sleeping",
                "A Luna vai descansar um pouquinho.",
            )

            render()
            page.update()

            return

        # Nova sessão

        new_session = not active
        if not active:
            ad_session_seconds = 0
            ad_completion_seconds = 0

            if ads is not None and ads.supported and ads.allowed:
                ads.preload_interstitial()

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

        if alerts is not None:
            alerts.request_stop_sound()

        # Cada etapa de foco tem um ID próprio, inclusive no Pomodoro.
        # Descansos não são gravados como estudo.
        if phase_kind() in ("free", "focus"):
            try:
                if recovery_id is None:
                    pomo_meta = (
                        dict(
                            focus=config["focus"],
                            short=config["short"],
                            long=config["long"],
                            cycles=config["cycles"],
                            index=cycle.index,
                            all_completed=cycle.all_completed,
                        )
                        if cycle is not None
                        else None
                    )
                    recovery_id = start_checkpoint(
                        subject_id, get_subject_name(subject_id), mode, phase=phase_kind(),
                        limit=phase_limit(), number=cycle.current.number if cycle else None,
                        pomodoro=pomo_meta)
                else:
                    checkpoint(recovery_id, timer.elapsed(), running=True)
            except (sqlite3.Error, ValueError) as error:
                print("Erro no registro de segurança:", error)
                if new_session:
                    active = False
                    cycle = None
                    subject_id = None
                live.set(status_text, 'value', "Não foi possível proteger o progresso. Retome para tentar novamente.")
                render()
                page.update()
                return

        phase_started = True

        timer.start()

        update_running(True)

        task_id += 1

        if phase_kind() in ["short", "long"]:

            live.set(status_text, 'value', "Descanso em andamento")

            set_luna(
                "sleeping",
                "Hora de recarregar nossas energias.",
            )

        else:

            live.set(status_text, 'value', "Sessão em andamento")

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
        if not active or pending is not None:
            return
        if mode == "Contínuo" and timer.running and timer.remaining_seconds(phase_limit()) == 0:
            finish_phase("advance")
            return
        if alerts is not None:
            alerts.request_stop_sound()
        seconds = finish_phase("end")
        if seconds:
            await present_completed_ad(seconds)

    async def skip_break(e):

        if (
            active
            and pending is None
            and phase_kind() in ["short", "long"]
        ):

            if alerts is not None:
                alerts.request_stop_sound()
            finish_phase("advance")

    # ==========================
    # MODOS DE ESTUDO
    # ==========================

    free_label = cozy_title(
        "Livre",
        size=13,
    )

    pomodoro_label = cozy_title(
        "Pomodoro",
        size=13,
        color=WHITE,
    )

    free_button = ft.Container(
        expand=True,
        padding=ft.Padding.symmetric(vertical=11, horizontal=2),
        border_radius=18,
        bgcolor=LAVENDER,
        alignment=ft.Alignment.CENTER,
        content=free_label,
        on_click=select_free,
    )

    pomodoro_button = ft.Container(
        expand=True,
        padding=ft.Padding.symmetric(vertical=11, horizontal=2),
        border_radius=18,
        bgcolor=PURPLE,
        alignment=ft.Alignment.CENTER,
        content=pomodoro_label,
        on_click=select_pomodoro,
    )

    continuous_label = cozy_title("Contínuo", size=13)
    continuous_button = ft.Container(
        expand=True, padding=ft.Padding.symmetric(vertical=11, horizontal=2), border_radius=18,
        bgcolor=LAVENDER, alignment=ft.Alignment.CENTER,
        content=continuous_label, on_click=select_continuous,
    )

    mode_hint = ft.Text(size=12, text_align=ft.TextAlign.CENTER)
    mode_selector = ft.Container(
        bgcolor=LAVENDER,
        border_radius=24,
        padding=5,

        content=ft.Row(
            spacing=5,

            controls=[
                free_button,
                pomodoro_button,
                continuous_button,
            ],
        ),
    )

    # ==========================
    # CONFIGURAÇÕES DO POMODORO
    # ==========================

    settings_message = live.make(ft.Text, 'value', 
        live.source(""),
        size=12,
        color=GOLD_TEXT,
    )

    settings_summary = live.make(ft.Text, 'value', 
        live.source(""),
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

            live.set(value_text, 'value', f"{value} {unit}")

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

                live.set(settings_message, 'value', "Preferências salvas!")
                settings_message.color = palette.gold_text

            except (ValueError, sqlite3.Error):

                e.control.value = previous

                live.set(settings_message, 'value', "Não foi possível salvar.")
                settings_message.color = palette.pink_text if dark_enabled else "#AD6262"

            live.set(value_text, 'value', f"{config[key]} {unit}")

            render()
            page.update()

        return ft.Column(
            spacing=2,

            controls=[

                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,

                    controls=[

                        live.make(ft.Text, 'value', 
                            live.source(label),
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

    # Configuração independente do Pomodoro: 1 a 240 minutos.
    def continuous_duration_label(minutes):
        hours, mins = divmod(minutes, 60)
        return (f"{hours}h {mins:02d}min" if mins else f"{hours}h") if hours else f"{mins} min"

    continuous_value = cozy_title(continuous_duration_label(config["continuous"]), size=21, color=GOLD_TEXT)
    continuous_message = live.make(ft.Text, 'value', live.source("Sem intervalos automáticos. Você pode pausar quando precisar."), size=12, color=GOLD_TEXT)

    def sync_continuous_duration():
        live.set(continuous_value, 'value', continuous_duration_label(config["continuous"]))
        continuous_slider.value = config["continuous"]

    async def choose_duration(minutes):
        if active:
            return
        try:
            save_preference("continuous", minutes)
            config["continuous"] = minutes
            live.set(continuous_message, 'value', "Sem intervalos automáticos. Você pode pausar quando precisar.")
        except (ValueError, sqlite3.Error) as exc:
            print("Foco contínuo:", exc)
            live.set(continuous_message, 'value', "Não foi possível salvar a duração.")
        sync_continuous_duration()
        render()
        page.update()

    async def preview_duration(e):
        if not active:
            live.set(continuous_value, 'value', continuous_duration_label(int(round(e.control.value))))
            try:
                continuous_value.update()
            except RuntimeError:
                pass

    async def commit_duration(e):
        await choose_duration(max(1, min(240, int(round(e.control.value)))))

    def duration_handler(minutes):
        async def handler(e):
            await choose_duration(minutes)
        return handler

    continuous_slider = ft.Slider(
        min=1, max=240, divisions=239, value=config["continuous"],
        active_color="#B99A60", inactive_color="#EADCB9",
        on_change=preview_duration, on_change_end=commit_duration,
    )
    continuous_card = ft.Container(
        visible=False, bgcolor="#FFF5DE", border_radius=24, padding=14,
        content=ft.Column(spacing=8, controls=[
            cozy_title("Foco contínuo", size=19, color=GOLD_TEXT),
            live.make(ft.Text, "value", live.source(
                "Estude sem intervalos automáticos. Pause, continue ou encerre quando quiser."),
                size=13, color=GOLD_TEXT),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                live.make(ft.Text, 'value', live.source("Duração do estudo"), color=GOLD_TEXT, size=13), continuous_value]),
            ft.Row(spacing=5, wrap=True, controls=[
                ft.Container(border_radius=16, padding=8, bgcolor="#EADCB9",
                    on_click=duration_handler(minutes),
                    content=live.make(ft.Text, 'value', live.source(label), size=12, color=GOLD_TEXT, weight=ft.FontWeight.BOLD))
                for minutes, label in [(30, "30 min"), (60, "1h"), (90, "1h30"), (120, "2h")]
            ]),
            continuous_slider, continuous_message,
        ]),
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

            live.make(ft.Text, 'value', 
                live.source("As preferências são salvas automaticamente. "
                "Os descansos não contam como estudo."),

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

    face = ft.Container(bgcolor=WHITE, border_radius=160)
    dial = ft.Stack(
        alignment=ft.Alignment.CENTER,
        controls=[
            face,
            progress,
            ft.Column(
                tight=True, spacing=2,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[clock_icon, phase_text, timer_text, direction],
            ),
        ],
    )
    clock = ft.Container(alignment=ft.Alignment.CENTER, content=dial)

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

    finish_button.margin = ft.Margin.only(top=6)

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
                            status_text,
                            cycle_dots,
                            cycle_text,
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

    async def resize_clock(event):
        if focus_visible is None or focus_visible():
            refresh_clock()
            try:
                clock.update()
            except RuntimeError:
                # The tab may have detached during rotation.
                return

    page.on_resize = resize_clock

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
                        ],
                    ),

                    ft.Icon(ft.Icons.TIMER_OUTLINED, size=24, color=PURPLE),
                ],
            ),

            mode_selector,
            mode_hint,

            subject_selector,
            continuous_card,
            focus_card,
            settings_card,

            ft.Container(
                bgcolor=LAVENDER,
                border_radius=18,
                padding=10,
                on_click=ambient.open_mixer,
                content=ft.Row(spacing=10, controls=[
                    ft.Icon(ft.Icons.HEADPHONES, color=PURPLE, size=22),
                    ft.Column(expand=True, spacing=2, controls=[
                        cozy_title("Lunary Sounds", size=16),
                        live.make(ft.Text, 'value', live.source("Sons para acompanhar sua concentração."), size=11, color=MUTED),
                    ]),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=PURPLE, size=21),
                ]),
            ),

            ft.Container(height=8),

            ft.Container(height=16),
        ],
    )

    # Cores fixas da interface, preservadas para restaurar o modo claro.
    # O ponto de cor da matéria não é modificado pelo tema.
    if ads is not None and ads.supported:

        @ft.control
        class AdsFocusView(ft.Column):

            def did_mount(self):
                self._ads_task = self.page.run_task(automatic_ads)

            def will_unmount(self):
                task = getattr(self, "_ads_task", None)
                if task is not None:
                    task.cancel()

        view = AdsFocusView(
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[view, banner_slot],
        )

    dark_palette = get_palette(True)
    fixed_colors = {
        "#79588F": dark_palette.accent,
        "#493253": dark_palette.text,
        "#71637A": dark_palette.muted,
        "#EDE0F2": dark_palette.lavender,
        "#DDE5D8": dark_palette.green,
        "#526E50": dark_palette.green_text,
        "#FFF5DE": dark_palette.gold_surface,
        "#826339": dark_palette.gold_text,
        "#F8F2F1": dark_palette.background,
        "#D1C2DF": dark_palette.track,
        "#C0D1BA": "#40584B",
        "#E7D5AB": dark_palette.gold_track,
        "#B99A60": dark_palette.gold_fill,
        "#EADCB9": dark_palette.gold_track,
        "#F1E1BC": dark_palette.gold_track,
        "#AD6262": dark_palette.pink_text,
        "#A797B9": "#8A769F",
        "#C9A665": dark_palette.gold_text,
        "#D5C9DF": dark_palette.track,
    }
    original_colors = []
    seen = set()

    def remember_colors(control):
        if control is None or id(control) in seen:
            return
        seen.add(id(control))
        if control is subject_dot or control is cycle_dots:
            return
        for attr in ("color", "bgcolor", "active_color", "inactive_color"):
            if control is settings_message and attr == "color":
                continue
            value = getattr(control, attr, None)
            if not isinstance(value, str):
                continue
            key = value.upper()
            if key in ("#FFFCF9", "#FFFFFF"):
                target = (dark_palette.surface if attr == "bgcolor"
                          else dark_palette.button_text)
            else:
                target = fixed_colors.get(key)
            if target is not None:
                original_colors.append((control, attr, value, target))
        for child in getattr(control, "controls", None) or []:
            remember_colors(child)
        remember_colors(getattr(control, "content", None))

    remember_colors(view)

    def set_focus_appearance(dark):
        nonlocal dark_enabled, palette, accessory
        accessory = read_accessory()
        src = dressed_src(expressions.get(expression, expressions["default"]), accessory)
        if luna_image.src != src:
            luna_image.src = src
        dark = bool(dark)
        if dark == dark_enabled:
            return
        dark_enabled = dark
        palette = get_palette(dark)
        for control, attr, original, target in original_colors:
            setattr(control, attr, target if dark else original)
        settings_message.color = (
            (palette.pink_text if dark else "#AD6262")
            if settings_message.value == tr("Não foi possível salvar.")
            else palette.gold_text
        )
        # Não altera o timer, a etapa, a matéria ou o estado da sessão.
        render()

    def refresh_focus_language():
        # Mesma instância de StudyTimer, ciclo, mixer e seleção de matéria.
        live.refresh()
        update_subject_display()
        render()

    async def handle_lifecycle(e):
        nonlocal background, task_id, ads_foreground
        state = getattr(e.state, "name", "")
        if state in ("INACTIVE", "HIDE", "PAUSE", "DETACH"):
            ads_foreground = False
        elif state == "RESUME":
            ads_foreground = True
        if state in ("HIDE", "PAUSE", "DETACH"):
            if background:
                return
            background = True
        elif state in ("SHOW", "RESUME", "RESTART"):
            if not background:
                return
            background = False
        else:
            return  # INACTIVE can just be a system dialog.

        # Invalidate any sleeping tick before doing work or awaiting a bridge.
        task_id += 1
        target = phase_limit()
        elapsed = timer.elapsed()
        bounded = min(elapsed, target) if target is not None else elapsed
        if active and recovery_id is not None:
            try:
                checkpoint(recovery_id, bounded)
            except (sqlite3.Error, ValueError) as error:
                print("Erro no registro de segurança (ciclo de vida):", error)
                # The last durable checkpoint remains recoverable; resume
                # retries via the ordinary tick or finalization path.
        if active and timer.running and target is not None and elapsed >= target:
            if background:
                update_running(False, completed=True)
                if completion_sound(mode) and not alerts.native.phase_sound:
                    page.run_task(alerts.play_background_alarm, phase_kind() in ("short", "long"), alerts.sound_epoch)
            else:
                finish_phase("advance")
            return
        if active:
            phase_job = sync_session()
            if not background:
                render()
                page.update()
            if timer.running:
                page.run_task(update_timer, task_id)
            if background and phase_job is not None:
                # Flet run_task returns a concurrent.futures.Future. The clock was
                # already armed on start, even if Android suspends this callback.
                await asyncio.shield(asyncio.wrap_future(phase_job))

    if alerts is not None and ambient is not None and hasattr(alerts, "set_ambient"):
        alerts.set_ambient(ambient)

    if mobile_background:
        alerts.native.refresh_session = sync_session
        page.on_app_lifecycle_state_change = handle_lifecycle

    def restore_session(session_data):
        """Restaura automaticamente uma sessão ativa reconstruída do journal durável."""
        nonlocal mode, selected_subject, subject_id, subject_items
        nonlocal restored_subject_fallback, restored_limit
        nonlocal recovery_id, active, phase_started, continuous_finished
        nonlocal cycle, settings_open, pending, task_id, ad_session_seconds, ad_completion_seconds
        if not isinstance(session_data, dict) or session_data.get("action") != "resume":
            return False
        restored_mode = session_data.get("mode")
        if restored_mode not in ("Livre", "Contínuo", "Pomodoro"):
            return False
        restored_id = session_data.get("id")
        if not isinstance(restored_id, str) or not restored_id.strip():
            return False

        # Idempotência: se a mesma sessão já está restaurada e ativa, não duplica o loop.
        if active and recovery_id == restored_id:
            return True

        if not subject_items:
            try:
                subject_items = list_subjects(active_only=True)
            except sqlite3.Error:
                subject_items = []

        resolved_sid, resolved_selected, fallback_item, source = resolve_restored_subject(
            session_data.get("subject_id"),
            session_data.get("subject"),
            subject_items,
            lambda: list_subjects(active_only=False),
        )

        mode = restored_mode
        subject_id = resolved_sid
        selected_subject = resolved_selected
        restored_subject_fallback = fallback_item
        restored_limit = None
        update_subject_display()

        if mode == "Pomodoro":
            pomo = session_data.get("pomodoro")
            pomo = pomo if isinstance(pomo, dict) else {}
            try:
                focus_min = max(1, min(180, int(pomo.get("focus", config["focus"]))))
                short_min = max(1, min(60, int(pomo.get("short", config["short"]))))
                long_min = max(1, min(120, int(pomo.get("long", config["long"]))))
                cycles_cnt = max(1, min(12, int(pomo.get("cycles", config["cycles"]))))
                cycle = PomodoroCycle(
                    focus_minutes=focus_min,
                    short_minutes=short_min,
                    long_minutes=long_min,
                    cycles=cycles_cnt,
                )
                idx = int(pomo.get("index", 0))
                if 0 <= idx < len(cycle.phases):
                    cycle.index = idx
                cycle.all_completed = bool(pomo.get("all_completed", True))
            except (ValueError, TypeError):
                cycle = PomodoroCycle(
                    focus_minutes=config["focus"],
                    short_minutes=config["short"],
                    long_minutes=config["long"],
                    cycles=config["cycles"],
                )
        else:
            cycle = None
            limit = session_data.get("limit")
            if (
                mode == "Contínuo"
                and isinstance(limit, int)
                and not isinstance(limit, bool)
                and limit > 0
            ):
                restored_limit = limit

        try:
            raw_elapsed = session_data.get("elapsed", 0)
            elapsed = max(0, int(raw_elapsed)) if raw_elapsed is not None else 0
        except (TypeError, ValueError):
            elapsed = 0

        recovery_id = restored_id
        active = True
        phase_started = True
        continuous_finished = False
        settings_open = False
        pending = None
        ad_session_seconds = 0
        ad_completion_seconds = 0

        timer.reset()
        timer.accumulated = elapsed
        timer.start()

        set_live_progress(elapsed, True)
        update_running(True)
        task_id += 1
        live.set(status_text, "value", "Sessão em andamento")
        set_luna("studying", "A Luna está estudando com você!")
        render()
        if on_tick is not None:
            try:
                on_tick(get_focus_state(), False)
            except Exception:
                pass
        record_event(
            "session_restored",
            id_prefix=restored_id[:8],
            mode=mode,
            elapsed=elapsed,
            limit=phase_limit(),
            subject_resolved=source,
        )
        page.run_task(update_timer, task_id)
        return True

    view.restore_session = restore_session

    def study_active():
        return active or pending is not None or recovery_id is not None

    return view, refresh_subjects, set_focus_appearance, refresh_focus_language, study_active, get_focus_state
