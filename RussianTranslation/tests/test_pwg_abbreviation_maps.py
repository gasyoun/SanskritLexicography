"""Pins the PWG abbreviation readings corrected on 28-12-2026 (FINDINGS §660).

`so v. a.` is "so viel als" («то же, что»), `med.` is the middle voice, and the
translation-memory map takes its wording from the ratified glossary.
"""
import os
import sys

import pytest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, os.path.join(SRC, 'pilot'))

import build_article_site as site  # noqa: E402
import export_mdf_pwg_ru as mdf  # noqa: E402
import pwg_ab  # noqa: E402
import pwg_ab_ru  # noqa: E402
import pwg_tm_generate as generate  # noqa: E402

RENDERERS = {
    'site-md': lambda text: site._render(text, 'md', 'ru'),
    'mdf': lambda text: mdf.clean_prose(text, 'ru'),
}


@pytest.mark.parametrize('render', RENDERERS.values(), ids=RENDERERS.keys())
@pytest.mark.parametrize('stored, printed', [
    ('{%сок,%} так <ab>v. a.</ab> {%сила%}', 'сок, то же, что сила'),
    ('эвфемистически so <ab>v. a.</ab> {%умерщвлять%}',
     'эвфемистически то же, что умерщвлять'),
    ('Так <ab>v. a.</ab> {%сила%}', 'то же, что сила'),
    ('<ab>v. a.</ab> {%сила%}', 'то же, что сила'),
    # "так" is dropped only as a whole word directly before this abbreviation
    ('так <ab>caus.</ab>', 'так caus.'),
    ('пустяк <ab>v. a.</ab> {%сила%}', 'пустяк то же, что сила'),
])
def test_so_v_a_prints_as_one_phrase(render, stored, printed):
    assert render(stored) == printed


def test_source_columns_keep_so_v_a():
    text = '{%Saft%} so <ab>v. a.</ab> {%Kraft%}'
    assert site._render(text, 'md', 'de') == 'Saft so v. a. Kraft'
    assert mdf.clean_prose(text, 'en') == 'Saft so v. a. Kraft'


def test_med_is_the_middle_voice_and_medic_is_medicine():
    assert pwg_ab_ru.bucket('med.') == 'B'
    assert pwg_ab_ru.display('med.')[0] == 'med.'
    assert pwg_ab_ru.display('medic.')[0] == 'мед.'


def test_no_token_sits_in_two_buckets():
    assert not set(pwg_ab_ru.RU_MAP) & pwg_ab_ru.BUCKET_B
    assert not set(pwg_ab_ru.RU_MAP) & set(pwg_ab_ru.RESIDUE)


def test_formula_map_follows_the_ratified_glossary():
    shared = {k: v for k, v in pwg_ab_ru.RU_MAP.items()
              if k.lower() in generate.FORMULA_RU}
    assert len(shared) > 20
    assert {k: generate.FORMULA_RU[k.lower()] for k in shared} == shared
    assert generate.FORMULA_RU['u.'] == 'под'
    assert generate.FORMULA_RU['z.'] == 'стк.'


def test_tooltip_corrects_the_two_wrong_expansions(tmp_path, monkeypatch):
    table = tmp_path / 'pwgab_input.txt'
    table.write_text(
        'v. a.\t<id>v. a.</id> <disp>vor allem - above all</disp>\n'
        'med.\t<id>med.</id> <disp>Medizin - medicine</disp>\n'
        'Bed.\t<id>Bed.</id> <disp>Bedeutung - meaning</disp>\n', encoding='utf-8')
    monkeypatch.setattr(pwg_ab, 'AB', str(table))
    monkeypatch.setattr(pwg_ab, 'require_sibling', lambda *_: True)
    monkeypatch.setattr(pwg_ab, '_AB', None)
    assert pwg_ab.resolve('v. a.')['de'] == '(so) viel als'
    assert pwg_ab.resolve('med.')['en'] == 'middle voice'
    assert pwg_ab.resolve('Bed.')['de'] == 'Bedeutung'
