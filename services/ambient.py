# LUNARY_MOBILE_V1
"""Mixer offline do Lunary, independente dos avisos do Pomodoro."""
# LUNARY_I18N_V1
from services.i18n import tr, verbatim, language_card
import asyncio
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import flet as ft
import flet_audio as fta
from services.database import DATA_DIR
from styles.appearance import get_palette

SOUNDS = (
    ("rain", "Chuva na janela", "Chuva suave e constante", "rain.ogg", "CLOUD_QUEUE", 45),
    ("night", "Noite estrelada", "Brisa e pequenos grilos", "night.ogg", "DARK_MODE_ROUNDED", 25),
    ("luna", "Companhia da Luna", "Latidos suaves (efeito experimental)", "luna.ogg", "PETS", 8),
)
PATH = Path(DATA_DIR) / "ambient_sounds.json"


def read_preferences():
    defaults = {"enabled": False, "tracks": {
        key: {"enabled": key == "rain", "volume": volume}
        for key, _, _, _, _, volume in SOUNDS}}
    try:
        saved = json.loads(PATH.read_text(encoding="utf-8"))
        if not isinstance(saved, dict):
            return defaults
        if isinstance(saved.get("enabled"), bool):
            defaults["enabled"] = saved["enabled"]
        tracks = saved.get("tracks", {})
        if not isinstance(tracks, dict):
            return defaults
        for key, track in defaults["tracks"].items():
            value = tracks.get(key, {})
            if not isinstance(value, dict):
                continue
            if isinstance(value.get("enabled"), bool):
                track["enabled"] = value["enabled"]
            volume = value.get("volume")
            if type(volume) is int:
                track["volume"] = max(0, min(100, volume))
    except (OSError, ValueError):
        pass
    return defaults


