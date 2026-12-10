"""Measure production services in a disposable SQLite database."""
import os
import sys
import tempfile
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def run():
    from services import achievements, backup, database, history, preferences, settings, statistics, subjects, wardrobe

    database.init_db()
    subjects.init_subjects()
    subject = subjects.list_subjects()[0]["name"]
    settings.init_settings()
    preferences.init_preferences()
    wardrobe.init_wardrobe()
    history.ensure_history_schema()
    previous = 0
    for size in (1000, 10000, 100000):
        with closing(database.get_connection()) as db, db:
            for i in range(previous, size):
                day = (date.today() - timedelta(days=i % 365)).isoformat()
                stamp = day + 'T12:00:00+00:00'
                db.execute("INSERT INTO study_sessions VALUES (?,?,?,?,?,?,?,?,?)",
                           (str(i), subject, 60, "Pomodoro", 1, day, stamp, stamp, stamp))
        previous = size
        for name, action in [
            ("histórico", lambda: history.get_history_page(0)),
            ("matéria", lambda: history.get_history_page(0, filter_subject=True, subject=subject)),
            ("estatísticas/gráfico", statistics.get_statistics),
            ("conquistas/início", achievements.get_achievements),
            ("totais diários", database.get_daily_totals),
            ("resumo humor", lambda: database.get_mood_totals(date.today())),
            ("backup", backup.export_backup),
        ]:
            start = perf_counter()
            try:
                result = action()
            except ValueError as exc:
                print(size, name, str(exc))
                continue
            print(size, name, round((perf_counter()-start)*1000, 2), flush=True)
            if name == "backup":
                print(size, "backup_bytes", len(result))
                start = perf_counter()
                backup.stage_restore(result)
                backup.apply_pending_restore()
                print(size, "restauração", round((perf_counter()-start)*1000, 2), flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as storage:
        os.environ["FLET_APP_STORAGE_DATA"] = storage
        run()
