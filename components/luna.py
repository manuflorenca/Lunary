# LUNARY_BOW_V1

import flet as ft
from services.luna_accessories import dressed_src, WEARABLE_IDS

from styles import colors
from services.wardrobe import get_wardrobe


def luna_avatar(size=165, accessory=None):

    if accessory is None:

        accessory = get_wardrobe()[
            "equipped_item"
        ]

    if accessory['id'] in WEARABLE_IDS or accessory['id'] == 'original':
        return ft.Image(src=dressed_src('luna/luna_idle.webp', accessory),
                        width=size, height=size, fit=ft.BoxFit.CONTAIN)

    image_path = (
        accessory["image"]
        or "luna/luna_default.png"
    )

    image = ft.Image(
        src=image_path,
        width=size,
        height=size,
    )

    # Quando a ilustração definitiva existir,
    # utilizar diretamente a imagem personalizada

    if accessory["image"]:

        return image

    # Representação provisória do acessório

    accessory_badge = ft.Container(
        right=0,
        bottom=0,
        width=size * 0.32,
        height=size * 0.32,
        bgcolor=accessory["color"],
        border_radius=size * 0.16,
        alignment=ft.Alignment.CENTER,

        content=ft.Text(
            accessory["icon"],
            size=size * 0.19,
            text_align=ft.TextAlign.CENTER,
        ),
    )

    return ft.Stack(
        width=size,
        height=size,
        alignment=ft.Alignment.CENTER,

        controls=[
            image,
            accessory_badge,
        ],
    )
