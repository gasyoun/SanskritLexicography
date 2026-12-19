"""Offline CLI checks for the headword overlap matrix on invented memberships."""

import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("headword_overlap_matrix.py")
MATRIX = "headword_overlap_matrix.tsv"
UNIQUE = "headword_unique_counts.tsv"


def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8")), delimiter="\t"))


class HeadwordOverlapMatrixTest(unittest.TestCase):
    def build(self, memberships):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            union = root / "fixture.tsv"
            union.write_text("headword\tdicts\n" + "\n".join(memberships) + "\n",
                             encoding="utf-8")
            output = root / "output"
            output.mkdir()
            result = subprocess.run(
                [sys.executable, "-IB", str(SCRIPT), "--union", str(union),
                 "--outdir", str(output)],
                cwd=root, capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return (output / MATRIX).read_bytes(), (output / UNIQUE).read_bytes()

    def test_overlap_unique_counts_and_jaccard(self):
        matrix, unique = self.build(["a\tleft", "b\tleft right", "c\tright"])
        self.assertEqual(rows(matrix), [{
            "dict_a": "left", "dict_b": "right", "shared": "1",
            "union": "3", "jaccard": "0.3333",
        }])
        self.assertEqual(rows(unique), [
            {"dict": code, "headwords": "2", "unique_to_dict": "1", "unique_share": "0.5000"}
            for code in ("left", "right")
        ])

    def test_row_and_dictionary_order_leave_both_tsvs_byte_identical(self):
        original = self.build(["a\tleft", "b\tleft right", "c\tright"])
        permuted = self.build(["c\tright", "b\tright left", "a\tleft"])
        self.assertEqual(original, permuted)


if __name__ == "__main__":
    unittest.main()
