"""Comemoração agrupada após a gravação, sem modificar o estado da sessão."""
import asyncio
from contextlib import closing
from datetime import date

import flet as ft

from services.achievement_art import badge_image, phase_image
from services.achievements import LEVELS, calculate_achievements
from services.database import get_connection
from services.i18n import tr
from services.lunar_collection import grant, TITLES
from services.universe import get_universe, STYLE
from services.luna_accessories import dressed_src


def entries(data):
    return [b for group in ('badges', 'week', 'month', 'history')
            for b in data[group] if b['unlocked']]


def snapshot():
    try:
        data = get_universe()
        return data['level_index'], {b['id'] for b in entries(data)}
    except Exception as exc:
        print('Conquistas: não foi possível consultar:', exc)


def recognize_cycle(page):
    previous = snapshot()
    try:
        with closing(get_connection()) as db, db:
            grant(db, ['cycle'], date.today())
        celebrate_new(page, previous)
    except Exception as exc:
        print('Conquistas: não foi possível registrar o ciclo:', exc)


def celebrate_new(page, previous):
    if previous is None:
        return
    try:
        data = get_universe()
        old_level, old_badges = previous
        new = [b for b in entries(data) if b['id'] not in old_badges]
        levels = [i for i in range(old_level + 1, data['level_index'] + 1)
                  if f'phase:{i}' not in old_badges]
        if levels or new:
            show_celebration(page, levels, new)
            # A mesma operação pode ser retomada. O próximo snapshot já lê os IDs do SQLite.
            old_badges.update(b['id'] for b in new)
            old_badges.update(f'phase:{i}' for i in levels)
            return True
    except Exception as exc:
        print('Conquistas: não foi possível exibir a celebração:', exc)


def preview_celebration(page):
    sample = calculate_achievements([])['badges'][0]
    sample.update(id='paw', rank=STYLE['paw'][0], reward=TITLES['paw'])
    show_celebration(page, [], [dict(sample, unlocked=True)], demo=True)


