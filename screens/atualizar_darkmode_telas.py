"""Lunary: adapta Dados, Histórico, Perfil e Metas ao tema salvo.
Execute na raiz do projeto, com o aplicativo fechado.
"""
import ast
import re
import shutil
import tempfile
from pathlib import Path

MARKER = '# LUNARY_DARKMODE_TELAS_V1'
BASE = {
    'PURPLE': 'accent', 'DEEP_PURPLE': 'text', 'LAVENDER': 'lavender',
    'GREEN': 'green', 'GREEN_TEXT': 'green_text', 'PINK': 'pink',
    'PINK_TEXT': 'pink_text', 'GOLD': 'gold_text', 'GOLD_TEXT': 'gold_text',
    'CREAM_GOLD': 'gold_surface', 'GOLD_BG': 'gold_surface',
    'MUTED': 'muted', 'WHITE': 'surface', 'BACKGROUND': 'background',
    'CREAM': 'background', 'ERROR': 'pink_text',
}
TONES = {
    'statistics': {
        '#E4D8ED':'#403452', '#F0E6F2':'#352D44', '#F8F1E9':'#2C2838',
        '#D6C8E0':'#494056', '#B89A60':'#F4D38E', '#C9A665':'#F4D38E',
        '#B9A5CF':'#A994BB', '#F0EAF4':'#494056', '#F6F1F8':'#352D44',
        '#F3EDF6':'#352D44', '#F8F5F5':'#352D44', '#EDE8EE':'#494056',
    },
    'history': {
        '#DFD5E8':'#60536E', '#F8F4FA':'#352D44', '#F3EDF6':'#352D44',
        '#E5D9EE':'#403452', '#F0EAF2':'#494056', '#E4D8ED':'#403452',
        '#F0E6F2':'#352D44', '#D6C8E0':'#494056', '#B89A60':'#F4D38E',
        '#C9A665':'#F4D38E',
    },
    'profile': {
        '#E5D7ED':'#403452', '#F8F4FA':'#352D44', '#DFD5E8':'#60536E',
        '#BBA7D0':'#403452', '#F1E5F0':'#352D44', '#9B89B3':'#B9A1D2',
        '#E1E8F2':'#344251', '#7188A3':'#B5C6E3', '#D5B980':'#E2BD75',
        '#E7E0DB':'#494056', '#F2EEE9':'#3C3548', '#AFA4B1':'#B7A9C6',
        '#A894BB':'#B9A1D2', '#EEE7F1':'#494056', '#C9A665':'#F4D38E',
        '#91AD8A':'#B3D0AE', '#D5E0D0':'#40554A', '#C8A361':'#E2BD75',
        '#EEDDBB':'#5C4D38',
    },
}

