
from contextlib import closing

from services.database import get_connection


DEFAULT_GOAL = 240

MIN_GOAL = 15
MAX_GOAL = 480


# ==========================
# INICIALIZAR CONFIGURAÇÕES
# ==========================

def init_settings():

    with closing(get_connection()) as db, db:

        db.execute("BEGIN IMMEDIATE")

        db.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                id INTEGER PRIMARY KEY CHECK(id = 1),

                display_name TEXT NOT NULL DEFAULT '',

                daily_goal_minutes INTEGER NOT NULL
                    DEFAULT 240

                    CHECK (
                        daily_goal_minutes BETWEEN 15 AND 480
                        AND daily_goal_minutes % 15 = 0
                    ),

                onboarding_completed INTEGER NOT NULL
                    DEFAULT 0

                    CHECK (
                        onboarding_completed IN (0, 1)
                    )
            )
        """)

        # Atualizar bancos criados anteriormente

        columns = {
            row[1]
            for row in db.execute(
                "PRAGMA table_info(app_settings)"
            )
        }

        if "onboarding_completed" not in columns:

            db.execute("""
                ALTER TABLE app_settings

                ADD COLUMN onboarding_completed
                    INTEGER NOT NULL DEFAULT 0

                    CHECK (
                        onboarding_completed IN (0, 1)
                    )
            """)

        db.execute("""
            INSERT OR IGNORE INTO app_settings (id)
            VALUES (1)
        """)


# ==========================
# BUSCAR CONFIGURAÇÕES
# ==========================

def get_settings():

    with closing(get_connection()) as db:

        result = db.execute("""
            SELECT
                display_name,
                daily_goal_minutes,
                onboarding_completed

            FROM app_settings

            WHERE id = 1
        """).fetchone()

        if result is None:
            return {
                "display_name": "",
                "daily_goal_minutes": DEFAULT_GOAL,
                "onboarding_completed": 0,
            }

        return dict(result)


# ==========================
# VALIDAR NOME
# ==========================

def _has_forbidden_control_chars(text):
    import unicodedata
    for ch in text:
        cat = unicodedata.category(ch)
        if cat == "Cc" or (cat == "Cf" and ch not in ("\u200d", "\ufe0e", "\ufe0f")):
            return True
    return False


def validate_name(name):

    if not isinstance(name, str):

        raise ValueError(
            "O nome deve ser um texto válido."
        )

    name = " ".join(name.split())

    if _has_forbidden_control_chars(name):

        raise ValueError(
            "O nome contém caracteres inválidos."
        )

    if len(name) > 40:

        raise ValueError(
            "O nome deve ter até 40 caracteres."
        )

    return name


# ==========================
# VALIDAR META
# ==========================

def validate_goal(minutes):

    if (
        type(minutes) is not int
        or not MIN_GOAL <= minutes <= MAX_GOAL
        or minutes % 15 != 0
    ):

        raise ValueError(
            "Escolha uma meta entre "
            "15 minutos e 8 horas, "
            "em intervalos de 15 minutos."
        )

    return minutes


# ==========================
# SALVAR NOME
# ==========================

def save_name(name):

    name = validate_name(name)

    with closing(get_connection()) as db, db:

        db.execute("""
            UPDATE app_settings

            SET display_name = ?

            WHERE id = 1
        """, (name,))


# ==========================
# SALVAR META DIÁRIA
# ==========================

def save_daily_goal(minutes):

    minutes = validate_goal(minutes)

    with closing(get_connection()) as db, db:

        db.execute("""
            UPDATE app_settings

            SET daily_goal_minutes = ?

            WHERE id = 1
        """, (minutes,))


# ==========================
# VERIFICAR ONBOARDING
# ==========================

def is_onboarding_completed():

    settings = get_settings()

    return bool(
        settings["onboarding_completed"]
    )


# ==========================
# FINALIZAR ONBOARDING
# ==========================

def complete_onboarding(name, minutes):

    name = validate_name(name)

    minutes = validate_goal(minutes)

    with closing(get_connection()) as db, db:

        db.execute("""
            UPDATE app_settings

            SET display_name = ?,
                daily_goal_minutes = ?,
                onboarding_completed = 1

            WHERE id = 1

        """, (
            name,
            minutes,
        ))


# ==========================
# PULAR ONBOARDING
# ==========================

def skip_onboarding():

    with closing(get_connection()) as db, db:

        db.execute("""
            UPDATE app_settings

            SET onboarding_completed = 1

            WHERE id = 1
        """)
