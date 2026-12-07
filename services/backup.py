
import json
import sqlite3

from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from services.database import DB_PATH, get_connection
from services.history import ensure_history_schema
from services.settings import validate_name, validate_goal
from services.subjects import PALETTE, normalize
from services.preferences import LIMITS
from services.wardrobe import ACCESSORIES


# ==========================
# CONFIGURAÇÕES DO BACKUP
# ==========================

MAX_BYTES = 20 * 1024 * 1024

FOLDER = Path(DB_PATH).parent

PENDING = FOLDER / "backup_pending.json"
PROCESSING = FOLDER / "backup_processing.json"
RECOVERY = FOLDER / "backup_recovery.json"


# Tabelas e campos permitidos

TABLES = {

    "study_sessions": (
        "id",
        "subject",
        "duration",
        "mode",
        "completed",
        "study_date",
        "created_at",
        "updated_at",
        "ended_at",
    ),

    "subjects": (
        "id",
        "name",
        "name_key",
        "color",
        "active",
        "created_at",
        "updated_at",
    ),

    "app_settings": (
        "id",
        "display_name",
        "daily_goal_minutes",
        "onboarding_completed",
    ),

    "app_preferences": (
        "key",
        "value",
    ),

    "luna_wardrobe": (
        "id",
        "equipped",
    ),
}


# ==========================
# FUNÇÕES DE VALIDAÇÃO
# ==========================

def require(condition):

    if not condition:

        raise ValueError(
            "Backup inválido ou incompatível "
            "com esta versão do Lunary."
        )


def integer(value, minimum, maximum):

    require(
        type(value) is int
        and minimum <= value <= maximum
    )


def string(value):

    require(
        isinstance(value, str)
        and bool(value.strip())
    )


def timestamp(value):

    string(value)

    require(
        datetime.fromisoformat(value).tzinfo
        is not None
    )


# ==========================
# VALIDAR ARQUIVO IMPORTADO
# ==========================

def decode_backup(raw):

    require(
        isinstance(raw, bytes)
        and 0 < len(raw) <= MAX_BYTES
    )

    try:

        document = json.loads(
            raw.decode("utf-8")
        )

        require(
            isinstance(document, dict)
            and document.get("format") == "lunary-backup"
            and type(document.get("version")) is int
            and document["version"] == 1
        )

        data = document["data"]

        require(
            isinstance(data, dict)
            and set(data) == set(TABLES)
        )

        # Validar estrutura das tabelas

        for table, columns in TABLES.items():

            require(
                isinstance(data[table], list)
            )

            keys = set()

            for row in data[table]:

                require(
                    isinstance(row, dict)
                    and set(row) == set(columns)
                )

                key = row[columns[0]]

                require(
                    type(key) in (int, str)
                    and key not in keys
                )

                keys.add(key)

        # Validar matérias

        names = set()
        normalized = set()

        for row in data["subjects"]:

            string(row["id"])
            string(row["name"])
            string(row["name_key"])

            require(
                row["name_key"] == normalize(row["name"])
                and row["name_key"] not in normalized
                and row["color"] in PALETTE
            )

            names.add(row["name"])
            normalized.add(row["name_key"])

            integer(row["active"], 0, 1)

            timestamp(row["created_at"])
            timestamp(row["updated_at"])

        # Validar sessões

        total = 0

        for row in data["study_sessions"]:

            string(row["id"])
            string(row["subject"])

            require(
                row["subject"] in names
            )

            integer(
                row["duration"],
                1,
                2**63 - 1,
            )

            total += row["duration"]

            require(
                row["mode"] in (
                    "Livre",
                    "Pomodoro",
                    "Contínuo",
                    "Manual",
                )
            )

            integer(row["completed"], 0, 1)

            require(
                date.fromisoformat(
                    row["study_date"]
                ).isoformat() == row["study_date"]
            )

            timestamp(row["created_at"])
            timestamp(row["updated_at"])

            if row["ended_at"] is not None:

                timestamp(row["ended_at"])

        require(total <= 2**63 - 1)

        # Validar perfil e metas

        require(
            len(data["app_settings"]) == 1
        )

        row = data["app_settings"][0]

        integer(row["id"], 1, 1)

        require(
            isinstance(row["display_name"], str)
        )

        validate_name(row["display_name"])

        validate_goal(
            row["daily_goal_minutes"]
        )

        integer(
            row["onboarding_completed"],
            0,
            1,
        )

        # Backups anteriores à 0.1.10 não têm a preferência contínua.
        if {row["key"] for row in data["app_preferences"]} == set(LIMITS) - {"continuous"}:
            data["app_preferences"].append({"key": "continuous", "value": 60})

        # Validar preferências

        require(
            {
                row["key"]
                for row in data["app_preferences"]
            } == set(LIMITS)
        )

        for row in data["app_preferences"]:

            integer(
                row["value"],
                *LIMITS[row["key"]],
            )

        # Validar guarda-roupa

        require(
            len(data["luna_wardrobe"]) == 1
        )

        row = data["luna_wardrobe"][0]

        integer(row["id"], 1, 1)

        require(
            row["equipped"] in {
                item["id"]
                for item in ACCESSORIES
            }
        )

        return data

    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
    ) as error:

        raise ValueError(
            "Backup inválido, danificado ou "
            "incompatível com esta versão."
        ) from error


