#!/usr/bin/env python
"""Build the immutable H2685 four-format release pack.

  python src/pwg_tm_release.py
  python src/pwg_tm_release.py --limit 20
"""
from __future__ import annotations

import argparse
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
import pwg_tm_export_core as X  # noqa: E402
import pwg_tm_export_loss as L  # noqa: E402

# v1.0.0 (14-08-2026) shipped 79 rows with unresolved {Tn} tokens. v1.0.1 has them
# restored (#1987). v1.0.2 carries the licence of the Cologne source text and leaves
# out the 16 Halle NWS cards. C.is_publishable refuses a token or a rights block.
# v1.1.0 is rebuilt from the live store (pwg_tm_republish) and has its own quality check.
# v1.1.1 restores the markup dropped by the translation in 1,918 store rows (H9450).
CREATED = '2026-12-30T00:00:00Z'
RELEASE_ID = 'pwg-tm-canonical-v1.1.1'
SUPERSEDES = ['pwg-tm-canonical-v1.1.0', 'pwg-tm-canonical-v1.0.2',
              'pwg-tm-canonical-v1.0.1', 'pwg-tm-canonical-v1.0.0']
RELEASE_URL = 'https://github.com/gasyoun/SanskritLexicography/releases/tag/' + RELEASE_ID
CONCEPT_DOI = '10.5281/zenodo.21932900'
VERSION_DOI = None  # v1.1.1 is not on Zenodo; the concept DOI still opens v1.0.2
WAVE1_RECEIPT = os.path.join(
    C.DEFAULT_OUT_DIR, 'wave1_b_receipt', 'quality_report.json')
PACK_GATE = os.path.join(
    C.DEFAULT_OUT_DIR, 'pack_gate_2026-12-30', 'quality_report.json')
WAVE1_RECON = os.path.join(
    C.DEFAULT_OUT_DIR, 'wave1_b_receipt', 'reconciliation.json')
PRIORITY = os.path.join(C.DEFAULT_OUT_DIR, 'priority_5000.denominators.json')


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def write_publishable(canonical, dest):
    """Copy canonical rows verbatim, minus the unpublishable ones.

    Returns the dropped ids as (unresolved tokens, rights block).
    """
    tokens, rights = [], []
    kept = []
    with open(canonical, encoding='utf-8') as src:
        for line in src:
            if not line.strip():
                continue
            row = json.loads(line)
            if C.is_publishable(row):
                kept.append(line.rstrip('\n') + '\n')
            else:
                (rights if C.rights_blocked(row) else tokens).append(row.get('tm_record_id'))
    with open(dest, 'w', encoding='utf-8', newline='\n') as out:
        out.writelines(kept)
    return sorted(tokens), sorted(rights)


def coverage_block(rows, excluded, blocked):
    types = Counter(X.get_path(r, 'structural_markup.record_type') for r in rows)
    cov = {
        'publication_green': {
            'records': len(rows),
            'exact_card': types['exact_card'],
            'exact_fragment': types['exact_fragment'],
            'excluded_unresolved_tokens': len(excluded),
            'excluded_rights': len(blocked),
            'quality': 'rebuilt_from_store_then_wrapped_lossless',
            'independent_gate': 'not_run',
        },
        'wave1_5000': {
            'published_as': 'coverage_denominator_only_not_green_export',
            'reason': (
                'H2684 independent n=400 failed the serious-error floor '
                '(2.5% > 1%) after one repair. Wave-1 promoted fragments '
                'are not in the four-format green release.'
            ),
        },
    }
    # The gate read the committed pack, so its result belongs to that pack only.
    if len(rows) == C.EXPECTED_PUBLICATION_COUNT and os.path.exists(PACK_GATE):
        gate = C.load_json(PACK_GATE)
        cov['publication_green'].update({
            'independent_gate': gate['independent_gate'],
            'independent_gate_n': gate['scores']['n'],
            'independent_gate_floors': gate['floors'],
            'independent_gate_rates': {
                k: round(gate['scores'][k]['p'], 4)
                for k in ('fidelity', 'equivalence', 'serious_error')},
            'independent_gate_reasons': gate['reasons'],
            'independent_gate_publication_sha256': gate['sample']['publication_sha256'],
        })
    if os.path.exists(PRIORITY):
        with open(PRIORITY, encoding='utf-8') as f:
            cov['priority'] = json.load(f)
    if os.path.exists(WAVE1_RECON):
        with open(WAVE1_RECON, encoding='utf-8') as f:
            recon = json.load(f)
        cov['wave1_5000'].update({
            'keys': recon.get('processed_keys') or recon.get('queue_keys') or 5000,
            'fragments_accounted': recon.get('accounted_fragments')
            or recon.get('extracted_fragments'),
            'promoted': recon.get('promoted_fragments'),
            'quarantine': recon.get('quarantine_fragments'),
            'silent_drops': recon.get('silent_drops'),
            'manifest_sha256': recon.get('manifest_sha256'),
        })
    if os.path.exists(WAVE1_RECEIPT):
        with open(WAVE1_RECEIPT, encoding='utf-8') as f:
            q = json.load(f)
        cov['wave1_5000']['independent_gate'] = q.get('independent_gate')
        cov['wave1_5000']['floors'] = q.get('floors')
        cov['wave1_5000']['reasons'] = q.get('reasons')
    return cov


