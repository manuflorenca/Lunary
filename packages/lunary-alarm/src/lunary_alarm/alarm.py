from typing import Any

import flet as ft


@ft.control("LunaryAlarm")
class LunaryAlarm(ft.Service):
    """Native Android alarm engine using AlarmManager + MediaPlayer(USAGE_ALARM)."""

    async def schedule_alarm(
        self,
        *,
        alarm_id: int,
        trigger_at_ms: int,
        delay_ms: int,
        title: str,
        body: str,
        sound_res: str = "lunary_focus",
        play_sound: bool = True,
        vibrate: bool = False,
        revision: int = 0,
        timeout_ms: int = 60000,
        stop_label: str = "Parar alarme",
    ) -> dict[str, Any]:
        result = await self._invoke_method(
            "schedule_alarm",
            {
                "id": int(alarm_id),
                "trigger_at_ms": int(trigger_at_ms),
                "delay_ms": max(1000, int(delay_ms)),
                "title": str(title),
                "body": str(body),
                "sound_res": str(sound_res or ""),
                "play_sound": bool(play_sound),
                "vibrate": bool(vibrate),
                "revision": int(revision),
                "timeout_ms": max(5000, min(180000, int(timeout_ms))),
                "stop_label": str(stop_label or "Parar alarme"),
            },
        )
        return result if isinstance(result, dict) else {"scheduled": bool(result)}

    async def ring_now(
        self,
        *,
        alarm_id: int,
        title: str,
        body: str,
        sound_res: str = "lunary_focus",
        play_sound: bool = True,
        vibrate: bool = False,
        revision: int = 0,
        timeout_ms: int = 60000,
        stop_label: str = "Parar alarme",
    ) -> dict[str, Any]:
        result = await self._invoke_method(
            "ring_now",
            {
                "id": int(alarm_id),
                "title": str(title),
                "body": str(body),
                "sound_res": str(sound_res or ""),
                "play_sound": bool(play_sound),
                "vibrate": bool(vibrate),
                "revision": int(revision),
                "timeout_ms": max(5000, min(180000, int(timeout_ms))),
                "stop_label": str(stop_label or "Parar alarme"),
            },
        )
        return result if isinstance(result, dict) else {"ringing": bool(result)}

    async def cancel_alarm(self, alarm_id: int) -> bool:
        return bool(await self._invoke_method("cancel_alarm", {"id": int(alarm_id)}))

    async def stop_alarm(self) -> bool:
        return bool(await self._invoke_method("stop_alarm"))

    async def get_diagnostics(self) -> dict[str, Any]:
        result = await self._invoke_method("get_diagnostics")
        return result if isinstance(result, dict) else {}

    async def open_exact_alarm_settings(self) -> bool:
        return bool(await self._invoke_method("open_exact_alarm_settings"))

    async def open_notification_settings(self) -> bool:
        return bool(await self._invoke_method("open_notification_settings"))

    async def open_battery_settings(self) -> bool:
        return bool(await self._invoke_method("open_battery_settings"))
