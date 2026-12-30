#!/usr/bin/env python
"""Deterministic markup-restoration rules for the PWG->RU store.

The Russian was drafted with every protected span of the German masked. The
model kept the protected spans but not always the markup around them: the
``<div n="…">—`` division prefix, the dash before a sense number, the ``〉``
that closes a sense number, and the ``{%…%}`` gloss markers. Nothing is
translated and no model is called: every restored character is copied from the
German of the same sense, and a sense is changed only when its German and
Russian hold the same protected spans in the same order.

Called by ``pwg_tm_markup_restore.py`` (CLI, ledger, guard, tests).
"""
from __future__ import annotations

import difflib
import re
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

PAIR = (r'<ls\b[^>]*>.*?</ls>|<ab\b[^>]*>.*?</ab>|<is\b[^>]*>.*?</is>'
        r'|<lex\b[^>]*>.*?</lex>|<lang\b[^>]*>.*?</lang>|\{#.*?#\}')
TOKEN = re.compile(PAIR + r'|<[^>]+>|\{%|%\}|\{T\d+\}', re.S)
DIV = re.compile(r'^<div\b[^>]*>$')
DASH = re.compile(r'^[ \t\r\n]*[—–-]+[ \t\r\n]*')
ENUM = re.compile(r'^(?P<label>\d{1,3}|[a-zA-Zα-ωΑ-Ωа-яА-ЯёЁ]{1,3})(?P<close>[〉)])')
HUMAN = {'approved', 'human_reviewed'}
EMPTY = 'empty'


class RestoreRefusal(RuntimeError):
    """A value could not be proved; nothing is written."""


# ---------------------------------------------------------------- tokenising

def tokenize(text):
    """[kind, token] pairs; kinds: P protected span, T other tag, G gloss marker
    edge, U unresolved placeholder, X translatable text."""
    out, pos = [], 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            out.append(['X', text[pos:m.start()]])
        token = m.group(0)
        kind = 'P' if re.match(r'(<ls|<ab|<is|<lex|<lang|\{#)', token) else \
            'G' if token in ('{%', '%}') else 'U' if token.startswith('{T') else 'T'
        out.append([kind, token])
        pos = m.end()
    if pos < len(text):
        out.append(['X', text[pos:]])
    return out


def signature(items):
    return tuple(kind for kind, _ in items if kind != 'X')


def text_of(items):
    return ''.join(token for _, token in items)


def anchors(items):
    return [re.sub(r'\s+', ' ', token).strip() for kind, token in items if kind == 'P']


def segments(items):
    """Runs between protected spans: n + 1 runs for n spans."""
    out, cur = [], []
    for item in items:
        if item[0] == 'P':
            out.append(cur)
            cur = []
        else:
            cur.append(item)
    out.append(cur)
    return out


def cells(items):
    """(runs between tags, tags)."""
    out, tags, cur = [], [], []
    for item in items:
        if item[0] == 'T':
            out.append(cur)
            tags.append(item)
            cur = []
        else:
            cur.append(item)
    out.append(cur)
    return out, tags


def strip_dash(items):
    """(opening dash run or '', the same items without it)."""
    if items and items[0][0] == 'X':
        m = DASH.match(items[0][1])
        if m:
            rest = [['X', items[0][1][m.end():]]] + items[1:]
            return m.group(0), [it for it in rest if it != ['X', '']]
    return '', items


# ------------------------------------------------------------------- rules

LATIN = 'abcdefghijklmnopqrstuvwxyz'
CYRILLIC = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
GREEK = 'αβγδεζηθικλμνξοπρστυφχψω'
#: the Cyrillic letter a model wrote in place of the Latin enumerator letter
TWIN = dict(zip('abcekmoptxyABCEKMOPTXY', 'авсескмортхуАВСЕСКМОРТХУ'))
#: German connectives and the one Russian word each was translated by. A gloss
#: next to one of them is matched through that word; any other word beside a
#: gloss makes the run one to leave alone.
CONNECTIVE = {
    'auch': ('также',), 'oder': ('или',), 'und': ('и',), 'nur': ('только',),
    'so': ('так', 'поэтому', 'итак'), 'mit': ('с', 'со'), 'ohne': ('без',),
    'noch': ('ещё', 'еще'), 'im': ('в',), 'in': ('в', 'во'), 'zu': ('к',),
    'von': ('от', 'из'), 'für': ('для',), 'als': ('как',), 'bei': ('при',),
    'auf': ('на',), 'vor': ('перед', 'до'), 'nach': ('после', 'по'), 'aus': ('из',),
}
LETTER = re.compile(r'[A-Za-zÄÖÜäöüßА-Яа-яЁё]')
#: three words in a row in Latin script: a note or text left untranslated
LATIN_PHRASE = re.compile(r'[A-Za-zÄÖÜäöüß]{3,}\s+[A-Za-zÄÖÜäöüß]{3,}\s+[A-Za-zÄÖÜäöüß]{2,}')
#: characters a model swapped for one of the same kind
KIND = {'〉': '[〉)]', ')': '[〉)]', '—': '[—–-]', '–': '[—–-]', '-': '[—–-]',
        '«': '[«„“"]', '„': '[«„“"]', '“': '[«„“"]', '"': '[«„“"]'}


