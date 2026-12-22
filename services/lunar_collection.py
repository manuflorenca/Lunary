"""Direitos permanentes. As chaves nunca dependem da tradução nem da ordem da grade."""
from contextlib import closing
from datetime import date


ACCESSORY_BADGES = dict(bow='moon', glasses='star', hat='bloom_25', scarf='stellar', crown='trophy')
TITLES = {
    'paw': 'Aprendiz Lunar', 'first_focus': 'Companheiro da Luna',
    'constellation': 'Guardião das Estrelas', 'explorer_5': 'Explorador de Constelações',
    'master_25': 'Mestre do Foco', 'journey_1000': 'Lenda do Universo Lunary',
    'festival_demo': 'Luz do Festival',
}


def initialize(db):
    legacy = not db.execute("SELECT 1 FROM sqlite_master WHERE name='lunar_awards'").fetchone()
    db.execute("""CREATE TABLE IF NOT EXISTS lunar_awards (
        badge TEXT PRIMARY KEY, recognized TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS lunar_profile (
        id INTEGER PRIMARY KEY CHECK(id=1), title TEXT NOT NULL)""")

    if legacy:
        # A versão anterior contava linhas, inclusive partes salvas após meia-noite.
        count = db.execute('SELECT COUNT(*) FROM study_sessions').fetchone()[0]
        grant(db, [key for key, n in [('paw', 1), ('steps_10', 10), ('shower_100', 100)]
                   if count >= n], date.today())


def grant(db, keys, today):
    db.executemany('INSERT OR IGNORE INTO lunar_awards VALUES (?,?)',
                   ((key, today.isoformat()) for key in keys))


def owned(db):
    return dict(db.execute('SELECT badge, recognized FROM lunar_awards ORDER BY rowid'))


def title_id(db):
    row = db.execute('SELECT title FROM lunar_profile WHERE id=1').fetchone()
    return row[0] if row else ''


def equip_title(key):
    from services.database import get_connection
    with closing(get_connection()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if key != '' and (key not in TITLES or key not in owned(db)):
            raise ValueError('Título indisponível.')
        db.execute('INSERT OR REPLACE INTO lunar_profile VALUES (1,?)', (key,))


def export_collection(db):
    return dict(awards=owned(db), title=title_id(db))


MAX_AWARDS = 5000


def validate_collection(data):
    from services.universe import valid_key
    if not isinstance(data, dict) or set(data) != {'awards', 'title'}:
        raise ValueError
    awards, title = data['awards'], data['title']
    if not isinstance(awards, dict) or not isinstance(title, str):
        raise ValueError
    if len(awards) > MAX_AWARDS:
        raise ValueError
    if title and (title not in TITLES or title not in awards):
        raise ValueError
    for key, day in awards.items():
        if not isinstance(key, str) or not isinstance(day, str):
            raise ValueError
        if not valid_key(key):
            raise ValueError
        try:
            if date.fromisoformat(day).isoformat() != day:
                raise ValueError
        except ValueError:
            raise ValueError from None
    return data


def restore(db, data):
    # A restauração não revoga prêmios locais. Backups antigos não mudam o título.
    db.executemany('INSERT OR IGNORE INTO lunar_awards VALUES (?,?)', data['awards'].items())
    db.execute('INSERT OR REPLACE INTO lunar_profile VALUES (1,?)', (data['title'],))
