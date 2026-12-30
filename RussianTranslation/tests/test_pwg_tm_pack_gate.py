"""The committed pack gate: it belongs to the committed pack and re-scores the same."""
import os
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'src'))

import pwg_tm_canonical as C  # noqa: E402
import pwg_tm_pack_gate as G  # noqa: E402
import pwg_tm_release as R  # noqa: E402

GATE = os.path.dirname(R.PACK_GATE)
#: the first judge recorded in the committed gate (GLM 5.4 was rate-limited on
#: 30-12-2026, so that day's gate uses Kimi K3.1 Pro as its first judge)
PRIMARY = 'kimi' if os.path.exists(os.path.join(GATE, 'judge_kimi.jsonl')) else 'glm'


def test_gate_result_is_for_the_committed_pack():
    report = C.load_json(R.PACK_GATE)
    assert report['sample']['publication_sha256'] == C.sha256_file(C.DEFAULT_PUBLICATION)
    pool = {r['sense_key']: r for r in G.pool_rows(C.DEFAULT_PUBLICATION)}
    rows = C.read_jsonl(os.path.join(GATE, 'adjudication400.jsonl'))
    assert len(rows) == 400 == len({r['sense_key'] for r in rows})
    for row in rows:
        assert pool[row['sense_key']]['target_string'] == row['target_string']


def test_scoring_the_committed_verdicts_gives_the_committed_report(tmp_path):
    work = tmp_path / 'gate'
    shutil.copytree(GATE, work)
    os.remove(work / 'quality_report.json')
    G.main(['score', '--dir', str(work), '--primary', PRIMARY])
    assert C.load_json(str(work / 'quality_report.json')) == C.load_json(R.PACK_GATE)


def test_scoring_refuses_a_dispute_without_a_third_verdict(tmp_path):
    work = tmp_path / 'gate'
    shutil.copytree(GATE, work)
    os.remove(work / 'judge_third.jsonl')
    with pytest.raises(SystemExit, match='no third verdict'):
        G.main(['score', '--dir', str(work), '--primary', PRIMARY])


def test_no_judge_is_a_claude_model():
    assert not [m for _p, _u, m in G.JUDGES.values() if 'claude' in m]