def rights_facts():
    return {
        'policy': 'STANDING_POLICY_RIGHTS_UNCERTAINTY_IS_NOT_A_STOP_2026',
        'source_status': 'public_domain_text_licensed_digital_edition',
        'translation_status': 'own_machine_translation',
        'block_class': None,
        'facts': list(C.RIGHTS_FACTS),
        'license_data': C.LICENSE_ID,
        'license_source': {k: v for k, v in C.SOURCE_LICENSES.items() if v},
        'secrets_private_data': False,
        'restricted_designation': False,
        'publish_safety': 'GO',
    }


def build(out_dir, canonical, limit=None):
    os.makedirs(out_dir, exist_ok=True)
    rows = X.load_canonical(canonical, limit=limit)
    stamp = CREATED
    tmx = os.path.join(out_dir, 'pwg_tm.de-ru.tmx')
    tei = os.path.join(out_dir, 'pwg_tm.tei.lex0.xml')
    ttl = os.path.join(out_dir, 'pwg_tm.ontolex.ttl')
    jsonl = os.path.join(out_dir, 'canonical.v1.jsonl')
    excluded, blocked = write_publishable(canonical, jsonl)
    # The committed store no longer holds the Halle rows; the manifest still names them.
    withheld = [] if os.path.abspath(canonical) != os.path.abspath(X.DEFAULT_CANONICAL) \
        else C.withheld_ids()
    blocked = sorted(set(blocked) | set(withheld))
    X.write_text(tmx, X.build_tmx(rows, canonical, stamp))
    X.write_text(tei, X.build_tei(rows, stamp, canonical))
    X.write_text(ttl, X.build_ontolex(rows, stamp))

    ledger_path = os.path.join(out_dir, 'loss_ledger.json')
    report = L.run(jsonl, tmx, tei, ttl, ledger_path, limit=limit)

    files = [
        'canonical.v1.jsonl', 'pwg_tm.de-ru.tmx',
        'pwg_tm.tei.lex0.xml', 'pwg_tm.ontolex.ttl',
        'loss_ledger.json',
    ]
    checksums = {}
    for name in files:
        checksums[name] = sha256_file(os.path.join(out_dir, name))

    sums_path = os.path.join(out_dir, 'SHA256SUMS')
    with open(sums_path, 'w', encoding='utf-8', newline='\n') as f:
        for name in files:
            f.write('%s  %s\n' % (checksums[name], name))
    checksums['SHA256SUMS'] = sha256_file(sums_path)

    cov = coverage_block(rows, excluded, blocked)
    C.write_json(os.path.join(out_dir, 'coverage.json'), cov)
    checksums['coverage.json'] = sha256_file(os.path.join(out_dir, 'coverage.json'))

    manifest = {
        'schema': 'pwg.tm.release.v1',
        'release_id': RELEASE_ID,
        'created': stamp,
        'pipeline_version': X.PIPELINE_VERSION,
        'canonical_schema': C.SCHEMA,
        'record_count': len(rows),
        'canonical_count': C.EXPECTED_PUBLICATION_COUNT + len(withheld),
        'excluded_unresolved_tokens': excluded,
        'excluded_rights': blocked,
        'limit': limit,
        'formats': ['jsonl', 'tmx-1.4b', 'tei-lex0', 'ontolex-lemon'],
        'loss_ok': report['ok'],
        'lost_count': report['lost_count'],
        'checksums_sha256': checksums,
        'coverage': cov,
        'rights': rights_facts(),
        'doi': {
            'concept': CONCEPT_DOI,
            'version': VERSION_DOI,
            'note': 'v1.1.0 is on GitHub only; the concept DOI opens v1.0.2 '
                    '(10.5281/zenodo.25591163). Dataset DOI, distinct from repo software concept 10.5281/zenodo.21306715.',
        },
        'github_release': RELEASE_URL,
        'supersedes': SUPERSEDES,
    }
    C.write_json(os.path.join(out_dir, 'manifest.json'), manifest)
    return manifest, report


def main():
    ap = argparse.ArgumentParser(description='H2685 immutable four-format release pack')
    ap.add_argument('--out-dir', default=X.DEFAULT_RELEASE)
    ap.add_argument('--canonical', default=X.DEFAULT_CANONICAL)
    ap.add_argument('--limit', type=int, default=None)
    a = ap.parse_args()
    if not os.path.exists(a.canonical):
        sys.exit('canonical JSONL not found: %s' % a.canonical)
    manifest, report = build(a.out_dir, a.canonical, limit=a.limit)
    print('pwg_tm_release: %s records=%d loss_ok=%s -> %s' % (
        manifest['release_id'], manifest['record_count'],
        report['ok'], a.out_dir))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
