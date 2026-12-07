# LUNARY_MOBILE_V1

# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import asyncio
import io
import math
import struct
import wave

import flet as ft
import flet_audio as fta

from services.preferences import get_preferences
from services.native_alerts import NativeAlerts


# ==========================
# GERAR SOM DO LUNARY
# ==========================

def create_chime(rest=False):

    sample_rate = 22050

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as audio:

        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)

        notes = ([(783.99, .32), (659.25, .32), (523.25, .55), (659.25, .5)]
                 if rest else [(523.25, .24), (659.25, .24), (783.99, .45)])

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
        self.sound_lock = asyncio.Lock()

        self.audio = fta.Audio(
            src="sounds/lunary_alarm.wav",
            autoplay=False,
            volume=0.65,
            release_mode=fta.ReleaseMode.RELEASE,
            context=fta.AudioContext(focus=fta.AudioFocus.MIX_WITH_OTHERS),
        )

        page.services.append(self.audio)
        self.rest_audio = fta.Audio(src="sounds/lunary_rest_alarm.wav", autoplay=False,
                                   volume=0.85, release_mode=fta.ReleaseMode.RELEASE,
                                   context=fta.AudioContext(focus=fta.AudioFocus.MIX_WITH_OTHERS))
        page.services.append(self.rest_audio)
        self.native = NativeAlerts(page)

        self.haptic = ft.HapticFeedback()

        self.wakelock = ft.Wakelock()

    # ==========================
    # SOM
    # ==========================

    async def _silence_players(self):
        # O mesmo princípio que corrigiu a chuva: mutar antes de liberar.
        for player in (self.audio, self.rest_audio):
            try:
                player.volume = 0
                player.update()
            except Exception as exc:
                print("Alarme (volume):", exc)
            try:
                await player.release()
            except Exception as exc:
                print("Alarme (release):", exc)
                try:
                    await player.pause()
                except Exception as fallback:
                    print("Alarme (pause):", fallback)

    async def stop_sound(self, e=None):
        async with self.sound_lock:
            await self._silence_players()

    async def play_sound(self, rest=False):
        async with self.sound_lock:
            await self._silence_players()
            player = self.rest_audio if rest else self.audio
            player.volume = 0.85
            player.update()
            # play(position=0) reinicia o arquivo; não usar stop(), ausente na API.
            try:
                await player.play(position=0)
            except Exception:
                await self._silence_players()
                raise

    async def test_sound(self):
        await self.play_sound(rest=True)
        await asyncio.sleep(1)
        try:
            position = await self.rest_audio.get_current_position(timeout=3)
            return position is not None and position.total_seconds() > 0
        except Exception as exc:
            print("Alarme (posição):", exc)
            return False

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
                content=ft.Text(tr(message)),
                bgcolor="#756587",
            )
        )

    # ==========================
    # AVISOS CONFIGURADOS
    # ==========================

    async def notify(self, message, rest=False):
        message = tr(message)
        preferences = get_preferences()
        errors = []
        native_sent = False
        audio_started = False
        # Uma notificação entregue não substitui o alarme de 60 segundos.
        if preferences["sound"]:
            try:
                await self.play_sound(rest)
                audio_started = True
            except Exception as error:
                print("Erro no áudio:", error)
                errors.append("som")
        if preferences["visual_alerts"]:
            try:
                self.show_message(message)
            except Exception as error:
                print("Erro no aviso visual:", error)
                errors.append("aviso visual")
            if self.native.supported:
                try:
                    native_sent = await self.native.show(
                        message, sound=bool(preferences["sound"] and not audio_started),
                        vibration=bool(preferences["vibration"]))
                    if not native_sent:
                        errors.append("permissão de notificações do Android")
                except Exception as error:
                    print("Erro na notificação nativa:", error)
                    errors.append("notificação Android")
        if preferences["vibration"] and not native_sent:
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
