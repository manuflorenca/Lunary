# LUNARY_CELEBRATIONS_FULLSCREEN_V3
"""Celebrações em tela cheia, sem mudar histórico ou cronômetro."""
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import asyncio
import flet as ft
from services.achievements import get_achievements, LEVELS
from services.achievement_art import badge_image, phase_image
from services.luna_accessories import dressed_src


def snapshot():
    try:
        data = get_achievements()
        return (data['level_index'], {b['name'] for b in data['badges'] if b['unlocked']})
    except Exception as exc:
        print('Conquistas: não foi possível consultar:', exc)
        return None


def celebrate_new(page, previous):
    if previous is None:
        return
    try:
        data = get_achievements()
        old_level, old_badges = previous
        new = [b for b in data['badges'] if b['unlocked'] and b['name'] not in old_badges]
        levels = list(range(old_level + 1, data['level_index'] + 1))
        if levels or new:
            show_celebration(page, levels, new)
            return True
    except Exception as exc:
        print('Conquistas: não foi possível exibir a celebração:', exc)


def preview_celebration(page):
    # Demonstração visual: nenhum registro é gravado, mesmo se o nível estiver bloqueado.
    show_celebration(page, [min(2, len(LEVELS)-1)], [], demo=True)


def show_celebration(page, levels, badges, demo=False):
    if not levels and not badges:
        return
    lunar = bool(levels)
    primary = LEVELS[levels[-1]] if lunar else badges[0]
    description = (f"{primary['hours']} horas de dedicação aos estudos" if lunar
                   else primary['description'])
    # Layout adaptado à altura da janela, com rolagem para telas pequenas.
    height = float(page.height or 780)
    compact = height < 690
    gold, cream, soft = '#F6D99B', '#FFF3DF', '#EEDCF6'
    def text(value, size, color=cream, bold=False, font=None):
        return ft.Text(tr(value), size=size, color=color, font_family=font,
            weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL,
            text_align=ft.TextAlign.CENTER)
    def headline(value, size):
        return text(value, size, cream, True, 'Fredoka')
    def stars(size=17):
        return text('✧       ✦       ✧', size, gold)
    art_size = 116 if compact else 150
    art = phase_image(levels[-1], art_size) if lunar else badge_image(primary, art_size)
    prize = ft.Container(opacity=.30, animate_opacity=650,
        content=ft.Column(spacing=5, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[stars(), art,
                text(f'NÍVEL {levels[-1]+1:02d} DESBLOQUEADO' if lunar else 'MEDALHA DESBLOQUEADA', 12, gold, True),
                headline(primary['name'], 27 if compact else 32),
                text(description, 13, soft)]))
    # Reutiliza a animação e o acessório equipado, inclusive o ossinho.
    luna_size = 145 if compact else 193
    luna = ft.Image(src=dressed_src('luna/luna_celebrating_animated.webp'),
        width=luna_size, height=luna_size, fit=ft.BoxFit.CONTAIN,
        error_content=ft.Image(src='luna/luna_front.png', width=luna_size, height=luna_size, fit=ft.BoxFit.CONTAIN))
    additional = [(LEVELS[i]['name'], f"{LEVELS[i]['hours']}h de estudo", phase_image(i, 44))
                  for i in levels[:-1]]
    additional += [(b['name'], b['description'], badge_image(b, 44))
                   for b in (badges if lunar else badges[1:])]
    extras = []
    if additional:
        extras.append(text('E tem mais estrelinhas!', 14, gold, True))
        for name, detail, icon in additional:
            extras.append(ft.Container(bgcolor='#755394', border_radius=16, padding=10,
                content=ft.Row(spacing=8, controls=[icon, ft.Column(expand=True, spacing=2, controls=[
                    ft.Text(tr(name), size=14, color=cream, weight=ft.FontWeight.BOLD),
                    ft.Text(tr(detail), size=12, color=soft)])])))
    # Fundo vetorial: sem textos rasterizados, respeita o tamanho da tela.
    sky = '''<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844" preserveAspectRatio="none">
    <defs><linearGradient id="c" x2="0" y2="1"><stop stop-color="#D5AFE9" stop-opacity=".65"/><stop offset="1" stop-color="#79569C" stop-opacity=".35"/></linearGradient><radialGradient id="g"><stop stop-color="#E1B6F0" stop-opacity=".34"/><stop offset="1" stop-color="#D5A5EC" stop-opacity="0"/></radialGradient></defs>
    <ellipse cx="195" cy="495" rx="210" ry="270" fill="url(#g)"/>
    <g fill="#F9DB9C"><path d="M37 156q0 9 9 9q-9 0-9 9q0-9-9-9q9 0 9-9Z M347 295q0 7 7 7q-7 0-7 7q0-7-7-7q7 0 7-7Z M30 435q0 7 7 7q-7 0-7 7q0-7-7-7q7 0 7-7Z M359 493q0 10 10 10q-10 0-10 10q0-10-10-10q10 0 10-10Z"/><circle cx="35" cy="82" r="2"/><circle cx="355" cy="100" r="2.5"/><circle cx="54" cy="315" r="1.8"/><circle cx="350" cy="390" r="2"/><circle cx="42" cy="585" r="2"/></g>
    <path d="M0 0H92Q78 46 40 34Q20 60 0 48Z M390 0H310Q317 36 346 35Q361 58 390 49Z" fill="url(#c)"/>
    <path d="M0 674Q24 625 58 662Q88 641 111 683Q150 670 178 710Q214 666 255 688Q286 645 321 675Q362 616 390 651V844H0Z" fill="url(#c)"/>
    <path d="M0 797Q38 759 77 802Q115 783 145 824Q199 787 245 824Q283 776 325 797Q358 757 390 779V844H0Z" fill="#C3A0DE" opacity=".35"/>
    </svg>'''
    async def close(e):
        if sheet.open:
            sheet.open = False
            sheet.update()
    # A área central pode rolar; o botão fica sempre acessível no rodapé.
    body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=10 if compact else 14,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Container(height=8),
            text('✦  UM MOMENTO PARA CELEBRAR  ✦', 11, gold, True),
            *([text('PRÉVIA · não altera seu progresso', 11, soft)] if demo else []),
            headline('Uma nova fase!' if lunar else 'Nova conquista!', 31 if compact else 36),
            prize,
            ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=7,
                controls=[text('✧', 23, gold), luna, text('✦', 23, gold)]),
            text('“Olha só o quanto crescemos juntos!”', 14, soft),
            text('─  ♡  ─', 17, gold), *extras])
    button = ft.Container(bgcolor=cream, border_radius=28, padding=16,
        alignment=ft.Alignment.CENTER, on_click=close,
        content=text('Continuar minha jornada', 17, '#59406F', True, 'Fredoka'))
    front = ft.SafeArea(content=ft.Container(padding=ft.Padding(left=24, right=24, top=12, bottom=16),
        content=ft.Column(expand=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[body, button])))
    scene = ft.Container(expand=True, width=float(page.width or 390), height=height, gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER,
        end=ft.Alignment.BOTTOM_CENTER, colors=['#3E2859','#79509B','#AD80C8','#6B4D90']),
        content=ft.Stack(expand=True, controls=[
            ft.Container(left=0,right=0,top=0,bottom=0,content=ft.Image(src=sky,fit=ft.BoxFit.FILL)),
            ft.Container(left=0,right=0,top=0,bottom=0,content=front)]))
    # Modal nativo sem margem branca, sem barra de navegação do Lunary.
    sheet = ft.BottomSheet(fullscreen=True, scrollable=True, dismissible=False,
        draggable=False, show_drag_handle=False, use_safe_area=True, elevation=0,
        bgcolor='#3E2859', barrier_color='#3E2859',
        shape=ft.RoundedRectangleBorder(radius=0),
        size_constraints=ft.BoxConstraints(max_width=max(1, float(page.width or 390))),
        content=scene)
    page.show_dialog(sheet)
    async def reveal():
        try:
            await asyncio.sleep(.12)
            if sheet.open:
                prize.opacity = 1
                prize.update()
        except Exception as exc:
            print('Animação da conquista:', exc)
    try:
        page.run_task(reveal)
    except Exception:
        prize.opacity = 1
        page.update()
