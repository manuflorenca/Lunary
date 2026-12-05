"""Atualiza a tela de Foco do Lunary, preservando o código local.
Execute na raiz do projeto: python caminho/atualizar_darkmode_foco.py
"""
import ast
from pathlib import Path
import shutil
import tempfile
import re


def replace_one(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'Trecho esperado não encontrado ou repetido: {old[:100]!r}')
    return source.replace(old, new, 1)


def edit_function(source, name, transform):
    nodes = [n for n in ast.walk(ast.parse(source))
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name]
    if len(nodes) != 1:
        raise ValueError(f'Função {name} não encontrada de forma inequívoca.')
    n = nodes[0]
    lines = source.splitlines(keepends=True)
    block = ''.join(lines[n.lineno - 1:n.end_lineno])
    lines[n.lineno - 1:n.end_lineno] = [transform(block)]
    return ''.join(lines)


def patch_focus(source):
    if 'def set_focus_appearance(' in source:
        raise ValueError('O Foco já parece estar atualizado.')
    source = replace_one(source, 'import flet as ft',
                         'import flet as ft\nfrom styles.appearance import get_palette')
    source = replace_one(source, '    timer = StudyTimer()',
        '    dark_enabled = False\n    palette = get_palette(False)\n\n    timer = StudyTimer()')

    def sky(block):
        block = replace_one(block, 'if night == last_night:', 'if (night, dark_enabled) == last_night:')
        block = replace_one(block, 'last_night = night', 'last_night = (night, dark_enabled)')
        block = replace_one(block, '        scene.gradient = ft.LinearGradient(',
            '        if dark_enabled:\n'
            '            top_color, bottom_color = (\n'
            '                palette.night_sky if night else palette.day_sky\n'
            '            )\n'
            '            sky_clouds.opacity = 0.18 if night else 0.14\n\n'
            '        scene.gradient = ft.LinearGradient(')
        return block
    source = edit_function(source, 'apply_sky', sky)

    def picker(block):
        block = replace_one(block, 'bgcolor=LAVENDER if selected else WHITE,',
                            'bgcolor=palette.lavender if selected else palette.surface,')
        # A cor personalizada da matéria continua intocada.
        block = replace_one(block, 'bgcolor=item.get("color") or LAVENDER,',
                            'bgcolor=item.get("color") or get_palette(False).lavender,')
        # Apenas o texto da matéria (não o ícone sobre o quadrado pastel).
        block = re.sub(r'(item\["name"\],\s*size=14,\s*color=)DEEP_PURPLE,',
                       r'\1palette.text,', block, count=1)
        if 'color=palette.text,' not in block:
            raise ValueError('Texto da matéria não encontrado.')
        block = replace_one(block, 'color=PURPLE,', 'color=palette.accent,')
        block = replace_one(block, 'color=MUTED,', 'color=palette.muted,')
        block = replace_one(block, 'bgcolor="#F7F4EE",', 'bgcolor=palette.background,')
        block = replace_one(block, '"Vamos estudar o quê?",\n                size=23,',
                            '"Vamos estudar o quê?",\n                size=23,\n                color=palette.accent,')
        return block
    source = edit_function(source, 'open_subject_picker', picker)

    def render(block):
        changes = {
            'background = GREEN': 'background = palette.green',
            'accent = GREEN_TEXT': 'accent = palette.green_text',
            'track = "#C0D1BA"': 'track = "#40584B" if dark_enabled else "#C0D1BA"',
            'background = CREAM_GOLD': 'background = palette.gold_surface',
            'accent = GOLD_TEXT': 'accent = palette.gold_text',
            'track = "#E7D5AB"': 'track = palette.gold_track if dark_enabled else "#E7D5AB"',
            'background = LAVENDER': 'background = palette.lavender',
            'accent = PURPLE': 'accent = palette.accent',
            'track = "#D1C2DF"': 'track = palette.track if dark_enabled else "#D1C2DF"',
            '"#91AD8A"\n                    if n <= completed_focus':
                '(palette.green_text if dark_enabled else "#91AD8A")\n                    if n <= completed_focus',
            'PURPLE if selected else LAVENDER': 'palette.accent if selected else palette.lavender',
            'WHITE if selected else PURPLE': 'palette.button_text if selected else palette.accent',
            '"#D5C9DF"\n            if start_button.disabled':
                '(palette.track if dark_enabled else "#D5C9DF")\n            if start_button.disabled',
            '        finish_button.visible = active':
                '        start_label.color = palette.button_text\n'
                '        start_icon.color = palette.button_text\n\n'
                '        finish_button.visible = active',
        }
        for old, new in changes.items():
            block = replace_one(block, old, new)
        return block
    source = edit_function(source, 'render', render)
    source = replace_one(source, 'settings_message.color = GOLD_TEXT',
                         'settings_message.color = palette.gold_text')
    source = replace_one(source, 'settings_message.color = "#AD6262"',
                         'settings_message.color = palette.pink_text if dark_enabled else "#AD6262"')

    # Registrar as cores originais dos elementos fixos. A função render()
    # continua responsável pelas cores que dependem da fase do Pomodoro.
    source = replace_one(source, '    return view, refresh_subjects', '''    # Cores fixas da interface, preservadas para restaurar o modo claro.
    # O ponto de cor da matéria não é modificado pelo tema.
    dark_palette = get_palette(True)
    fixed_colors = {
        "#756587": dark_palette.accent,
        "#59466D": dark_palette.text,
        "#81728C": dark_palette.muted,
        "#E8DEEF": dark_palette.lavender,
        "#E3EBDC": dark_palette.green,
        "#526E50": dark_palette.green_text,
        "#FFF5DE": dark_palette.gold_surface,
        "#826339": dark_palette.gold_text,
        "#F7F4EE": dark_palette.background,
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
            if key in ("#FFFDF9", "#FFFFFF"):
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
        nonlocal dark_enabled, palette
        dark = bool(dark)
        if dark == dark_enabled:
            return
        dark_enabled = dark
        palette = get_palette(dark)
        for control, attr, original, target in original_colors:
            setattr(control, attr, target if dark else original)
        settings_message.color = (
            (palette.pink_text if dark else "#AD6262")
            if settings_message.value == "Não foi possível salvar."
            else palette.gold_text
        )
        # Não altera o timer, a etapa, a matéria ou o estado da sessão.
        render()

    return view, refresh_subjects, set_focus_appearance''')
    return source


