"""Diagnóstico técnico local, rotacionado e sem dados pessoais (PII).

Registra exclusivamente eventos estruturados do ciclo de vida do temporizador,
recuperação de sessões e notificações para investigação de falhas em campo.
Nunca inclui nomes de usuário, nomes de matérias, tokens, chaves ou caminhos
sensíveis e nunca envia dados para servidores externos.
"""
from collections import deque
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
import threading
import time

from services.database import DATA_DIR, get_connection
from services.version import APP_VERSION

MAX_MEMORY_EVENTS = 200
MAX_LOG_BYTES = 64 * 1024
TRIM_TO_BYTES = 40 * 1024
LOG_FILENAME = "lunary_diagnostics.jsonl"

# Lista explícita de campos técnicos permitidos para impedir vazamento acidental de PII.
_ALLOWED_KEYS = frozenset({
    "action",
    "active",
    "boot_count",
    "boot_proof",
    "changed",
    "completed",
    "count",
    "duration",
    "elapsed",
    "err",
    "extra",
    "id_prefix",
    "index",
    "legacy",
    "limit",
    "mode",
    "mono_ok",
    "nid",
    "opened_focus",
    "parts",
    "phase",
    "reason",
    "recovered",
    "remaining",
    "restored",
    "rev",
    "running",
    "safe",
    "source",
    "state",
    "subject_resolved",
})

_LOCK = threading.Lock()
_RING = deque(maxlen=MAX_MEMORY_EVENTS)


def _log_path() -> Path:
    return Path(DATA_DIR) / LOG_FILENAME


def _sanitize_value(value):
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return round(value, 3)
    text = str(value).strip()
    if len(text) > 48:
        text = text[:48]
    # Remove quebras de linha ou caracteres de controle.
    return "".join(ch for ch in text if ord(ch) >= 32)


def _sanitize_fields(fields: dict) -> dict:
    clean = {}
    for key, value in fields.items():
        if key in _ALLOWED_KEYS:
            clean[key] = _sanitize_value(value)
    return clean


def _trim_if_needed(path: Path) -> None:
    try:
        if not path.is_file() or path.is_symlink():
            return
        size = path.stat().st_size
        if size <= MAX_LOG_BYTES:
            return
        raw = path.read_bytes()
        tail = raw[-TRIM_TO_BYTES:]
        newline = tail.find(b"\n")
        if newline != -1:
            tail = tail[newline + 1:]
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(tail)
        os.replace(tmp, path)
    except OSError:
        pass


def record_event(event: str, **fields) -> dict:
    """Registra um evento técnico anonimizado em memória e no arquivo local rotacionado."""
    entry = {
        "ts": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "v": APP_VERSION,
        "ev": _sanitize_value(event),
    }
    clean = _sanitize_fields(fields)
    if clean:
        entry.update(clean)
    line = json.dumps(entry, ensure_ascii=True, separators=(",", ":"))
    with _LOCK:
        _RING.append(entry)
        try:
            path = _log_path()
            if not path.is_symlink():
                path.parent.mkdir(parents=True, exist_ok=True)
                _trim_if_needed(path)
                with path.open("a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
        except OSError:
            pass
    return entry


def recent_events(limit: int = 60) -> list[dict]:
    """Lê os últimos eventos técnicos registrados (memória + disco, limitados)."""
    limit = max(1, min(MAX_MEMORY_EVENTS, int(limit)))
    with _LOCK:
        if _RING:
            return list(_RING)[-limit:]
        path = _log_path()
        try:
            if not path.is_file() or path.is_symlink():
                return []
            raw = path.read_bytes()[-MAX_LOG_BYTES:].decode("utf-8", errors="replace")
        except OSError:
            return []
    events = []
    for line in raw.splitlines()[-limit:]:
        try:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                events.append(parsed)
        except ValueError:
            continue
    return events


def clear_memory_events() -> None:
    """Limpa o buffer em memória (útil em testes isolados)."""
    with _LOCK:
        _RING.clear()


def _recovery_summary() -> list[dict]:
    """Resumo puramente técnico das linhas ativas em study_recovery (sem nome da matéria)."""
    rows_out = []
    try:
        with closing(get_connection()) as db:
            exists = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='study_recovery'"
            ).fetchone()
            if not exists:
                return []
            for row in db.execute("SELECT id, mode, duration, study_date, journal FROM study_recovery").fetchall():
                state = {}
                if row["journal"]:
                    try:
                        parsed = json.loads(row["journal"])
                        if isinstance(parsed, dict):
                            state = parsed
                    except ValueError:
                        state = {"corrupted": True}
                rows_out.append({
                    "id_prefix": str(row["id"])[:8],
                    "mode": row["mode"],
                    "duration": row["duration"],
                    "study_date": row["study_date"],
                    "running": state.get("running"),
                    "phase": state.get("phase"),
                    "limit": state.get("limit"),
                    "has_boot": state.get("boot") is not None,
                    "has_boot_id": bool(state.get("boot_id")),
                    "has_boot_count": state.get("boot_count") is not None,
                    "has_offer": "offer" in state,
                    "legacy": bool(state.get("legacy")),
                    "days_count": len(state.get("days", {})) if isinstance(state.get("days"), dict) else 0,
                })
    except (sqlite3.Error, OSError):
        return []
    return rows_out


def export_anonymized_report(limit: int = 60) -> str:
    """Gera relatório técnico anonimizado para diagnóstico sob demanda do usuário."""
    now_local = datetime.now().astimezone()
    has_boottime = hasattr(time, "CLOCK_BOOTTIME") and hasattr(time, "clock_gettime")
    boottime_ok = False
    if has_boottime:
        try:
            time.clock_gettime(time.CLOCK_BOOTTIME)
            boottime_ok = True
        except (OSError, ValueError):
            boottime_ok = False
    boot_id_readable = False
    try:
        with open("/proc/sys/kernel/random/boot_id", "r", encoding="ascii") as handle:
            boot_id_readable = bool(handle.read(64).strip())
    except OSError:
        boot_id_readable = False

    payload = {
        "format": "lunary-diagnostics-v1",
        "app_version": APP_VERSION,
        "generated_utc": now_local.astimezone(timezone.utc).replace(microsecond=0).isoformat(),
        "local_utc_offset": now_local.strftime("%z"),
        "platform": sys.platform,
        "os": platform.system(),
        "python": platform.python_version(),
        "clock_boottime_available": boottime_ok,
        "proc_boot_id_readable": boot_id_readable,
        "active_recovery_rows": _recovery_summary(),
        "recent_events": recent_events(limit=limit),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
