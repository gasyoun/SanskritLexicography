"""A shared index must not silently read a different CDSL source root."""
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "HeadwordLists" / "cdsl_index.py"


class CdslIndexSourceIdentityTest(unittest.TestCase):
    def test_cli_rebuilds_when_only_absolute_source_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "checkout" / "HeadwordLists" / SCRIPT.name
            script.parent.mkdir(parents=True)
            shutil.copyfile(SCRIPT, script)
            paths = []
            for folder, row_id, key, body in (
                ("one", "1", "agni", "first"),
                ("two", "2", "soma", "other"),
            ):
                path = root / folder / "fake" / "fake.txt"
                path.parent.mkdir(parents=True)
                path.write_bytes(
                    f"<L>{row_id}<pc>10,1<k1>{key}<k2>{key}\n{body}\n<LEND>\n".encode()
                )
                stamp = 1_700_000_000_000_000_000
                os.utime(path, ns=(stamp, stamp))
                paths.append(path)
            self.assertEqual(paths[0].stat().st_size, paths[1].stat().st_size)
            self.assertEqual(paths[0].stat().st_mtime_ns, paths[1].stat().st_mtime_ns)
            originals = [p.read_bytes() for p in paths]

            def cli(path, *args):
                env = dict(os.environ, CSL_ORIG_V02=str(path.parent.parent))
                run = subprocess.run(
                    [sys.executable, "-B", str(script), *args], cwd=script.parent,
                    env=env, capture_output=True, text=True, encoding="utf-8", timeout=15,
                )
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                return run.stdout

            self.assertIn("1 records", cli(paths[0], "build", "fake"))
            self.assertIn("fresh (skipped)", cli(paths[0], "build", "fake"))
            output = cli(paths[1], "build", "fake")
            idx = script.parent.parent / "data" / "cdsl_index" / "fake.idx"
            with sqlite3.connect(idx) as conn:
                self.assertEqual(
                    conn.execute("SELECT v FROM meta WHERE k='source'").fetchone(),
                    (str(paths[1]),),
                )
                self.assertEqual(conn.execute("SELECT l_id FROM records").fetchall(), [("2",)])
            self.assertIn("1 records", output)
            self.assertIn("fresh (skipped)", cli(paths[1], "build", "fake"))
            cli(paths[1], "spot-check", "fake", "1")
            self.assertEqual([p.read_bytes() for p in paths], originals)