class AmbientSounds:
    def __init__(self, page):
        self.page = page
        self.preferences = read_preferences()
        self.studying = False
        self.preview = False
        self.lock = asyncio.Lock()
        self.players = {}
        self.playing = set()
        self.needs_release = set()
        self.last_error = ""
        for key, _, _, filename, _, _ in SOUNDS:
            audio = fta.Audio(src=f"sounds/{filename}", autoplay=False,
                              volume=self.volume(key),
                              release_mode=fta.ReleaseMode.LOOP,
                              context=(fta.AudioContext(focus=fta.AudioFocus.MIX_WITH_OTHERS)
                                       if key == "rain" else None))
            self.players[key] = audio
            page.services.append(audio)

    def volume(self, key):
        # Reduz o ganho máximo para que a mistura não fique agressiva.
        limit = 0.65 if key != "luna" else 0.40
        return self.preferences["tracks"][key]["volume"] / 100 * limit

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

    def set_studying(self, studying):
        self.studying = bool(studying)
        self.preview = False
        self.page.run_task(self.sync)

    async def silence(self, key, audio):
        # Em loop, release() cancela inclusive reprodução aguardando carregamento.
        # O mute vem primeiro para proteger contra falhas da ponte de áudio.
        try:
            audio.volume = 0
            audio.update()
        except Exception as exc:
            print(f"Lunary Sounds ({key}, mute): {exc}")
        try:
            await audio.release()
        except Exception as exc:
            print(f"Lunary Sounds ({key}, release): {exc}")
            try:
                await audio.pause()
            except Exception as fallback:
                print(f"Lunary Sounds ({key}, pause): {fallback}")
            # Tentar liberar de novo no próximo sync; nunca desmutar sem reiniciar.
            self.playing.discard(key)
            self.needs_release.add(key)
            return False
        self.playing.discard(key)
        self.needs_release.discard(key)
        return True

    def wants_track(self, key):
        track = self.preferences["tracks"][key]
        enabled = self.preview or (self.studying and self.preferences["enabled"])
        return enabled and track["enabled"] and track["volume"] > 0

    async def sync(self):
        async with self.lock:
            errors = []
            for key, audio in self.players.items():
                try:
                    if not self.wants_track(key):
                        if key in self.playing or key in self.needs_release:
                            if not await self.silence(key, audio):
                                errors.append(key)
                        continue
                    if key in self.needs_release and key not in self.playing:
                        if not await self.silence(key, audio):
                            errors.append(key)
                            continue
                    volume = self.volume(key)
                    if audio.volume != volume:
                        audio.volume = volume
                        audio.update()
                    if key not in self.playing:
                        self.needs_release.add(key)
                        await audio.play()
                        # A pause or mute can arrive while the native player loads.
                        if self.wants_track(key):
                            self.playing.add(key)
                        elif not await self.silence(key, audio):
                            errors.append(key)
                except Exception as exc:
                    print(f"Lunary Sounds ({key}): {exc}")
                    errors.append(key)
                    await self.silence(key, audio)
            self.last_error = ("Não foi possível reproduzir ou parar um som. "
                               "Confira a saída de áudio e tente novamente." if errors else "")
            return not errors

    async def open_mixer(self, e):
        p = get_palette(self.page.theme_mode == ft.ThemeMode.DARK)
        page = self.page
        self.preview = False
        message = ft.Text(tr(""), size=12, color=p.pink_text)
        preview_label = ft.Text(tr("Ouvir prévia"), color=p.accent,
                                weight=ft.FontWeight.BOLD)
        preview_button = ft.Container(bgcolor=p.lavender, border_radius=18,
                                      padding=12, alignment=ft.Alignment.CENTER,
                                      content=preview_label)

        def title(value, size=17):
            return ft.Text(tr(value), size=size, color=p.accent, font_family="Fredoka",
                           weight=ft.FontWeight.BOLD)

        async def changed():
            try:
                self.save()
                error = ""
            except OSError as exc:
                print("Lunary Sounds (preferências):", exc)
                error = "Não foi possível salvar as preferências."
            await self.sync()
            message.value = tr(error or self.last_error)
            page.update()

        async def master_change(e):
            self.preferences["enabled"] = bool(e.control.value)
            self.preview = False
            preview_label.value = tr("Ouvir prévia")
            await changed()

        async def toggle_preview(e):
            self.preview = not self.preview
            preview_label.value = tr("Parar prévia" if self.preview else "Ouvir prévia")
            await self.sync()
            message.value = tr(self.last_error)
            page.update()

        async def dismissed(e):
            self.preview = False
            await self.sync()

        async def close(e):
            self.preview = False
            await self.sync()
            page.pop_dialog()
            page.update()

        preview_button.on_click = toggle_preview
        master = ft.Switch(value=self.preferences["enabled"], on_change=master_change,
                           active_color=p.accent)
        rows = [ft.Container(bgcolor=p.lavender, border_radius=18, padding=12,
                    content=ft.Row(controls=[ft.Column(expand=True, spacing=4, controls=[
                        title("Sons durante o foco"),
                        ft.Text(tr("Iniciar junto com o estudo"), size=11, color=p.muted)]), master]))]

        def sound_card(key, name, description, icon_name):
            track = self.preferences["tracks"][key]
            percent = ft.Text(tr(f'{track["volume"]}%'), color=p.accent, size=12)

            async def toggle(e):
                track["enabled"] = bool(e.control.value)
                await changed()

            async def slider_change(e):
                percent.value = f"{int(round(e.control.value))}%"
                percent.update()

            async def slider_end(e):
                track["volume"] = max(0, min(100, int(round(e.control.value))))
                percent.value = f'{track["volume"]}%'
                await changed()

            return ft.Container(bgcolor=p.surface, border_radius=20, padding=12,
                content=ft.Column(spacing=5, controls=[
                    ft.Row(spacing=8, controls=[
                        ft.Icon(getattr(ft.Icons, icon_name), color=p.accent, size=23),
                        ft.Column(expand=True, spacing=3, controls=[title(name, 15),
                            ft.Text(tr(description), color=p.muted, size=11)]),
                        ft.Switch(value=track["enabled"], on_change=toggle, active_color=p.accent)]),
                    ft.Row(controls=[ft.Slider(min=0, max=100, divisions=100,
                        value=track["volume"], active_color=p.accent, inactive_color=p.track,
                        expand=True, on_change=slider_change, on_change_end=slider_end), percent])]))

        for key, name, description, _, icon_name, _ in SOUNDS:
            rows.append(sound_card(key, name, description, icon_name))
        rows.extend([preview_button,
                     ft.Text(tr("A prévia termina ao fechar esta janela. Os sons de estudo "
                             "param nas pausas e descansos."), size=11, color=p.muted), message])
        dialog = ft.AlertDialog(modal=True, bgcolor=p.background,
            title=title("Lunary Sounds", 25),
            content=ft.Container(width=285, content=ft.Column(height=465,
                scroll=ft.ScrollMode.AUTO, spacing=9,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=rows)),
            actions=[ft.TextButton(tr("Fechar"), on_click=close)], on_dismiss=dismissed)
        page.show_dialog(dialog)
