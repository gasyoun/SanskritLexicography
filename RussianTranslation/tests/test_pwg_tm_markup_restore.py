"""pwg_tm_markup_restore: every rule restores markup and nothing else."""
import hashlib
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'src'))

import pwg_tm_markup_restore as R  # noqa: E402

CASES = {
    'div_prefix': (
        '<div n="1">— 2〉 {%wegtreiben, verjagen%}.',
        '2) {%отгонять, прогонять%}.',
        '<div n="1">— 2〉 {%отгонять, прогонять%}.',
        ['div_prefix', 'enum_bracket']),
    'div_prefix before a protected span': (
        '<div n="p">— Mit {#apa#} <div n="1">— 1〉 {%wegtreiben%}.',
        '— С {#apa#} — 1〉 {%отгонять%}.',
        '<div n="p">— С {#apa#} <div n="1">— 1〉 {%отгонять%}.',
        ['div_prefix', 'div_prefix']),
    'div_prefix the Russian opened with its own dash': (
        '<div n="2">— b) mit {#act#}',
        '— b) с {#act#}',
        '<div n="2">— b) с {#act#}',
        ['div_prefix']),
    'div_prefix before a span, Russian run empty': (
        '<div n="m">— <ab>Caus.</ab> {#x#}',
        '<ab>Caus.</ab> {#x#}',
        '<div n="m">— <ab>Caus.</ab> {#x#}',
        ['div_prefix']),
    'tag_pair': (
        '<hom>4.</hom> {#a#}',
        '4. {#a#}',
        '<hom>4.</hom> {#a#}',
        ['tag_pair']),
    'dash': (
        '— 3〉 {%gedenken%}.',
        '3〉 {%вспоминать%}.',
        '— 3〉 {%вспоминать%}.',
        ['dash']),
    'enum_bracket': (
        '<div n="1">— 6〉 {#vyuzwa#}',
        '6) {#vyuzwa#}',
        '<div n="1">— 6〉 {#vyuzwa#}',
        ['div_prefix', 'enum_bracket']),
    'enum_label': (
        '<div n="2">— f) mit {#infin#}',
        '<div n="2">— е) с {#infin#}',
        '<div n="2">— f) с {#infin#}',
        ['enum_label']),
    'gloss_marker': (
        '<div n="1">— c) {%dem man obliegt%} : {#x#}',
        '<div n="1">— c) то, чем занимаются: {#x#}',
        '<div n="1">— c) {%то, чем занимаются%}: {#x#}',
        ['gloss_marker']),
    'gloss_marker replaces the quotes the Russian used': (
        '<div n="1">— c) {%dem man obliegt%} : {#x#}',
        '<div n="1">— c) «то, чем занимаются»: {#x#}',
        '<div n="1">— c) {%то, чем занимаются%}: {#x#}',
        ['gloss_marker', 'quotes_replaced']),
    'gloss_marker through a connective': (
        '<div n="1">— 4〉 {%herbeiziehen,%} so <ab>v. a.</ab> {#x#}',
        '<div n="1">— 4〉 привлекать, так <ab>v. a.</ab> {#x#}',
        '<div n="1">— 4〉 {%привлекать,%} так <ab>v. a.</ab> {#x#}',
        ['gloss_marker']),
    'gloss_marker with a lost sense number': (
        '<div n="1">— 3〉 {%seine Zustimmung geben%}.',
        'давать свое согласие.',
        '<div n="1">— давать свое согласие.',
        ['div_prefix']),
    'gloss_marker: punctuation the Russian left out is not put back': (
        '1〉 {%antworten%}. (<ab>acc.</ab>',
        '1〉 отвечать кому-либо (<ab>acc.</ab>',
        '1〉 {%отвечать кому-либо%} (<ab>acc.</ab>',
        ['gloss_marker']),
    'gloss_marker: a comma after a citation stays outside': (
        '{%wissen%} (<ab>acc.</ab>) {%mittheilen%}: {#x#}',
        'знать (<ab>acc.</ab>), сообщать: {#x#}',
        '{%знать%} (<ab>acc.</ab>), {%сообщать%}: {#x#}',
        ['gloss_marker', 'gloss_marker']),
}

REFUSALS = {
    'a citation the Russian dropped': (
        '<ls n="ṚV.">10,119,10.</ls> {%treffen%}: {#x#}', '{%поражать%}: {#x#}', 'anchors_differ'),
    'a gloss the Russian dropped': (
        '3〉 {%umkommen lassen%} <ls>ĀPAST. 2,28,5</ls>', '3〉 <ls>ĀPAST. 2,28,5</ls>', 'gloss_dropped'),
    'two glosses the Russian merged': (
        '{%in Jmd%} oder {%erkennen%}.', 'узнавать в ком-л. или что-л.', 'multi_gloss'),
    'German words before the gloss': (
        'unter den Wörten für {%nahe%} aufgezählt.', 'причисляется к словам «близко».', 'gloss_edges'),
    'quotes of the Russian around more than the gloss': (
        '2) {%weggehen%}: {#x#}', '2) «уходить» (a note): {#x#}', 'gloss_edges'),
    'words left in Latin script': (
        '2) {%weggehen%}: {#x#}', '2) to go away and vanish: {#x#}', 'gloss_edges'),
    'a broken marker in the German': (
        'Opfer vorangehend%}: {#x#}', 'предшествующий: {#x#}', 'broken_marker'),
    'an unresolved placeholder': (
        '<div n="1">— {T4} {#x#}', '<div n="1">— {T4} {#x#}', 'unresolved_token'),
}


