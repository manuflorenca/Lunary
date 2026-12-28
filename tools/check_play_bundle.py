"""Fail closed on an unexpected Flet archive. Never open backup entries."""
import argparse
import hashlib
import re
from io import BytesIO
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree
from zipfile import ZipFile

if __package__:
    from .prepare_play_build import (
        ANDROID_ICONS, ANDROID_KEEP, ANDROID_RULES, ANDROID_SOUNDS,
        SEMVER_RE, inventory, is_extension_path, project_version,
    )
    from .profiles import identifiers, PACKAGE, PROFILES, DEMO
else:
    from prepare_play_build import (
        ANDROID_ICONS, ANDROID_KEEP, ANDROID_RULES, ANDROID_SOUNDS,
        SEMVER_RE, inventory, is_extension_path, project_version,
    )
    from profiles import identifiers, PACKAGE, PROFILES, DEMO

SENSITIVE = re.compile(
    r"lunary_(backup|recuperacao)|backup_(pending|processing|recovery)|"
    r"(^|/)(\.env|id_rsa|credentials|preferences\.json|profile\.(png|jpg|jpeg|webp)|google-services\.json)|"
    r"\.(db(-wal|-shm)?|sqlite3?|keystore|jks|p12|pfx|key|log|tmp|bak|pem)$", re.I)
AD_ID = "com.google.android.gms.permission.AD_ID"
APP_KEY = "com.google.android.gms.ads.APPLICATION_ID"


def scan_names(archive, errors):
    names = archive.namelist()
    if len(set(names)) != len(names):
        errors.append("Entradas duplicadas")
    for name in names:
        if ((SENSITIVE.search(name) and name != "certifi/cacert.pem") or ".." in PurePosixPath(name).parts
                or name.startswith("/") or chr(92) in name):
            errors.append(f"Arquivo proibido: {name}")
    return names


def check(path, expect_ads=False, *, profile=None):
    profile = profile or ("test" if expect_ads else "dev")
    app_id, banner, inter = identifiers(profile)
    errors = []
    approved = inventory()
    found = set()
    with ZipFile(path) as package:
        names = scan_names(package, errors)
        prefix = "base/" if Path(path).suffix.lower() == ".aab" else ""
        assets = prefix + "assets/"
        app_zip = assets + "app.zip"
        for source in ANDROID_SOUNDS:
            resource = prefix + source.replace("android-res/", "res/")
            if resource not in names or hashlib.sha256(package.read(resource)).hexdigest() != approved.get(source):
                errors.append(f"Som Android ausente ou divergente: {resource}")
        # Drawables may be crunched or renamed in resource-shrunk AABs; verify presence in res/.
        has_notif_icon = any(
            n.startswith(prefix + "res/") and "ic_lunary_notification" in n
            for n in names
        )
        if not has_notif_icon:
            errors.append("Ícone de notificação Android ausente: ic_lunary_notification")
        for name in names:
            if name.startswith(assets) and not name.endswith("/"):
                rel = name[len(assets):]
                if rel not in ("app.zip", "sitepackages.zip", "stdlib.zip", "extract.zip", "dexopt/baseline.prof", "dexopt/baseline.profm") and not rel.startswith("flutter_assets/"):
                    errors.append(f"Asset externo inesperado: {name}")
        if any(n.endswith("/app.zip") and n != app_zip for n in names):
            errors.append("app.zip inesperado")
        if app_zip not in names:
            return errors + ["app.zip ausente"]
        for extra in ("stdlib.zip", "extract.zip"):
            if assets + extra in names:
                with ZipFile(BytesIO(package.read(assets + extra))) as library:
                    scan_names(library, errors)
        with ZipFile(BytesIO(package.read(app_zip))) as app:
            for name in scan_names(app, errors):
                if name.endswith("/") or SENSITIVE.search(name):
                    continue
                source = name[:-1] if name.endswith(".pyc") else name
                if source not in approved and name != "requirements.txt":
                    errors.append(f"Entrada inesperada: {name}")
                    continue
                if source in found:
                    errors.append(f"Fonte duplicada: {name}")
                found.add(source)
                if source.startswith("assets/") and approved.get(source):
                    if hashlib.sha256(app.read(name)).hexdigest() != approved[source]:
                        errors.append(f"Mídia divergente: {name}")
                elif source.endswith(".py") or name in ("requirements.txt", "pyproject.toml"):
                    data = app.read(name)
                    if re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----", data):
                        errors.append("Chave privada no aplicativo")
                    if profile != "test" and DEMO.encode() in data:
                        errors.append("ID de demonstração")
                    if profile == "production" and any(key in data for key in
                            (b"debug_geography", b"test_device_identifiers", b"consent_debug_settings")):
                        errors.append("Depuração de consentimento")
                    if source == "services/ad_config.py":
                        ids = set(re.findall(rb"ca-app-pub-\d{16}/\d{10}", data))
                        expected = {banner.encode(), inter.encode()} if app_id else set()
                        if ids != expected or profile.encode() not in data:
                            errors.append("Perfil ou blocos AdMob incorretos")
        build_only = (
            ANDROID_SOUNDS | ANDROID_ICONS | {"pyproject.toml", ANDROID_RULES, ANDROID_KEEP}
            | {item for item in approved if is_extension_path(item)}
        )
        if set(approved) - build_only - found:
            errors.append("Código ou mídia obrigatória ausente")
        sdk = any(n.endswith("/play-services-ads.properties") or n == "play-services-ads.properties" for n in names)
        ump = any(n.endswith("user-messaging-platform.properties") for n in names)
        plugin = False
        if assets + "sitepackages.zip" in names:
            with ZipFile(BytesIO(package.read(assets + "sitepackages.zip"))) as libs:
                deps = scan_names(libs, errors)
                plugin = any(n.startswith("flet_ads/") for n in deps)
                if plugin and not any(n.startswith("flet_ads/consent_manager.") for n in deps):
                    errors.append("ConsentManager ausente")
        else:
            errors.append("Dependências ausentes")
        if any(flag != bool(app_id) for flag in (sdk, ump, plugin)):
            errors.append("Dependências AdMob/UMP incompatíveis")
    return errors


