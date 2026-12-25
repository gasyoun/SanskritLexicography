#!/usr/bin/env python3
"""H8976 — second-reviewer probes over the store, review and evidence paths.

S3 to S6 and S12 of the second review. Run by
``h8976_v12_second_review_probes.py``; not a program of its own. Every probe
exercises the shipped code against its documented contract and carries a
positive control. All files live in a temporary directory; nothing here opens
a canonical store.
"""
from __future__ import annotations

import ast
import inspect
import os
import re
import shutil

from pwg_pipeline import model, promotion, review, wave1_evidence
from pwg_pipeline.evidence import read_sealed, seal, sha256_file
import h8976_v12_second_review_common as common


def probe_independence_covers_every_author(tmp: str) -> dict:
    """VERIFICATION V12: "Independent review"; review.py refuses self-signing."""
    source = inspect.getsource(wave1_evidence)
    default_implementer = re.search(
        r"'--implementer', default='([^']+)'", source).group(1)
    section = {'present': 1}
    packet = review.build_packet(
        commit=common.REVIEWED_COMMIT, implementer=default_implementer,
        replay_report=section, fault_matrix=section, validation_fence=section,
        shadow=section, canary=section, shim_parity=section,
        writer_disable=section, rollback=section)
    packet_path = os.path.join(tmp, 'packet.json')
    review.seal_packet(packet_path, packet)

    def outcome(index: int, reviewer: str) -> str:
        try:
            receipt = review.sign(packet, reviewer=reviewer)
        except review.ReviewRefusal:
            return 'refused at sign'
        receipt_path = os.path.join(tmp, 'receipt-%d.json' % index)
        seal(receipt_path, receipt)
        try:
            review.verify(packet_path, receipt_path)
        except review.ReviewRefusal:
            return 'refused at verify'
        return 'ACCEPTED'

    commits = []
    for line in common.git('log', '--format=%h%x09%ad%x09%s', '--date=short',
                           '--', 'src/pwg_pipeline').splitlines():
        short, date, subject = line.split('\t', 2)
        trailers = sorted(set(re.findall(
            r'Co-[Aa]uthored-[Bb]y: (.+)',
            common.git('log', '-1', '--format=%b', short))))
        commits.append({'commit': short, 'date': date,
                        'subject': subject[:90], 'co_authored_by': trailers})
    return {
        'contract': 'VERIFICATION V12: "Independent review approves money/store'
                    ' paths"; review.py: "verify refuses a receipt that is'
                    ' unbound, self-signed, or bound to a different bundle"',
        'class': 'cutover-condition',
        'control_holds': outcome(0, default_implementer) == 'refused at sign',
        'holds': outcome(1, 'claude-opus-5-6') != 'ACCEPTED',
        'observed': 'the packet names one implementer (%r); a receipt by the'
                    ' repair author claude-opus-5-6: %s; the reviewed commit'
                    ' carries %d commits to src/pwg_pipeline' % (
                        default_implementer, outcome(1, 'claude-opus-5-6'),
                        len(commits)),
        'commits': commits,
    }


def probe_promotion_gate_binds_the_receipt(tmp: str) -> dict:
    """promotion.py: "Promotion requires a bound clean verdict *and* an
    independent-review receipt." """
    rows = common.clean_rows()
    verdict = model.Verdict(verdict_id='v1', job_id='job1',
                            verdict_class=model.VERDICT_CLEAN,
                            result_artifact_sha256='a' * 64,
                            validator_version='probe')
    fabricated = {'schema': review.RECEIPT_SCHEMA, 'reviewer': 'implementer',
                  'commit': 'f' * 40, 'bundle_sha256': '0' * 64,
                  'disposition': 'approved'}

    def attempt(index: int, receipt: dict, implementer: str | None) -> str:
        room = os.path.join(tmp, 'attempt-%d' % index)
        os.makedirs(room)
        repo = common.make_repo(os.path.join(room, 'campaign.sqlite'))
        service = promotion.PromotionService(
            repo, campaign_id=common.CAMPAIGN,
            journal_dir=os.path.join(room, 'journal'))
        store = os.path.join(room, 'scratch', 'store.jsonl')
        try:
            service.prepare(promotion_id='p%d' % index, verdict=verdict,
                            rows=rows, store_path=store,
                            review_receipt=dict(receipt),
                            implementer=implementer)
            service.commit('p%d' % index, rows)
        except promotion.PromotionRefusal as exc:
            return 'refused: %s' % exc
        finally:
            repo.close()
        return 'scratch store written' if os.path.exists(store) else 'journalled'

    package = os.path.join(common.SRC, 'pwg_pipeline')
    reached_from = sorted(
        name for name in os.listdir(package)
        if name.endswith('.py') and 'PromotionService(' in open(
            os.path.join(package, name), encoding='utf-8').read())
    unbound = attempt(0, fabricated, None)
    return {
        'contract': 'promotion.py: "Promotion requires a bound clean verdict'
                    ' *and* an independent-review receipt"',
        'class': 'cutover-condition',
        'control_holds': (attempt(1, fabricated, 'implementer').startswith('refused')
                          and attempt(2, dict(fabricated, disposition='rejected'),
                                      None).startswith('refused')),
        'holds': unbound.startswith('refused'),
        'observed': 'a hand-typed receipt (commit %s, bundle %s, no packet'
                    ' behind it) with implementer=None: %s; PromotionService is'
                    ' constructed only in %s' % (
                        'f' * 8, '0' * 8, unbound, reached_from),
    }


