#!/usr/bin/env python
"""Remove one edition layer from the published DE sidecar files.

v1.0.0 of the DE edition graph (10.5281/zenodo.21961710) carried 432 senses of
the Halle Nachtragswoerterbuch (NWS), which states no licence, and labelled the
files Public Domain / CC BY-SA 4.0. The German text of the other four editions
is Cologne's, under CC BY-NC-SA 3.0 (PWKVN: CC BY 4.0).

This script writes the published files again without that layer and with the
right licence. It reads the published bytes, not the translation store, so later
changes of the store or of the extractors cannot get in.

A sense belongs to the layer if its edition says so OR its sense tag names the
layer (``NWS-1``): v1.0.0 filed 112 Halle senses under the edition ``pwg``.

What is removed with the layer:
  * its senses, with their government / form-note / gloss-span / relation nodes;
  * entries and lemmas that have no sense left;
  * citation records that no remaining sense refers to.
TEI ``bibl-NNN`` ids keep their numbers.

  python withhold_layer_de_sidecars.py --selftest
  python withhold_layer_de_sidecars.py run --in-dir <v1.0.0> --out-dir <new> --date 2026-12-25
  python withhold_layer_de_sidecars.py verify --in-dir <v1.0.0> --out-dir <new>

``verify`` compares both versions with an XML parser and line sets, not with the
filter's own counts.

Prior-art: NEW -- repo search 25-12-2026 for a layer filter over
``release/pwg_de_sidecars``; only the exporter exists, and it needs the store.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

TTL, TEI, MANIFEST = ('pwg_de_edition.ttl', 'pwg_de_edition.tei.xml',
                      'pwg_de_edition.manifest.json')
BASE = 'https://w3id.org/sanskrit-lexicon/repwg/'
NC = 'https://creativecommons.org/licenses/by-nc-sa/3.0/'
PDM = 'https://creativecommons.org/publicdomain/mark/1.0/'
OLD_TITLE, NEW_TITLE = '(PWG/PW/SCH/PWKVN/NWS)', '(PWG/PW/SCH/PWKVN)'
TEI_OLD_LICENCE = ('<licence target="%s">Public Domain Mark 1.0 '
                   '(19th-c. German editions)</licence>' % PDM)
TEI_NEW_LICENCE = ('<licence target="%s">CC BY-NC-SA 3.0, the terms of the '
                   'Cologne digital edition</licence>' % NC)

REF = re.compile(r'<%scitation/[^>]*>' % re.escape(BASE))
SENSE_IRI = re.compile(r'<%ssense/[^>]*>' % re.escape(BASE))
#: node type -> manifest counter
SATELLITES = {'pwglex:Government': 'government', 'pwglex:FormNote': 'form_notes',
              'pwglex:GlossSpan': 'gloss_spans',
              'vartrans:SenseRelation': 'edition_rel'}


def swap_once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise SystemExit('%s: expected 1 occurrence, found %d' % (what, text.count(old)))
    return text.replace(old, new)


# --------------------------------------------------------------------------- #
def ttl_blocks(text: str):
    """Statements as (subject, type, text). Comments and blanks pass through
    with subject None. A statement ends at the first line that ends in ' .'."""
    buf: list[str] = []
    for line in text.splitlines(keepends=True):
        if not buf and (line.startswith(('#', '@')) or not line.strip()):
            yield None, None, line
            continue
        buf.append(line)
        if line.rstrip('\n').endswith(' .'):
            m = re.match(r'(\S+) a ([\w:]+)', buf[0])
            yield (m.group(1), m.group(2), ''.join(buf)) if m else (None, None, ''.join(buf))
            buf = []
    if buf:
        raise SystemExit('TTL: unterminated statement %r' % buf[0][:80])


def filter_ttl(text: str, layer: str, date: str):
    edition = '<%sedition/%s>' % (BASE, layer)
    tag = re.compile(r'  pwglex:senseTag "[^"\n]*%s' % layer, re.I)
    removed: collections.Counter = collections.Counter()
    blocks = list(ttl_blocks(text))
    dropped_senses = {s for s, t, b in blocks if t == 'ontolex:LexicalSense'
                      and ('  pwglex:edition %s ;' % edition in b or tag.search(b))}

    # which entries survive, and hence which lemmas
    kept_lemmas = set()
    for s, t, b in blocks:
        if t == 'ontolex:LexicalEntry' and set(SENSE_IRI.findall(b)) - dropped_senses:
            kept_lemmas.add(re.search(r'ontolex:canonicalForm (\S+) ;', b).group(1))

    out, refs, in_dropped = [], set(), False
    for s, t, b in blocks:
        if t == 'ontolex:LexicalSense':
            in_dropped = s in dropped_senses
            if in_dropped:
                removed['senses'] += 1
                removed['of ' + re.search(r'edition/(\w+)> ;', b).group(1)] += 1
                continue
            refs.update(REF.findall(b))
        elif t in SATELLITES:
            # satellites directly follow their sense in the export
            if in_dropped:
                removed[SATELLITES[t]] += 1
                continue
        elif t == 'ontolex:LexicalEntry':
            in_dropped = False
            head, tail = b.split('  ontolex:sense ', 1)
            keep = [i for i in SENSE_IRI.findall(tail) if i not in dropped_senses]
            if not keep:
                removed['entries'] += 1
                continue
            b = head + '  ontolex:sense ' + ', '.join(keep) + ' .\n'
        elif t == 'ontolex:Form':
            if s not in kept_lemmas:
                removed['lemmas'] += 1
                continue
        elif s == edition:
            removed['editions'] += 1
            continue
        out.append((s, t, b))

    final = []
    for s, t, b in out:
        if t == 'pwglex:Citation' and s not in refs:
            removed['citation_records'] += 1
            continue
        final.append(b)
    new = ''.join(final)
    new = swap_once(new, OLD_TITLE, NEW_TITLE, 'TTL title')
    new = swap_once(new, 'dct:license <%s> ;' % PDM, 'dct:license <%s> ;' % NC, 'TTL licence')
    new = swap_once(new, '  dct:created "', '  dct:modified "%s"^^xsd:date ;\n  dct:created "' % date,
                    'TTL date')
    return new, removed


def filter_tei(text: str, layer: str, date: str):
    removed: collections.Counter = collections.Counter()
    lines = text.splitlines(keepends=True)
    body, used, i = [], set(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('    <entry '):
            j = next(k for k in range(i, len(lines)) if lines[k] == '    </entry>\n')
            entry, kept, k = [], 0, i
            while k <= j:
                if lines[k].startswith('      <sense '):
                    e = next(n for n in range(k, j) if lines[n] == '      </sense>\n')
                    sense = lines[k:e + 1]
                    n, src = re.search(r' n="([^"]*)" source="#edition-(\w+)">',
                                       lines[k]).groups()
                    if src == layer or layer in n.lower():
                        removed['senses'] += 1
                        removed['of ' + src] += 1
                        removed['citation_edges'] += sum(
                            '<cit type="citation">' in x for x in sense)
                    else:
                        kept += 1
                        entry += sense
                        for x in sense:
                            used.update(re.findall(r' corresp="#(bibl-\d+)"', x))
                    k = e + 1
                else:
                    entry.append(lines[k])
                    k += 1
            if kept:
                body += entry
            else:
                removed['entries'] += 1
            i = j + 1
            continue
        body.append(line)
        i += 1

    out = []
    for line in body:
        m = re.match(r'\s+<bibl xml:id="(bibl-\d+)"', line)
        if m and m.group(1) not in used:
            removed['citation_records'] += 1
            continue
        if re.match(r'\s+<bibl xml:id="edition-%s"' % layer, line):
            removed['editions'] += 1
            continue
        out.append(line)
    new = ''.join(out)
    new = swap_once(new, OLD_TITLE, NEW_TITLE, 'TEI title')
    new = swap_once(new, TEI_OLD_LICENCE, TEI_NEW_LICENCE, 'TEI licence')
    new = swap_once(new, '  </teiHeader>\n',
                    '    <revisionDesc><change when="%s">%s layer removed, licence corrected.'
                    '</change></revisionDesc>\n  </teiHeader>\n' % (date, layer.upper()),
                    'TEI header')
    return new, removed


def filter_manifest(old: dict, layer: str, date: str, ttl: collections.Counter,
                    tei: collections.Counter) -> dict:
    for k in {'senses', 'entries', 'citation_records', 'editions'} | {
            k for k in {*ttl, *tei} if k.startswith('of ')}:
        if ttl[k] != tei[k]:
            raise SystemExit('TTL and TEI disagree on removed %s: %d / %d'
                             % (k, ttl[k], tei[k]))
    new = json.loads(json.dumps(old))
    for k in new['layer_rows']:
        new['layer_rows'][k] -= ttl['of ' + k]
    if new['layer_rows'].pop(layer) != 0:
        raise SystemExit('manifest and files disagree on the layer size')
    new['entries'] -= ttl['entries']
    new['exported_rows'] -= ttl['senses']
    new['source_rows'] -= ttl['senses']
    for k in ('government', 'form_notes', 'gloss_spans', 'edition_rel'):
        new['layer_counts'][k] -= ttl[k]
    new['layer_counts']['citation_edges'] -= tei['citation_edges']
    new['corrected_at'] = date
    new['derived_from'] = '10.5281/zenodo.21961710'
    new['withheld'] = {'layer': layer, 'senses_by_published_edition': {
        k[3:]: v for k, v in sorted(ttl.items()) if k.startswith('of ')}}
    new['license'] = 'CC-BY-NC-SA-3.0'
    return new


# --------------------------------------------------------------------------- #
def read(d: str, name: str) -> str:
    with open(os.path.join(d, name), encoding='utf-8', newline='') as f:
        return f.read()


def write(d: str, name: str, text: str) -> None:
    with open(os.path.join(d, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def run(args) -> None:
    ttl, rt = filter_ttl(read(args.in_dir, TTL), args.layer, args.date)
    tei, rx = filter_tei(read(args.in_dir, TEI), args.layer, args.date)
    man = filter_manifest(json.loads(read(args.in_dir, MANIFEST)), args.layer,
                          args.date, rt, rx)
    os.makedirs(args.out_dir, exist_ok=True)
    write(args.out_dir, TTL, ttl)
    write(args.out_dir, TEI, tei)
    write(args.out_dir, MANIFEST,
          json.dumps(man, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    print('removed (TTL):', dict(rt))
    print('removed (TEI):', dict(rx))
    print('left: %d entries / %d senses %s'
          % (man['entries'], man['exported_rows'], man['layer_rows']))


T = '{http://www.tei-c.org/ns/1.0}'
XID = '{http://www.w3.org/XML/1998/namespace}id'


def tei_facts(text: str, layer: str) -> dict:
    root = ET.fromstring(text.encode('utf-8'))
    senses = {s.get(XID): ET.tostring(s).rstrip() for s in root.iter(T + 'sense')}
    of_layer = {s.get(XID) for s in root.iter(T + 'sense')
                if s.get('source') == '#edition-' + layer
                or layer in s.get('n').lower()}
    ids = {e.get(XID) for e in root.iter() if e.get(XID)}
    dangling = [v for e in root.iter() for a in ('corresp', 'source', 'target')
                for v in [e.get(a)] if v and v.startswith('#') and v[1:] not in ids]
    return {'senses': senses, 'of_layer': of_layer, 'dangling': dangling,
            'entries': sum(1 for _ in root.iter(T + 'entry')),
            'empty_entries': sum(1 for e in root.iter(T + 'entry') if e.find(T + 'sense') is None),
            'citation_edges': sum(1 for c in root.iter(T + 'cit') if c.get('type') == 'citation'),
            'editions': collections.Counter(
                s.get('source')[9:] for s in root.iter(T + 'sense'))}


def compare(old_ttl, new_ttl, old_tei, new_tei, man, layer) -> list[str]:
    bad = []
    o, n = tei_facts(old_tei, layer), tei_facts(new_tei, layer)
    if n['of_layer']:
        bad.append('TEI still holds %d senses of the layer' % len(n['of_layer']))
    if set(n['senses']) != set(o['senses']) - o['of_layer']:
        bad.append('TEI: kept senses are not exactly the other layers')
    changed = [k for k, v in n['senses'].items() if o['senses'].get(k) != v]
    if changed:
        bad.append('TEI: %d kept senses changed' % len(changed))
    if n['dangling'] or n['empty_entries']:
        bad.append('TEI: %d dangling pointers, %d empty entries'
                   % (len(n['dangling']), n['empty_entries']))
    if (n['entries'], len(n['senses']), dict(n['editions']), n['citation_edges']) != (
            man['entries'], man['exported_rows'], man['layer_rows'],
            man['layer_counts']['citation_edges']):
        bad.append('manifest does not match the TEI')

    new_lines = collections.Counter(new_ttl.splitlines())
    added = new_lines - collections.Counter(old_ttl.splitlines())
    added_other = [x for x in added if not x.startswith(
        ('  ontolex:sense ', '  dct:license ', '  dct:modified ', '  rdfs:label "PWG German'))]
    if added_other:
        bad.append('TTL: unexpected new lines %r' % added_other[:3])
    if re.search(r'/%s[/>]' % layer, new_ttl) or re.search(r'\b%s\b' % layer.upper(), new_ttl):
        bad.append('TTL still mentions the layer')
    subjects = set(re.findall(r'^(<[^>]+>) a ', new_ttl, re.M))
    used = {i for i in re.findall(r'<%s(?:sense|entry|lemma|citation|government|formnote|'
                                  r'glossspan|edition)/[^>]*>' % re.escape(BASE), new_ttl)}
    if used - subjects:
        bad.append('TTL: %d dangling IRIs, e.g. %s' % (len(used - subjects),
                                                     sorted(used - subjects)[:2]))
    for node, key in SATELLITES.items():
        if new_ttl.count(' a %s ;' % node) != man['layer_counts'][key]:
            bad.append('manifest does not match the TTL on %s' % key)
    if new_ttl.count(' a ontolex:LexicalSense ;') != man['exported_rows']:
        bad.append('manifest does not match the TTL on senses')
    if new_ttl.count(' a ontolex:LexicalEntry ;') != man['entries']:
        bad.append('manifest does not match the TTL on entries')
    for t, w in ((new_ttl, 'TTL'), (new_tei, 'TEI')):
        if 'publicdomain' in t or NC not in t:
            bad.append('%s licence is wrong' % w)
        if re.search('[\u0400-\u04ff]', t):
            bad.append('%s holds Cyrillic' % w)
    return bad


def verify(args) -> None:
    bad = compare(read(args.in_dir, TTL), read(args.out_dir, TTL),
                  read(args.in_dir, TEI), read(args.out_dir, TEI),
                  json.loads(read(args.out_dir, MANIFEST)), args.layer)
    for b in bad:
        print('FAIL:', b)
    if bad:
        raise SystemExit(1)
    print('verify: OK')


# --------------------------------------------------------------------------- #
def selftest() -> None:
    def iri(p):
        return '<%s%s>' % (BASE, p)

    def sense(key, layer, sid, refs):
        s = '%s a ontolex:LexicalSense ;\n' % iri('sense/%s/h0/%s/%s' % (key, layer, sid))
        s += '  skos:definition "x"@de ;\n  pwglex:edition %s ;\n' % iri('edition/' + layer)
        s += '  pwglex:senseTag "%s" ;\n' % sid
        s += '  dct:references %s ;\n' % ', '.join(iri('citation/' + r) for r in refs)
        s += '  pwglex:evidenceGrade gr:pwg-de-edition .\n'
        s += '%s a vartrans:SenseRelation ;\n  rdfs:comment "r" .\n' % iri(
            'editionrel/%s/h0/%s' % (key, sid))
        return s

    def entry(key, senses):
        return ('%s a ontolex:Form, lila:Lemma ;\n  rdfs:label "l" .\n' % iri('lemma/' + key)
                + '%s a ontolex:LexicalEntry ;\n  ontolex:canonicalForm %s ;\n  ontolex:sense %s .\n'
                % (iri('entry/%s/h0/de' % key), iri('lemma/' + key),
                   ', '.join(iri('sense/%s/h0/%s/%s' % (key, l, s)) for l, s, _ in senses))
                + ''.join(sense(key, l, s, r) for l, s, r in senses) + '\n')

    # NWS-2 is filed under pwg, the way v1.0.0 misfiled 112 senses
    data = {'a': [('pwg', '1', ['r1']), ('nws', 'NWS-1', ['r1', 'r2']),
                  ('pwg', 'NWS-2', ['r2'])],
            'b': [('nws', 'NWS-1', ['r2'])]}
    ttl = ('# head\n' + iri('lexicon/x') + ' a lime:Lexicon ;\n'
           '  rdfs:label "PWG German edition graph (PWG/PW/SCH/PWKVN/NWS)"@en ;\n'
           '  dct:license <%s> ;\n  dct:created "2026-08-16"^^xsd:date .\n' % PDM
           + ''.join('%s a pwglex:Edition ; rdfs:label "%s"@en .\n' % (iri('edition/' + l), l)
                     for l in ('nws', 'pwg'))
           + ''.join(entry(k, v) for k, v in data.items())
           + ''.join('%s a pwglex:Citation, prov:Entity ;\n  rdfs:label "c" .\n'
                     % iri('citation/' + r) for r in ('r1', 'r2')))
    num = {'r1': 'bibl-001', 'r2': 'bibl-002'}
    tei = ('<?xml version="1.0" encoding="UTF-8"?>\n<TEI xmlns="http://www.tei-c.org/ns/1.0">\n'
           '  <teiHeader>\n<title>G (PWG/PW/SCH/PWKVN/NWS)</title>\n' + TEI_OLD_LICENCE + '\n'
           '          <bibl xml:id="edition-nws">N</bibl>\n          <bibl xml:id="edition-pwg">P</bibl>\n'
           '  </teiHeader>\n')
    for k, v in data.items():
        tei += '    <entry xml:id="entry-%s-h0">\n' % k
        for l, s, refs in v:
            tei += '      <sense xml:id="s-%s-%s-%s" n="%s" source="#edition-%s">\n' % (k, l, s, s, l)
            for r in refs:
                tei += ('        <cit type="citation">\n          <bibl corresp="#%s"/>\n'
                        '        </cit>\n' % num[r])
            tei += '      </sense>\n'
        tei += '    </entry>\n'
    tei += '        <bibl xml:id="bibl-001">1</bibl>\n        <bibl xml:id="bibl-002">2</bibl>\n</TEI>\n'
    man = {'entries': 2, 'exported_rows': 4, 'source_rows': 4,
           'layer_rows': {'nws': 2, 'pwg': 2},
           'layer_counts': {'government': 0, 'form_notes': 0, 'gloss_spans': 0,
                            'edition_rel': 4, 'citation_edges': 5}}
    nt, rt = filter_ttl(ttl, 'nws', '2026-12-25')
    nx, rx = filter_tei(tei, 'nws', '2026-12-25')
    nm = filter_manifest(man, 'nws', '2026-12-25', rt, rx)
    fails = compare(ttl, nt, tei, nx, nm, 'nws')
    want = {'entries': 1, 'exported_rows': 1, 'layer_rows': {'pwg': 1}}
    if {k: nm[k] for k in want} != want or nm['layer_counts']['citation_edges'] != 1:
        fails.append('counts: %r' % nm)
    # negative controls: the check must refuse the old files and a damaged new one
    if not compare(ttl, ttl, tei, tei, man, 'nws'):
        fails.append('compare accepted the unfiltered files')
    if not compare(ttl, nt.replace('"x"@de', '"y"@de'), tei, nx, nm, 'nws'):
        fails.append('compare accepted a changed Turtle line')
    if not compare(ttl, nt, tei, nx.replace('bibl-001"/>', 'bibl-002"/>'), nm, 'nws'):
        fails.append('compare accepted a changed TEI sense')
    for f in fails:
        print('FAIL:', f)
    if fails:
        raise SystemExit(1)
    print('withhold_layer_de_sidecars --selftest: OK')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', nargs='?', choices=['run', 'verify'])
    ap.add_argument('--in-dir')
    ap.add_argument('--out-dir')
    ap.add_argument('--layer', default='nws')
    ap.add_argument('--date', help='correction date, YYYY-MM-DD')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    if not (args.cmd and args.in_dir and args.out_dir) or (args.cmd == 'run' and not args.date):
        ap.error('run needs --in-dir, --out-dir and --date; verify needs both directories')
    (run if args.cmd == 'run' else verify)(args)


if __name__ == '__main__':
    main()
