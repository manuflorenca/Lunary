
from contextlib import closing
from datetime import datetime, timezone
import uuid

from services.database import get_connection


PALETTE = [
    "#DDD7E7",
    "#D9E4D5",
    "#E8A7A2",
    "#F4D38E",
    "#B9CBE7",
    "#EADBC8",
]

DEFAULTS = [
    "Programação",
    "Matemática",
    "Português",
    "Inglês",
    "Outros",
]


def now():
    return datetime.now(timezone.utc).isoformat()


def normalize(name):
    return " ".join(name.split()).casefold()


# ==========================
# INICIALIZAR MATÉRIAS
# ==========================

def init_subjects():

    with closing(get_connection()) as db, db:

        db.execute("BEGIN IMMEDIATE")

        db.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                name_key TEXT NOT NULL UNIQUE,
                color TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
                    CHECK(active IN (0,1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        if not db.execute(
            "SELECT 1 FROM subjects LIMIT 1"
        ).fetchone():

            old_names = [
                r[0] for r in db.execute(
                    "SELECT DISTINCT subject "
                    "FROM study_sessions ORDER BY subject"
                )
            ]

            seen = {}

            for name in DEFAULTS + old_names:

                key = normalize(name)

                if key not in seen:

                    seen[key] = name
                    stamp = now()

                    db.execute("""
                        INSERT INTO subjects (
                            id,
                            name,
                            name_key,
                            color,
                            active,
                            created_at,
                            updated_at
                        )
                        VALUES (?,?,?,?,1,?,?)
                    """, (
                        str(uuid.uuid4()),
                        name,
                        key,
                        PALETTE[
                            (len(seen) - 1) % len(PALETTE)
                        ],
                        stamp,
                        stamp,
                    ))

                elif name != seen[key]:

                    db.execute("""
                        UPDATE study_sessions
                        SET subject=?, updated_at=?
                        WHERE subject=?
                    """, (
                        seen[key],
                        now(),
                        name,
                    ))


# ==========================
# LISTAR MATÉRIAS
# ==========================

def list_subjects(active_only=False):

    with closing(get_connection()) as db:

        rows = db.execute("""
            SELECT s.*,

            COALESCE((
                SELECT SUM(duration)
                FROM study_sessions
                WHERE subject=s.name
            ), 0) AS total_seconds

            FROM subjects s

            WHERE (?=0 OR s.active=1)

            ORDER BY s.active DESC, s.name_key

        """, (int(active_only),)).fetchall()

        return [dict(row) for row in rows]


# ==========================
# BUSCAR NOME DA MATÉRIA
# ==========================

def get_subject_name(subject_id):

    with closing(get_connection()) as db:

        row = db.execute("""
            SELECT name FROM subjects
            WHERE id=?
        """, (subject_id,)).fetchone()

        if row is None:
            raise ValueError("Matéria não encontrada.")

        return row[0]


# ==========================
# CRIAR OU EDITAR MATÉRIA
# ==========================

def _has_forbidden_control_chars(text):
    import unicodedata
    for ch in text:
        cat = unicodedata.category(ch)
        if cat == "Cc" or (cat == "Cf" and ch not in ("\u200d", "\ufe0e", "\ufe0f")):
            return True
    return False


def save_subject(name, color, subject_id=None):

    if not isinstance(name, str):
        raise ValueError(
            "Informe um nome de 1 a 40 caracteres."
        )

    name = " ".join(name.split())

    if not name or len(name) > 40:
        raise ValueError(
            "Informe um nome de 1 a 40 caracteres."
        )

    if _has_forbidden_control_chars(name):
        raise ValueError(
            "O nome contém caracteres inválidos."
        )

    if color not in PALETTE:
        raise ValueError(
            "Escolha uma cor da paleta."
        )

    key = normalize(name)

    stamp = now()

    with closing(get_connection()) as db, db:

        db.execute("BEGIN IMMEDIATE")

        existing = db.execute("""
            SELECT id FROM subjects
            WHERE name_key=?
        """, (key,)).fetchone()

        if existing and existing[0] != subject_id:

            raise ValueError(
                "Já existe uma matéria com esse nome, "
                "inclusive entre as arquivadas."
            )

        # Criar nova matéria

        if subject_id is None:

            subject_id = str(uuid.uuid4())

            db.execute("""
                INSERT INTO subjects (
                    id,
                    name,
                    name_key,
                    color,
                    active,
                    created_at,
                    updated_at
                )
                VALUES (?,?,?,?,1,?,?)
            """, (
                subject_id,
                name,
                key,
                color,
                stamp,
                stamp,
            ))

        # Editar matéria existente

        else:

            old = db.execute("""
                SELECT name FROM subjects
                WHERE id=?
            """, (subject_id,)).fetchone()

            if not old:
                raise ValueError(
                    "Matéria não encontrada."
                )

            db.execute("""
                UPDATE subjects
                SET name=?,
                    name_key=?,
                    color=?,
                    updated_at=?
                WHERE id=?
            """, (
                name,
                key,
                color,
                stamp,
                subject_id,
            ))

            # Atualizar o histórico sem perder as horas

            if old[0] != name:

                db.execute("""
                    UPDATE study_sessions
                    SET subject=?, updated_at=?
                    WHERE subject=?
                """, (
                    name,
                    stamp,
                    old[0],
                ))

    return subject_id


# ==========================
# ARQUIVAR OU RESTAURAR
# ==========================

def set_subject_active(subject_id, active):

    if isinstance(active, bool):
        flag = int(active)
    elif type(active) is int and active in (0, 1):
        flag = active
    else:
        raise ValueError("Estado de matéria inválido.")

    with closing(get_connection()) as db, db:

        db.execute("""
            UPDATE subjects
            SET active=?, updated_at=?
            WHERE id=?
        """, (
            flag,
            now(),
            subject_id,
        ))
