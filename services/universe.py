"""Insígnias e missões locais. Só o histórico consolidado soma tempo e focos."""
import uuid
from calendar import monthrange
from collections import defaultdict
from contextlib import closing
from datetime import date, timedelta

from services.achievement_art import BADGE_ART
from services.achievements import _journey, longest_streak
from services.database import get_connection
from services.lunar_collection import ACCESSORY_BADGES, TITLES, grant, owned, title_id
from services.wardrobe import ACCESSORIES

RARITIES = ('Comum', 'Incomum', 'Rara', 'Épica', 'Lendária', 'Celestial')
# IDs originais do Lunary, com critérios da mesma função usada pela API legada.
STYLE = {
    'paw': (0, 'front'), 'moon': (1, 'bow'), 'constellation': (2, 'esperancosa'),
    'book': (1, 'studying'), 'timer': (1, 'celebrating'), 'trophy': (4, 'crown'),
    'calendar': (1, 'front'), 'star': (2, 'glasses'), 'first_focus': (0, 'studying'),
    'stellar': (4, 'scarf'), 'steps_10': (1, 'celebrating'), 'bloom_25': (3, 'hat'),
    'orbit_14': (3, 'sleeping'), 'universe_30': (4, 'celebrating'),
    'master_25': (3, 'glasses'), 'explorer_5': (2, 'hat'), 'shower_100': (4, 'front'),
    'beyond_250': (5, 'celebrating'), 'horizons_500': (5, 'esperancosa'),
    'journey_1000': (5, 'crown'),
}
# ID, nome, critério, categoria, raridade, pose, métrica, alvo
EXTRA = (
    ('start', 'Pequeno começo', 'Acumule 10 minutos', 'Estudo', 0, 'esperancosa', 'seconds', 600),
    ('hours5', 'Órbita azul', 'Acumule 5 horas', 'Estudo', 2, 'sleeping', 'seconds', 18000),
    ('days3', 'Céu iluminado', 'Estude em 3 dias diferentes', 'Rotina', 0, 'bow', 'days', 3),
    ('days7', 'Constelação crescente', 'Estude em 7 dias diferentes', 'Rotina', 1, 'sleeping', 'days', 7),
    ('focus20', 'Pulso lunar', 'Complete 20 focos Pomodoro', 'Foco', 2, 'studying', 'focus', 20),
    ('cycle', 'Volta completa', 'Complete um ciclo Pomodoro sem pular etapas, incluindo o descanso final',
     'Foco', 2, 'celebrating', 'cycle', 1),
    ('long', 'Imersão lunar', 'Registre 1 hora em uma única sessão', 'Foco', 2, 'glasses', 'long', 3600),
    ('free', 'Voo livre', 'Salve um estudo no modo Livre', 'Exploração', 0, 'front', 'Livre', 1),
    ('goal', 'Na medida', 'Alcance a meta diária atual em um dia', 'Rotina', 1, 'bow', 'best', None),
    ('outfit', 'Estilo da Luna', 'Equipe um acessório diferente da coleira original',
     'Exploração', 1, 'scarf', 'outfit', 1),
    ('manual', 'Diário lunar', 'Adicione um estudo manualmente', 'Exploração', 0, 'studying', 'Manual', 1),
    ('modes', 'Novos caminhos', 'Estude em Livre, Contínuo e Pomodoro', 'Exploração', 2, 'hat', 'modes', 3),
)
SEASONS = {
    'festival_demo': dict(enabled=False, name='Festival das Estrelas',
                          start=date(2027, 7, 1), end=date(2027, 7, 14),
                          badge='Luar de festa', target=3600, rank=3, pose='crown'),
}
MISSIONS = {
    'week': (
        ('seconds', 'Passos na Lua', 'Estude 180 minutos', 10800, 'Fragmento de luar', 'studying'),
        ('days', 'Quatro amanheceres', 'Estude em 4 dias diferentes', 4, 'Estrela de menta', 'front'),
        ('focus', 'Ritmo de foco', 'Complete 4 focos Pomodoro', 4, 'Cristal de foco', 'glasses'),
    ),
    'month': (
        ('seconds', 'Viagem lunar', 'Estude 15 horas', 54000, 'Lua de ouro', 'hat'),
        ('days', 'Mapa do céu', 'Estude em 12 dias diferentes', 12, 'Mapa estelar', 'celebrating'),
        ('weeks', 'Entre órbitas', 'Estude em 4 semanas diferentes', 4, 'Aurora lunar', 'sleeping'),
    ),
}
REWARDS = {ACCESSORY_BADGES[a['id']]: a['name'] for a in ACCESSORIES if a['id'] in ACCESSORY_BADGES}