def patch_main(source):
    source = replace_one(source, 'focus_screen, refresh_subjects = focus_view(',
                         'focus_screen, refresh_subjects, set_focus_appearance = focus_view(')
    source = replace_one(source, 'dark_ready_tabs = {0}', 'dark_ready_tabs = {0, 1}')
    source = replace_one(source, 'elif index == 1:\n            refresh_subjects()',
                         'elif index == 1:\n            set_focus_appearance(dark_enabled)\n            refresh_subjects()')
    return source


def main():
    root = Path.cwd()
    appearance = root / 'styles' / 'appearance.py'
    focus = root / 'screens' / 'focus.py'
    entry = root / 'main.py'
    if not all(p.is_file() for p in (appearance, focus, entry)):
        raise ValueError('Execute na pasta principal do Lunary, onde está main.py.')
    if 'def get_palette(' not in appearance.read_text(encoding='utf-8-sig'):
        raise ValueError('O arquivo styles/appearance.py não é a versão esperada.')
    replacements = [(focus, patch_focus(focus.read_text(encoding='utf-8-sig'))),
                    (entry, patch_main(entry.read_text(encoding='utf-8-sig')))]
    # Todas as verificações antes de escrever qualquer arquivo.
    for path, data in replacements:
        compile(data, str(path), 'exec')
    backup = Path(tempfile.mkdtemp(prefix='lunary-darkmode-backup-'))
    for path, _ in replacements:
        dest = backup / path.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
    try:
        for path, data in replacements:
            path.write_text(data, encoding='utf-8')
    except OSError:
        for path, _ in replacements:
            shutil.copy2(backup / path.relative_to(root), path)
        raise
    print('Dark Mode do Foco atualizado!')
    print(f'Cópia dos arquivos anteriores: {backup}')
    print('Execute: flet run main.py')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, SyntaxError, OSError) as error:
        print(f'Atualização interrompida: {error}')
        raise SystemExit(1)
