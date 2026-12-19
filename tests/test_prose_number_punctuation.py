"""CLI tests for distinguishing prose commas from digit-group separators."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "check_prose_number_drift.py"
STALE = "765,432"
CURRENT = "765,421"


class ProseNumberPunctuationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        scripts = self.root / "scripts"
        scripts.mkdir()
        self.tool = scripts / CHECKER.name
        shutil.copyfile(CHECKER, self.tool)
        (scripts / "prose_number_drift_claims.json").write_text(
            json.dumps({"claims": [{
                "id": "fictional-count", "display": CURRENT,
                "stale_values": [STALE], "allow_paths": [],
            }]}),
            encoding="utf-8",
        )
        self.input = self.root / "fixture.md"

    def cli(self, mode, text):
        self.input.write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(self.tool), mode, self.input.name],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", check=False,
        )

    def test_check_catches_stale_number_before_prose_comma(self):
        text = (
            "Previously 765,432, before deduplication.\n"
            "Было 765 432, потом исправили.\n"
            "Было 765\u202f432, потом исправили.\n"
            "The old figure was 765,432,"
        )
        result = self.cli("--check", text)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("STALE:"), 4, result.stdout)
        self.assertEqual(self.input.read_text(encoding="utf-8"), text)

    def test_other_punctuation_still_matches_stale_numbers(self):
        result = self.cli("--check", "Previously: 765,432; same as 765 432.\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("STALE:"), 2, result.stdout)

    def test_current_counts_and_interior_groups_are_not_stale(self):
        text = (
            "Correct: 765,421, a second spelling is 765 421.\n"
            "Larger: 1,765,432 and 765,432,000.\n"
            "Larger: 1 765 432 and 765\u202f432\u202f000.\n"
        )
        result = self.cli("--check", text)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.input.read_text(encoding="utf-8"), text)

    def test_fix_preserves_punctuation_and_larger_numbers(self):
        text = "Formerly 765,432, as noted; not 765,432,001 or 765,421.\n"
        result = self.cli("--fix", text)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(
            self.input.read_text(encoding="utf-8"),
            "Formerly 765,421, as noted; not 765,432,001 or 765,421.\n",
        )
