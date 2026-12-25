#!/usr/bin/env python
"""H8976 — independent V12 review probes over the money and store paths.

    PYTHONPATH=src python tools/h8976_v12_review_probes.py [--out report.json]

Every probe states the documented contract, exercises the shipped code against
it, and carries a positive control showing that the guard does fire on the case
it was built for. Offline by construction: provider credentials are removed from
the environment, adapters are fakes, and every file lives in a temp directory.
Nothing here opens a canonical store.

Exit 0 when every contract holds, 1 when at least one is broken.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', 'src'))
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from pwg_pipeline import cli, model, promotion, providers, review
from pwg_pipeline.evidence import read_sealed, seal


def _packet(commit: str = 'c' * 40, marker: int = 1) -> dict:
    section = {'present': marker}
    return review.build_packet(
        commit=commit, implementer='implementer', replay_report=section,
        fault_matrix=section, validation_fence=section, shadow=section,
        canary=section, shim_parity=section, writer_disable=section,
        rollback=section)


def _refused(function, exception) -> bool:
    try:
        function()
    except exception:
        return True
    return False


def probe_fence_covers_real_store(_tmp: str) -> dict:
    """CANONICAL_FENCE must refuse the store the promoters actually write."""
    def fenced(path: str) -> bool:
        return _refused(lambda: promotion.assert_scratch_store(path),
                        promotion.FenceViolation)
    return {
        'contract': 'promotion.py: "the canonical PWG card store ... refused by path"',
        'control_holds': fenced('/x/release/pwg_tm_canonical/canonical.v1.jsonl'),
        'holds': fenced('/x/RussianTranslation/src/pwg_ru_translated.jsonl'),
        'observed': 'src/pwg_ru_translated.jsonl (DEFAULT_STORE of'
                    ' promote_final_cards.py and promote_en.py)',
    }


def probe_fence_is_case_insensitive(_tmp: str) -> dict:
    """On Windows and default macOS a case variant names the same file."""
    def fenced(path: str) -> bool:
        return _refused(lambda: promotion.assert_scratch_store(path),
                        promotion.FenceViolation)
    return {
        'contract': 'promotion.py: "a worktree, a clone, or a drive letter'
                    ' cannot smuggle one past the fence"',
        'control_holds': fenced('/x/release/pwg_tm_canonical/canonical.v1.jsonl'),
        'holds': fenced('/x/Release/PWG_TM_canonical/Canonical.v1.jsonl'),
        'observed': 'case variant of canonical.v1.jsonl',
    }


def probe_receipt_is_bundle_bound(tmp: str) -> dict:
    """verify() must refuse a receipt signed over a different bundle."""
    reviewed, other = _packet(marker=1), _packet(marker=2)
    assert reviewed['bundle_sha256'] != other['bundle_sha256']
    packet_path = os.path.join(tmp, 'packet.json')
    foreign = os.path.join(tmp, 'foreign.json')
    other_commit = os.path.join(tmp, 'other_commit.json')
    review.seal_packet(packet_path, reviewed)
    seal(foreign, review.sign(other, reviewer='reviewer'))
    seal(other_commit, review.sign(_packet(commit='d' * 40), reviewer='reviewer'))
    return {
        'contract': 'review.py: verify refuses a receipt "bound to a different bundle"',
        'control_holds': _refused(
            lambda: review.verify(packet_path, other_commit), review.ReviewRefusal),
        'holds': _refused(
            lambda: review.verify(packet_path, foreign), review.ReviewRefusal),
        'observed': 'same commit, different bundle_sha256',
    }


def _canary(tmp: str, name: str, adapters: dict) -> tuple[int, dict]:
    workdir = os.path.join(tmp, name)
    original = providers.adapter_for
    providers.adapter_for = lambda key: adapters[key]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            code = cli.main(['--database', os.path.join(tmp, name + '.sqlite'),
                             'canary', '--workdir', workdir])
    finally:
        providers.adapter_for = original
    return code, read_sealed(os.path.join(workdir, 'canary_report.json'))


def _pair(**xai) -> dict:
    pair = {'xai': providers.FakeAdapter(model.ROUTE_XAI, **xai),
            'deepseek': providers.FakeAdapter(model.ROUTE_DEEPSEEK)}
    for adapter in pair.values():
        adapter.default_model = 'fake-model'
    return pair


def probe_global_stop_halts_the_wave(tmp: str) -> dict:
    """A GlobalStop on the first provider must prevent the second paid call."""
    clean = _pair()
    code, _ = _canary(tmp, 'clean', clean)
    substituted = _pair(served_model='some-other-model')
    _canary(tmp, 'substituted', substituted)
    return {
        'contract': 'kernel.GlobalStop: "halt the *whole* wave on these, not just one track"',
        'control_holds': code == cli.EXIT_OK and clean['deepseek'].calls == 1,
        'holds': substituted['deepseek'].calls == 0,
        'observed': 'after a route substitution on xAI, DeepSeek dispatches = %d'
                    % substituted['deepseek'].calls,
    }


def probe_global_stop_is_accounted(tmp: str) -> dict:
    """A billed call that ends in GlobalStop must appear in calls and cost."""
    clean = _pair()
    _, clean_report = _canary(tmp, 'clean_cost', clean)
    pair = _pair(served_model='some-other-model')
    _, report = _canary(tmp, 'lost_cost', pair)
    dispatched = sum(adapter.calls for adapter in pair.values())
    return {
        'contract': 'V13: the canary report states calls made and total cost',
        'control_holds': clean_report['calls_made'] == 2,
        'holds': report['calls_made'] == dispatched,
        'observed': 'dispatched %d, reported calls_made %d, reported cost USD %.6f'
                    ' (clean run USD %.6f)' % (
                        dispatched, report['calls_made'],
                        report['observed_cost_usd'],
                        clean_report['observed_cost_usd']),
    }


def probe_committed_packet_names_a_commit(_tmp: str) -> dict:
    """V12's receipt must name a commit, so the sealed packet has to as well."""
    path = os.path.join(HERE, '..', 'docs', 'evidence', 'H3714_review_packet.json')
    packet = read_sealed(path)
    commit = str(packet['commit'])

    def is_sha(value: str) -> bool:
        return len(value) == 40 and all(c in '0123456789abcdef' for c in value)
    return {
        'contract': 'VERIFICATION V12: "Review receipt names commit, reviewer,'
                    ' findings, and disposition"',
        'control_holds': is_sha('f7703f08b8f57c809c1c175939ca485bb692235a'),
        'holds': is_sha(commit),
        'observed': 'committed packet commit = %r' % commit,
    }


