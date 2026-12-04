
import asyncio
import io
import math
import struct
import wave

import flet as ft
import flet_audio as fta

from services.preferences import get_preferences


# ==========================
# GERAR SOM DO LUNARY
# ==========================

def create_chime():

    sample_rate = 22050

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as audio:

        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)

        notes = [
            (523.25, 0.24),
            (659.25, 0.24),
            (783.99, 0.45),
        ]

        frames = bytearray()

        for frequency, duration in notes:

            samples = int(
                sample_rate * duration
            )

            for i in range(samples):

                t = i / sample_rate

                attack = min(
                    t / 0.02, 1
                )

                decay = max(
                    0, 1 - t / duration
                )

                envelope = attack * decay ** 2

                signal = math.sin(
                    2 * math.pi * frequency * t
                )

                amplitude = int(
                    signal * envelope * 10000
                )

                frames.extend(
                    struct.pack("<h", amplitude)
                )

            frames.extend(
                b"\x00\x00"
                * int(sample_rate * 0.05)
            )

        audio.writeframes(frames)

    return buffer.getvalue()


# ==========================
# SERVIÇO DE AVISOS
# ==========================

class AlertService:

    def __init__(self, page):

        self.page = page

        self.running = False

        self.wake_enabled = False

        self.wake_lock = asyncio.Lock()

        self.audio = fta.Audio(
            src=create_chime(),
            autoplay=False,
            volume=0.65,
            release_mode=fta.ReleaseMode.STOP,
        )

        page.services.append(self.audio)

        self.haptic = ft.HapticFeedback()

        self.wakelock = ft.Wakelock()

    # ==========================
    # SOM
    # ==========================

    async def play_sound(self):

        await self.audio.play()

    # ==========================
    # VIBRAÇÃO
    # ==========================

    async def vibrate(self):

        await self.haptic.vibrate()

    # ==========================
    # AVISO VISUAL
    # ==========================

    def show_message(self, message):

        self.page.show_dialog(

            ft.SnackBar(
                content=ft.Text(message),
                bgcolor="#756587",
            )
        )

    # ==========================
    # AVISOS CONFIGURADOS
    # ==========================

    async def notify(self, message):

        preferences = get_preferences()

        errors = []

        if preferences["visual_alerts"]:

            try:

                self.show_message(message)

            except Exception as error:

                print("Erro no aviso visual:", error)

                errors.append("aviso visual")

        if preferences["sound"]:

            try:

                await self.play_sound()

            except Exception as error:

                print("Erro no áudio:", error)

                errors.append("som")

        if preferences["vibration"]:

            try:

                await self.vibrate()

            except Exception as error:

                print("Erro na vibração:", error)

                errors.append("vibração")

        return errors

    # ==========================
    # CONTROLE DA TELA
    # ==========================

    def set_running(self, running):

        self.running = running

        self.refresh_wake()

    def refresh_wake(self):

        self.page.run_task(
            self.apply_wake
        )

    async def apply_wake(self):

        async with self.wake_lock:

            try:

                preferences = get_preferences()

                desired = (
                    self.running
                    and bool(
                        preferences["keep_awake"]
                    )
                )

                if desired == self.wake_enabled:

                    return

                if desired:

                    await self.wakelock.enable()

                else:

                    await self.wakelock.disable()

                self.wake_enabled = desired

            except Exception as error:

                print(
                    "Erro ao controlar a tela:",
                    error
                )
