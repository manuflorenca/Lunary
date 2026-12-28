from datetime import date
from services.lunar_collection import ACCESSORY_BADGES, grant, owned

from contextlib import closing

from services.database import get_connection


# ==========================
# CATÁLOGO DE ACESSÓRIOS
# ==========================

NO_ACCESSORY_ID = "none"
LEGACY_DEFAULT_ID = "original"

NO_ACCESSORY = {
    "id": NO_ACCESSORY_ID,
    "name": "Sem acessório",
    "hours": 0,
    "icon": "✨",
    "color": "#DDD7E7",
    "image": None,
}

ACCESSORIES = [
    {
        "id": "bow",
        "name": "Laço rosa",
        "hours": 1,
        "icon": "🎀",
        "color": "#E8A7A2",
        "image": None,
    },
    {
        "id": "glasses",
        "name": "Óculos de estudante",
        "hours": 10,
        "icon": "👓",
        "color": "#B9CBE7",
        "image": None,
    },
    {
        "id": "hat",
        "name": "Chapéu lunar",
        "hours": 25,
        "icon": "🪄",
        "color": "#F4D38E",
        "image": None,
    },
    {
        "id": "scarf",
        "name": "Ossinho",
        "hours": 50,
        "icon": "🦴",
        "color": "#F5E4CB",
        "image": None,
    },
    {
        "id": "crown",
        "name": "Coroa lunar",
        "hours": 100,
        "icon": "👑",
        "color": "#F4D38E",
        "image": None,
    },
]

ACCESSORY_IDS = frozenset(item["id"] for item in ACCESSORIES)


def normalize_accessory_id(accessory_id):
    """Normaliza o identificador legado 'original' ou vazio para o estado padrão 'none'."""
    if accessory_id in (None, "", NO_ACCESSORY_ID, LEGACY_DEFAULT_ID):
        return NO_ACCESSORY_ID
    return accessory_id


# ==========================
# INICIALIZAR GUARDA-ROUPA
# ==========================

def init_wardrobe():

    with closing(get_connection()) as db, db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS luna_wardrobe (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                equipped TEXT NOT NULL DEFAULT 'none'
            )
        """)

        db.execute("""
            INSERT OR IGNORE INTO luna_wardrobe (id, equipped)
            VALUES (1, 'none')
        """)

        # Migração segura de usuários com a coleira padrão registrada como 'original'.
        db.execute("""
            UPDATE luna_wardrobe
            SET equipped = 'none'
            WHERE id = 1 AND (equipped = 'original' OR equipped IS NULL OR equipped = '')
        """)


# ==========================
# CONSULTAR TEMPO ESTUDADO
# ==========================

def total_seconds(db):

    result = db.execute("""
        SELECT COALESCE(SUM(duration), 0)
        FROM study_sessions
    """).fetchone()

    return result[0]


def get_equipped_accessory():
    """Leitura leve e somente-leitura do acessório equipado, sem varrer sessões."""
    with closing(get_connection()) as db:
        row = db.execute(
            "SELECT equipped FROM luna_wardrobe WHERE id = 1"
        ).fetchone()
    equipped = normalize_accessory_id(row[0] if row else NO_ACCESSORY_ID)
    if equipped == NO_ACCESSORY_ID:
        return dict(NO_ACCESSORY)
    return next(
        (item for item in ACCESSORIES if item["id"] == equipped),
        dict(NO_ACCESSORY),
    )


# ==========================
# BUSCAR GUARDA-ROUPA
# ==========================

def get_wardrobe():

    with closing(get_connection()) as db, db:

        db.execute("BEGIN")

        total = max(0, int(total_seconds(db) or 0))

        equipped_row = db.execute("""
            SELECT equipped
            FROM luna_wardrobe
            WHERE id = 1
        """).fetchone()
        raw_equipped = equipped_row[0] if equipped_row else None
        equipped = normalize_accessory_id(raw_equipped)

        eligible = {ACCESSORY_BADGES[a["id"]] for a in ACCESSORIES
                    if a["hours"] and total >= a["hours"] * 3600}
        if equipped in ACCESSORY_BADGES:
            eligible.update(("item_" + equipped, "outfit"))
        rights = {key for key, in db.execute("SELECT badge FROM lunar_awards WHERE instr(badge, ':')=0")}
        missing = sorted(eligible - rights)
        if missing:
            grant(db, missing, date.today())
            rights = eligible.union(rights)
        items = []

        for accessory in ACCESSORIES:

            required = accessory["hours"] * 3600

            unlocked = (total >= required or ACCESSORY_BADGES.get(accessory["id"]) in rights
                        or "item_" + accessory["id"] in rights)
            items.append({
                **accessory,
                "unlocked": unlocked,
                "remaining": 0 if unlocked else required - total,
            })

        valid_ids = ACCESSORY_IDS | {NO_ACCESSORY_ID}
        if equipped not in valid_ids:
            equipped = NO_ACCESSORY_ID

        if raw_equipped != equipped:
            db.execute("""
                INSERT OR REPLACE INTO luna_wardrobe (id, equipped)
                VALUES (1, ?)
            """, (equipped,))

        if equipped == NO_ACCESSORY_ID:
            equipped_item = {**NO_ACCESSORY, "unlocked": True, "remaining": 0}
        else:
            equipped_item = next(
                item for item in items
                if item["id"] == equipped
            )

        return {
            "total": total,
            "equipped": equipped,
            "equipped_item": equipped_item,
            "items": items,
            "unlocked_count": sum(
                item["unlocked"]
                for item in items
            ),
        }


# ==========================
# EQUIPAR ACESSÓRIO
# ==========================

def equip_accessory(accessory_id):

    normalized = normalize_accessory_id(accessory_id)

    if normalized == NO_ACCESSORY_ID:
        with closing(get_connection()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                INSERT OR REPLACE INTO luna_wardrobe (id, equipped)
                VALUES (1, ?)
            """, (NO_ACCESSORY_ID,))
        return

    item = next(
        (
            accessory
            for accessory in ACCESSORIES
            if accessory["id"] == normalized
        ),
        None,
    )

    if item is None:

        raise ValueError(
            "Acessório não encontrado."
        )

    with closing(get_connection()) as db, db:

        db.execute("BEGIN IMMEDIATE")

        total = max(0, int(total_seconds(db) or 0))

        required = item["hours"] * 3600

        badge_key = ACCESSORY_BADGES.get(normalized)
        required_rights = {k for k in (badge_key, 'item_' + normalized) if k}
        if total < required and not required_rights.intersection(owned(db)):

            raise ValueError(
                "Este acessório ainda está bloqueado."
            )

        grant(db, ['item_' + normalized, 'outfit'], date.today())

        db.execute("""
            INSERT OR REPLACE INTO luna_wardrobe (id, equipped)
            VALUES (1, ?)
        """, (normalized,))
