"""Produce parallel TEI and OntoLex form indexes from one pinned WS2.4 input."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET

from typology_axes import FRAME, SAMPLE, table

SNAPSHOT = "ff50ae4982012e5345c0852a7f6cbf7dd587c661"
BASE = "https://github.com/gasyoun/SanskritLexicography/blob/" + SNAPSHOT + "/data/"
TEI = "http://www.tei-c.org/ns/1.0"
LANG = "sa-Latn-x-slp1"
ONTO = "http://www.w3.org/ns/lemon/ontolex#"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
DCT = "http://purl.org/dc/terms/"
PROV = "http://www.w3.org/ns/prov#"
TITLE = "Sanskrit WS2.4 headword index"


def render(source):
    url = BASE + source.name
    fingerprint = hashlib.sha256(source.read_bytes()).hexdigest()
    expected = next(r["sha256"] for r in table(source.parent / "lexical_inventory.tsv")
                    if r["path"] == "data/" + source.name)
    if fingerprint != expected:
        raise ValueError("unverified input snapshot")
    root = ET.Element("TEI", xmlns=TEI, type="lex-0")
    sub = ET.SubElement
    header = sub(root, "teiHeader")
    desc = sub(header, "fileDesc")
    sub(sub(desc, "titleStmt"), "title").text = TITLE
    sub(sub(desc, "publicationStmt"), "authority").text = "SanskritLexicography"
    sources = sub(sub(desc, "sourceDesc"), "listBibl", type="dictionaries")
    sub(sources, "bibl").text = url
    langs = sub(sub(header, "profileDesc"), "langUsage")
    sub(langs, "language", ident=LANG, role="objectLanguage").text = "Sanskrit (SLP1)"
    body = sub(sub(root, "text"), "body")
    triples = []
    seen = set()
    for row in table(source):
        code, lid, key = (row[k] for k in ("dict", "l_id", "k1"))
        ident = f"e-{code}-{lid}"
        if (ident in seen or not re.fullmatch(r"e-[a-z0-9]+-[0-9.]+", ident)
                or not re.fullmatch("[a-zA-Z]+", key)):
            raise ValueError(f"unexpected key or duplicate ID {ident}")
        seen.add(ident)
        entry = sub(body, "entry", {"xml:id": ident, "xml:lang": LANG, "type": "mainEntry"})
        sub(sub(entry, "form", type="lemma"), "orth").text = key
        eid = uuid.uuid5(uuid.NAMESPACE_URL, url + "#" + ident).urn
        fid = uuid.uuid5(uuid.NAMESPACE_URL, url + "#" + ident + "-form").urn
        triples.extend([
            f'<{eid}> <{RDF}type> <{ONTO}LexicalEntry> .',
            f'<{eid}> <{DCT}identifier> "{ident}" .',
            f'<{eid}> <{PROV}wasDerivedFrom> <{url}> .',
            f'<{eid}> <{ONTO}lexicalForm> <{fid}> .',
            f'<{fid}> <{RDF}type> <{ONTO}Form> .',
            f'<{fid}> <{ONTO}writtenRep> "{key}"@{LANG} .',
        ])
    ET.indent(root)
    xml = ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"
    rdf = ("\n".join(triples) + "\n").encode()
    metadata = {
        "@context": "https://schema.org", "@type": "Dataset",
        "name": TITLE + " (" + source.stem + ")",
        "identifier": uuid.uuid5(uuid.NAMESPACE_URL, url + "#form-index").urn,
        "isBasedOn": url, "version": SNAPSHOT, "inLanguage": LANG,
        "description": f"{len(seen)} source records with SLP1 keys. No inferred senses.",
        "usageInfo": "Check repository and underlying source terms before redistribution.",
        "measurementTechnique": "One dictionary identifier and literal k1 per entry",
        "distribution": [
            {"@type": "DataDownload", "name": filename, "encodingFormat": mime,
             "sha256": hashlib.sha256(content).hexdigest()}
            for filename, mime, content in [("index.xml", "application/tei+xml", xml),
                                            ("index.nt", "application/n-triples", rdf)]
        ],
    }
    return {"index.xml": xml, "index.nt": rdf,
            "dataset.jsonld": (json.dumps(metadata, indent=2) + "\n").encode()}


def validate_schema(xml, schema, jing):
    digest = hashlib.sha256(schema.read_bytes()).hexdigest()
    if digest != "35e73fef48526634714bdf3d16b924f958fca078a903d0bdc2dd4d7d116d1aaa":
        raise ValueError("expected TEI Lex-0 v0.9.5 RNG")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "index.xml"
        path.write_bytes(xml)
        command = ["java", "-jar", str(jing)] if jing else ["jing"]
        subprocess.run([*command, str(schema.resolve()), str(path)], check=True, timeout=90)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory")
    parser.add_argument("--pool", action="store_true")
    parser.add_argument("--rng", type=Path, help="local TEI Lex-0 v0.9.5 RNG (requires Jing)")
    parser.add_argument("--jing", type=Path, help="Jing JAR instead of jing on PATH")
    args = parser.parse_args()
    if args.jing and not args.rng:
        parser.error("--jing requires --rng")
    products = render(FRAME if args.pool else SAMPLE)
    if args.rng:
        validate_schema(products["index.xml"], args.rng, args.jing)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in products.items():
        (args.output / name).write_bytes(data)
