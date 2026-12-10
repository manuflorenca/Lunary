import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PackagingConfigurationTests(unittest.TestCase):
    def test_development_directories_are_excluded_from_flet_package(self):
        config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        excluded = set(config["tool"]["flet"]["app"]["exclude"])
        self.assertTrue({"docs", "tests", "tools", "experiments"} <= excluded)
        self.assertNotIn("assets", excluded)


if __name__ == "__main__":
    unittest.main()
