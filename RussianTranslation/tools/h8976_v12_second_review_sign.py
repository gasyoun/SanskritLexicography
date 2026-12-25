#!/usr/bin/env python3
"""H8976 — seal the second reviewer's V12 receipt against the committed packet.

    PYTHONPATH=src python tools/h8976_v12_second_review_sign.py

Refuses to sign unless the sealed packet names the reviewed commit, the
committed probe report reproduces from a fresh offline run with no broken
contract, and that run shows exactly the conditions the findings describe.
The receipt is sealed beside the report; a byte-different receipt is never
overwritten. Nothing here dials out or opens a canonical store.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
for _path in (os.path.join(ROOT, 'src'), HERE):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from pwg_pipeline import providers, review  # noqa: E402
from pwg_pipeline.evidence import read_sealed, seal  # noqa: E402
import h8976_v12_second_review_common as common  # noqa: E402
import h8976_v12_second_review_probes as probes  # noqa: E402

REVIEWED_COMMIT = '8dd21c568ba40fc120c1b10622e9487569123946'
PACKET = os.path.join(ROOT, 'docs', 'evidence', 'H3714_review_packet.json')
REPORT = os.path.join(ROOT, 'docs', 'evidence', 'H8976',
                      'v12_second_review_probes.json')
RECEIPT = os.path.join(ROOT, 'docs', 'evidence', 'H8976',
                       'v12_second_review_receipt.json')
DISPOSITION = 'approved'

# The state the findings below describe. A fresh run that shows anything else
# means the code moved under the review: refuse rather than sign stale prose.
EXPECTED_CONDITIONS = ['S2_kernel_finalizes_when_an_adapter_raises',
                       'S3_independence_covers_every_author',
                       'S4_promotion_gate_binds_the_receipt',
                       'S5_fence_covers_the_release_tree']
EXPECTED_ADVISORIES = ['S12_packet_hash_is_checkout_independent',
                       'S6_evidence_flags_are_measured',
                       'S7_canary_workdir_is_fenced']

FINDINGS = [
    'SCOPE: approved for the use the code has today — the offline gates and one'
    ' bounded V13 canary (at most 2 calls, USD 4, non-promotable). This is not a'
    ' cutover approval: cutover conditions S2-S5 must close before any legacy'
    ' writer is disabled, and the cutover verdict stays PARTIAL because V13 has'
    ' not run.',
    'INDEPENDENCE: this reviewer wrote neither Wave 1 (claude-opus-4-8,'
    ' b64213cd) nor the H8976 repair (claude-opus-5-6, 8dd21c56). Disclosed:'
    ' four commits in src/pwg_pipeline came through the OxAlpha lane (H4057'
    ' 54df829a, H5712 68225455, H5798 97714804, H6128 ecc8bdfb), a GLM-family'
    " lane — H4057 was executed by glm-5.3-flash per the Uprava archive."
    " Whether that meets the cross-family standard is the owner's ruling.",
    'CONTRACTS HOLD — 11 probes, each with a positive control that fired: F1-F5'
    ' and F6 (the rebuilt packet now names commit 8dd21c56), S1 a rerun in the'
    ' same workdir pays nothing more, S8 an empty reply is billed and counted,'
    ' S9 a provider exception is counted, S10 the paid client has max_retries=0'
    ' and max_tokens bound to the kernel ceiling, S11 every bound breach is'
    ' refused before provider I/O.',
    'CUTOVER CONDITION S2 (kernel.py execute): normalize_usage and parse_result'
    ' run outside the finalizing try, so an adapter raising a non-ProviderError'
    ' after dispatch leaves its Call row unfinalized (pending_calls=1). Shipped'
    ' adapters reach it only on NaN or infinite token counts.',
    'CUTOVER CONDITION S3 (review.py sign/verify): the packet carries one'
    ' implementer string and only that exact reviewer is refused; a receipt by'
    ' the repair author claude-opus-5-6 is accepted against a packet that names'
    ' claude-opus-4-8.',
    'CUTOVER CONDITION S4 (promotion.py prepare): with implementer=None a'
    ' hand-typed receipt with no packet behind it is accepted and a scratch'
    ' store is written; commit and bundle are never compared. The only shipped'
    ' constructor of PromotionService is replay.py, with a stub.',
    'CUTOVER CONDITION S5 (promotion.py fence): "only scratch stores may be'
    ' written" is enforced by a six-name deny-list; 46 of 49 tracked files under'
    ' release/pwg_tm_canonical (17 .jsonl receipts and slices, 29 others'
    ' including canonical .json inputs) are accepted as store destinations. No'
    ' shipped caller lets an operator name a store path.',
    'ADVISORY S6: FAULT_COVERAGE names 7 tests and all exist, but fault_section'
    " never runs the suite and build() passes offline_green=True as a literal;"
    " the sealed verdict's green flags are not a measurement of a test run.",
    'ADVISORY S7: the canary opens no canonical file, but --workdir is not'
    ' checked; a mistyped workdir inside the release tree would leave canary'
    ' artifacts there.',
    'ADVISORY S12: the packet bundle hash embeds the build checkout\'s absolute'
    ' path (validation_fence.path, shadow.legacy_import.absent); a rebuild in'
    ' another clone gives a different bundle, so this receipt verifies only'
    ' against the committed sealed packet.',
    'ADVISORY: the two-call bound holds per invocation. A second run in the same'
    ' workdir dispatches nothing (the campaign primary key refuses it, as an'
    ' unhandled IntegrityError); a run in a new workdir pays again. One run is'
    " the operator's rule.",
    'ADVISORY: --max-output-tokens defaults to 256; a reasoning model on the'
    ' DeepSeek leg can spend it on thinking and return an empty reply, which is'
    ' accounted as malformed (S8) and yields PARTIAL.',
    'V13 CANARY: NOT RUN on this machine — XAI_API_KEY and DEEPSEEK_API_KEY are'
    ' absent from the environment, and the canary refuses OpenRouter, which is'
    ' not a substitute. 0 calls, USD 0.',
    'CI-LISTED OFFLINE GATES: all exit 0 with the tree unchanged — the'
    ' transcript is committed beside this report as'
    ' v12_second_review_offline_gates.txt. Canonical TM 2376 rows, sha256'
    ' bfa7d39d3f73809aadf1a794a55fa00448bb24842e27acef6e3eb5e4a93da654 before'
    ' and after; the three fenced store files are absent both times.',
]


def refuse(message: str) -> None:
    sys.stderr.write('sign refused: %s\n' % message)
    raise SystemExit(1)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    for key in (providers.XAI_KEY_ENV, providers.DEEPSEEK_KEY_ENV,
                providers.GLM_KEY_ENV):
        os.environ.pop(key, None)

    packet = read_sealed(PACKET)
    if packet['commit'] != REVIEWED_COMMIT:
        refuse('the sealed packet names commit %r, not the reviewed %r'
               % (packet['commit'], REVIEWED_COMMIT))
    # The probe report is readable JSON, not a sealed artifact: compare values.
    with open(REPORT, encoding='utf-8') as handle:
        committed = json.load(handle)
    fresh = probes.collect()
    drift = common.differing_keys(committed, fresh)
    if drift:
        refuse('the committed probe report does not reproduce; differing'
               ' fields: %s' % drift[:12])
    if fresh['broken_contracts'] or fresh['first_pass_probes']['broken']:
        refuse('a contract probe is broken: %s' % (
            fresh['first_pass_probes']['broken'] + fresh['broken_contracts']))
    if (fresh['open_cutover_conditions'] != EXPECTED_CONDITIONS
            or fresh['open_advisories'] != EXPECTED_ADVISORIES):
        refuse('open conditions moved: %s / %s' % (
            fresh['open_cutover_conditions'], fresh['open_advisories']))

    receipt = review.sign(packet, reviewer=common.REVIEWER,
                          findings=FINDINGS, disposition=DISPOSITION)
    sealed = seal(RECEIPT, receipt)
    verification = review.verify(PACKET, RECEIPT)
    sys.stdout.write(json.dumps({
        'receipt': sealed,
        'verification': verification,
        'disposition': DISPOSITION,
        'packet_bundle_sha256': packet['bundle_sha256'],
        'open_cutover_conditions': fresh['open_cutover_conditions'],
        'open_advisories': fresh['open_advisories'],
    }, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
