"""Run the typo-queue CLI against invented inputs, without outside repositories."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "HeadwordLists" / "assemble_typo_queue.py"


class TypoQueueTest(unittest.TestCase):
    def test_one_card_per_correction_with_all_matching_witnesses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copyfile(SCRIPT, root / SCRIPT.name)
            source = root / "drafts"
            transliterator = root / "transliterator"
            transliterator.mkdir()
            # Isolate the unrelated conversion: the cards are keyed by SLP1.
            (transliterator / "sanskrit_util.py").write_text(
                "def from_slp1(word): return word\n", encoding="utf-8"
            )
            fixtures = {
                "MW": (
                    "MW:kala:kAla:n\nMW:kala:kAla:n\n",
                    "kala -> kAla [page-a]\nfirst | witness\n"
                    "kala -> kAla [page-b]\nsecond witness\n"
                    "kala -> kAla [page-a]\nfirst | witness\n"
                    "kala -> kula [different-right]\nunrelated correction\n",
                ),
                "PWG": (
                    "PWG:kala:kAla:n\n",
                    "kala -> kAla [other-edition]\nother witness\n",
                ),
            }
            for edition, (queue, evidence) in fixtures.items():
                folder = source / edition
                folder.mkdir(parents=True)
                (folder / f"{edition}_file_first_sf.txt").write_text(queue, encoding="utf-8")
                (folder / f"{edition}_triaged.txt").write_text(evidence, encoding="utf-8")
            inputs = {p: p.read_bytes() for p in source.rglob("*.txt")}
            subprocess.run(
                [sys.executable, str(root / SCRIPT.name)],
                check=True,
                env=dict(os.environ, SSC_DIR=str(source), SANSKRIT_UTIL_PY=str(transliterator)),
            )
            report = (root / "A_TYPO_QUEUE.md").read_text(encoding="utf-8")
            cards = [line for line in report.splitlines() if line.startswith(("| MW ", "| PWG "))]
            self.assertEqual(len(cards), 2)
            self.assertIn("**2** body-confirmed FILE-FIRST typos", report)
            self.assertTrue(cards[0].startswith("| MW "))
            self.assertIn(r"first \| witness", cards[0])
            self.assertIn("second witness", cards[0])
            self.assertEqual(cards[0].count("[page-a]"), 1)
            self.assertNotIn("[different-right]", report)
            self.assertNotIn("[other-edition]", cards[0])
            self.assertIn("[other-edition]", cards[1])
            self.assertNotIn("[page-a]", cards[1])
            self.assertEqual({p: p.read_bytes() for p in inputs}, inputs)


if __name__ == "__main__":
    unittest.main()
