import tempfile
import unittest
from pathlib import Path

from typology_axes import FIELDS, compare, frame


class ReviewTest(unittest.TestCase):
    def test_population(self):
        self.assertEqual(len(frame()), 2100)

    def test_independent_axes(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = [Path(folder) / name for name in ("a", "b")]
            keys = {("mw", "1", "a"), ("mw", "2", "a")}
            header = "\t".join(FIELDS) + "\n"
            rows = "mw\t1\ta\tA\tlist\ttranslation\tp.1\nmw\t2\ta\tA\tlist\tsynonymy\tp.2\n"
            a.write_text(header + rows, encoding="utf-8")
            other = rows.replace("\tA\t", "\tB\t")
            b.write_text(header + other.replace("synonymy", "translation"), encoding="utf-8")
            result = compare(a, b, keys)
            self.assertIsNone(result["form"]["kappa"])
            self.assertEqual(result["relation"]["kappa"], 0)
            self.assertEqual(result["adjudicate"], [("mw", "2", "a")])
            for invalid in [rows, other * 2, other.splitlines()[0],
                            other.replace("p.2", ""), other.replace("list", "wrong")]:
                b.write_text(header + invalid, encoding="utf-8")
                with self.assertRaises(ValueError):
                    compare(a, b, keys)
