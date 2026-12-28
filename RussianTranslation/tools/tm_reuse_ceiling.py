#!/usr/bin/env python
"""Read-only: how much can the PWG translation memory reuse, and at which unit?

Measures (1) how often PWG text repeats at entry and at gloss level, (2) how
many gloss pairs the existing Russian yields and how far they reach into
lemmas that are not translated yet, (3) how often one German gloss has several
Russian renderings, (4) how far the published pack is behind the live store.

  python tools/tm_reuse_ceiling.py --pwg PWG_TXT --store STORE_JSONL [--json OUT]
"""
import argparse
import collections
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
import pwg_tm_canonical as C
import pwg_tm_wave2_policy as W2

GLOSS = re.compile(r'\{%(.*?)%\}', re.DOTALL)
K1 = re.compile(r'<k1>([^<\n]*)')


def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def bare(s):
    """Letters only, yo folded: equal means the wording is the same."""
    return re.sub(r'[\W_]+', '', norm(s).lower().replace('ё', 'е'))


def unmarked(s):
    return norm(s.replace('{%', '').replace('%}', ''))


def repetition(items):
    c = collections.Counter(items)
    n = len(items)
    return {'occurrences': n, 'distinct': len(c), 'avoidable': n - len(c),
            'avoidable_pct': round(100 * (n - len(c)) / max(n, 1), 1)}


def jsonl(path):
    with open(path, encoding='utf-8-sig') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def harvest(pairs):
    """Positional gloss pairs, only where both sides have the same count."""
    st = collections.Counter()
    lex = collections.defaultdict(collections.Counter)
    for de, ru in pairs:
        a, b = GLOSS.findall(de or ''), GLOSS.findall(ru or '')
        if not a:
            continue
        st['rows_with_german_gloss'] += 1
        st['aligned' if len(a) == len(b) else
           'russian_has_no_marker' if not b else 'count_differs'] += 1
        if len(a) == len(b):
            for x, y in zip(a, b):
                x, y = norm(x), norm(y).replace('ё', 'е')
                if re.search('[а-яё]', y, re.IGNORECASE) and not W2.is_denied_short_gloss('{%' + x + '%}'):
                    lex[x][y] += 1
    multi = {k: v for k, v in lex.items() if len(v) > 1}
    seen = {k: v for k, v in lex.items() if sum(v.values()) > 1}
    st.update(distinct_german=len(lex), german_seen_2plus=len(seen),
              german_with_conflicting_russian=len(multi))
    return dict(st), lex


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pwg', required=True)
    ap.add_argument('--store', required=True)
    ap.add_argument('--publication', default=C.DEFAULT_PUBLICATION)
    ap.add_argument('--json')
    a = ap.parse_args()
    out = {}

    with open(a.pwg, encoding='utf-8-sig') as f:
        text = f.read()
    entries, glosses = [], []
    for rec in re.findall(r'<L>.*?<LEND>', text, re.DOTALL):
        head, body = rec.split('\n', 1)
        k1 = K1.search(head).group(1)
        entries.append(norm(body.replace('<LEND>', '')))
        glosses += [(k1, norm(g)) for g in GLOSS.findall(body)]
    out['pwg_entries'] = repetition(entries)
    out['pwg_glosses'] = repetition([g for _, g in glosses])
    for lo, hi in ((1, 1), (2, 2), (3, 5), (6, 10**6)):
        out[f"pwg_glosses_{lo}_{hi if hi < 99 else 'plus'}_words"] = repetition(
            [g for _, g in glosses if lo <= len(g.split()) <= hi])
    counts = collections.Counter(g for _, g in glosses
                                 if not W2.is_denied_short_gloss('{%' + g + '%}'))
    total = len(glosses)
    out['top_glosses_cover_pct'] = {
        n: round(100 * sum(v for _, v in counts.most_common(n)) / total, 1)
        for n in (500, 1000, 2000, 5000, 10000)}
    out['denylisted_occurrences'] = total - sum(counts.values())

    store = list(jsonl(a.store))
    pub = list(jsonl(a.publication))
    out['store_rows'] = len(store)
    out['store_review_status'] = dict(collections.Counter(r.get('review_status') for r in store))
    out['store_human_reviewed'] = sum(bool(r.get('human_review')) for r in store)
    done = {r['key1'] for r in store}
    units = [(p, u) for p in pub for u in C.sense_units(p)]
    out['publication_records'] = len(pub)
    for name, pairs in (('store', [(r['de'], r['ru']) for r in store]),
                        ('publication', [(u[1], u[2]) for _, u in units])):
        st, lex = harvest(pairs)
        single = {k for k, v in lex.items() if len(v) == 1}
        fresh = [g for k, g in glosses if k not in done]
        st['pwg_occurrences_in_untranslated_lemmas'] = len(fresh)
        st['of_those_covered_unambiguously'] = sum(g in single for g in fresh)
        st['of_those_known_but_conflicting'] = sum(g in lex and g not in single for g in fresh)
        st['conflict_examples'] = {
            k: dict(v.most_common(4)) for k, v in sorted(
                ((k, v) for k, v in lex.items() if len(v) > 1),
                key=lambda kv: -counts[kv[0]])[:12]}
        out['harvest_' + name] = st

    by = collections.defaultdict(set)
    for r in store:
        h = (r.get('provenance') or {}).get('input_raw_sha256')
        by[h, norm(r['de'])].add(norm(r['ru']))
    addr = {h for h, _ in by}
    drift = collections.Counter()
    for p, (_, de, ru, *_rest) in units:
        h = (p.get('source_hashes') or {}).get('input_raw_sha256')
        if h not in addr:
            drift['entry_not_in_store'] += 1
        elif (h, norm(de)) not in by:
            drift['german_line_differs'] += 1
        elif norm(ru) in by[h, norm(de)]:
            drift['same_russian'] += 1
        else:
            now = by[h, norm(de)]
            drift['changed_gloss_markers_only' if unmarked(ru) in map(unmarked, now) else
                  'changed_spelling_or_punctuation_only' if bare(ru) in map(bare, now) else
                  'changed_wording'] += 1
    out['publication_vs_store_senses'] = dict(drift)
    blob = json.dumps(out, ensure_ascii=False, indent=1)
    print(blob)
    if a.json:
        with open(a.json, 'w', encoding='utf-8', newline='\n') as f:
            f.write(blob + '\n')


if __name__ == '__main__':
    main()
