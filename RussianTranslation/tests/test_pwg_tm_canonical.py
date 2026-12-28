"""Schema and Track A CLI tests for the PWG TM canonical v1 layer (H2683)."""
import json
import os
import re
import sys

import pytest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = os.path.join(ROOT, 'src')
sys.path.insert(0, SRC)

import pwg_tm_canonical as C
import pwg_tm_fragmentize as F
import pwg_tm_migrate_v1 as M
import pwg_tm_priority as P

FIX = os.path.join(ROOT, 'schemas', 'fixtures',
                   'pwg_tm_canonical.publication.fixture.jsonl')


def _pubs():
    return C.read_jsonl(FIX)


def test_schema_file_declares_six_classes():
    schema = C.load_schema()
    classes = schema['$defs']['fragment_class']['enum']
    assert classes == list(C.FRAGMENT_CLASSES)
    assert len(classes) == 6


def test_migrate_fixture_is_lossless_and_stable():
    pubs = _pubs()
    wrapped = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z') for p in pubs]
    receipt = C.reconcile(pubs, wrapped)
    assert receipt['ok']
    assert receipt['in_count'] == receipt['out_count'] == 2
    assert receipt['lost_field_records'] == 0
    assert wrapped[0]['source_publication'] == pubs[0]
    again = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z') for p in pubs]
    assert [r['record_id'] for r in again] == [r['record_id'] for r in wrapped]
    assert wrapped[0]['record_id'].startswith('pwg.tm.v1:')
    assert wrapped[0]['tm_record_id'] == pubs[0]['tm_record_id']


def test_single_sense_is_mapped_multi_is_unresolved():
    pubs = _pubs()
    card, frag = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z') for p in pubs]
    assert card['sense_alignment'] == 'mapped'
    assert frag['sense_alignment'] == 'unresolved'
    assert 'unresolved' in frag['sense_id']


def test_jsonschema_accepts_migrated_and_fragment_rows():
    jsonschema = pytest.importorskip('jsonschema')
    pubs = _pubs()
    parents = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z') for p in pubs]
    frags = F.fragmentize_rows(parents)
    schema = C.load_schema()
    for row in parents + frags:
        jsonschema.validate(row, schema)
        ok, why = C.validate_canonical(row)
        assert ok, why


def test_fragmentize_emits_all_six_classes():
    pubs = _pubs()
    parents = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z') for p in pubs]
    frags = F.fragmentize_rows(parents)
    report = F.inventory(frags, parents)
    assert report['ok']
    assert report['orphan_count'] == 0
    assert report['duplicate_fragment_ids'] == 0
    for klass in C.FRAGMENT_CLASSES:
        assert report['by_class'][klass] >= 1, klass
    parents_ids = {p['record_id'] for p in parents}
    assert all(f['parent_record_id'] in parents_ids for f in frags)


def test_fragment_ids_are_deterministic():
    pubs = _pubs()
    parents = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z') for p in pubs]
    a = [f['fragment_id'] for f in F.fragmentize_rows(parents)]
    b = [f['fragment_id'] for f in F.fragmentize_rows(parents)]
    assert a == b


def test_migrate_verify_fixture_path():
    ok, msg = M.verify_fixture()
    assert ok, msg


def test_is_interrupted_gloss_rejoined_before_fragmenting():
    """H3753 (GAPS §18) RED-pin: viSveSa 2 — `{%die%} <is>Viśve
    Devaḥ</is> {%zur Gottheit habend%}` is ONE gloss. Before the fix
    GLOSS_RE matched the two halves independently, emitting a bare German
    article `{%die%}` as a standalone, untranslatable definition_gloss
    fragment. The rejoin must merge them into a single fragment that still
    carries the <is> span, and must never emit `{%die%}` alone."""
    german = '{%die%} <is>Viśve Devaḥ</is> {%zur Gottheit habend%}'
    russian = '{%%}' + german[len('{%die%} '):]  # untranslated placeholder, same shape
    rows = F.extract_from_sense(
        {'record_id': 'r1', 'entry_id': 'pwg.entry:viSveSa', 'lang': 'ru'},
        '2', german, russian, '', 1, mapped=True)
    glosses = [r for r in rows if r['fragment_class'] == 'definition_gloss']
    assert len(glosses) == 1, glosses
    assert glosses[0]['source_string'] == (
        '{%die <is>Viśve Devaḥ</is> zur Gottheit habend%}')
    assert glosses[0]['source_string'] != '{%die%}'
    assert not any(g['source_string'].strip() == '{%die%}' for g in glosses)


