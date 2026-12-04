
import uuid

from contextlib import closing
from datetime import datetime, timezone

from services.database import get_connection


# ==========================
# ATUALIZAR BANCO DE DADOS
# ==========================

def ensure_history_schema():

    with closing(get_connection()) as db, db:

        db.execute("BEGIN IMMEDIATE")

        columns = {
            row[1]
            for row in db.execute(
                "PRAGMA table_info(study_sessions)"
            )
        }

        if "ended_at" not in columns:

            db.execute("""
                ALTER TABLE study_sessions
                ADD COLUMN ended_at TEXT
            """)


# ==========================
# HORÁRIO DA SESSÃO
# ==========================

def session_end(session):

    stamp = (
        session["ended_at"]
        or session["created_at"]
    )

    return datetime.fromisoformat(
        stamp
    ).astimezone()


# ==========================
# BUSCAR SESSÕES
# ==========================

def get_history_sessions():

    ensure_history_schema()

    with closing(get_connection()) as db:

        rows = db.execute("""
            SELECT *
            FROM study_sessions

            ORDER BY study_date DESC,
                COALESCE(ended_at, created_at) DESC,
                id DESC
        """).fetchall()

        return [dict(row) for row in rows]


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

    if not subject_id:
        raise ValueError(
            "Selecione uma matéria."
        )

    if not 0 < duration <= 86400:
        raise ValueError(
            "Informe uma duração entre "
            "1 segundo e 24 horas."
        )

    # Validar data e horário

    try:

        local_end = datetime.strptime(
            f"{date_text.strip()} {time_text.strip()}",
            "%d/%m/%Y %H:%M",
        ).astimezone()

    except ValueError:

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
                    old["ended_at"]
                    or old["created_at"]
                )

            completed = (
                old["completed"]
                if duration == old["duration"]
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