def check_manifest(path, profile, code, version=None):
    raw = Path(path).read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        return ["Manifesto XML excede o limite permitido"]
    text = raw.decode("utf-8", errors="replace")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.I):
        return ["Declaração DOCTYPE/ENTITY não permitida no manifesto XML"]
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError:
        return ["Manifesto XML inválido"]
    expected_version = str(version).strip() if version is not None else project_version()
    android = "{http://schemas.android.com/apk/res/android}"
    app = root.find("application")
    errors = []
    if root.get("package") != PACKAGE:
        errors.append("Pacote incorreto")
    if (not SEMVER_RE.fullmatch(expected_version)
            or root.get(android+"versionName") != expected_version
            or code <= 0
            or root.get(android+"versionCode") != str(code)):
        errors.append("Versão ou versionCode incorreto")
    if app is None:
        return errors + ["application ausente"]
    for key in ("allowBackup", "fullBackupContent", "debuggable", "testOnly"):
        default = "false" if key in ("debuggable", "testOnly") else None
        if app.get(android+key, default) != "false":
            errors.append(key)
    rules = app.get(android+"dataExtractionRules", "")
    if not re.fullmatch(r"@(?:xml/lunary_data_extraction_rules|(?:ref/)?(?:0x)?[0-9a-fA-F]+)", rules):
        errors.append("dataExtractionRules")
    values = [n.get(android+"value") for n in app.findall("meta-data")
              if n.get(android+"name") == APP_KEY]
    permissions = {n.get(android+"name", "") for n in root if n.tag.startswith("uses-permission")}
    expected = identifiers(profile)[0]
    if values != ([expected] if expected else []) or (AD_ID in permissions) != bool(expected):
        errors.append("App ID ou AD_ID incompatível")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--profile", choices=PROFILES)
    parser.add_argument("--expect-ads", action="store_true")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--code", type=int, required=True)
    parser.add_argument("--version", default=None, help="Versão esperada (padrão: pyproject.toml)")
    args = parser.parse_args()
    profile = args.profile or ("test" if args.expect_ads else "dev")
    if args.expect_ads and profile == "dev":
        parser.error("Perfil incompatível")
    errors = check(args.package, profile=profile) + check_manifest(
        args.manifest, profile, args.code, version=args.version
    )
    for finding in errors:
        print(finding)
    if not errors:
        print("Inventário e manifesto conferidos. Validação física e de consentimento ainda obrigatória.")
    raise SystemExit(bool(errors))
