# LUNARY_BOW_V1
# LUNARY_CORACOES_V1
# LUNARY_HOME_AJUSTES_V1
# LUNARY_TEMPERAMENTO_V1
# LUNARY_MOBILE_V1
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
from services import i18n
import asyncio
from datetime import datetime

import flet as ft
from services.luna_accessories import dressed_src
from services.achievement_art import badge_image
from services.luna_mood import current_mood

from services.database import get_today_duration, get_streak
from services.settings import get_settings
from services.timer import StudyTimer
from services.recovery import live_allocation, live_seconds
from services.statistics import duration_label
from services.wardrobe import get_wardrobe
from services.achievements import get_achievements
from styles.appearance import get_palette


def column(controls, spacing=8):
    return ft.Column(controls=controls, spacing=spacing,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def progress(value, color, track):
    return ft.ProgressBar(value=max(0, min(1, value)), height=9, bar_height=9,
                          border_radius=12, track_gap=0, color=color, bgcolor=track)


def moon_phase(index, background):
    shapes = [
        '',
        '<path d="M32 6 A26 26 0 0 1 32 58 A20 26 0 0 0 32 6Z"/>',
        '<path d="M32 6 A26 26 0 0 1 32 58Z"/>',
        '<path d="M32 6 A26 26 0 0 1 32 58 A14 26 0 0 1 32 6Z"/>',
        '<circle cx="32" cy="32" r="26"/>',
    ]
    shape = shapes[max(0, min(index, len(shapes) - 1))]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r="26" fill="#756587"/>
        <g fill="#F4D38E">{shape}</g>
        <g fill="#59466D" opacity=".20"><circle cx="23" cy="21" r="5"/>
        <circle cx="40" cy="35" r="7"/><circle cx="24" cy="45" r="3"/></g>
        <path d="M53 0Q53 9 62 9Q53 9 53 18Q53 9 44 9Z" fill="#F4D38E"/>
        </svg>'''
    return ft.Container(width=60, height=60, border_radius=30, bgcolor=background,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Image(src=svg, width=49, height=49))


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
        except asyncio.CancelledError:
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
            countdown = current.mode == "Pomodoro"
            seconds = current.seconds
            if current.mode == "Contínuo" and current.target:
                seconds = max(0, current.target - seconds)
            suffix = tr("restantes" if countdown else "estudados")
            time.value = f"{StudyTimer.format_time(seconds)} {suffix}"
            bar.visible = bool(current.target)
            if current.target:
                bar.value = max(0, min(1, 1 - current.seconds / current.target))
        if tick:
            slot.update()

    refresh(state)
    if bind_home:
        bind_home(refresh)
    return slot


def home_view(page: ft.Page, on_start=None, dark=False, on_toggle_theme=None, state=None, bind_home=None):
    initial_focus = state
    p = get_palette(dark)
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
                            border_radius=26, content=column(controls))

    def icon_box(icon, color=None, background=None, size=40):
        return ft.Container(width=size, height=size, border_radius=size / 2,
                            bgcolor=background or p.surface,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(icon, color=color or p.accent, size=size * .53))

    settings = get_settings()
    name = settings['display_name'] or 'estudante'
    goal = max(1, settings['daily_goal_minutes'] * 60)
    day = datetime.now().date().isoformat()
    committed = get_today_duration()
    allocation = live_allocation(state.recovery_id) if state and state.recovery_id else None

    def daily_total(current):
        nonlocal day, committed
        now = datetime.now().date().isoformat()
        if now != day:
            day = now
            committed = get_today_duration()
        if not current or not current.recovery_id:
            return committed
        elapsed = current.target - current.seconds if current.target else current.seconds
        return committed + live_seconds(allocation, elapsed, day)

    today = daily_total(state)
    streak = get_streak()
    ratio = min(1, today / goal)
    journey = get_achievements()
    accessory = get_wardrobe()['equipped_item']

    # Hora do dispositivo e tema visual são independentes.
    def sky_art(night):
        if night:
            sky = '''<path d="M54 9 A26 26 0 1 0 74 48 A24 24 0 0 1 54 9Z" fill="#FFF0C6"/>
            <g fill="#FFF0C6"><path d="M304 19q0 7 7 7q-7 0-7 7q0-7-7-7q7 0 7-7Z"/>
            <path d="M33 94q0 5 5 5q-5 0-5 5q0-5-5-5q5 0 5-5Z"/>
            <path d="M255 57q0 5 5 5q-5 0-5 5q0-5-5-5q5 0 5-5Z"/>
            <circle cx="113" cy="18" r="2"/><circle cx="327" cy="105" r="2.5"/></g>'''
            hill, cloud = p.night_hills
        else:
            sky = '''<g fill="#F4CC78" stroke="#F4CC78" stroke-width="2.5" stroke-linecap="round">
            <circle cx="52" cy="35" r="20" stroke="none"/>
            <path d="M52 6V0 M52 64v6 M23 35h-6 M81 35h6 M31 14l-5-5 M73 56l5 5 M73 14l5-5 M31 56l-5 5" fill="none"/></g>
            <path d="M255 48Q255 36 269 36Q279 18 292 35Q308 31 315 48Z" fill="#FFFDF9" opacity=".8"/>'''
            hill, cloud = p.day_hills
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 260" width="360" height="260">
        {sky}
        <path d="M0 186Q45 145 90 184Q151 144 202 187Q285 144 360 184V260H0Z" fill="{hill}" opacity=".8"/>
        <path d="M0 220Q49 188 104 220Q171 187 235 219Q300 190 360 220V260H0Z" fill="{cloud}"/>
        <path d="M0 247Q80 227 160 247Q250 226 360 247V260H0Z" fill="{p.background}"/>
        </svg>'''

    def is_night():
        h = datetime.now().hour
        return h >= 18 or h < 6

    def sky_gradient(night):
        colors = p.night_sky if night else p.day_sky
        return ft.LinearGradient(begin=ft.Alignment.TOP_CENTER,
                                 end=ft.Alignment.BOTTOM_CENTER,
                                 colors=[*colors, p.background])

    night_now = is_night()
    sky_image = ft.Image(src=sky_art(night_now), fit=ft.BoxFit.FILL)
    state = current_mood()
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
        mascot.src = dressed_src(state.mood.asset, accessory)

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
                    changed = False
                    night = is_night()
                    if night != night_now:
                        night_now = night
                        self.gradient = sky_gradient(night)
                        sky_image.src = sky_art(night)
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
                        self.update()
                    # Humor já era consultado a cada cinco segundos; evita
                    # despertar a cada segundo apenas para consultar o céu.
                    await asyncio.sleep(5)
            except asyncio.CancelledError:
                return

    logo_image = ft.Image(src='brand/lunary_horizontal_dark.png' if dark else 'brand/lunary_horizontal.png', width=180, height=53,
                          fit=ft.BoxFit.CONTAIN)
    logo = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
        logo_image,
        ft.Container(width=44, height=44, border_radius=24,
                     bgcolor=p.surface if dark else '#F1E9F3',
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
        content=column([title(f'Olá, {name}!', 30, '#FFFFFF' if dark else p.accent),
                        small('Mais um dia para brilhar.', p.text, 13)], 3))

    scene = ft.Stack(height=260, controls=[
        ft.Container(left=0, right=0, top=0, bottom=0, content=sky_image),
        ft.Container(left=0, right=0, bottom=17, height=12,
                     alignment=ft.Alignment.CENTER,
                     content=ft.Container(width=125, height=12, border_radius=20,
                                          bgcolor='#A797B9', opacity=.18)),
        ft.Container(left=0, right=0, top=0, bottom=0,
                     alignment=ft.Alignment.CENTER,
                     content=ft.Stack(width=250, height=250,
                                      alignment=ft.Alignment.CENTER,
                                      controls=[mascot, badge])),
    ])
    hero = LivingHome(gradient=sky_gradient(night_now), content=column([
        ft.Container(padding=ft.Padding(left=24, top=18, right=24, bottom=0),
                     content=column([logo, greeting], 9)),
        scene,
        ft.Container(bgcolor=p.background, padding=ft.Padding(left=24, top=0, right=24, bottom=8),
            content=ft.Column(spacing=5, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[title('Luna', 23, p.accent), mood_hearts,
                          ft.Container(bgcolor=p.lavender, border_radius=20, padding=6,
                              content=ft.Row(tight=True, spacing=5, controls=[
                                  ft.Icon(ft.Icons.PETS, size=13, color=p.accent),
                                  small(accessory['name'], p.accent, 11)]))])),
    ], 0))

    def metric(icon, value, label, subtitle, bg, fg):
        return ft.Container(expand=True, bgcolor=bg, padding=13, border_radius=26,
            content=column([ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[icon_box(icon, fg), small('✧', fg, 21)]),
                            title(value, 24, fg), small(label, fg), small(subtitle, fg, 10)], 7))

    today_note = 'Seu tempo floresce'
    if allocation:
        today_note = ('Includes current session. History updates on save.'
                      if i18n.LANGUAGE == 'en' else
                      'Inclui a sessão atual. O histórico é atualizado ao salvar.')
    summary = ft.Row(spacing=10, controls=[
        metric(ft.Icons.ACCESS_TIME, duration_label(today), 'Estudado hoje',
               today_note, p.green, p.green_text),
        metric(ft.Icons.LOCAL_FIRE_DEPARTMENT,
               f'{streak} ' + ('dia' if streak == 1 else 'dias'),
               'Minha sequência', 'Cultivando hábitos', p.pink, p.pink_text)])

    start = ft.Container(border_radius=26, padding=15, on_click=on_start,
        gradient=ft.LinearGradient(begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                                   colors=[p.button_start, p.button_end]),
        content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8,
                       controls=[ft.Icon(ft.Icons.PLAY_ARROW_ROUNDED, color=p.button_text, size=24),
                                 title('Começar a estudar', 18, p.button_text)]))


    goal_card = card([
        ft.Row(controls=[ft.Icon(ft.Icons.STAR_ROUNDED, color=p.gold_text, size=26),
                         ft.Container(expand=True, content=title('Minha meta diária', 19, p.gold_text)),
                         title(f'{int(ratio * 100)}%', 21, p.gold_text)]),
        progress(ratio, p.gold_fill, p.gold_track),
        small(f'{duration_label(today)} de {duration_label(goal)}', p.gold_text, 13),
        small('Meta concluída! Parabéns!' if ratio >= 1 else
              f'Faltam {duration_label(max(0, goal - today))} para sua meta.', p.gold_text),
    ], p.gold_surface)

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
            header, bar, amount, remaining = goal_card.content.controls
            header.controls[-1].value = f"{int(fraction * 100)}%"
            bar.value = fraction
            amount.value = tr(f"{duration_label(total)} de {duration_label(goal)}")
            remaining.value = tr("Meta concluída! Parabéns!" if fraction >= 1 else
                                 f"Faltam {duration_label(goal - total)} para sua meta.")
            if tick:
                metric_text.update()
                goal_card.update()
        bind_home(update)

    start = study_slot(start, initial_focus, on_start, p, bind_clock if bind_home else None)

    level = journey['level']
    next_level = journey['next_level']
    level_card = card([
        ft.Row(spacing=12, controls=[moon_phase(journey['level_index'], p.gold_surface),
            ft.Column(expand=True, spacing=4, controls=[small('MINHA JORNADA LUNAR', p.accent, 10),
                title(level['name'], 23),
                small(f"Nível {journey['level_index'] + 1} · {duration_label(journey['total'])}")])]),
        progress(journey['progress'], p.progress, p.background),
        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
            small('Próxima fase' if next_level else 'Nível máximo', p.accent),
            title(f"{int(journey['progress'] * 100)}%", 15, p.accent)]),
        small(f"Faltam {duration_label(journey['remaining'])} para {next_level['name']}." if next_level
              else 'Você alcançou a Lua cheia!', p.text),
    ], p.lavender)

    badges = journey['badges']
    unlocked = sum(bool(b['unlocked']) for b in badges)
    medals = []
    for b in badges:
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
        small('Pequenas vitórias, grandes jornadas.', p.accent),
        small('Veja sua coleção em Perfil → Minha jornada lunar.', p.muted, 10),
    ])

    return ft.Column(expand=True, spacing=0, scroll=ft.ScrollMode.AUTO,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                     controls=[hero, ft.Container(bgcolor=p.background,
                         padding=ft.Padding(left=24, top=4, right=24, bottom=24),
                         content=column([start, goal_card, summary, level_card, achievements], 12))])