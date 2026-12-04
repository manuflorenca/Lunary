
import flet as ft

from components.luna import luna_avatar
from services.wardrobe import get_wardrobe


def animated_luna(size=220, accessory=None):

    if accessory is None:

        accessory = get_wardrobe()[
            "equipped_item"
        ]

    # Nova animação frontal

    animation = ft.Image(
        src="luna/luna_idle.webp",
        width=size,
        height=size,
        fit=ft.BoxFit.CONTAIN,

        error_content=ft.Image(
            src="luna/luna_front.png",
            width=size,
            height=size,
            fit=ft.BoxFit.CONTAIN,
        ),
    )

    # Coleira original

    if accessory["id"] == "original":

        return animation

    # Manter o acessório equipado

    accessory_badge = ft.Container(
        right=8,
        bottom=8,

        width=42,
        height=42,

        bgcolor=accessory["color"],
        border_radius=24,

        alignment=ft.Alignment.CENTER,

        content=ft.Text(
            accessory["icon"],
            size=23,
        ),
    )

    return ft.Stack(
        width=size,
        height=size,

        alignment=ft.Alignment.CENTER,

        controls=[
            animation,
            accessory_badge,
        ],
    )
