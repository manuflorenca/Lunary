"""Identidade visual compartilhada pelas conquistas do Lunary."""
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
    key = BADGE_ART.get(badge['name'], ('star', '', ''))[0]
    return ft.Image(src=f'achievements/{key}.png', width=size, height=size,
                    fit=ft.BoxFit.CONTAIN, opacity=1.0 if badge['unlocked'] else .35,
                    error_content=ft.Text(badge['icon'], size=max(12, int(size*.45))))


def phase_image(index, size=100, unlocked=True):
    return ft.Image(src=f'achievements/phase_{index}.png', width=size, height=size,
                    fit=ft.BoxFit.CONTAIN, opacity=1.0 if unlocked else .38)


def badge_progress_label(badge):
    value, target = min(badge['value'], badge['target']), badge['target']
    unit = BADGE_ART.get(badge['name'], ('star', '', ''))[2]
    if unit == 'tempo':
        h, remainder = divmod(int(value), 3600)
        m = remainder // 60
        current = f'{h}h {m:02d}m' if h else f'{m}m'
        return f'{current} / {target // 3600}h'
    return f'{value}/{target} {unit}'.strip()
