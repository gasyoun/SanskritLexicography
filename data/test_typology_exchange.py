import hashlib
import json
import unittest
from xml.etree import ElementTree as ET

from lexical_exchange import FRAME, SAMPLE, LANG, ONTO, TEI, render, table


class ExchangeTest(unittest.TestCase):
    def test_crosswalk(self):
        for source, n in [(SAMPLE, 79), (FRAME, 2100)]:
            product = render(source)
            self.assertEqual(product, render(source))
            root = ET.fromstring(product["index.xml"])
            self.assertEqual(root.get("type"), "lex-0")
            self.assertIsNotNone(root.find(f".//{{{TEI}}}listBibl"))
            self.assertEqual(root.find(f".//{{{TEI}}}language").get("ident"), LANG)
            entries = root.findall(f".//{{{TEI}}}entry")
            expected = {f"e-{r['dict']}-{r['l_id']}": r["k1"] for r in table(source)}
            self.assertEqual(len(expected), n)
            self.assertEqual(len(entries), n)
            xml = "{http://www.w3.org/XML/1998/namespace}"
            tei = "{" + TEI + "}"
            for entry in entries:
                self.assertEqual(entry.get("type"), "mainEntry")
                self.assertEqual(entry.get(xml + "lang"), LANG)
                self.assertEqual(entry.findtext(tei + "form/" + tei + "orth"),
                                 expected[entry.attrib[xml + "id"]])
            lines = product["index.nt"].decode().splitlines()
            self.assertEqual(len(set(lines)), 6*n)
            triples = {}
            for line in lines:
                subject, predicate, value, stop = line.split()
                self.assertEqual(stop, ".")
                triples[subject, predicate[1:-1]] = value
            observed = {}
            for (subject, predicate), obj in triples.items():
                if predicate == ONTO + "lexicalForm":
                    ident = triples[subject, "http://purl.org/dc/terms/identifier"].strip('"')
                    observed[ident] = triples[obj, ONTO + "writtenRep"]
            self.assertEqual(observed, {k: f'"{v}"@{LANG}' for k, v in expected.items()})
            for item in json.loads(product["dataset.jsonld"])["distribution"]:
                digest = hashlib.sha256(product[item["name"]]).hexdigest()
                self.assertEqual(item["sha256"], digest)
