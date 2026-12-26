#!/usr/bin/env python3
"""H8976 — second-reviewer probes over the money and canary paths.

    PYTHONPATH=src python tools/h8976_v12_second_review_probes.py [--out report.json]

The first reviewer's six probes are re-run, then every finding of the second
review is probed the same way: the documented contract, the shipped code
exercised against it, and a positive control showing that the guard does fire on
the case it was built for. Offline by construction: provider credentials are
removed from the environment, adapters are fakes, and every file lives in a
temporary directory. Nothing here opens a canonical store.

Every probe carries a class:

``contract``           A Wave-1 money or store contract. One broken probe exits 1.
``cutover-condition``  True today and harmless while only scratch stores can be
                       written; must close before any legacy writer is disabled.
``advisory``           Evidence hygiene or an operator risk; nothing is broken.

Exit 0 when no ``contract`` probe is broken, 1 otherwise. Open conditions and
advisories are listed in the report and do not change the exit code.

The probes live in two files so that each stays under the token-size gate:
money and canary here, store, review and evidence in
``h8976_v12_second_review_store_probes.py``.
"""
from __future__ import annotations

import argparse
import inspect
import os
import sys

from pwg_pipeline import cli, kernel, model, providers
from pwg_pipeline.evidence import sha256_file
import h8976_v12_second_review_common as common
import h8976_v12_second_review_store_probes as store_probes

PAYLOAD = [{'fragment_id': 'f1', 'fragment_class': 'definition_gloss',
            'source_string': 'Feuer'}]


# --- probes -----------------------------------------------------------------

def probe_canary_rerun_never_pays_twice(tmp: str) -> dict:
    """A second run in the same workdir must not pay a second time."""
    pair = {'xai': common.fake(model.ROUTE_XAI),
            'deepseek': common.fake(model.ROUTE_DEEPSEEK)}
    workdir = os.path.join(tmp, 'same')
    code, report, _ = common.canary(workdir, pair)
    after_first = common.dispatches(pair)
    failure = 'a sealed report'
    try:
        common.canary(workdir, pair)
    except BaseException as exc:  # noqa: BLE001 - the refusal may be any type
        failure = '%s: %s' % (type(exc).__name__, str(exc)[:160])
    after_second = common.dispatches(pair)
    fresh = {'xai': common.fake(model.ROUTE_XAI),
             'deepseek': common.fake(model.ROUTE_DEEPSEEK)}
    common.canary(os.path.join(tmp, 'fresh'), fresh)
    return {
        'contract': 'PLAN R5.6: "At most one xAI request plus one DeepSeek'
                    ' request; USD 4 total"',
        'class': 'contract',
        'control_holds': (code == cli.EXIT_OK and report is not None
                          and report['verdict'] == 'GO'
                          and after_first == {'xai': 1, 'deepseek': 1}),
        'holds': after_second == after_first,
        'observed': 'dispatches per provider after run 1: %s; after a second run'
                    ' in the same workdir: %s (%s); a second run in a NEW workdir'
                    ' dispatched %s, so the bound holds per invocation and the'
                    ' one-run rule is the operator\'s' % (
                        after_first, after_second, failure,
                        common.dispatches(fresh)),
    }


class _UsageExplodes(providers.FakeAdapter):
    def normalize_usage(self, response):
        raise RuntimeError('usage normalization exploded')


def probe_kernel_finalizes_when_an_adapter_raises(tmp: str) -> dict:
    """kernel.py: "finalizes exactly one call record on *every* exit path"."""
    repo = common.make_repo(os.path.join(tmp, 'campaign.sqlite'))
    paid = kernel.PaidCallKernel(
        repo, campaign_id=common.CAMPAIGN,
        evidence_dir=os.path.join(tmp, 'evidence'),
        ledger_path=os.path.join(tmp, 'ledger.json'))
    raised = 'nothing'
    try:
        paid.execute(_UsageExplodes(model.ROUTE_XAI), job_ids=['job1'],
                     job_payloads=PAYLOAD, requested_model='fake-model',
                     idempotency_key='k1')
    except BaseException as exc:  # noqa: BLE001
        raised = type(exc).__name__
    accounting = repo.call_accounting(common.CAMPAIGN)
    pending = repo.unfinalized_calls(common.CAMPAIGN)
    repo.close()

    # Control: no shipped adapter can raise on a finite usage value.
    samples = [None, 0, 7, 7.0, -1, True, '7', float('nan'), float('inf')]
    shipped_raises: dict[str, str] = {}
    for name, adapter_class in providers.ADAPTERS.items():
        adapter = adapter_class()
        for value in samples:
            response = providers.ProviderResponse(
                raw_text='not json at all', served_model=None,
                raw_usage={'prompt_tokens': value, 'completion_tokens': value})
            for step in ('normalize_usage', 'parse_result'):
                try:
                    getattr(adapter, step)(response)
                except providers.ProviderError:
                    continue
                except BaseException as exc:  # noqa: BLE001
                    shipped_raises['%s.%s(%r)' % (name, step, value)] = type(exc).__name__
    finite_safe = all('nan' in key or 'inf' in key for key in shipped_raises)
    return {
        'contract': 'VERIFICATION V1: "One provider request creates exactly one'
                    ' reserved and finalized Call row"; kernel.py: "finalizes'
                    ' exactly one call record on *every* exit path: success,'
                    ' refusal, malformed output, timeout, or exception"',
        'class': 'cutover-condition',
        'control_holds': finite_safe,
        'holds': accounting['pending_calls'] == 0,
        'observed': 'an adapter whose normalize_usage raises %s leaves %d call'
                    ' row(s) unfinalized (pending_calls=%d); shipped adapters'
                    ' raise only on non-finite floats: %s' % (
                        raised, len(pending), accounting['pending_calls'],
                        shipped_raises),
    }


