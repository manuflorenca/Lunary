# LUNARY_BOW_V1
# LUNARY_CORACOES_V1
# LUNARY_HOME_AJUSTES_V1
# LUNARY_TEMPERAMENTO_V1
# LUNARY_MOBILE_V1
# LUNARY_I18N_V1
from services.i18n import tr
from services import i18n
import asyncio
from datetime import datetime

import flet as ft
from services.luna_accessories import dressed_src
from services.achievement_art import badge_image, phase_image
from services.luna_mood import current_mood, is_live_active, mood_from_metrics

from services.database import get_home_metrics, get_today_duration
from services.settings import get_settings
from components.navbar import session_time
from services.recovery import live_allocation, live_seconds
from services.statistics import duration_label
from services.wardrobe import get_equipped_accessory
from services.universe import get_universe
from styles.appearance import get_palette
from styles.premium import button_gradient, room_art, room_fade, room_source, soft_shadow, surface_border


def column(controls, spacing=8):
    return ft.Column(controls=controls, spacing=spacing,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def progress(value, color, track):
    return ft.ProgressBar(value=max(0, min(1, value)), height=9, bar_height=9,
                          border_radius=12, track_gap=0, color=color, bgcolor=track)


@ft.control
class AnimatedGreeting(ft.Container):
    def did_mount(self):
        self._task = self.page.run_task(self.play_animation)

    def will_unmount(self):
        task = getattr(self, '_task', None)
        if task is not None:
            task.cancel()

    async def play_animation(self):
        try:
            await asyncio.sleep(.15)
            self.opacity = 1
            self.offset = ft.Offset(0, 0)
            self.update()
        except (asyncio.CancelledError, RuntimeError):
            return


def study_slot(start, state, on_start, palette, bind_home):
    slot = ft.Container(content=start)
    heading = ft.Row(spacing=9, controls=[
        ft.Container(width=34, height=34, border_radius=17, bgcolor=palette.surface,
                     content=ft.Icon(ft.Icons.NIGHTLIGHT_ROUNDED, color=palette.accent, size=19),
                     alignment=ft.Alignment.CENTER),
        ft.Text(tr("Estudo em andamento"), expand=True, font_family="Fredoka",
                weight=ft.FontWeight.BOLD, color=palette.accent, size=16),
    ])
    subject = ft.Text(max_lines=3, overflow=ft.TextOverflow.ELLIPSIS, font_family="Fredoka", size=21, color=palette.text,
                      weight=ft.FontWeight.BOLD)
    phase = ft.Text(no_wrap=False, color=palette.accent, size=13)
    time = ft.Text(no_wrap=False, color=palette.text, size=24, font_family="Fredoka", weight=ft.FontWeight.BOLD)
    bar = progress(0, palette.accent, palette.surface)
    back = ft.Container(border_radius=22, padding=12, on_click=on_start,
        gradient=ft.LinearGradient(begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                                   colors=[palette.button_start, palette.button_end]),
        content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=6, wrap=True, controls=[
            ft.Icon(ft.Icons.PLAY_ARROW_ROUNDED, color=palette.button_text, size=22),
            ft.Text(tr("Voltar ao estudo"), font_family="Fredoka", size=16,
                    color=palette.button_text, weight=ft.FontWeight.BOLD),
        ]))
    card = ft.Container(bgcolor=palette.lavender, border_radius=26, padding=17,
                        content=column([heading, subject, phase, time, bar, back], 9))

    def refresh(current, tick=False):
        if current is None:
            slot.content = start
        else:
            if slot.content is not card:
                slot.content = card
            subject.value = current.subject
            phase.value = tr(current.mode) + " · " + tr(current.status)
            formatted, elapsed = session_time(current)
            suffix = tr("estudados" if elapsed else "restantes")
            time.value = f"{formatted} {suffix}"
            heading.controls[0].content.icon = (
                ft.Icons.PAUSE_ROUNDED if current.status == "Pausado" else ft.Icons.NIGHTLIGHT_ROUNDED)
            bar.visible = bool(current.target)
            if current.target:
                bar.value = max(0, min(1, 1 - current.seconds / current.target))
        if tick:
            try:
                slot.update()
            except RuntimeError:
                pass

    refresh(state)
    if bind_home:
        bind_home(refresh)
    return slot


