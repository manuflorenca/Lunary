"""Prepare a separate Lunary app with one audio codec and optional WebP candidates."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "otimizacao-pre-beta"


def stage(destination, codec="ogg", candidates=None):
    if destination.exists():
        raise ValueError("Choose a new destination")
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    if branch != BRANCH:
        raise ValueError("Select " + BRANCH)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        app = Path(tmp) / "app"
        app.mkdir()
        archive = Path(tmp) / "sources.zip"
        paths = ["main.py", "pyproject.toml", "services", "screens", "components", "styles", "assets", "experiments/audio_ogg"]
        subprocess.run(["git", "archive", "--format=zip", "-o", archive, "HEAD", *paths], cwd=ROOT, check=True)
        with zipfile.ZipFile(archive) as source:
            for name in source.namelist():
                path = Path(name)
                if path.parent == Path("assets/sounds") and path.suffix == ".wav":
                    if codec == "flac":
                        target = app / path.with_suffix(".flac")
                        target.parent.mkdir(parents=True, exist_ok=True)
                        subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-c:a", "flac", str(target)],
                                       input=source.read(name), check=True)
                    continue
                if name.startswith("experiments/"):
                    if codec == "ogg" and path.suffix == ".ogg":
                        (app / "assets/sounds" / path.name).write_bytes(source.read(name))
                    continue
                if candidates and path.suffix == ".webp" and path.parts[0] == "assets":
                    sample = candidates / path.relative_to("assets")
                    if sample.stat().st_size < source.getinfo(name).file_size:
                        (app / path).write_bytes(sample.read_bytes())
                        continue
                source.extract(name, app)
        for module, names in [("ambient", ("rain", "night", "luna")), ("alerts", ("lunary_alarm", "lunary_rest_alarm"))]:
            file = app / "services" / (module + ".py")
            code = file.read_text(encoding="utf-8")
            for name in names:
                if code.count(name + ".wav") != 1 or not (app / "assets/sounds" / (name + "." + codec)).is_file():
                    raise ValueError(f"Unexpected audio layout: {name}")
                code = code.replace(name + ".wav", name + "." + codec)
            file.write_text(code, encoding="utf-8")
        app.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--codec", choices=("ogg", "flac"), default="ogg")
    parser.add_argument("--candidates", type=Path, help="Output of rank_animations.py")
    args = parser.parse_args()
    stage(args.destination.resolve(), args.codec, args.candidates)
