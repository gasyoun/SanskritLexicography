#!/usr/bin/env python
r"""Propose the 500 PWG headwords to finish end to end (translate, human-approve, publish).

Three groups, in this order of admission:
  verb     every bare root of Leonchenko's all-period core (pril10); prefixed core verbs
           are folded into their root, because PWG prints them there
  function the commonest pronouns and indeclinables (pril10 leaves them out)
  nominal  every pril10 nominal, then the most frequent pril5 nominals
           attested in at least 5 of its 7 periods

DCS lemmas are mapped onto PWG's own spelling first (kf -> kar, pitf -> pitar, dfS -> darS):
an exact join drops kr, the commonest verb. A lemma that still finds no PWG entry is
reported, never silently skipped.

  python src/build_core500.py            write pwg_ru/core500/core500.tsv + summary JSON
  python src/build_core500.py --check    exit 1 if the committed files differ
"""
import argparse
import json
import os
import re
import sys

from sibling_root import sibling_root

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
CORES = os.path.join(HERE, 'pilot', 'lexical_cores')
OUT = os.path.join(HERE, '..', 'pwg_ru', 'core500')
SIZE, N_FUNCTION = 500, 75
MIN_SPREAD = 5           # of the 7 periods: keeps out words only one genre uses
MIN_CHARS = 100          # below this a PWG record is only a cross-reference

# DCS lemma -> PWG k1, where the two dictionaries spell the stem differently.
RESPELL = dict(p.split(':') for p in '''
kf:kar mf:mar hf:har Bf:Bar Df:Dar tf:tar pf:par dfS:darS vft:vart sfj:sarj vfD:varD
spfS:sparS pracC:praC grah:graB Bakzay:Bakz kalpay:kalp Iray:Ir smf:smar
mahat:mahant pitf:pitar mAtf:mAtar nf:nar BrAtf:BrAtar Bartf:Bartar svasf:svasar kartf:kartar
jagant:jagat Bagavat:Bagavant Bavat:Bavant sat:sant asat:asant vidvas:vidvaMs balavat:balavant
devI:deva mAyA:mAya nadI:nada CAyA:CAya jihvA:jihva SAKA:SAKa sarasvatI:sarasvant
saumya:somya vaiSya:vESya ahar:ahan rAtri:rAtrI samyak:samyaYc oM:om nArI:nAra mahI:mah tvad:tva tAvat:tAvant yAvat:yAvant BUyas:BUyaMs
'''.split())

# Core verbs PWG prints inside a root's article: DCS lemma -> (root k1, prefix; '' = causative).
PREFIXED = {k: (r, p) for k, r, p in (x.split(':') for x in '''
prAp:Ap:pra Agam:gam:A pravac:vac:pra viDA:DA:vi praviS:viS:pra AdA:dA:A vijYA:jYA:vi
sampad:pad:sam upe:i:upa utTA:sTA:ud pratizWA:sTA:prati pradA:dA:pra prAh:ah:pra
samBU:BU:sam praSaMs:SaMs:pra prayam:yam:pra Avf:var:A Aruh:ruh:A vimuc:muc:vi
pratipad:pad:prati udDf:har:ud AnI:nI:A AraB:raB:A Ahf:har:A niDA:DA:ni saMsTA:sTA:sam
ADA:DA:A atI:i:ati udi:i:ud nirmA:mA:nis saMskf:kar:sam saMtap:tap:sam vitan:tan:vi
DAray:Dar: janay:jan: nASay:naS:
'''.split())}
NOT_FUNCTION = {'vat', 'a', 'an', 'pra', 'sam', 'vi', 'mad'}   # affixes; mad arrives as a verb


def read_tsv(path):
    with open(path, encoding='utf-8') as f:
        head = f.readline().rstrip('\n').split('\t')
        return [dict(zip(head, line.rstrip('\n').split('\t'))) for line in f]


def read_pwg(path):
    """k1 -> records, text size and sense blocks, split into simplex and per-prefix parts."""
    entries, cur, part = {}, None, ''
    with open(path, encoding='utf-8') as f:
        for line in f:
            if line.startswith('<L>'):
                key = re.search(r'<k1>([^<]*)', line).group(1)
                cur = entries.setdefault(key, {'recs': 0, 'parts': {}})
                cur['recs'] += 1
                part = ''
                blocks = 1
            elif cur is None or line.startswith('<LEND>'):
                continue
            else:
                blocks = line.count('<div')
                m = re.match(r'<div n="p">\W*\{#([^#]*)#\}', line)
                if m:
                    part = m.group(1)
            chars, n = cur['parts'].get(part, (0, 0))
            text = '' if line.startswith('<L>') else re.sub(r'<[^>]+>', '', line)
            cur['parts'][part] = (chars + len(text), n + blocks)
    return entries


