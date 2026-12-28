#!/usr/bin/env python
"""Rebuild the publication TM from the live store.

The first export (04-07-2026) was never rebuilt, so later store repairs did not
reach the public pack. This rebuild takes every row from the store:

  * exact cards come from translation_memory.reconstruct_cards, unchanged;
  * exact fragments have no store table of their own, so each fragment of the
    previous publication takes the store's current Russian for the same German
    line of the same sub-card. A fragment with a line the store does not hold
    (or holds with two different Russian texts) is left out, never guessed;
  * cards on the TM denylist are left out: our own runs refuse to reuse them;
  * cards with Halle NWS text are left out whole, also when the NWS senses sit
    inside a PWG card, because cutting senses would break the source address.

  python src/pwg_tm_republish.py --store STORE.jsonl --denylist DENY.jsonl
  python src/pwg_tm_republish.py --store ... --denylist ... --out-dir DIR --previous PACK.jsonl
"""
from __future__ import annotations

import argparse
import copy
import os
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.join(HERE, 'pilot'), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

import pwg_tm_canonical as C  # noqa: E402
import translation_memory as T  # noqa: E402

LEDGER_SCHEMA = 'pwg.translation_memory.republish_ledger.v1'
DEFAULT_LEDGER = os.path.join(
    C.ROOT, 'docs', 'evidence', 'PWG_TM_REPUBLISH_2026-12-28', 'ledger.json')


def store_index(store):
    """{subcard: {german: {russian, ...}}} over the whole store."""
    index = defaultdict(lambda: defaultdict(set))
    for row in T._iter_store(store):
        index[row.get('subcard')][row.get('de') or ''].add(row.get('ru') or '')
    return index


def refresh_fragment(pub, index):
    """(record with the store's Russian, changed senses) or (None, reason)."""
    out = copy.deepcopy(pub)
    lines = index.get(C.src_key_of(pub)) or {}
    changed = 0
    for sense in out['payload']['senses']:
        known = lines.get(sense.get('german') or '')
        if not known:
            return None, 'german_line_not_in_store'
        if sense.get('russian') in known:
            continue
        if len(known) > 1:
            return None, 'store_russian_ambiguous'
        new = next(iter(known))
        if not new.strip():
            return None, 'store_russian_blank'
        sense['russian'] = new
        changed += 1
    return out, changed


def republish(store, denylist, previous):
    """Return (records sorted as before, ledger)."""
    entries, skipped = T.reconstruct_cards(store, 'ru')
    denied = T.load_denylist(denylist)['addresses']
    old = {r['tm_record_id']: r for r in previous}
    excluded = defaultdict(list)
    cards, fragments = [], []
    for address, entry in sorted(entries.items()):
        record = T._publication_card_record(address, entry)
        item = {'tm_record_id': record['tm_record_id'], 'src_key': C.src_key_of(record)}
        if C.is_withheld(record):
            excluded['no_licence_stated'].append(item)
        elif address in denied:
            excluded['denylisted'].append(item)
        elif C.unresolved_tokens(record):
            excluded['unresolved_token'].append(item)
        else:
            cards.append(record)
    index = store_index(store)
    refreshed = Counter()
    for pub in previous:
        if pub.get('record_type') != 'exact_fragment':
            continue
        record, result = refresh_fragment(pub, index)
        if record is None:
            excluded['fragment_' + result].append(
                {'tm_record_id': pub['tm_record_id'], 'src_key': C.src_key_of(pub)})
            continue
        refreshed['fragments_changed'] += bool(result)
        refreshed['senses_changed'] += result
        fragments.append(record)
    records = cards + fragments
    new_ids = {r['tm_record_id'] for r in records}
    same_payload = sum(r['tm_record_id'] in old
                       and old[r['tm_record_id']]['payload'] == r['payload'] for r in records)
    ledger = {
        'schema': LEDGER_SCHEMA,
        'store_sha256': C.sha256_file(store),
        'store_rows': sum(1 for _ in T._iter_store(store)),
        'denylist_sha256': C.sha256_file(denylist),
        'store_cards_not_addressable': dict(skipped),
        'record_count': len(records),
        'record_counts': dict(Counter(r['record_type'] for r in records)),
        'layers': dict(Counter(C.source_layer(C.src_key_of(r)) for r in records)),
        'added': len(new_ids - set(old)),
        'kept_same_payload': same_payload,
        'kept_changed_payload': len(new_ids & set(old)) - same_payload,
        'removed': {i: C.src_key_of(old[i]) for i in sorted(set(old) - new_ids)},
        'fragments': dict(refreshed),
        'excluded_counts': {k: len(v) for k, v in sorted(excluded.items())},
        'excluded': {k: {r['tm_record_id']: r['src_key'] for r in
                         sorted(v, key=lambda r: r['tm_record_id'])}
                     for k, v in sorted(excluded.items())},
    }
    return records, ledger


