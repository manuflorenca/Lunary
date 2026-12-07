# LUNARY_MOBILE_V1
"""Notificações locais Android e lembrete diário opt-in."""
from datetime import datetime, timedelta
from pathlib import Path
import flet as ft
import flet_notifications as ftn
from services.database import DATA_DIR

REMINDER_ID = 7101
PHASE_ID = 7102
TEST_ID = 7103
REMINDER_FILE = Path(DATA_DIR) / 'study_reminder.txt'


class NativeAlerts:
    def __init__(self, page):
        self.page = page
        self.supported = not page.web and page.platform == ft.PagePlatform.ANDROID
        self.client = None
        if self.supported:
            self.client = ftn.Notifications()
            page.services.append(self.client)

    async def request(self):
        if not self.supported:
            return False
        return await self.client.request_permissions()

    def options(self, kind, sound=True, vibration=True):
        # Canais diferentes evitam herdar o canal silencioso da versão anterior.
        channel = ftn.NotificationChannel(
            id=f"lunary_{kind}_v2_{int(sound)}{int(vibration)}",
            name={"phase": "Pomodoro", "test": "Teste de avisos", "reminder": "Lembretes de estudo"}[kind],
            importance=ftn.AndroidImportance.HIGH,
            play_sound=bool(sound), enable_vibration=bool(vibration),
        )
        return ftn.NotificationOptions(android=ftn.AndroidOptions(
            channel=channel, silent=not (sound or vibration)))

    async def show(self, message, test=False, sound=True, vibration=True):
        if not self.supported:
            return False
        if not await self.client.are_notifications_enabled():
            return False
        await self.client.show(TEST_ID if test else PHASE_ID,
            title='Lunary 🌙', body=message,
            options=self.options('test' if test else 'phase', sound, vibration))
        return True

    def saved_time(self):
        try:
            return REMINDER_FILE.read_text(encoding='utf-8').strip()
        except OSError:
            return ''

    async def schedule_daily(self, value):
        if not self.supported:
            raise ValueError('Lembretes diários disponíveis no Android.')
        try:
            clock = datetime.strptime(value.strip(), '%H:%M').time()
        except ValueError:
            raise ValueError('Informe um horário válido, no formato HH:MM.') from None
        if not await self.request():
            raise ValueError('Permita as notificações nas configurações do Android.')
        now = datetime.now()
        when = datetime.combine(now.date(), clock)
        if when <= now:
            when += timedelta(days=1)
        # Mesmo ID: uma única programação diária; horário aproximado sem alarme exato.
        await self.client.schedule(REMINDER_ID, when=when, title='Um momento para você 🌙',
            body='A Luna está por aqui. Que tal estudar um pouquinho hoje?',
            match_components=ftn.DateTimeComponents.TIME,
            options=self.options('reminder'))
        REMINDER_FILE.write_text(clock.strftime('%H:%M'), encoding='utf-8')
        return clock.strftime('%H:%M')

    async def cancel_daily(self):
        if self.supported:
            await self.client.cancel(REMINDER_ID)
            REMINDER_FILE.unlink(missing_ok=True)

    async def test(self):
        if not self.supported:
            raise ValueError('Teste disponível no APK Android.')
        if not await self.request():
            raise ValueError('Permissão de notificações negada. Ative-a nas configurações do Android.')
        if not await self.show('A Luna está passando para dizer oi! ♡', test=True):
            raise ValueError('Notificações desativadas no Android.')