PROBES = {
    'F1_fence_covers_real_store': probe_fence_covers_real_store,
    'F2_fence_is_case_insensitive': probe_fence_is_case_insensitive,
    'F3_receipt_is_bundle_bound': probe_receipt_is_bundle_bound,
    'F4_global_stop_halts_the_wave': probe_global_stop_halts_the_wave,
    'F5_global_stop_is_accounted': probe_global_stop_is_accounted,
    'F6_committed_packet_names_a_commit': probe_committed_packet_names_a_commit,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out')
    args = parser.parse_args(argv)
    for key in (providers.XAI_KEY_ENV, providers.DEEPSEEK_KEY_ENV,
                providers.GLM_KEY_ENV):
        os.environ.pop(key, None)
    results = {}
    for name, probe in PROBES.items():
        # The kernel's ledger can keep a handle briefly on Windows.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            results[name] = probe(tmp)
        if not results[name]['control_holds']:
            raise SystemExit('%s: positive control failed, probe is not evidence' % name)
    broken = [name for name, row in results.items() if not row['holds']]
    report = {'schema': 'pwg.pipeline.v12_review_probes.v1',
              'probes': results, 'broken': broken, 'provider_calls': 0}
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    if args.out:
        with open(args.out, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
    sys.stdout.write(text)
    return 1 if broken else 0


if __name__ == '__main__':
    raise SystemExit(main())
