"""Mascote animada com o acessório integrado aos quadros."""
import flet as ft
from services.luna_accessories import dressed_src


def animated_luna(size=220, accessory=None):
    return ft.Image(
        src=dressed_src("luna/luna_idle.webp", accessory),
        width=size,
        height=size,
        fit=ft.BoxFit.CONTAIN,
        error_content=ft.Image(
            src=dressed_src("luna/luna_front.png", accessory),
            width=size,
            height=size,
            fit=ft.BoxFit.CONTAIN,
            error_content=ft.Image(src="luna/luna_front.png", width=size,
                                   height=size, fit=ft.BoxFit.CONTAIN),
        ),
    )
