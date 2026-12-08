"""Apresentação inicial: atmosfera lunar, arte original e decisões explícitas."""
import sqlite3
import flet as ft
from services import i18n
from services.i18n import tr
from services.settings import get_settings, complete_onboarding, validate_name, validate_goal, MIN_GOAL, MAX_GOAL
from services.statistics import duration_label
from styles.appearance import get_palette, load_dark_mode

# Traduções específicas da apresentação; não alteram os identificadores do banco.
i18n.CATALOG.update({
    'Português': 'Português',
    'Temperamentos, acessórios e conquistas': 'Moods, accessories and achievements',
    'Bem-vindo(a) ao Lunary!': 'Welcome to Lunary!',
    'Sua jornada de estudos, uma estrelinha de cada vez.': 'Your study journey, one little star at a time.',
    'Escolha seu idioma para começar.': 'Choose your language to get started.',
    'Começar agora': 'Get started',
    'Escolha um idioma para continuar.': 'Choose a language to continue.',
    'Conheça os três modos de estudo. Você poderá escolher na aba Foco.': 'Meet the three study modes. You can choose in the Focus tab.',
    'A Luna reage à sua rotina e você desbloqueia acessórios e conquistas.': 'Luna responds to your routine, and you unlock accessories and achievements.',
    'Como podemos te chamar?': 'What should we call you?',
    'Assim a Luna pode te acompanhar de um jeito ainda mais especial.': 'This way Luna can make your journey even more special.',
    'Pular por enquanto': 'Skip for now',
    'Digite seu nome ou escolha pular.': 'Enter your name or choose to skip.',
    'Qual é a sua meta diária de estudos?': 'What is your daily study goal?',
    'Escolha uma meta. Você poderá mudar depois.': 'Choose a goal. You can change it later.',
    'Personalizar tempo': 'Customize duration',
    'Usar este tempo': 'Use this duration',
    'Escolha uma meta para continuar.': 'Choose a goal to continue.',
    'Meta escolhida': 'Selected goal',
    'Finalizar e começar': 'Finish and start',
    'Não foi possível salvar suas preferências. Tente novamente.': 'Could not save your preferences. Try again.',
})


