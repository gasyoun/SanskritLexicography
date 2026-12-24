#!/usr/bin/env python
"""Migrate publication-grade TM rows into canonical scholarly JSONL v1.

  python src/pwg_tm_migrate_v1.py
  python src/pwg_tm_migrate_v1.py --verify
  python src/pwg_tm_migrate_v1.py --receipt-only   # re-check, never rewrite rows
  python src/pwg_tm_migrate_v1.py --refresh-rights # rewrite only the rights block
  python src/pwg_tm_migrate_v1.py --withhold       # drop rows with no licence stated
  python src/pwg_tm_migrate_v1.py --publication PATH --out-dir DIR
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pwg_tm_canonical as C


def migrate_path(publication, out_dir, generated_at=None):
    rows = C.read_jsonl(publication)
    wrapped = [C.migrate_publication(row, generated_at=generated_at) for row in rows]
    out_jsonl = os.path.join(out_dir, 'canonical.v1.jsonl')
    C.write_jsonl(out_jsonl, wrapped)
    receipt = write_receipt(publication, rows, wrapped, out_dir, out_jsonl)
    return wrapped, receipt, out_jsonl


def recheck_path(publication, out_dir):
    """Reconcile the canonical file as it stands; only the receipt is written."""
    out_jsonl = os.path.join(out_dir, 'canonical.v1.jsonl')
    rows, wrapped = C.read_jsonl(publication), C.read_jsonl(out_jsonl)
    receipt = write_receipt(publication, rows, wrapped, out_dir, out_jsonl)
    return wrapped, receipt, out_jsonl


def refresh_rights(publication, out_dir):
    """Rewrite each stored row's rights block and nothing else."""
    out_jsonl = os.path.join(out_dir, 'canonical.v1.jsonl')
    rows = C.read_jsonl(out_jsonl)
    for row in rows:
        row['rights'] = C.rights_for(row['source_locator']['src_key'])
    C.write_jsonl(out_jsonl, rows)
    return recheck_path(publication, out_dir)


def withhold(publication, out_dir):
    """Drop rows with no licence stated from both files, byte for byte otherwise.

    Their ids and card keys (never their text) go to withheld.v1.json. A second run
    finds nothing to drop and changes nothing.
    """
    out_jsonl = os.path.join(out_dir, 'canonical.v1.jsonl')
    dropped = [r for r in C.read_jsonl(publication) if C.is_withheld(r)]
    if dropped:
        ids = {r['tm_record_id'] for r in dropped}
        for path in (publication, out_jsonl):
            with open(path, encoding='utf-8', newline='') as f:
                lines = f.readlines()
            kept = [ln for ln in lines if json.loads(ln)['tm_record_id'] not in ids]
            if len(lines) - len(kept) != len(ids):
                raise SystemExit('%s: expected %d rows to drop, found %d' % (
                    path, len(ids), len(lines) - len(kept)))
            with open(path, 'w', encoding='utf-8', newline='') as f:
                f.writelines(kept)
        C.write_json(os.path.join(out_dir, 'withheld.v1.json'), {
            'schema': 'pwg.tm.canonical.withheld.v1',
            'reason': 'no_licence_stated',
            'facts': list(C.NWS_FACTS),
            'rows': [{'tm_record_id': r['tm_record_id'], 'src_key': C.src_key_of(r)}
                     for r in sorted(dropped, key=lambda r: r['tm_record_id'])],
        })
    return recheck_path(publication, out_dir)


def write_receipt(publication, rows, wrapped, out_dir, out_jsonl):
    receipt = C.reconcile(rows, wrapped)
    receipt['source_path'] = os.path.relpath(publication, C.ROOT).replace('\\', '/')
    receipt['source_sha256'] = C.sha256_file(publication)
    receipt['artifact'] = os.path.relpath(out_jsonl, C.ROOT).replace('\\', '/')
    receipt['artifact_sha256'] = C.sha256_file(out_jsonl)
    receipt['expected_count'] = C.EXPECTED_PUBLICATION_COUNT
    C.write_json(os.path.join(out_dir, 'reconciliation.v1.json'), receipt)
    return receipt


def fixture_path():
    return os.path.join(C.ROOT, 'schemas', 'fixtures',
                        'pwg_tm_canonical.publication.fixture.jsonl')


