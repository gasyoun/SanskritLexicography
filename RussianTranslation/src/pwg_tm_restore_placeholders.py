#!/usr/bin/env python
"""Restore the {Tn} placeholders left in 79 published PWG TM rows (#1987).

The publication file was exported on 04-07-2026, before H1080 repaired the same
rows in the private store, and was never exported again. Nothing is guessed and
no model is called. Every restored field comes from one of three sources:

  store_exact_raw  the H1080-repaired store row bound to the same input_raw_sha256
  fragment_mask    pwg_mask re-run over the fragment's own German text
  printed_source   the csl-orig line the card was made from (two banD rows whose
                   token index lies outside its own map; H1080 quarantined them)

  python src/pwg_tm_restore_placeholders.py --build-ledger --store PATH
  python src/pwg_tm_restore_placeholders.py            # apply the committed ledger
  python src/pwg_tm_restore_placeholders.py --check    # ledger == current files
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pwg_mask
import pwg_tm_canonical as C
import pwg_tm_migrate_v1 as M

LEDGER = os.path.join(C.ROOT, 'docs', 'evidence', 'PWG_TM_PLACEHOLDER_RESTORE_2026-12-23')
PART_BYTES = 19000  # the repo's token-size gate allows 20,000 bytes per file
CANONICAL = os.path.join(C.DEFAULT_OUT_DIR, 'canonical.v1.jsonl')
TN_RE = re.compile(r'\{T(\d+)\}')
STORE_NAME = {'tag': 'sense_tag', 'german': 'de', 'russian': 'ru'}
CSL_ORIG = 'sanskrit-lexicon/csl-orig@baad5ae5c9b2370dccb65fd2f2b26f72f0b3d9db:v02/pwg/pwg.txt'
PRINTED = {
    'ban_d~~h0_11_ni': ('{T196}', '<div n="v">', 501844),
    'ban_d~~h0_21_upasam_0': ('{T235}', '<div n="1">', 502089),
}


class RestoreRefusal(RuntimeError):
    """A value could not be proved; nothing is written."""


def _norm(text):
    return re.sub(r'\s+', ' ', text or '')


def _template(text):
    return re.compile('(.*?)'.join(re.escape(p) for p in re.split(r'\{T\d+\}', text)), re.S)


def broken_fields(pub):
    """Yield (path, holder, key, sense) for every string that still has a token."""
    payload = pub['payload']
    if 'card' in payload:
        for i, rec in enumerate(payload['card'].get('records') or []):
            senses = rec.get('senses') or []
            for key, val in rec.items():
                if isinstance(val, str) and TN_RE.search(val):
                    yield 'card.records[%d].%s' % (i, key), rec, key, senses
            for j, sense in enumerate(senses):
                for key, val in sense.items():
                    if isinstance(val, str) and TN_RE.search(val):
                        yield 'card.records[%d].senses[%d].%s' % (i, j, key), sense, key, [sense]
        return
    for j, sense in enumerate(payload.get('senses') or []):
        for key, val in sense.items():
            if isinstance(val, str) and TN_RE.search(val):
                yield 'senses[%d].%s' % (j, key), sense, key, [sense]


def from_store(before, key, senses, rows):
    """The one store value that fits `before` with only its tokens replaced."""
    german = {_norm(s.get('german')) for s in senses}
    fits = {row.get(STORE_NAME.get(key, key)) or '' for row in rows
            if _norm(row.get('de')) in german}
    fits = {val for val in fits if _template(before).fullmatch(val)}
    if len(fits) != 1:
        raise RestoreRefusal('%d store values fit %r' % (len(fits), before[:80]))
    return fits.pop()


def from_mask(before, sense, source):
    _skeleton, spans, _stats = pwg_mask.mask(source)

    def value(match):
        span = spans[int(match.group(1)) - 1]
        if span not in sense['german']:
            raise RestoreRefusal('%s = %r is not in its own sense' % (match.group(0), span))
        return span
    return TN_RE.sub(value, before)


def build_ledger(publication, store_path):
    store = defaultdict(list)
    for row in C.read_jsonl(store_path):
        sha = (row.get('provenance') or {}).get('input_raw_sha256')
        store[(row.get('subcard'), sha)].append(row)
    entries = []
    for pub in C.read_jsonl(publication):
        src_key = C.src_key_of(pub)
        raw_sha = (pub.get('source_hashes') or {}).get('input_raw_sha256')
        for path, holder, key, senses in broken_fields(pub):
            before = holder[key]
            if src_key in PRINTED and key in ('german', 'russian'):
                token, value, line = PRINTED[src_key]
                after = before.replace(token, value)
                evidence = {'kind': 'printed_source', 'source': CSL_ORIG, 'line': line}
            elif 'card' in pub['payload']:
                after = from_store(before, key, senses, store[(src_key, raw_sha)])
                evidence = {'kind': 'store_exact_raw', 'input_raw_sha256': raw_sha}
            else:
                after = from_mask(before, senses[0], C.join_surfaces(pub)[0])
                evidence = {'kind': 'fragment_mask'}
            entries.append({'tm_record_id': pub['tm_record_id'], 'src_key': src_key,
                            'path': path, 'before': before, 'after': after,
                            'evidence': evidence})
    return {
        'schema': 'pwg.tm.placeholder_restore.v1',
        'publication_before_sha256': C.sha256_file(publication),
        'store_sha256': C.sha256_file(store_path),
        'rows': len({e['tm_record_id'] for e in entries}),
        'fields': len(entries),
        'by_evidence': dict(sorted(Counter(e['evidence']['kind'] for e in entries).items())),
        'entries': entries,
    }


def write_ledger(folder, ledger):
    """ledger.json holds the totals; the entries are split over entries-NN.jsonl."""
    parts, size = [[]], 0
    for entry in ledger['entries']:
        line = json.dumps(entry, ensure_ascii=False) + '\n'
        if parts[-1] and size + len(line.encode('utf-8')) > PART_BYTES:
            parts.append([])
            size = 0
        parts[-1].append(line)
        size += len(line.encode('utf-8'))
    os.makedirs(folder, exist_ok=True)
    names = ['entries-%02d.jsonl' % n for n in range(1, len(parts) + 1)]
    for name, lines in zip(names, parts):
        with open(os.path.join(folder, name), 'w', encoding='utf-8', newline='\n') as fh:
            fh.writelines(lines)
    head = {k: v for k, v in ledger.items() if k != 'entries'}
    C.write_json(os.path.join(folder, 'ledger.json'), dict(head, parts=names))


def read_ledger(folder):
    ledger = C.load_json(os.path.join(folder, 'ledger.json'))
    ledger['entries'] = [entry for name in ledger.pop('parts')
                         for entry in C.read_jsonl(os.path.join(folder, name))]
    if len(ledger['entries']) != ledger['fields']:
        raise RestoreRefusal('ledger has %d entries, its header says %d' % (
            len(ledger['entries']), ledger['fields']))
    return ledger


def restore_rows(rows, ledger):
    """Copies of `rows` with the ledger applied; refuses on any mismatch."""
    todo = defaultdict(dict)
    for entry in ledger['entries']:
        todo[entry['tm_record_id']][entry['path']] = entry
    out = []
    for row in rows:
        row = copy.deepcopy(row)
        want = todo.pop(row['tm_record_id'], {})
        for path, holder, key, _senses in list(broken_fields(row)):
            entry = want.pop(path, None)
            if entry is None or entry['before'] != holder[key]:
                raise RestoreRefusal('no ledger entry for %s %s' % (row['tm_record_id'], path))
            holder[key] = entry['after']
        if want or C.unresolved_tokens(row):
            raise RestoreRefusal('ledger and row disagree: ' + row['tm_record_id'])
        out.append(row)
    if todo:
        raise RestoreRefusal('%d ledger rows are not in the publication' % len(todo))
    return out


def rewrap(rows, old_wrapped):
    """Canonical rows keeping each record's original migration timestamp."""
    stamp = {w['tm_record_id']: w['provenance']['generated_at'] for w in old_wrapped}
    return [C.migrate_publication(r, generated_at=stamp[r['tm_record_id']]) for r in rows]


