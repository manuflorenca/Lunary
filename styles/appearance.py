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
    background='#F7F4EE', surface='#FFFDF9', accent='#756587',
    text='#59466D', muted='#81728C', lavender='#E8DEEF',
    green='#E3EBDC', green_text='#526E50', pink='#F4E0E3',
    pink_text='#965F60', gold_surface='#FFF5DE', gold_text='#826339',
    gold_track='#EEDDBB', gold_fill='#C8A361', button_start='#756587',
    button_end='#9780AD', button_text='#FFFFFF', progress='#9B89B3',
    track='#EEE7F1', locked_surface='#F2EEE9', locked_text='#81728C',
    logo_surface='#F1E9F3', day_sky=('#C5DDEB', '#F8E9D1'),
    night_sky=('#C7B3DC', '#E9DDEC'), day_hills=('#E6DDEB', '#F5E9D8'),
    night_hills=('#C7B5DC', '#E9DDEC'),
)

DARK = Palette(
    background='#211E2C', surface='#2C2838', accent='#CBB5E5',
    text='#F0E5F6', muted='#B7A9C6', lavender='#352D44',
    green='#293D37', green_text='#B3D0AE', pink='#443039',
    pink_text='#E1A6B5', gold_surface='#403729', gold_text='#F4D38E',
    gold_track='#5C4D38', gold_fill='#E2BD75', button_start='#CBB5E5',
    button_end='#B59CD2', button_text='#30263F', progress='#B9A1D2',
    track='#494056', locked_surface='#3C3548', locked_text='#B7A9C6',
    logo_surface='#E8DEEF', day_sky=('#36495D', '#4D4858'),
    night_sky=('#403452', '#30293D'), day_hills=('#51495F', '#393244'),
    night_hills=('#554366', '#352C44'),
)


def get_palette(dark=False):
    return DARK if dark else LIGHT


# Arquivo privado, fora do repositório. Não altera o esquema do SQLite.
APPEARANCE_PATH = Path(DATA_DIR) / 'appearance.txt'


def load_dark_mode():
    try:
        return APPEARANCE_PATH.read_text(encoding='utf-8').strip() == 'dark'
    except OSError:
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


def configure_dark_theme(page):
    page.dark_theme = ft.Theme(font_family='Nunito', color_scheme_seed=DARK.accent)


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

