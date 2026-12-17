MIN_SESSION_SECONDS = 300
MIN_AD_INTERVAL_SECONDS = 900
MAX_DAILY_ADS = 5


def can_show_interstitial(
    *,
    session_seconds: float,
    session_saved: bool,
    session_active: bool,
    app_foreground: bool,
    consent_granted: bool,
    ad_loaded: bool,
    ads_today: int,
    seconds_since_last_ad: float,
) -> bool:

    return (
        session_saved
        and not session_active
        and app_foreground
        and consent_granted
        and ad_loaded
        and session_seconds >= MIN_SESSION_SECONDS
        and frequency_allowed(ads_today, seconds_since_last_ad)
    )


def frequency_allowed(ads_today, seconds_since_last_ad):
    return (
        seconds_since_last_ad >= MIN_AD_INTERVAL_SECONDS
        and (MAX_DAILY_ADS is None or ads_today < MAX_DAILY_ADS)
    )