def replace_one(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Trecho esperado ausente ou repetido: ' + repr(old[:95]))
    return source.replace(old, new, 1)


def regex_one(source, pattern, replacement):
    source, n = re.subn(pattern, replacement, source)
    if n != 1:
        raise ValueError('Trecho esperado ausente ou repetido: ' + pattern[:95])
    return source


def special(source, kind):
    # Fundo e texto de botões não compartilham a mesma cor no modo escuro.
    if kind == 'statistics':
        source = regex_one(source, r'\bWHITE(\s+if p == selected_period\s+else PURPLE)', r'_button_ink()\1')
        source = replace_one(source, 'stroke="#EEE7F1"', 'stroke="{_theme_palette.track}"')
    elif kind == 'history':
        source = replace_one(source, 'WHITE if primary else PURPLE', '_button_ink() if primary else PURPLE')
        source = replace_one(source, 'foreground=WHITE,', 'foreground=_button_ink(),')
        source = regex_one(source, r'(background=subject_colors\.get\(option\.key, LAVENDER\),\s*color=)DEEP_PURPLE', r'\1_subject_ink(subject_colors.get(option.key, LAVENDER))')
        source = regex_one(source, r'(subject_color,\s*)DEEP_PURPLE(,\s*size=46)', r'\1_subject_ink(subject_color)\2')
    else:
        source = replace_one(source, 'content=title(label, 16, WHITE,', 'content=title(label, 16, _button_ink(),')
        source = regex_one(source, r'(ft\.Icons\.CAMERA_ALT_OUTLINED, size=18, color=)WHITE', r'\1_button_ink()')
        source = replace_one(source, 'WHITE if value == selected_minutes else GOLD_TEXT', '_button_ink() if value == selected_minutes else GOLD_TEXT')
        source = replace_one(source, 'note("✦", 13, WHITE)', 'note("✦", 13, "#FFFDF9")')
        source = replace_one(source, 'note("✦", 14, WHITE)', 'note("✦", 14, "#FFFDF9")')
        source = replace_one(source, 'fit=ft.BoxFit.FILL, opacity=.65', 'fit=ft.BoxFit.FILL, opacity=.18 if _theme_dark else .65')
    return source


def adapt_screen(source, kind):
    if MARKER in source:
        return source
    source = special(source, kind)
    tree = ast.parse(source)
    # Posições AST são offsets UTF-8, inclusive quando há acentos.
    raw = source.encode('utf-8')
    lines = raw.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    def pos(line, col):
        return offsets[line-1] + col
    edits = []
    def change(node, value):
        edits.append((pos(node.lineno, node.col_offset), pos(node.end_lineno, node.end_col_offset), value.encode()))
    def insert_before(node, text):
        point = offsets[node.lineno-1]
        edits.append((point, point, text.encode()))
    originals = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in BASE:
                    originals[target.id] = node.value.value
    if not {'PURPLE','DEEP_PURPLE','WHITE','LAVENDER','MUTED'} <= originals.keys():
        raise ValueError(f'Paleta de {kind}.py não reconhecida.')
    functions = {n.name:n for n in tree.body if isinstance(n, ast.FunctionDef)}
    entries = {'statistics':['statistics_view'], 'history':['history_view'], 'profile':['profile_view','goals_view']}[kind]
    if not all(n in functions for n in entries):
        raise ValueError(f'Funções de {kind}.py não reconhecidas.')
    # Defaults de Python são avaliados na importação. Torná-los dinâmicos.
    for node in functions.values():
        args = node.args.posonlyargs + node.args.args
        defaults = zip(args[len(args)-len(node.args.defaults):], node.args.defaults)
        init = []
        for arg, default in defaults:
            if isinstance(default, ast.Name) and default.id in originals:
                change(default, 'None')
                init.append(f'    if {arg.arg} is None:\n        {arg.arg} = {default.id}\n')
        if node.name in entries:
            init.insert(0, '    _set_screen_palette(page)\n')
        if init:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                first = node.body[1]
            insert_before(first, ''.join(init))
    # Trocar apenas cores literais conhecidas em funções; não alterar valores
    # retornados pelo SQLite, fotos, dados das matérias nem cores de SVG da Luna.
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            continue
        for child in ast.walk(node):
            if isinstance(child, ast.Constant) and isinstance(child.value, str) and child.value.upper() in TONES[kind]:
                change(child, f'_shade({child.value!r}, {TONES[kind][child.value.upper()]!r})')
    # Inserção antes da primeira função de nível superior, após imports e constantes.
    first_def = next(n for n in tree.body if isinstance(n, ast.FunctionDef))
    mapping = {k:BASE[k] for k in originals}
    helper = f'''{MARKER}
from styles.appearance import get_palette as _get_lunary_palette

_theme_dark = False
_theme_palette = _get_lunary_palette(False)
_light_colors = {originals!r}
_palette_fields = {mapping!r}


def _set_screen_palette(page):
    global _theme_dark, _theme_palette
    _theme_dark = page.theme_mode == ft.ThemeMode.DARK
    _theme_palette = _get_lunary_palette(_theme_dark)
    for name, field in _palette_fields.items():
        globals()[name] = (getattr(_theme_palette, field) if _theme_dark else _light_colors[name])


def _shade(light, dark):
    return dark if _theme_dark else light


def _button_ink():
    return _theme_palette.button_text if _theme_dark else _light_colors['WHITE']


def _subject_ink(background):
    # Ícone legível sobre a cor escolhida pelo usuário, sem recolorir a matéria.
    if not _theme_dark:
        return DEEP_PURPLE
    try:
        rgb = [int(background[i:i+2], 16)/255 for i in (1, 3, 5)]
        linear = [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in rgb]
        luminance = sum(x*w for x,w in zip(linear, (.2126,.7152,.0722)))
        return '#211E2C' if luminance > .22 else '#F0E5F6'
    except (ValueError, TypeError, IndexError):
        return _theme_palette.text


'''
    insert_before(first_def, helper)
    # Aplicar de trás para frente preserva o código original e sua indentação.
    for a,b,value in sorted(edits, key=lambda t:(t[0], t[1]), reverse=True):
        raw = raw[:a] + value + raw[b:]
    result = raw.decode('utf-8')
    compile(result, kind+'.py', 'exec')
    return result


def adapt_main(source):
    if MARKER in source:
        return source
    if 'set_focus_appearance(dark_enabled)' not in source:
        raise ValueError('A atualização anterior do Foco precisa estar instalada.')
    source = regex_one(source, r'dark_ready_tabs\s*=\s*\{0,\s*1\}', 'dark_ready_tabs = {0, 1, 2, 3, 4}')
    # As telas secundárias ainda não migradas recebem o tema claro antes de construir seus controles.
    for section in ('subjects','achievements','wardrobe','preferences','backup'):
        pattern = rf'(\n([ \t]+)profile_section = "{section}"\n)'
        source = regex_one(source, pattern, r'\1\2apply_appearance(page, navbar, False)\n')
    source = regex_one(source, r'(\n([ \t]+)profile_section = "goals"\n)', r'\1\2apply_appearance(page, navbar, dark_enabled)\n')
    return MARKER+'\n'+source


def main():
    root = Path.cwd()
    paths = {kind:root/'screens'/f'{kind}.py' for kind in TONES}
    paths['main'] = root/'main.py'
    appearance = root/'styles'/'appearance.py'
    if not all(p.is_file() for p in [*paths.values(),appearance]):
        raise ValueError('Execute na pasta principal do Lunary, onde está main.py.')
    if 'def get_palette(' not in appearance.read_text(encoding='utf-8-sig'):
        raise ValueError('styles/appearance.py não reconhecido.')
    sources = {k:p.read_text(encoding='utf-8-sig') for k,p in paths.items()}
    updates = {k:adapt_screen(sources[k],k) for k in TONES}
    updates['main'] = adapt_main(sources['main'])
    for k,s in updates.items():
        compile(s, str(paths[k]), 'exec')
    changed = [k for k in paths if sources[k] != updates[k]]
    if not changed:
        print('Atualização já instalada.'); return
    backup = Path(tempfile.mkdtemp(prefix='lunary-darkmode-telas-backup-'))
    for k in changed:
        dest = backup/paths[k].relative_to(root)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(paths[k],dest)
    try:
        for k in changed:
            paths[k].write_text(updates[k],encoding='utf-8')
    except OSError:
        for k in changed:
            shutil.copy2(backup/paths[k].relative_to(root),paths[k])
        raise
    print('Dark Mode de Dados, Histórico, Perfil e Metas atualizado!')
    print('Cópia de segurança:',backup)
    print('Execute: flet run main.py')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, SyntaxError) as error:
        print('Atualização interrompida:',error)
        raise SystemExit(1)