def apply(publication, canonical, ledger):
    if C.sha256_file(publication) != ledger['publication_before_sha256']:
        raise RestoreRefusal('publication file is not the one the ledger was built from')
    old_rows, old_wrapped = C.read_jsonl(publication), C.read_jsonl(canonical)
    rows = restore_rows(old_rows, ledger)
    wrapped = rewrap(rows, old_wrapped)
    touched = {e['tm_record_id'] for e in ledger['entries']}
    for old, new in zip(old_wrapped, wrapped):
        if old != new and new['tm_record_id'] not in touched:
            raise RestoreRefusal('untouched row would change: ' + new['tm_record_id'])
    C.write_jsonl(publication, rows)
    C.write_jsonl(canonical, wrapped)
    return M.write_receipt(publication, rows, wrapped, os.path.dirname(canonical), canonical)


def check(publication, ledger):
    """Every ledger value is in the current publication and no token is left."""
    rows = {r['tm_record_id']: r for r in C.read_jsonl(publication)}
    bad = [rid for rid, row in rows.items() if C.unresolved_tokens(row)]
    for entry in ledger['entries']:
        node = rows[entry['tm_record_id']]['payload']
        for part in re.findall(r'[A-Za-z_]+|\d+', entry['path']):
            node = node[int(part)] if part.isdigit() else node[part]
        if node != entry['after']:
            bad.append(entry['tm_record_id'] + ' ' + entry['path'])
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--publication', default=C.DEFAULT_PUBLICATION)
    ap.add_argument('--canonical', default=CANONICAL)
    ap.add_argument('--ledger', default=LEDGER)
    ap.add_argument('--store', help='H1080-repaired store, for --build-ledger')
    ap.add_argument('--build-ledger', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args(argv)
    if args.build_ledger:
        if not args.store:
            ap.error('--build-ledger needs --store')
        ledger = build_ledger(args.publication, args.store)
        restore_rows(C.read_jsonl(args.publication), ledger)
        write_ledger(args.ledger, ledger)
        print(json.dumps({k: ledger[k] for k in ('rows', 'fields', 'by_evidence')}))
        return 0
    ledger = read_ledger(args.ledger)
    if args.check:
        bad = check(args.publication, ledger)
        print('restore-check: %d ledger fields, %d problems' % (len(ledger['entries']), len(bad)))
        return 1 if bad else 0
    receipt = apply(args.publication, args.canonical, ledger)
    print('restored %d rows; publishable %d/%d ok=%s' % (
        ledger['rows'], receipt['publishable_count'], receipt['out_count'], receipt['ok']))
    return 0 if receipt['ok'] else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except RestoreRefusal as exc:
        sys.exit('REFUSED: %s' % exc)
