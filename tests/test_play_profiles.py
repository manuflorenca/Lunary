import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from zipfile import ZipFile

from services.ads import StudyAds
from tools.check_play_bundle import check, check_manifest, AD_ID, APP_KEY
from tools.prepare_play_build import ROOT, stage
from tools.profiles import PACKAGE, identifiers

# Deliberately synthetic values for offline unit tests only.
FIXTURE = {"LUNARY_" + key + "_ID": "ca-app-pub-" + "0"*16 + sep + str(i)*10
           for i, (key, sep) in enumerate(zip(("APP", "BANNER", "INTERSTITIAL"), "~//"))}


def archive(entries):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return buf.getvalue()


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def test_replaced_asset_blocked(self):
        root = self.tmp / "source"
        stage(ROOT, root)
        next((root / "assets").rglob("*.png")).write_bytes(b"fake personal photo")
        with self.assertRaisesRegex(ValueError, "sem revisão"):
            stage(root, self.tmp / "new")

    def test_production_rejects_missing_and_demo(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                stage(ROOT, self.tmp / "prod", "production")
            os.environ.update(dict(zip(FIXTURE, identifiers("test"))))
            with self.assertRaises(ValueError):
                identifiers("production")

    @patch.dict(os.environ, FIXTURE)
    def test_manifests(self):
        from tools.prepare_play_build import project_version
        ver = project_version()
        path = self.tmp / "AndroidManifest.xml"
        for profile in ("dev", "test", "production"):
            app = identifiers(profile)[0]
            permission = f'<uses-permission a:name="{AD_ID}"/>' if app else ""
            meta = f'<meta-data a:name="{APP_KEY}" a:value="{app}"/>' if app else ""
            xml = f'''<manifest xmlns:a="http://schemas.android.com/apk/res/android"
            package="{PACKAGE}" a:versionName="{ver}" a:versionCode="91">
            {permission}<application a:allowBackup="false" a:fullBackupContent="false"
            a:debuggable="false" a:dataExtractionRules="@xml/lunary_data_extraction_rules">
            {meta}</application></manifest>'''
            path.write_text(xml)
            self.assertFalse(check_manifest(path, profile, 91))
            self.assertFalse(check_manifest(path, profile, 91, version=ver))
            self.assertTrue(check_manifest(path, profile, 91, version="0.9.99"))
            self.assertTrue(check_manifest(path, profile, 92))
            self.assertTrue(check_manifest(path, "production" if profile != "production" else "dev", 91))
            for original in [PACKAGE, ver, "allowBackup", "dataExtractionRules",
                             'debuggable="false"', *([app, AD_ID] if app else [])]:
                path.write_text(xml.replace(original, 'debuggable="true"' if original.startswith("debug") else "bad"))
                self.assertTrue(check_manifest(path, profile, 91), original)

    @patch.dict(os.environ, FIXTURE)
    def test_full_archives(self):
        for profile in ("dev", "test", "production"):
            folder = self.tmp / profile
            stage(ROOT, folder, profile)
            sources = {p.relative_to(folder).as_posix(): p.read_bytes()
                       for p in folder.rglob("*")
                       if p.is_file() and "android-res" not in p.parts and "packages" not in p.parts}
            for suffix, prefix in ((".apk", ""), (".aab", "base/")):
                path = self.tmp / ("package" + suffix)
                deps = {}
                items = {prefix + "res/raw/" + sound.name: sound.read_bytes()
                         for sound in (folder / "android-res/raw").glob("*.ogg")}
                for icon in (folder / "android-res").glob("drawable-*/*.png"):
                    items[prefix + "res/" + icon.relative_to(folder / "android-res").as_posix()] = icon.read_bytes()
                if profile != "dev":
                    deps["flet_ads/consent_manager.pyc"] = b""
                    for sdk in ("play-services-ads", "user-messaging-platform"):
                        items[prefix + sdk + ".properties"] = b""
                items[prefix + "assets/sitepackages.zip"] = archive(deps)
                items[prefix + "assets/app.zip"] = archive(sources)
                path.write_bytes(archive(items))
                self.assertEqual(check(path, profile=profile), [])
                self.assertTrue(check(path, profile="test" if profile != "test" else "dev"))
                items[prefix + "assets/app.zip"] = archive(dict(sources, **{
                    "assets/profile.png": b"x", "key.jks": b"x", "local.sqlite": b"x",
                    "session.log": b"x", "tests/demo.py": b"x", ".env": b"x",
                    "services/ad_config.py": b"invalid", "main.py": b"-----BEGIN PRIVATE KEY-----"}))
                path.write_bytes(archive(items))
                self.assertGreaterEqual(len(check(path, profile=profile)), 8)


class Consent(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.ads = StudyAds(SimpleNamespace(web=False, platform=None, services=[]))
        self.ads.supported = True
        self.ads.budget = Mock()
        self.ads.consent = AsyncMock()
        self.ads.consent.can_request_ads.return_value = True
        self.ads.consent_updated = True

    async def test_offline(self):
        self.ads.consent.load_and_show_consent_form_if_required.side_effect = OSError
        with self.assertLogs("services.ads"):
            self.assertFalse(await self.ads.prepare())
        self.ads.preload_interstitial()
        self.assertIsNone(self.ads.interstitial)
        self.assertIsNone(self.ads.new_banner())

    async def test_revoked(self):
        self.assertTrue(await self.ads.prepare())
        self.ads.interstitial = AsyncMock()
        self.ads.interstitial_loaded = True
        self.ads.consent.can_request_ads.return_value = False
        self.assertFalse(await self.ads.show_interstitial(300, lambda: True))
        self.assertIsNone(self.ads.interstitial)
        self.ads.budget.reserve.assert_not_called()

    async def test_session_restarted(self):
        await self.ads.prepare()
        self.ads.interstitial = AsyncMock()
        self.ads.interstitial_loaded = True
        self.assertFalse(await self.ads.show_interstitial(300, Mock(side_effect=[True, False])))
        self.ads.interstitial.show.assert_not_awaited()
        self.ads.budget.reserve.assert_not_called()

    async def test_privacy_options(self):
        self.ads.consent.get_privacy_options_requirement_status.return_value = SimpleNamespace(name="REQUIRED")
        self.ads.consent.can_request_ads.return_value = False
        self.ads.interstitial = AsyncMock()
        self.assertEqual(await self.ads.privacy_options(lambda: True), "updated")
        self.assertFalse(self.ads.allowed)
        self.assertIsNone(self.ads.interstitial)
