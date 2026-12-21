"""Identidade visual compartilhada pelas conquistas do Lunary."""
from services.insignia_art import design_key, insignia_svg

import flet as ft

# Os nomes das seis medalhas originais permanecem estáveis.
BADGE_ART = {
    'Primeiros passos': ('paw', 'Estudo', 'sessão'),
    'Ao luar': ('moon', 'Estudo', 'tempo'),
    'Constelação': ('constellation', 'Rotina', 'dias'),
    'Mente curiosa': ('book', 'Estudo', 'matérias'),
    'Ritual de foco': ('timer', 'Foco', 'focos'),
    'Brilho lunar': ('trophy', 'Especiais', 'tempo'),
    'Rotina constante': ('calendar', 'Rotina', 'dias'),
    'Estudante dedicada': ('star', 'Estudo', 'tempo'),
    'Primeiro foco': ('first_focus', 'Foco', 'focos'),
    'Estrela lunar': ('stellar', 'Especiais', 'tempo'),
    'Pequenos passos': ('steps_10', 'Estudo', 'sessões'),
    'Florescendo': ('bloom_25', 'Estudo', 'tempo'),
    'Órbita constante': ('orbit_14', 'Rotina', 'dias'),
    'Universo de dedicação': ('universe_30', 'Rotina', 'dias'),
    'Mestre do tempo': ('master_25', 'Foco', 'focos'),
    'Exploradora do saber': ('explorer_5', 'Estudo', 'matérias'),
    'Chuva de estrelas': ('shower_100', 'Estudo', 'sessões'),
    'Além da Lua': ('beyond_250', 'Especiais', 'tempo'),
    'Horizontes infinitos': ('horizons_500', 'Especiais', 'tempo'),
    'Uma jornada lunar': ('journey_1000', 'Especiais', 'tempo'),
}
CATEGORIES = ('Todas', 'Estudo', 'Rotina', 'Foco', 'Especiais')


def badge_category(badge):
    return BADGE_ART.get(badge['name'], ('star', 'Especiais', ''))[1]


def badge_image(badge, size=72):
    key = badge.get('id') or BADGE_ART[badge['name']][0]
    svg = insignia_svg(design_key(key), badge.get('rank', 0), badge['unlocked'])
    return ft.Image(src=svg, width=size, height=size, fit=ft.BoxFit.CONTAIN)


def phase_image(index, size=100, unlocked=True):
    return ft.Image(src=f'achievements/phase_{index}.png', width=size, height=size,
                    fit=ft.BoxFit.CONTAIN, opacity=1.0 if unlocked else .38)


def badge_progress_label(badge):
    value, target = min(badge['value'], badge['target']), badge['target']
    unit = badge.get('unit', BADGE_ART.get(badge['name'], ('star', '', ''))[2])
    if unit == 'tempo':
        def duration(seconds):
            h, remainder = divmod(seconds, 3600)
            m = remainder // 60
            if not h:
                return f'{m}m' if m or not seconds else f'{seconds}s'
            return f'{h}h {m:02d}m' if m else f'{h}h'
        return f'{duration(value)} / {duration(target)}'
    return f'{value} / {target}'
