"""Study journal. Timer deltas are authoritative; wall time is only a proposal."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import math
import time
import uuid

from services.database import get_connection
from services.diagnostics import record_event

CHECKPOINT_SECONDS = 5
_native_boot_count = None


def init_recovery():
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('''CREATE TABLE IF NOT EXISTS study_recovery (
            id TEXT PRIMARY KEY, subject_id TEXT NOT NULL, subject TEXT NOT NULL,
            mode TEXT NOT NULL, duration INTEGER NOT NULL CHECK(duration >= 0),
            study_date TEXT NOT NULL, ended_at TEXT NOT NULL
        )''')
        if 'journal' not in {r[1] for r in db.execute('PRAGMA table_info(study_recovery)')}:
            db.execute('ALTER TABLE study_recovery ADD COLUMN journal TEXT')
            # Legacy rows have no pause flag or trustworthy phase limit.
            for row in db.execute('SELECT * FROM study_recovery').fetchall():
                days = {row['study_date']: [row['duration'], row['ended_at']]} if row['duration'] else {}
                state = dict(days=days, running=True, number=None, limit=None,
                             cursor=row['ended_at'], offer=0, clock_changed=False, legacy=True)
                db.execute('UPDATE study_recovery SET journal=? WHERE id=?',
                           (json.dumps(state), row['id']))


def _stamp():
    now = datetime.now().astimezone()
    return now.date().isoformat(), now.astimezone(timezone.utc).isoformat()


def _valid_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _boot():
    try:
        value = time.clock_gettime(time.CLOCK_BOOTTIME)
        return value if _valid_number(value) else None
    except (AttributeError, ValueError, OSError):
        return None


def _boot_id():
    """Identificador único da inicialização atual do sistema operacional (Linux/Android)."""
    try:
        with open('/proc/sys/kernel/random/boot_id', 'r', encoding='ascii') as handle:
            value = handle.read(64).strip()
            return value or None
    except OSError:
        return None


def set_boot_count(value):
    """Registra o Settings.Global.BOOT_COUNT nativo do Android (quando disponível)."""
    global _native_boot_count
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        _native_boot_count = value
    elif value is None:
        _native_boot_count = None


def _boot_count():
    return _native_boot_count


def _local(stamp):
    return datetime.fromisoformat(stamp).astimezone().replace(microsecond=0).isoformat()


def start_checkpoint(subject_id, subject, mode, *, phase=None, limit=None, number=None, pomodoro=None):
    if mode not in ('Livre', 'Contínuo', 'Pomodoro'):
        raise ValueError('Modo inválido')
    key = str(uuid.uuid4())
    day, stamp = _stamp()
    # Old callers without a phase have no evidence of a running timer.
    journal = None
    if phase is not None:
        if (phase != ('free' if mode == 'Livre' else 'focus') or
                (mode != 'Livre' and (type(limit) is not int or limit <= 0))):
            raise ValueError('Etapa inválida')
        payload = dict(
            phase=phase,
            number=number,
            limit=limit,
            started=stamp,
            cursor=_local(stamp),
            boot=_boot(),
            boot_id=_boot_id(),
            boot_count=_boot_count(),
            running=True,
            days={},
        )
        if isinstance(pomodoro, dict):
            payload['pomodoro'] = dict(pomodoro)
        journal = json.dumps(payload)
    with closing(get_connection()) as db, db:
        db.execute('''INSERT INTO study_recovery
            (id,subject_id,subject,mode,duration,study_date,ended_at,journal)
            VALUES (?, ?, ?, ?, 0, ?, ?, ?)''', (key, subject_id, subject, mode, day, stamp, journal))
    record_event(
        'session_start',
        id_prefix=key[:8],
        mode=mode,
        phase=phase,
        limit=limit,
        boot_count=_boot_count(),
    )
    return key


MAX_ALLOCATE_SECONDS = 366 * 86400  # Up to 1 leap year per uninterrupted checkpoint


def _allocate(state, delta):
    # Pin the UTC offset for each uninterrupted run. Neither a clock correction
    # nor a timezone change can increase the measured number of seconds.
    if type(delta) is not int or delta < 0 or delta > MAX_ALLOCATE_SECONDS:
        raise ValueError('Intervalo de recuperação inválido')
    if delta == 0:
        return
    cursor = datetime.fromisoformat(state['cursor']).replace(microsecond=0)
    if cursor.tzinfo is None:
        cursor = cursor.replace(tzinfo=datetime.now().astimezone().tzinfo)
    while delta > 0:
        try:
            midnight = (cursor + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        except OverflowError:
            raise ValueError('Data de recuperação fora do limite') from None
        amount = min(delta, int((midnight - cursor).total_seconds()))
        if amount <= 0:
            raise ValueError('Intervalo de recuperação inválido')
        day = cursor.date().isoformat()
        cursor += timedelta(seconds=amount)
        bucket = state['days'].setdefault(day, [0, None])
        bucket[0] += amount
        end = cursor - timedelta(microseconds=1) if cursor == midnight else cursor
        bucket[1] = end.astimezone(timezone.utc).isoformat()
        delta -= amount
    state['cursor'] = cursor.isoformat()


def _parse_journal(raw):
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _update(db, key, seconds, running=None):
    row = db.execute('SELECT * FROM study_recovery WHERE id=?', (key,)).fetchone()
    if not row or seconds < 0:
        raise ValueError('Registro de recuperação inválido')
    day, stamp = _stamp()
    journal = row['journal']
    if journal:
        state = _parse_journal(journal)
        if state is None or not isinstance(state.get('days'), dict) or not isinstance(state.get('cursor'), str):
            raise ValueError('Registro de recuperação corrompido')
        if 'offer' in state:
            raise ValueError('Revisão pendente')
        limit = state.get('limit')
        if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0:
            seconds = min(seconds, limit)
        if seconds < row['duration']:
            return
        _allocate(state, seconds - row['duration'])
        if running is True:
            state['cursor'] = _local(stamp)
        if running is not None:
            state['running'] = running
        state['boot'] = _boot()
        state['boot_id'] = _boot_id()
        boot_count = _boot_count()
        if boot_count is not None:
            state['boot_count'] = boot_count
        journal = json.dumps(state)
    elif seconds <= row['duration']:
        return
    db.execute('''UPDATE study_recovery SET duration=?,study_date=?,ended_at=?,journal=?
                  WHERE id=?''', (seconds, day, stamp, journal, key))


def checkpoint(key, seconds, *, running=None):
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        _update(db, key, int(seconds), running)


def daily_parts(row):
    """Same identifiers and dates in snapshots, final history and retries."""
    if not row['duration']:
        return []
    if 'journal' not in row.keys() or not row['journal']:
        return [(row['id'], row['study_date'], row['duration'], row['ended_at'])]
    state = _parse_journal(row['journal'])
    if state is None or not isinstance(state.get('days'), dict):
        raise ValueError('Diário de recuperação corrompido')
    days = state['days']
    try:
        total = sum(value[0] for value in days.values())
    except (TypeError, IndexError):
        raise ValueError('Diário de recuperação corrompido') from None
    if total != row['duration']:
        raise ValueError('Total diário inconsistente')
    return [(row['id'] if i == 0 else str(uuid.uuid5(uuid.UUID(row['id']), day)),
             day, seconds, end) for i, (day, (seconds, end)) in enumerate(days.items())]


def _commit(db, row, completed):
    parts = daily_parts(row)
    subject = db.execute('SELECT name FROM subjects WHERE id=?', (row['subject_id'],)).fetchone()
    for i, (key, day, seconds, end) in enumerate(parts):
        db.execute('''INSERT INTO study_sessions
            (id, subject, duration, mode, completed, study_date, created_at, updated_at, ended_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING''',
            (key, subject[0] if subject else row['subject'], seconds, row['mode'],
             int(completed and i == len(parts)-1), day, end, end, end))
    db.execute('DELETE FROM study_recovery WHERE id=?', (row['id'],))


def finish_checkpoint(key, seconds, completed=False):
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM study_sessions WHERE id=?', (key,)).fetchone():
            return True
        _update(db, key, int(seconds), False)
        row = db.execute('SELECT * FROM study_recovery WHERE id=?', (key,)).fetchone()
        _commit(db, row, completed)
        saved = row['duration'] > 0
    record_event(
        'session_finish',
        id_prefix=str(key)[:8],
        mode=row['mode'],
        duration=row['duration'],
        completed=bool(completed),
    )
    return saved


def _monotonic_elapsed(row, state):
    """Calcula segundos transcorridos desde o último checkpoint e valida confiabilidade monotônica.

    Retorna (extra, inconsistent, monotonic_verified):
    - monotonic_verified=True somente quando CLOCK_BOOTTIME está presente antes e agora,
      não houve reinicialização detectada (boot_id / boot_count / recuo monotônico) e,
      em caso de divergência com o relógio civil, há prova de mesma inicialização do SO.
    """
    wall = (datetime.fromisoformat(_stamp()[1]) - datetime.fromisoformat(row['ended_at'])).total_seconds()
    boot = _boot()
    saved_boot = state.get('boot')
    cur_boot_id = _boot_id()
    saved_boot_id = state.get('boot_id')
    cur_boot_count = _boot_count()
    saved_boot_count = state.get('boot_count')
    if not (isinstance(saved_boot_count, int) and not isinstance(saved_boot_count, bool) and saved_boot_count >= 0):
        saved_boot_count = None

    boot_id_match = (
        saved_boot_id is not None
        and cur_boot_id is not None
        and saved_boot_id == cur_boot_id
    )
    boot_id_changed = (
        saved_boot_id is not None
        and cur_boot_id is not None
        and saved_boot_id != cur_boot_id
    )
    boot_count_match = (
        saved_boot_count is not None
        and cur_boot_count is not None
        and saved_boot_count == cur_boot_count
    )
    boot_count_changed = (
        saved_boot_count is not None
        and cur_boot_count is not None
        and saved_boot_count != cur_boot_count
    )

    if boot_id_changed or boot_count_changed:
        return 0, True, False

    same_boot_proven = boot_id_match or boot_count_match
    limit = state.get('limit')
    has_limit = isinstance(limit, int) and not isinstance(limit, bool) and limit > 0

    if _valid_number(boot) and _valid_number(saved_boot):
        mono_delta = boot - saved_boot
        if mono_delta < -1:
            # CLOCK_BOOTTIME recuou -> aparelho reiniciou.
            return 0, True, False
        wall_mismatch = wall < -5 or abs(mono_delta - wall) > 5
        extra = min(max(0, int(mono_delta)), MAX_ALLOCATE_SECONDS)
        if has_limit:
            extra = min(extra, max(0, limit - row['duration']))
        if wall_mismatch:
            if same_boot_proven:
                # Mesmo com alteração do relógio civil ou fuso horário, o SO provou
                # que não houve reinicialização (boot_id ou BOOT_COUNT coincidem).
                return extra, True, True
            # Sem prova de mesma inicialização (ex.: SELinux bloqueou /proc/.../boot_id
            # e BOOT_COUNT indisponível), não podemos diferenciar reboot de troca de relógio.
            return 0, True, False
        return extra, False, True

    # Sem CLOCK_BOOTTIME (ex.: Windows): depende do relógio civil; nunca marca como verificado monotônico.
    inconsistent = wall < 0
    extra = 0 if inconsistent else min(int(wall), MAX_ALLOCATE_SECONDS)
    if has_limit:
        extra = min(extra, max(0, limit - row['duration']))
    return extra, inconsistent, False


def _offer(row, state):
    extra, inconsistent, _ = _monotonic_elapsed(row, state)
    if inconsistent:
        return 0, True
    return extra, False


def recover_interrupted(reviews=None, *, auto_resume=None):
    """Recupera sessões persistidas após reinício do processo.

    Quando `auto_resume` (uma lista) é fornecido, sessões em andamento com referência
    monotônica confiável (`CLOCK_BOOTTIME`, sem reinicialização e sem corrupção) são
    reconstruídas automaticamente:
    - Contínuo / Pomodoro que já atingiram o limite: finalizadas automaticamente no limite exato.
    - Livre ou etapas ainda dentro do limite: avançadas em `study_recovery` e retornadas em
      `auto_resume` para retomada contínua sem exibir janela de confirmação manual.

    Em casos excepcionais (reinicialização, corrupção, estado legado ou ausência de relógio
    monotônico verificável), a proposta fica congelada em `reviews` para confirmação manual.
    """
    pending = []
    resumed = []
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        recovered = 0
        for row in db.execute('SELECT * FROM study_recovery').fetchall():
            state = _parse_journal(row['journal']) if row['journal'] else {}
            if row['journal'] and state is None:
                # Corrupted journal: preserve the already-confirmed duration without inventing extra time.
                fallback = dict(row)
                fallback['journal'] = None
                if fallback['duration'] > 0:
                    recovered += 1
                _commit(db, fallback, False)
                record_event(
                    'session_recover_corrupted',
                    id_prefix=str(row['id'])[:8],
                    mode=row['mode'],
                    duration=fallback['duration'],
                )
                continue
            limit_val = state.get('limit')
            valid_limit = isinstance(limit_val, int) and not isinstance(limit_val, bool) and limit_val > 0
            complete = valid_limit and limit_val == row['duration']
            if state.get('running') and not complete:
                # Automatic monotonic reconstruction when caller supports live resumption
                if (
                    auto_resume is not None
                    and 'offer' not in state
                    and not state.get('legacy')
                    and isinstance(state.get('days'), dict)
                    and isinstance(state.get('cursor'), str)
                ):
                    try:
                        extra, _inconsistent, mono_ok = _monotonic_elapsed(row, state)
                    except (ValueError, TypeError, OverflowError):
                        extra, mono_ok = 0, False
                    if mono_ok:
                        day, stamp = _stamp()
                        limit = limit_val if valid_limit else None
                        new_duration = row['duration'] + extra
                        if limit:
                            new_duration = min(new_duration, limit)
                            extra = max(0, new_duration - row['duration'])
                        allocated_ok = True
                        try:
                            _allocate(state, extra)
                        except (ValueError, TypeError, OverflowError):
                            allocated_ok = False
                        if allocated_ok:
                            state['boot'] = _boot()
                            state['boot_id'] = _boot_id()
                            boot_count = _boot_count()
                            if boot_count is not None:
                                state['boot_count'] = boot_count
                            if limit and new_duration >= limit:
                                state['running'] = False
                                result = dict(row)
                                result.update(
                                    duration=new_duration,
                                    study_date=day,
                                    ended_at=stamp,
                                    journal=json.dumps(state),
                                )
                                _commit(db, result, True)
                                recovered += 1
                                resumed.append(dict(
                                    action='completed',
                                    id=row['id'],
                                    subject_id=row['subject_id'],
                                    subject=row['subject'],
                                    mode=row['mode'],
                                    phase=state.get('phase', 'focus'),
                                    number=state.get('number'),
                                    limit=limit,
                                    elapsed=new_duration,
                                    pomodoro=state.get('pomodoro'),
                                ))
                                record_event(
                                    'session_recover_completed',
                                    id_prefix=str(row['id'])[:8],
                                    mode=row['mode'],
                                    elapsed=new_duration,
                                    limit=limit,
                                )
                                continue
                            # Still active -> keep durable row updated and hand off for automatic live resume!
                            db.execute(
                                'UPDATE study_recovery SET duration=?, study_date=?, ended_at=?, journal=? WHERE id=?',
                                (new_duration, day, stamp, json.dumps(state), row['id']),
                            )
                            resumed.append(dict(
                                action='resume',
                                id=row['id'],
                                subject_id=row['subject_id'],
                                subject=row['subject'],
                                mode=row['mode'],
                                phase=state.get('phase', 'free'),
                                number=state.get('number'),
                                limit=limit,
                                elapsed=new_duration,
                                pomodoro=state.get('pomodoro'),
                            ))
                            record_event(
                                'session_recover_resume',
                                id_prefix=str(row['id'])[:8],
                                mode=row['mode'],
                                elapsed=new_duration,
                                limit=limit,
                            )
                            continue

                if 'offer' not in state:
                    try:
                        state['offer'], state['clock_changed'] = _offer(row, state)
                    except (ValueError, TypeError, OverflowError):
                        state['offer'], state['clock_changed'] = 0, True
                    db.execute('UPDATE study_recovery SET journal=? WHERE id=?',
                               (json.dumps(state), row['id']))
                pending.append(dict(
                    id=row['id'],
                    subject_id=row['subject_id'],
                    subject=row['subject'],
                    mode=row['mode'],
                    safe=row['duration'],
                    extra=state['offer'],
                    changed=state.get('clock_changed', True),
                    number=state.get('number'),
                    limit=limit_val if valid_limit else None,
                    phase=state.get('phase', 'free' if row['mode'] == 'Livre' else 'focus'),
                    pomodoro=state.get('pomodoro'),
                    stamp=row['ended_at'],
                    legacy=state.get('legacy', False),
                ))
                record_event(
                    'session_recover_review',
                    id_prefix=str(row['id'])[:8],
                    mode=row['mode'],
                    safe=row['duration'],
                    extra=state['offer'],
                    changed=bool(state.get('clock_changed', True)),
                    legacy=bool(state.get('legacy', False)),
                )
                continue
            if row['duration'] > 0:
                recovered += 1
            try:
                _commit(db, row, complete)
            except ValueError:
                fallback = dict(row)
                fallback['journal'] = None
                _commit(db, fallback, False)
            if complete and auto_resume is not None:
                resumed.append(dict(
                    action='completed',
                    id=row['id'],
                    subject_id=row['subject_id'],
                    subject=row['subject'],
                    mode=row['mode'],
                    phase=state.get('phase', 'focus'),
                    number=state.get('number'),
                    limit=limit_val,
                    elapsed=row['duration'],
                    pomodoro=state.get('pomodoro'),
                ))
                record_event(
                    'session_recover_completed',
                    id_prefix=str(row['id'])[:8],
                    mode=row['mode'],
                    elapsed=row['duration'],
                    limit=limit_val,
                )
    if reviews is not None:
        reviews.extend(pending)
    if auto_resume is not None:
        auto_resume.extend(resumed)
    return recovered


def confirm_review(key, extra):
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM study_recovery WHERE id=?', (key,)).fetchone()
        if not row:
            return
        state = _parse_journal(row['journal'])
        if state is None or 'offer' not in state or not isinstance(state.get('days'), dict) or not isinstance(state.get('cursor'), str):
            raise ValueError('Registro de recuperação corrompido')
        if type(extra) is not int or not 0 <= extra <= state['offer']:
            raise ValueError('Intervalo inválido')
        _allocate(state, extra)
        result = dict(row)
        result.update(duration=row['duration'] + extra, journal=json.dumps(state))
        _commit(db, result, state.get('limit') == result['duration'])
    record_event(
        'session_confirm_review',
        id_prefix=str(key)[:8],
        mode=row['mode'],
        duration=result['duration'],
        extra=extra,
    )


def resume_review(key, extra=0):
    """Confirma o tempo adicional validado e reativa a sessão para continuar estudando."""
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM study_recovery WHERE id=?', (key,)).fetchone()
        if not row:
            return None
        state = _parse_journal(row['journal'])
        if state is None or 'offer' not in state or not isinstance(state.get('days'), dict) or not isinstance(state.get('cursor'), str):
            raise ValueError('Registro de recuperação corrompido')
        if type(extra) is not int or not 0 <= extra <= state['offer']:
            raise ValueError('Intervalo inválido')
        _allocate(state, extra)
        new_duration = row['duration'] + extra
        limit = state.get('limit')
        valid_limit = isinstance(limit, int) and not isinstance(limit, bool) and limit > 0
        day, stamp = _stamp()
        state.pop('offer', None)
        state.pop('clock_changed', None)
        state['boot'] = _boot()
        state['boot_id'] = _boot_id()
        boot_count = _boot_count()
        if boot_count is not None:
            state['boot_count'] = boot_count
        state['cursor'] = _local(stamp)
        if valid_limit and new_duration >= limit:
            state['running'] = False
            result = dict(row)
            result.update(duration=limit, study_date=day, ended_at=stamp, journal=json.dumps(state))
            _commit(db, result, True)
            record_event(
                'session_resume_review_completed',
                id_prefix=str(key)[:8],
                mode=row['mode'],
                elapsed=limit,
                limit=limit,
            )
            return dict(action='completed', id=row['id'], elapsed=limit, subject=row['subject'], mode=row['mode'])
        state['running'] = True
        db.execute(
            'UPDATE study_recovery SET duration=?, study_date=?, ended_at=?, journal=? WHERE id=?',
            (new_duration, day, stamp, json.dumps(state), key),
        )
        record_event(
            'session_resume_review',
            id_prefix=str(key)[:8],
            mode=row['mode'],
            elapsed=new_duration,
            limit=limit if valid_limit else None,
        )
        return dict(
            action='resume',
            id=row['id'],
            subject_id=row['subject_id'],
            subject=row['subject'],
            mode=row['mode'],
            phase=state.get('phase', 'free'),
            number=state.get('number'),
            limit=limit if valid_limit else None,
            elapsed=new_duration,
            pomodoro=state.get('pomodoro'),
        )


def live_allocation(key):
    """Snapshot for a mounted Home card, without querying SQLite on every tick."""
    with closing(get_connection()) as db:
        row = db.execute("SELECT duration,journal FROM study_recovery WHERE id=?", (key,)).fetchone()
    if row and row['journal']:
        state = _parse_journal(row['journal'])
        if state is not None and isinstance(state.get('days'), dict) and 'cursor' in state:
            return [row['duration'], state]
    return None


def live_seconds(snapshot, elapsed, day):
    if snapshot is None:
        return 0
    saved, state = snapshot
    if state.get('limit'):
        elapsed = min(elapsed, state['limit'])
    if elapsed > saved:
        _allocate(state, elapsed - saved)
        snapshot[0] = elapsed
    return state['days'].get(day, [0])[0]
