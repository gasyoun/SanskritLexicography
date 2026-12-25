"""Regression tests for the H1349 wave-2 precision-panel scaffold.

Pins the pure helpers of the sampler + aggregator (freq bands, Wilson CI, panel
majority vote, tier x frequency stratification) — no heavy deps, no live panel.

Run: `pytest tests/test_saru_gloss_wave2.py` (working dir RussianTranslation).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

import json

import pytest

import gold_agreement as G
import saru_gloss_sample as S
import saru_gloss_aggregate as A

GOLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gold')
PANEL_VOTES = os.path.join(GOLD, 'saru_gloss_double_review.jsonl')


def test_freq_band_boundaries():
    assert S.freq_band(1) == 'hapax(1)'
    assert S.freq_band(2) == 'low(2-9)'
    assert S.freq_band(9) == 'low(2-9)'
    assert S.freq_band(10) == 'mid(10-99)'
    assert S.freq_band(99) == 'mid(10-99)'
    assert S.freq_band(100) == 'high(100+)'
    assert S.freq_band(5000) == 'high(100+)'


def test_wilson_interval():
    assert A.wilson(0, 0) == (0.0, 0.0)
    lo, hi = A.wilson(10, 10)          # all-correct: hi hits ~100, lo well below
    assert hi > 99.0 and lo < 100.0 and lo > 60.0
    lo, hi = A.wilson(5, 10)           # 50% centred, interval straddles 50
    assert lo < 50.0 < hi
    lo, hi = A.wilson(80, 100)         # tighter with n
    assert 70.0 < lo < 80.0 < hi < 88.0


def test_panel_majority():
    assert A.majority(['correct', 'correct', 'correct']) == ('correct', 'unanimous')
    assert A.majority(['correct', 'correct', 'wrong']) == ('correct', 'majority')
    lbl, agree = A.majority(['correct', 'wrong', 'unsure'])
    assert agree == 'split'            # no value reaches 2 of 3


def test_stratified_balances_cells_and_is_reproducible():
    # 3 tiers x 2 bands populated unevenly; k=3/cell; a small cell takes all.
    rows = []
    for tier in ('dcs', 'vidyut', 'marker'):
        for n in (1, 1, 1, 1, 1, 50, 50, 50, 50, 50):   # 5 hapax + 5 mid per tier
            rows.append({'slp1': f'{tier}{n}', 'sa': 'x', 'n': n, 'tier': tier,
                         'lemma': 'l', 'upos': 'NOUN', 'root': '', 'top_ru': 'ru'})
    # shrink one cell so it must take all it has
    rows = [r for r in rows if not (r['tier'] == 'marker' and r['n'] == 50)][:26] + \
        [r for r in rows if r['tier'] == 'marker' and r['n'] == 50][:2]

    s1, cells = S.stratified(rows, 3, seed=42)
    s2, _ = S.stratified(rows, 3, seed=42)
    assert [r['slp1'] for r in s1] == [r['slp1'] for r in s2]   # reproducible

    import collections
    comp = collections.Counter((r['tier'], S.freq_band(r['n'])) for r in s1)
    # every populated cell present; capped at min(3, available)
    for cell, avail in cells.items():
        assert comp[cell] == min(3, len(avail))


def test_panel_votes_are_attributed_to_llm_judges():
    label_map = {'correct': 'correct', 'wrong': 'wrong-sense'}
    judges = {'haiku': {7: {'gloss_verdict': 'correct'}},
              'opus': {7: {'gloss_verdict': 'unsure'}},
              'sonnet': {7: {'gloss_verdict': 'wrong'}}}
    assert A.panel_vote_rows(7, judges, label_map) == [
        {'id': 7, 'panel_label': 'correct', 'judge': 'llm:haiku'},
        {'id': 7, 'panel_label': 'wrong-sense', 'judge': 'llm:sonnet'}]


def test_committed_panel_file_matches_judge_files():
    votes = A.load_jsonl(PANEL_VOTES)
    assert len(votes) == 326
    label_map = {'correct': 'correct', 'partial': 'partial', 'wrong': 'wrong-sense'}
    source = {}
    for name in ('haiku', 'opus', 'sonnet'):
        for r in A.load_jsonl(os.path.join(GOLD, f'saru_gloss_labels_{name}.jsonl')):
            if r['gloss_verdict'] in label_map:
                source[(r['id'], f'llm:{name}')] = label_map[r['gloss_verdict']]
    assert {(v['id'], v['judge']): v['panel_label'] for v in votes} == source
    assert all('human_label' not in v for v in votes)


@pytest.mark.parametrize('rows', [
    [{'id': 0, 'human_label': 'correct'}, {'id': 0, 'human_label': 'correct'}],  # old shape
    [{'id': 0, 'panel_label': 'correct', 'judge': 'llm:opus'}],
    [{'id': 0, 'human_label': 'correct', 'reviewer_id': 'opus', 'judge': 'llm:opus'}],
])
def test_agreement_refuses_labels_without_human_provenance(tmp_path, rows):
    src = tmp_path / 'labels.jsonl'
    src.write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
    out = tmp_path / 'reports'
    with pytest.raises(SystemExit, match='refusing to report human agreement'):
        G.main([str(src), str(out)])
    assert not out.exists()


def test_agreement_accepts_two_named_humans():
    rows = [{'id': 0, 'human_label': 'correct', 'reviewer_id': r} for r in ('MG', 'ML')]
    assert G.provenance_errors(rows) == []
