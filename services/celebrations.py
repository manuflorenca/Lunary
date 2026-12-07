# LUNARY_MOBILE_V1
"""Celebrações de desbloqueios, sem alterar o cálculo de conquistas."""
import flet as ft
from services.achievements import get_achievements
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
        level_up = data['level_index'] > old_level
        if not new and not level_up:
            return
        p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
        rows = [ft.Text('✦  Uma nova estrelinha na sua jornada!  ✦', color=p.gold_text,
                        size=12, text_align=ft.TextAlign.CENTER),
                ft.Image(src='luna/luna_celebrating_animated.webp', width=155, height=155,
                         fit=ft.BoxFit.CONTAIN,
                         error_content=ft.Image(src='luna/luna_front.png', width=155, height=155)),
                ft.Text('Você conseguiu!', color=p.accent, size=23,
                        font_family='Fredoka', weight=ft.FontWeight.BOLD)]
        if level_up:
            rows.append(ft.Text(f"{data['level']['moon']}  Nova fase: {data['level']['name']}",
                                color=p.gold_text, weight=ft.FontWeight.BOLD))
        for badge in new:
            rows.append(ft.Container(bgcolor=p.lavender, border_radius=16, padding=10,
                content=ft.Column(spacing=3, controls=[
                    ft.Text(f"{badge['icon']}  {badge['name']}", color=p.accent,
                            weight=ft.FontWeight.BOLD),
                    ft.Text(badge['description'], color=p.muted, size=12)])))
        async def close(e):
            dialog.open = False
            dialog.update()
        dialog = ft.AlertDialog(modal=True, bgcolor=p.background,
            title=ft.Text('Conquista desbloqueada!', font_family='Fredoka', color=p.accent),
            content=ft.Container(width=285, content=ft.Column(height=310, spacing=8,
                scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=rows)), actions=[ft.TextButton('Continuar', on_click=close)])
        page.show_dialog(dialog)
    except Exception as exc:
        # Nunca bloquear o salvamento da sessão por causa de uma animação.
        print('Conquistas: não foi possível exibir a celebração:', exc)
