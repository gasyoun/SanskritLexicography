import tempfile
import unittest
from pathlib import Path

from definition_typology_classifier import scored_rows

GOLD = Path(__file__).with_name("definition_typology_gold.tsv")


class SampleTest(unittest.TestCase):
    def test_scores(self):
        for replay, expected, changes, lists in [(False, 63, 0, 5), (True, 55, 14, 1)]:
            rows = list(scored_rows(GOLD, replay=replay))
            self.assertEqual(len(rows), 79)
            self.assertEqual(sum(p == g for _, p, g in rows), expected)
            self.assertEqual(sum(s != p for s, p, _ in rows), changes)
            self.assertEqual(sum(p == g == "synonym" for _, p, g in rows), lists)
            self.assertEqual(sum(g == "synonym" for _, _, g in rows), 14)

    def test_invalid_samples(self):
        header, row = GOLD.read_text(encoding="utf-8").splitlines()[:2]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.tsv"
            for bad in [row + "\n" + row, row.replace("synonym", "unknown"), "short"]:
                path.write_text(header + "\n" + bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    list(scored_rows(path, replay=True))
