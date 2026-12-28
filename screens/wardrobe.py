# LUNARY_CAMARIM_V3
"""Camarim: experimentar é visual; equipar continua validado no serviço."""
# LUNARY_I18N_V1
from services.i18n import tr
from services.celebrations import snapshot, celebrate_new
import sqlite3
import flet as ft
from styles.appearance import get_palette
from styles.premium import room_art, room_fade, surface_border
from services.wardrobe import get_wardrobe, equip_accessory, NO_ACCESSORY, NO_ACCESSORY_ID
from services.luna_accessories import accessory_icon, dressed_src
from services.statistics import duration_label


def wardrobe_view(page: ft.Page, on_back):
    p = get_palette(page.theme_mode == ft.ThemeMode.DARK)
    data = get_wardrobe()
    selected_filter = 'all'
    filters = [('all', 'Todos'), ('available', 'Disponíveis'), ('locked', 'Bloqueados')]
    poses = [('luna/luna_idle.webp', 'Acordada'),
             ('luna/luna_studying_animated.webp', 'Estudando'),
             ('luna/luna_sleeping_animated.webp', 'Descansando'),
             ('luna/luna_celebrating_animated.webp', 'Comemorando')]

    def title(value, size=18, color=None, center=False):
        return ft.Text(tr(value), size=size, font_family='Fredoka',
                       weight=ft.FontWeight.BOLD, color=color or p.text,
                       text_align=ft.TextAlign.CENTER if center else None)

    def note(value, size=12, color=None, center=False):
        return ft.Text(tr(value), size=size, color=color or p.muted,
                       text_align=ft.TextAlign.CENTER if center else None)

    def action(label, handler, primary=False, disabled=False, expand=False):
        return ft.Container(expand=expand, disabled=disabled, on_click=handler,
            bgcolor=(p.accent if primary else p.lavender) if not disabled else p.track,
            border_radius=13, padding=10, alignment=ft.Alignment.CENTER,
            content=ft.Text(tr(label), size=12, weight=ft.FontWeight.BOLD,
                color=p.button_text if primary and not disabled else p.accent,
                text_align=ft.TextAlign.CENTER))

    def bar(value, earned=False):
        return ft.ProgressBar(value=max(0, min(1, value)), height=7, bar_height=7,
            border_radius=8, track_gap=0, bgcolor=p.track,
            color=p.gold_fill if earned else p.progress)

    def avatar(item, size=190, pose=None):
        src = dressed_src(pose or poses[0][0], item)
        return ft.Image(src=src, width=size, height=size, fit=ft.BoxFit.CONTAIN,
            error_content=ft.Image(src='luna/luna_front.png', width=size, height=size,
                                   fit=ft.BoxFit.CONTAIN))

    def requirement(item):
        return 'Visual padrão' if not item['hours'] else f"{item['hours']}h de estudo"

    def progress_value(item):
        target = item['hours'] * 3600
        return 1 if not target else max(0, min(1, (target-item['remaining'])/target))

    hero = ft.Column(spacing=6, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    count = note('')
    collection_bar = bar(0)
    filter_row = ft.Row(wrap=True, spacing=6, run_spacing=6)
    items_column = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    status = note('', center=True)
    status.visible = False

    async def equip(item_id):
        # Nunca usa a prévia como autorização. O serviço valida as horas no SQLite.
        nonlocal data
        try:
            before = snapshot()
            equip_accessory(item_id)
            data = get_wardrobe()
            status.value = tr(
                'Acessório retirado. Luna voltou ao visual padrão! ♡'
                if item_id == NO_ACCESSORY_ID
                else 'Visual da Luna atualizado! ♡'
            )
            status.color = p.green_text
        except (ValueError, sqlite3.Error) as exc:
            status.value = tr(str(exc) if isinstance(exc, ValueError) else 'Não foi possível salvar o acessório.')
            status.color = p.pink_text
            status.visible = True
            page.update()
            return False
        status.visible = True
        render()
        page.update()
        celebrate_new(page, before)
        return True

    def open_preview(item):
        pose_index = 0
        art = avatar(item, size=180)
        pose_label = note(poses[0][1], center=True)
        preview_status = note('', center=True)
        is_none = item['id'] == NO_ACCESSORY_ID
        unlocked = True if is_none else item['unlocked']
        equipped = item['id'] == data['equipped']

        async def change_pose(e):
            nonlocal pose_index
            pose_index = (pose_index + 1) % len(poses)
            src, label = poses[pose_index]
            art.src = dressed_src(src, item)
            pose_label.value = tr(label)
            page.update()

        async def close(e):
            dialog.open = False
            try:
                dialog.update()
            except RuntimeError:
                pass

        async def save(e):
            if await equip(item['id']):
                await close(e)
            else:
                preview_status.value = tr(status.value)
                preview_status.color = p.pink_text
                page.update()

        explanation = (
            'Visual padrão já está ativo.' if (is_none and equipped) else
            'Retira o acessório atual mantendo a coleira original da Luna.' if is_none else
            'Já está equipado.' if equipped else
            'Você pode equipar este acessório agora.' if unlocked else
            'Faltam ' + duration_label(item['remaining']) + ' para desbloquear.'
        )
        confirm_label = 'Retirar acessório' if is_none else 'Equipar acessório'
        dialog = ft.AlertDialog(modal=True, bgcolor=p.background,
            title=title('Experimentar', 22),
            content=ft.Container(width=285, content=ft.Column(
                height=max(200, min(420, int((page.height or 720)*.57))),
                spacing=8, scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Container(bgcolor=p.lavender, border_radius=24, padding=8,
                        alignment=ft.Alignment.CENTER, content=art),
                    title(item['name'], 20, center=True),
                    ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8, controls=[
                        pose_label, ft.TextButton(tr('Trocar pose'), on_click=change_pose)]),
                    note(explanation, color=p.green_text if unlocked else p.muted, center=True),
                    note('Só uma prévia. Seu visual não muda até você equipar.', 11, center=True),
                    preview_status,
                    *([action(confirm_label, save, primary=True)] if unlocked and not equipped else []),
                ])),
            actions=[ft.TextButton(tr('Fechar'), on_click=close)])
        page.show_dialog(dialog)

    def preview_handler(item):
        async def handler(e):
            open_preview(item)
        return handler

    def equip_handler(item):
        async def handler(e):
            await equip(item['id'])
        return handler

    def filter_handler(key):
        async def handler(e):
            nonlocal selected_filter
            selected_filter = key
            render_collection()
            page.update()
        return handler

    def no_accessory_card():
        item = {**NO_ACCESSORY, 'unlocked': True, 'remaining': 0}
        active = data['equipped'] == NO_ACCESSORY_ID
        detail = 'Visual padrão ativo' if active else 'Mantém a coleira e o pingente lunar'
        return ft.Container(
            bgcolor=p.surface,
            padding=12,
            border_radius=20,
            border=ft.Border.all(1, p.accent) if active else surface_border(p),
            content=ft.Column(spacing=9, controls=[
                ft.Row(spacing=12, controls=[
                    ft.Container(
                        width=82,
                        height=82,
                        bgcolor=p.lavender,
                        border_radius=18,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(
                            ft.Icons.DO_NOT_DISTURB_ALT_ROUNDED,
                            size=32,
                            color=p.accent,
                        ),
                    ),
                    ft.Column(expand=True, spacing=4, controls=[
                        title('Sem acessório', 16),
                        note('Visual padrão da Luna', 11),
                        ft.Row(spacing=5, controls=[
                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE_OUTLINE if active else ft.Icons.AUTO_AWESOME_OUTLINED,
                                size=15,
                                color=p.green_text if active else p.muted,
                            ),
                            ft.Text(
                                tr(detail),
                                size=11,
                                expand=True,
                                color=p.green_text if active else p.muted,
                            ),
                        ]),
                    ]),
                ]),
                ft.Row(spacing=8, controls=[
                    action('Experimentar', preview_handler(item), expand=True),
                    action('Visual padrão', None, disabled=True, expand=True)
                    if active
                    else action('Retirar acessório', equip_handler(item), primary=True, expand=True),
                ]),
            ]),
        )

    def accessory_card(item):
        unlocked = item['unlocked']
        equipped = item['id'] == data['equipped']
        detail = ('Equipado' if equipped else 'Disponível' if unlocked else
                  'Faltam ' + duration_label(item['remaining']))
        return ft.Container(bgcolor=p.surface, padding=12, border_radius=20,
            border=ft.Border.all(1, p.accent) if equipped else surface_border(p),
            content=ft.Column(spacing=9, controls=[
                ft.Row(spacing=12, controls=[
                    ft.Container(width=82, height=82, bgcolor=p.lavender if unlocked else p.track,
                        border_radius=18, alignment=ft.Alignment.CENTER,
                        content=ft.Image(src=accessory_icon(item['id']), width=72, height=72,
                                         fit=ft.BoxFit.CONTAIN, opacity=1 if unlocked else .65)),
                    ft.Column(expand=True, spacing=4, controls=[
                        title(item['name'], 16), note(requirement(item), 11),
                        bar(progress_value(item), unlocked),
                        ft.Row(spacing=5, controls=[
                            ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE if unlocked else ft.Icons.LOCK_OUTLINE,
                                    size=15, color=p.green_text if unlocked else p.muted),
                            ft.Text(tr(detail), size=11, expand=True,
                                    color=p.green_text if unlocked else p.muted)])])]),
                ft.Row(spacing=8, controls=[
                    action('Experimentar', preview_handler(item), expand=True),
                    *([action('Equipar', equip_handler(item), primary=True, expand=True)]
                      if unlocked and not equipped else
                      [action('Equipado', None, disabled=True, expand=True)] if equipped else [])])]))

    def render_collection():
        filter_row.controls = [ft.Container(bgcolor=p.accent if key == selected_filter else p.lavender,
            padding=9, border_radius=18, on_click=filter_handler(key),
            content=ft.Text(tr(label), color=p.button_text if key == selected_filter else p.accent,
                            size=12, weight=ft.FontWeight.BOLD)) for key, label in filters]
        visible = [item for item in data['items'] if selected_filter == 'all' or
                   (item['unlocked'] if selected_filter == 'available' else not item['unlocked'])]
        cards = []
        if selected_filter in ('all', 'available'):
            cards.append(no_accessory_card())
        cards.extend(accessory_card(item) for item in visible)
        items_column.controls = cards or [
            ft.Container(bgcolor=p.surface, border_radius=18, padding=16,
                         content=note('Nenhum acessório nesta categoria.', center=True))]

    def render():
        equipped = data['equipped_item']
        night = page.theme_mode == ft.ThemeMode.DARK
        portrait = ft.Container(height=208, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border_radius=18, content=ft.Stack(controls=[
                ft.Container(left=0, right=0, top=0, bottom=0, content=room_art(night)),
                ft.Container(left=0, right=0, top=0, bottom=0, gradient=room_fade(p.lavender, night)),
                ft.Container(left=0, right=0, top=0, bottom=0, alignment=ft.Alignment.CENTER,
                             content=avatar(equipped, size=196)),
            ]))
        badge_text = (
            tr('Sem acessório') + ' · ' + tr('Visual padrão')
            if equipped['id'] == NO_ACCESSORY_ID
            else tr(equipped['name']) + ' · ' + tr('Equipado')
        )
        hero.controls = [portrait, title('Luna', 25, p.accent, True),
                         ft.Container(bgcolor=p.surface, padding=8, border_radius=16,
                             content=ft.Text(badge_text, size=12, color=p.accent,
                                             text_align=ft.TextAlign.CENTER)),
                         note(duration_label(data['total']) + ' de estudo', center=True)]
        count.value = tr(f"{data['unlocked_count']} de {len(data['items'])} acessórios desbloqueados")
        collection_bar.value = data['unlocked_count'] / max(1, len(data['items']))
        render_collection()

    render()
    return ft.Column(expand=True, spacing=13, scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Row(spacing=4, controls=[ft.IconButton(icon=ft.Icons.CHEVRON_LEFT,
                icon_color=p.accent, on_click=on_back), title('Minha Luna', 26)]),
            note('Uma companheira com seu jeitinho. ♡', 13),
            ft.Container(bgcolor=p.lavender, border_radius=28, padding=15, content=hero),
            status, title('Minha coleção', 21), count, collection_bar, filter_row,
            items_column,
            ft.Container(bgcolor=p.green, border_radius=20, padding=14,
                content=note('Experimente qualquer acessório. Todos são gratuitos e desbloqueados com seu progresso.',
                             12, p.green_text, True)),
            ft.Container(height=6)])
