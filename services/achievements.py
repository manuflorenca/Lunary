
from datetime import date, timedelta

from contextlib import closing

from services.database import get_connection


# ==========================
# FASES LUNARES
# ==========================

LEVELS = [
    {"name": "Lua nova", "hours": 0, "moon": "🌑"},
    {"name": "Lua crescente", "hours": 10, "moon": "🌒"},
    {"name": "Quarto crescente", "hours": 25, "moon": "🌓"},
    {"name": "Lua gibosa", "hours": 50, "moon": "🌔"},
    {"name": "Lua cheia", "hours": 100, "moon": "🌕"},
]


# ==========================
# MAIOR SEQUÊNCIA DE ESTUDOS
# ==========================

def longest_streak(days):

    best = 0
    current = 0
    previous = None

    for day in sorted(set(days)):

        if (
            previous is not None
            and day - previous == timedelta(days=1)
        ):

            current += 1

        else:

            current = 1

        best = max(best, current)

        previous = day

    return best


# ==========================
# CALCULAR CONQUISTAS
# ==========================

def _field(record, key, default=None):
    if record is None:
        return default
    if hasattr(record, "get"):
        return record.get(key, default)
    try:
        return record[key]
    except (KeyError, IndexError, TypeError):
        return default


def calculate_achievements(sessions):

    total = max(0, sum(
        max(0, int(_field(s, "duration") or 0)) for s in sessions
    ))

    count = len(sessions)

    days = []
    for s in sessions:
        try:
            days.append(date.fromisoformat(_field(s, "study_date")))
        except (ValueError, TypeError, KeyError):
            continue

    streak = longest_streak(days)

    subjects = len({
        subj.strip().casefold()
        for s in sessions
        for subj in (_field(s, "subject"),)
        if isinstance(subj, str) and subj.strip()
    })

    pomodoros = sum(
        1 for s in sessions

        if _field(s, "mode") == "Pomodoro"
        and _field(s, "completed") == 1
    )

    return _journey(total, count, streak, subjects, pomodoros)


def _journey(total, count, streak, subjects, pomodoros):
    total = max(0, int(total or 0))
    # Identificar nível atual

    level_index = max(
        i for i, level in enumerate(LEVELS)

        if total >= level["hours"] * 3600
    )

    level = LEVELS[level_index]

    next_level = (
        LEVELS[level_index + 1]

        if level_index + 1 < len(LEVELS)

        else None
    )

    # Progresso até o próximo nível

    if next_level:

        lower = level["hours"] * 3600

        upper = next_level["hours"] * 3600

        progress = (
            (total - lower) / (upper - lower)
        )

        remaining = upper - total

    else:

        progress = 1.0
        remaining = 0

    # Definir conquistas

    badges = [

        (
            "Primeiros passos",
            "Primeira sessão",
            "🐾",
            count,
            1,
        ),

        (
            "Ao luar",
            "1 hora estudada",
            "🌙",
            total,
            3600,
        ),

        (
            "Constelação",
            "7 dias consecutivos",
            "✨",
            streak,
            7,
        ),

        (
            "Mente curiosa",
            "3 matérias estudadas",
            "📚",
            subjects,
            3,
        ),

        (
            "Ritual de foco",
            "5 focos Pomodoro completos",
            "⏱",
            pomodoros,
            5,
        ),

        (
            "Rotina constante",
            "3 dias consecutivos",
            "📅",
            streak,
            3,
        ),

        (
            "Estudante dedicada",
            "10 horas estudadas",
            "⭐",
            total,
            36000,
        ),

        (
            "Primeiro foco",
            "1 foco Pomodoro completo",
            "⏱",
            pomodoros,
            1,
        ),

        (
            "Estrela lunar",
            "50 horas estudadas",
            "🌟",
            total,
            180000,
        ),

        (
            "Brilho lunar",
            "100 horas estudadas",
            "🏆",
            total,
            360000,
        ),
        ('Pequenos passos', '10 sessões de estudo', '🐾', count, 10),
        ('Florescendo', '25 horas estudadas', '🌷', total, 90000),
        ('Órbita constante', '14 dias consecutivos', '🪐', streak, 14),
        ('Universo de dedicação', '30 dias consecutivos', '🌌', streak, 30),
        ('Mestre do tempo', '25 focos Pomodoro completos', '⏳', pomodoros, 25),
        ('Exploradora do saber', '5 matérias estudadas', '📖', subjects, 5),
        ('Chuva de estrelas', '100 sessões de estudo', '☄️', count, 100),
        ('Além da Lua', '250 horas estudadas', '💫', total, 900000),
        ('Horizontes infinitos', '500 horas estudadas', '🔭', total, 1800000),
        ('Uma jornada lunar', '1.000 horas estudadas', '🌙', total, 3600000),
    ]

    return {

        "total": total,

        "level_index": level_index,

        "level": level,

        "next_level": next_level,

        "progress": progress,

        "remaining": remaining,

        "streak": streak,

        "badges": [

            {
                "name": name,
                "description": description,
                "icon": icon,
                "value": value,
                "target": target,
                "unlocked": value >= target,
            }

            for name, description, icon,
                value, target in badges
        ],
    }


# ==========================
# CONSULTAR BANCO DE DADOS
# ==========================

def get_achievements():

    with closing(get_connection()) as db:
        db.execute("BEGIN")
        count, pomodoros = db.execute("""
            SELECT COUNT(*), COUNT(CASE WHEN mode='Pomodoro' AND completed=1 THEN 1 END)
            FROM study_sessions
        """).fetchone()
        # Os totais e datas pertencem ao mesmo snapshot que os contadores.
        daily = db.execute("SELECT study_date, SUM(duration) FROM study_sessions GROUP BY study_date")
        days = []
        total = 0
        for day, duration in daily:
            try:
                days.append(date.fromisoformat(day))
            except (ValueError, TypeError):
                continue
            total += max(0, int(duration or 0))
        subjects = {row[0].strip().casefold() for row in
                    db.execute("SELECT DISTINCT subject FROM study_sessions")
                    if isinstance(row[0], str) and row[0].strip()}
    return _journey(total, count, longest_streak(days), len(subjects), pomodoros)
