"""Android distribution profiles. Production IDs never fall back to demo IDs."""
import os
import re

PACKAGE = "com.manuflorenca.lunary"
DEMO = "3940256099942544"
PROFILES = ("dev", "test", "production")


def identifiers(profile):
    if profile == "dev":
        return "", "", ""
    if profile == "test":
        return tuple("ca-app-pub-" + DEMO + suffix for suffix in
                     ("~3347511713", "/6300978111", "/1033173712"))
    if profile != "production":
        raise ValueError("Perfil inválido")
    values = tuple(os.getenv("LUNARY_" + key + "_ID", "").strip()
                   for key in ("APP", "BANNER", "INTERSTITIAL"))
    for value, separator in zip(values, "~//"):
        if not re.fullmatch(r"ca-app-pub-[0-9]{16}" + separator + r"[0-9]{10}", value):
            raise ValueError("IDs AdMob obrigatórios ausentes ou inválidos")
    if (len({v[:27] for v in values}) != 1 or DEMO in values[0]
            or values[1] == values[2]):
        raise ValueError("IDs de demonstração, duplicados ou de editores diferentes")
    return values
