import unittest

from services.ads_policy import can_show_interstitial


class AdsPolicyTests(unittest.TestCase):

    def check_ad(self, **overrides):
        values = {
            "session_seconds": 300,
            "session_saved": True,
            "session_active": False,
            "app_foreground": True,
            "consent_granted": True,
            "ad_loaded": True,
            "ads_today": 0,
            "seconds_since_last_ad": 900,
        }

        values.update(overrides)
        return can_show_interstitial(**values)

    def test_short_session(self):
        self.assertFalse(self.check_ad(session_seconds=299))

    def test_long_session(self):
        self.assertTrue(self.check_ad(session_seconds=3600))

    def test_empty_session(self):
        self.assertFalse(self.check_ad(session_seconds=0))

    def test_unsaved_session(self):
        self.assertFalse(self.check_ad(session_saved=False))

    def test_active_session(self):
        self.assertFalse(self.check_ad(session_active=True))

    def test_background(self):
        self.assertFalse(self.check_ad(app_foreground=False))

    def test_without_consent(self):
        self.assertFalse(self.check_ad(consent_granted=False))

    def test_ad_not_loaded(self):
        self.assertFalse(self.check_ad(ad_loaded=False))

    def test_cooldown(self):
        self.assertFalse(self.check_ad(seconds_since_last_ad=899))

    def test_cooldown_finished(self):
        self.assertTrue(self.check_ad(seconds_since_last_ad=900))

    def test_daily_limit(self):
        self.assertFalse(self.check_ad(ads_today=5))

    def test_below_daily_limit(self):
        self.assertTrue(self.check_ad(ads_today=4))


if __name__ == "__main__":
    unittest.main()
