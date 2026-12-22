"""Biblioteca do Lunary Sounds. O player pertence à página, não a esta tela."""
import flet as ft

from services.ambient import available
from services.i18n import tr
from services.sound_catalog import SOUNDS
from styles.appearance import get_palette
from styles.premium import surface_border


def open_sounds(page, ambient):
    if ambient.refresh:
        return
    dark = page.theme_mode == ft.ThemeMode.DARK
    p = get_palette(dark)
    small = (page.width or 390) < 360
    gap = 14 if small else 20
    cards = {}
    message = ft.Text(size=13, color=p.pink_text, visible=False)
    save_error = ''

    def heading(value, size):
        return ft.Text(tr(value), size=size, color=p.text, font_family='Fredoka',
                       weight=ft.FontWeight.BOLD)

    def caption(value):
        return ft.Text(tr(value), size=13, color=p.muted)

    def refresh():
        if not sheet.open:
            return
        current = ambient.selected
        playing = ambient.state == 'playing'
        name.value = tr(SOUNDS[current].name)
        state.value = tr('Prévia' if playing and ambient.preview else 'Reproduzindo' if playing
                         else {'paused': 'Pausado', 'loading': 'Carregando áudio…'}.get(ambient.state, 'Selecionado'))
        master.value = ambient.preferences['enabled']
        slider.value = ambient.preferences['tracks'][current]['volume']
        percent.value = f'{slider.value:.0f}%'
        position_warning = ('O Windows ainda não confirmou a posição do áudio.'
                            if playing and ambient.position_unconfirmed else '')
        message.value = tr(save_error or ambient.last_error or position_warning)
        message.visible = bool(message.value)
        for key, (card, action, icon) in cards.items():
            selected = current == key
            card.bgcolor = p.lavender if selected else p.surface
            action.icon = ft.Icons.PAUSE_ROUNDED if selected and playing else ft.Icons.PLAY_ARROW_ROUNDED
            action.tooltip = tr('Pausar' if selected and playing else 'Reproduzir') + ' · ' + tr(SOUNDS[key].name)
            action.bgcolor = p.accent if selected else p.background
            action.icon_color = p.button_text if selected else p.accent
            icon.color = p.accent if not selected else p.text
        try:
            sheet.update()
        except RuntimeError:
            return

    async def apply():
        nonlocal save_error
        try:
            ambient.save()
            save_error = ''
        except OSError:
            save_error = 'Não foi possível salvar as preferências.'
        await ambient.sync()

    async def master_change(e):
        ambient.set_enabled(bool(e.control.value))
        await apply()

    async def slider_change(e):
        percent.value = f'{round(e.control.value)}%'
        try:
            percent.update()
        except RuntimeError:
            return

    async def slider_end(e):
        track = ambient.preferences['tracks'][ambient.selected]
        track['volume'] = max(0, min(100, round(e.control.value)))
        await apply()

    async def dismiss(e):
        if ambient.refresh is refresh:
            ambient.refresh = None
            if ambient.preview:
                ambient.preview = ambient.user_paused = False
                await ambient.sync()

    async def close(e):
        sheet.open = False
        try:
            sheet.update()
        except RuntimeError:
            pass
        await dismiss(e)

    def row(key, sound):
        async def play(e):
            ambient.toggle(key)
            await apply()

        async def select(e):
            ambient.select(key)
            await apply()

        icon = ft.Icon(getattr(ft.Icons, sound.icon), size=24)
        action = ft.IconButton(on_click=play, icon_size=24)
        info = ft.Container(expand=True, on_click=select, content=ft.Row(spacing=11, controls=[
            icon, ft.Column(expand=True, tight=True, spacing=2, controls=[
                heading(sound.name, 16), caption(sound.caption)])]))
        card = ft.Container(border_radius=17, border=surface_border(p), padding=ft.Padding.symmetric(horizontal=13, vertical=9),
                            content=ft.Row(spacing=6, controls=[info, action]))
        cards[key] = card, action, icon
        return card

    name = heading('', 21)
    state = caption('')
    percent = caption('')
    master = ft.Switch(active_color=p.accent, on_change=master_change)
    slider = ft.Slider(expand=True, min=0, max=100, divisions=100, active_color=p.accent,
                       inactive_color=p.track, on_change=slider_change, on_change_end=slider_end)
    summary = ft.Container(border_radius=24, padding=14, gradient=ft.LinearGradient(
        begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
        colors=['#4A3459', p.surface] if dark else [p.lavender, p.surface]),
        content=ft.Column(spacing=0, controls=[
            ft.Row(controls=[
                ft.Column(expand=True, spacing=3, controls=[state, name]),
                ft.Image(src='luna/luna_sleeping.png', width=82, height=62, fit=ft.BoxFit.CONTAIN)]),
            ft.Row(spacing=0, controls=[
                ft.Icon(ft.Icons.VOLUME_UP_ROUNDED, size=20, color=p.accent), slider, percent])]))
    header = ft.Row(controls=[ft.Container(expand=True, content=heading('Lunary Sounds', 24)),
                              ft.IconButton(icon=ft.Icons.CLOSE, icon_color=p.accent,
                                            tooltip=tr('Fechar'), on_click=close)])
    switch = ft.Row(controls=[ft.Column(expand=True, tight=True, spacing=2, controls=[
        heading('Usar no foco', 17), caption('O som acompanha o estudo e pausa nos intervalos.')]), master])
    library = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=9,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            switch, caption('Fora do foco, a prévia termina ao sair.'),
            *[row(key, sound) for key, sound in SOUNDS.items() if available(key, windows=ambient.windows)],
            ft.Container(height=8)])
    intro = [caption('Sons para acompanhar sua concentração.'), summary, message]
    if page.height and page.height < 520:
        # Em paisagem o painel de volume rola junto com os cartões.
        library.controls[0:0] = intro
        intro = []
    panel = ft.Column(spacing=9, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                      controls=[header, *intro, library])
    sheet = ft.BottomSheet(on_dismiss=dismiss, fullscreen=True, scrollable=True, show_drag_handle=False,
        use_safe_area=True, draggable=False, bgcolor=p.background, shape=ft.RoundedRectangleBorder(radius=0),
        size_constraints=ft.BoxConstraints(max_width=540),
        content=ft.SafeArea(content=ft.Container(width=540, height=page.height or 760, padding=gap, content=panel)))
    page.show_dialog(sheet)
    ambient.refresh = refresh
    refresh()
