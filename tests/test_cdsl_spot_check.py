"""The spot-check CLI must not report success without comparing records."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "HeadwordLists/cdsl_index.py"


class SpotCheckTest(unittest.TestCase):
    def test_only_nonempty_sample_succeeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            isolated = root / "HeadwordLists" / SCRIPT.name
            isolated.parent.mkdir()
            shutil.copyfile(SCRIPT, isolated)
            for name, data in (
                ("sample", "<L>101<pc>1<k1>agni<k2>agni\nbody\n<LEND>\n"),
                ("empty", ""),
            ):
                folder = root / "v02" / name
                folder.mkdir(parents=True)
                (folder / (name + ".txt")).write_text(data, encoding="utf-8")

            def check(name, n):
                return subprocess.run(
                    [sys.executable, "-B", str(isolated), "spot-check", name, str(n)],
                    env={**os.environ, "CSL_ORIG_V02": str(root / "v02")},
                    text=True, capture_output=True, timeout=15,
                )

            valid = check("sample", 2)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertIn("1/1 identical", valid.stdout)
            for name, n, detail in (
                ("sample", 0, "sample size must be positive"),
                ("sample", -1, "sample size must be positive"),
                ("empty", 1, "no indexed records to compare"),
            ):
                with self.subTest(name=name, n=n):
                    result = check(name, n)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(detail, result.stderr)
                    self.assertEqual(result.stdout, "")
