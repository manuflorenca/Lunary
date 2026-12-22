
# LUNARY_I18N_V1
from services.i18n import tr
import asyncio
import flet as ft

from styles import colors


def splash_view(page: ft.Page):

    # ==========================
    # DIMENSÕES DA LOGO
    # ==========================

    logo_width = min(
        310,
        max(180, (page.width or 390) - 48),
    )

    logo_height = logo_width * 412 / 505

    # ==========================
    # CAMADAS ANIMADAS
    # ==========================

    def logo_layer(filename, scale=1, offset=0):

        return ft.Container(
            width=logo_width,
            height=logo_height,

            opacity=0,
            scale=scale,
            offset=ft.Offset(0, offset),

            animate_opacity=350,

            animate_scale=ft.Animation(
                550,
                ft.AnimationCurve.EASE_OUT_BACK,
            ),

            animate_offset=ft.Animation(
                500,
                ft.AnimationCurve.EASE_OUT_BACK,
            ),

            content=ft.Image(
                src=f"brand/{filename}",
                width=logo_width,
                height=logo_height,
                fit=ft.BoxFit.CONTAIN,
            ),
        )

    # Lua crescente

    moon = logo_layer(
        "lunary_moon.png",
        scale=0.75,
    )

    # Rostinho da Luna

    luna = logo_layer(
        "lunary_luna.png",
        scale=0.85,
        offset=0.12,
    )

    # Nome personalizado

    wordmark = logo_layer(
        "lunary_wordmark.png",
        scale=0.85,
        offset=0.10,
    )

    # Estrelas e coração

    details = logo_layer(
        "lunary_details.png",
        scale=0.95,
    )

    # ==========================
    # LOGO COMPLETA
    # ==========================

    logo = ft.Stack(
        width=logo_width,
        height=logo_height,
        alignment=ft.Alignment.CENTER,

        controls=[
            moon,
            luna,
            wordmark,
            details,
        ],
    )

    # ==========================
    # SLOGAN
    # ==========================

    slogan = ft.Container(
        opacity=0,
        animate_opacity=500,

        content=ft.Text(
            tr("Transforme tempo em progresso."),
            size=14,
            color=colors.PRIMARY,
            text_align=ft.TextAlign.CENTER,
            italic=True,
        ),
    )

    # ==========================
    # BARRA DE CARREGAMENTO
    # ==========================

    loading_text = ft.Text(
        tr("Preparando sua jornada lunar... ♡"),
        size=14,
        color=colors.PRIMARY,
        text_align=ft.TextAlign.CENTER,
    )

    progress = ft.ProgressBar(
        width=210,
        height=9,
        value=0,
        color="#A48AB8",
        bgcolor=colors.SECONDARY,
    )

    loading = ft.Container(
        opacity=0,
        animate_opacity=400,

        content=ft.Column(
            spacing=14,

            horizontal_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),

            controls=[
                loading_text,
                progress,
            ],
        ),
    )

    # ==========================
    # NUVENS DECORATIVAS
    # ==========================

    clouds = ft.Container(
        left=0,
        right=0,
        bottom=0,
        height=135,

        opacity=0,
        offset=ft.Offset(0, 0.2),

        animate_opacity=600,

        animate_offset=ft.Animation(
            700,
            ft.AnimationCurve.EASE_OUT,
        ),

        content=ft.Image(
            src="brand/lunary_clouds.png",
            fit=ft.BoxFit.FILL,
        ),
    )

    # ==========================
    # INTERFACE DA SPLASH
    # ==========================

    view = ft.Container(
        expand=True,
        bgcolor=colors.BACKGROUND,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                                   colors=[colors.SECONDARY, colors.BACKGROUND]),

        content=ft.Stack(
            expand=True,

            controls=[

                clouds,

                ft.Container(
                    left=24,
                    right=24,
                    top=0,
                    bottom=100,

                    alignment=ft.Alignment.CENTER,

                    content=ft.Column(
                        spacing=16,

                        alignment=(
                            ft.MainAxisAlignment.CENTER
                        ),

                        horizontal_alignment=(
                            ft.CrossAxisAlignment.CENTER
                        ),

                        controls=[

                            logo,

                            slogan,

                            ft.Container(height=30),

                            loading,
                        ],
                    ),
                ),
            ],
        ),
    )

    # ==========================
    # SEQUÊNCIA DA ANIMAÇÃO
    # ==========================

    async def play():

        await asyncio.sleep(0.12)

        # 1. Lua crescente

        moon.opacity = 1
        moon.scale = 1

        clouds.opacity = 1
        clouds.offset = ft.Offset(0, 0)

        page.update()

        await asyncio.sleep(0.35)

        # 2. Luna aparece

        luna.opacity = 1
        luna.scale = 1
        luna.offset = ft.Offset(0, 0)

        page.update()

        await asyncio.sleep(0.38)

        # 3. Nome Lunary

        wordmark.opacity = 1
        wordmark.scale = 1
        wordmark.offset = ft.Offset(0, 0)

        page.update()

        await asyncio.sleep(0.35)

        # 4. Estrelas e slogan

        details.opacity = 1
        details.scale = 1

        slogan.opacity = 1

        loading.opacity = 1

        page.update()

        # 5. Progresso visual da abertura

        for i in range(1, 31):

            progress.value = i / 30

            try:
                progress.update()
            except RuntimeError:
                page.update()

            await asyncio.sleep(0.035)

        loading_text.value = (
            tr("Tudo pronto! ♡")
        )

        page.update()

        await asyncio.sleep(0.25)

    return view, play