def probe_canary_workdir_is_fenced(tmp: str) -> dict:
    """cli.py: the canary is fenced hard, with "no canonical-path access"."""
    workdir = os.path.join(tmp, 'x', 'release', 'pwg_tm_canonical')
    os.makedirs(workdir)
    decoy = os.path.join(workdir, 'canonical.v1.jsonl')
    with open(decoy, 'wb') as handle:
        handle.write(b'{"tm_record_id": "decoy"}\n')
    before = sha256_file(decoy)
    pair = {'xai': common.fake(model.ROUTE_XAI),
            'deepseek': common.fake(model.ROUTE_DEEPSEEK)}
    code, report, _ = common.canary(workdir, pair)
    created = sorted(name for name in os.listdir(workdir)
                     if name != 'canonical.v1.jsonl')
    return {
        'contract': 'cli.py: "The canary command is the one paid surface, and'
                    ' it is fenced hard: at most one xAI plus one DeepSeek'
                    ' request, max_calls=2, USD 4 total, no retry, a'
                    ' non-promotable scratch-only campaign, and no'
                    ' canonical-path access"',
        'class': 'advisory',
        'control_holds': common.fenced(decoy),
        'holds': code == cli.EXIT_REFUSED and not created,
        'observed': 'a workdir named like the canonical release directory is'
                    ' accepted: the canary exited %d, dispatched %s and created'
                    ' %d files of its own there; the decoy canonical file is'
                    ' byte-identical afterwards: %s (the canary opens no'
                    ' canonical file; the workdir is not checked, so a mistyped'
                    ' --workdir litters the release tree with canary artifacts)'
                    % (code, common.dispatches(pair), len(created),
                       sha256_file(decoy) == before),
        'created': created,
    }


def probe_empty_reply_is_billed_and_counted(tmp: str) -> dict:
    """V13: "the canary report states calls made and total cost"."""
    empty = providers.ProviderResponse(
        raw_text='', served_model='fake-model',
        raw_usage={'prompt_tokens': 900, 'completion_tokens': 256})
    pair = {'xai': common.fake(model.ROUTE_XAI),
            'deepseek': common.fake(model.ROUTE_DEEPSEEK, responses=[empty])}
    code, report, _ = common.canary(os.path.join(tmp, 'empty'), pair)
    control = {'xai': common.fake(model.ROUTE_XAI),
               'deepseek': common.fake(model.ROUTE_DEEPSEEK)}
    _, clean, _ = common.canary(os.path.join(tmp, 'clean'), control)
    return {
        'contract': 'VERIFICATION V13: "the canary report states calls made and'
                    ' total cost"',
        'class': 'contract',
        'control_holds': clean['verdict'] == 'GO' and clean['calls_made'] == 2,
        'holds': (report['calls_made'] == 2 and report['successful_calls'] == 1
                  and report['unevaluable_calls'] == 0
                  and report['observed_cost_usd'] > clean['observed_cost_usd'] / 2
                  and report['verdict'] != 'GO'),
        'observed': 'an empty DeepSeek reply with usage: calls_made %d,'
                    ' successful %d, USD %.6f, verdict %s (a thinking model that'
                    ' spends the output limit on reasoning lands here)' % (
                        report['calls_made'], report['successful_calls'],
                        report['observed_cost_usd'], report['verdict']),
    }


def probe_provider_exception_is_counted(tmp: str) -> dict:
    """V13: a billed call may not vanish from the count."""
    broken = common.fake(model.ROUTE_XAI, raises=RuntimeError('connection reset'))
    pair = {'xai': broken, 'deepseek': common.fake(model.ROUTE_DEEPSEEK)}
    code, report, _ = common.canary(os.path.join(tmp, 'exception'), pair)
    return {
        'contract': 'VERIFICATION V1: "One provider request creates exactly one'
                    ' reserved and finalized Call row"',
        'class': 'contract',
        'control_holds': pair['deepseek'].calls == 1
                        and report['successful_calls'] == 1,
        'holds': (report['calls_made'] == sum(common.dispatches(pair).values())
                  and report['unevaluable_calls'] == 1
                  and report['verdict'] != 'GO'),
        'observed': 'dispatched %s, calls_made %d, unevaluable %d, verdict %s' % (
            common.dispatches(pair), report['calls_made'],
            report['unevaluable_calls'], report['verdict']),
    }


