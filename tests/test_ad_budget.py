import unittest

from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from services.ad_budget import AdBudget


class AdBudgetTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "ads.db"
        self.budget = AdBudget(self.path)
        self.now = datetime(2026, 1, 1, 12).timestamp()

    def test_first_ad(self):
        self.assertTrue(self.budget.reserve(self.now))

    def test_cooldown(self):
        self.budget.reserve(self.now)
        self.assertFalse(self.budget.reserve(self.now + 179))

    def test_cooldown_finished(self):
        self.budget.reserve(self.now)
        self.assertTrue(self.budget.reserve(self.now + 180))

    def test_restart_preserves_cooldown(self):
        self.budget.reserve(self.now)
        reopened = AdBudget(self.path)
        self.assertFalse(reopened.available(self.now + 10))

    def test_daily_limit(self):
        for i in range(10):
            self.assertTrue(
                self.budget.reserve(self.now + i * 180)
            )

        reopened = AdBudget(self.path)
        self.assertFalse(reopened.available(self.now + 3600))

    def test_next_day(self):
        for i in range(10):
            self.budget.reserve(self.now + i * 180)

        tomorrow = datetime(2026, 1, 2, 12).timestamp()
        self.assertTrue(self.budget.reserve(tomorrow))

    def test_check_does_not_consume_budget(self):
        for i in range(20):
            self.assertTrue(self.budget.available(self.now))

        self.assertTrue(self.budget.reserve(self.now))

    def test_clock_moved_backwards(self):
        self.budget.reserve(self.now)
        self.assertFalse(self.budget.available(self.now - 60))


if __name__ == "__main__":
    unittest.main()
