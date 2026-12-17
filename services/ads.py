import logging
import asyncio
from time import monotonic
import flet as ft

from services.ads_policy import MIN_SESSION_SECONDS
from services.ad_budget import AdBudget
from services.database import DATA_DIR

from services import ad_config
from services.ad_config import PROFILE, BANNER_ID, INTERSTITIAL_ID


logger = logging.getLogger(__name__)


class StudyAds:

    def __init__(self, page):
        self.page = page
        self.allowed = False
        self.consent = None
        self.consent_lock = asyncio.Lock()
        self.consent_updated = False
        self.consent_ready = False
        self.privacy_revision = 0
        self.ad_status = "Waiting for consent"
        self.interstitial = None
        self.interstitial_loaded = False
        self.interstitial_showing = False
        self.last_load = float("-inf")
        self.budget = AdBudget(DATA_DIR / "ad_budget.db")

        self.supported = (
            PROFILE in ("test", "production") and not page.web
            and page.platform == ft.PagePlatform.ANDROID
        )

    async def _update_consent_info(self):
        if self.consent_updated:
            return

        import flet_ads as ads

        if self.consent is None:
            self.consent = ads.ConsentManager()
            self.page.services.append(self.consent)
            self.page.update()

        params = getattr(ad_config, "ump_params", None)
        await asyncio.wait_for(
            self.consent.request_consent_info_update(params() if params else None), 12
        )
        self.consent_updated = True

    async def refresh_consent_info(self):
        if not self.supported:
            return False

        async with self.consent_lock:
            try:
                await self._update_consent_info()
                return True
            except Exception:
                logger.exception("Consent update failed")
                return False

    async def prepare(self, can_present=None):
        if not self.supported:
            return False

        async with self.consent_lock:
            if self.consent_ready:
                return self.allowed

            self.allowed = False

            try:
                if can_present is not None and not can_present():
                    return False

                await self._update_consent_info()

                if can_present is not None and not can_present():
                    return False

                await self.consent.load_and_show_consent_form_if_required()
                self.allowed = bool(await asyncio.wait_for(self.consent.can_request_ads(), 8))
                self.consent_ready = True

            except Exception:
                logger.exception("AdMob consent unavailable")
                self.invalidate()

            return self.allowed

    def invalidate(self):
        self.allowed = False
        self.consent_ready = False
        self.privacy_revision += 1
        if self.interstitial is not None:
            self.discard_interstitial(self.interstitial)

    async def privacy_options(self, can_present):
        if not self.supported:
            return "unavailable"

        async with self.consent_lock:
            try:
                if not can_present() or self.interstitial_showing:
                    return "busy"

                await self._update_consent_info()

                status = await self.consent.get_privacy_options_requirement_status()

                if status.name == "NOT_REQUIRED":
                    return "not_required"

                if status.name != "REQUIRED":
                    return "unavailable"

                if not can_present():
                    return "busy"

                self.invalidate()
                await self.consent.show_privacy_options_form()

                self.allowed = bool(await asyncio.wait_for(self.consent.can_request_ads(), 8))
                self.consent_ready = True

                return "updated"

            except Exception:
                self.invalidate()
                logger.exception("AdMob privacy options failed")
                return "error"

    def new_banner(self, **events):
        if not self.supported or not self.allowed or not self.consent_ready:
            return None

        import flet_ads as ads

        return ads.BannerAd(
            unit_id=BANNER_ID,
            width=320,
            height=50,
            **events,
        )

    def new_interstitial(self, **events):
        if not self.supported or not self.allowed or not self.consent_ready:
            return None

        import flet_ads as ads

        return ads.InterstitialAd(
            unit_id=INTERSTITIAL_ID,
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
        if not self.supported or not self.allowed or not self.consent_ready:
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
        return (
            self.supported
            and self.allowed
            and self.consent_ready
            and self.interstitial_loaded
            and not self.interstitial_showing
            and self.interstitial is not None
            and seconds >= MIN_SESSION_SECONDS
            and self.budget.available()
        )

    async def show_interstitial(self, seconds, can_present):
        if not can_present():
            return False

        if not self.can_offer_interstitial(seconds):
            return False

        revision = self.privacy_revision
        if self.consent_lock.locked() or not self.consent_ready:
            return False
        try:
            permitted = await asyncio.wait_for(self.consent.can_request_ads(), timeout=1)
        except Exception:
            permitted = False
        if revision != self.privacy_revision:
            return False
        if not permitted:
            self.invalidate()
            return False
        if self.consent_lock.locked() or not can_present() or not self.can_offer_interstitial(seconds):
            return False
        if not self.budget.reserve() or not can_present() or not self.allowed:
            return False

        ad = self.interstitial

        self.interstitial_loaded = False
        self.interstitial_showing = True

        try:
            self.ad_status = "Showing interstitial"
            await ad.show()
            return True
        except Exception:
            self.discard_interstitial(ad)
            self.ad_status = "Show failed"
            logger.exception("AdMob show failed")
            return False