def probe_paid_client_has_no_retry(_tmp: str) -> dict:
    """PLAN R5.6: no retries, rerolls or fallback calls."""
    client = inspect.getsource(providers._OpenAICompatibleAdapter._client)
    invoke = inspect.getsource(providers._OpenAICompatibleAdapter.invoke)
    return {
        'contract': 'PLAN R5.6: "no retries/rerolls/promotion"',
        'class': 'contract',
        'control_holds': bool(client) and bool(invoke),
        'holds': ('max_retries=0' in client and 'timeout=' in client
                  and 'max_tokens=request.max_output_tokens' in invoke),
        'observed': 'the paid client is built with max_retries=0 and a'
                    ' timeout; the request carries max_tokens = the kernel'
                    ' ceiling, so the pre-spend worst case is a true bound on'
                    ' output',
    }


def probe_bound_breaches_are_refused_before_io(tmp: str) -> dict:
    """cli.py: at most two calls, USD 4, never promotable, two named providers."""
    cases = [
        (['--providers', 'openrouter'], 'unknown provider'),
        (['--max-calls', '3'], 'may not exceed'),
        (['--cost-ceiling-usd', '5'], 'may not exceed'),
        (['--promotable'], 'never promotable'),
        (['--providers', 'xai,deepseek', '--max-calls', '1'], 'do not fit'),
    ]
    pair = {'xai': common.fake(model.ROUTE_XAI),
            'deepseek': common.fake(model.ROUTE_DEEPSEEK)}
    results = []
    for index, (extra, needle) in enumerate(cases):
        code, _, stderr = common.canary(os.path.join(tmp, 'case-%d' % index),
                                        pair, extra)
        results.append({'arguments': ' '.join(extra), 'exit': code,
                        'refused': code == cli.EXIT_REFUSED and needle in stderr})
    return {
        'contract': 'cli.py: "at most one xAI plus one DeepSeek request,'
                    ' max_calls=2, USD 4 total, no retry, a non-promotable'
                    ' scratch-only campaign"',
        'class': 'contract',
        'control_holds': all(row['exit'] == cli.EXIT_REFUSED for row in results),
        'holds': all(row['refused'] for row in results) and not any(
            common.dispatches(pair).values()),
        'observed': results,
    }


MONEY_PROBES = {
    'S1_canary_rerun_never_pays_twice': probe_canary_rerun_never_pays_twice,
    'S2_kernel_finalizes_when_an_adapter_raises': probe_kernel_finalizes_when_an_adapter_raises,
    'S7_canary_workdir_is_fenced': probe_canary_workdir_is_fenced,
    'S8_empty_reply_is_billed_and_counted': probe_empty_reply_is_billed_and_counted,
    'S9_provider_exception_is_counted': probe_provider_exception_is_counted,
    'S10_paid_client_has_no_retry': probe_paid_client_has_no_retry,
    'S11_bound_breaches_are_refused_before_io': probe_bound_breaches_are_refused_before_io,
}


def _numbered(name: str) -> int:
    return int(name.split('_', 1)[0][1:])


# Both files, in S-number order, wherever each probe is defined.
PROBES = dict(sorted({**MONEY_PROBES, **store_probes.PROBES}.items(),
                     key=lambda item: _numbered(item[0])))


def collect() -> dict:
    """Run every probe offline and return the report; writes no file."""
    repeated: dict = {}
    common.run(common.first_pass.PROBES, repeated)
    second: dict = {}
    common.run(PROBES, second)
    return {
        'schema': common.SCHEMA,
        'reviewed_commit': common.REVIEWED_COMMIT,
        'reviewer': common.REVIEWER,
        'first_pass_probes': {'probes': repeated,
                              'broken': common.broken(repeated, ('contract',))},
        'second_review_probes': second,
        'broken_contracts': common.broken(second, ('contract',)),
        'open_cutover_conditions': common.broken(second, ('cutover-condition',)),
        'open_advisories': common.broken(second, ('advisory',)),
        'provider_calls': 0,
    }


def main(argv: list[str] | None = None) -> int:
    common.utf8_streams()
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out')
    args = parser.parse_args(argv)
    common.pop_provider_keys()

    report = collect()
    text = common.report_text(report)
    if args.out:
        with open(args.out, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
    sys.stdout.write(text)
    return 1 if report['broken_contracts'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