def label_same(left, right):
    """Two sense numbers that mean the same: equal digits, the same place in
    their alphabets, or the same letter in the other alphabet's shape."""
    if left.isdigit() or right.isdigit():
        return left == right
    a, b = left.lower(), right.lower()
    if a == b:
        return True
    place = {}
    for name, alphabet in (('latin', LATIN), ('cyrillic', CYRILLIC), ('greek', GREEK)):
        for ch in (a, b):
            if ch in alphabet:
                place.setdefault(ch, (name, alphabet.index(ch)))
    if len(place) != 2:
        return False
    (name_a, index_a), (name_b, index_b) = place[a], place[b]
    return index_a == index_b or TWIN.get(a) == b or TWIN.get(b) == a


def label_of(items):
    m = ENUM.match(text_of(items).lstrip())
    return (m.group('label'), m.group('close')) if m else None


def token_pattern(token):
    return ''.join(KIND.get(ch) or re.escape(ch) for ch in token)


def is_word(token):
    return LETTER.search(token) is not None


def alternatives(token):
    """The token as written, then each Russian word it may have become."""
    options = [token_pattern(token)]
    for russian in CONNECTIVE.get(token.strip('.,;:!?').lower(), ()):
        options.append(r'\s*'.join(token_pattern(word) for word in russian.split()))
    return '(?:%s)' % '|'.join(options)


def match_head(before, russian):
    """The German text before the gloss, at the start of the Russian run."""
    tokens = before.split()
    if not tokens:
        return re.match(r'\s*', russian)
    pattern = r'\s*'.join([token_pattern(t) for t in tokens[:-1]] + [alternatives(tokens[-1])])
    return re.match(r'\s*' + pattern + r'\s*', russian, re.I)


def match_tail(after, russian, floor):
    """Where the German text after the gloss starts in the Russian run, or None.

    Punctuation the Russian left out may be missing; nothing else may be.
    """
    tokens = after.split()
    if not tokens:
        return len(russian.rstrip())
    for skipped in range(len(tokens)):
        if skipped and is_word(tokens[skipped - 1]):
            break
        rest = tokens[skipped:]
        # a word must stand alone; punctuation may be glued to the gloss
        edge = r'(?<!\S)' if LETTER.search(rest[0][0]) or rest[0][0].isdigit() else ''
        pattern = edge + alternatives(rest[0]) + ''.join(
            r'\s*' + token_pattern(t) for t in rest[1:]) + r'\s*$'
        m = re.search(pattern, russian, re.I)
        if m and m.start() >= floor:
            return m.start()
    return None


