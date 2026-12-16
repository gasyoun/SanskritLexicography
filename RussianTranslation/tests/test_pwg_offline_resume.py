"""Offline integration regressions: real CLI parser, fixture PWG, no network."""
import json
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / 'src'
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / 'pilot'))
import microstructure as M
import pwg_tm_generate as gen
import verb_worklist as worklist


def cli(tmp, *extra, verb='run', keys=('agni', 'akzara'), source=gen.PWG_FIXTURE):
    queue = tmp / 'queue.jsonl'
    gen.C.write_jsonl(queue, [{'k1': key} for key in keys])
    return gen.main([verb, '--route', gen.ROUTE_ID, '--queue', str(queue),
                     '--allow-unfrozen', '--no-reuse', '--out-dir', str(tmp / 'out'),
                     '--pwg', str(source), *extra])


def test_resume_preserves_both_windows_and_is_idempotent(tmp_path):
    out = tmp_path / 'out'
    assert cli(tmp_path, '--limit', '1') == 0
    assert cli(tmp_path, '--resume') == 0
    rows = sum((gen.C.read_jsonl(out / name) for name in gen._OUTPUTS[:2]), [])
    ids = {r['fragment_id'] for r in rows}
    assert len(ids) == len(rows) == len(gen.C.read_jsonl(out / gen._OUTPUTS[2]))
    assert {r['source_locator']['key1'] for r in rows} == {'agni', 'akzara'}
    before = {p.name: p.read_bytes() for p in out.iterdir()}
    assert cli(tmp_path, '--resume') == 0
    assert before == {p.name: p.read_bytes() for p in out.iterdir()}
    with pytest.raises(SystemExit, match='existing output'):
        cli(tmp_path)
    with pytest.raises(SystemExit, match='mismatch'):
        cli(tmp_path, '--resume', keys=('akzara', 'agni'))


@pytest.mark.parametrize('verb', ['run', 'drain'])
def test_missing_source_is_never_completed(tmp_path, verb):
    with pytest.raises(SystemExit, match='missing input'):
        cli(tmp_path, verb=verb, source=tmp_path/'missing')
    assert cli(tmp_path, verb=verb, keys=('agni', 'absent')) != 0
    out = tmp_path / 'out'
    assert not (out / 'checkpoint.json').exists()
    assert gen.C.load_json(out/'source_error.json')['missing_source_keys'] == ['absent']


def test_recovery_preserves_torn_tail_and_rejects_modified_prefix(tmp_path):
    assert cli(tmp_path, '--max-keys', '1', verb='drain') == 0
    out = tmp_path / 'out'
    accepted = out / 'promoted.jsonl'
    with accepted.open('ab') as f:
        f.write(b'{"uncommitted"')
    assert cli(tmp_path, '--resume', verb='drain') == 0
    assert next(out.glob('.uncommitted-*')).read_bytes() == b'{"uncommitted"'
    assert gen.C.read_jsonl(accepted)
    accepted.write_bytes(b'!' + accepted.read_bytes()[1:])
    with pytest.raises(SystemExit, match='changed output'):
        cli(tmp_path, '--resume', verb='drain')


def test_end_to_end_identities_and_context():
    recs = [{'k1': 'a', 'k2': 'a', 'h': '', 'header': '<L>%s<pc>1-0001' % n,
             'body': '{#a#} 1〉 {%Bank%} <ls>A</ls>'} for n in ('1', '2.3')]
    parents, frags = gen.extract_records(recs)
    assert len({r['record_id'] for r in parents}) == 2
    assert len({r['fragment_id'] for r in frags}) == len(frags)
    targets = ['берег', 'скамья']
    glosses = [r for r in frags if r['fragment_class'] == 'definition_gloss']
    drafts = {r['fragment_id']: {'target_string': '{%' + target + '%}'}
              for r, target in zip(glosses, targets)}
    filled, _ = gen.apply_targets(frags, drafts, {})
    rendered = [r['target_string'] for r in filled if r['fragment_class'] == 'sense'
                and '{%' in r['source_string']]
    assert all(t in r for t, r in zip(targets, rendered)) and len(rendered) == 2
    filled, _ = gen.apply_targets(frags, {glosses[0]['fragment_id']: next(iter(drafts.values()))}, {})
    assert not [r for r in filled if r['fragment_class'] == 'sense'
                and r['parent_record_id'] == parents[1]['record_id'] and r.get('target_string')]


def test_faithful_numbering_and_lossless_export():
    body = '{#a#} <lex>m.</lex>\n<div n="1"> I〉 1〉 a〉 α〉 {%A%} β〉 {%B%} II〉 {%C%}'
    units = gen.source_publication({'k1': 'a', 'k2': 'a', 'h': '', 'body': body})
    senses = list(gen.C.sense_units(units))
    assert ''.join(r[1] for r in senses) == body
    assert [r[0] for r in senses][-3:] == ['I1aα', 'I1aβ', 'II']
    assert ''.join(seg['text'] for seg in M.split_senses(body, preserve_head=True)) == body


