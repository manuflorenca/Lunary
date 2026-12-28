
import base64
import binascii
import io
import json
import os
import re
import sqlite3
import tempfile

from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from services.database import DB_PATH, get_connection
from services.history import ensure_history_schema
from services.recovery import daily_parts
from services.settings import validate_name, validate_goal
from services.subjects import PALETTE, normalize
from services.preferences import LIMITS
from services.wardrobe import ACCESSORIES
from services import lunar_collection
from services.sound_catalog import LEGACY_TRACKS, SOUNDS


# ==========================
# CONFIGURAÇÕES DO BACKUP
# ==========================

MAX_BYTES = 20 * 1024 * 1024

FOLDER = Path(DB_PATH).parent

PENDING = FOLDER / "backup_pending.json"
PROCESSING = FOLDER / "backup_processing.json"
RECOVERY = FOLDER / "backup_recovery.json"
REMINDER_SYNC = FOLDER / "backup_reminder_sync.txt"
FILES = ("language.txt", "appearance.txt", "luna_mood.json",
         "ambient_sounds.json", "study_reminder.txt")
MAX_PHOTO = 2 * 1024 * 1024
MAX_SETTING = 64 * 1024


def ensure_extra_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS profile_photo (
        id INTEGER PRIMARY KEY CHECK(id = 1), image BLOB NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS backup_restore_journal (
        id INTEGER PRIMARY KEY CHECK(id = 1), files TEXT NOT NULL)""")


import stat


def _read_regular_limited(path, limit):
    target = Path(path)
    st = os.lstat(target)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise ValueError("Arquivo inválido ou não permitido.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(target, flags)
    try:
        stream = os.fdopen(fd, "rb")
    except Exception:
        os.close(fd)
        raise
    with stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit)
    return raw


def _validate_extra_file(name, value):
    if value is None:
        return None
    require(isinstance(value, str) and len(value.encode("utf-8")) <= MAX_SETTING)
    if name == "language.txt":
        require(value.strip() in ("pt-BR", "en"))
    elif name == "appearance.txt":
        require(value.strip() in ("light", "dark"))
    elif name == "study_reminder.txt":
        require(bool(re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value.strip())))
    elif name == "luna_mood.json":
        obj = json.loads(value)
        require(isinstance(obj, dict) and set(obj) == {"first_seen", "gentle"})
        require(isinstance(obj["first_seen"], str) and date.fromisoformat(obj["first_seen"]).isoformat() == obj["first_seen"])
        require(type(obj["gentle"]) is bool)
    elif name == "ambient_sounds.json":
        obj = json.loads(value)
        require(isinstance(obj, dict) and set(obj) == {"enabled", "tracks"})
        require(type(obj["enabled"]) is bool and isinstance(obj["tracks"], dict))
        require(set(obj["tracks"]) in (LEGACY_TRACKS, set(SOUNDS)))
        for track in obj["tracks"].values():
            require(isinstance(track, dict) and set(track) == {"enabled", "volume"})
            require(type(track["enabled"]) is bool)
            integer(track["volume"], 0, 100)
    return value


def validate_extras(extras):
    require(isinstance(extras, dict) and set(extras) == {"photo", *FILES})
    photo = extras["photo"]
    if photo is not None:
        require(isinstance(photo, str) and len(photo) <= (MAX_PHOTO + 2) // 3 * 4)
        image = base64.b64decode(photo, validate=True)
        require(0 < len(image) <= MAX_PHOTO)
        from PIL import Image
        try:
            with Image.open(io.BytesIO(image)) as source:
                require(source.format == "JPEG" and source.size == (512, 512))
                source.verify()
            with Image.open(io.BytesIO(image)) as source:
                source.load()
        except (OSError, Image.DecompressionBombError, SyntaxError, ValueError) as error:
            raise ValueError("Foto de perfil inválida.") from error
    for name in FILES:
        _validate_extra_file(name, extras[name])
    return extras


def snapshot_extras(db):
    row = db.execute("SELECT image FROM profile_photo WHERE id=1").fetchone()
    photo_b64 = None
    if row and row[0]:
        candidate = base64.b64encode(row[0]).decode("ascii")
        try:
            validate_extras({"photo": candidate, **{n: None for n in FILES}})
            photo_b64 = candidate
        except (ValueError, TypeError, binascii.Error):
            print("Lunary (backup): foto local ignorada por estar inválida.")
    extras = {"photo": photo_b64}
    for name in FILES:
        try:
            raw = _read_regular_limited(FOLDER / name, MAX_SETTING)
            value = raw.decode("utf-8")
            _validate_extra_file(name, value)
            extras[name] = value
        except FileNotFoundError:
            extras[name] = None
        except (OSError, UnicodeError, ValueError, TypeError, KeyError):
            # A corrupted local preference file must never block export or recovery restore.
            print(f"Lunary (backup): arquivo local inválido ignorado ({name}).")
            extras[name] = None
    return validate_extras(extras)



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
            and document["version"] in (1, 2)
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
            require(len(row["id"]) <= 128)
            string(row["name"])
            string(row["name_key"])
            validate_name(row["name"])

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

        from services.wardrobe import NO_ACCESSORY_ID, LEGACY_DEFAULT_ID
        allowed_wardrobe = {item["id"] for item in ACCESSORIES} | {NO_ACCESSORY_ID, LEGACY_DEFAULT_ID}
        require(row["equipped"] in allowed_wardrobe)
        if row["equipped"] == LEGACY_DEFAULT_ID:
            row["equipped"] = NO_ACCESSORY_ID

        if document["version"] == 2:
            data["extras"] = validate_extras(document["extras"])
            if "universe" in document:
                data["universe"] = lunar_collection.validate_collection(document["universe"])
        return data

    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        binascii.Error,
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

    # Include only the most recent durable checkpoint, without mutating live study.
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='study_recovery'").fetchone():
        known = {row["id"] for row in data["study_sessions"]}
        subjects = {row["id"]: row["name"] for row in data["subjects"]}
        for row in db.execute("SELECT * FROM study_recovery WHERE duration > 0"):
            for key, day, seconds, end in daily_parts(row):
                if key not in known:
                    data["study_sessions"].append(dict(id=key,
                        subject=subjects.get(row["subject_id"], row["subject"]),
                        duration=seconds, mode=row["mode"], completed=0,
                        study_date=day, created_at=end, updated_at=end, ended_at=end))
    document = {
        "format": "lunary-backup",
        "version": 2,
        "extras": snapshot_extras(db),
        "universe": lunar_collection.export_collection(db),
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "data": data,
    }

    raw = json.dumps(
        document,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    decode_backup(raw)

    return raw


# ==========================
# EXPORTAR BACKUP
# ==========================

def export_backup():

    ensure_history_schema()

    with closing(get_connection()) as db, db:

        ensure_extra_schema(db)
        db.execute("BEGIN")

        return snapshot(db)


# ==========================
# GRAVAR ARQUIVO COM SEGURANÇA
# ==========================

def atomic_write(path, raw):

    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".backup-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def read_limited(path):
    return _read_regular_limited(path, MAX_BYTES)


# ==========================
# PREPARAR RESTAURAÇÃO
# ==========================

def stage_restore(raw):

    decode_backup(raw)
    require(not PROCESSING.exists() and not restore_incomplete())

    atomic_write(
        PENDING,
        raw,
    )


def restore_from_interface(raw, *, study_active):
    """Apply to the same database as the UI, before asking for restart."""
    if study_active:
        raise ValueError("Encerre o estudo em andamento antes de restaurar.")
    if PENDING.exists() or PROCESSING.exists() or restore_incomplete():
        raise ValueError("Já existe uma restauração pendente. Reinicie o Lunary.")
    # Check also the durable checkpoint, even when the UI reports idle.
    with closing(get_connection()) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='study_recovery'").fetchone():
            if db.execute("SELECT 1 FROM study_recovery LIMIT 1").fetchone():
                raise ValueError("Encerre o estudo em andamento antes de restaurar.")
    stage_restore(raw)
    return apply_pending_restore()


def cancel_restore():

    PENDING.unlink(
        missing_ok=True
    )


# ==========================
# RESTAURAR AO REINICIAR
# ==========================

def restore_incomplete():
    with closing(get_connection()) as db, db:
        ensure_extra_schema(db)
        return db.execute("SELECT 1 FROM backup_restore_journal WHERE id=1").fetchone() is not None


def finish_restore_files():
    """Replay idempotent file writes committed together with the database.

    Keep the journal on failure; the next startup retries before showing the app.
    """
    with closing(get_connection()) as db, db:
        ensure_extra_schema(db)
        row = db.execute("SELECT files FROM backup_restore_journal WHERE id=1").fetchone()
        if row is None:
            return False
        files = json.loads(row[0])
        operation = files.pop("_operation", "restore")
        require(operation in ("restore", "reset", "delete"))
        validate_extras(dict(files, photo=None))
        for name in FILES:
            path = FOLDER / name
            if files[name] is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, files[name].encode("utf-8"))
        # Native Android reminder IDs belong to the destination device.
        atomic_write(REMINDER_SYNC, b"sync")
        PROCESSING.unlink(missing_ok=True)
        if operation == "delete":
            RECOVERY.unlink(missing_ok=True)
            # Remove abandoned temporary copies created by our atomic writers.
            for prefix in (".backup-", ".language-", ".appearance-", ".luna-", ".ambient-", ".reminder-"):
                for path in FOLDER.glob(prefix + "*"):
                    if path.is_file() or path.is_symlink():
                        try:
                            path.unlink(missing_ok=True)
                        except OSError:
                            pass
        db.execute("DELETE FROM backup_restore_journal WHERE id=1")
        return {"restore": "Backup restaurado com sucesso! ♡",
                "reset": "Configurações padrão restauradas.",
                "delete": "Dados locais apagados com sucesso."}[operation]


def apply_pending_restore():
    try:
        finished = finish_restore_files()
        if finished:
            return finished
        if not PENDING.exists() and not PROCESSING.exists():
            return None
        if PENDING.exists():
            require(not PROCESSING.exists())
            PENDING.replace(PROCESSING)
        data = decode_backup(read_limited(PROCESSING))
        ensure_history_schema()
        with closing(get_connection()) as db, db:
            ensure_extra_schema(db)
            db.execute("BEGIN IMMEDIATE")
            # Full safety copy before replacing anything (even for v1 imports).
            atomic_write(RECOVERY, snapshot(db))
            for table in TABLES:
                db.execute(f"DELETE FROM {table}")
            for table, columns in TABLES.items():
                fields = ", ".join(columns)
                placeholders = ", ".join("?" for _ in columns)
                db.executemany(f"INSERT INTO {table} ({fields}) VALUES ({placeholders})",
                               [tuple(row[column] for column in columns) for row in data[table]])
            if "universe" in data:
                lunar_collection.restore(db, data["universe"])
            if "extras" in data:
                extras = data["extras"]
                db.execute("DELETE FROM profile_photo")
                if extras["photo"] is not None:
                    db.execute("INSERT INTO profile_photo VALUES (1, ?)",
                               (base64.b64decode(extras["photo"], validate=True),))
                db.execute("INSERT INTO backup_restore_journal VALUES (1, ?)",
                           (json.dumps({name: extras[name] for name in FILES}),))
            else:
                # Old backups lack these values: preserve the destination's extras.
                # Journal current files so crash handling uses the same path.
                extras = snapshot_extras(db)
                db.execute("INSERT INTO backup_restore_journal VALUES (1, ?)",
                           (json.dumps({name: extras[name] for name in FILES}),))
        finish_restore_files()
        return "Backup restaurado com sucesso! ♡"
    except (OSError, ValueError, sqlite3.Error):
        print("Lunary: falha na restauração local.")
        if restore_incomplete():
            return "Restauração incompleta. Reinicie o Lunary para concluir com segurança."
        # A transaction that failed before commit has not replaced the current data.
        try:
            PROCESSING.unlink(missing_ok=True)
        except OSError:
            pass
        return "Não foi possível restaurar. Os dados atuais foram mantidos."