def gloss_fix(german, russian):
    """The Russian run wrapped as the German run is, 'empty', or None.

    ``german`` is one ``{%…%}`` gloss with text before and after it;
    ``russian`` is plain text, the same run. That text must open and close
    the Russian run; what lies between is the gloss.
    """
    if signature(german) != ('G', 'G') or not isinstance(russian, str):
        return None
    parts, cur = [], []
    for kind, token in german:               # text before, inside and after the gloss
        if kind == 'G':
            parts.append(''.join(cur))
            cur = []
        elif kind == 'X':
            cur.append(token)
    parts.append(''.join(cur))
    before, body, after = parts
    head = match_head(before, russian)
    tail = match_tail(after, russian, head.end() if head else 0)
    while tail is not None and tail > 0 and russian[tail - 1].isspace() \
            and (not head or tail > head.end()):
        tail -= 1                      # the space before the tail stays outside
    solid = len(russian[:head.end()].rstrip()) if head else 0
    if not head or tail is None or tail < solid:
        return None
    inner = russian[solid:tail].strip()
    if not inner:
        return EMPTY
    quoted = len(inner) > 3 and inner.startswith('«') and inner.endswith('»')
    if not quoted and ('«' in inner or '»' in inner):
        return None                   # quotes of its own: not the German's gloss alone
    if LATIN_PHRASE.search(inner):
        return None                   # words left in Latin script: not a Russian gloss
    if quoted:
        inner = inner[1:-1].strip()
    lead, lag = re.match(r'\s*', body).group(0), re.search(r'\s*$', body).group(0)
    core = '{%' + lead + inner + lag + '%}'
    # punctuation the Russian put between a citation and the gloss stays outside
    outside = re.match(r'[.,;:]+(\s*)', inner)
    if outside and inner[len(outside.group(0)):].strip():
        core = outside.group(0) + '{%' + lead + inner[len(outside.group(0)):] + lag + '%}'
    return russian[:min(head.end(), tail)] + core + russian[tail:], quoted


def fix_run(german, russian, classes, manual):
    """The Russian run with the German's markup. Both are runs without tags."""
    dash_de, de = strip_dash(german)
    dash_ru, ru = strip_dash(russian)
    r = text_of(ru)
    lead = dash_ru
    left, right = label_of(de), label_of(ru)
    numbered = bool(left and right and label_same(left[0], right[0]))
    if dash_de and not dash_ru and numbered:
        lead = dash_de
        classes.append('dash')
    if numbered:
        m = ENUM.match(r.lstrip())
        if m.group(0) != ''.join(left):
            start = len(r) - len(r.lstrip())
            r = r[:start] + ''.join(left) + r[start + len(m.group(0)):]
            classes.append('enum_label' if m.group('label') != left[0] else 'enum_bracket')
    out = lead + r
    if signature(de) != signature(ru):
        marks_de, marks_ru = signature(de).count('G'), signature(ru).count('G')
        if marks_de % 2 or marks_ru % 2:
            manual.append('broken_marker')
        elif marks_ru == 0 and marks_de > 2:
            manual.append('multi_gloss')
        elif marks_ru == 0 and signature(de) == ('G', 'G'):
            fixed = gloss_fix(de, r)
            if fixed == EMPTY:
                manual.append('gloss_dropped')
            elif fixed is None:
                manual.append('gloss_edges')
            else:
                out = lead + fixed[0]
                classes.append('gloss_marker')
                if fixed[1]:
                    classes.append('quotes_replaced')
        else:
            manual.append('markup_other')
    return out


def fix_segment(german, russian, classes, manual):
    """The Russian run (with tags) carrying the German run's markup."""
    de_cells, de_tags = cells(german)
    ru_cells, ru_tags = cells(russian)
    if de_tags and de_tags[1:] == ru_tags and DIV.match(de_tags[0][1]) \
            and not text_of(de_cells[0]).strip():
        # div_prefix: the German opens with <div …>; the Russian has one tag fewer.
        # Everything the German has before its sense number (dash, spaces) is the prefix.
        dash, rest = strip_dash(de_cells[1])
        de_text = text_of(rest)
        m = ENUM.match(de_text)
        prefix, left = dash, None
        if m:
            prefix, de_text = dash + de_text[:m.start()], de_text[m.start():]
            left = (m.group('label'), m.group('close'))
        ru_dash, ru_rest = strip_dash(ru_cells[0])
        ru_text = text_of(ru_cells[0])
        right = label_of(ru_rest)
        lost = ''
        if left and not right and ru_text.strip():
            # the Russian lost the sense number too: it goes with the prefix
            end = m.end() + len(re.match(r'\s*', de_text[m.end():]).group(0))
            lost, de_text = de_text[:end], de_text[end:]
        same = left is None or (right and label_same(left[0], right[0]))
        if not de_text.strip() or ((same or lost) and ru_text.strip()):
            head = ([['X', prefix]] if prefix else []) + ru_rest
            ru_cells = [de_cells[0], head] + ru_cells[1:]
            ru_tags = list(de_tags)
            de_cells = de_cells[:1] + [[['X', de_text]] + de_cells[1][1:]] + de_cells[2:]
            classes.append('div_prefix')
    if len(de_tags) == 2 and not ru_tags and len(ru_cells) == 1 \
            and not text_of(de_cells[0]).strip() and not text_of(de_cells[2]).strip() \
            and text_of(de_cells[1]).strip() \
            and text_of(de_cells[1]).strip() == text_of(ru_cells[0]).strip():
        # tag_pair: the German closes what it opens around text the Russian copied.
        ru_cells = [list(cell) for cell in de_cells]
        ru_tags = list(de_tags)
        classes.append('tag_pair')
    if de_tags != ru_tags or len(de_cells) != len(ru_cells):
        manual.append('tag_mismatch')
        return text_of(russian)
    out = []
    for i, (de, ru) in enumerate(zip(de_cells, ru_cells)):
        out.append(fix_run(de, ru, classes, manual))
        if i < len(de_tags):
            out.append(de_tags[i][1])
    return ''.join(out)


