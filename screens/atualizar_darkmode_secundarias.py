"""Lunary — tema das páginas secundárias. Execute na raiz, com o app fechado."""
import ast
import re
import shutil
import tempfile
from pathlib import Path

MARKER = '# LUNARY_DARKMODE_SECUNDARIAS_V1'
SECTIONS = ('subjects', 'achievements', 'wardrobe', 'preferences', 'backup')
HELPER = '''

# LUNARY_DARKMODE_SECUNDARIAS_V1
# Paleta local por tela: não modifica os valores globais de styles/colors.py.
def secondary_colors(page):
    from types import SimpleNamespace
    from styles import colors as original

    dark = page.theme_mode == ft.ThemeMode.DARK
    p = get_palette(dark)
    if dark:
        return SimpleNamespace(
            BACKGROUND=p.background, WHITE=p.surface,
            PRIMARY=p.accent, SECONDARY=p.lavender,
            TEXT_PRIMARY=p.text, TEXT_SECONDARY=p.muted,
            SAGE_GREEN=p.green, DUSTY_ROSE=p.pink,
            MOON_GOLD=p.gold_surface, BUTTON_TEXT=p.button_text,
            SUBJECT_INK=original.TEXT_PRIMARY,
            ERROR=p.pink_text, SUCCESS=p.green_text,
            GREEN_PROGRESS=p.green_text, DANGER_BG='#AD6262',
            DIVIDER=p.track,
        )
    return SimpleNamespace(
        BACKGROUND=original.BACKGROUND, WHITE=original.WHITE,
        PRIMARY=original.PRIMARY, SECONDARY=original.SECONDARY,
        TEXT_PRIMARY=original.TEXT_PRIMARY, TEXT_SECONDARY=original.TEXT_SECONDARY,
        SAGE_GREEN=original.SAGE_GREEN, DUSTY_ROSE=original.DUSTY_ROSE,
        MOON_GOLD=original.MOON_GOLD, BUTTON_TEXT=original.WHITE,
        SUBJECT_INK=original.TEXT_PRIMARY,
        ERROR='#AD6262', SUCCESS='#678565', GREEN_PROGRESS='#91AD8A',
        DANGER_BG='#AD6262', DIVIDER=original.WHITE,
    )
'''


def replace_regex(source, pattern, replacement, expected):
    result, n = re.subn(pattern, replacement, source)
    if n != expected:
        raise ValueError(f'Trecho diferente do esperado ({n}/{expected}): {pattern[:90]}')
    return result


def patch_screen(source, kind):
    if MARKER in source:
        return source
    tree = ast.parse(source)
    entry = next((n for n in tree.body if isinstance(n, ast.FunctionDef)
                  and n.name == kind + '_view'), None)
    if entry is None:
        raise ValueError(f'Função {kind}_view não encontrada.')
    # Somente a função da tela recebe a paleta. Callbacks fecham sobre ela.
    # As outras funções (inclusive perfil legado de subjects.py) não mudam.
    lines = source.splitlines(keepends=True)
    first = entry.body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        first = entry.body[1]
    before = ''.join(lines[:first.lineno-1])
    body = ''.join(lines[first.lineno-1:entry.end_lineno])
    after = ''.join(lines[entry.end_lineno:])
    if 'colors.' not in body:
        raise ValueError(f'Paleta de {kind}.py não reconhecida.')
    if kind == 'subjects':
        body = replace_regex(body, r'(\bcolor=)colors\.WHITE(,)', r'\1colors.BUTTON_TEXT\2', 1)
        # Ícones sobre as cores pastel cadastradas não devem ficar claros.
        body = replace_regex(body, r'(ft\.Icons\.CHECK,\s*color=)colors\.TEXT_PRIMARY', r'\1colors.SUBJECT_INK', 1)
        body = replace_regex(body, r'(ft\.Icons\.BOOK_OUTLINED,\s*color=)colors\.TEXT_PRIMARY', r'\1colors.SUBJECT_INK', 1)
    elif kind == 'wardrobe':
        body = replace_regex(body, r'colors\.WHITE(\s+if unlocked\s+and not equipped)', r'colors.BUTTON_TEXT\1', 2)
    elif kind == 'backup':
        body = replace_regex(body, r'foreground or colors\.WHITE', 'foreground or colors.BUTTON_TEXT', 1)
        body = replace_regex(body, r'background="#AD6262",', 'background=colors.DANGER_BG,\n                                foreground="#FFFFFF",', 1)
        body = replace_regex(body, r'(ft\.Divider\(\s*color=)colors\.WHITE', r'\1colors.DIVIDER', 1)
    for old, new in {'#AD6262':'ERROR', '#678565':'SUCCESS', '#91AD8A':'GREEN_PROGRESS'}.items():
        body = re.sub(r'([\"\'])'+old+r'\1', 'colors.'+new, body)
    # Não troca cores de matérias/acessórios nem valores do banco.
    result = (MARKER+'\nfrom styles.appearance import secondary_colors\n'+before
              +'    colors = secondary_colors(page)\n\n'+body+after)
    compile(result, kind+'.py', 'exec')
    return result


def patch_main(source):
    if MARKER in source:
        return source
    if not re.search(r'dark_ready_tabs\s*=\s*\{0,\s*1,\s*2,\s*3,\s*4\}', source):
        raise ValueError('Instale primeiro a atualização das cinco abas principais.')
    for section in SECTIONS:
        pattern = (rf'(\n([ \t]+)profile_section = [\"\']{section}[\"\']\s*\n)'
                   r'\2apply_appearance\(page, navbar, False\)')
        source = replace_regex(source, pattern, r'\1\2apply_appearance(page, navbar, dark_enabled)', 1)
    return MARKER+'\n'+source


def patch_appearance(source):
    if MARKER in source:
        return source
    if not all(s in source for s in ('def get_palette(', 'def apply_appearance(', 'class Palette:')):
        raise ValueError('styles/appearance.py não reconhecido.')
    return source.rstrip()+HELPER+'\n'


def main():
    root = Path.cwd()
    paths = {kind: root/'screens'/f'{kind}.py' for kind in SECTIONS}
    paths.update(main=root/'main.py', appearance=root/'styles'/'appearance.py')
    if not all(p.is_file() for p in paths.values()):
        raise ValueError('Execute na pasta principal do Lunary, onde está main.py.')
    sources = {k:p.read_text(encoding='utf-8-sig') for k,p in paths.items()}
    updates = {k:patch_screen(sources[k], k) for k in SECTIONS}
    updates['main'] = patch_main(sources['main'])
    updates['appearance'] = patch_appearance(sources['appearance'])
    # Validação integral antes de gravar qualquer arquivo.
    for k, s in updates.items():
        compile(s, str(paths[k]), 'exec')
    changed = [k for k in paths if updates[k] != sources[k]]
    if not changed:
        print('Atualização já instalada.'); return
    backup = Path(tempfile.mkdtemp(prefix='lunary-darkmode-secundarias-backup-'))
    for k in changed:
        dest = backup/paths[k].relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(paths[k], dest)
    try:
        for k in changed:
            paths[k].write_text(updates[k], encoding='utf-8')
    except OSError:
        for k in changed:
            shutil.copy2(backup/paths[k].relative_to(root), paths[k])
        raise
    print('Dark Mode das páginas secundárias atualizado!')
    print('Cópia de segurança:', backup)
    print('Execute: flet run main.py')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, SyntaxError) as error:
        print('Atualização interrompida:', error)
        raise SystemExit(1)
