"""Temperamento local, sem mudanças no banco de estudos."""
# LUNARY_I18N_V1
from services.i18n import tr
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import os

from services.database import DATA_DIR, get_daily_totals, get_mood_totals
from services.settings import get_settings

PREFS = Path(DATA_DIR) / 'luna_mood.json'

@dataclass(frozen=True)
class Mood:
    key: str
    label: str
    asset: str
    home: str
    pet: tuple
    notifications: tuple

MOODS = {
    'feliz': Mood('feliz', 'Feliz', 'luna/luna_idle.webp',
        'Que bom ter você por aqui! ♡',
        ('Au au! Carinho é tão bom!', 'Minha companhia favorita!', 'Uma patinha para você!'),
        (('Mais uma estrelinha! 🌙', 'Au au! Vamos no nosso ritmo?'),
         ('Um momento para você', 'A Luna está por aqui, se quiser estudar.'),
         ('Jornada lunar', 'Que tal reservar um tempinho para seus planos?'),
         ('Oi, companhia favorita!', 'Uma pequena aventura de estudos nos espera.'),
         ('Você está brilhando!', 'Cuide de você e celebre o que já fez.'),
         ('Au au! 🐾', 'Hoje também vale descansar. Estou por aqui.'))),
    'carente': Mood('carente', 'Carente', 'luna/luna_carente_animated.webp',
        'Vamos estudar juntinhos quando puder?',
        ('Au? Mais um carinho?', 'Adoro sua companhia!', 'Vamos ficar juntinhos mais um pouquinho?'),
        (('Vamos estudar juntinhos? 🐾', 'Preparei nosso cantinho. Venha quando puder.'),
         ('Uma patinha de incentivo', 'Que tal começar com cinco minutinhos?'),
         ('Um convite da Luna', 'Temos uma nova página para explorar.'),
         ('Au au!', 'Uma pequena sessão já pode fazer diferença.'),
         ('Hora do nosso cantinho', 'Se tiver tempo, vamos abrir os cadernos.'),
         ('Uma pausa para aprender', 'Você escolhe o ritmo. Eu faço companhia.'))),
    'triste': Mood('triste', 'Triste', 'luna/luna_triste_animated.webp',
        'Uma nova ofensiva pode começar hoje. ♡',
        ('Obrigada pelo carinho. ♡', 'Podemos começar de novo, juntinhos.', 'Uma patinha de cada vez.'),
        (('Uma nova jornada 🌙', 'A sequência acabou, mas seu progresso continua.'),
         ('Que tal recomeçar?', 'Um dia de cada vez, sem pressa.'),
         ('Uma nova página', 'O que você aprendeu continua com você.'),
         ('Pequenos passos', 'Vamos tentar uma sessão curtinha, se puder?'),
         ('Sempre há um recomeço', 'A Luna está pronta para fazer companhia.'),
         ('Respire e recomece', 'Uma nova oportunidade de estudar está aqui.'))),
    'bravinha': Mood('bravinha', 'Bravinha', 'luna/luna_bravinha_animated.webp',
        'Humf! Tenho uma aventura de 5 minutinhos para você!',
        ('Humf... tá bom, aceito carinho. ♡', 'Au! Uma trégua para as patinhas?', 'Até cachorrinhas bravinhas gostam de carinho.'),
        (('Humf! 🐾', 'Desafio da Luna: cinco minutinhos de estudo. Topa?'),
         ('Operação patinhas!', 'A comandante Luna convida para uma pequena missão.'),
         ('Desafio lunar', 'Escolha uma matéria e tente uma página, se quiser.'),
         ('Au au, missão especial!', 'Vamos fazer uma aventura curtinha?'),
         ('Modo emburradinha', 'Tenho energia para um desafio de estudo. Você escolhe quando.'),
         ('Convocação lunar 🌙', 'A missão de hoje é pequena: aprender algo novo.'))),
    'esperancosa': Mood('esperancosa', 'Esperançosa', 'luna/luna_esperancosa_animated.webp',
        'Olha só! Já estamos construindo nossa jornada. ♡',
        ('Que bom estudar com você!', 'Uma estrelinha de carinho!', 'Estamos indo bem, au au!'),
        (('Uma estrelinha nasceu ✨', 'Seu esforço de hoje já conta.'),
         ('Que bom ter você aqui', 'Vamos seguir no ritmo que fizer sentido?'),
         ('Pequenos passos', 'Cada sessão é mais um pedacinho da jornada.'),
         ('Uma patinha de esperança', 'Você já começou. Continue se tiver energia.'),
         ('Vamos juntos?', 'Seu progresso é feito de pequenos momentos.'),
         ('Mais uma página', 'Se quiser continuar, estou por aqui.'))),
    'animada': Mood('animada', 'Animada', 'luna/luna_celebrating_animated.webp',
        'Já passamos da metade! Que orgulho!',
        ('Au au! Isso merece uma dancinha!', 'Uma estrelinha para você!', 'Que alegria estar aqui!'),
        (('Estamos indo muito bem! ✨', 'Já avançamos bastante. Continue no seu ritmo.'),
         ('Uma jornada brilhante', 'Você já fez muito hoje. Não esqueça de descansar.'),
         ('A Luna está animada!', 'Mais um passinho, se ainda tiver energia.'),
         ('Metade do caminho!', 'Celebre seu progresso, mesmo que pare por hoje.'),
         ('Au au! Que orgulho!', 'Seu esforço merece uma comemoração.'),
         ('Mais uma aventura', 'Vamos cuidar do foco e das pausas.'))),
}


