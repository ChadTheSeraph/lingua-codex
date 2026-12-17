"""C18 ruling (Chad, Dec 16): lint skips addons/cantus/ for any lint target."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import lcx  # noqa: E402

CANTUS = ROOT_DIR / "addons" / "cantus"


def _cantus_hits(files: list[Path]) -> list[Path]:
    return [f for f in files if CANTUS in f.resolve().parents]


class LintCantusScopeTests(unittest.TestCase):
    def test_cantus_has_lcx_files_to_skip(self) -> None:
        self.assertTrue(list(CANTUS.rglob("*.lcx")))

    def test_root_target_skips_cantus(self) -> None:
        files = lcx._discover_workflow_files(ROOT_DIR)
        self.assertTrue(files)
        self.assertEqual(_cantus_hits(files), [])

    def test_addons_target_skips_cantus(self) -> None:
        self.assertEqual(_cantus_hits(lcx._discover_workflow_files(ROOT_DIR / "addons")), [])

    def test_cantus_target_skips_cantus(self) -> None:
        self.assertEqual(lcx._discover_workflow_files(CANTUS), [])

    def test_relative_targets_skip_cantus(self) -> None:
        import os

        cwd = os.getcwd()
        os.chdir(ROOT_DIR)
        try:
            for target in (".", "addons", "addons/cantus", "addons/cantus/"):
                with self.subTest(target=target):
                    self.assertEqual(_cantus_hits(lcx._discover_workflow_files(Path(target))), [])
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()
