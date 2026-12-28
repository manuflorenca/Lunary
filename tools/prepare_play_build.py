"""Stage the Lunary app in a new directory for a clean Flet build."""
import argparse
import json
import hashlib
import tomllib
if __package__:
    from .profiles import identifiers, PROFILES
else:
    from profiles import identifiers, PROFILES
from pathlib import Path
import re
import os
import tempfile

ROOT = Path(__file__).resolve().parents[1]
APP_FILES = {"main.py", "pyproject.toml"}
CODE_DIRS = {"components", "screens", "services", "styles"}
MEDIA = {".png", ".ico", ".webp", ".ogg", ".wav", ".ttf"}
LICENSE = "assets/fonts/Fredoka-OFL.txt"
ANDROID_RULES = "android-res/xml/lunary_data_extraction_rules.xml"
ANDROID_KEEP = "android-res/raw/keep.xml"
EXTENSION_PREFIX = "packages/lunary-alarm/"
EXTENSION_SUFFIXES = {".py", ".toml", ".yaml", ".dart", ".gradle", ".xml", ".java"}
TEXT_SUFFIXES = {".py", ".toml", ".xml", ".txt", ".yaml", ".dart", ".gradle", ".java"}
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


ANDROID_SOUNDS = {"android-res/raw/lunary_focus.ogg", "android-res/raw/lunary_break.ogg"}
ANDROID_ICONS = {
    "android-res/drawable-mdpi/ic_lunary_notification.png",
    "android-res/drawable-hdpi/ic_lunary_notification.png",
    "android-res/drawable-xhdpi/ic_lunary_notification.png",
    "android-res/drawable-xxhdpi/ic_lunary_notification.png",
    "android-res/drawable-xxxhdpi/ic_lunary_notification.png",
}


def is_extension_path(path):
    name = path.as_posix() if isinstance(path, Path) else str(path)
    return name.startswith(EXTENSION_PREFIX) and Path(name).suffix in EXTENSION_SUFFIXES


def project_version(root=ROOT):
    data = tomllib.loads((Path(root) / "pyproject.toml").read_text(encoding="utf8"))
    version = str(data.get("project", {}).get("version", "")).strip()
    if not SEMVER_RE.fullmatch(version):
        raise ValueError(f"Versão inválida no pyproject.toml: {version!r}")
    return version


def allowed_path(path):
    name = path.as_posix()
    parent = path.parts[0]
    return (
        name in APP_FILES or name == LICENSE
        or parent == "assets" and path.suffix in MEDIA
        or parent in CODE_DIRS and path.suffix == ".py"
        and not path.name.startswith("atualizar_darkmode_")
    )


def inventory():
    return json.loads((ROOT / "tools/play_files.json").read_text(encoding="utf8"))


def stage(root, destination, profile="dev", *, expected_version=None):
    app_id, banner, interstitial = identifiers(profile)
    if destination.exists():
        raise ValueError("Use uma pasta de destino nova.")
    approved = inventory()
    selected = [Path(name) for name in approved]
    android_extra = ANDROID_SOUNDS | ANDROID_ICONS | {ANDROID_RULES, ANDROID_KEEP}
    if any(not allowed_path(p) and p.as_posix() not in android_extra and not is_extension_path(p) or
           p.is_absolute() or ".." in p.parts for p in selected):
        raise ValueError("Lista de arquivos inválida")
    if not APP_FILES <= {path.as_posix() for path in selected}:
        raise ValueError("Checkout do Lunary incompleto.")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        app = Path(temp) / "lunary"
        
        for path in selected:
            source = root / path

            if not source.is_file():
                raise ValueError(
                    f"Arquivo ausente ou caminho indireto: {path}"
                )

            try:
                relative = source.resolve(strict=True).relative_to(
                    root.resolve(strict=True)
                )
            except (OSError, ValueError):
                raise ValueError(
                    f"Arquivo ausente ou caminho indireto: {path}"
                ) from None

            if relative != path:
                raise ValueError(
                    f"Arquivo ausente ou caminho indireto: {path}"
                )

            digest = approved[path.as_posix()]
            data = source.read_bytes()
            if path.suffix in TEXT_SUFFIXES:
                data = data.replace(b"\r\n", b"\n")
            if digest and hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Arquivo alterado sem revisão: {path}")
            target = app / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        config = app / "pyproject.toml"
        text = config.read_text(encoding="utf8")
        actual_version = str(tomllib.loads(text).get("project", {}).get("version", "")).strip()
        if not SEMVER_RE.fullmatch(actual_version):
            raise ValueError("Versão inesperada")
        if expected_version is not None:
            if not SEMVER_RE.fullmatch(str(expected_version).strip()) or actual_version != str(expected_version).strip():
                raise ValueError("Versão inesperada")
        if app_id:
            text = text.replace("dependencies = [", 'dependencies = [\n    "flet-ads==1.1.4",')
            text += f'\n[tool.flet.android.meta_data]\n"com.google.android.gms.ads.APPLICATION_ID" = "{app_id}"\n'
        if profile == "test":
            text = text.replace('product = "Lunary"', 'product = "Lunary TESTE"')
        config.write_text(text, encoding="utf8")
        (app / "services/ad_config.py").write_text(
            f'PROFILE = "{profile}"\nBANNER_ID = "{banner}"\nINTERSTITIAL_ID = "{interstitial}"\n',
            encoding="utf8")
        device = os.getenv("LUNARY_UMP_DEVICE", "")
        if profile == "test" and device:
            if not re.fullmatch("[a-fA-F0-9]{32}", device):
                raise ValueError("Hash de dispositivo UMP inválido")
            with (app / "services/ad_config.py").open("a", encoding="utf8") as out:
                out.write(f"""
def ump_params():
    from flet_ads import ConsentRequestParameters, ConsentDebugSettings, DebugGeography
    return ConsentRequestParameters(consent_debug_settings=ConsentDebugSettings(
        debug_geography=DebugGeography.EEA, test_identifiers=["{device}"]))
""")
        app.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--profile", choices=PROFILES, default="dev")
    parser.add_argument("--version", default=None, help="Versão semântica esperada no pyproject.toml (ex.: 0.9.2)")
    args = parser.parse_args()
    stage(ROOT, args.destination.resolve(), args.profile, expected_version=args.version)
