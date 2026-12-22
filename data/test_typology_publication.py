"""Check published denominators, rounded shares and reproducibility inputs."""
import re
import unittest

from definition_typology_classifier import CLASSES
from lexical_inventory import TARGET, ROOT, inventory
from typology_axes import HERE, SAMPLE, frame, table


class PublicationTest(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(TARGET.read_bytes(), ("\n".join(inventory()) + "\n").encode())
        text = (ROOT / "HeadwordLists/NOW_VS_THEN.md").read_text(encoding="utf-8")
        counts = {name: int(value) for name, value in re.findall(
            r"^\| \[([^\]]+\.txt)\]\([^)]+\) \| (\d+) \|", text, re.M)}
        expected = {r["path"].split("/")[-1]: int(r["distinct_nonblank"])
                    for r in table(TARGET) if "-unique-" in r["path"]}
        self.assertEqual(counts, expected)
        self.assertEqual(sum(counts.values()), 1721983)

    def test_census(self):
        text = (HERE / "DEFINITION_TYPOLOGY_WS2_4_2026.md").read_text(encoding="utf-8")
        report = [line.replace("*", "").strip("| ").split(" | ") for line in text.splitlines()
                  if re.match(r"^\| [a-z0-9]+ \| [0-9]", line)]
        rows = list(table(HERE / "definition_typology_per_dict.tsv"))
        self.assertEqual(len(rows), 44)
        self.assertEqual(len({r["dict"] for r in rows}), 44)
        self.assertEqual(sum(int(r["entries"]) for r in rows), 1496157)
        expected = []
        for r in rows:
            size = int(r["entries"])
            self.assertEqual(sum(int(r[c]) for c in CLASSES), size, r["dict"])
            values = [r["dict"], f"{size:,}"]
            for name in CLASSES:
                share = 100 * int(r[name]) / size
                self.assertAlmostEqual(float(r[name + "_pct"]), share, delta=0.005001)
                values.append(f"{share:.1f}")
            expected.append(values)
        self.assertEqual(report, expected)
        top = sorted(rows, key=lambda r: int(r["synonym"]) / int(r["entries"]), reverse=True)
        summary = ", ".join(f"{r['dict'].upper()} {100*int(r['synonym'])/int(r['entries']):.1f}%"
                            for r in top[:5])
        self.assertIn(summary, text)

    def test_disjoint_record_ids(self):
        sample = {(r["dict"], r["l_id"]) for r in table(SAMPLE)}
        self.assertEqual(len(sample), 79)
        self.assertEqual(len({d for d, _ in sample}), 10)
        self.assertTrue(sample.isdisjoint({(d, lid) for d, lid, _ in frame()}))
