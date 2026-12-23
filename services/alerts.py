# LUNARY_MOBILE_V1

# LUNARY_I18N_V1
from services.i18n import tr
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

    ALARM_SECONDS = 60

    def __init__(self, page):

        self.page = page

        self.running = False

        self.wake_enabled = False

        self.wake_lock = asyncio.Lock()
        self.sound_lock = asyncio.Lock()
        self._sound_epoch = 0
        self._playing_epoch = None
        self._last_started_epoch = None
        self._auto_stop_task = None
        self._ambient = None

        alarm_context = fta.AudioContext(
            focus=fta.AudioFocus.MIX_WITH_OTHERS,
            respect_silence=False,
        )
        self.audio = fta.Audio(
            src="sounds/lunary_alarm.ogg",
            autoplay=False,
            volume=0.65,
            release_mode=fta.ReleaseMode.RELEASE,
            context=alarm_context,
        )

        page.services.append(self.audio)
        self.rest_audio = fta.Audio(src="sounds/lunary_rest_alarm.ogg", autoplay=False,
                                   volume=0.85, release_mode=fta.ReleaseMode.RELEASE,
                                   context=alarm_context)
        page.services.append(self.rest_audio)
        self.native = NativeAlerts(page)
        self.native.on_stop_alarm = self.request_stop_sound

        self.haptic = ft.HapticFeedback()

        self.wakelock = ft.Wakelock()

    def set_ambient(self, ambient):
        self._ambient = ambient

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

    @property
    def alarm_busy(self):
        return self._playing_epoch is not None or self.sound_lock.locked()

    @property
    def sound_epoch(self):
        return self._sound_epoch

    def _cancel_auto_stop(self):
        task = self._auto_stop_task
        self._auto_stop_task = None
        if task is not None and task is not asyncio.current_task():
            task.cancel()

    def _set_ambient_paused(self, paused):
        ambient = getattr(self, "_ambient", None)
        if ambient is None:
            return
        fn = getattr(ambient, "pause_for_alarm" if paused else "resume_after_alarm", None)
        if fn is not None:
            try:
                fn()
            except Exception as exc:
                print("Alarme (ambiente):", exc)

    async def _stop_before(self, epoch):
        async with self.sound_lock:
            # Não interromper um alarme novo iniciado depois do pedido de parada.
            if self._playing_epoch is not None and self._playing_epoch >= epoch:
                return
            self._cancel_auto_stop()
            self._playing_epoch = None
            await self._silence_players()
            self._set_ambient_paused(False)
            if self.native.supported:
                await self.native.dismiss_active_alarm()

    def request_stop_sound(self):
        # Invalida imediatamente avisos antigos, inclusive os ainda na fila.
        self._sound_epoch += 1
        self.page.run_task(self._stop_before, self._sound_epoch)

    async def stop_sound(self, e=None):
        self._sound_epoch += 1
        await self._stop_before(self._sound_epoch)

    async def _auto_stop(self):
        try:
            await asyncio.sleep(self.ALARM_SECONDS)
            async with self.sound_lock:
                if self._auto_stop_task is not asyncio.current_task():
                    return
                self._auto_stop_task = None
                self._playing_epoch = None
                await self._silence_players()
                self._set_ambient_paused(False)
        except asyncio.CancelledError:
            return

    async def play_sound(self, rest=False, sound_epoch=None, reuse=False):
        if sound_epoch is None:
            sound_epoch = self._sound_epoch
        async with self.sound_lock:
            if sound_epoch != self._sound_epoch:
                return False
            # A phase alarm started in the background must not restart on return.
            if reuse and self._last_started_epoch == sound_epoch:
                return True
            self._cancel_auto_stop()
            self._playing_epoch = None
            await self._silence_players()
            if sound_epoch != self._sound_epoch:
                return False
            pause_ambient = getattr(self, "_set_ambient_paused", None)
            if pause_ambient is not None:
                pause_ambient(True)
            player = self.rest_audio if rest else self.audio
            player.volume = 0.85
            try:
                player.update()
                # Os arquivos existentes não são colocados em loop.
                await player.play(position=0)
                if sound_epoch != self._sound_epoch:
                    await self._silence_players()
                    if pause_ambient is not None:
                        pause_ambient(False)
                    return False
                self._playing_epoch = sound_epoch
                self._last_started_epoch = sound_epoch
                self._auto_stop_task = asyncio.create_task(self._auto_stop())
                return True
            except Exception:
                await self._silence_players()
                if pause_ambient is not None:
                    pause_ambient(False)
                raise

    async def play_background_alarm(self, rest, sound_epoch):
        # Let an in-flight scheduling request finish before using the player.
        if await self.native.has_phase_alarm() or sound_epoch != self._sound_epoch:
            return False
        if not get_preferences()["sound"]:
            return False
        try:
            return await self.play_sound(rest, sound_epoch, reuse=True)
        except Exception as exc:
            print("Alarme em segundo plano:", exc)
            return False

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

    async def notify(self, message, rest=False, sound_epoch=None, allow_sound=False,
                     revision=None):
        if sound_epoch is None:
            sound_epoch = self._sound_epoch
        if sound_epoch != self._sound_epoch:
            return []
        preferences = get_preferences()
        # A local fallback may have started while the view was detached.
        async with self.sound_lock:
            played = self._last_started_epoch == sound_epoch
        if sound_epoch != self._sound_epoch:
            return []
        sound = allow_sound and bool(preferences["sound"]) and not played
        vibration = bool(preferences.get("vibration", False))
        visual = bool(preferences["visual_alerts"])
        errors = []
        native_owned = False
        if visual:
            try:
                self.show_message(message)
            except Exception as error:
                print("Erro no aviso visual:", error)
                errors.append("aviso visual")
        if self.native.supported and (visual or sound) and sound_epoch == self._sound_epoch:
            try:
                if revision is None:  # Manual save, never a Pomodoro/Continuous deadline.
                    if visual:
                        native_owned = await self.native.show(
                            message, sound=False, vibration=vibration, rest=rest)
                else:
                    native_owned = await self.native.complete_phase(
                        revision, message, rest, sound, vibration)
                if not native_owned and (visual or sound):
                    errors.append("permissão de notificações do Android")
            except Exception as error:
                # A transport failure after posting is ambiguous. Do not
                # play over a native alert or a channel silenced by the user.
                native_owned = True
                print("Erro na notificação nativa:", error)
                errors.append("notificação Android")
        if sound and not native_owned and sound_epoch == self._sound_epoch:
            try:
                await self.play_sound(rest, sound_epoch, reuse=True)
            except Exception as error:
                print("Erro no áudio:", error)
                errors.append("som")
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
