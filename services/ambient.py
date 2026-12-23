"""Um único serviço de áudio por página. O relógio nunca espera pelo player."""
import asyncio
import json
import math
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

import flet as ft
import flet_audio as fta

from services.database import DATA_DIR
from services.sound_catalog import SOUNDS

PATH = Path(DATA_DIR) / 'ambient_sounds.json'
ASSETS = Path(os.getenv('FLET_ASSETS_DIR') or Path(__file__).resolve().parents[1] / 'assets')
ERROR = 'Não foi possível tocar o som. Confira a saída de áudio e tente novamente.'
MAX_PREFS_BYTES = 64 * 1024


def read_preferences():
    try:
        st = os.lstat(PATH)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_size > MAX_PREFS_BYTES:
            saved = {}
        else:
            with PATH.open('rb') as handle:
                raw = handle.read(MAX_PREFS_BYTES + 1)
            saved = json.loads(raw.decode('utf-8')) if len(raw) <= MAX_PREFS_BYTES else {}
    except (OSError, UnicodeError, ValueError):
        saved = {}
    if not isinstance(saved, dict) or not isinstance(saved.get('tracks'), dict):
        saved = {}
    tracks = {}
    selected = None
    for key, sound in SOUNDS.items():
        old = saved.get('tracks', {}).get(key)
        if not isinstance(old, dict):
            old = {}
        if selected is None and old.get('enabled') is True:
            selected = key
        volume = old.get('volume')
        tracks[key] = dict(enabled=False, volume=max(0, min(100, volume))
                           if type(volume) is int else sound.volume)
    # Se todas as faixas antigas estavam desligadas, não iniciar a chuva por engano.
    tracks[selected or 'rain']['enabled'] = True
    return dict(enabled=bool(selected and saved.get('enabled') is True), tracks=tracks)


def source_for(key, *, windows=False):
    windows_src = f'sounds/windows/{key}.mp3'
    if windows and (ASSETS / windows_src).is_file():
        return windows_src
    return f'sounds/{key}.ogg'


def available(key, *, windows=False):
    # Nos pacotes que usam o bundle Flutter, o caminho virtual é resolvido pela ponte.
    virtual = os.getenv('FLET_PLATFORM') in ('android', 'ios') and not (ASSETS / 'sounds').is_dir()
    return key in SOUNDS and (virtual or (ASSETS / source_for(key, windows=windows)).is_file())