def _propose_once(de, ru):
    """(Russian with the German's markup or None, classes, what was left alone)."""
    classes, manual = [], []
    if not isinstance(de, str) or not isinstance(ru, str) or not de.strip() or not ru.strip():
        return None, classes, ['blank']
    de_items, ru_items = tokenize(de), tokenize(ru)
    if anchors(de_items) != anchors(ru_items):
        return None, classes, ['anchors_differ']
    if 'U' in signature(de_items) or 'U' in signature(ru_items):
        return None, classes, ['unresolved_token']
    fixed = [fix_segment(a, b, classes, manual)
             for a, b in zip(segments(de_items), segments(ru_items))]
    after, pos = [], 0
    for kind, token in ru_items:
        if kind == 'P':
            after.append(fixed[pos])
            pos += 1
            after.append(token)
    after.append(fixed[pos])
    after = ''.join(after)
    if not classes or after == ru:
        return None, classes, manual
    return after, classes, manual


def protected(row):
    """Why a row is never rewritten, or None."""
    if row.get('review_status') in HUMAN or row.get('human_review'):
        return 'human_reviewed'
    return None


def propose(de, ru):
    """Apply the rules to a fixed point; never accept a non-markup edit.

    Restoring a ``<div>`` prefix changes where a run begins, which can make one
    further gloss visible to the rules. Iterating makes the result stable: a
    second run of the tool finds nothing more.
    """
    classes, manual, cur = [], [], ru
    for _ in range(4):
        after, got, why = _propose_once(de, cur)
        for m in why:
            if m not in manual:
                manual.append(m)
        if after is None or only_markup_changed(cur, after) is not None:
            break
        classes += got
        cur = after
    return (cur if classes and cur != ru else None), classes, manual




# ------------------------------------------------------------------ ledger

MARKUP = re.compile(r'^(?:<[^>]+>|[\s—–«»„“"〉)\-]|\{%|%\}|L)*$')
NUMBER = re.compile(r'(?:\d{1,3}|[a-zA-Zα-ωΑ-Ωа-яА-ЯёЁ]{1,3})(?=[〉)])')


def only_markup_changed(before, after):
    """None when Russian and restored text differ in markup alone, else what differs.

    Markup here: tags, the gloss markers, a dash, quotes, a bracket, and a
    sense number (which must be the same number, or one the Russian lost).
    """
    if before == after:
        return None
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, before, after, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        old, new = before[i1:i2], after[j1:j2]
        closer = before[i2:i2 + 1]
        if tag == 'replace' and len(old) == len(new) == 1 and closer in '〉)' \
                and after[j2:j2 + 1] == closer:
            old, new = old + closer, new + closer     # a sense letter, read with its closer
        old_numbers, new_numbers = NUMBER.findall(old), NUMBER.findall(new)
        if not all(MARKUP.match(p) for p in (NUMBER.sub('L', old), NUMBER.sub('L', new))):
            return '%s %r -> %r' % (tag, old[:40], new[:40])
        swapped = tag == 'replace' and len(old_numbers) == 1 and len(new_numbers) == 1
        restored = tag == 'insert' and not old_numbers and len(new_numbers) <= 1
        if (old_numbers or new_numbers) and not (swapped or restored):
            return 'sense number %r -> %r' % (old, new)
        if swapped and not label_same(old_numbers[0], new_numbers[0]):
            return 'sense number %s -> %s' % (old_numbers[0], new_numbers[0])
    return None
