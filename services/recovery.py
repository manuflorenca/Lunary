"""Durable study-phase checkpoints; no time is inferred while the app is closed."""
from contextlib import closing
from datetime import datetime, timezone
import uuid

from services.database import get_connection

CHECKPOINT_SECONDS = 5


def init_recovery():
    with closing(get_connection()) as db, db:
        db.execute('''CREATE TABLE IF NOT EXISTS study_recovery (
            id TEXT PRIMARY KEY, subject_id TEXT NOT NULL, subject TEXT NOT NULL,
            mode TEXT NOT NULL, duration INTEGER NOT NULL CHECK(duration >= 0),
            study_date TEXT NOT NULL, ended_at TEXT NOT NULL
        )''')


def _stamp():
    now = datetime.now().astimezone()
    return now.date().isoformat(), now.astimezone(timezone.utc).isoformat()


def start_checkpoint(subject_id, subject, mode):
    if mode not in ('Livre', 'Contínuo', 'Pomodoro'):
        raise ValueError('Modo inválido')
    key = str(uuid.uuid4())
    day, stamp = _stamp()
    with closing(get_connection()) as db, db:
        db.execute('INSERT INTO study_recovery VALUES (?, ?, ?, ?, 0, ?, ?)',
                   (key, subject_id, subject, mode, day, stamp))
    return key


def _update(db, key, seconds):
    if seconds < 0:
        raise ValueError('Duração inválida')
    day, stamp = _stamp()
    # Do not move the end date on an unchanged, paused checkpoint.
    result = db.execute('''UPDATE study_recovery SET duration=?, study_date=?, ended_at=?
        WHERE id=? AND duration < ?''', (seconds, day, stamp, key, seconds))
    if not result.rowcount and not db.execute('SELECT 1 FROM study_recovery WHERE id=?', (key,)).fetchone():
        raise ValueError('Registro de recuperação não encontrado')


def checkpoint(key, seconds):
    with closing(get_connection()) as db, db:
        _update(db, key, int(seconds))


def _commit(db, row, completed):
    if row['duration'] > 0:
        subject = db.execute('SELECT name FROM subjects WHERE id=?', (row['subject_id'],)).fetchone()
        # Same UUID for normal completion and recovery. Never insert twice.
        db.execute('''INSERT INTO study_sessions
            (id, subject, duration, mode, completed, study_date, created_at, updated_at, ended_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING''',
            (row['id'], subject[0] if subject else row['subject'], row['duration'], row['mode'],
             int(completed), row['study_date'], row['ended_at'], row['ended_at'], row['ended_at']))
    db.execute('DELETE FROM study_recovery WHERE id=?', (row['id'],))


def finish_checkpoint(key, seconds, completed=False):
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM study_recovery WHERE id=?', (key,)).fetchone()
        if row is None:
            # Retry after a previously committed transaction.
            if db.execute('SELECT 1 FROM study_sessions WHERE id=?', (key,)).fetchone():
                return True
            raise ValueError('Registro de recuperação não encontrado')
        _update(db, key, int(seconds))
        row = db.execute('SELECT * FROM study_recovery WHERE id=?', (key,)).fetchone()
        _commit(db, row, completed)
        return row['duration'] > 0


def recover_interrupted():
    """At startup only. Persist study time and clear the journal atomically."""
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        rows = db.execute('SELECT * FROM study_recovery').fetchall()
        recovered = 0
        for row in rows:
            if row['duration'] > 0 and not db.execute('SELECT 1 FROM study_sessions WHERE id=?', (row['id'],)).fetchone():
                recovered += 1
            _commit(db, row, False)
        return recovered