def start_of(day, scope):
    return day.replace(day=1) if scope == 'month' else day - timedelta(days=day.weekday())


def end_of(start, scope):
    if scope == 'week':
        return start + timedelta(days=min(6, (date.max-start).days))
    return start.replace(day=monthrange(start.year, start.month)[1])


def valid_key(key):
    if not isinstance(key, str):
        return False
    if key in {'item_' + item for item in ACCESSORY_BADGES}:
        return True
    if key in STYLE or key in SEASONS or any(key == row[0] for row in EXTRA):
        return True
    parts = key.split(':')
    if len(parts) != 3:
        return False
    scope, raw, metric = parts
    try:
        start = date.fromisoformat(raw)
    except ValueError:
        return False
    return (scope in MISSIONS and start.isoformat() == raw and start_of(start, scope) == start
            and any(metric == row[0] for row in MISSIONS[scope]))


def missions(daily, today, rights):
    periods = defaultdict(lambda: dict(seconds=0, days=0, focus=0, weeks=set()))
    current = {scope: start_of(today, scope) for scope in MISSIONS}
    for scope, start in current.items():
        periods[scope, start]
    for day, (seconds, focus) in daily.items():
        if day > today:
            continue
        for scope in MISSIONS:
            totals = periods[scope, start_of(day, scope)]
            totals['seconds'] += seconds
            totals['days'] += 1
            totals['focus'] += focus
            totals['weeks'].add(start_of(day, 'week'))
    for key in rights:
        if isinstance(key, str) and ':' in key:
            parts = key.split(':')
            if len(parts) != 3:
                continue
            scope, raw, _ = parts
            if scope not in MISSIONS:
                continue
            try:
                periods[scope, date.fromisoformat(raw)]
            except ValueError:
                continue
    result = dict(week=[], month=[], history=[])
    for (scope, start), totals in sorted(periods.items(), key=lambda pair: pair[0][1], reverse=True):
        totals['weeks'] = len(totals['weeks'])
        for metric, name, desc, target, reward, pose in MISSIONS[scope]:
            key = f'{scope}:{start}:{metric}'
            value = totals[metric]
            active = start == current[scope]
            if active or (start < current[scope] and (value >= target or key in rights)):
                result[scope if active else 'history'].append(dict(
                    id=key, name=name, description=desc, value=value, target=target,
                    unit='tempo' if metric == 'seconds' else '', reward=reward, pose=pose,
                    rank=1 if scope == 'week' else 3, start=start, end=end_of(start, scope)))
    return result


def session_metrics(db, count=None, longest=None):
    """daily_parts grava a raiz e os segmentos UUID5 contíguos na mesma transação."""
    if count is None or longest is None:
        count, longest = db.execute('SELECT COUNT(*), COALESCE(MAX(duration),0) FROM study_sessions').fetchone()
    # Nunca unir pela proximidade dos horários. Validar o vínculo do diário.
    parts = db.execute("""SELECT rowid,id,study_date,duration FROM study_sessions
                          WHERE substr(id,15,1)='5' ORDER BY rowid""")
    previous = None
    for rowid, key, day, seconds in parts:
        if not isinstance(day, str):
            continue
        if previous != rowid - 1:
            parent = db.execute('SELECT id,duration FROM study_sessions WHERE rowid < ? ORDER BY rowid DESC LIMIT 1',
                                (rowid,)).fetchone()
            if not parent:
                continue
            try:
                root = uuid.UUID(parent[0])
            except (ValueError, TypeError):
                continue
            combined = parent[1]
        if key == str(uuid.uuid5(root, day)):
            previous = rowid
            combined += seconds
            count -= 1
            longest = max(longest, combined)
    return count, longest


