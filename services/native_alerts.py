# LUNARY_TEMPERAMENTO_V1
# LUNARY_MOBILE_V1
"""Notificações locais Android e lembrete diário sugerido na primeira abertura."""
# LUNARY_I18N_V1
from services.i18n import tr
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
import flet as ft
import flet_notifications as ftn
try:
    from lunary_alarm import LunaryAlarm
except ImportError:  # Optional Android-only native extension (not installed on desktop dev)
    LunaryAlarm = None
from services.database import DATA_DIR
from services.luna_mood import get_context, calculate, notification_for, current_mood

REMINDER_ID = 7101  # programação recorrente antiga
HORIZON = 30
REMINDER_BASE = 7200
REMINDER_SLOTS = 32
PHASE_ID = 7102
TEST_ID = 7103
BACKGROUND_PHASE_ID = 7104  # independente dos lembretes diários e do aviso imediato
STUDY_NOTIFICATION_ID = 7105  # cronômetro nativo, silencioso
NOTIFICATION_ICON = 'ic_lunary_notification'
NOTIFICATION_ACCENT_COLOR = '#7C5C9E'
STOP_ALARM_ACTION_ID = 'lunary_stop_alarm'
PHASE_CHANNEL_VERSION = 'v4'
ALARM_TIMEOUT_MS = 60000
REMINDER_FILE = Path(DATA_DIR) / 'study_reminder.txt'
# Marca local de consentimento/tentativa, não é uma preferência transferível.
REMINDER_DEFAULT_MARKER = Path(DATA_DIR) / 'study_reminder_default_v1.txt'
DEFAULT_REMINDER_TIME = '19:00'


