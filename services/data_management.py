"""Explicit local reset operations; SQLite and file updates share a durable journal."""
import json
import sqlite3
import uuid
from contextlib import closing
from datetime import date

from services import backup
from services.database import get_connection
from services.preferences import DEFAULTS as PREFERENCE_DEFAULTS
from services.settings import DEFAULT_GOAL
from services.subjects import DEFAULTS as SUBJECT_DEFAULTS, PALETTE, normalize, now

RESET_SUCCESS = 'Configurações padrão restauradas.'
DELETE_SUCCESS = 'Dados locais apagados com sucesso.'
INCOMPLETE = 'Alteração incompleta. Reinicie o Lunary para concluir com segurança.'
DELETE_PHRASES = ('APAGAR', 'DELETE')


def manage_data(operation, *, study_active, confirmation=''):
    if operation not in ('reset', 'delete'):
        raise ValueError('Operação inválida.')
    if operation == 'delete' and confirmation.strip() not in DELETE_PHRASES:
        raise ValueError('Digite a palavra de confirmação para apagar os dados.')
    if study_active:
        raise ValueError('Encerre o estudo em andamento antes de alterar seus dados.')
    if backup.PENDING.exists() or backup.PROCESSING.exists() or backup.restore_incomplete():
        raise ValueError('Já existe uma restauração pendente. Reinicie o Lunary.')
    with closing(get_connection()) as db, db:
        db.execute('PRAGMA secure_delete=ON')
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM study_recovery LIMIT 1').fetchone():
            raise ValueError('Encerre o estudo em andamento antes de alterar seus dados.')
        if db.execute('SELECT 1 FROM backup_restore_journal LIMIT 1').fetchone():
            raise ValueError('Já existe uma restauração pendente. Reinicie o Lunary.')
        # Reset preserves identity, language, history, subjects, equipped accessory
        # and Luna's first-seen date. Full deletion clears them all.
        files = {name: None for name in backup.FILES}
        if operation == 'reset':
            try:
                lang = (backup.FOLDER / 'language.txt').read_text(encoding='utf-8').strip()
                if lang in ('pt-BR', 'en'):
                    files['language.txt'] = lang + '\n'
            except FileNotFoundError:
                pass
            first = date.today().isoformat()
            try:
                mood = json.loads((backup.FOLDER / 'luna_mood.json').read_text(encoding='utf-8'))
                first = min(date.fromisoformat(mood['first_seen']), date.today()).isoformat()
            except (FileNotFoundError, ValueError, KeyError, TypeError):
                pass
            files['luna_mood.json'] = json.dumps({'first_seen': first, 'gentle': False})
            db.execute('UPDATE app_settings SET daily_goal_minutes=? WHERE id=1', (DEFAULT_GOAL,))
        else:
            for table in ('study_sessions', 'study_recovery', 'subjects', 'profile_photo', 'lunar_awards', 'lunar_profile'):
                db.execute(f'DELETE FROM {table}')
            db.execute('UPDATE app_settings SET display_name=?, daily_goal_minutes=?, onboarding_completed=0 WHERE id=1', ('', DEFAULT_GOAL))
            db.execute("UPDATE luna_wardrobe SET equipped='original' WHERE id=1")
            for index, name in enumerate(SUBJECT_DEFAULTS):
                stamp = now()
                db.execute('INSERT INTO subjects (id,name,name_key,color,active,created_at,updated_at) VALUES (?,?,?,?,1,?,?)',
                           (str(uuid.uuid4()), name, normalize(name), PALETTE[index % len(PALETTE)], stamp, stamp))
        db.execute('DELETE FROM app_preferences')
        db.executemany('INSERT INTO app_preferences (key,value) VALUES (?,?)', PREFERENCE_DEFAULTS.items())
        backup.validate_extras(dict(files, photo=None))
        files['_operation'] = operation
        db.execute('INSERT INTO backup_restore_journal VALUES (1,?)', (json.dumps(files),))
    # The journal remains if a file operation fails. Startup completes it before UI.
    try:
        return backup.finish_restore_files()
    except (OSError, ValueError, sqlite3.Error):
        print('Lunary: falha ao concluir a alteração de dados locais.')
        return INCOMPLETE
