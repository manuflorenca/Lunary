
from datetime import date, timedelta
from calendar import monthrange
from collections import defaultdict

from services.history import (
    get_history_sessions,
    session_end,
)


# ==========================
# FORMATAR DURAÇÃO
# ==========================

def duration_label(seconds):

    hours, remainder = divmod(
        int(seconds), 3600
    )

    minutes, seconds = divmod(
        remainder, 60
    )

    if hours:

        return f"{hours}h {minutes:02d}m"

    if minutes:

        if seconds:

            return f"{minutes}m {seconds:02d}s"

        return f"{minutes}m"

    return f"{seconds}s"


# ==========================
# CALCULAR ESTATÍSTICAS
# ==========================

def get_statistics(period="Semana"):

    today = date.today()

    # DIA

    if period == "Dia":

        start = today
        end = today

        labels = [
            "00–04",
            "04–08",
            "08–12",
            "12–16",
            "16–20",
            "20–24",
        ]

    # SEMANA

    elif period == "Semana":

        start = today - timedelta(
            days=today.weekday()
        )

        end = start + timedelta(days=6)

        labels = [
            "Seg",
            "Ter",
            "Qua",
            "Qui",
            "Sex",
            "Sáb",
            "Dom",
        ]

    # MÊS

    elif period == "Mês":

        days = monthrange(
            today.year,
            today.month,
        )[1]

        start = today.replace(day=1)

        end = today.replace(day=days)

        labels = [

            f"{day}–{min(day + 6, days)}"

            for day in range(1, days + 1, 7)
        ]

    # ANO

    elif period == "Ano":

        start = today.replace(
            month=1,
            day=1,
        )

        end = today.replace(
            month=12,
            day=31,
        )

        labels = [
            "Jan",
            "Fev",
            "Mar",
            "Abr",
            "Mai",
            "Jun",
            "Jul",
            "Ago",
            "Set",
            "Out",
            "Nov",
            "Dez",
        ]

    else:

        raise ValueError(
            "Período inválido"
        )

    # ==========================
    # PROCESSAR SESSÕES
    # ==========================

    sessions = get_history_sessions(start, min(end, today))

    values = [0] * len(labels)

    subjects = defaultdict(int)

    count = 0

    for session in sessions:

        study_day = date.fromisoformat(
            session["study_date"]
        )

        if not (
            start <= study_day <= min(end, today)
        ):

            continue

        duration = int(
            session["duration"]
        )

        # Utilizar o horário real de encerramento

        if period == "Dia":

            end_time = session_end(session)

            index = end_time.hour // 4

        elif period == "Semana":

            index = (
                study_day - start
            ).days

        elif period == "Mês":

            index = (
                study_day.day - 1
            ) // 7

        else:

            index = study_day.month - 1

        values[index] += duration

        subjects[
            session["subject"]
        ] += duration

        count += 1

    # ==========================
    # ORGANIZAR MATÉRIAS
    # ==========================

    sorted_subjects = sorted(
        subjects.items(),

        key=lambda item: item[1],

        reverse=True,
    )

    # ==========================
    # RETORNAR RESULTADOS
    # ==========================

    return {

        "labels": labels,

        "values": values,

        "total": sum(values),

        "count": count,

        "subjects": sorted_subjects,

        "start": start,

        "end": end,
    }