def evaluate(db, today):
    daily = {}
    raw_count = 0
    raw_longest = 0
    for day, seconds, focus_cnt, day_cnt, day_max in db.execute("""
        SELECT study_date, SUM(duration), SUM(mode='Pomodoro' AND completed=1),
               COUNT(*), COALESCE(MAX(duration), 0)
        FROM study_sessions GROUP BY study_date"""):
        try:
            parsed_day = date.fromisoformat(day)
        except (ValueError, TypeError):
            continue
        dur = max(0, int(seconds or 0))
        daily[parsed_day] = (dur, int(focus_cnt or 0))
        raw_count += int(day_cnt or 0)
        if int(day_max or 0) > raw_longest:
            raw_longest = int(day_max or 0)
    modes = {mode for mode, in db.execute('SELECT DISTINCT mode FROM study_sessions') if isinstance(mode, str)}
    subjects = {s.strip().casefold() for s, in db.execute('SELECT DISTINCT subject FROM study_sessions') if isinstance(s, str) and s.strip()}
    count, longest = session_metrics(db, raw_count, raw_longest)
    goal_row = db.execute('SELECT daily_goal_minutes FROM app_settings WHERE id=1').fetchone()
    goal = max(1, int(goal_row[0]) if goal_row and goal_row[0] is not None else 240) * 60
    outfit_row = db.execute('SELECT equipped FROM luna_wardrobe WHERE id=1').fetchone()
    outfit = outfit_row[0] if outfit_row else 'original'
    rights = owned(db)
    total = sum(s for s, _ in daily.values())
    focus = sum(n for _, n in daily.values())
    journey = _journey(total, count, longest_streak(daily), len(subjects), focus)
    metrics = dict(seconds=total, days=len(daily), focus=focus, long=longest,
                   best=max((s for s, _ in daily.values()), default=0),
                   outfit=int(outfit in ACCESSORY_BADGES), cycle=0,
                   modes=len(modes & {'Livre', 'Contínuo', 'Pomodoro'}),
                   Livre=int('Livre' in modes), Manual=int('Manual' in modes))
    badges = journey['badges']
    for b in badges:
        key, category, unit = BADGE_ART[b['name']]
        rank, pose = STYLE[key]
        b.update(id=key, category=category, unit=unit, rank=rank, pose=pose)
    for key, name, desc, category, rank, pose, metric, target in EXTRA:
        badges.append(dict(id=key, name=name, description=desc, category=category, rank=rank,
                           pose=pose, value=metrics[metric], target=target or goal,
                           unit='tempo' if metric in ('seconds', 'long', 'best') else ''))
    for key, event in SEASONS.items():
        active = event['enabled'] and event['start'] <= today <= event['end']
        if active or key in rights:
            value = sum(s for day, (s, _) in daily.items() if event['start'] <= day <= min(today, event['end']))
            badges.append(dict(id=key, name=event['badge'], category='Sazonais', rank=event['rank'],
                               pose=event['pose'], value=value, target=event['target'], unit='tempo',
                               description=event['name'], start=event['start'], end=event['end']))
    for b in badges:
        b.update(rarity=RARITIES[b['rank']], reward=TITLES.get(b['id']) or REWARDS.get(b['id']))
    groups = missions(daily, today, rights)
    entries = badges + groups['week'] + groups['month'] + groups['history']
    new = [b['id'] for b in entries if b['value'] >= b['target'] and b['id'] not in rights]
    if outfit in ACCESSORY_BADGES and 'item_' + outfit not in rights:
        new.append('item_' + outfit)
    if new:
        grant(db, new, today)
        rights = owned(db)
    for b in entries:
        b.update(unlocked=b['id'] in rights, recognized=rights.get(b['id']))
    order = {key: i for i, key in enumerate(rights)}
    badges.sort(key=lambda b: (not b['unlocked'], -order.get(b['id'], -1), b['rank']))
    return dict(journey, **groups, today=today, title=title_id(db),
                titles={k: v for k, v in TITLES.items() if k in rights})


def get_universe():
    with closing(get_connection()) as db, db:
        db.execute('BEGIN')
        return evaluate(db, date.today())
