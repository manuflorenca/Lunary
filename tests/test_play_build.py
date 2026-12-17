from unittest.mock import patch
import subprocess
import tempfile
import tomllib
import unittest
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from tools.check_play_bundle import check
from tools.prepare_play_build import ANDROID_RULES, stage


class PlayBuildTests(unittest.TestCase):
    def test_staging_copies_reviewed_sources_and_skips_personal_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            for name in ("main.py", "pyproject.toml", "services/ad_config.py", ANDROID_RULES, "assets/luna.png",
                         "assets/local.db", "services/lunary_backup_personal.json"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fictício", encoding="utf-8")
            subprocess.run(["git", "add", "main.py", "pyproject.toml", "assets", "services"],
                           cwd=root, check=True)
            (root / "assets/profile.png").write_bytes(b"fictitious")
            output = Path(tmp) / "build"
            (root / "pyproject.toml").write_text('[project]\nversion="0.9.0"')
            files = dict.fromkeys(("main.py", "pyproject.toml", "services/ad_config.py",
                                   ANDROID_RULES, "assets/luna.png"), "")
            with patch("tools.prepare_play_build.inventory", return_value=files):
                stage(root, output)
            self.assertEqual(
                {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()},
                {"main.py", "services/ad_config.py", "pyproject.toml", "assets/luna.png", ANDROID_RULES},
            )

    def test_bundle_inventory_rejects_backup_and_ads(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.aab"
            for contaminated in (False, True):
                data = BytesIO()
                with ZipFile(data, "w") as app:
                    app.writestr("main.pyc", b"fixture")
                    if contaminated:
                        app.writestr("assets/lunary_backup_2026-12-04_15-06-10.json", "{}")
                with ZipFile(path, "w") as bundle:
                    bundle.writestr("base/assets/app.zip", data.getvalue())
                    if contaminated:
                        bundle.writestr("base/root/play-services-ads.properties", "")
                errors = check(path)
                self.assertEqual(sum("Som Android ausente" in e for e in errors), 2)
                self.assertEqual(any("backup_" in e for e in errors), contaminated)
                self.assertEqual(any("AdMob" in e for e in errors), contaminated)

    def test_backup_rules_cover_cloud_and_device_transfer(self):
        root = Path(__file__).resolve().parents[1]
        android = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["flet"]["android"]
        self.assertIs(android["manifest_application"]["allowBackup"], False)
        self.assertIs(android["manifest_application"]["fullBackupContent"], False)
        self.assertEqual(android["manifest_application"]["dataExtractionRules"], "@xml/lunary_data_extraction_rules")
        xml = ElementTree.parse(root / ANDROID_RULES)
        for rule in ("cloud-backup", "device-transfer"):
            self.assertEqual(len(xml.findall(f"{rule}/exclude")), 9)
