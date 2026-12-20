import unicodedata
import unittest
from pathlib import Path
from xml.etree import ElementTree

ARCHIVE = Path(__file__).resolve().parents[1] / "HeadwordLists" / "then-2014"


class WitnessTest(unittest.TestCase):
    def test_orthography(self):
        def nfc(s):
            return unicodedata.normalize("NFC", s)

        self.assertEqual(nfc("s\u0301"), "ś")
        for a, b in [("a", "ā"), ("ś", "ṣ"), ("agní", "agni"), ("aṃśa", "aṃśaḥ")]:
            self.assertNotEqual(nfc(a), nfc(b))

    def test_archive_examples(self):
        for name, line, form in [("AP-unique-key2-36704", 4, "aMSaH"),
                                 ("BHS-unique-key2-17784", 2, "am2s4a"),
                                 ("GRA-unique-key2-10526", 2, "aMSa,")]:
            rows = (ARCHIVE / (name + ".txt")).read_text(encoding="utf-8-sig").splitlines()
            self.assertEqual(rows[line - 1], form)

    def test_record_identifier(self):
        with (ARCHIVE / "PWG-fehlerhaft-1661.txt").open(encoding="utf-8-sig") as f:
            record = ElementTree.fromstring(next(f))
        self.assertEqual(record.findtext("tail/L"), "7038")
        self.assertEqual(record.findtext("h/key1"), "aSvakandikA")
