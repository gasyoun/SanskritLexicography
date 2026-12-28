"""H290 synthetic alignment provenance regressions; no corpus I/O."""
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from build_oral_l0 import pairs_sa_plus_pdf as pair
from ingest_oral import to_corpus_rows as emit


class OralPlaceholderTest(unittest.TestCase):
    def test_duplicate_sa_and_ru_refuse(self):
        cases = [
            ("1.1 rAma\n1.1 deva", "1.1 учебный пример"),
            ("1.1 rAma", "1.1 первый пример\n1.1 второй пример"),
            ("1.1 rAma\n1.1 deva", "2.1 первый пример\n2.2 второй пример"),
            ("2.1 rAma\n2.2 deva", "1.1 первый пример\n1.1 второй пример"),
        ]
        for sa, ru in cases:
            with self.subTest(sa=sa, ru=ru):
                self.assertEqual(pair(sa, ru), [])

    def test_disjoint_explicit_refs_refuse_position_fallback(self):
        sa = "1.1 rAma\n1.2 deva"
        ru = "2.1 первый пример\n2.2 второй пример"
        self.assertEqual(pair(sa, ru), [])

    def test_placeholder_labels(self):
        for sa, ru, expected in [
            ("1.1 rAma\n1.2 deva", "1.1 первый пример\n1.2 второй пример", "placeholder-versekey"),
            ("agni indra soma\nvaruna mitra", "первый пример\nвторой пример", "placeholder-index"),
        ]:
            with self.subTest(expected=expected):
                pairs = pair(sa, ru)
                self.assertEqual(len(pairs), 2)
                rows, kept, dropped = emit(pairs, "fixture", extra={"orality": "recited", "source_type": "sa+pdf"})
                self.assertEqual((kept, dropped), (2, 0))
                self.assertEqual([r.get("align") for r in rows], [expected] * 4)

    def test_explicit_metadata_preserved(self):
        p = {"sa": "rAma", "ru": "пример", "passage": "1.1", "align": "placeholder-index"}
        rows = emit([p], "fixture", extra={"align": "explicit-reviewed"})[0]
        self.assertEqual([r.get("align") for r in rows], ["explicit-reviewed"] * 2)

    def test_missing_or_invalid_pair_metadata_not_copied(self):
        p = {"sa": "rAma", "ru": "пример", "passage": "1.1"}
        for value in [None, "", True, [], "unverified"]:
            with self.subTest(value=value):
                rows = emit([{**p, "align": value}], "fixture")[0]
                self.assertTrue(all("align" not in r for r in rows))
        self.assertTrue(all("align" not in r for r in emit([p], "fixture")[0]))


if __name__ == "__main__":
    unittest.main()