def onboarding_view(page: ft.Page, on_finished, on_language_changed=None):
    settings = get_settings()
    dark = load_dark_mode()
    p = get_palette(dark)
    # Cores locais: o restante do aplicativo mantém a paleta compartilhada.
    ink = p.text if dark else '#493653'
    violet = p.accent if dark else '#705486'
    line = '#594A6B' if dark else '#E2D6EB'
    soft = '#392F49' if dark else '#F2EAF6'
    night_top = '#33283F' if dark else '#6D558E'
    button_colors = [p.button_start, p.button_end] if dark else ['#806398', '#654D7B']
    step = 0
    language = None  # até a opção já ativa precisa de um toque explícito
    name = settings['display_name'] or ''
    skipped_name = False
    goal = None
    custom_value = settings['daily_goal_minutes']
    custom_open = False
    finished = False

    def text(value, size=14, color=None, bold=False, center=True, **kwargs):
        return ft.Text(tr(value), size=size, color=color or ink,
                       weight=ft.FontWeight.BOLD if bold else None,
                       text_align=ft.TextAlign.CENTER if center else ft.TextAlign.LEFT, **kwargs)

    def column(items, spacing=10, **kwargs):
        return ft.Column(controls=items, spacing=spacing,
                         horizontal_alignment=ft.CrossAxisAlignment.STRETCH, **kwargs)

    def inset(items, spacing=12):
        return ft.Container(padding=ft.Padding(left=24, right=24, top=16, bottom=16),
                            content=column(items, spacing))

    def button_gradient():
        return ft.LinearGradient(begin=ft.Alignment.TOP_CENTER,
                                 end=ft.Alignment.BOTTOM_CENTER, colors=button_colors)

    def action(label, callback, primary=False, selected=False, expand=False):
        return ft.Container(expand=expand, height=54, padding=10, border_radius=22,
                            bgcolor=None if primary else (p.accent if selected else soft),
                            gradient=button_gradient() if primary else None,
                            alignment=ft.Alignment.CENTER, on_click=callback,
                            content=text(label, 16, p.button_text if (primary or selected) else ink, True))

    def language_option(code, label):
        chosen = language == code
        # O marcador ocupa sempre 20 px, mesmo invisível; a etiqueta não muda.
        foreground = p.button_text if chosen else ink
        return ft.Container(expand=True, height=54, padding=1, border_radius=23,
            bgcolor=violet if chosen else line, on_click=choose_language(code),
            content=ft.Container(border_radius=22, padding=6,
                gradient=button_gradient() if chosen else None,
                bgcolor=None if chosen else p.surface, alignment=ft.Alignment.CENTER,
                content=ft.Row(spacing=4, alignment=ft.MainAxisAlignment.CENTER, controls=[
                    text(label, 14, foreground, True),
                    ft.Container(width=20, height=20, alignment=ft.Alignment.CENTER,
                        content=text('✓', 13, foreground, True, opacity=1 if chosen else 0)),
                ])))

    def hero():
        # A arte se adapta à altura inicial da janela, com rolagem em telas menores.
        viewport = getattr(page, 'height', None) or 800
        fraction = (.41, .29, .36, .36)[step]
        lower, upper = ((240, 348), (178, 248), (205, 300), (205, 300))[step]
        height = max(lower, min(upper, int(viewport * fraction)))
        size = height - (28 if step == 0 else 24)
        top = night_top if step == 0 else ('#40334F' if dark else '#D9C7EB')
        middle = '#705989' if dark else ('#B39ACD' if step == 0 else '#EBDDFA')
        glow = '#A18AB9' if dark else ('#E1C7F2' if step == 0 else '#FFF0F8')
        cloud_far = '#75638C' if dark else '#D5C0E8'
        cloud_near = '#483B59' if dark else '#EBE1F2'
        star = '#F4D38E'
        # SVG vetorial original: profundidade, luz difusa e nuvens em camadas.
        # O personagem continua sendo o WebP animado oficial, sem redesenho.
        art = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 320" width="400" height="320" preserveAspectRatio="none">
          <defs>
            <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{top}"/><stop offset=".55" stop-color="{middle}"/><stop offset="1" stop-color="{p.background}"/></linearGradient>
            <radialGradient id="halo"><stop stop-color="{glow}" stop-opacity=".85"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
            <linearGradient id="cloud" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{cloud_near}"/><stop offset="1" stop-color="{p.background}"/></linearGradient>
          </defs>
          <rect width="400" height="320" fill="url(#sky)"/>
          <ellipse cx="205" cy="138" rx="160" ry="152" fill="url(#halo)"/>
          <g fill="none" stroke="{glow}" stroke-opacity=".26"><ellipse cx="200" cy="143" rx="125" ry="119"/><ellipse cx="200" cy="143" rx="144" ry="137" stroke-dasharray="2 10"/></g>
          <g fill="{star}">
            <path d="M59 33a22 22 0 1 0 22 32A23 23 0 0 1 59 33Z" opacity=".92"/>
            <path d="M340 48q0 9 9 9q-9 0-9 9q0-9-9-9q9 0 9-9Z"/>
            <path d="M98 113q0 5 5 5q-5 0-5 5q0-5-5-5q5 0 5-5Z" opacity=".8"/>
            <path d="M311 155q0 6 6 6q-6 0-6 6q0-6-6-6q6 0 6-6Z" opacity=".7"/>
            <circle cx="146" cy="42" r="2.2"/><circle cx="278" cy="25" r="1.8"/><circle cx="31" cy="140" r="1.7"/><circle cx="370" cy="111" r="2"/>
          </g>
          <g fill="{cloud_far}" opacity=".55"><path d="M0 224C21 190 47 190 66 217C82 181 126 179 150 220C177 199 201 207 214 233C250 196 290 200 307 225C326 179 376 178 400 205V320H0Z"/></g>
          <path d="M0 247C21 221 53 222 75 247C94 212 134 216 155 249C185 229 224 230 245 250C269 218 307 218 327 244C346 215 383 220 400 241V320H0Z" fill="url(#cloud)"/>
          <ellipse cx="200" cy="278" rx="94" ry="15" fill="{top}" opacity=".10"/>
          <path d="M0 290C72 271 99 301 159 291S249 271 306 289S367 283 400 288V320H0Z" fill="{p.background}"/>
        </svg>'''
        pose = ('celebrating', 'studying', 'esperancosa', 'sleeping')[step]
        return ft.Container(bgcolor=top, content=ft.Stack(height=height, controls=[
            ft.Container(left=0, right=0, top=0, bottom=0,
                         content=ft.Image(src=art, fit=ft.BoxFit.FILL)),
            ft.Container(left=0, right=0, top=0, bottom=18, alignment=ft.Alignment.CENTER,
                content=ft.Image(src=f'luna/luna_{pose}_animated.webp', width=size, height=size,
                    fit=ft.BoxFit.CONTAIN, error_content=ft.Image(src=f'luna/luna_{pose}.png', width=size, height=size, fit=ft.BoxFit.CONTAIN))),
        ]))

    def error(value):
        message.value = tr(value)
        message.visible = bool(value)

    def ready():
        if step == 0:
            return language is not None
        if step == 2:
            return bool(name.strip())
        if step == 3:
            return goal is not None
        return True

    def update_next():
        next_button.disabled = not ready()
        next_button.opacity = 1 if ready() else .55

    async def select_language(code):
        nonlocal language
        try:
            i18n.activate_language(code)
        except OSError:
            error('Não foi possível salvar o idioma. Tente novamente.')
            page.update()
            return
        language = code
        render()
        if on_language_changed is not None:
            on_language_changed()
        page.update()

    def choose_language(code):
        async def handler(e):
            await select_language(code)
        return handler

    async def name_changed(e):
        nonlocal name, skipped_name
        name = e.control.value or ''
        skipped_name = False
        error('')
        update_next()
        page.update()

    async def skip_name(e):
        nonlocal name, skipped_name, step
        if step != 2 or finished:
            return
        name = ''
        skipped_name = True
        step = 3
        render()
        page.update()

    async def set_goal(value):
        nonlocal goal, custom_value
        goal = validate_goal(int(value))
        custom_value = goal
        refresh_goal()
        error('')
        update_next()
        page.update()

    def goal_handler(value):
        async def handler(e):
            await set_goal(value)
        return handler

    async def custom_toggle(e):
        nonlocal custom_open
        custom_open = not custom_open
        custom_panel.visible = custom_open
        page.update()

    async def slider_changed(e):
        nonlocal custom_value, goal
        custom_value = int(round(e.control.value / 15)) * 15
        # A escolha personalizada só se torna definitiva com "Usar este tempo".
        goal = None
        refresh_goal()
        update_next()
        page.update()

    async def custom_confirm(e):
        await set_goal(custom_value)

    async def next_step(e):
        nonlocal step, name, finished
        if finished:
            return
        if not ready():
            error({0: 'Escolha um idioma para continuar.', 2: 'Digite seu nome ou escolha pular.', 3: 'Escolha uma meta para continuar.'}.get(step, ''))
            page.update()
            return
        try:
            if step == 2:
                name = validate_name(name)
            if step == 3:
                if language is None or (not name.strip() and not skipped_name) or goal is None:
                    return
                complete_onboarding(name, validate_goal(goal))
                finished = True
                on_finished()
                return
            step += 1
            render()
        except ValueError as exc:
            error(str(exc))
        except sqlite3.Error:
            error('Não foi possível salvar suas preferências. Tente novamente.')
        page.update()

    async def previous_step(e):
        nonlocal step
        if step > 0 and not finished:
            step -= 1
            render()
            page.update()

    def mode(icon, title, detail):
        return ft.Container(bgcolor=line, border_radius=19, padding=1,
            content=ft.Container(bgcolor=p.surface, border_radius=18, padding=10,
                content=ft.Row(spacing=12, controls=[
                    ft.Container(width=42, height=42, bgcolor=soft, border_radius=14,
                        alignment=ft.Alignment.CENTER, content=ft.Icon(icon, color=violet, size=23)),
                    column([text(title, 16, bold=True, center=False),
                            text(detail, 13, p.muted, center=False)], 2, expand=True),
                ])))

    def welcome():
        return inset([text('Bem-vindo(a) ao Lunary!', 30, bold=True),
            text('Sua jornada de estudos, uma estrelinha de cada vez.', 15, p.muted),
            text('Escolha seu idioma para começar.', 13, violet, True),
            ft.Row(spacing=10, controls=[language_option('pt-BR', 'Português'),
                                        language_option('en', 'English')])], 16)

    def tour():
        return inset([text('Descubra seu jeito de estudar', 27, bold=True),
            text('Conheça os três modos de estudo. Você poderá escolher na aba Foco.', 14, p.muted),
            mode(ft.Icons.TIMER_OUTLINED, 'Livre', 'Conte o tempo sem definir uma duração.'),
            mode(ft.Icons.ACCESS_TIME, 'Contínuo', 'Defina uma duração e estude até o cronômetro terminar.'),
            mode(ft.Icons.BAR_CHART, 'Pomodoro', 'Alterne períodos de foco e descanso.'),
            text('Temperamentos, acessórios e conquistas', 13, violet, True),
            text('A Luna reage à sua rotina e você desbloqueia acessórios e conquistas.', 12, p.muted),
        ], 9)

    def personalize():
        return inset([text('Como podemos te chamar?', 30, bold=True),
            text('Assim a Luna pode te acompanhar de um jeito ainda mais especial.', 15, p.muted),
            ft.TextField(label=tr('Seu nome ou apelido'), value=name, max_length=40,
                border_radius=24, border_color=line, bgcolor=p.surface, color=ink, on_change=name_changed),
            text('Não é necessário criar uma conta. Seus dados ficam neste dispositivo.', 12, p.muted),
            ft.TextButton(text('Pular por enquanto', 14, p.accent), on_click=skip_name),
        ], 17)

    preset_row = ft.Row(spacing=8)
    selected_text = text('', 15, p.accent, True)
    custom_text = text('', 23, p.accent, True)
    slider = ft.Slider(min=MIN_GOAL, max=MAX_GOAL, divisions=31, value=custom_value,
                      active_color=p.accent, inactive_color=p.track, on_change=slider_changed)
    custom_panel = ft.Container(visible=False, bgcolor=p.surface, border_radius=18, padding=10,
                               content=column([custom_text, slider, action('Usar este tempo', custom_confirm)], 6))

    def goal_option(value, label):
        chosen = goal == value
        return ft.Container(expand=True, height=84, padding=1, border_radius=17,
            bgcolor=violet if chosen else line, on_click=goal_handler(value),
            content=ft.Container(bgcolor=soft if chosen else p.surface, border_radius=16,
                content=ft.Stack(controls=[
                    ft.Container(left=0, right=0, top=0, bottom=0, alignment=ft.Alignment.CENTER,
                        content=ft.Column(spacing=4, alignment=ft.MainAxisAlignment.CENTER,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                                ft.Icon(ft.Icons.ACCESS_TIME, size=21, color=violet if chosen else p.muted),
                                text(label, 20, violet if chosen else ink, True),
                            ])),
                    ft.Container(top=4, right=4, width=17, height=17, border_radius=10,
                        bgcolor=violet, alignment=ft.Alignment.CENTER, visible=chosen,
                        content=text('✓', 10, p.button_text, True)),
                ])))

    def refresh_goal():
        preset_row.controls = [goal_option(value, label)
            for value, label in [(30, '30m'), (60, '1h'), (120, '2h'), (240, '4h')]]
        selected_text.value = (tr('Meta escolhida') + ': ' + duration_label(goal * 60)) if goal is not None else ''
        selected_text.visible = goal is not None
        custom_text.value = duration_label(custom_value * 60)
        slider.value = custom_value

    def goal_screen():
        refresh_goal()
        custom_panel.visible = custom_open
        # Recria somente o texto do botão para o idioma ativo.
        custom_panel.content.controls[-1] = action('Usar este tempo', custom_confirm)
        return inset([text('Qual é a sua meta diária de estudos?', 28, bold=True),
            text('Escolha uma meta. Você poderá mudar depois.', 14, p.muted),
            preset_row, selected_text,
            ft.TextButton(text('Personalizar tempo', 14, p.accent), on_click=custom_toggle), custom_panel], 15)

    progress = ft.Row(spacing=5, expand=True)
    counter = text('', 12, p.muted)
    back_label = text('Voltar', 14, violet)
    back = ft.TextButton(back_label, on_click=previous_step)
    brand = ft.Container(height=42, alignment=ft.Alignment.CENTER)
    header = ft.Container(padding=ft.Padding(left=22, right=22, top=12, bottom=6),
        content=column([ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[brand, counter]),
            ft.Row(controls=[back, progress])], 4))
    message = text('', 13, p.pink_text, visible=False)
    next_button = action('Continuar', next_step, primary=True)
    footer = ft.Container(bgcolor=p.background, padding=ft.Padding(left=24, right=24, top=10, bottom=16),
                          content=column([message, next_button], 6))
    body = ft.Container(expand=True)

    def render():
        counter.value = tr(f'{step + 1} de 4')
        back_label.value = tr('Voltar')
        back.visible = step > 0
        header.bgcolor = night_top if step == 0 else ('#40334F' if dark else '#D9C7EB')
        counter.color = '#F8F1FF' if step == 0 or dark else ink
        back_label.color = p.text if dark else violet
        brand.expand = step == 0
        brand.content = (ft.Image(src='brand/lunary_horizontal_dark.png', width=151, height=44, fit=ft.BoxFit.CONTAIN)
                         if step == 0 else text('lunary.', 20, p.text if dark else violet, True))
        progress.controls = [ft.Container(expand=True, height=4, border_radius=6,
            bgcolor=('#F1DDAF' if step == 0 else violet) if i <= step else
                    ('#937DAA' if step == 0 else ('#594A6B' if dark else '#EDE3F4'))) for i in range(4)]
        # Uma nova área rolável por etapa: não herda a posição de rolagem anterior.
        body.content = column([hero(), (welcome, tour, personalize, goal_screen)[step]()], 0,
                              expand=True, scroll=ft.ScrollMode.AUTO)
        next_button.content.value = tr(('Começar agora', 'Continuar', 'Continuar', 'Finalizar e começar')[step])
        error('')
        update_next()

    render()
    return ft.Container(expand=True, bgcolor=p.background, content=ft.SafeArea(expand=True,
        content=column([header, body, footer], 0, expand=True)))
