# LUNARY_MOBILE_V1

import uuid

from contextlib import closing
from datetime import date, datetime, timedelta, timezone

from services.database import get_connection


# ==========================
# ATUALIZAR BANCO DE DADOS
# ==========================

def _ensure_schema(db):
    columns = {row[1] for row in db.execute("PRAGMA table_info(study_sessions)")}
    indexes = {row[1] for row in db.execute("PRAGMA index_list(study_sessions)")}
    if "ended_at" in columns and "idx_sessions_subject_date" in indexes:
        return
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    columns = {row[1] for row in db.execute("PRAGMA table_info(study_sessions)")}
    if "ended_at" not in columns:
        db.execute("ALTER TABLE study_sessions ADD COLUMN ended_at TEXT")
    db.execute("CREATE INDEX IF NOT EXISTS idx_sessions_subject_date "
               "ON study_sessions(subject, study_date)")


def ensure_history_schema():
    """Migração aditiva; não adquire bloqueio de escrita em leituras normais."""
    with closing(get_connection()) as db, db:
        _ensure_schema(db)


# ==========================
# HORÁRIO DA SESSÃO
# ==========================

from collections.abc import Mapping


def _row_value(record, key, default=None):
    """Safely read a column from sqlite3.Row, dict, or Mapping."""
    if record is None:
        return default
    if isinstance(record, Mapping):
        return record.get(key, default)
    try:
        return record[key]
    except (KeyError, IndexError, TypeError):
        return default


def _local_tz():
    """Deslocamento local atual do aparelho (apenas para fallback)."""
    return datetime.now().astimezone().tzinfo


def _to_local(dt):
    """Converte para o fuso do aparelho usando as regras do sistema.

    Datas com fuso (UTC/ISO com offset) são convertidas para o horário local
    do instante correspondente, respeitando horário de verão e offsets não
    inteiros. Datas sem fuso (registros legados) são interpretadas como
    horário local. No Windows, datas próximas de 1970 podem gerar OSError no
    mktime; nesse caso usa o deslocamento local atual.
    """
    try:
        return dt.astimezone()
    except (OSError, OverflowError):
        tz = _local_tz()
        return dt.replace(tzinfo=tz) if dt.tzinfo is None else dt.astimezone(tz)


def _local_epoch():
    """Sentinela 01/01/1970 00:00 no horário local, em qualquer fuso."""
    return _to_local(datetime(1970, 1, 1))


def session_end(session):

    stamp = (
        _row_value(session, "ended_at")
        or _row_value(session, "created_at")
    )
    if isinstance(stamp, str) and stamp:
        try:
            return _to_local(datetime.fromisoformat(stamp))
        except (ValueError, OverflowError, OSError):
            pass
    return _local_epoch()


# ==========================
# BUSCAR SESSÕES
# ==========================

def get_history_sessions(start=None, end=None):
    """Consulta legada completa, ou somente o intervalo de datas solicitado."""
    clauses, params = [], []
    if start is not None:
        clauses.append("study_date >= ?")
        params.append(start.isoformat())
    if end is not None:
        clauses.append("study_date <= ?")
        params.append(end.isoformat())
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with closing(get_connection()) as db, db:
        _ensure_schema(db)
        rows = db.execute("SELECT * FROM study_sessions" + where + """
            ORDER BY study_date DESC,
                COALESCE(ended_at, created_at) DESC, id DESC
        """, params).fetchall()
        return [dict(row) for row in rows]


