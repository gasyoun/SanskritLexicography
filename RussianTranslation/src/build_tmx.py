#!/usr/bin/env python
r"""H215 Slice 1 — TMX 1.4b exporter over the corpus Sa->Ru translation memory.

Turns the word-aligned corpus lexicon (`corpus_lexicon.jsonl`, DeepSeek L1 units:
one SLP1 Sanskrit key <-> one Russian rendering, stratified by work/genre/period)
into a TMX 1.4b interchange/publication artifact -- the cheapest publication-grade
representation of the TM. One <tu> per L1 unit for now; the segment-level L0 layer
(verse <-> verse) arrives with H215 Slice 3, and the real A/B/C composite grade with
Slice 2 (this exporter stamps grade=C on every unit until then, per the handoff).

  python build_tmx.py build                 corpus_lexicon.jsonl -> release TMX
  python build_tmx.py build --sample 500    first 500 L1 units (reviewable slice)
  python build_tmx.py build --grades PATH   stamp real A/B/C from a tm_grade.py sidecar
  python build_tmx.py build --in PATH --out PATH
  python build_tmx.py validate <file.tmx>   round-trip parse + structural checks
  python build_tmx.py selftest              fixture -> export -> re-parse, assert

RIGHTS: the corpus mixes public-domain and in-copyright named modern Russian
translations, so the emitted TMX is gitignored (release/corpus_tm/) exactly like
`corpus_lexicon.jsonl` itself. Only this generator + its README are committed. No
public release before per-translator clearance (H215 Slice 5, /publish-safety-check).

Model provenance: deterministic exporter, no LLM call. The upstream alignments in
corpus_lexicon.jsonl were produced by DeepSeek (build_corpus_lexicon.py).
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
DEFAULT_IN = os.path.join(HERE, 'corpus_lexicon.jsonl')
DEFAULT_OUT = os.path.join(ROOT, 'release', 'corpus_tm', 'corpus_tm.sa-ru.tmx')
STRATA_PATH = os.path.join(HERE, 'corpus_strata.json')

VERSION = '0.1.0'
SRCLANG = 'sa-slp1'
TGTLANG = 'ru'
# Slice 1 stamps every unit C ("usage/citation only") until the composite grader
# (Slice 2, src/tm_grade.py) assigns real A/B/C. Do NOT hand-promote here.
DEFAULT_GRADE = 'C'
# corpus_lexicon.jsonl is entirely written scholarly translations; oral units
# (modality=oral) enter via Slice 4 with their own lowered base grade.
DEFAULT_MODALITY = 'written'

CYR = re.compile('[Ѐ-ӿԀ-ԯⷠ-ⷿꙀ-ꚟ]')


def has_cyr(s):
    return bool(s) and bool(CYR.search(s))


# H215 Slice 4 -- the "lowered base grade" for oral units, in ONE place so build_tmx
# (L0) and tm_grade (L1) apply the identical rule. Live interpretation is noisier
# (translationese, paraphrase, hesitation), so an oral unit does not reach A on its
# solo automatic signals. Two lifts exist (H2193, implementing MG's 19-07-2026 ruling
# that resolved the ORAL_INGEST.md "Open policy conflict"): human adjudication, or
# written_agree -- >=1 DISTINCT written work giving the same normalized rendering
# (computed by tm_grade.consensus_signal). Oral-alone -- even oral-only consensus --
# still caps at B; B and C pass through unchanged; written units are untouched.
def oral_cap(grade, modality, adjudicated=False, written_agree=False):
    if modality == 'oral' and grade == 'A' and not (adjudicated or written_agree):
        return 'B'
    return grade


def q(s):
    """Escape text for an XML element body."""
    return escape('' if s is None else str(s))


def tuid(rec):
    """Stable, content-derived tuid -- deterministic (no clock/random), so the
    same lexicon always yields byte-identical TMX (reproducible release)."""
    basis = '\x1f'.join(str(rec.get(k, '')) for k in
                        ('work', 'group', 'passage', 'slp1', 'ru', 'kind'))
    return 'cl-' + hashlib.sha256(basis.encode('utf-8')).hexdigest()[:16]


def _prop(kind, val):
    if val is None or val == '':
        return ''
    return '  <prop type=%s>%s</prop>\n' % (quoteattr(str(kind)), q(val))


def tu_xml(rec, grade=DEFAULT_GRADE, modality=DEFAULT_MODALITY):
    """One TMX <tu> for one L1 unit. Source seg = the SLP1 key (matches
    srclang="sa-slp1"); the printed surface Sanskrit is kept as a <prop>."""
    slp1 = (rec.get('slp1') or '').strip()
    ru = (rec.get('ru') or '').strip()
    parts = ['<tu tuid=%s>\n' % quoteattr(tuid(rec))]
    parts.append(_prop('layer', 'L1'))
    parts.append(_prop('grade', grade))
    parts.append(_prop('modality', modality))
    parts.append(_prop('kind', rec.get('kind')))
    parts.append(_prop('surface', rec.get('sa')))
    parts.append(_prop('work', rec.get('work')))
    parts.append(_prop('passage', rec.get('passage')))
    parts.append(_prop('group', rec.get('group')))
    parts.append(_prop('genre', rec.get('genre')))
    parts.append(_prop('period', rec.get('period')))
    parts.append(_prop('date', rec.get('date')))
    parts.append('  <tuv xml:lang="%s"><seg>%s</seg></tuv>\n' % (SRCLANG, q(slp1)))
    parts.append('  <tuv xml:lang="%s"><seg>%s</seg></tuv>\n' % (TGTLANG, q(ru)))
    parts.append(' </tu>\n')
    return ''.join(parts)


# Slice 3: L0 verse-segment <tu>s (segtype="block") from build_l0.py's corpus_l0.jsonl.
# Source seg = the cleaned SLP1 verse (matches srclang="sa-slp1"); IAST surface kept
# as a <prop>. grade defaults to C (per-verse grade aggregation from child L1 grades
# is a documented follow-up, not this slice).
L0_GRADE = 'C'


def l0_tu_xml(rec, grade=L0_GRADE):
    slp1 = (rec.get('slp1') or '').strip()
    sa = (rec.get('sa') or '').strip()
    ru = (rec.get('ru') or '').strip()
    src = slp1 or sa
    # H215 Slice 4: modality/time anchors flow from the L0 record (build_l0.py) when
    # the source was oral; written L0 records omit them -> DEFAULT_MODALITY, no anchors.
    modality = rec.get('modality') or DEFAULT_MODALITY
    grade = oral_cap(grade, modality, adjudicated=bool(rec.get('adjudicated')),
                     written_agree=bool(rec.get('written_agree')))
    parts = ['<tu tuid=%s segtype="block">\n' % quoteattr(rec.get('l0id') or tuid(rec))]
    parts.append(_prop('layer', 'L0'))
    parts.append(_prop('grade', grade))
    parts.append(_prop('modality', modality))
    parts.append(_prop('kind', rec.get('kind')))
    parts.append(_prop('surface', sa))
    parts.append(_prop('work', rec.get('work')))
    parts.append(_prop('passage', rec.get('passage')))
    parts.append(_prop('group', rec.get('group')))
    parts.append(_prop('genre', rec.get('genre')))
    parts.append(_prop('period', rec.get('period')))
    parts.append(_prop('date', rec.get('date')))
    # oral-only provenance props (absent -> no prop line, so written TMX is unchanged)
    align = rec.get('align')
    if (modality == 'oral' and rec.get('kind') == 'translation'
            and type(align) is str
            and align in ('placeholder-versekey', 'placeholder-index')):
        parts.append(_prop('align', align))
    parts.append(_prop('t_start', rec.get('t_start')))
    parts.append(_prop('t_end', rec.get('t_end')))
    parts.append(_prop('source_media', rec.get('source_media')))
    parts.append(_prop('asr_conf', rec.get('asr_conf')))
    parts.append('  <tuv xml:lang="%s"><seg>%s</seg></tuv>\n' % (SRCLANG, q(src)))
    parts.append('  <tuv xml:lang="%s"><seg>%s</seg></tuv>\n' % (TGTLANG, q(ru)))
    parts.append(' </tu>\n')
    return ''.join(parts)


def iter_l0(path):
    """Yield L0 verse units, applying the same never-invent guards: a Sanskrit
    source present and a Cyrillic Russian target."""
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            src = (r.get('slp1') or r.get('sa') or '').strip()
            ru = (r.get('ru') or '').strip()
            if not src or not has_cyr(ru):
                continue
            yield r


def iter_units(path):
    """Yield well-formed L1 records, skipping any that fail the never-invent
    guards (non-Cyrillic ru, empty key, ru==sa) -- the same invariants _audit.py
    enforces, applied again at export so a contaminated row can never reach a
    published TMX (FAILURE_GALLERY F1, the 166k-hallucination lesson)."""
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            slp1 = (r.get('slp1') or '').strip()
            ru = (r.get('ru') or '').strip()
            sa = (r.get('sa') or '').strip()
            if not slp1 or not has_cyr(ru) or ru == sa:
                continue
            yield r


def header_xml(count, srcfile):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<tmx version="1.4">\n'
        ' <header\n'
        '   creationtool="build_tmx.py"\n'
        '   creationtoolversion=%s\n'
        '   segtype="phrase"\n'
        '   o-tmf=%s\n'
        '   adminlang="en"\n'
        '   srclang=%s\n'
        '   datatype="plaintext"\n'
        '   creationdate=%s\n'
        '   o-encoding="UTF-8">\n'
        '  <prop type="tm-layer">L1 (word/phrase; corpus_lexicon.jsonl)</prop>\n'
        '  <prop type="grade-scheme">A/B/C composite (H215); this export defaults grade=C pending tm_grade.py</prop>\n'
        '  <prop type="unit-count">%d</prop>\n'
        ' </header>\n'
        ' <body>\n'
        % (quoteattr(VERSION), quoteattr(os.path.basename(srcfile)),
           quoteattr(SRCLANG),
           quoteattr(time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())),
           count))


def load_grades(path):
    """tuid -> grade from a tm_grade.py sidecar (JSONL: {tuid, grade, ...}). Absent
    path -> empty map -> every unit keeps DEFAULT_GRADE (Slice-1 behaviour)."""
    grades = {}
    if not path:
        return grades
    if not os.path.exists(path):
        sys.exit('grades sidecar not found: %s (run tm_grade.py grade first)' % path)
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get('tuid') and r.get('grade'):
                grades[r['tuid']] = r['grade']
    return grades


def missing_input_message(path):
    """H8040 — restore-oriented guidance for an absent corpus_lexicon.jsonl.

    The pre-H8040 message told the operator to "build it first with
    build_corpus_lexicon.py", which CONFLICTS with the Uprava
    shadow_assets.jsonl row `corpus_lexicon`: the 1,093,391-row DeepSeek
    alignment is consume-only, NOT rebuildable (the API config was env-only —
    no reproducible regeneration exists). selftest() asserts the rebuild
    phrasing stays out of this message (the missing-input regression check).
    """
    return (
        'input not found: %s\n'
        'corpus_lexicon.jsonl is gitignored CONSUME-ONLY data and is NOT\n'
        'rebuildable (Uprava shadow_assets.jsonl row `corpus_lexicon`).\n'
        'Restore from an authorized copy instead:\n'
        '  git -C <pwg-ru-data clone> lfs pull --include=corpus/corpus_lexicon.jsonl\n'
        '  # then: python build_tmx.py build --in <pwg-ru-data>/corpus/corpus_lexicon.jsonl\n'
        'Verify before use: size 290543363 bytes; sha256\n'
        '  9f3d852f1f1424c275af2cc1823dab1b561e649320e597d3cab013068ccc4072\n'
        'Other authorized copies: the H1998 D:\\Backups mirror (host-dependent);\n'
        'the off-machine samskrtam.ru/guhya copy (FTPS credentials rotated,\n'
        're-verification blocked as of 25-10-2026).\n'
        'Full recipe + receipts: RussianTranslation/REUSE_MAP.md §7 (H8040).'
    ) % path


def build(in_path, out_path, sample=None, grade=DEFAULT_GRADE,
          modality=DEFAULT_MODALITY, grades_path=None, l0_path=None):
    if not os.path.exists(in_path):
        sys.exit(missing_input_message(in_path))
    grades = load_grades(grades_path)
    units = list(iter_units(in_path))
    if sample is not None:
        units = units[:sample]
    l0_units = []
    if l0_path:
        if not os.path.exists(l0_path):
            sys.exit('L0 file not found: %s (run build_l0.py build first)' % l0_path)
        l0_units = list(iter_l0(l0_path))
        if sample is not None:
            l0_units = l0_units[:sample]
    dist = {}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8', newline='\n') as out:
        out.write(header_xml(len(units) + len(l0_units), in_path))
        for r in l0_units:                    # L0 verse segments first (the anchors)
            out.write(l0_tu_xml(r))
        for r in units:
            g = grades.get(tuid(r), grade)   # sidecar wins; else the default stamp
            dist[g] = dist.get(g, 0) + 1
            out.write(tu_xml(r, grade=g, modality=modality))
        out.write(' </body>\n</tmx>\n')
    gsrc = 'sidecar %s' % os.path.basename(grades_path) if grades else 'default=%s' % grade
    l0note = '' if not l0_path else '  + %d L0 verse segments' % len(l0_units)
    print('build_tmx: %d L1 units%s -> %s  (grade: %s; dist %s)'
          % (len(units), l0note, out_path, gsrc, dist))
    ok, msg = validate(out_path)
    print(msg)
    return 0 if ok else 1


XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'


def validate(path):
    """Round-trip: parse the emitted TMX and structurally verify it. Returns
    (ok, message). Catches malformed XML (bad escaping) and shape drift.

    Corpus TMX (srclang=sa-slp1) still requires a Cyrillic Russian target on
    every <tu>. Canonical PWG TM (srclang=de, H2685) is German→Russian and
    may legally have a German-identical target (e.g. <ab>dass.</ab>), so the
    Cyrillic floor is not applied there.
    """
    try:
        tree = ET.parse(path)
    except ET.ParseError as e:
        return False, 'validate: XML PARSE ERROR: %s' % e
    root = tree.getroot()
    if root.tag != 'tmx' or root.get('version') != '1.4':
        return False, 'validate: root is not <tmx version="1.4">'
    header = root.find('header')
    if header is None or not header.get('srclang'):
        return False, 'validate: missing/blank header or wrong srclang'
    srclang = header.get('srclang')
    if srclang == 'de':
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import pwg_tm_export_core as X  # noqa: WPS433
        return X.validate_tmx_canonical(path)
    if srclang != SRCLANG:
        return False, 'validate: unexpected srclang %r' % srclang
    body = root.find('body')
    if body is None:
        return False, 'validate: no <body>'
    tus = body.findall('tu')
    n = 0
    langs_seen = set()
    for tu in tus:
        tuvs = tu.findall('tuv')
        if len(tuvs) != 2:
            return False, 'validate: <tu> %s has %d tuv (expected 2)' % (
                tu.get('tuid'), len(tuvs))
        segs = {}
        for tuv in tuvs:
            lang = tuv.get(XML_LANG)
            seg = tuv.find('seg')
            if lang is None or seg is None or not (seg.text or '').strip():
                return False, 'validate: <tu> %s has a tuv with no lang or empty seg' % tu.get('tuid')
            segs[lang] = seg.text
            langs_seen.add(lang)
        if SRCLANG not in segs or TGTLANG not in segs:
            return False, 'validate: <tu> %s missing %s or %s tuv' % (
                tu.get('tuid'), SRCLANG, TGTLANG)
        if not has_cyr(segs[TGTLANG]):
            return False, 'validate: <tu> %s target seg has no Cyrillic' % tu.get('tuid')
        n += 1
    if n == 0:
        return False, 'validate: zero <tu> units'
    return True, 'validate: OK -- %d <tu>, langs=%s, well-formed TMX 1.4b' % (
        n, '+'.join(sorted(langs_seen)))


FIXTURE = [
    {'group': 'g1', 'work': '05_bhagavadgita', 'passage': '2.47', 'slp1': 'karman',
     'sa': 'karmaR', 'ru': 'действие', 'kind': 'ru', 'genre': 'Epic',
     'period': 'Classical', 'date': -300},
    {'group': 'g1', 'work': '05_bhagavadgita', 'passage': '2.47', 'slp1': 'aDikAra',
     'sa': 'aDikAras', 'ru': 'право', 'kind': 'ru', 'genre': 'Epic',
     'period': 'Classical', 'date': -300},
    # must survive escaping: ampersand, angle brackets, quotes in the Russian.
    {'group': 'g2', 'work': '05_bhagavadgita', 'passage': '2.48', 'slp1': 'yoga',
     'sa': 'yogaH', 'ru': 'йога <и> «связь» & равновесие', 'kind': 'ru',
     'genre': 'Epic', 'period': 'Classical', 'date': -300},
    # contamination rows the exporter MUST drop (never-invent guards):
    {'group': 'g3', 'work': 'x', 'passage': '1', 'slp1': 'ban', 'sa': 'ban',
     'ru': 'ban', 'kind': 'ru'},          # ru == sa
    {'group': 'g3', 'work': 'x', 'passage': '1', 'slp1': 'deva', 'sa': 'devaH',
     'ru': 'deva', 'kind': 'ru'},         # non-Cyrillic ru
    {'group': 'g3', 'work': 'x', 'passage': '1', 'slp1': '', 'sa': 'agni',
     'ru': 'огонь', 'kind': 'ru'},        # empty key
]


def selftest():
    import tempfile
    d = tempfile.mkdtemp(prefix='tmx_selftest_')
    src = os.path.join(d, 'corpus_lexicon.jsonl')
    out = os.path.join(d, 'corpus_tm.sa-ru.tmx')
    with open(src, 'w', encoding='utf-8') as f:
        for r in FIXTURE:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    kept = list(iter_units(src))
    assert len(kept) == 3, 'guards should keep 3 of 6 fixture rows, kept %d' % len(kept)

    with open(out, 'w', encoding='utf-8', newline='\n') as o:
        o.write(header_xml(len(kept), src))
        for r in kept:
            o.write(tu_xml(r))
        o.write(' </body>\n</tmx>\n')

    ok, msg = validate(out)
    assert ok, 'round-trip validation failed: ' + msg

    tree = ET.parse(out)
    tus = tree.getroot().find('body').findall('tu')
    assert len(tus) == 3, 'expected 3 <tu>, got %d' % len(tus)

    # the escaping fixture must survive round-trip byte-for-byte in content.
    yoga = [t for t in tus if t.get('tuid') == tuid(FIXTURE[2])][0]
    ru = [tv.find('seg').text for tv in yoga.findall('tuv')
          if tv.get(XML_LANG) == TGTLANG][0]
    assert ru == 'йога <и> «связь» & равновесие', 'escaping round-trip lost data: %r' % ru
    props = {p.get('type'): p.text for p in yoga.findall('prop')}
    assert props.get('grade') == 'C', 'grade default should be C'
    assert props.get('layer') == 'L1'
    assert props.get('modality') == 'written'
    assert props.get('surface') == 'yogaH'

    # tuid is deterministic.
    assert tuid(FIXTURE[0]) == tuid(dict(FIXTURE[0])), 'tuid not deterministic'

    # H215 Slice 4: an oral L0 unit emits modality=oral + time anchors, and the
    # shared oral_cap forbids A on the automatic default. A written L0 unit is
    # unchanged (modality=written, no anchor props).
    oral_l0 = {'l0id': 'l0-oral1', 'kind': 'translation', 'slp1': 'yogaH',
               'sa': 'yogaḥ', 'ru': 'йога', 'work': 'gita-lecture', 'passage': '1',
               'modality': 'oral', 't_start': 1.0, 't_end': 4.5,
               'source_media': 'gita01.mp3', 'asr_conf': 0.82}
    xml = l0_tu_xml(oral_l0, grade='A')      # try to force A ...
    props = dict(re.findall(r'<prop type="([^"]+)">([^<]*)</prop>', xml))
    assert props.get('modality') == 'oral', props
    assert props.get('grade') == 'B', 'oral_cap must knock A->B on L0, got %s' % props.get('grade')
    assert props.get('t_start') == '1.0' and props.get('t_end') == '4.5', props
    assert props.get('source_media') == 'gita01.mp3', props
    written_l0 = {'l0id': 'l0-w1', 'kind': 'translation', 'slp1': 'yogaH',
                  'sa': 'yogaḥ', 'ru': 'йога', 'work': 'w', 'passage': '1'}
    wprops = dict(re.findall(r'<prop type="([^"]+)">([^<]*)</prop>', l0_tu_xml(written_l0)))
    assert wprops.get('modality') == 'written' and 't_start' not in wprops, wprops

    # H8040 missing-input regression check: an absent corpus must abort with
    # RESTORE guidance (LFS recipe + size + sha256 receipt) and NEVER the
    # withdrawn "build it first" rebuild advice — corpus_lexicon.jsonl is
    # consume-only / NOT rebuildable (shadow_assets row), so a reintroduced
    # rebuild hint is a fail, not a hint.
    try:
        build(os.path.join(d, 'absent_corpus_lexicon.jsonl'), out)
    except SystemExit as e:
        msg = str(e)
        assert 'build it first' not in msg, \
            'withdrawn rebuild advice reappeared in missing-input message: %r' % msg
        assert 'NOT' in msg and 'rebuildable' in msg, \
            'missing consume-only/NOT-rebuildable statement: %r' % msg
        assert 'lfs pull' in msg and '290543363' in msg and '9f3d852f' in msg, \
            'restore recipe or verification receipt missing: %r' % msg
    else:
        raise AssertionError('missing corpus input did not abort the build')

    assert assert_oral_cap(), 'oral_cap unit checks'
    print('build_tmx selftest OK -- 3/6 rows kept, escaping + props + validation + '
          'oral L0 clean, H8040 restore-message regression check')
    return 0


def assert_oral_cap():
    assert oral_cap('A', 'oral') == 'B'
    assert oral_cap('A', 'oral', adjudicated=True) == 'A'
    # H2193 (MG ruling 19-07-2026): >=1 agreeing written work also lifts the cap
    assert oral_cap('A', 'oral', written_agree=True) == 'A'
    assert oral_cap('A', 'oral', adjudicated=False, written_agree=False) == 'B'
    assert oral_cap('B', 'oral', written_agree=True) == 'B'
    assert oral_cap('B', 'oral') == 'B' and oral_cap('C', 'oral') == 'C'
    assert oral_cap('A', 'written') == 'A'
    return True


def build_canonical(in_path, out_path, limit=None, created=None):
    """H2685: consume canonical scholarly JSONL without touching the corpus path."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import pwg_tm_export_core as X
    src = in_path or X.DEFAULT_CANONICAL
    dest = out_path or os.path.join(X.DEFAULT_RELEASE, 'pwg_tm.de-ru.tmx')
    if not os.path.exists(src):
        sys.exit('canonical JSONL not found: %s' % src)
    rows = X.load_canonical(src, limit=limit)
    stamp = X.created_stamp(rows, created)
    text = X.build_tmx(rows, src, stamp)
    X.write_text(dest, text)
    ok, msg = validate(dest)
    print('build_tmx build-canonical: %d records -> %s' % (len(rows), dest))
    print(msg)
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description='TMX 1.4b exporter for the corpus Sa->Ru TM (H215 Slice 1)')
    sub = ap.add_subparsers(dest='cmd', required=True)

    b = sub.add_parser('build', help='corpus_lexicon.jsonl -> TMX')
    b.add_argument('--in', dest='inp', default=DEFAULT_IN)
    b.add_argument('--out', dest='out', default=DEFAULT_OUT)
    b.add_argument('--sample', type=int, default=None, help='export only the first N L1 units')
    b.add_argument('--grade', default=DEFAULT_GRADE, help='fallback grade stamp when no sidecar (default C)')
    b.add_argument('--grades', dest='grades', default=None, help='tm_grade.py sidecar JSONL -> real A/B/C per unit')
    b.add_argument('--l0', dest='l0', default=None, help='build_l0.py corpus_l0.jsonl -> add real L0 verse-segment <tu>s')
    b.add_argument('--modality', default=DEFAULT_MODALITY)

    v = sub.add_parser('validate', help='round-trip validate an existing TMX')
    v.add_argument('path')

    sub.add_parser('selftest', help='fixture -> export -> re-parse, assert')

    bc = sub.add_parser(
        'build-canonical',
        help='canonical scholarly JSONL -> TMX 1.4b (H2685; does not replace corpus build)')
    bc.add_argument('--in', dest='inp', default=None)
    bc.add_argument('--out', dest='out', default=None)
    bc.add_argument('--limit', type=int, default=None)
    bc.add_argument('--created', default=None)

    a = ap.parse_args()
    if a.cmd == 'build':
        return build(a.inp, a.out, sample=a.sample, grade=a.grade,
                     modality=a.modality, grades_path=a.grades, l0_path=a.l0)
    if a.cmd == 'validate':
        ok, msg = validate(a.path)
        print(msg)
        return 0 if ok else 1
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'build-canonical':
        return build_canonical(a.inp, a.out, limit=a.limit, created=a.created)
    return 1


if __name__ == '__main__':
    sys.exit(main())