def show_celebration(page, levels, badges, demo=False):
    if not badges and not levels:
        return
    height = float(getattr(page, 'height', None) or 780)
    width = float(getattr(page, 'width', None) or 390)
    compact = height < 710 or width < 355
    size = 116 if compact else 146
    gold, cream, soft = '#FFE1A3', '#FFF4E0', '#FAEAFD'
    prizes = sorted(badges, key=lambda b: (b.get('rank', 0), bool(b.get('reward'))), reverse=True)
    for index in reversed(levels):
        phase = LEVELS[index]
        prizes.append(dict(phase=index, name=phase['name'], description=f"{phase['hours']}h"))
    primary, *others = prizes

    def art(item, width):
        return (phase_image(item['phase'], width) if 'phase' in item
                else badge_image(item, width))

    def label(value, points=14, color=None, heading=False):
        return ft.Text(tr(value), size=points, color=color or cream,
                       font_family='Fredoka' if heading else None,
                       weight=ft.FontWeight.BOLD if heading else ft.FontWeight.NORMAL,
                       text_align=ft.TextAlign.CENTER)

    def reward(item):
        if not item.get('reward'):
            return []
        return [ft.Container(padding=10, border_radius=16, bgcolor=cream,
                content=label(tr('Você desbloqueou') + ' · ' + tr(item['reward']), 14, "#644872", True))]

    # Só fecha esta comemoração, inclusive se outro diálogo estiver na pilha.
    async def close(e):
        if dialog.open:
            dialog.open = False
            dialog.update()

    medal = ft.Container(content=art(primary, size), animate_scale=220)
    sparks = ft.Stack(width=size+48, height=size, opacity=0, animate_opacity=180, controls=[
        ft.Icon(ft.Icons.AUTO_AWESOME, color=gold, size=points, left=x, top=y)
        for x, y, points in [(4, size*.22, 20), (size+21, size*.12, 15), (size+16, size*.72, 22)]])
    headline = ('Nova conquista!' if badges else 'Uma nova fase!') if not others else (
        tr('Você desbloqueou {n} conquistas!').format(n=len(prizes)))
    luna_size = 134 if compact else 184
    luna = ft.Image(src=dressed_src('luna/luna_front.png'), width=luna_size, height=luna_size,
                    fit=ft.BoxFit.CONTAIN, error_content=ft.Image(src='luna/luna_celebrating.png'))
    content = [
        ft.Row(alignment=ft.MainAxisAlignment.CENTER, wrap=True, spacing=7, controls=[
            ft.Icon(ft.Icons.AUTO_AWESOME, size=14, color=gold),
            ft.Text(tr('UM MOMENTO PARA CELEBRAR'), color=gold, size=11, weight=ft.FontWeight.BOLD),
            ft.Icon(ft.Icons.AUTO_AWESOME, size=14, color=gold)]),
        *([label('PRÉVIA · não altera seu progresso', 12, soft)] if demo else []),
        label(headline, 28 if compact or others else 35, cream, True),
        ft.Column(spacing=6, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Image(width=110, height=19, src=(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 110 20">'
                '<path fill="#FFE1A3" d="M55 0Q57 8 65 10Q57 12 55 20Q53 12 45 10Q53 8 55 0"/>'
                '<path fill="none" stroke="#FFE1A3" stroke-width="1.4" '
                'd="M12 3Q13 9 19 10Q13 11 12 17Q11 11 5 10Q11 9 12 3Z '
                'M98 3Q99 9 105 10Q99 11 98 17Q97 11 91 10Q97 9 98 3Z"/></svg>')),
            ft.Stack(width=size+48, height=size, alignment=ft.Alignment.CENTER, controls=[medal, sparks])]),
        label('MEDALHA DESBLOQUEADA' if badges else 'Fases lunares', 12, gold),
        label(primary['name'], 25 if compact else 30, cream, True),
        label(primary['description'], 15, soft),
        *reward(primary),
        luna,
        label('“Olha só o quanto crescemos juntos!”', 14, soft),
    ]
    if others:
        content.append(ft.Divider(color='#66FFF4E0'))
        for item in others:
            content.append(ft.Container(bgcolor='#44503270', padding=10, border_radius=18,
                content=ft.Row(controls=[art(item, 52), ft.Column(expand=True, tight=True, spacing=4,
                    controls=[label(item['name'], 16, heading=True), label(item['description'], 13),
                              *reward(item)])])))
    # Fundo vetorial: sem textos rasterizados, respeita o tamanho da tela.
    sky = '''<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844" preserveAspectRatio="none">
    <defs><linearGradient id="c" x2="0" y2="1"><stop stop-color="#D5AFE9" stop-opacity=".65"/><stop offset="1" stop-color="#79569C" stop-opacity=".35"/></linearGradient><radialGradient id="g"><stop stop-color="#E1B6F0" stop-opacity=".34"/><stop offset="1" stop-color="#D5A5EC" stop-opacity="0"/></radialGradient></defs>
    <ellipse cx="195" cy="495" rx="210" ry="270" fill="url(#g)"/>
    <g fill="#F9DB9C"><path d="M37 156q0 9 9 9q-9 0-9 9q0-9-9-9q9 0 9-9Z M347 295q0 7 7 7q-7 0-7 7q0-7-7-7q7 0 7-7Z M30 435q0 7 7 7q-7 0-7 7q0-7-7-7q7 0 7-7Z M359 493q0 10 10 10q-10 0-10 10q0-10-10-10q10 0 10-10Z"/><circle cx="35" cy="82" r="2"/><circle cx="355" cy="100" r="2.5"/><circle cx="54" cy="315" r="1.8"/><circle cx="350" cy="390" r="2"/><circle cx="42" cy="585" r="2"/></g>
    <path d="M0 0H92Q78 46 40 34Q20 60 0 48Z M390 0H310Q317 36 346 35Q361 58 390 49Z" fill="url(#c)"/>
    <path d="M0 674Q24 625 58 662Q88 641 111 683Q150 670 178 710Q214 666 255 688Q286 645 321 675Q362 616 390 651V844H0Z" fill="url(#c)"/>
    <path d="M0 797Q38 759 77 802Q115 783 145 824Q199 787 245 824Q283 776 325 797Q358 757 390 779V844H0Z" fill="#C3A0DE" opacity=".35"/>
    </svg>'''
    body = ft.Column(expand=True, spacing=8 if compact else 14, scroll=ft.ScrollMode.AUTO,
        alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=content)
    button = ft.Container(bgcolor=cream, padding=15, border_radius=28, on_click=close,
        alignment=ft.Alignment.CENTER, content=label('Continuar minha jornada', 17, '#59406F', True))
    front = ft.SafeArea(content=ft.Container(alignment=ft.Alignment.CENTER,
        content=ft.Container(width=510, padding=ft.Padding.symmetric(horizontal=20, vertical=14),
            content=ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                              controls=[body, button]))))
    scene = ft.Container(width=width, height=height, gradient=ft.LinearGradient(
        begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
        colors=['#36253F', '#5B3D71', '#895DA1', '#573E70']),
        content=ft.Stack(expand=True, controls=[
            ft.Container(left=0, right=0, top=0, bottom=0, content=ft.Image(src=sky, fit=ft.BoxFit.FILL)),
            ft.Container(left=0, right=0, top=0, bottom=0, content=front)]))
    dialog = ft.BottomSheet(fullscreen=True, scrollable=True, draggable=False, dismissible=False,
        use_safe_area=True, show_drag_handle=False, bgcolor='#3E2859', barrier_color='#3E2859',
        elevation=0, size_constraints=ft.BoxConstraints(max_width=max(1, width)),
        shape=ft.RoundedRectangleBorder(radius=0), content=scene)
    page.show_dialog(dialog)

    # O conteúdo e o botão já estão disponíveis mesmo sem suporte a animação.
    async def reveal():
        try:
            service = next((s for s in page.services if isinstance(s, ft.SemanticsService)), None)
            if service is None:
                service = ft.SemanticsService()
                page.services.append(service)
                page.update()
            flags = await asyncio.wait_for(service.get_accessibility_features(), timeout=1)
            if flags.disable_animations or flags.reduce_motion or flags.accessible_navigation:
                return
            if not dialog.open:
                return
            luna.src = dressed_src('luna/luna_celebrating_animated.webp')
            for scale, opacity, delay in [(1.055, 1, .28), (1, 0, 0)]:
                if not dialog.open:
                    return
                medal.scale = scale
                sparks.opacity = opacity
                dialog.update()
                await asyncio.sleep(delay)
        except Exception as exc:
            print('Animação da conquista:', exc)

    if hasattr(page, 'run_task'):
        page.run_task(reveal)