def _timestamp_key(stamp):
    # Backups antigos podem ter fusos diferentes. Não ordenar pela string ISO
    # nem por julianday (que perde precisão abaixo de um milissegundo).
    if not isinstance(stamp, str) or not stamp:
        return 0
    try:
        parsed = datetime.fromisoformat(stamp)
        dt = (_to_local(parsed) if parsed.tzinfo is None else parsed).astimezone(timezone.utc)
        delta = dt - datetime(1970, 1, 1, tzinfo=timezone.utc)
        return (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
    except (ValueError, OverflowError, OSError):
        return 0


def get_history_page(index, page_size=20, *, subject=None, filter_subject=False,
                     period="all", specific_date=None, today=None):
    """Uma página e resumos consistentes, sem materializar todo o histórico."""
    if type(page_size) is not int or not 1 <= page_size <= 100:
        raise ValueError("Tamanho de página inválido")
    if type(index) is not int:
        raise ValueError("Índice de página inválido")
    today = today or date.today()
    clauses, params = [], []
    if filter_subject:
        clauses.append("subject = ?")
        params.append(subject)
    if period in ("today", "week", "month"):
        days = {"today": 0, "week": 6, "month": 29}[period]
        clauses.append("study_date BETWEEN ? AND ?")
        params.extend(((today - timedelta(days=days)).isoformat(), today.isoformat()))
    elif period == "specific":
        clauses.append("study_date = ?")
        params.append(specific_date.isoformat() if specific_date is not None else None)
    elif period != "all":
        raise ValueError("Período inválido")
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with closing(get_connection()) as db, db:
        _ensure_schema(db)
        db.create_function("lunary_timestamp_key", 1, _timestamp_key)
        if not db.in_transaction:
            db.execute("BEGIN")  # resumo, página e cabeçalhos usam o mesmo snapshot
        summary = db.execute("SELECT COUNT(*), COALESCE(SUM(duration), 0) "
                             "FROM study_sessions" + where, params).fetchone()
        count, total = summary
        page_count = max(1, (count + page_size - 1) // page_size)
        index = max(0, min(int(index), page_count - 1))
        rows = db.execute("SELECT * FROM study_sessions" + where + """
            ORDER BY study_date DESC,
                lunary_timestamp_key(COALESCE(NULLIF(ended_at, ''), created_at)) DESC,
                COALESCE(ended_at, created_at) DESC, id DESC
            LIMIT ? OFFSET ?
        """, [*params, page_size, index * page_size]).fetchall()
        sessions = [dict(row) for row in rows]
        days = sorted({row["study_date"] for row in sessions if isinstance(row.get("study_date"), str)})
        daily_totals = {}
        if days:
            day_where = where + (" AND " if where else " WHERE ")
            day_where += "study_date IN (" + ",".join("?" for _ in days) + ")"
            daily_totals = dict(db.execute(
                "SELECT study_date, SUM(duration) FROM study_sessions" + day_where
                + " GROUP BY study_date", [*params, *days]).fetchall())
        has_sessions = bool(count) or bool(db.execute(
            "SELECT EXISTS(SELECT 1 FROM study_sessions)").fetchone()[0])
    return dict(sessions=sessions, count=count, total=total, index=index,
                page_count=page_count, daily_totals=daily_totals, has_sessions=has_sessions)


# ==========================
# CRIAR OU EDITAR SESSÃO
# ==========================

def save_history_session(
    subject_id,
    duration,
    date_text,
    time_text,
    session_id=None,
):

    if not subject_id or not isinstance(subject_id, str):
        raise ValueError(
            "Selecione uma matéria."
        )

    if type(duration) is not int or not 0 < duration <= 86400:
        raise ValueError(
            "Informe uma duração entre "
            "1 segundo e 24 horas."
        )

    if not isinstance(date_text, str) or not isinstance(time_text, str):
        raise ValueError(
            "Informe data DD/MM/AAAA "
            "e horário HH:MM válidos."
        )

    # Validar data e horário

    try:

        parsed = datetime.strptime(
            f"{date_text.strip()} {time_text.strip()}",
            "%d/%m/%Y %H:%M",
        )
        if parsed.year < 1970:
            raise ValueError("Ano fora do intervalo suportado.")
        local_end = _to_local(parsed)

    except (ValueError, OverflowError, OSError):

        raise ValueError(
            "Informe data DD/MM/AAAA "
            "e horário HH:MM válidos."
        ) from None

    if local_end > datetime.now().astimezone():

        raise ValueError(
            "A sessão não pode terminar no futuro."
        )

    ended_at = local_end.astimezone(
        timezone.utc
    ).isoformat()

    study_date = local_end.date().isoformat()

    stamp = datetime.now(
        timezone.utc
    ).isoformat()

    ensure_history_schema()

    with closing(get_connection()) as db, db:

        db.execute("BEGIN IMMEDIATE")

        # Buscar matéria

        subject = db.execute("""
            SELECT name
            FROM subjects
            WHERE id=?
        """, (subject_id,)).fetchone()

        if subject is None:
            raise ValueError(
                "Matéria não encontrada."
            )

        # Limite do total atribuído à data, excluindo a sessão que está sendo editada.
        # Não apagar registros antigos: o usuário pode corrigi-los aos poucos.
        other_seconds = db.execute("""
            SELECT COALESCE(SUM(duration), 0) FROM study_sessions
            WHERE study_date = ? AND (? IS NULL OR id <> ?)
        """, (study_date, session_id, session_id)).fetchone()[0]
        if other_seconds + duration > 86400:
            old = (db.execute("SELECT duration, study_date FROM study_sessions WHERE id=?",
                              (session_id,)).fetchone() if session_id else None)
            old_dur = _row_value(old, "duration")
            reducing = (
                old is not None
                and _row_value(old, "study_date") == study_date
                and isinstance(old_dur, int)
                and duration < old_dur
            )
            if not reducing:
                remaining = max(0, 86400 - other_seconds)
                h, r = divmod(remaining, 3600)
                m, sec = divmod(r, 60)
                raise ValueError(f"O total do dia não pode passar de 24h. Restam {h}h {m}m {sec}s nessa data.")

        # Criar sessão manual

        if session_id is None:

            session_id = str(uuid.uuid4())

            db.execute("""
                INSERT INTO study_sessions (
                    id,
                    subject,
                    duration,
                    mode,
                    completed,
                    study_date,
                    created_at,
                    updated_at,
                    ended_at
                )

                VALUES (
                    ?, ?, ?, 'Manual', 0,
                    ?, ?, ?, ?
                )

            """, (
                session_id,
                subject[0],
                duration,
                study_date,
                stamp,
                stamp,
                ended_at,
            ))

        # Editar sessão existente

        else:

            old = db.execute("""
                SELECT *
                FROM study_sessions
                WHERE id=?
            """, (session_id,)).fetchone()

            if old is None:

                raise ValueError(
                    "Sessão não encontrada."
                )

            # Preservar segundos do horário original

            if session_end(old).replace(
                second=0,
                microsecond=0,
            ) == local_end:

                ended_at = (
                    _row_value(old, "ended_at")
                    or _row_value(old, "created_at")
                    or ended_at
                )

            completed = (
                _row_value(old, "completed", 0)
                if duration == _row_value(old, "duration")
                else 0
            )

            db.execute("""
                UPDATE study_sessions

                SET subject=?,
                    duration=?,
                    study_date=?,
                    ended_at=?,
                    updated_at=?,
                    completed=?

                WHERE id=?

            """, (
                subject[0],
                duration,
                study_date,
                ended_at,
                stamp,
                completed,
                session_id,
            ))

    return session_id


# ==========================
# EXCLUIR SESSÃO
# ==========================

def delete_history_session(session_id):

    with closing(get_connection()) as db, db:

        result = db.execute("""
            DELETE FROM study_sessions
            WHERE id=?
        """, (session_id,))

        if result.rowcount != 1:

            raise ValueError(
                "Sessão não encontrada."
            )
