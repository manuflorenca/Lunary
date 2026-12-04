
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

        db.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                id INTEGER PRIMARY KEY CHECK(id = 1),

                display_name TEXT NOT NULL DEFAULT '',

                daily_goal_minutes INTEGER NOT NULL
                    DEFAULT 240

                    CHECK (
                        daily_goal_minutes BETWEEN 15 AND 480
                        AND daily_goal_minutes % 15 = 0
                    )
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
                daily_goal_minutes

            FROM app_settings

            WHERE id = 1
        """).fetchone()

        return dict(result)


# ==========================
# SALVAR NOME
# ==========================

def save_name(name):

    name = " ".join(name.split())

    if len(name) > 40:

        raise ValueError(
            "O nome deve ter até 40 caracteres."
        )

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

    if (
        not isinstance(minutes, int)
        or not MIN_GOAL <= minutes <= MAX_GOAL
        or minutes % 15 != 0
    ):

        raise ValueError(
            "Escolha uma meta entre "
            "15 minutos e 8 horas, "
            "em intervalos de 15 minutos."
        )

    with closing(get_connection()) as db, db:

        db.execute("""
            UPDATE app_settings

            SET daily_goal_minutes = ?

            WHERE id = 1
        """, (minutes,))
