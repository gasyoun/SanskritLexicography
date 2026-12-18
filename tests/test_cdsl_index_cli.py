"""Exercise the documented CDSL index selector with synthetic dictionaries."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "HeadwordLists" / "cdsl_index.py"


class CdslIndexCliTest(unittest.TestCase):
    def test_build_selectors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "HeadwordLists" / SOURCE.name
            script.parent.mkdir()
            shutil.copyfile(SOURCE, script)
            orig = root / "v02"
            for name in ("zeta", "empty", "alpha"):
                (orig / name).mkdir(parents=True)
                if name != "empty":
                    (orig / name / f"{name}.txt").write_text(
                        "<L>1<pc>1<k1>agni<k2>agni\nbody\n<LEND>\n",
                        encoding="utf-8",
                    )

            def run(*args):
                return subprocess.run(
                    [sys.executable, "-B", str(script), "build", *args],
                    env={**os.environ, "CSL_ORIG_V02": str(orig)},
                    capture_output=True, text=True, timeout=15,
                )

            for args, stdout in (
                (("alpha",), "  alpha: 1 records\n"),
                (("alpha",), "  alpha: fresh (skipped)\n"),
                (("--force", "alpha"), "  alpha: 1 records\n"),
                (("--all",), "  alpha: fresh (skipped)\n  skip empty: no source\n  zeta: 1 records\n"),
                (("--all", "--force"), "  alpha: 1 records\n  skip empty: no source\n  zeta: 1 records\n"),
                (("--", "--all"), "  alpha: fresh (skipped)\n  skip empty: no source\n  zeta: fresh (skipped)\n"),
            ):
                with self.subTest(args=args):
                    result = run(*args)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, stdout)
            for args in ((), ("alpha", "--all"), ("--all", "alpha")):
                result = run(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")