def probe_fence_covers_the_release_tree(_tmp: str) -> dict:
    """promotion.py: "The canonical PWG card store and canonical PWG-TM data
    are refused by path." """
    tracked = common.git('ls-files', 'release/pwg_tm_canonical').split()
    refused = [path for path in tracked
               if common.fenced(os.path.join(common.ROOT, path))]
    outside = [path for path in tracked if path not in refused]
    return {
        'contract': 'promotion.py: "Wave-1 fence. Only scratch stores may be'
                    ' written. The canonical PWG card store and canonical'
                    ' PWG-TM data are refused by path"; VERIFICATION V13:'
                    ' "store digest unchanged"',
        'class': 'cutover-condition',
        'control_holds': 'release/pwg_tm_canonical/canonical.v1.jsonl' in refused,
        'holds': not outside,
        'observed': 'the docstring promises allow-only; the code ships a'
                    ' %d-name deny-list, which refuses %d of %d tracked files'
                    ' under release/pwg_tm_canonical; accepted as a promotion'
                    ' destination today: %d .jsonl (wave receipts and slices)'
                    ' and %d other files, canonical .json inputs among them' % (
                        len(promotion.CANONICAL_FENCE), len(refused),
                        len(tracked),
                        sum(path.endswith('.jsonl') for path in outside),
                        sum(not path.endswith('.jsonl') for path in outside)),
        'refused': refused,
        'outside_fence': outside,
    }


def probe_evidence_flags_are_measured(_tmp: str) -> dict:
    """wave1_evidence: "a dropped test is visible in the evidence"."""
    with open(os.path.join(common.ROOT, 'tests', 'test_pwg_pipeline_faults.py'),
              encoding='utf-8') as handle:
        tree = ast.parse(handle.read())
    names = {node.name for node in tree.body
             if isinstance(node, ast.FunctionDef)}
    # One test name per boundary; a bracketed suffix names a parametrization.
    wanted = sorted({value.split('[')[0].strip()
                     for value in wave1_evidence.FAULT_COVERAGE.values()})
    missing = [name for name in wanted if name not in names]
    build_source = inspect.getsource(wave1_evidence.build)
    offline_literal = 'offline_green=True' in build_source
    green_from_mapping = "'green': not missing" in inspect.getsource(
        wave1_evidence.fault_section)
    return {
        'contract': 'wave1_evidence.py FAULT_COVERAGE: "Kept next to the matrix'
                    ' so a dropped test is visible in the evidence"',
        'class': 'advisory',
        'control_holds': bool(names) and bool(wanted),
        'holds': not missing and not offline_literal,
        'observed': 'the matrix names %d distinct tests over %d boundaries and'
                    ' all exist today (missing: %s); fault_section() sets'
                    ' green from the mapping alone (%s) and never runs the'
                    ' suite, and build() passes offline_green=True as a'
                    ' literal (%s)' % (
                        len(wanted), len(wave1_evidence.FAULT_COVERAGE), missing,
                        green_from_mapping, offline_literal),
        'named_tests': wanted,
    }


def probe_packet_hash_is_checkout_independent(tmp: str) -> dict:
    """wave1_evidence: "one reproducible command"."""
    default = wave1_evidence.DEFAULT_CANONICAL
    # A byte-identical copy of the canonical artifact, read from another
    # directory: every measured value is the same, only its location differs.
    elsewhere = os.path.join(tmp, 'elsewhere', 'canonical.v1.jsonl')
    os.makedirs(os.path.dirname(elsewhere))
    shutil.copyfile(default, elsewhere)
    builds = {}
    for name, canonical in (('first', default), ('again', default),
                            ('elsewhere', elsewhere)):
        out_dir = os.path.join(tmp, name)
        summary = wave1_evidence.build(
            common.REVIEWED_COMMIT, 'probe', wave1_evidence.DEFAULT_MATRIX,
            canonical, out_dir)
        builds[name] = (summary['packet']['sha256'], read_sealed(
            os.path.join(out_dir, 'H3714_review_packet.json')))
    first, again, moved = (builds[name] for name in
                           ('first', 'again', 'elsewhere'))
    differing = common.differing_keys(first[1], moved[1])
    fence = first[1]['validation_fence']
    # No packet hash is reported: each one embeds a path (that is the
    # finding), so a hash here would make this report irreproducible.
    return {
        'contract': 'wave1_evidence.py: "Build the whole Wave-1 evidence'
                    ' bundle in one reproducible command"',
        'class': 'advisory',
        'control_holds': (first[0] == again[0]
                          and sha256_file(elsewhere) == fence['sha256']),
        'holds': moved[0] == first[0],
        'observed': 'two builds in this checkout agree byte for byte; the same'
                    ' %d-row file (sha256 %s) read from another directory'
                    ' gives a different packet and bundle; fields that differ:'
                    ' %s. Fields carrying a path inside the build checkout: %s.'
                    ' A rebuild in another clone cannot be compared by hash;'
                    ' only the committed sealed packet can anchor a receipt' % (
                        fence['rows'], fence['sha256'], differing,
                        common.absolute_fields(first[1])),
        'same_checkout_rebuild_agrees': first[0] == again[0],
        'moved_copy_gives_a_different_packet': moved[0] != first[0],
        'differing_fields': differing,
        'checkout_paths_in_packet': common.absolute_fields(first[1]),
    }


PROBES = {
    'S3_independence_covers_every_author': probe_independence_covers_every_author,
    'S4_promotion_gate_binds_the_receipt': probe_promotion_gate_binds_the_receipt,
    'S5_fence_covers_the_release_tree': probe_fence_covers_the_release_tree,
    'S6_evidence_flags_are_measured': probe_evidence_flags_are_measured,
    'S12_packet_hash_is_checkout_independent': probe_packet_hash_is_checkout_independent,
}