def test_rejoin_is_interrupted_glosses_chain_and_noop():
    assert F._rejoin_is_interrupted_glosses('') == ''
    plain = '{%no interruption here%}'
    assert F._rejoin_is_interrupted_glosses(plain) == plain
    chain = '{%a%} <is>x</is> {%b%} <is>y</is> {%c%}'
    assert F._rejoin_is_interrupted_glosses(chain) == '{%a <is>x</is> b <is>y</is> c%}'


def test_priority_limit_is_unique_and_reproducible():
    if not os.path.exists(P.HEADWORD_INDEX) or not os.path.exists(P.FREQ_ORDER):
        pytest.skip('frequency/index assets absent')
    chosen, excluded, manifest = P.build(25, out_dir=None)
    keys = [r['k1'] for r in chosen]
    assert len(keys) == 25
    assert len(set(keys)) == 25
    assert [r['rank'] for r in chosen] == list(range(1, 26))
    again, _ex, man2 = P.build(25, out_dir=None)
    assert [r['k1'] for r in again] == keys
    assert man2['manifest_sha256'] == manifest['manifest_sha256']
    assert excluded
    assert manifest['universe_index_rows'] == P.EXPECTED_INDEX_ROWS


# --- #1987: the publication gate sees placeholders at any depth ---------------
def _with_nested_placeholder(row):
    bad = json.loads(json.dumps(row))
    bad['source_publication']['payload'] = {'senses': [{'notes': ['ok', 'см. {T3}']}]}
    return bad


def test_nested_placeholder_turns_reconciliation_red_unless_fenced():
    pubs = _pubs()
    pubs[0]['payload'] = {'senses': [{'notes': ['ok', 'см. {T3}']}]}
    wrapped = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z') for p in pubs]
    bad_id = pubs[0]['tm_record_id']

    red = C.reconcile(pubs, wrapped, fenced_ids=())
    assert red['lost_field_records'] == 0, 'the wrap itself is lossless'
    assert not red['ok']
    assert red['unfenced_token_ids'] == [bad_id]
    assert red['publishable_count'] == 1

    fenced = C.reconcile(pubs, wrapped, fenced_ids=[bad_id])
    assert fenced['ok']
    assert fenced['unresolved_token_rows'] == 1
    assert fenced['publishable_count'] == 1


def test_committed_store_has_every_placeholder_restored():
    import pwg_tm_restore_placeholders as RP
    receipt = C.load_json(os.path.join(C.DEFAULT_OUT_DIR, 'reconciliation.v1.json'))
    assert receipt['ok'] and receipt['unresolved_token_rows'] == 0
    assert receipt['out_count'] == C.EXPECTED_PUBLICATION_COUNT and receipt['rights_blocked_rows'] == 0
    assert receipt['publishable_count'] == C.EXPECTED_PUBLICATION_COUNT
    ledger = RP.read_ledger(RP.LEDGER)
    fence = C.load_json(os.path.join(C.ROOT, 'docs', 'evidence', 'H3714_validation_fence.json'))
    assert {e['tm_record_id'] for e in ledger['entries']} == set(fence['fence']['identities'])
    for entry in ledger['entries']:
        assert RP._template(entry['before']).fullmatch(entry['after']), entry['path']
    # The ledger's paths belong to the 23-12-2026 file; the pack is now rebuilt from the store.
    assert not [r['tm_record_id'] for r in C.read_jsonl(C.DEFAULT_PUBLICATION)
                if C.unresolved_tokens(r)]


def test_committed_pack_is_the_one_rebuilt_from_the_store():
    import pwg_tm_republish as P
    ledger = C.load_json(P.DEFAULT_LEDGER)
    assert C.sha256_file(C.DEFAULT_PUBLICATION) == ledger['artifact_sha256']
    ids = {r['tm_record_id'] for r in C.read_jsonl(C.DEFAULT_PUBLICATION)}
    assert len(ids) == ledger['record_count'] == C.EXPECTED_PUBLICATION_COUNT
    left_out = {i for rows in ledger['excluded'].values() for i in rows}
    assert left_out and not left_out & ids


