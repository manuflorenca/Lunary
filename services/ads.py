import logging
from datetime import date
from time import monotonic
import flet as ft

from services.ads_policy import (
    MIN_SESSION_SECONDS,
    MIN_AD_INTERVAL_SECONDS,
    MAX_DAILY_ADS,
)

logger = logging.getLogger(__name__)

TEST_BANNER_ID = "ca-app-pub-3940256099942544/6300978111"
TEST_INTERSTITIAL_ID = "ca-app-pub-3940256099942544/1033173712"


class StudyAds:

    def __init__(self, page):
        self.page = page
        self.allowed = False
        self.consent = None
        self.ad_status = "Waiting for consent"
        self.interstitial = None
        self.interstitial_loaded = False
        self.interstitial_showing = False
        self.last_ad = float("-inf")
        self.last_load = float("-inf")
        self.ads_today = 0
        self.ad_day = date.today()

        self.supported = (
            not page.web
            and page.platform == ft.PagePlatform.ANDROID
        )

    async def prepare(self, can_present=None):
        self.allowed = False

        if not self.supported:
            return False

        try:
            import flet_ads as ads

            if self.consent is None:
                self.consent = ads.ConsentManager()
                self.page.services.append(self.consent)
                self.page.update()

            await self.consent.request_consent_info_update()
            if can_present is not None and not can_present():
                return False

            await self.consent.load_and_show_consent_form_if_required()

            self.allowed = bool(
                await self.consent.can_request_ads()
            )

        except Exception:
            logger.exception("AdMob unavailable")
            self.allowed = False

        return self.allowed

    def new_banner(self, **events):
        if not self.supported or not self.allowed:
            return None

        import flet_ads as ads

        return ads.BannerAd(
            unit_id=TEST_BANNER_ID,
            width=320,
            height=50,
            **events,
        )

    def new_interstitial(self, **events):
        if not self.supported or not self.allowed:
            return None

        import flet_ads as ads

        return ads.InterstitialAd(
            unit_id=TEST_INTERSTITIAL_ID,
            **events,
        )


    def discard_interstitial(self, ad):
        if self.interstitial is not ad:
            return

        self.interstitial = None
        self.interstitial_loaded = False
        self.interstitial_showing = False

        try:
            if ad in self.page.services:
                self.page.services.remove(ad)
                self.page.update()
        except Exception:
            logger.exception("AdMob cleanup failed")

    def preload_interstitial(self):
        if not self.supported or not self.allowed:
            return

        if self.interstitial is not None:
            return

        if monotonic() - self.last_load < 30:
            return

        self.last_load = monotonic()
        self.ad_status = "Loading interstitial"

        async def loaded(e):
            if self.interstitial is e.control:
                self.interstitial_loaded = True
                self.ad_status = "Interstitial ready"
                print("AdMob: interstitial loaded")

        async def error(e):
            self.ad_status = "Load error: " + str(getattr(e, "data", "unknown"))
            print(self.ad_status)
            self.discard_interstitial(e.control)

        async def closed(e):
            print("AdMob: interstitial closed")
            self.discard_interstitial(e.control)
            self.last_load = float("-inf")
            self.preload_interstitial()

        try:
            ad = self.new_interstitial(
                on_load=loaded,
                on_error=error,
                on_close=closed,
            )

            self.interstitial = ad
            self.page.services.append(ad)
            self.page.update()

        except Exception:
            self.discard_interstitial(self.interstitial)
            self.ad_status = "Preload failed"
            logger.exception("AdMob preload failed")

    def can_offer_interstitial(self, seconds):
        if self.ad_day != date.today():
            self.ad_day = date.today()
            self.ads_today = 0

        return (
            self.supported
            and self.allowed
            and self.interstitial_loaded
            and not self.interstitial_showing
            and self.interstitial is not None
            and seconds > MIN_SESSION_SECONDS
            and (
                TEST_INTERSTITIAL_ID == "ca-app-pub-3940256099942544/1033173712"
                or monotonic() - self.last_ad >= MIN_AD_INTERVAL_SECONDS
            )
            and (MAX_DAILY_ADS is None or self.ads_today < MAX_DAILY_ADS)
        )

    async def show_interstitial(self, seconds, can_present):
        if not can_present():
            return False

        if not self.can_offer_interstitial(seconds):
            return False

        ad = self.interstitial

        self.interstitial_loaded = False
        self.interstitial_showing = True
        self.last_ad = monotonic()
        self.ads_today += 1

        try:
            self.ad_status = "Showing interstitial"
            await ad.show()
            return True
        except Exception:
            self.discard_interstitial(ad)
            self.ad_status = "Show failed"
            logger.exception("AdMob show failed")
            return False