# ==========================
# CRIAR CÓPIA DOS DADOS
# ==========================

def snapshot(db):

    data = {}

    for table, columns in TABLES.items():

        fields = ", ".join(columns)

        rows = db.execute(
            f"SELECT {fields} FROM {table}"
        )

        data[table] = [
            dict(row)
            for row in rows
        ]

    document = {
        "format": "lunary-backup",
        "version": 1,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "data": data,
    }

    raw = json.dumps(
        document,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")

    decode_backup(raw)

    return raw


# ==========================
# EXPORTAR BACKUP
# ==========================

def export_backup():

    ensure_history_schema()

    with closing(get_connection()) as db, db:

        db.execute("BEGIN")

        return snapshot(db)


# ==========================
# GRAVAR ARQUIVO COM SEGURANÇA
# ==========================

def atomic_write(path, raw):

    temp = path.with_suffix(".tmp")

    temp.write_bytes(raw)

    temp.replace(path)


def read_limited(path):

    with Path(path).open("rb") as file:

        raw = file.read(MAX_BYTES + 1)

    require(
        len(raw) <= MAX_BYTES
    )

    return raw


# ==========================
# PREPARAR RESTAURAÇÃO
# ==========================

def stage_restore(raw):

    decode_backup(raw)

    atomic_write(
        PENDING,
        raw,
    )


def cancel_restore():

    PENDING.unlink(
        missing_ok=True
    )


# ==========================
# RESTAURAR AO REINICIAR
# ==========================

def apply_pending_restore():

    if not PENDING.exists():

        return None

    try:

        # Evitar repetir automaticamente
        # uma restauração interrompida

        PENDING.replace(PROCESSING)

        data = decode_backup(
            read_limited(PROCESSING)
        )

        ensure_history_schema()

        with closing(get_connection()) as db, db:

            db.execute("BEGIN IMMEDIATE")

            # Preservar dados anteriores

            atomic_write(
                RECOVERY,
                snapshot(db),
            )

            # Remover registros atuais

            for table in TABLES:

                db.execute(
                    f"DELETE FROM {table}"
                )

            # Restaurar registros do backup

            for table, columns in TABLES.items():

                fields = ", ".join(columns)

                placeholders = ", ".join(
                    "?" for _ in columns
                )

                db.executemany(

                    f"""
                    INSERT INTO {table}
                    ({fields})

                    VALUES ({placeholders})
                    """,

                    [
                        tuple(row[column] for column in columns)

                        for row in data[table]
                    ],
                )

    except (
        OSError,
        ValueError,
        sqlite3.Error,
    ) as error:

        print(
            "Erro na restauração:",
            error,
        )

        return (
            "Não foi possível restaurar. "
            "Os dados atuais foram mantidos."
        )

    try:

        PROCESSING.unlink(
            missing_ok=True
        )

    except OSError as error:

        print(
            "Erro ao limpar arquivo temporário:",
            error,
        )

    return "Backup restaurado com sucesso! ♡"
