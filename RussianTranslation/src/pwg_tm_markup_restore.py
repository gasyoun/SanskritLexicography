#!/usr/bin/env python
"""Restore the markup machine translation dropped in the PWG->RU store.

  python src/pwg_tm_markup_restore.py --scan --store STORE.jsonl
  python src/pwg_tm_markup_restore.py --build-ledger --store STORE.jsonl --out DIR
  python src/pwg_tm_markup_restore.py --apply --store STORE.jsonl --ledger DIR
  python src/pwg_tm_markup_restore.py --check --store STORE.jsonl --ledger DIR

The rules, their guard and the per-rule evidence live in
``pwg_tm_markup_rules.py``. This module owns the store, the ledger and the CLI.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pwg_tm_canonical as C  # noqa: E402
from pwg_tm_markup_rules import (  # noqa: F401
    CONNECTIVE, CYRILLIC, DASH, DIV, EMPTY, ENUM, GREEK, HUMAN, KIND, LATIN, LATIN_PHRASE, LETTER, MARKUP, NUMBER, PAIR, TOKEN, TWIN, _propose_once, alternatives, anchors, cells, fix_run, fix_segment, gloss_fix, is_word, label_of, label_same, match_head, match_tail, only_markup_changed, propose, protected, segments, signature, strip_dash, text_of, token_pattern, tokenize,
)

SCHEMA = 'pwg.tm.markup_restore.v1'
LEDGER_NAME = 'entries.jsonl'
HEAD_NAME = 'ledger.json'


class RestoreRefusal(RuntimeError):
    """A value could not be proved; nothing is written."""


def proposals(store_path):
    """Yield (line number, row, proposal) for every store row."""
    for n, row in enumerate(C.read_jsonl(store_path)):
        yield n, row, propose(row.get('de'), row.get('ru'))


def scan(store_path):
    """Counts over the whole store; changes nothing."""
    counts = Counter()
    examples = {}
    for n, row, (after, classes, manual) in proposals(store_path):
        counts['rows'] += 1
        reason = protected(row)
        if reason:
            counts['left_' + reason] += 1
            continue
        if after is not None:
            counts['rows_changed'] += 1
            counts['rows_changed_clean' if not manual else 'rows_changed_with_residue'] += 1
        elif manual and manual != ['blank']:
            counts['rows_untouched_with_residue'] += 1
        counts.update('fix_' + c for c in classes)
        counts.update('left_' + m for m in manual)
        for key in ['fix_' + c for c in classes] + ['left_' + m for m in manual]:
            examples.setdefault(key, (n, row, after))
    return counts, examples



def row_key(row):
    return {'subcard': row.get('subcard'), 'sense_tag': row.get('sense_tag'),
            'h': row.get('h'), 'de_sha256': C.sha256_text(row.get('de') or '')[:16]}


def build_ledger(store_path, out_dir):
    before = C.sha256_file(store_path)
    entries, counts, refused = [], Counter(), []
    for n, row, (after, classes, manual) in proposals(store_path):
        if protected(row) or after is None:
            continue
        wrong = only_markup_changed(row['ru'], after)
        if wrong:
            # Never rewrite a row whose difference is not provably markup alone.
            refused.append({'line': n, 'subcard': row.get('subcard'), 'reason': wrong})
            continue
        entries.append(dict(row_key(row), line=n, before=row['ru'], after=after,
                            classes=classes, manual=manual))
        counts.update(classes)
    if not entries:
        raise RestoreRefusal('nothing to restore')
    new_ru = {e['line']: e['after'] for e in entries}
    after_sha = rewritten_sha(store_path, new_ru)
    head = {
        'schema': SCHEMA,
        'store_before_sha256': before,
        'store_after_sha256': after_sha,
        'rows': len(entries),
        'refused_rows': len(refused),
        'refused': refused,
        'classes': dict(sorted(counts.items())),
        'entries': LEDGER_NAME,
    }
    os.makedirs(out_dir, exist_ok=True)
    C.write_jsonl(os.path.join(out_dir, LEDGER_NAME), entries)
    C.write_json(os.path.join(out_dir, HEAD_NAME), head)
    return head


def rewritten_sha(store_path, new_ru):
    """SHA-256 of the store as it would be after the ledger; nothing is written."""
    sha, changed = hashlib.sha256(), 0
    with open(store_path, 'rb') as f:
        for n, raw in enumerate(f):
            if n in new_ru:
                row = json.loads(raw.decode('utf-8'))
                row['ru'] = new_ru[n]
                raw = (json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8')
                changed += 1
            sha.update(raw)
    if changed != len(new_ru):
        raise RestoreRefusal('store has %d of %d ledger rows' % (changed, len(new_ru)))
    return sha.hexdigest()


def read_ledger(ledger_dir):
    head = C.load_json(os.path.join(ledger_dir, HEAD_NAME))
    if head.get('schema') != SCHEMA:
        raise RestoreRefusal('not a markup-restore ledger: %s' % head.get('schema'))
    entries = C.read_jsonl(os.path.join(ledger_dir, head['entries']))
    if len(entries) != head['rows']:
        raise RestoreRefusal('ledger lists %d rows, its header says %d' % (len(entries), head['rows']))
    return head, entries


def apply(store_path, ledger_dir):
    """Rewrite the store in place from the ledger; refuses before writing."""
    head, entries = read_ledger(ledger_dir)
    if C.sha256_file(store_path) != head['store_before_sha256']:
        raise RestoreRefusal('store is not the one the ledger was built from')
    new_ru = {e['line']: e for e in entries}
    if len(new_ru) != len(entries):
        raise RestoreRefusal('a line appears twice in the ledger')
    tmp = store_path + '.markup-restore.tmp'
    with open(store_path, 'rb') as src, open(tmp, 'wb') as dst:
        for n, raw in enumerate(src):
            entry = new_ru.pop(n, None) if n in new_ru else None
            if entry is not None:
                row = json.loads(raw.decode('utf-8'))
                if row.get('ru') != entry['before'] or any(
                        row.get(k) != entry[k] for k in ('subcard', 'sense_tag', 'h')) or \
                        C.sha256_text(row.get('de') or '')[:16] != entry['de_sha256']:
                    raise RestoreRefusal('line %d is not the ledger row' % n)
                row['ru'] = entry['after']
                raw = (json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8')
            dst.write(raw)
    if new_ru:
        raise RestoreRefusal('store has no line %d' % min(new_ru))
    got = C.sha256_file(tmp)
    if got != head['store_after_sha256']:
        os.remove(tmp)
        raise RestoreRefusal('result is %s, the ledger says %s' % (got, head['store_after_sha256']))
    os.replace(tmp, store_path)
    return head


def check(store_path, ledger_dir):
    """Every ledger value is the store's current Russian; the rules find nothing more."""
    head, entries = read_ledger(ledger_dir)
    bad, seen = [], set()
    lines = {e['line']: e for e in entries}
    for n, row, (after, classes, _manual) in proposals(store_path):
        entry = lines.get(n)
        if entry is not None:
            seen.add(n)
            if row.get('ru') != entry['after'] or any(
                    row.get(k) != entry[k] for k in ('subcard', 'sense_tag', 'h')):
                bad.append('ledger value is not in the store: line %d' % n)
        if after is not None and not protected(row) \
                and only_markup_changed(row.get('ru') or '', after) is None:
            bad.append('still %s: line %d' % (','.join(classes), n))
    bad += ['no line %d in the store' % n for n in sorted(set(lines) - seen)]
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--store', required=True, help='the pwg_ru store, JSONL')
    ap.add_argument('--scan', action='store_true')
    ap.add_argument('--build-ledger', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--out', help='ledger folder for --build-ledger')
    ap.add_argument('--ledger', help='ledger folder for --apply and --check')
    a = ap.parse_args(argv)
    if sum(bool(v) for v in (a.scan, a.build_ledger, a.apply, a.check)) != 1:
        ap.error('choose one of --scan, --build-ledger, --apply, --check')
    if not os.path.exists(a.store):
        raise SystemExit('not found: %s' % a.store)
    if a.scan:
        counts, _ = scan(a.store)
        for key, value in sorted(counts.items()):
            print('%7d  %s' % (value, key))
        return 0
    if a.build_ledger:
        if not a.out:
            ap.error('--build-ledger needs --out')
        head = build_ledger(a.store, a.out)
        print(json.dumps(head, ensure_ascii=False, indent=1))
        return 0
    if a.apply:
        if not a.ledger:
            ap.error('--apply needs --ledger')
        head = apply(a.store, a.ledger)
        print('restored %d rows; store sha256 %s' % (head['rows'], head['store_after_sha256']))
        return 0
    if not a.ledger:
        ap.error('--check needs --ledger')
    bad = check(a.store, a.ledger)
    print('restore-check: %d problems' % len(bad))
    for item in bad[:20]:
        print('  ', item)
    return 1 if bad else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except RestoreRefusal as exc:
        sys.exit('REFUSED: %s' % exc)