def build():
    github = sibling_root(HERE)
    feed = read_tsv(os.path.join(github, 'kosha', 'data', 'frequency', 'lemma_frequency.tsv'))
    pwg = read_pwg(os.path.join(github, 'csl-orig', 'v02', 'pwg', 'pwg.txt'))
    freq = {r['lemma_slp1']: int(r['count_all'] or 0) for r in feed}
    pril10 = read_tsv(os.path.join(CORES, 'pril10.tsv'))
    pril5 = read_tsv(os.path.join(CORES, 'pril5.tsv'))
    rows, missing = {}, []

    def size(key):
        return sum(c for c, _ in pwg.get(key, {'parts': {}})['parts'].values())

    def add(lemma, group, prefix=None, key=None):
        key = key or RESPELL.get(lemma, lemma)
        if size(key) < MIN_CHARS:
            missing.append(lemma)
            return
        row = rows.setdefault(key, {'k1': key, 'group': group, 'lemmas': [], 'freq': 0, 'prefixes': []})
        row['lemmas'].append(lemma)
        row['freq'] += freq.get(lemma, 0)
        if prefix:
            row['prefixes'].append(prefix)

    for r in pril10:
        if r['pos'] == 'v':
            root, prefix = PREFIXED.get(r['slp1'], (None, None))
            add(r['slp1'], 'verb', prefix, root)
    function = [r['lemma_slp1'] for r in feed if r['grammar_all'] in ('ind', 'pron')
                and r['lemma_slp1'] not in NOT_FUNCTION]
    for lemma in function:
        if sum(r['group'] == 'function' for r in rows.values()) == N_FUNCTION:
            break
        add(lemma, 'function')
    for r in pril10:
        if r['pos'] != 'v':
            add(r['slp1'], 'nominal')
    seen = {r['slp1'] for r in pril10}
    fill = sorted((r for r in pril5 if r['pos'] != 'v' and r['slp1'] not in seen
                   and int(r['period_spread']) >= MIN_SPREAD),
                  key=lambda r: (-freq.get(r['slp1'], 0), r['slp1']))
    for r in fill:
        if len(rows) >= SIZE:
            break
        add(r['slp1'], 'nominal')

    for row in rows.values():
        parts = pwg[row['k1']]['parts']
        scope = [''] + row['prefixes']   # other prefixed verbs wait for a later wave
        for p in row['prefixes']:
            if p not in parts:
                missing.append(f"{row['k1']}+{p}")
        row['chars'] = sum(parts.get(p, (0, 0))[0] for p in scope)
        row['blocks'] = sum(parts.get(p, (0, 0))[1] for p in scope)
        row['full_chars'] = size(row['k1'])
        row['full_blocks'] = sum(b for _, b in parts.values())
    ranked = sorted(rows.values(), key=lambda r: (-r['freq'], r['k1']))
    return ranked, missing


def render(rows, missing):
    lines = ['rank\tk1\tdcs_lemma\tgroup\tdcs_count\tprefixes\tblocks']
    for i, r in enumerate(rows, 1):
        lemmas = '' if r['lemmas'] == [r['k1']] else ','.join(r['lemmas'])
        lines.append('\t'.join(map(str, (i, r['k1'], lemmas, r['group'][0], r['freq'],
                                         ','.join(r['prefixes']), r['blocks']))))
    groups = {}
    for g in ('verb', 'function', 'nominal'):
        sub = [r for r in rows if r['group'] == g]
        groups[g] = {'headwords': len(sub), **{k: sum(r[k] for r in sub) for k in
                                               ('blocks', 'chars', 'full_blocks', 'full_chars')}}
    summary = {'headwords': len(rows), 'groups': groups,
               'total': {k: sum(g[k] for g in groups.values()) for k in
                         ('blocks', 'chars', 'full_blocks', 'full_chars')},
               'lemmas_without_pwg_entry': missing}
    return {'core500.tsv': '\n'.join(lines) + '\n',
            'core500.summary.json': json.dumps(summary, ensure_ascii=False, indent=1) + '\n'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    files = render(*build())
    stale = []
    for name, text in files.items():
        path = os.path.join(OUT, name)
        if args.check:
            old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
            stale += [name] if old != text else []
        else:
            os.makedirs(OUT, exist_ok=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
    if stale:
        sys.exit(f'core500 is stale: {stale}')
    print(files['core500.summary.json'])


if __name__ == '__main__':
    main()