def _store_row(sub, sha, de, ru, tag='1'):
    return {'subcard': sub, 'de': de, 'ru': ru, 'sense_tag': tag, 'h': '', 'iast': sub,
            'provenance': {'input_raw_sha256': sha, 'model': 'm'}}


def test_republish_takes_store_text_and_leaves_out_what_it_may_not_publish(tmp_path):
    import pwg_tm_republish as P
    store, deny = str(tmp_path / 'store.jsonl'), str(tmp_path / 'deny.jsonl')
    C.write_jsonl(store, [
        _store_row('good', 'a' * 64, '{%Haus%}', '{%дом%}'),
        _store_row('mixed', 'b' * 64, '{%Baum%}', '{%дерево%}'),
        _store_row('mixed', 'b' * 64, '{%Halle%}', '{%зал%}', tag='NWS 1'),
        _store_row('x~~h0_zz_nws00', 'c' * 64, '{%Halle%}', '{%зал%}'),
        _store_row('blocked', 'd' * 64, '{%Weg%}', '{%путь%}'),
        _store_row('two', 'e' * 64, '{%gut%}', '{%хороший%}'),
        _store_row('two', 'e' * 64, '{%gut%}', '{%добрый%}', tag='2'),
    ])
    C.write_jsonl(deny, [{'schema': 'pwg.translation_memory.denylist.v1', 'kind': 'card',
                          'address': 'ru:' + 'd' * 64, 'lang': 'ru', 'reason': 'requeue_defect'}])

    def fragment(name, sub, de, ru):
        return {'tm_record_id': 'exact-fragment:ru:' + name, 'record_type': 'exact_fragment',
                'evidence': [{'src_key': sub}], 'payload': {'senses': [
                    {'tag': '1', 'german': de, 'russian': ru}]}}
    records, ledger = P.republish(store, deny, [
        fragment('stale', 'good', '{%Haus%}', 'дом'),
        fragment('gone', 'good', '{%Hof%}', 'двор'),
        fragment('unsure', 'two', '{%gut%}', 'благой')])
    assert [r['tm_record_id'] for r in records] == [
        'exact-card:ru:' + s * 64 for s in 'ae'] + ['exact-fragment:ru:stale']
    assert records[-1]['payload']['senses'][0]['russian'] == '{%дом%}'
    assert ledger['excluded_counts'] == {
        'denylisted': 1, 'no_licence_stated': 2,
        'fragment_german_line_not_in_store': 1, 'fragment_store_russian_ambiguous': 1}


def test_rights_follow_the_source_dictionary():
    expected = {
        'vraj~~h0_12_up_a': ('pwg', 'CC-BY-NC-SA-3.0'),
        'jan~~h0_zz_pw00': ('pw', 'CC-BY-NC-SA-3.0'),
        'vas~~h0_zz_pwkvn': ('pwkvn', 'CC-BY-4.0'),
        'x~~h0_zz_sch00': ('sch', 'CC-BY-NC-SA-3.0'),
    }
    for key, (layer, licence) in expected.items():
        rights = C.rights_for(key)
        assert (rights['source_layer'], rights['source_license']) == (layer, licence)
        assert rights['license'] == 'CC-BY-NC-SA-3.0' and rights['block_class'] is None
    halle = C.rights_for('vraj~~h0_zz_nws00')
    assert halle['block_class'] and halle['license'] is None
    assert not C.is_publishable({'rights': halle})


def test_committed_store_rights_match_the_generator():
    rows = C.read_jsonl(os.path.join(C.DEFAULT_OUT_DIR, 'canonical.v1.jsonl'))
    assert all(r['rights'] == C.rights_for(r['source_locator']['src_key']) for r in rows)
    assert sum(C.rights_blocked(r) for r in rows) == 0