@pytest.mark.parametrize('name', sorted(CASES))
def test_rule(name):
    de, ru, want, classes = CASES[name]
    after, got, _manual = R.propose(de, ru)
    assert after == want, (name, after)
    assert got == classes, (name, got)
    assert R.only_markup_changed(ru, after) is None, name
    assert R.propose(de, after)[:2] == (None, []), 'a second pass must find nothing'


@pytest.mark.parametrize('name', sorted(REFUSALS))
def test_left_alone(name):
    de, ru, reason = REFUSALS[name]
    after, classes, manual = R.propose(de, ru)
    assert after is None and classes == [], (name, after, classes)
    assert reason in manual, (name, manual)


def test_markup_already_right_is_untouched():
    de = '<div n="1">— 2) {%nahe stehend%}; <lex>m.</lex> ({#Api#}) <ls>M. 2</ls>.'
    ru = '<div n="1">— 2) {%близкий%}; <lex>m.</lex> ({#Api#}) <ls>M. 2</ls>.'
    assert R.propose(de, ru) == (None, [], [])


def test_markup_the_russian_added_is_left():
    after, classes, manual = R.propose('2) gloss. <ls>M. 2</ls>', '2) {%перевод%}. <ls>M. 2</ls>')
    assert after is None and classes == [] and manual == ['markup_other']


def test_labels():
    assert R.label_same('3', '3') and R.label_same('a', 'а') and R.label_same('c', 'с')
    assert R.label_same('c', 'в') and R.label_same('b', 'б') and not R.label_same('a', 'б')
    assert not R.label_same('3', '4') and not R.label_same('a', 'b')


def test_guard_admits_markup_only():
    assert R.only_markup_changed('а) x', 'a) x') is None
    assert R.only_markup_changed('2) x', '<div n="1">— 2) x') is None
    assert R.only_markup_changed('а) x', 'б) x') is not None
    assert R.only_markup_changed('2) x y', '<div n="1">— 2) x z') is not None
    assert R.only_markup_changed('x', 'x y') is not None


def test_a_persons_row_is_never_proposed_for_writing():
    assert R.protected({'review_status': 'approved'}) == 'human_reviewed'
    assert R.protected({'review_status': 'ai_translated', 'human_review': True}) == 'human_reviewed'
    assert R.protected({'review_status': 'ai_translated'}) is None


def store(tmp_path, rows):
    path = tmp_path / 'store.jsonl'
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return str(path)


ROWS = [
    {'subcard': 'a~~h0_1', 'sense_tag': '1', 'h': 'a', 'de': CASES['div_prefix'][0],
     'ru': CASES['div_prefix'][1], 'review_status': 'ai_translated'},
    {'subcard': 'a~~h0_1', 'sense_tag': '2', 'h': 'a', 'de': '<div n="1">— 1) {%x%}',
     'ru': '<div n="1">— 1) {%х%}', 'review_status': 'approved'},
    {'subcard': 'b~~h0_1', 'sense_tag': '1', 'h': 'b', 'de': '<ls>M. 2</ls> {%y%}',
     'ru': '<ls>M. 2</ls> {#wrong#}', 'review_status': 'ai_translated'},
]


def test_ledger_round_trip(tmp_path):
    path = store(tmp_path, ROWS)
    before = [line for line in open(path, 'rb').read().split(b'\n')]
    head = R.build_ledger(path, str(tmp_path / 'ledger'))
    assert head['rows'] == 1 and head['classes'] == {'div_prefix': 1, 'enum_bracket': 1}
    assert R.apply(path, str(tmp_path / 'ledger'))['rows'] == 1
    assert R.check(path, str(tmp_path / 'ledger')) == []
    after = [line for line in open(path, 'rb').read().split(b'\n')]
    changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
    assert changed == [0], 'only the first line may differ'
    row = json.loads(after[0])
    assert row['ru'] == CASES['div_prefix'][2] and row['review_status'] == 'ai_translated'
    assert hashlib.sha256(open(path, 'rb').read()).hexdigest() == head['store_after_sha256']
    with pytest.raises(R.RestoreRefusal):
        R.apply(path, str(tmp_path / 'ledger'))


def test_apply_refuses_a_changed_row(tmp_path):
    path = store(tmp_path, ROWS)
    R.build_ledger(path, str(tmp_path / 'ledger'))
    with open(path, encoding='utf-8') as f:
        lines = f.readlines()
    row = json.loads(lines[0])
    row['ru'] = 'другой текст'
    lines[0] = json.dumps(row, ensure_ascii=False) + '\n'
    head = json.load(open(tmp_path / 'ledger' / 'ledger.json', encoding='utf-8'))
    head['store_before_sha256'] = hashlib.sha256(''.join(lines).encode('utf-8')).hexdigest()
    json.dump(head, open(tmp_path / 'ledger' / 'ledger.json', 'w', encoding='utf-8'))
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.writelines(lines)
    with pytest.raises(R.RestoreRefusal):
        R.apply(path, str(tmp_path / 'ledger'))


def test_build_refuses_a_proposal_that_edits_words(tmp_path, monkeypatch):
    path = store(tmp_path, ROWS[:1])
    monkeypatch.setattr(R, 'propose', lambda de, ru: (ru + ' лишнее', ['gloss_marker'], []))
    with pytest.raises(R.RestoreRefusal):
        R.build_ledger(path, str(tmp_path / 'ledger'))
