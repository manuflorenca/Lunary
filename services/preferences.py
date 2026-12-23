
from contextlib import closing

from services.database import get_connection


# Configurações padrão

DEFAULTS = {
    "focus": 25,
    "continuous": 60,
    "short": 5,
    "long": 15,
    "cycles": 4,

    "sound": 1,
    "vibration": 0,
    "visual_alerts": 1,
    "keep_awake": 0,
}


# Limites permitidos

LIMITS = {
    "focus": (1, 90),
    "continuous": (1, 240),
    "short": (1, 30),
    "long": (1, 60),
    "cycles": (1, 8),

    "sound": (0, 1),
    "vibration": (0, 1),
    "visual_alerts": (0, 1),
    "keep_awake": (0, 1),
}


# ==========================
# INICIALIZAR PREFERÊNCIAS
# ==========================

def init_preferences():

    with closing(get_connection()) as db, db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS
            app_preferences (
                key TEXT PRIMARY KEY,
                value INTEGER NOT NULL
            )
        """)

        db.executemany("""
            INSERT OR IGNORE INTO app_preferences
            (key, value)

            VALUES (?, ?)

        """, DEFAULTS.items())


# ==========================
# BUSCAR PREFERÊNCIAS
# ==========================

def get_preferences():

    preferences = DEFAULTS.copy()

    with closing(get_connection()) as db:

        rows = db.execute("""
            SELECT key, value
            FROM app_preferences
        """).fetchall()

        for row in rows:

            key = row["key"]
            value = row["value"]

            if key in LIMITS:

                minimum, maximum = LIMITS[key]

                if type(value) is int and minimum <= value <= maximum:

                    preferences[key] = value

    return preferences


# ==========================
# SALVAR PREFERÊNCIA
# ==========================

def save_preference(key, value):

    if key not in LIMITS:

        raise ValueError(
            "Preferência desconhecida."
        )

    if type(value) is not int:

        raise ValueError(
            "Valor inválido."
        )

    minimum, maximum = LIMITS[key]

    if not minimum <= value <= maximum:

        raise ValueError(
            "Valor fora do limite permitido."
        )

    with closing(get_connection()) as db, db:

        db.execute("""
            INSERT INTO app_preferences
                (key, value)

            VALUES (?, ?)

            ON CONFLICT(key)
            DO UPDATE SET value = excluded.value

        """, (key, value))
