#!/usr/bin/env python3
"""H8976 — shared pieces of the second-reviewer probes.

Imported by ``h8976_v12_second_review_probes.py`` (money and canary) and by
``h8976_v12_second_review_store_probes.py`` (store, review and evidence).
Offline by construction: nothing here dials out or opens a canonical store.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
SRC = os.path.join(ROOT, 'src')
for _path in (SRC, HERE):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from pwg_pipeline import cli, model, promotion, providers, repository  # noqa: E402
from pwg_pipeline.evidence import read_sealed  # noqa: E402
import h8976_v12_review_probes as first_pass  # noqa: E402

REVIEWER = 'glm-5.4 (zai-coding-plan, ZCode)'
CAMPAIGN = 'second-review'
SCHEMA = 'pwg.pipeline.v12_second_review_probes.v1'


def git(*arguments: str) -> str:
    return subprocess.run(['git', *arguments], cwd=ROOT, capture_output=True,
                          text=True, encoding='utf-8', check=True).stdout


# The commit under review is the last one that touched the package. A later
# commit that leaves the package alone therefore reports the same commit, and
# the report can be reproduced from any descendant checkout.
REVIEWED_COMMIT = git('log', '-1', '--format=%H', '--', 'src/pwg_pipeline').strip()


def pop_provider_keys() -> None:
    """No probe may reach a paid provider, whatever the shell holds."""
    for key in (providers.XAI_KEY_ENV, providers.DEEPSEEK_KEY_ENV,
                providers.GLM_KEY_ENV):
        os.environ.pop(key, None)


def utf8_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')


def refused(function, exception) -> bool:
    try:
        function()
    except exception:
        return True
    return False


def fenced(path: str) -> bool:
    """True when the Wave-1 store fence refuses this path."""
    return refused(lambda: promotion.assert_scratch_store(path),
                   promotion.FenceViolation)


def make_repo(path: str):
    """A scratch campaign database with one job, in a temporary directory."""
    repo = repository.open_repository(path)
    repo.create_campaign(model.Campaign(
        campaign_id=CAMPAIGN, scope='second-review', language='ru',
        route=model.ROUTE_XAI, max_calls=4, cost_ceiling_usd=4.0,
        promotable=True, created_by='probe'))
    repo.add_job(model.Job(job_id='job1', campaign_id=CAMPAIGN,
                           kind='fragment', source_identity='pwg.f.1',
                           source_hash='a' * 64))
    return repo


def clean_rows(count: int = 2) -> list[dict]:
    return [{'tm_record_id': 'row-%d' % index,
             'target_string': 'огонь %d' % index,
             'generation': {'route_id': 'xai-tm', 'pipeline_version': 'v1'}}
            for index in range(count)]


def fake(route: str, **options) -> providers.FakeAdapter:
    adapter = providers.FakeAdapter(route, **options)
    adapter.default_model = 'fake-model'
    return adapter


def canary(workdir: str, adapters: dict, extra: list[str] | None = None):
    """Run the canary CLI over fake adapters; return (exit, report, stderr)."""
    os.makedirs(workdir, exist_ok=True)
    original = providers.adapter_for
    providers.adapter_for = lambda key: adapters[key]
    stdout, stderr = sys.stdout, sys.stderr
    out, err = io.StringIO(), io.StringIO()
    sys.stdout, sys.stderr = out, err
    try:
        code = cli.main(['--database', os.path.join(workdir, '..', 'unused.sqlite'),
                         'canary', '--workdir', workdir, *(extra or [])])
    finally:
        sys.stdout, sys.stderr = stdout, stderr
        providers.adapter_for = original
    report_path = os.path.join(workdir, 'canary_report.json')
    report = read_sealed(report_path) if os.path.exists(report_path) else None
    return code, report, err.getvalue()


def dispatches(adapters: dict) -> dict:
    return {name: adapter.calls for name, adapter in adapters.items()}


def differing_keys(left, right, prefix: str = '') -> list[str]:
    """Dotted key paths at which two nested mappings differ."""
    if isinstance(left, dict) and isinstance(right, dict):
        found: list[str] = []
        for key in sorted(set(left) | set(right)):
            name = '%s.%s' % (prefix, key) if prefix else str(key)
            found += differing_keys(left.get(key), right.get(key), name)
        return found
    return [] if left == right else [prefix]


def absolute_fields(value, prefix: str = '') -> list[str]:
    """Dotted key paths whose string value is a path inside this checkout."""
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            name = '%s.%s' % (prefix, key) if prefix else str(key)
            found += absolute_fields(item, name)
    elif isinstance(value, list):
        for item in value:
            found += absolute_fields(item, prefix + '[]')
    elif isinstance(value, str) and value.startswith(ROOT + '/'):
        found.append(prefix)
    return sorted(set(found))


def run(probes: dict, results: dict) -> None:
    """Run each probe in its own temporary directory, controls first."""
    for name, probe in probes.items():
        # The kernel's ledger can keep a handle briefly on Windows.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            results[name] = probe(tmp)
        if not results[name]['control_holds']:
            raise SystemExit('%s: positive control failed, probe is not evidence' % name)


def broken(group: dict, classes: tuple) -> list[str]:
    return sorted(name for name, row in group.items()
                  if row.get('class', 'contract') in classes and not row['holds'])


def report_text(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
