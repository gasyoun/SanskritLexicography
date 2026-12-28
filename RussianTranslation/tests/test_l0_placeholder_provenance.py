import unittest
from xml.etree import ElementTree as ET
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from build_l0 import units_for_group as units
from build_tmx import l0_tu_xml as xml

class L0PlaceholderProvenanceTest(unittest.TestCase):
    def unit(self, sa_align=None, ru_align=None, modality="oral", commentary=False):
        sa = {"text": "rAma", "slp1": "rAma", "passage": "1.1", "modality": modality}
        ru = {"text": "пример", "passage": "1.1"}
        if sa_align is not None:
            sa["align"] = sa_align
        if ru_align is not None:
            ru["align"] = ru_align
        rows = {"sa": sa, "ru": ru}
        if commentary:
            rows["comm1"] = {"text": "комментарий", "align": ru_align}
        return list(units("fixture:1.1", rows, "fixture", {}))

    def props(self, rec, **kw):
        return {p.attrib["type"]: p.text for p in ET.fromstring(xml(rec, **kw)).findall("prop")}

    def test_marker_to_xml_and_no_automatic_grade_lift(self):
        for tag in ("placeholder-versekey", "placeholder-index"):
            with self.subTest(tag=tag):
                u = self.unit(tag, tag)[0]
                self.assertEqual(u.get("align"), tag)
                self.assertEqual(self.props(u)["align"], tag)
                self.assertEqual(self.props(u)["grade"], "C")
                self.assertEqual(self.props(u, grade="A")["grade"], "B")
                self.assertEqual(self.props(dict(u, written_agree=True), grade="A")["grade"], "A")
                self.assertEqual(self.props(dict(u, adjudicated=True), grade="A")["grade"], "A")

    def test_missing_conflicting_or_bad_marker_not_promoted(self):
        for sa, ru in [(None,"placeholder-index"), ("placeholder-index",None),
                       ("placeholder-index","placeholder-versekey"), (True,True),
                       ([],[]), ("reviewed","reviewed")]:
            with self.subTest(sa=sa,ru=ru):
                u = self.unit(sa,ru)[0]
                self.assertNotIn("align",u)
                self.assertNotIn("align",self.props(u))

    def test_no_commentary_or_written_leak(self):
        u, c = self.unit("placeholder-index","placeholder-index",commentary=True)
        self.assertNotIn("align",c)
        w = self.unit("placeholder-index","placeholder-index",modality="written")[0]
        self.assertNotIn("align",w)
        self.assertNotIn("align",self.props(dict(w, align="placeholder-index")))
        self.assertEqual(self.props(w,grade="A")["grade"],"A")

    def test_direct_tmx_marker_requires_translation_kind(self):
        base = self.unit('placeholder-index', 'placeholder-index')[0]
        for kind in ('commentary', None, '', 'unknown'):
            with self.subTest(kind=kind):
                rec = dict(base, kind=kind)
                if kind is None:
                    del rec['kind']
                self.assertNotIn('align', self.props(rec))
        self.assertEqual(self.props(base)['align'], 'placeholder-index')

if __name__ == "__main__":
    unittest.main()
