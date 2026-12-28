"""CLI regression pin for one primary Index row per numbered heading."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "epistemic_integrity_check.py"
LINKED = "- 🔴 [§1. Alpha](#alpha)"
BARE = "- §1. Alpha"
BETA = "- 🟢 §2 — Beta"


class EpistemicIndexRowsTest(unittest.TestCase):
    def run_fixture(self, rows, after_findings=""):
        text = (
            "# Fixture\n\nNext free number (currently §3).\n\n"
            "## Index\n\n" + "\n".join(rows) + "\n\n"
            "## Entries\n\n### §1. Alpha\n\n### §2. Beta\n\n" + after_findings
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "FINDINGS.md"
            source.write_text(text, encoding="utf-8")
            before = source.read_bytes()
            result = subprocess.run(
                [sys.executable, str(TOOL), "--dir", str(root), "--structural-only"],
                cwd=root, capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(list(root.iterdir()), [source])
        return result

    def assert_duplicate(self, first, second):
        result = self.run_fixture([first, BETA, second])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FINDINGS.md: duplicate Index row §1 (2 rows)", result.stderr)

    def test_duplicate_linked_rows(self):
        self.assert_duplicate(LINKED, LINKED)

    def test_duplicate_bare_rows(self):
        self.assert_duplicate(BARE, BARE)

    def test_duplicate_linked_and_bare_rows(self):
        self.assert_duplicate(LINKED, BARE)

    def test_cross_references_examples_and_suffixes_are_not_duplicate_rows(self):
        result = self.run_fixture([
            "Prose mentions [§1. Alpha](#alpha) and §2. Beta.",
            LINKED + "; compare [§2. Beta](#beta).",
            BETA + "; compare [§1. Alpha](#alpha).",
            "- §1a. A suffix-only note",
            "- §1a. A second suffix-only note",
            "> - [§1. Quoted example](#alpha)",
            "````markdown",
            LINKED,
            "```",
            BETA,
            "````",
            "~~~markdown",
            BETA,
            "~~~",
        ], after_findings=LINKED + "\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fenced_level_two_header_does_not_end_the_index(self):
        result = self.run_fixture([
            LINKED, BETA,
            "```markdown", "## Example, not a section header", BARE, "```",
            BARE,
        ])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FINDINGS.md: duplicate Index row §1 (2 rows)", result.stderr)

    def test_first_real_row_after_fenced_h2_is_not_missing(self):
        result = self.run_fixture([
            LINKED, "~~~markdown", "## An example heading", "- §9. Example only", "~~~",
            BETA, "- §7a. Ignored suffix without a finding",
        ])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_real_dangling_row_after_fenced_h2_is_detected(self):
        result = self.run_fixture([
            LINKED, BETA,
            "~~~markdown", "## An example heading", "- §14. Example only", "~~~",
            "- §9. Actual dangling row",
        ])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("1 Index row(s) with no heading (dangling): §9", result.stderr)
        self.assertNotIn("§14", result.stderr)

    def test_missing_and_dangling_diagnostics_preserved(self):
        result = self.run_fixture([LINKED, "- §9. No heading"])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("1 heading(s) missing from Index: §2", result.stderr)
        self.assertIn("1 Index row(s) with no heading (dangling): §9", result.stderr)