@pytest.mark.parametrize('bad', [
    '<ls>B</ls> {#a#} {#a#} {%плод%}',
    '<ls>A</ls> {#a#} {%плод%}',
    '<ls>A</ls> {%плод%} {#a#} {#a#}',
    '<ls>A</ls> {#a#} {#a#} плод',
    '<ls>A</ls> {#a#} {#a#} {%плод%} <lex>m.</lex>',
])
def test_tolerant_counts_cannot_hide_changed_structure(bad):
    source = '<ls>A</ls> {#a#} {#a#} {%Frucht%}'
    assert gen.G.structure_flags(source, bad) == ['STRUCTURE-CHANGED']
    assert not gen.G.structure_flags(source, source.replace('Frucht', 'плод'))


def test_ab_is_immutable_and_proposals_remain_advisory(tmp_path):
    glossary = tmp_path / 'glossary.tsv'
    glossary.write_text('Silbe, unvergänglich.\tслог, нетленный.\n', encoding='utf-8')
    assert cli(tmp_path, '--glossary', str(glossary)) == 0
    rows = gen.C.read_jsonl(tmp_path/'out'/'promoted.jsonl')
    assert any(r['source_string'] == r['target_string'] == '<ab>vgl.</ab>' for r in rows)
    proposed = [r for r in rows if r['generation']['origin'] == 'glossary_proposal']
    assert len(proposed) == 1 and proposed[0]['reuse_policy'] == 'suggest_only'
    assert proposed[0]['gate_receipt']['reuse_policy'] == 'suggest_only'
    glossary.write_text('A\tБ\n', encoding='utf-8')
    with pytest.raises(SystemExit, match='mismatch'):
        cli(tmp_path, '--glossary', str(glossary), '--resume')


def test_worklist_uses_runtime_roots(tmp_path, monkeypatch):
    preverb = tmp_path/'PWG'/'verbs01'/'pwg_preverb1.txt'
    preverb.parent.mkdir(parents=True)
    preverb.write_text(';; Case 1: L=1, k1=gam, k2=x, code=x,\n', encoding='utf-8')
    freq = tmp_path/'freq.json'
    freq.write_text(json.dumps([{'key1': 'gam', 'score': 1, 'bytes': 5}]), encoding='utf-8')
    (tmp_path/'gam.rootmap.json').write_text('{}', encoding='utf-8')
    store = tmp_path/'store'
    monkeypatch.setenv('CSL_SIBLING_ROOT', str(tmp_path))
    monkeypatch.setenv('PWG_RU_STORE', str(store))
    monkeypatch.setenv('PWG_INPUT_DIR', str(tmp_path))
    monkeypatch.setenv('PWG_FREQ_MANIFEST', str(freq))
    with pytest.raises(SystemExit, match='missing translation store'):
        worklist.build_worklist()
    store.write_text('', encoding='utf-8')
    assert worklist.build_worklist()['runnable_remaining'] == ['gam']
    store.write_text('{"key1":"gam"}\n', encoding='utf-8')
    assert worklist.build_worklist()['runnable_remaining'] == []


def test_only_join_prose_between_citations_and_requeue_partial_senses():
    gloss = {'{%Tier%}': '{%животное%}'}
    source = '{%Tier%} <ls>A_im_</ls>_im_<ls>B</ls>_in_<ls>C</ls> im Text'
    assert gen.merge_glosses(source, gloss) == (
        '{%животное%} <ls>A_im_</ls>_в_<ls>B</ls>_в_<ls>C</ls> im Text')
    assert gen.merge_glosses(source, {}) == source
    recs = [{'k1': 'a', 'h': '', 'body': source}]
    _, frags = gen.extract_records(recs)
    filled, _ = gen.apply_targets(frags, {}, {}, glossary=gloss)
    pending = gen.unique_unfilled_rows(filled)
    assert len(pending) == 1 and pending[0]['fragment_class'] == 'sense'
    assert pending[0]['source_hash'] == gen.C.sha256_text(source)
    with pytest.raises(SystemExit, match='draft source mismatch'):
        gen.apply_targets(frags, {pending[0]['fragment_id']: {'source_hash': 'wrong'}}, {})


def test_editorial_lowercase_labels_are_rendered_not_rewritten(monkeypatch):
    import pwg_ab_ru as ab
    monkeypatch.setattr(ab.pwg_ab, 'resolve', lambda _: None)
    assert ab.display('patron.')[0] == ab.display('Patron.')[0] == 'патроним.'
    assert ab.display('geschr.')[0] == 'написано'
    assert ab.display('desid.')[0] == 'desid.'
    assert ab.display('dat.')[0] == 'dat.'
