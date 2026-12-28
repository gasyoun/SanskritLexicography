#!/usr/bin/env python
"""H1350 W1.8 -- additive OntoLex sidecar: attach W1.7's <ab>s.</ab> xref edges.

ADDITIVE ONLY (the fence, verbatim: "the German lemma/text nodes are never
altered, only new sibling properties added"). Rather than deep-editing the
900-line export_lod.py de-lexicon exporter under this pass's time budget,
this script emits a SEPARATE small Turtle graph of `pwglex:seeAlso` triples
from an existing `entry/<key1>/de` IRI (minted by the unmodified exporter,
same iri_local() encoding reused here so the IRIs collide correctly) to a
`lemma/<target>` IRI. A unique unsuffixed entry remains the default for a
single-key match without a supplied mapping for that key.
For homographs supply a reviewed --owners JSON file with
base_sha256 and pwg_sha256 for the exact input files and a records array:
[{"k1":"demo","L":"10.1","entry":"demo-2"}]. Keep L as a string.
An entry suffix is an export counter, never a PWG record number. Unresolved
candidates go to <output>.unresolved.jsonl, outside the Turtle graph.

    python extend_ontolex_xrefs.py --base-ttl <path> --base-iri <iri>
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import resolve_xrefs
from export_lod import iri_local


def entries_in(base_ttl_path, base_iri):
    """Read German entry IDs in export_lod.emit_de_card's line format."""
    pat = re.compile(r'^<' + re.escape(base_iri) + r'entry/([A-Za-z0-9_]+(?:-[0-9]+)?)/de> a ontolex:LexicalEntry\b')
    found = set()
    with open(base_ttl_path, encoding='utf-8') as f:
        for line in f:
            m = pat.search(line)
            if m:
                found.add(m.group(1))
    return found


def load_owners(path, base_ttl, entries):
    owners = {}
    if not path:
        return owners
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    for field, source in [('base_sha256', base_ttl), ('pwg_sha256', resolve_xrefs.PWG)]:
        digest = hashlib.sha256()
        with open(source, 'rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                digest.update(chunk)
        if digest.hexdigest() != data[field]:
            raise ValueError(f'{field} mismatch in ownership file')
    for row in data['records']:
        key, record, entry = row['k1'], row['L'], row['entry']
        if not isinstance(record, str) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', record):
            raise ValueError('expected a PWG L string')
        if entry not in entries or entry.partition('-')[0] != iri_local(key):
            raise ValueError(f'entry does not match base and key: {entry}')
        owners.setdefault((key, record), set()).add(entry)
    return owners


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-ttl', required=True)
    ap.add_argument('--base-iri', default='https://w3id.org/sanskrit-lexicon/repwg/')
    ap.add_argument('--out', default=None)
    ap.add_argument('--owners', help='reviewed PWG record to entry mapping (see module docstring)')
    args = ap.parse_args()

    entry_ids = entries_in(args.base_ttl, args.base_iri)
    owners = load_owners(args.owners, args.base_ttl, entry_ids)
    mapped_keys = {key for key, _ in owners}
    # map iri_local(key1) (bare, no homograph suffix) -> the full entry ids sharing it
    by_bare = {}
    for eid in entry_ids:
        bare = eid.split('-')[0]
        by_bare.setdefault(bare, []).append(eid)

    edges, _ = resolve_xrefs.extract()
    triples = []
    held = []
    for e in edges:
        bare = iri_local(e['k1'])
        candidates = by_bare.get(bare, [])
        if not candidates:
            continue  # outside the exported subset
        exact = owners.get((e['k1'], e['L']), set())
        if len(exact) == 1:
            eid = next(iter(exact))
        elif e['k1'] not in mapped_keys and candidates == [bare]:
            eid = bare
        else:
            held.append(dict(e, candidates=sorted(candidates)))
            continue
        triples.append((eid, e['target']))

    out_path = args.out or os.path.join(os.path.dirname(args.base_ttl), 'pwg_de_lexicon_xrefs_h1350.ttl')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('# H1350 W1.8 -- additive xref sidecar (pwglex:seeAlso), layered onto pwg_de_lexicon.ttl\n')
        f.write('# generator: RussianTranslation/src/extend_ontolex_xrefs.py, source edges: resolve_xrefs.py (W1.7)\n')
        f.write('@prefix pwglex: <{}vocab#> .\n'.format(args.base_iri))
        f.write('@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .\n\n')
        for eid, target in triples:
            f.write('<{}entry/{}/de> pwglex:seeAlso <{}lemma/{}> .\n'.format(args.base_iri, eid, args.base_iri, iri_local(target)))
    with open(out_path + '.unresolved.jsonl', 'w', encoding='utf-8') as f:
        for row in held:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(f'held {len(held)} unresolved source records for review')
    print(f'wrote {out_path} ({len(triples)} pwglex:seeAlso triples over {len(set(t[0] for t in triples))} entries)')


if __name__ == '__main__':
    main()