class NativeAlerts:
    def __init__(self, page):
        self.page = page
        self.supported = not page.web and page.platform == ft.PagePlatform.ANDROID
        self._sdk = None
        self.client = None
        self.native_alarm = None
        self._reminder_lock = asyncio.Lock()
        self._reminder_generation = 0
        self._phase_lock = asyncio.Lock()
        self._phase_revision = 0
        self._completed_revision = None
        self._armed_deadline = None
        self._native_alarm_armed = False
        self.phase_armed = False
        self.phase_sound = False
        self.refresh_session = None
        self.open_focus = None
        self.on_stop_alarm = None
        self._permission_lock = asyncio.Lock()
        self._warned = set()
        self._exact_prompted = False
        self._study_lock = asyncio.Lock()
        self._study_revision = 0
        self._study_permission_asked = False
        self._pending_open_focus = False
        self._skip_initial_cleanup = False
        self._planned = {}
        self._legacy_cancelled = False
        if self.supported:
            self.client = ftn.Notifications(
                android_default_icon=NOTIFICATION_ICON,
                on_tap=self._tap,
                on_action=self._action,
            )
            page.services.append(self.client)
            if LunaryAlarm is not None:
                try:
                    self.native_alarm = LunaryAlarm()
                    page.services.append(self.native_alarm)
                except Exception as exc:
                    self.native_alarm = None
                    self._log("native_alarm_init_error", err=type(exc).__name__)

    @staticmethod
    def _log(event, **fields):
        details = " ".join(f"{k}={v}" for k, v in fields.items())
        print(f"[LunaryAlarm] {event} {details}".strip())

    def consume_pending_open_focus(self):
        pending = getattr(self, "_pending_open_focus", False)
        self._pending_open_focus = False
        return bool(pending)

    async def sync_boot_count(self):
        """Sincroniza Settings.Global.BOOT_COUNT nativo para services.recovery (quando disponível)."""
        native_alarm = getattr(self, "native_alarm", None)
        if not self.supported or native_alarm is None:
            return None
        try:
            raw = await asyncio.wait_for(native_alarm.get_diagnostics(), timeout=1.5)
            if isinstance(raw, dict):
                bc = raw.get("boot_count")
                if isinstance(bc, int) and not isinstance(bc, bool) and bc >= 0:
                    from services.recovery import set_boot_count
                    set_boot_count(bc)
                    return bc
        except Exception:
            pass
        return None

    async def _tap(self, event):
        from services.diagnostics import record_event
        nid = getattr(event, "id", None)
        record_event("notification_tap", nid=nid)
        if nid == BACKGROUND_PHASE_ID and self._armed_deadline and (
                datetime.now().astimezone() >= self._armed_deadline):
            self._completed_revision = self._phase_revision
        if nid in (BACKGROUND_PHASE_ID, PHASE_ID) and self.on_stop_alarm:
            self.on_stop_alarm()
        if nid in (STUDY_NOTIFICATION_ID, BACKGROUND_PHASE_ID, PHASE_ID):
            opened = False
            if self.open_focus:
                try:
                    result = self.open_focus()
                    opened = True if result is None else bool(result)
                except Exception as exc:
                    self._log("open_focus_error", err=type(exc).__name__)
                    record_event("open_focus_error", err=type(exc).__name__)
                    opened = False
            self._pending_open_focus = not opened

    async def _action(self, event):
        if getattr(event, "action_id", None) == STOP_ALARM_ACTION_ID:
            self._log("stop_action", id=getattr(event, "id", None), rev=self._phase_revision)
            self._completed_revision = self._phase_revision
            await self.dismiss_active_alarm()
            if self.on_stop_alarm:
                self.on_stop_alarm()

    async def dismiss_active_alarm(self):
        if not self.supported:
            return
        native_alarm = getattr(self, "native_alarm", None)
        if native_alarm is not None:
            try:
                await native_alarm.stop_alarm()
            except Exception as exc:
                self._log("native_stop_error", err=type(exc).__name__)
        if self.client is None:
            return
        for nid in (BACKGROUND_PHASE_ID, PHASE_ID):
            try:
                await self.client.cancel(nid)
            except Exception as exc:
                self._log("dismiss_error", id=nid, err=type(exc).__name__)

    async def android_sdk(self):
        # Cache only the OS level. Permissions can change on every resume.
        if self._sdk is None:
            try:
                info = await asyncio.wait_for(self.page.get_device_info(), timeout=1)
                if isinstance(info.version.sdk, int) and info.version.sdk > 0:
                    self._sdk = info.version.sdk
            except Exception:  # Device info is optional on the Flet bridge.
                pass  # Fall back to the notification plugin's capability checks.
        return self._sdk

    async def exact_available(self, *, user_request=False):
        if not self.supported:
            return False
        sdk = await self.android_sdk()
        if sdk is not None and sdk < 31:
            return True
        if await self.client.can_schedule_exact_alarms():
            return True
        if user_request:
            granted = await self.client.request_exact_alarm_permission()
            if granted:
                return True
            native_alarm = getattr(self, "native_alarm", None)
            if native_alarm is not None:
                try:
                    await native_alarm.open_exact_alarm_settings()
                except Exception:
                    pass
        return False

    async def open_notification_settings(self):
        if not self.supported:
            return False
        native_alarm = getattr(self, "native_alarm", None)
        if native_alarm is not None:
            try:
                if await native_alarm.open_notification_settings():
                    return True
            except Exception:
                pass
        if self.client is not None:
            await self.client.open_settings()
            return True
        return False

    async def open_battery_settings(self):
        if not self.supported:
            return False
        native_alarm = getattr(self, "native_alarm", None)
        if native_alarm is not None:
            try:
                if await native_alarm.open_battery_settings():
                    return True
            except Exception:
                pass
        if self.client is not None:
            await self.client.open_settings()
            return True
        return False

    async def get_alarm_diagnostics(self):
        """Retorna estado real e auditável das permissões e configurações de alarme no Android."""
        diag = {
            "supported": bool(self.supported),
            "native_engine": False,
            "sdk_int": None,
            "manufacturer": "",
            "notifications_enabled": None,
            "exact_alarms_allowed": None,
            "alarm_channel_blocked": None,
            "alarm_channel_muted": False,
            "alarm_volume": None,
            "alarm_max_volume": None,
            "ringer_mode": None,
            "dnd_mode": None,
            "dnd_blocks_alarms": False,
            "ignoring_battery_optimizations": None,
            "power_save_mode": None,
            "issues": [],
        }
        if not self.supported:
            return diag

        native_alarm = getattr(self, "native_alarm", None)
        if native_alarm is not None:
            try:
                raw = await native_alarm.get_diagnostics()
                if isinstance(raw, dict) and raw.get("supported"):
                    diag["native_engine"] = True
                    for key in (
                        "sdk_int", "manufacturer", "notifications_enabled",
                        "exact_alarms_allowed", "alarm_channel_blocked",
                        "alarm_volume", "alarm_max_volume", "ringer_mode",
                        "dnd_mode", "dnd_blocks_alarms",
                        "ignoring_battery_optimizations", "power_save_mode",
                    ):
                        if key in raw:
                            diag[key] = raw[key]
            except Exception as exc:
                self._log("diagnostics_native_error", err=type(exc).__name__)

        if self.client is not None:
            try:
                if diag["notifications_enabled"] is None:
                    diag["notifications_enabled"] = bool(await self.client.are_notifications_enabled())
            except Exception:
                pass
            try:
                if diag["exact_alarms_allowed"] is None:
                    diag["exact_alarms_allowed"] = bool(await self.exact_available())
            except Exception:
                pass
            try:
                if diag["sdk_int"] is None:
                    diag["sdk_int"] = await self.android_sdk()
            except Exception:
                pass
            try:
                sdk = diag["sdk_int"]
                if sdk is None or sdk >= 26:
                    for ch in await self.client.get_channels():
                        if ch.id == "lunary_native_alarm_v1" and ch.importance == ftn.AndroidImportance.NONE:
                            diag["alarm_channel_blocked"] = True
                        elif ch.id.startswith("lunary_phase_"):
                            if ch.importance == ftn.AndroidImportance.NONE:
                                diag["alarm_channel_blocked"] = True
                            elif ch.id.endswith(("10", "11")) and not ch.play_sound:
                                diag["alarm_channel_muted"] = True
            except Exception:
                pass

        issues = []
        if diag["notifications_enabled"] is False:
            issues.append("Notificações desativadas nas configurações do Android.")
        if diag["exact_alarms_allowed"] is False:
            issues.append("Alarmes exatos desativados: o Android pode atrasar avisos com a tela bloqueada.")
        if diag["alarm_channel_blocked"] is True:
            issues.append("O canal de alarmes está bloqueado no Android.")
        elif diag["alarm_channel_muted"] and not diag["native_engine"]:
            issues.append("O canal de conclusão está silenciado no Android.")
        if diag["alarm_volume"] == 0:
            issues.append("O volume de alarmes do celular está zerado.")
        if diag["dnd_blocks_alarms"]:
            issues.append("O modo Não Perturbe (silêncio total) está bloqueando alarmes.")
        if diag["ignoring_battery_optimizations"] is False:
            issues.append("Otimização de bateria ativa: alguns fabricantes podem atrasar alarmes em segundo plano.")
        diag["issues"] = issues
        return diag

    async def channel_issue(self):
        if not await self.client.are_notifications_enabled():
            return "Notificações desativadas. Revise os avisos nas configurações do Lunary."
        sdk = await self.android_sdk()
        if sdk is not None and sdk < 26:
            return ""
        for channel in await self.client.get_channels():
            if channel.id in ("lunary_study_timer_v1", "lunary_native_alarm_v1") or channel.id.startswith("lunary_phase_"):
                if channel.importance == ftn.AndroidImportance.NONE:
                    return "Um canal do cronômetro está bloqueado no Android."
                if (channel.id.startswith("lunary_phase_") and channel.id.endswith(("10", "11"))
                        and not channel.play_sound and getattr(self, "native_alarm", None) is None):
                    return "O canal de conclusão está silenciado no Android."
        return ""

    async def request(self):
        if not self.supported:
            return False
        async with self._permission_lock:
            self._study_permission_asked = True
            if await self.client.are_notifications_enabled():
                return True
            sdk = await self.android_sdk()
            if sdk is not None and sdk < 33:
                return False
            return await self.client.request_permissions()

    def warn_once(self, message):
        if message not in self._warned:
            self._warned.add(message)
            try:
                self.page.show_dialog(ft.SnackBar(content=ft.Text(tr(message))))
            except Exception:
                pass  # The page may already be suspended.

    def prompt_exact_alarm_once(self):
        """Solicitação contextual e não bloqueante para permissão de alarmes exatos."""
        if self._exact_prompted:
            return
        self._exact_prompted = True
        message = tr(
            "Para avisar você no momento certo, o Lunary precisa de permissão para "
            "alarmes e lembretes. Assim, você poderá receber alertas mesmo com a tela bloqueada."
        )

        async def _open_exact(e):
            try:
                granted = await self.exact_available(user_request=True)
                self._log("exact_prompt_result", granted=granted)
                if granted and self.refresh_session:
                    self.refresh_session()
            except Exception as exc:
                self._log("exact_prompt_error", err=type(exc).__name__)

        try:
            self.page.show_dialog(
                ft.SnackBar(
                    content=ft.Text(message),
                    action=tr("Permitir"),
                    on_action=_open_exact,
                    duration=8000,
                )
            )
        except Exception:
            pass  # The page may already be suspended.

    def request_phase(self, deadline=None, message=None, sound=False, *, rest=False, vibration=False):
        # Allocate the revision before the task can be reordered by the event loop.
        if not self.supported:
            return
        self._phase_revision += 1
        return self.page.run_task(self.sync_background_phase, deadline, message, sound,
                           self._phase_revision, rest, vibration)

    def _alarm_actions(self, sound):
        if not sound:
            return None
        return [
            ftn.NotificationAction(
                id=STOP_ALARM_ACTION_ID,
                title=tr("Parar alarme"),
                foreground=False,
                cancel_notification=True,
            )
        ]

    def options(self, kind, sound=True, vibration=False):
        phase = kind in ("phase", "break")
        variant = "break" if kind == "break" else "focus"
        channel_id = (
            f"lunary_phase_{variant}_{PHASE_CHANNEL_VERSION}"
            if phase
            else f"lunary_{kind}_v2"
        )
        # Android fixes sound and audio_attributes_usage when a channel is first created.
        resource = "lunary_" + variant if phase and sound else None
        usage = (
            ftn.AndroidAudioAttributesUsage.ALARM
            if phase and sound
            else ftn.AndroidAudioAttributesUsage.NOTIFICATION
        )
        channel = ftn.NotificationChannel(
            id=f"{channel_id}_{int(sound)}{int(vibration)}",
            sound=resource,
            name=tr({"phase": "Alarme de fim do foco", "break": "Alarme de fim do descanso", "test": "Teste de avisos", "reminder": "Lembretes de estudo"}[kind]),
            importance=ftn.AndroidImportance.HIGH,
            play_sound=bool(sound),
            enable_vibration=bool(vibration),
            vibration_pattern=[0, 400, 200, 400, 200, 600] if (phase and vibration) else None,
            audio_attributes_usage=usage,
        )
        return ftn.NotificationOptions(android=ftn.AndroidOptions(
            channel=channel,
            icon=NOTIFICATION_ICON,
            color=NOTIFICATION_ACCENT_COLOR,
            silent=not (sound or vibration),
            priority=ftn.AndroidPriority.HIGH if phase else ftn.AndroidPriority.DEFAULT,
            category=ftn.AndroidCategory.ALARM if phase else ftn.AndroidCategory.REMINDER,
            visibility=ftn.AndroidVisibility.PUBLIC,
            auto_cancel=True,
            additional_flags=ftn.AndroidFlag.INSISTENT if (phase and sound) else None,
            timeout_after=ALARM_TIMEOUT_MS if (phase and sound) else None,
        ))

    async def show(self, message, test=False, sound=True, vibration=False, rest=False):
        if not self.supported:
            return False
        if not await self.client.are_notifications_enabled():
            return False
        kind = 'test' if test else 'break' if rest else 'phase'
        await self.client.show(TEST_ID if test else PHASE_ID,
            title='Lunary 🌙', body=tr(message),
            actions=self._alarm_actions(sound and not test),
            options=self.options(kind, sound, vibration))
        return True

    async def prepare_phase_channel(self, options):
        # Create the raw sound channel while the app is awake. Android retains
        # user overrides on an existing ID. Never rotate IDs to defeat mute.
        sdk = await self.android_sdk()
        if sdk is None or sdk < 26:
            return
        channel = options.android.channel
        try:
            await self.client.create_channel(channel)
            if channel.play_sound:
                channels = await self.client.get_channels()
                for actual in channels:
                    if actual.id == channel.id and (not actual.play_sound or
                            actual.importance in (ftn.AndroidImportance.NONE,
                                                  ftn.AndroidImportance.LOW,
                                                  ftn.AndroidImportance.MIN)):
                        self.warn_once("O canal de conclusão está silenciado no Android.")
                        break
        except Exception as exc:
            # The scheduling API can still create a channel on first use.
            self._log("channel_prepare_error", channel=channel.id, err=type(exc).__name__)

    async def sync_background_phase(self, deadline=None, message=None, sound=True, revision=None, rest=False, vibration=False):
        """One OS alarm per phase, never a daily reminder or a timer tick."""
        if not self.supported:
            return False
        if revision is None:
            revision = self._phase_revision + 1
            self._phase_revision = revision
        log = getattr(self, "_log", lambda *a, **k: None)
        native_alarm = getattr(self, "native_alarm", None)
        async with self._phase_lock:
            if revision != self._phase_revision:
                return False
            try:
                if deadline is None:
                    if native_alarm is not None:
                        try:
                            await native_alarm.cancel_alarm(BACKGROUND_PHASE_ID)
                        except Exception as exc:
                            log("native_cancel_error", rev=revision, err=type(exc).__name__)
                    await self.client.cancel(BACKGROUND_PHASE_ID)
                    self.phase_armed = self.phase_sound = False
                    self._native_alarm_armed = False
                    self._armed_deadline = None
                    log("cancel", rev=revision)
                    return False
                enabled = await self.client.are_notifications_enabled()
                if not enabled and not getattr(self, "_study_permission_asked", True):
                    enabled = await self.request()
                if not enabled:
                    if native_alarm is not None:
                        try:
                            await native_alarm.cancel_alarm(BACKGROUND_PHASE_ID)
                        except Exception:
                            pass
                    await self.client.cancel(BACKGROUND_PHASE_ID)
                    self.phase_armed = self.phase_sound = False
                    self._native_alarm_armed = False
                    self._armed_deadline = None
                    log("blocked_no_notif_perm", rev=revision)
                    return False
                # Keep the old alarm while changing sound for the same deadline.
                # A new phase must clear the previous alarm even if scheduling fails.
                if (not self.phase_armed or getattr(self, "_armed_deadline", None) is None or
                        abs((deadline - self._armed_deadline).total_seconds()) > 0.5):
                    if native_alarm is not None:
                        try:
                            await native_alarm.cancel_alarm(BACKGROUND_PHASE_ID)
                        except Exception:
                            pass
                    await self.client.cancel(BACKGROUND_PHASE_ID)
                    self.phase_armed = self.phase_sound = False
                    self._native_alarm_armed = False
                now = datetime.now().astimezone()
                if deadline <= now:
                    log("skip_past_deadline", rev=revision)
                    return False

                # Preferred path on Android: native AlarmManager + MediaPlayer(USAGE_ALARM)
                # avoids NotificationManagerService silent-mode overrides on Android 15+/OEMs.
                if native_alarm is not None and (sound or vibration):
                    sound_res = ("lunary_break" if rest else "lunary_focus") if sound else ""
                    delay_ms = max(1000, round((deadline - now).total_seconds() * 1000))
                    trigger_at_ms = int(deadline.timestamp() * 1000)
                    try:
                        res = await native_alarm.schedule_alarm(
                            alarm_id=BACKGROUND_PHASE_ID,
                            trigger_at_ms=trigger_at_ms,
                            delay_ms=delay_ms,
                            title='Lunary 🌙',
                            body=tr(message),
                            sound_res=sound_res,
                            play_sound=bool(sound),
                            vibrate=bool(vibration),
                            revision=revision,
                            timeout_ms=ALARM_TIMEOUT_MS,
                            stop_label=tr("Parar alarme"),
                        )
                        if revision != self._phase_revision:
                            await native_alarm.cancel_alarm(BACKGROUND_PHASE_ID)
                            return False
                        if isinstance(res, dict) and res.get("scheduled"):
                            # Ensure flet_notifications never fires a duplicate alarm for the same phase.
                            try:
                                await self.client.cancel(BACKGROUND_PHASE_ID)
                            except Exception:
                                pass
                            self._armed_deadline = deadline
                            self.phase_armed, self.phase_sound = True, bool(sound)
                            self._native_alarm_armed = True
                            log("scheduled_native", rev=revision, mode=res.get("mode"),
                                exact=res.get("exact_allowed"), sound=bool(sound),
                                vibration=bool(vibration), deadline=deadline.isoformat())
                            if not res.get("exact_allowed", True):
                                prompter = getattr(self, "prompt_exact_alarm_once", None)
                                if prompter is not None:
                                    prompter()
                            return True
                    except Exception as exc:
                        log("native_schedule_fallback", rev=revision, err=type(exc).__name__)
                elif native_alarm is not None:
                    try:
                        await native_alarm.cancel_alarm(BACKGROUND_PHASE_ID)
                    except Exception:
                        pass
                    self._native_alarm_armed = False

                kind = 'break' if rest else 'phase'
                opts = self.options(kind, sound, vibration)
                action_builder = getattr(self, "_alarm_actions", None)
                kwargs = dict(
                    when=deadline,
                    title='Lunary 🌙',
                    body=tr(message),
                    payload=f"phase:{revision}",
                    actions=action_builder(sound) if action_builder else None,
                    options=opts,
                )
                await self.prepare_phase_channel(opts)
                exact = await self.exact_available()
                if revision != self._phase_revision:
                    return False
                if deadline <= datetime.now().astimezone():
                    return False
                channel_id = getattr(getattr(getattr(opts, "android", None), "channel", None), "id", "default")
                if exact:
                    modes = (
                        (ftn.AndroidScheduleMode.ALARM_CLOCK, ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE)
                        if sound and hasattr(ftn.AndroidScheduleMode, "ALARM_CLOCK")
                        else (ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE,)
                    )
                    for mode in modes:
                        try:
                            if revision != self._phase_revision or deadline <= datetime.now().astimezone():
                                return False
                            await self.client.schedule(BACKGROUND_PHASE_ID, schedule_mode=mode, **kwargs)
                            self._armed_deadline = deadline
                            self.phase_armed, self.phase_sound = True, sound
                            self._native_alarm_armed = False
                            log("scheduled", rev=revision, mode=getattr(mode, "value", mode),
                                sound=bool(sound), vibration=bool(vibration),
                                channel=channel_id, deadline=deadline.isoformat())
                            return True
                        except Exception as exc:
                            log("exact_schedule_error", rev=revision, mode=getattr(mode, "value", mode),
                                err=type(exc).__name__)
                            print('Alarme exato indisponível:', exc)
                # Same ID replaces a possibly partially scheduled exact request.
                if deadline <= datetime.now().astimezone():
                    return False
                if revision != self._phase_revision:
                    return False
                await self.client.schedule(BACKGROUND_PHASE_ID,
                    schedule_mode=ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE, **kwargs)
                self._armed_deadline = deadline
                self.phase_armed, self.phase_sound = True, sound
                self._native_alarm_armed = False
                log("scheduled_inexact", rev=revision, sound=bool(sound),
                    channel=channel_id, deadline=deadline.isoformat())
                prompter = getattr(self, "prompt_exact_alarm_once", None)
                if prompter is not None:
                    prompter()
                else:
                    self.warn_once("O Android pode atrasar avisos. Confira Alarmes e lembretes nas configurações do Lunary.")
                return True
            except Exception as exc:
                self.warn_once("Não foi possível atualizar o aviso. Confira as notificações do Android.")
                log("schedule_failed", rev=revision, err=type(exc).__name__)
                print("Aviso de fase indisponível:", type(exc).__name__)
                return False

    async def has_phase_alarm(self):
        async with self._phase_lock:
            return self.phase_armed

    @property
    def phase_revision(self):
        return self._phase_revision

    async def complete_phase(self, revision, message, rest, sound, vibration):
        """Reconcile one deadline with Android, serialized with pause and scheduling.

        True means the native path owns this event, never proof of audible sound.
        False permits local playback when notifications are unavailable.
        """
        async with self._phase_lock:
            if revision != self._phase_revision or revision == self._completed_revision:
                return True
            if not await self.client.are_notifications_enabled():
                self._log("complete_no_notif_perm", rev=revision)
                return False
            expected_payload = f"phase:{revision}"
            native_alarm = getattr(self, "native_alarm", None)
            native_armed = getattr(self, "_native_alarm_armed", False)

            if native_alarm is not None and (native_armed or sound or vibration):
                if self.phase_armed:
                    await asyncio.sleep(0.35)
                if revision != self._phase_revision or self._completed_revision == revision:
                    return True
                try:
                    diag = await native_alarm.get_diagnostics()
                    if isinstance(diag, dict) and diag.get("supported"):
                        if diag.get("last_triggered_revision") == revision or diag.get("active_alarm_ringing"):
                            self._completed_revision = revision
                            self._log("complete_native_already_fired", rev=revision)
                            return True
                        if (native_armed and self._armed_deadline and
                                (datetime.now().astimezone() - self._armed_deadline).total_seconds() > 5):
                            # Late resume after a dismissed native alarm: never replay.
                            self._completed_revision = revision
                            self._log("complete_native_dismissed_late_resume", rev=revision)
                            return True
                        sound_res = ("lunary_break" if rest else "lunary_focus") if sound else ""
                        res = await native_alarm.ring_now(
                            alarm_id=BACKGROUND_PHASE_ID,
                            title="Lunary 🌙",
                            body=tr(message),
                            sound_res=sound_res,
                            play_sound=bool(sound),
                            vibrate=bool(vibration),
                            revision=revision,
                            timeout_ms=ALARM_TIMEOUT_MS,
                            stop_label=tr("Parar alarme"),
                        )
                        if isinstance(res, dict) and res.get("supported", True):
                            try:
                                await self.client.cancel(BACKGROUND_PHASE_ID)
                            except Exception:
                                pass
                            self._completed_revision = revision
                            self._log("complete_native_ring", rev=revision, sound=bool(sound),
                                      vibrate=bool(vibration), ringing=res.get("ringing"))
                            return True
                except Exception as exc:
                    self._log("complete_native_fallback", rev=revision, err=type(exc).__name__)

            if self.phase_armed:
                # Allow a receiver firing at the same instant to finish posting.
                await asyncio.sleep(0.35)
                pending = await self.client.get_pending()
                active = await self.client.get_active()
                already_posted = any(
                    item.id == BACKGROUND_PHASE_ID
                    and getattr(item, "payload", None) in (None, expected_payload)
                    for item in active
                )
                if self._completed_revision == revision or already_posted:
                    self._completed_revision = revision
                    self._log("complete_already_active", rev=revision)
                    return True  # Includes muted channels. Never bypass them with media.
                if revision != self._phase_revision:
                    return True
                if any(item.id == BACKGROUND_PHASE_ID for item in pending):
                    # An inexact alarm can still be pending well past its deadline.
                    await self.client.cancel(BACKGROUND_PHASE_ID)
                elif self._armed_deadline and (
                        datetime.now().astimezone() - self._armed_deadline
                        ).total_seconds() > 5:
                    self._completed_revision = revision
                    self._log("complete_dismissed_late_resume", rev=revision)
                    return True  # A dismissed notification must not replay on late resume.
            if revision != self._phase_revision:
                return True
            self._completed_revision = revision
            options = self.options("break" if rest else "phase", sound, vibration)
            # Cancel any stale phase notification before posting so Android always
            # triggers a fresh audible alert instead of silently updating an old one.
            try:
                await self.client.cancel(BACKGROUND_PHASE_ID)
            except Exception:
                pass
            await self.client.show(
                BACKGROUND_PHASE_ID,
                title="Lunary 🌙",
                body=tr(message),
                payload=expected_payload,
                actions=self._alarm_actions(sound),
                options=options,
            )
            self._log("complete_posted", rev=revision, sound=bool(sound),
                      channel=options.android.channel.id)
            return True

    def request_study_notification(self, *, running, mode="", subject="", resting=False,
                                   elapsed=0, remaining=None, paused=False):
        """Only transitions and permission changes. Android updates the clock itself."""
        if not self.supported:
            return
        self._study_revision += 1
        now = datetime.now().astimezone()
        state = None
        if running or paused:
            countdown = mode != "Contínuo" and remaining is not None
            deadline = now + timedelta(seconds=max(0, remaining)) if remaining is not None else None
            timestamp = deadline if countdown else now - timedelta(seconds=max(0, elapsed))
            frozen = None
            if paused:
                from math import ceil
                frozen = ceil(remaining) if countdown else int(elapsed)
            state = (mode, subject, resting, countdown, timestamp, deadline, frozen)
        self.page.run_task(self._sync_study_notification, self._study_revision, state)

    async def _sync_study_notification(self, revision, state):
        if not self.supported:
            return False
        async with self._study_lock:
            if revision != self._study_revision:
                return False
            try:
                if state is None:
                    await self.client.cancel(STUDY_NOTIFICATION_ID)
                    return True
                enabled = await self.client.are_notifications_enabled()
                if not enabled and not self._study_permission_asked:
                    self._study_permission_asked = True
                    enabled = await self.request()
                    if enabled and revision == self._study_revision and self.refresh_session:
                        self.refresh_session()
                if not enabled:
                    self.warn_once("Notificações desativadas. Revise os avisos nas configurações do Lunary.")
                if revision != self._study_revision:
                    return False
                if not enabled:
                    return False
                mode, subject, resting, countdown, timestamp, deadline, frozen = state
                remaining = ((deadline - datetime.now().astimezone()).total_seconds()
                             if deadline and frozen is None else None)
                if remaining is not None and remaining <= 0:
                    await self.client.cancel(STUDY_NOTIFICATION_ID)
                    return False
                channel = ftn.NotificationChannel(
                    id="lunary_study_timer_v1", name=tr("Cronômetro de estudo"),
                    importance=ftn.AndroidImportance.LOW, play_sound=False, enable_vibration=False,
                )
                extra_opts = {"icon": "ic_lunary_notification", "color": "#7C5C9E"}
                if hasattr(ftn, "AndroidCategory"):
                    extra_opts["category"] = ftn.AndroidCategory.STOPWATCH
                if hasattr(ftn, "AndroidVisibility"):
                    extra_opts["visibility"] = ftn.AndroidVisibility.PUBLIC
                options = ftn.NotificationOptions(android=ftn.AndroidOptions(
                    channel=channel, silent=True, ongoing=True, auto_cancel=False,
                    only_alert_once=True, show_timestamp=frozen is None,
                    timestamp=timestamp if frozen is None else None,
                    uses_chronometer=frozen is None, chronometer_count_down=countdown and frozen is None,
                    # Flet 1.1.4 validates DurationValue as milliseconds or ft.Duration.
                    timeout_after=max(1, round(remaining * 1000)) if remaining is not None else None,
                    **extra_opts,
                ))
                title = tr("Descanso em andamento" if resting else "Estudo em andamento")
                body = " · ".join(filter(None, (tr(mode), subject)))
                if frozen is not None:
                    from services.timer import StudyTimer
                    title = tr("Pausado") + " · " + StudyTimer.format_time(frozen)
                await self.client.show(STUDY_NOTIFICATION_ID, title=title, body=body, options=options)
                # If the session was paused/finished while the bridge was posting,
                # the newer request will execute next under this same lock.
                return True
            except Exception as exc:
                print("Lunary (cronômetro na notificação):", exc)
                return False

    def saved_time(self):
        import os, stat
        try:
            st = os.lstat(REMINDER_FILE)
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_size > 64 * 1024:
                return ''
            with REMINDER_FILE.open('rb') as handle:
                raw = handle.read(64 * 1024 + 1)
            if len(raw) > 64 * 1024:
                return ''
            value = raw.decode('utf-8').strip()
            self._clock(value)
            return value
        except (OSError, UnicodeError, ValueError):
            return ''

    @staticmethod
    def _clock(value):
        if not isinstance(value, str):
            raise ValueError('Informe um horário válido (HH:MM).')
        value = value.strip()
        if len(value) == 4 and value.isascii() and value.isdecimal():
            value = value[:2] + ':' + value[2:]
        try:
            return datetime.strptime(value, '%H:%M').time()
        except ValueError:
            raise ValueError('Informe um horário válido (HH:MM).') from None

    @staticmethod
    def _daily_goal_reached(target_day):
        """Consulta dados reais do SQLite para saber se a meta diária do dia foi atingida (100%)."""
        try:
            from services.database import get_daily_totals
            from services.settings import get_settings
            goal_minutes = get_settings().get("daily_goal_minutes")
            if not isinstance(goal_minutes, (int, float)) or goal_minutes <= 0:
                return False
            studied_seconds = get_daily_totals(target_day, target_day).get(target_day.isoformat(), 0) or 0
            return studied_seconds >= int(goal_minutes) * 60
        except Exception:
            return False

    def _plan(self, clock, now):
        ctx = get_context()
        first = datetime.combine(now.date(), clock, tzinfo=now.tzinfo)
        if first <= now or self._daily_goal_reached(now.date()):
            first += timedelta(days=1)
        plan = {}
        for offset in range(HORIZON):
            when = first + timedelta(days=offset)
            day = when.date()
            ident = REMINDER_BASE + day.toordinal() % REMINDER_SLOTS
            title, body = notification_for(calculate(ctx, day), day)
            plan[ident] = (when, title, body)
        return plan

    async def _apply_plan(self, clock, replace=False):
        now = datetime.now()
        plan = self._plan(clock, now)
        # IDs estáveis por data. Nunca toca nos alarmes do Pomodoro/Contínuo (7102/7104/7105).
        # Um agendamento individual permite mensagens diferentes com o app fechado.
        if replace:
            # Ao mudar o horário, remove os agendamentos anteriores que não
            # correspondem a nenhuma data do novo plano.
            for ident in range(REMINDER_BASE, REMINDER_BASE + REMINDER_SLOTS):
                if ident not in plan:
                    await self.client.cancel(ident)
        else:
            # Cancela efetivamente o lembrete de hoje (ou qualquer slot removido)
            # assim que a meta diária é atingida ou o dia vira.
            today_ident = REMINDER_BASE + now.date().toordinal() % REMINDER_SLOTS
            stale = {ident for ident in self._planned if ident not in plan}
            if today_ident not in plan:
                stale.add(today_ident)
            for ident in stale:
                await self.client.cancel(ident)
        touched = []
        try:
            for ident, (when, title, body) in plan.items():
                if self._planned.get(ident) == (when, title, body):
                    continue
                await self.client.schedule(ident, when=when, title=title, body=body,
                                           options=self.options('reminder'))
                touched.append(ident)
            if not self._legacy_cancelled:
                await self.client.cancel(REMINDER_ID)
                self._legacy_cancelled = True
        except Exception:
            # Se a migração falhar, evita duplicar o lembrete diário antigo.
            # Em atualizações posteriores, a próxima tentativa repara o plano.
            if not self._legacy_cancelled and not self._planned:
                for ident in touched:
                    try:
                        await self.client.cancel(ident)
                    except Exception as exc:
                        print('Lembrete (reverter):', exc)
            self._planned = {}
            raise
        self._planned = plan

    async def schedule_daily(self, value):
        if not self.supported:
            raise ValueError('Lembretes diários disponíveis no Android.')
        clock = self._clock(value)
        self._reminder_generation += 1
        if not await self.request():
            raise ValueError('Permita as notificações nas configurações do Android.')
        async with self._reminder_lock:
            await self._apply_plan(clock, replace=True)
            import os
            from pathlib import Path as _Path
            from tempfile import NamedTemporaryFile
            REMINDER_FILE.parent.mkdir(parents=True, exist_ok=True)
            temp = None
            try:
                with NamedTemporaryFile(mode='w', encoding='utf-8', dir=REMINDER_FILE.parent,
                                        prefix='.reminder-', delete=False) as handle:
                    temp = _Path(handle.name)
                    handle.write(clock.strftime('%H:%M'))
                os.replace(temp, REMINDER_FILE)
            finally:
                if temp is not None:
                    temp.unlink(missing_ok=True)
            REMINDER_DEFAULT_MARKER.touch(exist_ok=True)
        return clock.strftime('%H:%M')

    async def ensure_default_reminder(self):
        """Uma tentativa por perfil/dispositivo, após o onboarding.

        Nunca substituir um horário existente ou reativar após cancelamento.
        A autorização do sistema continua sendo escolha do usuário.
        """
        if not self.supported or REMINDER_DEFAULT_MARKER.exists():
            return False
        try:
            from services.backup import REMINDER_SYNC
            # O backup pode conter um lembrete explicitamente desativado.
            REMINDER_DEFAULT_MARKER.parent.mkdir(parents=True, exist_ok=True)
            REMINDER_DEFAULT_MARKER.touch(exist_ok=True)
            if REMINDER_SYNC.exists() or self.saved_time():
                return False
            generation = self._reminder_generation
            if not await self.client.are_notifications_enabled():
                if not await self.request():
                    return False
            async with self._reminder_lock:
                if generation != self._reminder_generation or REMINDER_SYNC.exists() or self.saved_time():
                    return False
                await self._apply_plan(self._clock(DEFAULT_REMINDER_TIME), replace=True)
                import os
                from pathlib import Path as _Path
                from tempfile import NamedTemporaryFile
                REMINDER_FILE.parent.mkdir(parents=True, exist_ok=True)
                temp = None
                try:
                    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=REMINDER_FILE.parent,
                                            prefix='.reminder-', delete=False) as handle:
                        temp = _Path(handle.name)
                        handle.write(DEFAULT_REMINDER_TIME)
                    os.replace(temp, REMINDER_FILE)
                finally:
                    if temp is not None:
                        temp.unlink(missing_ok=True)
            return True
        except Exception as exc:
            print('Lembrete padrão:', exc)
            return False

    async def refresh_daily(self):
        if not self.supported:
            return
        async with self._reminder_lock:
            value = self.saved_time()
            if not value or not await self.client.are_notifications_enabled():
                return
            await self._apply_plan(self._clock(value))

    def request_refresh_daily(self):
        """Reavalia os lembretes diários de estudo em segundo plano sem bloquear a UI."""
        if not self.supported:
            return
        try:
            self.page.run_task(self.refresh_daily)
        except Exception as exc:
            self._log("refresh_daily_dispatch_error", err=type(exc).__name__)

    async def sync_restored_reminder(self):
        # Do not import platform permission state or notification identifiers.
        from services.backup import REMINDER_SYNC
        if self.supported:
            async with self._reminder_lock:
                if not REMINDER_SYNC.exists():
                    return
                REMINDER_DEFAULT_MARKER.touch(exist_ok=True)
                self._reminder_generation += 1
                await self.client.cancel(REMINDER_ID)
                for ident in range(REMINDER_BASE, REMINDER_BASE + REMINDER_SLOTS):
                    await self.client.cancel(ident)
                self._planned = {}
                self._legacy_cancelled = True
                value = self.saved_time()
                if value and await self.client.are_notifications_enabled():
                    await self._apply_plan(self._clock(value), replace=True)
                REMINDER_SYNC.unlink(missing_ok=True)
        else:
            REMINDER_SYNC.unlink(missing_ok=True)

    async def watch_reminders(self):
        # Sem serviço Python em segundo plano: o Android entrega os próximos
        # 30 dias previstos. A abertura do app repõe a janela e recalcula textos.
        if not self.supported:
            await self.sync_restored_reminder()
            return
        # Remove alarmes/notificações órfãs apenas quando não há sessão ativa sendo retomada.
        if not getattr(self, "_skip_initial_cleanup", False):
            if self._phase_revision == 0:
                await self.sync_background_phase(revision=0)
            if self._study_revision == 0:
                await self._sync_study_notification(0, None)
        while True:
            try:
                await self.sync_restored_reminder()
                await self.refresh_daily()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                print('Lembrete (atualizar humor):', exc)
            await asyncio.sleep(30)

    async def cancel_daily(self):
        if self.supported:
            self._reminder_generation += 1
            async with self._reminder_lock:
                # Desativa a renovação antes de cancelar os IDs desta função.
                REMINDER_DEFAULT_MARKER.touch(exist_ok=True)
                REMINDER_FILE.unlink(missing_ok=True)
                self._planned = {}
                await self.client.cancel(REMINDER_ID)
                for ident in range(REMINDER_BASE, REMINDER_BASE + REMINDER_SLOTS):
                    await self.client.cancel(ident)
                self._legacy_cancelled = True

    async def test(self):
        if not self.supported:
            raise ValueError('Teste disponível no APK Android.')
        if not await self.request():
            raise ValueError('Permissão de notificações negada. Ative-a nas configurações do Android.')
        title, body = notification_for(current_mood(include_live=False), datetime.now().date())
        if not await self.show(title + ' — ' + body, test=True):
            raise ValueError('Notificações desativadas no Android.')
