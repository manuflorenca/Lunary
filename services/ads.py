import logging
import flet as ft

logger = logging.getLogger(__name__)

TEST_BANNER_ID = "ca-app-pub-3940256099942544/6300978111"
TEST_INTERSTITIAL_ID = "ca-app-pub-3940256099942544/1033173712"


class StudyAds:

    def __init__(self, page):
        self.page = page
        self.allowed = False
        self.consent = None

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
