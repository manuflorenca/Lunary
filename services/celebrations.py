# LUNARY_ACHIEVEMENTS_V2
"""Celebrações visuais sem interferir no cronômetro e nos alarmes."""
import asyncio
import flet as ft
from services.achievements import get_achievements, LEVELS
from services.achievement_art import badge_image, phase_image
from styles.appearance import get_palette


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
        new_levels = list(range(old_level+1, data['level_index']+1))
        if not new and not new_levels:
            return
        p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
        lunar = bool(new_levels)
        primary = LEVELS[new_levels[-1]] if lunar else new[0]
        name = primary['name']
        description = f"{primary['hours']} horas de dedicação aos estudos" if lunar else primary['description']
        heading = 'Uma nova fase!' if lunar else 'Nova conquista!'
        image = phase_image(new_levels[-1], 115) if lunar else badge_image(primary, 115)

        def centered(value, size, color, bold=False, font=None):
            return ft.Text(value, size=size, color=color, font_family=font,
                weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL, text_align=ft.TextAlign.CENTER)

        # Uma mesma sessão pode desbloquear mais de uma recompensa.
        additional = [(LEVELS[i]['name'], f"{LEVELS[i]['hours']}h de estudo", phase_image(i, 43))
                      for i in new_levels[:-1]]
        additional += [(b['name'], b['description'], badge_image(b, 43))
                       for b in (new if lunar else new[1:])]
        extras = []
        if additional:
            extras.append(centered('E tem mais estrelinhas!', 12, p.accent, True))
            for label, detail, icon in additional:
                extras.append(ft.Container(bgcolor=p.lavender, padding=8, border_radius=14,
                    content=ft.Row(spacing=8, controls=[icon, ft.Column(expand=True, spacing=2, controls=[
                        ft.Text(label, color=p.text, weight=ft.FontWeight.BOLD, size=13),
                        ft.Text(detail, color=p.muted, size=11)])])))

        prize = ft.Container(opacity=0.35, animate_opacity=600,
            content=ft.Column(spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                centered('✧     ✦     ✧', 18, '#F7D995'), image,
                centered(f'NÍVEL {new_levels[-1]+1:02d} DESBLOQUEADO' if lunar else 'MEDALHA DESBLOQUEADA', 10, '#F2D69B', True),
                centered(name, 24, '#FFF2D4', True, 'Fredoka'),
                centered(description, 12, '#E9D9F5'),
            ]))
        scene = ft.Container(border_radius=22, padding=12,
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                colors=['#372444', '#795994', '#4D3B66']),
            content=ft.Column(spacing=7, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                centered('✦  UM MOMENTO PARA CELEBRAR  ✦', 10, '#F2D69B', True),
                centered(heading, 25, '#FFF2FA', True, 'Fredoka'), prize,
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=5, controls=[
                    centered('✧', 23, '#F2D69B'),
                    ft.Image(src='luna/luna_celebrating_animated.webp', width=98, height=98, fit=ft.BoxFit.CONTAIN,
                             error_content=ft.Image(src='luna/luna_front.png', width=98, height=98)),
                    centered('✦', 23, '#F2D69B')]),
                centered('“Olha só o quanto crescemos juntos!”', 12, '#F4E5F9'),
            ]))
        async def close(e):
            dialog.open = False
            dialog.update()
        height = max(220, min(500, int((page.height or 720)*.60)))
        dialog = ft.AlertDialog(modal=True, bgcolor=p.background,
            content=ft.Container(width=300, content=ft.Column(height=height, spacing=9,
                scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[scene, *extras])),
            actions=[ft.Container(bgcolor=p.accent, border_radius=18, padding=13,
                on_click=close, alignment=ft.Alignment.CENTER,
                content=centered('Continuar minha jornada', 14, p.button_text, True))])
        page.show_dialog(dialog)

        async def reveal():
            try:
                await asyncio.sleep(.12)
                if dialog.open:
                    prize.opacity = 1.0
                    prize.update()
            except Exception as exc:
                print('Animação da conquista:', exc)
        # Deixe a medalha visível mesmo se o cliente não iniciar a animação.
        try:
            page.run_task(reveal)
        except Exception:
            prize.opacity = 1.0
            page.update()
    except Exception as exc:
        print('Conquistas: não foi possível exibir a celebração:', exc)