class AmbientSounds:
    def __init__(self, page):
        self.page = page
        self.windows = (getattr(page, 'platform', None) == ft.PagePlatform.WINDOWS
                        and not getattr(page, 'web', False))
        self.preferences = read_preferences()
        self.studying = self.study_paused = self.user_paused = self.preview = False
        self._alarm_paused = False
        self.lock = asyncio.Lock()
        self.loaded = None
        self.state = 'idle'
        self.last_error = ''
        self.position_unconfirmed = False
        self.refresh = None
        self.player = fta.Audio(
            src=None, autoplay=False, volume=0, release_mode=fta.ReleaseMode.LOOP,
            context=fta.AudioContext(focus=fta.AudioFocus.MIX_WITH_OTHERS),
            on_state_change=self.on_state_change)
        try:
            automatically_registered = ft.context.page is page
        except RuntimeError:
            automatically_registered = False
        if not automatically_registered:
            if isinstance(page, ft.Page):
                # O mesmo registro usado por Service.__post_init__ no Flet 1.1.4.
                page._services.register_service(self.player)
            else:
                page.services.append(self.player)

    def ensure_mounted(self):
        # Em Flet 1.1.4, serviços criados em callbacks entram no registro da página.
        # Fora desse contexto, a lista da View só é enviada na próxima atualização.
        if isinstance(self.page, ft.Page) and self.page.get_control(self.player._i) is not self.player:
            self.page.update()
            if self.page.get_control(self.player._i) is not self.player:
                raise RuntimeError('O player ainda não foi montado na página.')

    @property
    def selected(self):
        return next((k for k, track in self.preferences['tracks'].items() if track.get('enabled')), 'rain')

    @property
    def volume(self):
        key = self.selected
        limit = .40 if key == 'luna' else .65
        raw = self.preferences['tracks'][key].get('volume', SOUNDS[key].volume)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
            raw = SOUNDS[key].volume
        clamped = max(0, min(100, raw))
        return clamped / 100 * limit

    def select(self, key):
        if key not in SOUNDS:
            raise ValueError('Som desconhecido')
        for name, track in self.preferences['tracks'].items():
            track['enabled'] = name == key

    def save(self):
        temp = None
        try:
            PATH.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=PATH.parent,
                                    prefix=".ambient-", delete=False) as file:
                temp = Path(file.name)
                json.dump(self.preferences, file, ensure_ascii=False)
            os.replace(temp, PATH)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)

    def set_studying(self, studying, *, paused=False):
        self.studying, self.study_paused = bool(studying), paused
        if self.preview or not (studying or paused):
            self.user_paused = False
        self.preview = False
        self.page.run_task(self.sync)

    def pause_for_alarm(self):
        if not self._alarm_paused:
            self._alarm_paused = True
            if self.state in ('playing', 'loading'):
                self.page.run_task(self.sync)

    def resume_after_alarm(self):
        if self._alarm_paused:
            self._alarm_paused = False
            if self.target() == 'playing':
                self.page.run_task(self.sync)

    def toggle(self, key):
        pause = key == self.selected and self.state in ('playing', 'loading')
        self.select(key)
        self.user_paused = pause
        if self.studying:
            self.preferences['enabled'] = True
        else:
            self.preview = True

    def set_enabled(self, enabled):
        self.preferences['enabled'] = bool(enabled)
        if not self.preferences['enabled'] or not self.preview:
            self.user_paused = self.preview = False

    def target(self):
        if self.preview or (self.studying and self.preferences['enabled']):
            return 'paused' if (self.user_paused or self._alarm_paused) else 'playing'
        if self.study_paused and self.preferences['enabled']:
            return 'paused'
        return 'idle'

    async def on_state_change(self, event):
        # COMPLETED também pode indicar uma volta normal. Nunca dar play por evento.
        if self.state == 'playing' and not self.lock.locked():
            if event.state in (fta.AudioState.PAUSED, fta.AudioState.STOPPED):
                self.user_paused = True
                self.state = 'paused'
                if self.refresh:
                    self.refresh()

    def gain(self, value):
        if self.player.volume != value:
            self.player.volume = value
            self.player.update()

    async def ramp(self, end):
        start = self.player.volume
        if start == end:
            return
        for step in range(1, 5):
            if end and (self.target() != 'playing' or self.loaded != self.selected):
                self.gain(0)
                return
            self.gain(end if step == 4 else start + (end-start)*step/4)
            if step < 4:
                await asyncio.sleep(.025)

    async def release(self):
        if self.loaded is None:
            return
        self.state = 'releasing'
        try:
            self.gain(0)
        finally:
            # O backend web retém a URL após release e não recarrega a mesma faixa.
            stop = self.player.pause if getattr(self.page, 'web', False) else self.player.release
            await asyncio.wait_for(stop(), 3)
        self.loaded = None
        self.state = 'idle'

    async def observe_windows_position(self, key):
        previous = None
        for _ in range(12):
            if self.target() != 'playing' or self.selected != key:
                return
            try:
                position = await asyncio.wait_for(self.player.get_current_position(), .4)
            except (TimeoutError, RuntimeError):
                position = None
            if position is not None:
                current = position.in_milliseconds
                if previous is not None and current != previous:
                    return  # Uma volta do loop também indica movimento.
                previous = current
            await asyncio.sleep(.2)
        if self.target() == 'playing' and self.selected == key:
            self.position_unconfirmed = True
            print(f'Lunary Sounds ({self.player.src}): posição não confirmada pelo Windows.')

    async def reconcile(self):
        key, target = self.selected, self.target()
        if self.loaded and (self.loaded != key or target == 'idle' or self.state == 'error'):
            if self.state == 'playing':
                await self.ramp(0)
            await self.release()
        if target == 'idle' or key != self.selected or target != self.target():
            return
        if target == 'paused':
            if self.state == 'playing':
                await self.ramp(0)
                await asyncio.wait_for(self.player.pause(), 3)
                self.state = 'paused'
            return
        if self.state != 'playing':
            if not available(key, windows=self.windows):
                raise FileNotFoundError(key)
            self.ensure_mounted()
            self.position_unconfirmed = False
            self.gain(0)
            resume = self.state == 'paused' and self.loaded == key
            self.state = 'loading'
            self.loaded = key
            if not resume:
                self.player.src = source_for(key, windows=self.windows)
                self.player.update()
            # Carregar em silêncio protege inclusive trocas durante o preparo nativo.
            if self.refresh:
                self.refresh()
            # Uma fonte nova já começa no início. Evite aguardar um seek a zero no Windows.
            start = self.player.resume if resume or self.windows else self.player.play
            await asyncio.wait_for(start(), 10)
            self.state = 'playing'
            await self.ramp(self.volume)
            if self.windows:
                try:
                    await asyncio.wait_for(self.observe_windows_position(key), 4)
                except TimeoutError:
                    if self.target() == 'playing' and self.selected == key:
                        self.position_unconfirmed = True
                        print(f'Lunary Sounds ({self.player.src}): tempo de consulta da posição excedido.')
        else:
            await self.ramp(self.volume)

    async def sync(self):
        async with self.lock:
            self.last_error = ''
            try:
                for _ in range(16):
                    request = self.selected, self.target(), self.volume
                    await self.reconcile()
                    if request == (self.selected, self.target(), self.volume):
                        break
            except Exception as exc:
                print(f'Lunary Sounds ({self.player.src or self.selected}, {type(exc).__name__}): {exc}')
                self.last_error = 'Arquivo de som indisponível.' if isinstance(exc, FileNotFoundError) else ERROR
                try:
                    await self.release()
                except Exception as error:
                    print('Lunary Sounds (release):', error)
                    try:
                        await asyncio.wait_for(self.player.pause(), 2)
                    except Exception as fallback:
                        print('Lunary Sounds (pause):', fallback)
                self.state = 'error'
            if self.refresh:
                self.refresh()
            return not self.last_error

    async def open_mixer(self, e):
        from screens.sounds import open_sounds
        open_sounds(self.page, self)