def home_view(page: ft.Page, on_start=None, dark=False, on_toggle_theme=None, state=None, bind_home=None):
    initial_focus = state
    p = get_palette(dark)
    if not (page.fonts or {}).get('Fredoka'):
        fonts = dict(page.fonts or {})
        fonts['Fredoka'] = 'fonts/Fredoka.ttf'
        page.fonts = fonts

    def title(value, size=20, color=None):
        return ft.Text(tr(value), size=size, color=color or p.text,
                       font_family='Fredoka', weight=ft.FontWeight.BOLD)

    def small(value, color=None, size=12):
        return ft.Text(tr(value), color=color or p.muted, size=size)

    def card(controls, background=None, padding=15):
        return ft.Container(bgcolor=background or p.surface, padding=padding,
                            border=surface_border(p), border_radius=23, content=column(controls))

    def icon_box(icon, color=None, background=None, size=40):
        return ft.Container(width=size, height=size, border_radius=size / 2,
                            bgcolor=background or p.surface,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(icon, color=color or p.accent, size=size * .53))

    settings = get_settings()
    name = settings['display_name'] or 'estudante'
    goal = max(1, settings['daily_goal_minutes'] * 60)
    today_date = datetime.now().date()
    day = today_date.isoformat()
    metrics = get_home_metrics(today_date)
    committed = metrics['today_duration']
    allocation_id = state.recovery_id if state and state.recovery_id else None
    allocation = live_allocation(allocation_id) if allocation_id else None

    def daily_total(current):
        nonlocal day, committed, allocation, allocation_id
        now = datetime.now().date().isoformat()
        if now != day:
            day = now
            committed = get_today_duration()
        if not current or not current.recovery_id:
            return committed
        if allocation is None or allocation_id != current.recovery_id:
            allocation_id = current.recovery_id
            allocation = live_allocation(allocation_id)
        elapsed = current.target - current.seconds if current.target else current.seconds
        return committed + live_seconds(allocation, elapsed, day)

    today = daily_total(state)
    streak = metrics['streak']
    ratio = min(1, today / goal)
    journey = get_universe()
    accessory = get_equipped_accessory()

    # Hora do dispositivo e tema visual são independentes.
    def is_night():
        return datetime.now().hour not in range(6, 18)

    night_now = is_night()
    sky_image = room_art(night_now)
    # A máscara fica atrás da Luna. Use a mesma cor do fundo com opacidades
    # graduais para que a última linha da cena já pertença à superfície.
    twilight = ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
        colors=[f'#{alpha}{p.background[1:]}' for alpha in ('00', '14', '53', 'B2', 'ED', 'FF')],
        stops=[0, .27, .49, .72, .92, 1])
    fade = ft.Container(gradient=twilight if dark else room_fade(p.background))
    header_scrim = ft.Container(height=144, gradient=ft.LinearGradient(
        begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
        colors=['#B1211B2B', '#69211B2B', '#00211B2B'], stops=[0, .69, 1]))
    state = mood_from_metrics(committed, metrics['prior_day'], goal, today_date)
    mascot = ft.Image(src=dressed_src(state.mood.asset, accessory), width=250, height=250, fit=ft.BoxFit.CONTAIN,
                      error_content=ft.Image(src='luna/luna_front.png', width=250,
                                             height=250, fit=ft.BoxFit.CONTAIN))
    badge = ft.Container(right=9, bottom=15, width=41, height=41, border_radius=23,
                         bgcolor=accessory.get('color') or p.lavender,
                         alignment=ft.Alignment.CENTER,
                         visible=False,
                         content=ft.Text(tr(accessory.get('icon', '')), size=22))
    # Escala visual do temperamento existente; não é uma segunda meta.
    heart_levels = {
        'bravinha': 0, 'triste': 1, 'carente': 2,
        'esperancosa': 3, 'animada': 4, 'feliz': 5,
    }
    heart_icons = [ft.Icon(ft.Icons.FAVORITE_BORDER, size=19, color=p.muted)
                   for _ in range(5)]
    mood_hearts = ft.Container(
        padding=ft.Padding(left=6, right=6, top=3, bottom=3),
        content=ft.Row(tight=True, spacing=5,
                       alignment=ft.MainAxisAlignment.CENTER,
                       controls=heart_icons),
    )

    def apply_mood():
        filled = heart_levels[state.mood.key]
        for index, heart in enumerate(heart_icons):
            heart.icon = ft.Icons.FAVORITE if index < filled else ft.Icons.FAVORITE_BORDER
            heart.color = p.pink_text if index < filled else p.muted
            heart.opacity = 1.0 if index < filled else 0.65
        mood_hearts.tooltip = tr(f'{state.mood.label} · {filled} de 5 corações')
        target_src = dressed_src(state.mood.asset, accessory)
        if mascot.src != target_src:
            mascot.src = target_src

    apply_mood()

    @ft.control
    class LivingHome(ft.Container):
        def did_mount(self):
            self._task = self.page.run_task(self.watch_scene)

        def will_unmount(self):
            task = getattr(self, '_task', None)
            if task is not None:
                task.cancel()

        async def watch_scene(self):
            nonlocal night_now, state
            try:
                while True:
                    # Aguarda antes da primeira rechecagem, pois o estado inicial já foi renderizado.
                    await asyncio.sleep(5 if is_live_active() else 15)
                    changed = False
                    night = is_night()
                    if night != night_now:
                        night_now = night
                        sky_image.src = room_source(night)
                        changed = True
                    try:
                        fresh = current_mood()
                        if fresh.mood.key != state.mood.key:
                            state = fresh
                            apply_mood()
                            changed = True
                        else:
                            state = fresh
                    except Exception as exc:
                        print('Luna (humor):', exc)
                    if changed:
                        try:
                            self.update()
                        except RuntimeError:
                            return
            except asyncio.CancelledError:
                return

    logo_image = ft.Image(src='brand/lunary_horizontal_dark.png' if dark else 'brand/lunary_horizontal.png', width=180, height=53,
                          fit=ft.BoxFit.CONTAIN)
    logo = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
        logo_image,
        ft.Container(width=44, height=44, border_radius=24,
                     bgcolor=p.surface, border=surface_border(p),
                     alignment=ft.Alignment.CENTER,
                     tooltip=tr('Ativar modo claro' if dark else 'Ativar modo escuro'),
                     on_click=on_toggle_theme,
                     content=ft.Icon(ft.Icons.WB_SUNNY_ROUNDED if dark else
                                     ft.Icons.DARK_MODE_ROUNDED,
                                     size=23, color=p.accent)),
    ])
    greeting = AnimatedGreeting(opacity=0, offset=ft.Offset(0, .18),
        animate_opacity=650,
        animate_offset=ft.Animation(750, ft.AnimationCurve.EASE_OUT_CUBIC),
        content=title(f'Olá, {name}!', 31, p.text))

    backdrop = ft.Stack(controls=[
        ft.Container(left=0, right=0, top=0, bottom=0, content=sky_image),
        ft.Container(left=0, right=0, top=0, bottom=0, content=fade),
        *([ft.Container(left=0, right=0, top=0, content=header_scrim)] if dark else []),
        ft.Container(padding=ft.Padding(left=18, top=13, right=18, bottom=0),
            content=column([
                logo, greeting,
                ft.Container(alignment=ft.Alignment.CENTER,
                    content=ft.Stack(width=250, height=242, alignment=ft.Alignment.CENTER,
                                     controls=[mascot, badge])),
            ], 3)),
    ], clip_behavior=ft.ClipBehavior.HARD_EDGE)
    hero = LivingHome(content=column([
        backdrop,
        ft.Container(padding=ft.Padding.only(bottom=12),
            content=ft.Column(spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[title('Luna', 23), mood_hearts,
                          ft.Container(bgcolor=p.lavender, border_radius=18,
                              padding=ft.Padding.symmetric(horizontal=11, vertical=5),
                              content=ft.Row(tight=True, spacing=5, controls=[
                                  ft.Icon(ft.Icons.PETS, size=14, color=p.accent),
                                  small(accessory['name'], p.accent, 12)]))])),
    ], 0))

    def metric(icon, value, label, tint):
        return ft.Container(expand=True, bgcolor=p.surface, padding=9,
            border=surface_border(p), border_radius=17, shadow=soft_shadow(dark),
            content=column([ft.Row(spacing=3, controls=[ft.Icon(icon, size=17, color=p.accent)]),
                ft.Text(tr(value), weight=ft.FontWeight.W_700, size=16, color=p.text),
                small(label, size=11),
                ft.Container(height=3, bgcolor=tint, border_radius=3)], 4))

    live_note = small('Includes current session. History updates on save.'
                      if i18n.LANGUAGE == 'en' else
                      'Inclui a sessão atual. O histórico é atualizado ao salvar.')
    live_note.visible = bool(allocation)
    summary = ft.Row(spacing=7, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
        metric(ft.Icons.ACCESS_TIME, duration_label(today), 'Estudado hoje', p.lavender),
        metric(ft.Icons.LAYERS_OUTLINED, str(metrics['today_count']), 'Sessões', p.lavender),
        metric(ft.Icons.LOCAL_FIRE_DEPARTMENT_OUTLINED, f'{streak} ' + ('dia' if streak == 1 else 'dias'),
               'Minha sequência', p.gold_track)])

    start = ft.Container(border_radius=19, padding=13, on_click=on_start,
        gradient=button_gradient(p),
        content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=7, wrap=True,
                       controls=[ft.Icon(ft.Icons.PLAY_ARROW_ROUNDED, color=p.button_text, size=24),
                                 title('Começar a estudar', 18, p.button_text)]))
    fraction_label = title(f'{int(ratio * 100)}%', 22)
    ring = ft.ProgressRing(value=ratio, width=80, height=80, stroke_width=8,
                           stroke_cap=ft.StrokeCap.ROUND, color=p.progress, bgcolor=p.track)
    amount = ft.Text(tr(f'{duration_label(today)} de {duration_label(goal)}'),
                     size=19, weight=ft.FontWeight.W_700, color=p.text)
    remaining = small('Meta concluída! Parabéns!' if ratio >= 1 else
                      f'Faltam {duration_label(max(0, goal - today))} para sua meta.')
    goal_header = ft.Row(spacing=12, controls=[
        ft.Stack(width=80, height=80, alignment=ft.Alignment.CENTER,
                 controls=[ring, fraction_label]),
        ft.Column(expand=True, spacing=4, controls=[
            ft.Row(spacing=5, controls=[ft.Icon(ft.Icons.LAYERS_OUTLINED, size=17, color=p.accent),
                                       ft.Text(tr('Meta diária'), color=p.accent, expand=True,
                                               size=15, weight=ft.FontWeight.W_700)]),
            amount, remaining])])

    def bind_clock(refresh):
        def update(current, tick=False):
            nonlocal today
            refresh(current, tick)
            total = daily_total(current)
            if total == today or not current or not current.recovery_id:
                return
            today = total
            fraction = min(1, total / goal)
            metric_text = summary.controls[0].content.controls[1]
            metric_text.value = tr(duration_label(total))
            fraction_label.value = f"{int(fraction * 100)}%"
            ring.value = fraction
            amount.value = tr(f"{duration_label(total)} de {duration_label(goal)}")
            remaining.value = tr("Meta concluída! Parabéns!" if fraction >= 1 else
                                 f"Faltam {duration_label(goal - total)} para sua meta.")
            if tick:
                try:
                    metric_text.update()
                    goal_card.update()
                except RuntimeError:
                    pass
        bind_home(update)

    start = study_slot(start, initial_focus, on_start, p, bind_clock if bind_home else None)
    goal_card = card([goal_header, start], padding=13)
    goal_card.shadow = soft_shadow(dark)

    level = journey['level']
    next_level = journey['next_level']
    lunar_progress = progress(journey['progress'], p.progress, p.track)
    lunar_progress.height = lunar_progress.bar_height = 5
    level_card = card([
        ft.Text(tr('Minha jornada lunar'), size=13, color=p.accent, weight=ft.FontWeight.BOLD),
        ft.Row(spacing=10, controls=[
            ft.Container(width=57, height=57, border_radius=18,
                         bgcolor=p.lavender, alignment=ft.Alignment.CENTER,
                         content=phase_image(journey['level_index'], 51)),
            ft.Column(expand=True, spacing=3, controls=[
                title(level['name'], 22),
                small(f"Nível {journey['level_index'] + 1} · {duration_label(journey['total'])}")]),
        ]),
        ft.Row(spacing=9, controls=[
            ft.Container(expand=True, content=lunar_progress),
            small(f"{int(journey['progress'] * 100)}%", p.accent, 12)]),
        small('Próxima fase' if next_level else 'Nível máximo', p.accent, 11),
        small(f"Faltam {duration_label(journey['remaining'])} para {next_level['name']}." if next_level
              else 'Você alcançou a Lua cheia!', p.text),
    ], p.surface, padding=14)
    level_card.shadow = soft_shadow(dark)

    badges = journey['badges']
    unlocked = sum(bool(b['unlocked']) for b in badges)
    medals = []
    for b in badges[:5]:
        ok = b['unlocked']
        medals.append(ft.Container(tooltip=tr(b['name'] + ' — ' + b.get('description', '')),
            content=ft.Column(spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[badge_image(b, 43),
                          ft.Icon(ft.Icons.CHECK if ok else ft.Icons.LOCK_OUTLINE,
                                  size=12, color=p.gold_text if ok else p.locked_text)])))
    achievements = card([
        ft.Row(controls=[ft.Icon(ft.Icons.PETS, color=p.accent, size=24),
                         ft.Container(expand=True, content=title('Minhas estrelinhas', 19)),
                         small(f'{unlocked}/{len(badges)}', p.accent)]),
        ft.Row(spacing=7, wrap=True, alignment=ft.MainAxisAlignment.CENTER, controls=medals),
        progress(unlocked / max(1, len(badges)), p.progress, p.track),
        small('Veja sua coleção em Perfil → Minha jornada lunar.', p.muted, 10),
    ])

    return ft.Column(expand=True, spacing=0, scroll=ft.ScrollMode.AUTO,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                     controls=[hero, ft.Container(bgcolor=p.background,
                         padding=ft.Padding(left=16, top=4, right=16, bottom=22),
                         content=column([goal_card, live_note, summary, level_card, achievements], 12))])