def test_withheld_halle_rows_are_in_no_public_file():
    ledger = C.load_json(C.WITHHELD_PATH)
    ids = C.withheld_ids()
    assert len(ids) == 78 and len(set(ids)) == 78
    release = os.path.join(C.ROOT, 'release')
    for rel in ('translation_memory/translation_memory.ru.publication.jsonl',
                'pwg_tm_canonical/canonical.v1.jsonl', 'corpus_tm/public_full.jsonl',
                'corpus_tm/public_full.tmx', 'sa_ru_terminology/sa_ru_terminology.ru.jsonl',
                'fixture/pwg_ru_lod.ttl'):
        with open(os.path.join(release, rel), encoding='utf-8') as fh:
            text = fh.read()
        assert not [i for i in ids if i in text], rel
        assert 'zz_nws' not in text and 'zz_x5f_nws' not in text, rel
        assert not re.search(r'"(tag|sense_tag)": "NWS\b', text), rel
    assert all('de' not in r and 'ru' not in r for r in ledger['rows']), 'ids only, no text'


def test_a_halle_row_is_recognised_as_withheld():
    # The builders' own selftests check that each of them drops or refuses such a row.
    pub = json.loads(json.dumps(_pubs()[0]))
    key = C.src_key_of(pub)
    assert not C.is_withheld(pub)
    halle = json.loads(json.dumps(pub).replace(key, 'vraj~~h0_zz_nws00'))
    assert C.src_key_of(halle) == 'vraj~~h0_zz_nws00' and C.is_withheld(halle)


def test_release_leaves_out_halle_rows_and_names_one_licence(tmp_path):
    import pwg_tm_release as R
    good, halle = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z')
                   for p in _pubs()]
    halle['rights'] = C.rights_for('vraj~~h0_zz_nws00')
    src = str(tmp_path / 'canonical.v1.jsonl')
    C.write_jsonl(src, [good, halle])
    out = tmp_path / 'release'
    manifest, report = R.build(str(out), src)
    assert report['ok'] and manifest['record_count'] == 1
    assert manifest['excluded_rights'] == [halle['tm_record_id']]
    assert manifest['excluded_unresolved_tokens'] == []
    for name in ('pwg_tm.de-ru.tmx', 'pwg_tm.tei.lex0.xml', 'pwg_tm.ontolex.ttl'):
        text = (out / name).read_text(encoding='utf-8')
        assert halle['record_id'] not in text, name
        assert C.LICENSE_URL in text and 'licenses/by/4.0' not in text, name


def test_restore_refuses_a_row_the_ledger_does_not_cover():
    import pwg_tm_restore_placeholders as RP
    pub = _pubs()[0]
    pub['payload'] = {'senses': [{'german': 'mit <ab>Acc.</ab>', 'government': 'с {T1}'}]}
    with pytest.raises(RP.RestoreRefusal):
        RP.restore_rows([pub], {'entries': []})
    entry = {'tm_record_id': pub['tm_record_id'], 'path': 'senses[0].government',
             'before': 'с {T1}', 'after': 'с <ab>Acc.</ab>'}
    fixed = RP.restore_rows([pub], {'entries': [entry]})[0]
    assert fixed['payload']['senses'][0]['government'] == 'с <ab>Acc.</ab>'
    assert pub['payload']['senses'][0]['government'] == 'с {T1}', 'input is not mutated'


def test_layout_tag_is_not_a_homonym_label():
    card = {'payload': {'card': {'records': [{'h': '<div n="p">', 'senses': []}]}}}
    assert C.homonym_of(card) is None
    card['payload']['card']['records'][0]['h'] = '1. {#gam#}'
    assert C.homonym_of(card) == '1. {#gam#}'


def test_exports_and_release_drop_unpublishable_rows(tmp_path):
    import pwg_tm_export_core as X
    import pwg_tm_release as R
    good, other = [C.migrate_publication(p, generated_at='1970-01-01T00:00:00Z')
                   for p in _pubs()]
    bad = _with_nested_placeholder(other)
    src = str(tmp_path / 'canonical.v1.jsonl')
    C.write_jsonl(src, [good, bad])
    assert [r['record_id'] for r in X.load_canonical(src)] == [good['record_id']]

    out = tmp_path / 'release'
    manifest, report = R.build(str(out), src)
    assert report['ok'] and manifest['record_count'] == 1
    assert manifest['excluded_unresolved_tokens'] == [bad['tm_record_id']]
    assert manifest['release_id'] not in manifest['supersedes']
    for name in ('canonical.v1.jsonl', 'pwg_tm.de-ru.tmx',
                 'pwg_tm.tei.lex0.xml', 'pwg_tm.ontolex.ttl'):
        text = (out / name).read_text(encoding='utf-8')
        assert '{T3}' not in text and bad['record_id'] not in text, name