def verify_fixture():
    path = fixture_path()
    if not os.path.exists(path):
        return False, 'missing fixture ' + path
    with tempfile.TemporaryDirectory() as tmp:
        wrapped, receipt, _out = migrate_path(path, tmp, generated_at='1970-01-01T00:00:00Z')
    if not receipt['ok']:
        return False, 'fixture reconcile failed: {}'.format(receipt)
    if len(wrapped) != 2:
        return False, 'fixture expected 2 rows, got %d' % len(wrapped)
    ids = [row['record_id'] for row in wrapped]
    if len(set(ids)) != 2:
        return False, 'fixture record_id not unique'
    again = [C.migrate_publication(row, generated_at='1970-01-01T00:00:00Z')
             for row in C.read_jsonl(path)]
    if [r['record_id'] for r in again] != ids:
        return False, 'fixture IDs not deterministic'
    schema = C.load_schema()
    for row in wrapped:
        ok, why = C.validate_jsonschema(row, schema)
        if not ok:
            return False, 'fixture schema: ' + why
    return True, 'fixture-ok %d' % len(wrapped)


def verify_live(publication):
    if not os.path.exists(publication):
        return False, 'publication missing: ' + publication
    with tempfile.TemporaryDirectory() as tmp:
        wrapped, receipt, _out = migrate_path(
            publication, tmp, generated_at='1970-01-01T00:00:00Z')
    if receipt['in_count'] != C.EXPECTED_PUBLICATION_COUNT:
        return False, 'expected %d publication rows, got %d (source drift/corruption)' % (
            C.EXPECTED_PUBLICATION_COUNT, receipt['in_count'])
    if receipt['in_types'].get('exact_card') != C.EXPECTED_EXACT_CARD:
        return False, 'exact_card count drifted: {}'.format(receipt['in_types'])
    if receipt['in_types'].get('exact_fragment') != C.EXPECTED_EXACT_FRAGMENT:
        return False, 'exact_fragment count drifted: {}'.format(receipt['in_types'])
    if not receipt['ok']:
        return False, 'live reconcile failed: %s' % {
            k: receipt[k] for k in (
                'in_count', 'out_count', 'orphan_source_ids', 'orphan_canonical_ids',
                'duplicate_record_ids', 'lost_field_records', 'invalid',
                'unfenced_token_ids',
            )
        }
    schema = C.load_schema()
    for row in wrapped[:3] + wrapped[-3:]:
        ok, why = C.validate_jsonschema(row, schema)
        if not ok:
            return False, 'live schema: ' + why
    return True, 'live-ok %d/%d, publishable %d (%d fenced for unresolved tokens, %d for rights)' % (
        receipt['out_count'], receipt['in_count'],
        receipt['publishable_count'], receipt['unresolved_token_rows'],
        receipt['rights_blocked_rows'])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--publication', default=C.DEFAULT_PUBLICATION)
    ap.add_argument('--out-dir', default=C.DEFAULT_OUT_DIR)
    ap.add_argument('--verify', action='store_true')
    ap.add_argument('--receipt-only', action='store_true',
                    help='re-reconcile the existing canonical file without rewriting it')
    ap.add_argument('--refresh-rights', action='store_true',
                    help='rewrite only the rights block of the existing canonical file')
    ap.add_argument('--withhold', action='store_true',
                    help='drop rows with no licence stated from publication and canonical')
    args = ap.parse_args(argv)
    if args.verify:
        ok_f, msg_f = verify_fixture()
        print('fixture:', msg_f)
        ok_l, msg_l = verify_live(args.publication)
        print('live:', msg_l)
        if not (ok_f and ok_l):
            return 1
        return 0
    step = (withhold if args.withhold else refresh_rights if args.refresh_rights
            else recheck_path if args.receipt_only else migrate_path)
    wrapped, receipt, out_jsonl = step(args.publication, args.out_dir)
    print(step.__name__ + ' %d -> %s ok=%s' % (len(wrapped), out_jsonl, receipt['ok']))
    if not receipt['ok']:
        return 1
    if receipt['in_count'] != C.EXPECTED_PUBLICATION_COUNT:
        print('WARN: expected %d rows, got %d' % (
            C.EXPECTED_PUBLICATION_COUNT, receipt['in_count']), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
