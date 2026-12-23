
import os
import sqlite3
import uuid

from pathlib import Path
from contextlib import closing
from datetime import datetime, date, timedelta, timezone

from services import lunar_collection


# ==========================
# LOCALIZAÇÃO DO BANCO
# ==========================

DATA_DIR = Path(
    os.environ.get("FLET_APP_STORAGE_DATA")
    or Path.home() / ".lunary"
)

DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "lunary.db"


# ==========================
# CONEXÃO
# ==========================

def get_connection():

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection


def check_database_health(db_path=None):
    """Verify SQLite integrity without modifying, overwriting, or deleting the file."""
    target = Path(db_path) if db_path is not None else Path(DB_PATH)
    if not target.exists():
        return True, "ok"
    if target.is_symlink() or not target.is_file():
        return False, "Banco de dados inacessível ou tipo de arquivo inválido."
    try:
        uri = f"{target.resolve().as_uri()}?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            row = db.execute("PRAGMA quick_check").fetchone()
            if row and row[0] == "ok":
                return True, "ok"
            return False, str(row[0] if row else "integrity check failed")
    except (sqlite3.Error, OSError, ValueError) as exc:
        return False, str(exc)


# ==========================
# INICIALIZAR BANCO
# ==========================

def init_db():

    with closing(get_connection()) as connection:
        with connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS study_sessions (
                    id TEXT PRIMARY KEY,
                    subject TEXT NOT NULL,
                    duration INTEGER NOT NULL
                        CHECK (duration > 0),
                    mode TEXT NOT NULL,
                    completed INTEGER NOT NULL
                        CHECK (completed IN (0, 1)),
                    study_date TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_sessions_date
                ON study_sessions(study_date)
            """)

            lunar_collection.initialize(connection)
            connection.execute("PRAGMA user_version = 1")


# ==========================
# SALVAR SESSÃO
# ==========================

def save_session(
    subject,
    duration,
    mode,
    completed=False,
):

    duration = int(duration)

    if duration <= 0:
        return None

    session_id = str(uuid.uuid4())

    now = datetime.now(timezone.utc).isoformat()

    study_date = date.today().isoformat()

    with closing(get_connection()) as connection:
        with connection:

            connection.execute("""
                INSERT INTO study_sessions (
                    id,
                    subject,
                    duration,
                    mode,
                    completed,
                    study_date,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                subject,
                duration,
                mode,
                int(completed),
                study_date,
                now,
                now,
            ))

    return session_id


# ==========================
# HISTÓRICO DE ESTUDOS
# ==========================

def get_sessions():

    with closing(get_connection()) as connection:

        sessions = connection.execute("""
            SELECT *
            FROM study_sessions
            ORDER BY created_at DESC
        """).fetchall()

    return [dict(session) for session in sessions]


def get_mood_totals(day):
    """Somente hoje e o último dia estudado são relevantes ao humor atual."""
    with closing(get_connection()) as db:
        prior, seconds = db.execute("""
            SELECT (SELECT MAX(study_date) FROM study_sessions WHERE study_date < ?),
                   (SELECT COALESCE(SUM(duration), 0) FROM study_sessions WHERE study_date = ?)
        """, (day.isoformat(), day.isoformat())).fetchone()
    totals = {day.isoformat(): seconds}
    if prior is not None:
        # calculate só consulta se o dia anterior teve tempo positivo.
        totals[prior] = 1
    return totals


def get_home_metrics(today=None):
    """Consolida totais de hoje, contagem, sequência e último dia anterior em uma única conexão."""
    today = today or date.today()
    today_iso = today.isoformat()
    with closing(get_connection()) as db:
        today_duration, today_count = db.execute("""
            SELECT COALESCE(SUM(duration), 0), COUNT(*)
            FROM study_sessions
            WHERE study_date = ?
        """, (today_iso,)).fetchone()
        prior = db.execute(
            "SELECT MAX(study_date) FROM study_sessions WHERE study_date < ?",
            (today_iso,),
        ).fetchone()[0]
        study_days = {
            row[0] for row in db.execute("SELECT DISTINCT study_date FROM study_sessions")
        }
    current_day = today
    if today_iso not in study_days:
        current_day -= timedelta(days=1)
    streak = 0
    while current_day.isoformat() in study_days:
        streak += 1
        current_day -= timedelta(days=1)
    return {
        "today_duration": today_duration,
        "today_count": today_count,
        "streak": streak,
        "prior_day": prior,
    }


def get_daily_totals(start=None, end=None):
    """Soma somente sessões salvas nas datas locais registradas no histórico."""
    sql = "SELECT study_date, SUM(duration) FROM study_sessions"
    args = ()
    if start is not None and end is not None:
        sql += " WHERE study_date BETWEEN ? AND ?"
        args = (start.isoformat(), end.isoformat())
    with closing(get_connection()) as connection:
        return dict(connection.execute(sql + " GROUP BY study_date", args))


# ==========================
# TEMPO TOTAL DE HOJE
# ==========================

def get_today_duration():

    today = date.today().isoformat()

    with closing(get_connection()) as connection:

        result = connection.execute("""
            SELECT COALESCE(SUM(duration), 0)
            FROM study_sessions
            WHERE study_date = ?
        """, (today,)).fetchone()

    return result[0]


# ==========================
# TEMPO TOTAL DE ESTUDO
# ==========================

def get_total_duration():

    with closing(get_connection()) as connection:

        result = connection.execute("""
            SELECT COALESCE(SUM(duration), 0)
            FROM study_sessions
        """).fetchone()

    return result[0]


# ==========================
# SEQUÊNCIA DE ESTUDOS
# ==========================

def get_streak():

    with closing(get_connection()) as connection:

        rows = connection.execute("""
            SELECT DISTINCT study_date
            FROM study_sessions
        """).fetchall()

    study_days = {row[0] for row in rows}

    current_day = date.today()

    # Preserva a sequência de ontem
    # enquanto o usuário ainda não estudou hoje

    if current_day.isoformat() not in study_days:
        current_day -= timedelta(days=1)

    streak = 0

    while current_day.isoformat() in study_days:

        streak += 1

        current_day -= timedelta(days=1)

    return streak


# ==========================
# FORMATAR DURAÇÃO
# ==========================

def format_duration(seconds):

    hours, remainder = divmod(max(0, int(seconds)), 3600)

    minutes = remainder // 60

    return f"{hours}h {minutes:02d}m"
