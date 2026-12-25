"""The committed 500-headword list keeps the promises its report makes."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))

import build_core500 as B

with open(os.path.join(B.OUT, 'core500.tsv'), encoding='utf-8') as f:
    HEAD, *ROWS = [line.rstrip('\n').split('\t') for line in f]
ROWS = [dict(zip(HEAD, r)) for r in ROWS]
BY_KEY = {r['k1']: r for r in ROWS}


def test_five_hundred_distinct_headwords_in_frequency_order():
    assert len(ROWS) == len(BY_KEY) == B.SIZE
    counts = [int(r['dcs_count']) for r in ROWS]
    assert counts == sorted(counts, reverse=True)


def test_vocalic_r_stems_survive_the_spelling_difference():
    for lemma, key in (('kf', 'kar'), ('dfS', 'darS'), ('pitf', 'pitar'), ('mahat', 'mahant')):
        assert lemma in BY_KEY[key]['dcs_lemma'].split(',')
        assert lemma not in BY_KEY


def test_prefixed_core_verbs_sit_under_their_root():
    for lemma, (root, prefix) in B.PREFIXED.items():
        assert lemma in BY_KEY[root]['dcs_lemma'].split(',')
        assert not prefix or prefix in BY_KEY[root]['prefixes'].split(',')


def test_summary_matches_the_list():
    with open(os.path.join(B.OUT, 'core500.summary.json'), encoding='utf-8') as f:
        summary = json.load(f)
    groups = collections.Counter(r['group'] for r in ROWS)
    assert {g[0]: v['headwords'] for g, v in summary['groups'].items()} == dict(groups)
    assert summary['total']['blocks'] == sum(int(r['blocks']) for r in ROWS)
