"""Study journal. Timer deltas are authoritative; wall time is only a proposal."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import time
import uuid

from services.database import get_connection

CHECKPOINT_SECONDS = 5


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


def _boot():
    try:
        return time.clock_gettime(time.CLOCK_BOOTTIME)
    except (AttributeError, ValueError, OSError):
        return None


def _local(stamp):
    return datetime.fromisoformat(stamp).astimezone().replace(microsecond=0).isoformat()


def start_checkpoint(subject_id, subject, mode, *, phase=None, limit=None, number=None):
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
        journal = json.dumps(dict(phase=phase, number=number, limit=limit,
            started=stamp, cursor=_local(stamp), boot=_boot(), running=True, days={}))
    with closing(get_connection()) as db, db:
        db.execute('''INSERT INTO study_recovery
            (id,subject_id,subject,mode,duration,study_date,ended_at,journal)
            VALUES (?, ?, ?, ?, 0, ?, ?, ?)''', (key, subject_id, subject, mode, day, stamp, journal))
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
        if state is None or 'days' not in state or 'cursor' not in state:
            raise ValueError('Registro de recuperação corrompido')
        if 'offer' in state:
            raise ValueError('Revisão pendente')
        if state.get('limit'):
            seconds = min(seconds, state['limit'])
        if seconds < row['duration']:
            return
        _allocate(state, seconds - row['duration'])
        if running is True:
            state['cursor'] = _local(stamp)
        if running is not None:
            state['running'] = running
        state['boot'] = _boot()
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
        return row['duration'] > 0


def _offer(row, state):
    wall = (datetime.fromisoformat(_stamp()[1]) - datetime.fromisoformat(row['ended_at'])).total_seconds()
    boot = _boot()
    inconsistent = wall < 0 or (boot is not None and state.get('boot') is not None
                                and abs(boot - state['boot'] - wall) > 5)
    # A reboot and an edited clock cannot reliably be distinguished.
    extra = 0 if inconsistent else min(int(wall), MAX_ALLOCATE_SECONDS)
    if state.get('limit'):
        extra = min(extra, max(0, state['limit'] - row['duration']))
    return extra, inconsistent


def recover_interrupted(reviews=None):
    """Freeze the proposal at first reopen. Never advance it on subsequent launches."""
    pending = []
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
                continue
            complete = state.get('limit') == row['duration']
            if state.get('running') and not complete:
                if 'offer' not in state:
                    try:
                        state['offer'], state['clock_changed'] = _offer(row, state)
                    except (ValueError, TypeError, OverflowError):
                        state['offer'], state['clock_changed'] = 0, True
                    db.execute('UPDATE study_recovery SET journal=? WHERE id=?',
                               (json.dumps(state), row['id']))
                pending.append(dict(id=row['id'], subject=row['subject'], mode=row['mode'],
                    safe=row['duration'], extra=state['offer'], changed=state.get('clock_changed', True),
                    number=state.get('number'), stamp=row['ended_at'], legacy=state.get('legacy', False)))
                continue
            if row['duration'] > 0:
                recovered += 1
            try:
                _commit(db, row, complete)
            except ValueError:
                fallback = dict(row)
                fallback['journal'] = None
                _commit(db, fallback, False)
    if reviews is not None:
        reviews.extend(pending)
    return recovered


def confirm_review(key, extra):
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM study_recovery WHERE id=?', (key,)).fetchone()
        if not row:
            return
        state = _parse_journal(row['journal'])
        if state is None or 'offer' not in state or 'days' not in state or 'cursor' not in state:
            raise ValueError('Registro de recuperação corrompido')
        if type(extra) is not int or not 0 <= extra <= state['offer']:
            raise ValueError('Intervalo inválido')
        _allocate(state, extra)
        result = dict(row)
        result.update(duration=row['duration'] + extra, journal=json.dumps(state))
        _commit(db, result, state.get('limit') == result['duration'])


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
