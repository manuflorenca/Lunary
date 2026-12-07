# LUNARY_WEARABLES_V2
"""Escolhe as animações vestidas sem modificar os arquivos originais."""
from services.wardrobe import get_wardrobe

WEARABLE_IDS = frozenset({'bow', 'glasses', 'hat', 'scarf', 'crown'})
BOW_SOURCES = frozenset({
    'luna_idle.webp', 'luna_carente_animated.webp', 'luna_triste_animated.webp',
    'luna_bravinha_animated.webp', 'luna_esperancosa_animated.webp',
    'luna_celebrating_animated.webp', 'luna_studying_animated.webp',
    'luna_sleeping_animated.webp', 'luna_default.png', 'luna_front.png',
})
BOW_ICON = 'accessories/bow.png'


def accessory_icon(accessory_id):
    if accessory_id not in WEARABLE_IDS and accessory_id != 'original':
        accessory_id = 'original'
    return f'accessories/{accessory_id}.png'


def dressed_src(src, accessory=None):
    if accessory is None:
        try:
            accessory = get_wardrobe()['equipped_item']
        except Exception as exc:
            print('Luna (acessório):', exc)
            return src
    key = accessory.get('id')
    if key not in WEARABLE_IDS or not src.startswith('luna/'):
        return src
    name = src.split('/')[-1]
    if name not in BOW_SOURCES:
        return src
    return f'accessories/{key}/{name}'
