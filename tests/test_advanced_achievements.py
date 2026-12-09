import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from services import achievements, database


class JourneyTests(unittest.TestCase):
    def test_summary_matches_all_badges_and_levels(self):
        with TemporaryDirectory() as tmp, patch.object(database, 'DB_PATH', Path(tmp)/'fake.db'):
            database.init_db()
            for subject in (None, ' Straße ', 'STRASSE', 'Biologia'):
                if subject:
                    database.save_session(subject, 800000, 'Pomodoro', True)
                self.assertEqual(achievements.get_achievements(),
                                 achievements.calculate_achievements(database.get_sessions()))