MAX_PREFS_BYTES = 64 * 1024


def read_preferences(today=None):
    import stat
    today = today or date.today()
    try:
        st = os.lstat(PREFS)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_size > MAX_PREFS_BYTES:
            raise ValueError('invalid prefs file')
        with PREFS.open('rb') as handle:
            data = handle.read(MAX_PREFS_BYTES + 1)
        if len(data) > MAX_PREFS_BYTES:
            raise ValueError('prefs file too large')
        raw = json.loads(data.decode('utf-8'))
        first = date.fromisoformat(raw['first_seen'])
        if first > today:
            first = today
        return {'first_seen': first.isoformat(), 'gentle': bool(raw.get('gentle', False))}
    except (OSError, UnicodeError, ValueError, KeyError, TypeError, AttributeError):
        return {'first_seen': today.isoformat(), 'gentle': False}


def save_preferences(values):
    temp = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=PREFS.parent,
                                prefix='.luna-', delete=False) as file:
            temp = Path(file.name)
            json.dump(values, file, ensure_ascii=False)
        os.replace(temp, PREFS)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def set_gentle(enabled):
    values = read_preferences()
    values['gentle'] = bool(enabled)
    save_preferences(values)


@dataclass(frozen=True)
class Context:
    totals: dict
    goal: int
    first_seen: date
    gentle: bool = False


def get_context(current_day=None):
    today = current_day or date.today()
    pref = read_preferences(today)
    if not PREFS.exists():
        try:
            save_preferences(pref)
        except OSError as exc:
            print('Luna: não foi possível salvar preferências:', exc)
    history = get_mood_totals(current_day) if current_day else get_daily_totals()
    totals = {}
    for day, seconds in history.items():
        try:
            totals[date.fromisoformat(day)] = max(0, int(seconds))
        except (ValueError, TypeError):
            continue
    return Context(totals, max(1, int(get_settings()['daily_goal_minutes']) * 60),
                   date.fromisoformat(pref['first_seen']), pref['gentle'])


@dataclass(frozen=True)
class MoodState:
    mood: Mood
    absence: int
    progress: float


def calculate(ctx, day, live_seconds=0, active=False):
    """Conta dias de calendário completos, excluindo o dia atual."""
    prior = [d for d, seconds in ctx.totals.items() if d < day and seconds > 0]
    last = max(prior, default=None)
    baseline = last if last is not None else min(ctx.first_seen, day)
    absence = max(0, (day - baseline).days - 1)
    saved = max(0, ctx.totals.get(day, 0))
    seconds = saved + max(0, int(live_seconds))
    progress = min(1.0, seconds / max(1, ctx.goal))
    if progress >= 1:
        key = 'feliz'
    elif progress >= .5:
        key = 'animada'
    elif progress >= .25:
        key = 'esperancosa'
    elif seconds > 0 or active:
        key = 'carente'
    elif absence >= 4 and not ctx.gentle:
        key = 'bravinha'
    elif absence >= 1 and last is not None and not ctx.gentle:
        key = 'triste'
    else:
        key = 'carente'
    return MoodState(MOODS[key], absence, progress)


# Prévia em tempo real da sessão, não grava tempo nem modifica estatísticas.
_live_seconds = 0
_live_active = False
_live_day = None


def set_live_progress(seconds=0, active=False):
    global _live_seconds, _live_active, _live_day
    _live_seconds = max(0, int(seconds)) if active else 0
    _live_active = bool(active)
    _live_day = date.today()


def is_live_active():
    return _live_active and _live_day == date.today()


def mood_from_metrics(today_duration, prior_day, goal_seconds, today=None, include_live=True):
    """Calcula o humor usando totais já consultados, sem abrir novas conexões SQLite."""
    today = today or date.today()
    pref = read_preferences(today)
    if not PREFS.exists():
        try:
            save_preferences(pref)
        except OSError as exc:
            print('Luna: não foi possível salvar preferências:', exc)
    totals = {today: max(0, int(today_duration or 0))}
    if prior_day is not None:
        try:
            totals[date.fromisoformat(prior_day)] = 1
        except (ValueError, TypeError):
            pass
    ctx = Context(totals, max(1, int(goal_seconds)),
                  date.fromisoformat(pref['first_seen']), pref['gentle'])
    live = include_live and _live_active and _live_day == today
    return calculate(ctx, today, _live_seconds if live else 0, live)


def current_mood(include_live=True):
    today = date.today()
    live = include_live and _live_active and _live_day == today
    return calculate(get_context(today), today, _live_seconds if live else 0, live)


def notification_for(state, day):
    # Escolha determinística e rotativa: não repete em dias adjacentes do mesmo estado.
    title, body = state.mood.notifications[day.toordinal() % len(state.mood.notifications)]
    return tr(title), tr(body)