def write_pack(records, ledger, out_dir, ledger_path, previous_sha):
    """Write the publication JSONL, its manifest and datasheet, and the ledger."""
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(os.path.dirname(ledger_path), exist_ok=True)
    artifact = os.path.join(out_dir, 'translation_memory.ru.publication.jsonl')
    bad = Counter()
    for record in records:
        ok, why = T.validate_publication_record(record, lang='ru')
        bad['ok' if ok else why] += 1
    if set(bad) != {'ok'}:
        raise SystemExit('invalid publication records: %s' % dict(bad))
    C.write_jsonl(artifact, records)
    sha = C.sha256_file(artifact)
    ledger = dict(ledger, previous_artifact_sha256=previous_sha, artifact_sha256=sha)
    C.write_json(ledger_path, ledger)
    built_at = C.utc_now()
    C.write_json(os.path.join(out_dir, 'manifest.ru.json'), {
        'schema': 'pwg.translation_memory.publication_manifest.v1',
        'lang': 'ru',
        'built_at': built_at,
        'artifact': os.path.basename(artifact),
        'artifact_sha256': sha,
        'previous_artifact_sha256': previous_sha,
        'license': C.LICENSE_ID,
        'excluded': ledger['excluded_counts'],
        'republish_ledger': 'docs/evidence/PWG_TM_REPUBLISH_2026-12-28/ledger.json',
        'record_count': len(records),
        'record_counts': ledger['record_counts'],
        'trust_counts': dict(Counter(r['trust_level'] for r in records)),
        'validation': dict(bad),
        'source_files': {
            'store': {'path': 'pwg-ru-data/tm/pwg_ru_translated.jsonl',
                      'sha256': ledger['store_sha256']},
            'denylist': {'path': 'pwg-ru-data/tm/translation_memory.denylist.jsonl',
                         'sha256': ledger['denylist_sha256']},
        },
    })
    blob = 'https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/'
    lines = [
        '# PWG Translation Memory Publication Datasheet (ru)', '',
        '_Generated: %s_' % built_at, '',
        'Rebuilt from the live translation store. The Russian is machine translation.', '',
        '- Records: %d' % len(records),
        '- Exact cards: %d' % ledger['record_counts']['exact_card'],
        '- Exact fragments: %d' % ledger['record_counts']['exact_fragment'],
        '- Trust levels: %s' % ', '.join(
            '%s %d' % kv for kv in sorted(Counter(r['trust_level'] for r in records).items())),
        '- Artifact SHA-256: `%s`' % sha,
        '- Previous artifact SHA-256: `%s`' % previous_sha,
        '- Store SHA-256: `%s`' % ledger['store_sha256'],
        '- Licence: [CC BY-NC-SA 3.0](%s), the terms in the Cologne' % C.LICENSE_URL,
        '  dictionary headers. The German text is the Cologne digital edition.', '',
        '## Left out', '',
    ]
    lines += ['- `%s`: %d' % kv for kv in ledger['excluded_counts'].items()]
    lines += ['', 'Ids and reasons: [ledger.json](%sdocs/evidence/PWG_TM_REPUBLISH_2026-12-28/ledger.json).' % blob, '',
              'Fuzzy suggestions are advisory evidence only; exact-card and exact-fragment rows',
              'carry reuse policy and gate status.', '']
    with open(os.path.join(out_dir, 'DATASHEET.ru.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines))
    return artifact, sha


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--store', required=True)
    ap.add_argument('--denylist', required=True)
    ap.add_argument('--previous', default=C.DEFAULT_PUBLICATION)
    ap.add_argument('--out-dir', default=os.path.dirname(C.DEFAULT_PUBLICATION))
    ap.add_argument('--ledger', default=DEFAULT_LEDGER)
    a = ap.parse_args(argv)
    for path in (a.store, a.denylist, a.previous):
        if not os.path.exists(path):
            raise SystemExit('not found: %s' % path)
    previous_sha = C.sha256_file(a.previous)
    records, ledger = republish(a.store, a.denylist, C.read_jsonl(a.previous))
    artifact, sha = write_pack(records, ledger, a.out_dir, a.ledger, previous_sha)
    print('%s %d records %s' % (artifact, len(records), sha))
    print({k: v for k, v in ledger.items() if k not in ('excluded', 'removed')})
    return 0


if __name__ == '__main__':
    sys.exit(main())
