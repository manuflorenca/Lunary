"""Paleta compartilhada e preferência de aparência do Lunary."""
from dataclasses import dataclass
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import flet as ft
from services.database import DATA_DIR


@dataclass(frozen=True)
class Palette:
    background: str
    surface: str
    accent: str
    text: str
    muted: str
    lavender: str
    green: str
    green_text: str
    pink: str
    pink_text: str
    gold_surface: str
    gold_text: str
    gold_track: str
    gold_fill: str
    button_start: str
    button_end: str
    button_text: str
    progress: str
    track: str
    locked_surface: str
    locked_text: str
    logo_surface: str
    day_sky: tuple
    night_sky: tuple
    day_hills: tuple
    night_hills: tuple


LIGHT = Palette(
    background='#F8F2F1', surface='#FFFCF9', accent='#79588F',
    text='#493253', muted='#71637A', lavender='#EDE0F2',
    green='#DDE5D8', green_text='#526E50', pink='#F2DEE5',
    pink_text='#965F60', gold_surface='#FFF5DE', gold_text='#826339',
    gold_track='#EEDDBB', gold_fill='#C8A361', button_start='#8950A8',
    button_end='#73418F', button_text='#FFFFFF', progress='#A66AC8',
    track='#EBE1EC', locked_surface='#F2EEE9', locked_text='#71637A',
    logo_surface='#F1E9F3', day_sky=('#C5DDEB', '#F8E9D1'),
    night_sky=('#C7B3DC', '#E9DDEC'), day_hills=('#E6DDEB', '#F5E9D8'),
    night_hills=('#C7B5DC', '#E9DDEC'),
)

DARK = Palette(
    background='#211B2B', surface='#30263A', accent='#D7C1E6',
    text='#F4EDF7', muted='#C0B2CA', lavender='#3C3048',
    green='#293D37', green_text='#B3D0AE', pink='#443039',
    pink_text='#E1A6B5', gold_surface='#403729', gold_text='#F4D38E',
    gold_track='#5C4D38', gold_fill='#E2BD75', button_start='#D7C1E6',
    button_end='#AC8ACB', button_text='#30263F', progress='#C8A3E0',
    track='#504159', locked_surface='#3C3548', locked_text='#C0B2CA',
    logo_surface='#EDE0F2', day_sky=('#36495D', '#4D4858'),
    night_sky=('#403452', '#30293D'), day_hills=('#51495F', '#393244'),
    night_hills=('#554366', '#352C44'),
)


def get_palette(dark=False):
    return DARK if dark else LIGHT


# Arquivo privado, fora do repositório. Não altera o esquema do SQLite.
APPEARANCE_PATH = Path(DATA_DIR) / 'appearance.txt'


MAX_APPEARANCE_BYTES = 64 * 1024


def load_dark_mode():
    import stat
    try:
        st = os.lstat(APPEARANCE_PATH)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_size > MAX_APPEARANCE_BYTES:
            return False
        with APPEARANCE_PATH.open('rb') as handle:
            raw = handle.read(MAX_APPEARANCE_BYTES + 1)
        if len(raw) > MAX_APPEARANCE_BYTES:
            return False
        return raw.decode('utf-8').strip() == 'dark'
    except (OSError, UnicodeError):
        return False


def save_dark_mode(dark):
    temporary = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8',
                                dir=APPEARANCE_PATH.parent,
                                prefix='.appearance-', delete=False) as file:
            temporary = Path(file.name)
            file.write('dark' if dark else 'light')
        os.replace(temporary, APPEARANCE_PATH)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def interface_theme(palette):
    return ft.Theme(
        color_scheme_seed=palette.accent,
        navigation_bar_theme=ft.NavigationBarTheme(
            indicator_shape=ft.RoundedRectangleBorder(radius=16),
            label_text_style=ft.TextStyle(size=11, weight=ft.FontWeight.W_600, color=palette.text),
            elevation=0,
        ),
        dialog_theme=ft.DialogTheme(bgcolor=palette.surface,
                                   shape=ft.RoundedRectangleBorder(radius=22)),
        bottom_sheet_theme=ft.BottomSheetTheme(bgcolor=palette.surface,
                                               shape=ft.RoundedRectangleBorder(radius=22)),
        input_decoration_theme=ft.InputDecorationTheme(
            border=ft.OutlineInputBorder(border_radius=14, side=ft.BorderSide(color=palette.track)),
            label_style=ft.TextStyle(color=palette.muted),
        ),
    )


def configure_dark_theme(page):
    page.dark_theme = interface_theme(DARK)


def apply_appearance(page, navbar, dark=False):
    palette = get_palette(dark)
    page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
    page.bgcolor = palette.background
    navbar.bgcolor = palette.surface
    navbar.indicator_color = palette.lavender

# LUNARY_DARKMODE_SECUNDARIAS_V1
# Paleta local por tela: não modifica os valores globais de styles/colors.py.
def secondary_colors(page):
    from types import SimpleNamespace
    from styles import colors as original

    dark = page.theme_mode == ft.ThemeMode.DARK
    p = get_palette(dark)
    return SimpleNamespace(
        BACKGROUND=p.background, WHITE=p.surface, PRIMARY=p.accent,
        SECONDARY=p.lavender, TEXT_PRIMARY=p.text, TEXT_SECONDARY=p.muted,
        SAGE_GREEN=p.green, DUSTY_ROSE=p.pink, MOON_GOLD=p.gold_surface,
        BUTTON_TEXT=p.button_text, SUBJECT_INK=original.TEXT_PRIMARY,
        ERROR=p.pink_text, SUCCESS=p.green_text, GREEN_PROGRESS=p.green_text,
        DANGER_BG='#AD6262', DIVIDER=p.track,
    )
