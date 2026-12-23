import logging
import sqlite3

from contextlib import closing
from datetime import date
from time import time

from services.ads_policy import frequency_allowed

logger = logging.getLogger(__name__)


class AdBudget:

    def __init__(self, path):
        self.path = path

    def available(self, now=None):
        return self._check(False, now)

    def reserve(self, now=None):
        return self._check(True, now)

    def _check(self, reserve, now):
        import math
        try:
            now = time() if now is None else float(now)
            if not math.isfinite(now):
                return False
            today = date.fromtimestamp(now).isoformat()
            with closing(sqlite3.connect(self.path, timeout=0.2)) as db, db:
                db.execute("BEGIN IMMEDIATE")

                db.execute("""
                    CREATE TABLE IF NOT EXISTS ad_budget (
                        id INTEGER PRIMARY KEY CHECK(id = 1),
                        day TEXT NOT NULL,
                        total INTEGER NOT NULL,
                        last_ad REAL NOT NULL
                    )
                """)

                row = db.execute(
                    "SELECT day, total, last_ad FROM ad_budget WHERE id = 1"
                ).fetchone()

                total = 0
                elapsed = float("inf")

                if row is not None:
                    day, previous_total, last_ad = row
                    if (
                        not isinstance(day, str)
                        or type(previous_total) is not int
                        or previous_total < 0
                        or isinstance(last_ad, bool)
                        or not isinstance(last_ad, (int, float))
                        or not math.isfinite(last_ad)
                    ):
                        return False
                    total = previous_total if day == today else 0
                    elapsed = now - last_ad

                if not frequency_allowed(total, elapsed):
                    return False

                if reserve:
                    db.execute("""
                        INSERT OR REPLACE INTO ad_budget
                        (id, day, total, last_ad)
                        VALUES (1, ?, ?, ?)
                    """, (today, total + 1, now))

                return True

        except (sqlite3.Error, ValueError, TypeError, OverflowError, OSError):
            logger.exception("Ad budget unavailable")
            return False
