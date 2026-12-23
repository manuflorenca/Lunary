
from contextlib import closing
from datetime import date, timedelta
from calendar import Calendar, monthrange
from collections import defaultdict

from services.database import get_connection, get_daily_totals
from services.history import (
    get_history_sessions,
    session_end,
)


# ==========================
# FORMATAR DURAÇÃO
# ==========================

def duration_label(seconds):

    hours, remainder = divmod(
        max(0, int(seconds)), 3600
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

    upper = min(end, today)
    values = [0] * len(labels)
    subjects = defaultdict(int)
    count = 0

    if period == "Dia":
        sessions = get_history_sessions(start, upper)
        for session in sessions:
            try:
                study_day = date.fromisoformat(session["study_date"])
                duration = max(0, int(session["duration"]))
            except (ValueError, TypeError):
                continue
            if not (start <= study_day <= upper):
                continue
            # Utilizar o horário real de encerramento
            index = session_end(session).hour // 4
            values[index] += duration
            subjects[session["subject"]] += duration
            count += 1
    else:
        with closing(get_connection()) as db:
            rows = db.execute("""
                SELECT study_date, subject, SUM(duration), COUNT(*)
                FROM study_sessions
                WHERE study_date BETWEEN ? AND ?
                GROUP BY study_date, subject
            """, (start.isoformat(), upper.isoformat())).fetchall()
        for day_iso, subject, duration, row_count in rows:
            try:
                study_day = date.fromisoformat(day_iso)
                dur = max(0, int(duration))
            except (ValueError, TypeError):
                continue
            if not (start <= study_day <= upper):
                continue
            if period == "Semana":
                index = (study_day - start).days
            elif period == "Mês":
                index = (study_day.day - 1) // 7
            else:
                index = study_day.month - 1
            if 0 <= index < len(values):
                values[index] += dur
                subjects[subject] += dur
                count += int(row_count)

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


def activity_weeks(today):
    """12 semanas desde segunda-feira. None indica dias futuros."""
    start = today - timedelta(days=today.weekday() + 11 * 7)
    totals = get_daily_totals(start, today)
    weeks = []
    for week in range(12):
        monday = start + timedelta(weeks=week)
        days = [monday + timedelta(days=i) for i in range(7)]
        weeks.append([(day, totals.get(day.isoformat(), 0) if day <= today else None)
                      for day in days])
    return weeks


def month_activity(month, today):
    """Semanas de segunda a domingo. Datas externas e futuras não têm total."""
    year, number = month.year, month.month
    start = date(year, number, 1)
    end = date(year, number, monthrange(year, number)[1])
    totals = get_daily_totals(start, min(today, end)) if start <= today else {}
    return [
        [(day, totals.get(day.isoformat(), 0) if day and day <= today else None)
         for day in (date(year, number, value) if value else None for value in week)]
        for week in Calendar().monthdayscalendar(year, number)
    ]


def activity_level(seconds):
    if not seconds:
        return 0
    return 1 + sum(seconds >= threshold for threshold in (1800, 3600, 7200))


def exact_duration(seconds):
    seconds = max(0, int(seconds))
    label = duration_label(seconds)
    return f"{label} {seconds % 60:02d}s" if seconds >= 3600 and seconds % 60 else label
