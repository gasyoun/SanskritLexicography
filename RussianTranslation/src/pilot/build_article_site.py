#!/usr/bin/env python
r"""Compile the PWG->RU(+EN) translations into human-readable articles.

Produces, under RussianTranslation/article_site/ :
  * md/<root>.md               -- one file per root article (DE source + RU + EN)
  * md/subcards/<subcard>.md   -- one file per sub-card (prefixed form)
  * articles.js                -- window.ARTICLES data (pre-rendered HTML), embedded
  * index.html                 -- self-contained browser (RU default, EN tab, IAST)

Data sources (both already exist; nothing regenerated):
  * src/pwg_ru_translated.jsonl -- RU spine, flat per-sense rows (de, ru, subcard,
    sense_tag, h, iast, dcs_freq, review_status, provenance). ~46 roots.
  * wf_output.en.<root>.json    -- EN per-root stores (records[].senses[] german+english).

Markup rendering (IAST, per MG 2026-07-01):
  {#SLP1#}   -> italic IAST (SLP1->IAST via corpus_gate._S2I; Vedic accents dropped)
  {%gloss%}  -> the translatable gloss, unwrapped
  <ls>..</ls>-> citation span   <ab>..</ab> -> abbreviation
  <lex>..>   -> grammar label    <is>/<hom>/<div>/[Page..] -> unwrapped / dropped

  python src/pilot/build_article_site.py            # build everything
  python src/pilot/build_article_site.py --root gam # one root (debug print)
"""
import argparse
import collections
import glob
import html
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
REPO = os.path.dirname(SRC)
sys.path.insert(0, SRC)
import corpus_gate as cg  # noqa: E402  (_S2I SLP1->IAST map)
import ls_resolver as lsr  # noqa: E402  (<ls> citation -> Cologne scan URL; PWG paths)
import pwg_ab  # noqa: E402  (<ab> grammar/usage abbreviation -> DE/EN expansion, for tooltips)
import pwg_ab_ru  # noqa: E402  (<ab> -> RU display text for the editorial/cross-ref bucket)
import pwg_sources as pwgsrc  # noqa: E402  (<ls> siglum -> full source title, for tooltips)
import spr_fulltext as spr  # noqa: E402  (<ls> Spr. (II) N -> Indische Sprüche full text, for tooltips; H1307)
import dhatup_palsule as dhp  # noqa: E402  (<ls> DHĀTUP. x,y -> Palsule artha index, for tooltips; H1333)
import iast_to_cyrillic as i2c  # noqa: E402  (<is> proper name -> Cyrillic, RU column only)
import government_census as govc  # noqa: E402  (<ab> case-government extractor; powers government.html, H1308)
import ls_links  # noqa: E402  (<ls> MBh scan URL -> vulgate e-text URL + presence verdict, H2845)
import mbh_locus  # noqa: E402  (MBh citation -> Calcutta/vulgate/critical triple, H3152)
import ls_split  # noqa: E402  (one <ls>, several addresses — H3152 A4, MG review 6a)
import nws_citation_wrap as nwswrap  # noqa: E402  (unwrapped ṚV/AV in NWS — H3152 A5, MG review 5)

#: The MBh e-text layer, shared by every card this renderer builds (H2845). It is
#: a lookup over csl-atlas mbh_vulgate_critical_presence.csv; where that sibling
#: checkout is absent it stays silent rather than implying a verse is absent.
_MBH = ls_links.MbhEtext()

#: The three-coordinate layer on top of it (H3152 A3, MG review point 1). Same
#: table, same silence when csl-atlas is absent — it additionally surfaces the
#: `bori_locus` column and carries the fitted index's measured accuracy so the
#: card can mark the coordinate as approximate instead of asserting it.
_MBH_LOCUS = mbh_locus.MbhLocusIndex()

#: The store is a gitignored, local-only artefact belonging to the MAIN checkout.
#: Resolved relative to this file it simply does not exist inside a linked
#: worktree, which is the sanctioned place to work — the same H255 class of loss
#: `store_path` was written for.
from store_path import canonical_store  # noqa: E402
RU_STORE = canonical_store(os.path.join(SRC, 'pwg_ru_translated.jsonl'))
OUT_DIR = os.path.join(REPO, 'article_site')

_ACCENT = re.compile(r'[\\/^~]')          # Vedic udatta/anudatta/svarita markers
_SK = re.compile(r'\{#(.*?)#\}', re.S)
_GL = re.compile(r'\{%(.*?)%\}', re.S)
_LS = re.compile(r'<ls\b([^>]*)>(.*?)</ls>', re.S)
_N_ATTR = re.compile(r'\bn\s*=\s*"([^"]*)"')


#: The coordinate triple's chrome, per edition language. H2845's `E` mark was
#: language-neutral, so its ledger entry could say the two editions get
#: byte-identical output; the triple prints WORDS, so it needs a substitution
#: point per language or the DE/EN editions would carry Russian labels. That is
#: exactly the divergence LANG_PARITY exists to catch, and this table is the fix.
#: `unchecked` has no wording at all in any language — it prints nothing, which
#: is the whole point of H2845.
_TRIPLE_STRINGS = {
    'ru': {
        'vulgate': '≈Вульг.', 'critical': '≈крит.', 'critical_none': 'крит. —',
        'source': 'ист.',
        'source_title': 'sanatana.in — источник вульгатного текста',
        mbh_locus.PRESENT: 'этот стих есть и в критическом издании BORI',
        mbh_locus.VULGATE_ONLY: 'только вульгата: критическое издание BORI '
                                'отправило этот стих в аппарат',
        mbh_locus.ABSENT: 'по этому вульгатному адресу вульгата ничего не даёт',
        'fitted': 'координаты вульгаты и критического издания получены подогнанным '
                  'индексом csl-atlas по непрерывному калькуттскому номеру, а не '
                  'прочитаны из текста: ровно в тот стих он попадает в %.0f%% '
                  'измеренных случаев (±2 шлоки — %.0f%%). Достоверен только '
                  'напечатанный в PWG калькуттский номер.',
    },
    'de': {
        'vulgate': '≈Vulg.', 'critical': '≈krit.', 'critical_none': 'krit. —',
        'source': 'Qu.',
        'source_title': 'sanatana.in — Quelle des Vulgata-Textes',
        mbh_locus.PRESENT: 'dieser Vers steht auch in der kritischen BORI-Ausgabe',
        mbh_locus.VULGATE_ONLY: 'nur Vulgata: die kritische BORI-Ausgabe verweist '
                                'diesen Vers in den Apparat',
        mbh_locus.ABSENT: 'unter dieser Vulgata-Adresse steht in der Vulgata nichts',
        'fitted': 'Vulgata- und kritische Adresse stammen aus dem angepassten '
                  'csl-atlas-Index über die fortlaufende Kalkutta-Nummer, sie sind '
                  'nicht aus dem Text gelesen: genau den Vers trifft er in %.0f%% '
                  'der gemessenen Fälle (±2 Ślokas — %.0f%%). Gesichert ist nur '
                  'die in PWG gedruckte Kalkutta-Nummer.',
    },
    'en': {
        'vulgate': '≈vulg.', 'critical': '≈crit.', 'critical_none': 'crit. —',
        'source': 'src.',
        'source_title': 'sanatana.in — source of the vulgate text',
        mbh_locus.PRESENT: 'this verse also stands in the BORI critical edition',
        mbh_locus.VULGATE_ONLY: 'vulgate-only: the BORI critical edition relegates '
                                'this verse to its apparatus',
        mbh_locus.ABSENT: 'the vulgate has nothing at this vulgate address',
        'fitted': 'the vulgate and critical coordinates come from the csl-atlas '
                  'fitted index over the continuous Calcutta number; they are not '
                  'read from the text. It lands on exactly that verse in %.0f%% of '
                  'measured cases (±2 ślokas — %.0f%%). Only the Calcutta number '
                  'printed in PWG is certain.',
    },
}


def _triple_strings(lang):
    """Chrome for the coordinate triple in the edition's own language."""
    s = _TRIPLE_STRINGS.get(lang or 'ru') or _TRIPLE_STRINGS['ru']
    return dict(s, fitted=s['fitted'] % (100 * mbh_locus.FITTED_EXACT_RATE,
                                         100 * mbh_locus.FITTED_WITHIN_2_RATE))


def _mbh_triple_html(visible, n_attr, LT, GT, QT, lang=None):
    """`MBH. 12,8081.` → ` = ≈Вульг. 12.226.6 = ≈крит. 12,219.6a`, or '' (H3152 A3).

    Replaces the mute `E` / `E†` superscript of H2845 with the coordinates MG
    asked to see. Three deliberate refusals live here:

    * **The equals signs are qualified.** The vulgate and critical coordinates
      come from a fitted index that lands on the exactly right verse 49.4 % of the
      time (csl-atlas f8 quote-lane census), so each is prefixed `≈` and the
      tooltip says so. MG's own specimen is a miss — the pratīka printed under
      `MBH. 12,8081` actually stands at vulgate 12.223.24 — which is precisely why
      this is rendered as an approximation and not as the verse's address.
    * **The critical address is text, not a link.** The BORI e-text is
      © BORI 1999 and explicitly not redistributable, so there is no reading
      surface of ours to point at and no third-party deep link is invented.
    * **`unchecked` prints nothing.** Not a dash, not a question mark on the
      critical side — silence, so no reader can read a missing lookup as absence.
    """
    loc = _MBH_LOCUS.resolve_citation(visible, n_attr)
    if loc is None or not loc.fitted:
        return ''
    S = _triple_strings(lang)
    ft = S['fitted'].replace(' ', '\xa0')
    out = ['%sspan class=mbhtriple%s' % (LT, GT)]
    # vulgate: approximate, but linkable — our own IAST page is where it leads
    if loc.iast_href:
        # MG review point 1: the coordinate leads to OUR fast IAST page, not to
        # the slow Devanāgarī reader. sanatana.in stays reachable beside it as
        # the source of record — a small superscript, so the primary click is
        # the one MG asked for.
        out.append(' = %sa class=lsv href=%s%s%s title=%s%s%s\xa0%s%s/a%s'
                   % (LT, QT, loc.iast_href, QT, ft, GT, S['vulgate'],
                      loc.vulgate, LT, GT))
        if loc.vulgate_href:
            out.append('%sa class=lsvsrc href=%s%s%s title=%s target=_blank '
                       'rel=noopener%s%ssup%s%s%s/sup%s%s/a%s'
                       % (LT, QT, loc.vulgate_href, QT,
                          S['source_title'].replace(' ', '\xa0'), GT,
                          LT, GT, S['source'], LT, GT, LT, GT))
    elif loc.vulgate_href:
        # the href carries `?id=…`; an `=` inside an UNQUOTED attribute value is
        # an HTML5 parse error, so this one attribute is genuinely quoted via the
        # QT sentinel (the H2845 lesson — do not "simplify" it back)
        out.append(' = %sa class=lsv href=%s%s%s title=%s target=_blank '
                   'rel=noopener%s%s\xa0%s%s/a%s'
                   % (LT, QT, loc.vulgate_href, QT, ft, GT, S['vulgate'],
                      loc.vulgate, LT, GT))
    else:
        out.append(' = %s\xa0%s' % (S['vulgate'], loc.vulgate))
    # critical: an address, never a copy of the text
    pt = S.get(loc.presence, '')
    if loc.presence == mbh_locus.VULGATE_ONLY:
        out.append('%sspan class=lsc title=%s%s = %s%s/span%s'
                   % (LT, pt.replace(' ', '\xa0'), GT,
                      S['critical_none'].replace(' ', '\xa0'), LT, GT))
    elif loc.bori:
        out.append('%sspan class=lsc title=%s%s = %s\xa0%s%s/span%s'
                   % (LT, (pt + '. ' + S['fitted']).replace(' ', '\xa0'), GT,
                      S['critical'], loc.bori, LT, GT))
    out.append('%s/span%s' % (LT, GT))
    return ''.join(out)


def _mbh_triple_md(visible, n_attr, lang=None):
    """The md rendering of the same triple — one data source, two line policies.

    The `≈` and the vulgate link survive into `reglue/<key1>.md`; the tooltip does
    not, so the approximation marker has to carry the caveat on its own. That is
    why it is a visible character and not a CSS class.
    """
    loc = _MBH_LOCUS.resolve_citation(visible, n_attr)
    if loc is None or not loc.fitted:
        return ''
    S = _triple_strings(lang)
    out = (' = [%s %s](%s)' % (S['vulgate'], loc.vulgate,
                               loc.iast_href or loc.vulgate_href)
           if (loc.iast_href or loc.vulgate_href)
           else ' = %s %s' % (S['vulgate'], loc.vulgate))
    if loc.presence == mbh_locus.VULGATE_ONLY:
        out += ' = %s' % S['critical_none']
    elif loc.bori:
        out += ' = %s %s' % (S['critical'], loc.bori)
    return out


def _etext_html(scan_url, LT, GT, QT):
    """The e-text sibling of a resolved MBh scan link, or '' (H2845).

    A scan link says where a verse is *printed*; this says where it is *readable*,
    and whether the BORI critical edition carries it too. The verdict comes from
    csl-atlas
    [`mbh_vulgate_critical_presence.csv`](https://github.com/sanskrit-lexicon/csl-atlas/blob/main/data/forensic/mbh_vulgate_critical_presence.csv)
    via [`ls_links.MbhEtext`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/ls_links.py);
    method and the measured accuracy it is conditional on are in
    [`MBH_ETEXT_PRESENCE_CENSUS.md`](https://github.com/sanskrit-lexicon/csl-atlas/blob/main/data/forensic/MBH_ETEXT_PRESENCE_CENSUS.md).

    Returns '' for every non-MBh citation and whenever the table is not on this
    machine — silence, never an implied `absent`. `E†` marks the reading worth
    having: the verse stands in the vulgate and not in the critical edition."""
    verdict, url, note = _MBH.for_scan_href(scan_url)
    if not url or verdict == ls_links.UNCHECKED:
        return ''
    vulgate_only = verdict == ls_links.PRESENT_ABSENT
    title = ('Nīlakaṇṭha vulgate e-text %s — %s' % (
        note, 'vulgate-only: the BORI critical edition relegates this verse to its '
              'apparatus' if vulgate_only else
              'present in the BORI critical edition too'))
    return ('%sa class=lse href=%s%s%s title=%s target=_blank rel=noopener%s'
            '%ssup%s%s%s/sup%s%s/a%s'
            % (LT, QT, url, QT, title.replace(' ', '\xa0'), GT,
               LT, GT, 'E†' if vulgate_only else 'E', LT, GT, LT, GT))


def _ls_href(attrs, visible):
    """Resolve one <ls> citation to a Cologne scan URL (PWG), or None.

    `attrs` is the raw attribute string of the <ls> tag; the `n=` attribute
    carries the normalized prefix (+ leading coords) that the source uses so
    bare-number continuation refs (e.g. `4,10,7.` after `AV. 11,4,26.`) resolve
    against the right work. `visible` is the inner text shown to the reader."""
    m = _N_ATTR.search(attrs or '')
    n_attr = m.group(1) if m else None
    try:
        return lsr.generate_href('pwg', n_attr, (visible or '').strip())
    except Exception:
        return None


def _ls_title(attrs, visible):
    """Resolve one <ls> citation to its full source title (pwgbib), for a hover
    tooltip -- e.g. 'ṚV.' -> 'Ṛgveda'. Tries the n= attribute first (normalized
    prefix), falls back to the visible text's own source_key."""
    m = _N_ATTR.search(attrs or '')
    n_attr = m.group(1) if m else None
    for cand in (n_attr, pwgsrc.source_key(visible or '')):
        if not cand:
            continue
        try:
            r = pwgsrc.resolve(cand)
        except Exception:
            r = None
        if r:
            return r
    return None


def _ls_tooltip(attrs, visible):
    """Hover text for one <ls> citation. For a 2nd-edition `Spr. (II) N` citation
    (H1307) this is the recognized full text of the saying — its IAST verse plus
    the German translation from the Indische Sprüche corpus — which is far more
    useful than the bare source title. For every other citation it falls back to
    the pwgbib source expansion (`_ls_title`). The 1st-edition `Spr. N` form is
    edition-guarded inside spr_fulltext and never reaches the 2nd-ed corpus.

    For a `DHĀTUP. x,y` citation (H1333) it is the Palsule artha-index record for the
    root Böhtlingk numbers at that coordinate — its meaning glosses and Palsule pages.
    The gaṇa-level Westergaard *link* is untouched; this only enriches the hover.

    Language-independent (the saying/source/dhātu is the same in the DE/RU/EN
    editions), so this shared helper is what the review-sheet emitter (H1301) reuses
    too."""
    m = _N_ATTR.search(attrs or '')
    n_attr = m.group(1) if m else None
    vis = (visible or '').strip()
    rich = spr.tooltip(n_attr, vis)
    if rich:
        return rich
    rich = dhp.palsule_for(n_attr, vis)
    if rich:
        return rich
    return _ls_title(attrs, visible)


# H2005 / H1305 R4: `ed. Bomb.` → «Бомбейская ред.» is ruled for RU *display*, but a
# store rewrite of in-<ls> text breaks pwg_sources.source_key() (Latin/German keys).
# Render-time substitution only; href/title always use the stored Latin visible text.
_ED_BOMB_DISPLAY = re.compile(r'\bed\.\s*Bomb\.', re.I)
_ED_BOMB_RU = 'Бомбейская ред.'


def _ls_visible_display(visible, lang):
    """Visible <ls> text for one language column.

    RU: substitute the ratified Bombay-edition siglum display form.
    DE/EN/None: byte-identical to the stored citation text.
    Never used as input to href/title/source_key resolution.
    """
    vis = (visible or '').strip()
    if lang != 'ru' or not vis:
        return vis
    return _ED_BOMB_DISPLAY.sub(_ED_BOMB_RU, vis)


_AB = re.compile(r'<ab\b[^>]*>(.*?)</ab>', re.S)
_LEX = re.compile(r'<lex\b[^>]*>(.*?)</lex>', re.S)
_IS = re.compile(r'<is\b[^>]*>(.*?)</is>', re.S)
_HOM = re.compile(r'<hom\b[^>]*>(.*?)</hom>', re.S)
_PAGE = re.compile(r'\[Page[^\]]*\]')
_TAG = re.compile(r'<[^>]+>')             # any leftover tag


#: A cross-reference siglum inside a Sanskrit span is NOT SLP1 and must survive
#: transliteration verbatim (H2848). `pw` (Petersburger Wörterbuch, Böhtlingk's
#: shorter recension) was rendering as `pṭ`, because SLP1 maps `w` -> `ṭ`, so the
#: card offered the reader an abbreviation that does not exist.
#:
#: The anchor is the `(=` , NOT the siglum alone. Several sigla are also real
#: SLP1 words — `ap` is the stem *ap-* "water", attested in this very store at
#: `apta` («от 2. {#ap#}») — so a bare allow-list would corrupt genuine Sanskrit.
#: Measured over the 11,603-entry pwg_ru store on 15-08-2026: 14 sites, every one
#: of the form `(=pw <headword> <n>)`. The other sigla are listed because the
#: cross-reference form is shared, not because they were observed.
_XREF_SIGLUM = re.compile(r'\(\s*=\s*(pw|pwg|pwk|mw|sch|nws|gra)(?![A-Za-z])')


def _s2i(chunk):
    """The raw SLP1 -> IAST char map, with no siglum handling."""
    return ''.join(cg._S2I.get(c, c) for c in chunk)


def slp1_iast(s):
    """SLP1 running text -> IAST (drop Vedic accent marks for readability).

    A `(=pw ...)` cross-reference siglum is carried through verbatim -- see
    `_XREF_SIGLUM`. Done by transliterating the surrounding text *piecewise*
    rather than by substituting a placeholder: a placeholder has to be a
    character the char map ignores, and any such choice is an invisible literal
    in source and a trap for the next editor. Slicing has no sentinel to collide
    with.
    """
    s = _ACCENT.sub('', s or '')
    out, last = [], 0
    for m in _XREF_SIGLUM.finditer(s):
        out.append(_s2i(s[last:m.start(1)]))
        out.append(m.group(1))            # the siglum, verbatim
        last = m.end(1)
    out.append(_s2i(s[last:]))
    return ''.join(out)


_CYR_VOWELS = 'аеёиоуыэюя'
_STRIP_MARKUP = re.compile(r'[{}<>#%]|\x01|\x02')


def _ab_display(token, lang, pre_ctx=''):
    """(visible, title) for one <ab> token, language-aware.

    DE/EN columns: visible = the original abbreviation as printed; title = its
    authoritative German/English expansion (pwg_ab), a straight tooltip.
    RU column: visible = the curated Russian equivalent when the token is in
    the editorial/cross-reference bucket (pwg_ab_ru.RU_MAP; MG's own examples,
    e.g. Bein.->эпит., s.u.->см.); grammatical-category tokens (Acc., caus.,
    aor., sg. ...) are DELIBERATELY kept as the international Latin siglum per
    MG's 10-07-2026 decision -- those just gain the same tooltip as DE/EN.

    `pre_ctx` = raw text immediately preceding this tag in the SAME field. Some
    already-translated cards paraphrase the abbreviation in the surrounding RU
    prose AND leave the tag (e.g. stored ru = "см. <ab>s. u.</ab> menā" -- the
    translator wrote "см." by hand, then left the tag) -- rendering our own
    "см." there too doubles it ("см. см."). If the RU_MAP text is already the
    last word before the tag, drop the redundant visible text (title/tooltip
    is kept off too -- there is nothing left to hang it on)."""
    tok = token.strip()
    r = pwg_ab.resolve(tok)
    title = ('%s — %s' % (r['de'], r['en'])) if r else None
    if lang == 'ru':
        vis, _ = pwg_ab_ru.display(tok)
        if vis != tok:
            pre = _STRIP_MARKUP.sub(' ', pre_ctx)
            pre = re.sub(r'\s+', ' ', pre).strip(' .').lower()
            if pre.endswith(vis.rstrip('.').lower()):
                return '', None
        return vis, title
    return tok, title


def _is_display(inner, lang, post_ctx=''):
    """<is> proper-name span: Cyrillicize only for the RU column (see
    iast_to_cyrillic.py -- DE/EN keep the IAST spelling untouched).

    `post_ctx` = the raw character(s) immediately following the closing tag.
    The translated store sometimes glues a bare Russian case-vowel directly
    onto the tag with no space (e.g. "<is>Vṛṣaṇaśva</is>а." for the genitive)
    -- since our transliteration of an a-stem name already ends in that same
    vowel ("Вришанашва"), the two would concatenate into a mis-declined
    double-vowel ("Вришанашваа"). When the transliteration ends in a Cyrillic
    vowel and the very next stored character is also one (no space between --
    i.e. a glued-on case ending), drop our trailing vowel so the store's own
    ending lands on the consonant stem instead, matching how these names were
    evidently declined by the translator."""
    if lang != 'ru':
        return inner
    cyr = i2c.name_for_ru_prose(inner)
    nxt = (post_ctx[:1] or '').lower()
    if cyr and cyr[-1].lower() in _CYR_VOWELS and nxt in _CYR_VOWELS:
        cyr = cyr[:-1]
    return cyr


def _render(text, mode, lang=None):
    """Render one stored field (de/ru/en) to `html` or `md`.

    Sanskrit LEXICAL spans ({#..#}) -> italic IAST in every language (headword/
    cited-form convention, deliberately unchanged — mirrors the mw_ru rule that
    Sanskrit forms are left untouched). <is> PROPER NAMES and <ab> EDITORIAL
    abbreviations are language-aware: `lang` ('de'/'ru'/'en') controls whether
    they get RU-specific treatment (Cyrillic name, Russian abbreviation) — see
    _ab_display/_is_display. Citations/abbrevs kept in a light wrapper;
    structural tags dropped. The two modes differ only in the emphasis/needed-
    escaping syntax."""
    if not text:
        return ''
    t = _PAGE.sub('', text)
    # XML/source metalanguage that must never reach the web (Cologne drops it too):
    #  ¦ (U+00A6) = lemma-terminator after the head-word; ⌊..⌋ hidden text.
    t = t.replace('¦', '')
    if lang == 'ru':
        t = pwg_ab_ru.drop_so_before_va(t)
    # H3152 A5 (MG review 5): in the NWS layer a Ṛgveda/Atharvaveda address often
    # stands in the running text with no <ls> around it, because csl-orig has
    # none — so there is nothing for the resolver to see. Wrap those here, BEFORE
    # citation rendering, so they travel the one normal code path. The wrapper is
    # a narrow whitelist that resolves every candidate before accepting it and
    # refuses the Paippalāda recension outright; the store is not touched.
    t = nwswrap.wrap_bare_citations(t)[0]
    if mode == 'html':
        # Convert the tags we KEEP into sentinel-wrapped tags first (LT/GT are
        # placeholder chars, unquoted class= so html.escape won't mangle them),
        # then strip leftover SOURCE structural tags (<div>, <sic/>, ...), then
        # html-escape the plain text, then restore our sentinels to real tags.
        # (The old generic <[^>]+> strip removed our own generated spans too.)
        # QT is a third sentinel, restored to a real `"` at the same point as
        # LT/GT. The e-text href carries `?id=…` and an `=` inside an UNQUOTED
        # attribute value is an HTML5 parse error, so that one attribute is
        # genuinely quoted instead of relying on tokenizer recovery.
        LT, GT, QT = '\x01', '\x02', '\x03'
        t = _SK.sub(lambda m: '%si class=sa%s%s%s/i%s' % (LT, GT, slp1_iast(m.group(1)), LT, GT), t)

        def _ls_html(m):
            # Resolved citation -> clickable <a class=ls href=..> (scan page);
            # unresolved -> plain <span class=ls> (kept dim so gaps stay visible).
            # Attribute values are left unquoted so the later html.escape (which
            # escapes " ' & < >) cannot mangle them; scan URLs contain none of the
            # quote/space chars that would require quoting.
            # Resolver always sees stored Latin `vis`; display may RU-substitute
            # ed. Bomb. (H2005) without touching the store or href input.
            vis = m.group(2).strip()
            n_attr = _N_ATTR.search(m.group(1) or '')
            n_attr = n_attr.group(1) if n_attr else None
            display = _ls_visible_display(vis, lang)
            url = _ls_href(m.group(1), vis)
            title = _ls_tooltip(m.group(1), vis)
            tattr = ' title=%s' % title.replace(' ', '\xa0') if title else ''
            # H3152 A4 (MG review 6a): one element, several addresses. Every
            # address becomes its own link, or — if any of them fails to resolve —
            # none does and the element renders exactly as it did before. A half
            # split reads as "the other place does not exist", which is the very
            # defect being fixed.
            loci = ls_split.resolve_loci('pwg', n_attr, vis)
            if loci:
                parts = []
                for text, href in loci:
                    # each address carries its OWN coordinate triple: a run of
                    # Mahābhārata addresses is a run of different verses, and one
                    # triple hung off the first would describe only that one
                    parts.append('%sa class=ls href=%s%s target=_blank '
                                 'rel=noopener%s%s%s/a%s%s'
                                 % (LT, href, tattr, GT,
                                    _ls_visible_display(text, lang), LT, GT,
                                    _mbh_triple_html(text, n_attr, LT, GT, QT, lang)))
                return ' '.join(parts)
            if url:
                # <a class=ls href=URL title=T target=_blank rel=noopener>DISPLAY</a>
                return ('%sa class=ls href=%s%s target=_blank rel=noopener%s%s%s/a%s%s'
                        % (LT, url, tattr, GT, display, LT, GT,
                           _mbh_triple_html(vis, n_attr, LT, GT, QT, lang)
                           or _etext_html(url, LT, GT, QT)))
            return '%sspan class=ls%s%s%s%s/span%s' % (LT, tattr, GT, display, LT, GT)
        t = _LS.sub(_ls_html, t)

        def _ab_html(m):
            vis, title = _ab_display(m.group(1), lang, m.string[:m.start()])
            if not vis:
                return ''  # deduped against a preceding hand-written RU paraphrase
            tattr = ' title=%s' % title.replace(' ', '\xa0') if title else ''
            return '%sspan class=ab%s%s%s%s/span%s' % (LT, tattr, GT, vis, LT, GT)
        t = _AB.sub(_ab_html, t)
        t = _LEX.sub(lambda m: '%sspan class=lex%s%s%s/span%s' % (LT, GT, m.group(1).strip(), LT, GT), t)
        t = _IS.sub(lambda m: '%si%s%s%s/i%s' % (
            LT, GT, _is_display(m.group(1), lang, m.string[m.end():m.end() + 2]), LT, GT), t)
        t = _HOM.sub(lambda m: '%sb%s%s%s/b%s' % (LT, GT, m.group(1), LT, GT), t)
        t = _GL.sub(lambda m: m.group(1), t)
        t = _TAG.sub('', t)               # drop leftover source structural tags
        t = html.escape(t)                # escape &,<,> in the remaining plain text
        t = t.replace('\n', '<br>')       # real <br> (added after escape)
        t = t.replace(LT, '<').replace(GT, '>').replace(QT, '"')  # restore our kept tags
        # NOTE: title=... attributes are intentionally left UNQUOTED (matching
        # href=/class= elsewhere in this renderer) with internal spaces shielded
        # as U+00A0 (renders identically to a normal space in the tooltip) —
        # do NOT unshield back to ' ' here, a literal space would split an
        # unquoted attribute into bogus extra tokens.
    else:  # md
        t = _SK.sub(lambda m: '*%s*' % slp1_iast(m.group(1)), t)
        t = _GL.sub(lambda m: m.group(1), t)

        def _ls_md(m):
            vis = m.group(2).strip()
            n_attr = _N_ATTR.search(m.group(1) or '')
            n_attr = n_attr.group(1) if n_attr else None
            display = _ls_visible_display(vis, lang)
            url = _ls_href(m.group(1), vis)
            # H3152: the md surface gets the same multi-address split as html —
            # `reglue/<key1>.md` is a reading surface too (PLAN decision 2), and a
            # second code path is how the two would drift.
            loci = ls_split.resolve_loci('pwg', n_attr, vis)
            if loci:
                return ' '.join(
                    '[%s](%s)%s' % (_ls_visible_display(lt, lang), h,
                                    _mbh_triple_md(lt, n_attr, lang))
                    for lt, h in loci)
            if not url:
                return '[%s]' % display
            # Carry the Spr. (II) full-text enrichment (H1307) into the md link
            # title so the md surface has parity with the html tooltip; other
            # citations stay a plain link to keep the md output unchanged.
            rich = spr.tooltip(m.group(1), vis)
            if rich:
                return ('[%s](%s "%s")%s' % (display, url, rich.replace('"', "'"),
                                             _mbh_triple_md(vis, n_attr, lang)))
            return '[%s](%s)%s' % (display, url, _mbh_triple_md(vis, n_attr, lang))
        t = _LS.sub(_ls_md, t)
        t = _AB.sub(lambda m: _ab_display(m.group(1), lang, m.string[:m.start()])[0], t)
        t = _LEX.sub(lambda m: '_%s_' % m.group(1).strip(), t)
        t = _IS.sub(lambda m: _is_display(m.group(1), lang, m.string[m.end():m.end() + 2]), t)
        t = _HOM.sub(lambda m: '**%s**' % m.group(1), t)
        t = _TAG.sub('', t)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    return t.strip()


_A_LS = re.compile(r'<a class=ls href=(\S+) target')   # resolved citation link
_SPAN_LS = re.compile(r'<span class=ls>')              # unresolved citation


def ls_stats(de_html_list):
    """Count citations across a root's DE (source) senses: total <ls>, how many
    are linked, and the scan/HTML split. RU/EN mirror the same citations, so the
    DE surface is the authoritative reference set."""
    tot = lnk = scan = html = 0
    for h in de_html_list:
        for m in _A_LS.finditer(h or ''):
            tot += 1
            lnk += 1
            t = lsr.link_type(m.group(1))
            if t == 'scan':
                scan += 1
            elif t == 'html':
                html += 1
        tot += len(_SPAN_LS.findall(h or ''))
    return {'ls': tot, 'ls_linked': lnk, 'ls_scan': scan, 'ls_html': html}


def ab_frequency(model):
    """Corpus-wide <ab> token frequency, from the DE (source) senses -- the
    authoritative reference set (RU/EN mirror the same abbreviations; same
    convention as ls_stats above). One row per distinct token: count, roots it
    appears in, the authoritative DE/EN expansion (pwg_ab), whether the RU
    column translates it (pwg_ab_ru.RU_MAP) or keeps it as international Latin,
    and the RU display text. Powers the abbreviations.html dashboard."""
    freq = collections.Counter()
    roots_of = collections.defaultdict(set)
    for r in model:
        for sc in r['subcards']:
            for s in sc['senses']:
                for tok in _AB.findall(s.get('de_raw') or ''):
                    tok = tok.strip()
                    freq[tok] += 1
                    roots_of[tok].add(r['root'])
    rows = []
    for tok, count in freq.most_common():
        res = pwg_ab.resolve(tok)
        ru_vis = pwg_ab_ru.RU_MAP.get(tok)
        rows.append({
            'token': tok, 'count': count, 'n_roots': len(roots_of[tok]),
            'de': res['de'] if res else None, 'en': res['en'] if res else None,
            'resolved': bool(res), 'ru_display': ru_vis,
            'bucket': 'translated' if ru_vis else ('latin' if res else 'unresolved'),
        })
    return rows


def _safe(s):
    """URL-/filename-safe slug for a root (matches the roots/<safe>.js convention)."""
    return re.sub(r'[^A-Za-z0-9_.~-]', '_', s or '')


# Fixed case order for the government chips (retrieval oriented): the N2 ask is
# "one click -> all Instr.-governing cards", so Instr. leads.
GOV_CASE_ORDER = ('instr', 'loc', 'gen', 'acc', 'dat', 'abl')
GOV_CASE_LABEL = {'instr': 'Instr.', 'loc': 'Loc.', 'gen': 'Gen.',
                  'acc': 'Acc.', 'dat': 'Dat.', 'abl': 'Abl.'}


def government_index(model):
    """Per-sense case-government (Rektion) rows for the government.html retrieval
    surface (H1308). Reuses ``government_census.extract_government`` over the DE
    (source) sense text — the same authoritative reference set ``ab_frequency`` and
    ``ls_stats`` read (RU/EN mirror the same government markers). One row per
    (subcard, sense) that governs >=1 CORE case (acc/loc/instr/gen/dat/abl);
    nom/voc-only citation-form notes are excluded by the extractor. Marker spans are
    rendered through ``_render`` so the page shows the tooltip'd ``<span class=ab>``,
    never raw ``<ab>`` markup. The extractor is case-insensitive, so BOTH the PWG
    lowercase stratum (``(<ab>instr.</ab>)``) and the PW ``zz_pw*`` capitalized
    stratum (``(<ab>Instr.</ab>)``) are captured (the N2 card vas~~h0_zz_pw00|samava
    lives in the latter)."""
    rows = []
    for r in model:
        for sc in r['subcards']:
            for s in sc['senses']:
                hits = govc.extract_government(s.get('de_raw'))
                if not hits:
                    continue
                cases = sorted({c for h in hits for c in h['cases'] if c in govc.GOV_CASES})
                if not cases:
                    continue
                markers = [{
                    'cases': [c for c in h['cases'] if c in govc.GOV_CASES],
                    'kind': h['kind'], 'variation': h['variation'],
                    'span_html': _render(h['span'], 'html', 'de'),
                } for h in hits]
                rows.append({
                    'root': r['root'], 'safe': _safe(r['root']), 'iast': r['iast'],
                    'key': sc['key'], 'sub_iast': sc['iast'] or sc['h'] or sc['key'],
                    'tag': str(s['tag']), 'sense_html': s['de_html'],
                    'cases': cases, 'has_variation': any(h['variation'] for h in hits),
                    'markers': markers,
                })
    return rows


def government_meta(rows):
    """Coverage numbers for the government.html banner — the FLOOR the extractor
    reaches — plus the raw ``pwg.txt`` CEILING read from the frozen census sidecar
    (H778 ``census_stats.json``), so the banner states floor-vs-ceiling honestly.
    All numbers computed, never hand-typed."""
    per_case = collections.Counter()
    for row in rows:
        for c in row['cases']:
            per_case[c] += 1                 # one count per row governing that case
    meta = {
        'rows': len(rows),
        'markers': sum(len(r['markers']) for r in rows),
        'lemmas': len({r['root'] for r in rows}),
        'variation_rows': sum(1 for r in rows if r['has_variation']),
        'per_case': {c: per_case.get(c, 0) for c in GOV_CASE_ORDER},
    }
    # Raw pwg.txt ceiling + provenance from the frozen census sidecar.
    try:
        sc = json.load(open(os.path.join(SRC, 'census_stats.json'), encoding='utf-8'))
        cen = sc.get('census', {})
        kinds = cen.get('kinds', {})
        meta['ceiling_markers'] = sum(n for k, n in kinds.items() if k != 'paren-nongov')
        meta['ceiling_entries'] = cen.get('entries_with')
        meta['ceiling_units'] = cen.get('units_with')
        meta['census_generated'] = sc.get('generated')
    except Exception:
        meta['ceiling_markers'] = meta['ceiling_entries'] = None
        meta['ceiling_units'] = meta['census_generated'] = None
    return meta


def _root_of(key1):
    return (key1 or '').split('~~')[0]


def load_ru():
    """root -> ordered list of (subcard, h, iast, tag, de, ru, dcs, extra)."""
    roots = {}
    with open(RU_STORE, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            root = _root_of(r.get('key1') or r.get('subcard'))
            roots.setdefault(root, []).append(r)
    return roots


def _norm(s):
    """Whitespace-insensitive key for joining RU `de` to EN `german` (same source text)."""
    return re.sub(r'\s+', '', s or '')


def load_en(root):
    """Return two EN indices for a root, both keyed within the sub-card:
      by_text[(subcard, norm(german))] -> english   (primary; de==german join)
      by_tag[(subcard, tag)]           -> english   (fallback)
    The German source is identical in the RU and EN stores, so the text join is
    far more reliable than the tag join (RU sense_tag != EN tag conventions)."""
    fp = os.path.join(REPO, 'wf_output.en.%s.json' % root)
    if not os.path.exists(fp):
        return {}, {}
    by_text, by_tag = {}, {}
    for e in json.load(open(fp, encoding='utf-8')).get('results') or []:
        c = e.get('card')
        if not c:
            continue
        for i, s in enumerate(rec_senses(c)):
            if not s.get('english'):
                continue
            tag = str(s.get('tag') if s.get('tag') is not None else i)
            by_tag.setdefault((e['key'], tag), s['english'])
            if s.get('german'):
                by_text.setdefault((e['key'], _norm(s['german'])), s['english'])
    return by_text, by_tag


def rec_senses(card):
    for rec in (card.get('records') or []):
        for s in (rec.get('senses') or []):
            yield s


def dcs_count(dcs):
    if isinstance(dcs, dict):
        return dcs.get('count')
    return None


def load_en_full(root):
    """EN store as ordered structure: (selected_key_order, {subcard: {iast,h,senses:[{tag,german,english}]}})."""
    fp = os.path.join(REPO, 'wf_output.en.%s.json' % root)
    if not os.path.exists(fp):
        return [], {}
    d = json.load(open(fp, encoding='utf-8'))
    by_sub = {}
    for e in d['results']:
        c = e.get('card')
        if not c:
            continue
        rec0 = (c.get('records') or [{}])[0]
        senses = []
        for i, s in enumerate(rec_senses(c)):
            senses.append({'tag': str(s.get('tag') if s.get('tag') is not None else i),
                           'german': s.get('german') or '', 'english': s.get('english') or ''})
        by_sub[e['key']] = {'iast': c.get('iast') or '', 'h': rec0.get('h') or '', 'senses': senses}
    return list(d['meta'].get('selected_keys') or []), by_sub


def make_sense(tag, de, ru, en, dcs, src):
    return {
        'tag': str(tag), 'has_ru': bool(ru), 'has_en': bool(en),
        'de_raw': de or '',   # raw DE source (keeps <ls n=..>); not emitted, used for citation analysis
        'de_html': _render(de, 'html', 'de'), 'ru_html': _render(ru, 'html', 'ru'), 'en_html': _render(en, 'html', 'en'),
        'de_md': _render(de, 'md', 'de'), 'ru_md': _render(ru, 'md', 'ru'), 'en_md': _render(en, 'md', 'en'),
        'dcs': dcs_count(dcs), 'src': src or '',
    }


def build_model():
    """UNION spine: every EN sub-card/sense (the full per-root set) with RU attached
    where present, plus any RU-only sub-cards/senses appended. So EN-complete roots
    (e.g. gam, 127 sub-cards) show fully even where RU is partial, and the gap is
    visible per sense (has_ru / has_en)."""
    ru = load_ru()
    en_files = {os.path.basename(f).replace('wf_output.en.', '').replace('.json', '')
                for f in glob.glob(os.path.join(REPO, 'wf_output.en.*.json'))}
    model = []
    for root in sorted(set(ru) | en_files, key=lambda s: slp1_iast(s).lower()):
        ru_rows = ru.get(root, [])
        ru_by_sub = {}
        for r in ru_rows:
            ru_by_sub.setdefault(r.get('subcard') or r.get('key1'), []).append(r)
        ru_bytext, ru_bytag = {}, {}
        for sub, rows in ru_by_sub.items():
            for i, r in enumerate(rows):
                ru_bytext.setdefault((sub, _norm(r.get('de'))), r)
                tg = str(r.get('sense_tag') if r.get('sense_tag') is not None else i)
                ru_bytag.setdefault((sub, tg), r)
        en_order, en_by_sub = load_en_full(root)
        sub_order = list(en_order)
        seen = set(sub_order)
        for r in ru_rows:
            sub = r.get('subcard') or r.get('key1')
            if sub not in seen:
                sub_order.append(sub)
                seen.add(sub)
        subcards = []
        n_sense = n_ru = n_en = 0
        for sub in sub_order:
            en_entry = en_by_sub.get(sub)
            en_senses = en_entry['senses'] if en_entry else []
            ru_sub_rows = ru_by_sub.get(sub, [])
            used = set()
            senses = []
            for i, es in enumerate(en_senses):
                rrow = (ru_bytext.get((sub, _norm(es['german'])))
                        or ru_bytag.get((sub, es['tag'])))
                if rrow is not None:
                    used.add(id(rrow))
                senses.append(make_sense(
                    tag=es['tag'], de=(rrow.get('de') if rrow else es['german']),
                    ru=(rrow.get('ru') if rrow else None), en=es['english'],
                    dcs=(rrow.get('dcs_freq') if rrow else None),
                    src=(rrow.get('source_type') if rrow else '')))
            for i, r in enumerate(ru_sub_rows):
                if id(r) in used:
                    continue
                senses.append(make_sense(
                    tag=(r.get('sense_tag') if r.get('sense_tag') is not None else i),
                    de=r.get('de'), ru=r.get('ru'), en=None,
                    dcs=r.get('dcs_freq'), src=r.get('source_type')))
            if not senses:
                continue
            # Grammatical head block (tag 'header'/'head') is the entry preamble
            # (√root, Dhātup. reference, tense stems) and must LEAD the sub-card,
            # even when the source store lists it after sense 1 (the bug that made
            # e.g. bandh open on sense 1). Stable sort keeps all other senses in
            # their original order.
            senses.sort(key=lambda s: 0 if str(s['tag']).lower() in ('header', 'head') else 1)
            ru0 = ru_sub_rows[0] if ru_sub_rows else None
            iast = (ru0.get('iast') if ru0 else '') or (en_entry.get('iast') if en_entry else '') or ''
            h = (ru0.get('h') if ru0 else '') or (en_entry.get('h') if en_entry else '') or ''
            for s in senses:
                n_sense += 1
                n_ru += 1 if s['has_ru'] else 0
                n_en += 1 if s['has_en'] else 0
            subcards.append({'key': sub, 'h': h, 'iast': iast, 'senses': senses})
        st = ls_stats([s['de_html'] for sc in subcards for s in sc['senses']])
        model.append({
            'root': root, 'iast': slp1_iast(root),
            'en_available': bool(en_by_sub), 'ru_available': bool(ru_rows),
            'n_subcards': len(subcards), 'n_senses': n_sense,
            'n_ru_senses': n_ru, 'n_en_senses': n_en,
            'ls': st['ls'], 'ls_linked': st['ls_linked'],
            'ls_scan': st['ls_scan'], 'ls_html': st['ls_html'],
            'subcards': subcards,
        })
    return model


# ---------------- markdown emitters ----------------
def sense_md(s, with_en):
    # The grammatical head block carries no sense number, so drop the "N)" chip.
    lead = '' if str(s['tag']).lower() in ('header', 'head') else '**%s)** ' % s['tag']
    out = ['', '%s%s' % (lead, s['de_md'])]
    if s['ru_md']:
        out.append('')
        out.append('- **RU:** %s' % s['ru_md'])
    if with_en and s['en_md']:
        out.append('- **EN:** %s' % s['en_md'])
    badge = []
    if s['dcs'] is not None:
        badge.append('DCS %s' % s['dcs'])
    if s['src']:
        badge.append(s['src'])
    if badge:
        out.append('  <sub>%s</sub>' % ' · '.join(badge))
    return '\n'.join(out)


def subcard_md(sub):
    head = sub['iast'] or slp1_iast(sub['h']) or sub['key']
    lines = ['## %s' % head, '', '`%s`' % sub['key'], '']
    for s in sub['senses']:
        lines.append(sense_md(s, with_en=True))
    return '\n'.join(lines) + '\n'


def _pwg_scan(colnum):
    return ('https://sanskrit-lexicon.uni-koeln.de/scans/PWGScan/2020/'
            'web/webtc/servepdf.php?page=%d' % int(colnum))


def load_colocation(model_roots):
    """PWG print co-location by PRINTED LEAF: for each article root, the physical
    page(s) it sits on — BOTH columns of the leaf (Böhtlingk-Roth prints two
    columns per page) — read from the committed src/pwg_columns.tsv (H429).

    Returns {root_slp1: [ {leaf, vol, cols:[{col, side, scan, words:[...] }]} ]},
    side 'L' (column 2P-1) / 'R' (column 2P), P = ceil(colnum/2). Each word:
    {iast, root, linked, self} — `linked` = a translated article (clickable
    in-site); non-linked non-self words link out to the kosha co-location browser
    (built by the JS render). `self` = the article's own entry, highlighted, in
    printed order."""
    cols_path = os.path.join(SRC, 'pwg_columns.tsv')
    if not os.path.exists(cols_path):
        sys.stderr.write('  [coloc] %s absent — run pwg_page_index.py first; '
                         'skipping co-location\n' % cols_path)
        return {}
    col_words = {}   # 'V-CCCC' -> [(Lid, headword_slp1), ...] in printed order
    hw_cols = {}     # headword_slp1 -> [columns it starts in], first-seen order
    with open(cols_path, encoding='utf-8') as f:
        next(f, None)  # header row
        for line in f:
            parts = line.rstrip('\n').split('\t')
            if len(parts) < 6:
                continue
            column, _vol, _page, _n, lids, heads = parts[:6]
            pairs = list(zip(lids.split(','), [h.strip() for h in heads.split(', ')]))
            col_words[column] = pairs
            for _lid, h in pairs:
                hw_cols.setdefault(h, [])
                if column not in hw_cols[h]:
                    hw_cols[h].append(column)

    coloc = {}
    for root in model_roots:
        touched = hw_cols.get(root)
        if not touched:
            continue

        def words_of(column):
            out = []
            for _lid, hw in col_words.get(column, []):
                out.append({'iast': slp1_iast(hw), 'root': hw,
                            'linked': hw in model_roots and hw != root,
                            'self': hw == root})
            return out

        leaves, seen = [], set()
        for column in touched:
            vol, colnum = column.split('-')
            vol, colnum = int(vol), int(colnum)
            leaf = (colnum + 1) // 2            # physical leaf within the volume
            key = (vol, leaf)
            if key in seen:
                continue
            seen.add(key)
            left_n, right_n = 2 * leaf - 1, 2 * leaf   # the leaf's two columns
            cols = []
            for cn, side in ((left_n, 'L'), (right_n, 'R')):
                ckey = '%d-%04d' % (vol, cn)
                cols.append({'col': ckey, 'side': side, 'scan': _pwg_scan(cn),
                             'words': words_of(ckey)})
            leaves.append({'leaf': leaf, 'vol': vol, 'cols': cols})
        coloc[root] = leaves
    return coloc


def root_md(r):
    lines = ['# %s' % r['iast'], '',
             '_PWG article — %d sub-card(s), %d sense(s) · RU %d/%d · EN %d/%d_' % (
                 r['n_subcards'], r['n_senses'],
                 r['n_ru_senses'], r['n_senses'], r['n_en_senses'], r['n_senses']),
             '']
    for sub in r['subcards']:
        lines.append(subcard_md(sub))
    return '\n'.join(lines)


# ---------------- html emitter ----------------
INDEX_HTML = r"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PWG — переводы статей (RU / EN)</title>
<style>
:root{--bg:#fff;--fg:#1a1a1a;--mut:#6a6a6a;--line:#e4e4e4;--accent:#7a1f1f;--sa:#0b5;--card:#fafafa}
@media(prefers-color-scheme:dark){:root{--bg:#161616;--fg:#e8e8e8;--mut:#9a9a9a;--line:#333;--accent:#e6928a;--sa:#7ddda0;--card:#1e1e1e}}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif;color:var(--fg);background:var(--bg)}
#wrap{display:flex;min-height:100vh}
#side{width:250px;border-right:1px solid var(--line);padding:10px;overflow-y:auto;height:100vh;position:sticky;top:0}
#side h1{font-size:15px;margin:4px 6px 8px}
#q{width:100%;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);margin-bottom:8px}
.rlink{display:flex;justify-content:space-between;gap:6px;padding:4px 8px;border-radius:6px;cursor:pointer;font-size:14px}
.rlink:hover{background:var(--card)}.rlink.active{background:var(--accent);color:#fff}
.rlink .en{font-size:11px;color:var(--mut)}.rlink.active .en{color:#fff}
.cov{font-size:10px;color:var(--mut)}.cov.low{color:#c46b00;font-weight:600}
.rlink.active .cov,.rlink.active .cov.low{color:#ffd9a8}
#main{flex:1;padding:20px 28px;max-width:900px}
.iast{font-style:italic}
h2.root{font-size:26px;margin:0 0 2px}.meta{color:var(--mut);font-size:13px;margin-bottom:14px}
#arthead{position:relative}
.lsstats{position:absolute;top:0;right:0;text-align:right;font-size:12px;line-height:1.4;max-width:48%}
.lsstats .lsn{color:var(--fg)}.lsstats .lsn b{color:var(--accent)}
.lsstats .lssub{color:var(--mut);font-size:11px}
@media(max-width:620px){.lsstats{position:static;text-align:left;max-width:none;margin-bottom:8px}}
.tabs{display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-bottom:16px}
.tabs .tab{border:0;border-right:1px solid var(--line);background:var(--bg);color:var(--fg);padding:6px 16px;cursor:pointer;font-size:14px}
.tabs .tab:last-child{border-right:0}
.tabs .tab.on{background:var(--accent);color:#fff}
.sub{margin:18px 0;padding-bottom:6px;border-bottom:1px solid var(--line)}
.sub h3{margin:0 0 2px;font-size:19px}.sub .k{color:var(--mut);font-size:12px;font-family:ui-monospace,monospace}
.sense{margin:12px 0;padding:10px 12px;background:var(--card);border-radius:8px}
.tag{font-weight:700;color:var(--accent);margin-right:4px}
.de{margin-bottom:6px}.tr{padding-top:6px;margin-top:6px;border-top:1px dashed var(--line)}
.lbl{font-size:10px;letter-spacing:.05em;color:#fff;background:var(--mut);border-radius:3px;padding:0 5px;text-transform:uppercase;margin-right:6px;vertical-align:1px}
i.sa{font-style:italic;color:var(--sa)}
.ls{color:var(--mut);font-size:.92em}
.ls[title]{cursor:help;border-bottom:1px dotted var(--mut)}
a.ls{color:var(--accent);font-size:.92em;text-decoration:none;border-bottom:1px dotted var(--accent)}
a.ls:hover{text-decoration:underline;border-bottom-color:transparent}
.ab{font-style:italic;color:var(--mut);cursor:help;border-bottom:1px dotted var(--mut)}.lex{font-variant:small-caps;color:var(--mut)}
.badges{margin-top:6px}.badge{display:inline-block;font-size:11px;color:var(--mut);border:1px solid var(--line);border-radius:10px;padding:0 7px;margin-right:5px}
.na{color:var(--mut);font-style:italic}
/* language switch: show German always as reference in ru/en; German-only in de mode */
#artbody.lang-ru .tr.en{display:none}
#artbody.lang-en .tr.ru{display:none}
#artbody.lang-de .tr{display:none}
#artbody.lang-de .de{font-size:16px}
#artbody:not(.lang-de) .de{color:var(--mut)}   /* dim the source when a translation is primary */
#artbody:not(.lang-de) .de i.sa{color:var(--sa)}
.coloc{margin:26px 0 8px;padding:14px 16px;background:var(--card);border:1px solid var(--line);border-radius:10px}
.coloc h4{margin:0 0 4px;font-size:15px}
.coloc .hint{color:var(--mut);font-size:12px;margin-bottom:10px}
.coloc .hint a{color:var(--accent)}
.leaf{margin:12px 0;padding-top:8px;border-top:1px solid var(--line)}
.leaf .llab{font-size:12px;color:var(--mut);margin-bottom:6px}
.leaf .llab b{color:var(--fg)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(max-width:620px){.pair{grid-template-columns:1fr}}
.colcol{border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.colcol .clab{font-size:12px;color:var(--mut);font-family:ui-monospace,monospace}
.colcol .side{font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:#fff;background:var(--mut);border-radius:3px;padding:0 5px;margin-left:5px}
.colcol a.scan{color:var(--accent);font-size:12px;text-decoration:none;border-bottom:1px dotted var(--accent);margin-left:6px}
.colcol a.scan:hover{border-bottom-color:transparent}
.cwords{margin-top:6px;display:flex;flex-wrap:wrap;gap:5px}
.cw{font-style:italic;font-size:13px;padding:1px 8px;border:1px solid var(--line);border-radius:11px;color:var(--fg);white-space:nowrap;text-decoration:none;cursor:pointer}
.cw:hover{background:var(--accent);color:#fff;border-color:var(--accent)}
.cw.lnk{color:var(--accent);border-color:var(--accent);font-weight:500}
.cw.self{background:var(--accent);color:#fff;border-color:var(--accent);font-weight:600}
.cw.empty{color:var(--mut);font-style:italic;border:0;cursor:default}
.cw.empty:hover{background:none;color:var(--mut)}
/* PERF (secondary): skip layout/paint of off-screen blocks so a big article
   (e.g. chid: 32 subcards, 154 senses, ~66000px tall) doesn't lay its whole
   subtree out at once. Clean A/B on chid, full render+forced-layout: ~370ms ->
   ~140ms cold (~2.6x); helps more on slow devices. NOTE the dominant cost is
   NOT render (~35-370ms) but the per-article network fetch of roots/<safe>.js
   (~1s cold, up to several seconds on a slow link/cold CDN) — that is what the
   hover-prefetch below addresses, and it is the real fix for the "Загрузка…"
   wait. contain-intrinsic-size keeps the scrollbar stable. */
.sub,.sense,.leaf{content-visibility:auto;contain-intrinsic-size:auto 320px}
</style></head><body><div id="wrap">
<nav id="side"><h1>PWG статьи</h1><a href="abbreviations.html" style="display:block;font-size:12px;color:var(--mut);margin:-4px 0 2px 6px">📖 словарь сокращений</a><a href="government.html" style="display:block;font-size:12px;color:var(--mut);margin:0 0 10px 6px">⚖ управление (Rektion)</a><input id="q" placeholder="фильтр корней…"><div id="list"></div></nav>
<main id="main"><div id="arthead"></div><div id="artbody" class="lang-ru"><p class="na">Загрузка…</p></div></main></div>
<script src="articles.js"></script>
<script>
var A=window.ARTICLES||{roots:[]}, lang='ru', cur=null;
var list=document.getElementById('list'), q=document.getElementById('q');
var arthead=document.getElementById('arthead'), artbody=document.getElementById('artbody');
function esc(x){return x==null?'':(''+x);}
// PERF: warm a root's data file on hover, so the click->render step has it in
// HTTP cache already (the ~350ms fetch happens while the cursor travels to the
// click). renderRoot() guards on window.ROOT[root] and won't double-render.
var _pf={};
function prefetchRoot(r){ if(_pf[r.safe]||(window.ROOT||{})[r.root])return; _pf[r.safe]=1;
 var sc=document.createElement('script'); sc.src='roots/'+r.safe+'.js'; document.head.appendChild(sc); }
function renderList(f){list.innerHTML='';A.roots.filter(function(r){return !f||r.iast.toLowerCase().indexOf(f)>=0||r.root.toLowerCase().indexOf(f)>=0;}).forEach(function(r){
 var d=document.createElement('div');d.className='rlink'+(cur===r.root?' active':'');
 var ruf=r.n_senses?Math.round(100*r.n_ru_senses/r.n_senses):0;
 d.innerHTML='<span class="iast">'+r.iast+'</span><span class="en" title="senses; RU / EN coverage">'+r.n_senses+' <span class="cov'+(ruf<100?' low':'')+'">RU'+ruf+'%</span></span>';
 d.onmouseenter=function(){prefetchRoot(r);};
 d.onclick=function(){cur=r.root;renderList(q.value.toLowerCase());renderRoot(r);};list.appendChild(d);});}
// Language is a CSS class on #artbody (lang-de|lang-ru|lang-en). All three blocks
// are always in the DOM; the class shows/hides them, so switching cannot silently no-op.
function applyLang(){
 artbody.className='lang-'+lang;
 var t=document.querySelectorAll('.tab');for(var i=0;i<t.length;i++){t[i].classList.toggle('on',t[i].getAttribute('data-lang')===lang);}
}
function trBlock(cls,label,txt){
 return '<div class="tr '+cls+'"><span class="lbl">'+label+'</span>'+(txt?txt:'<span class="na">— нет / n/a —</span>')+'</div>';
}
function renderBody(r){
 var subs=(window.ROOT||{})[r.root]||[]; var h='';
 subs.forEach(function(sub){
  h+='<div class="sub"><h3 class="iast">'+esc(sub.iast||sub.h||sub.key)+'</h3><div class="k">'+esc(sub.key)+'</div></div>';
  sub.senses.forEach(function(s){
   var b='';if(s.dcs!=null)b+='<span class="badge">DCS '+s.dcs+'</span>';if(s.src)b+='<span class="badge">'+s.src+'</span>';
   var tg=(s.tag==='header'||s.tag==='head')?'':'<span class="tag">'+esc(s.tag)+')</span>';
   h+='<div class="sense">'
    +'<div class="de">'+tg+'<span class="lbl">DE</span>'+esc(s.de_html)+'</div>'
    +trBlock('ru','RU',s.ru_html)+trBlock('en','EN',s.en_html)
    +(b?'<div class="badges">'+b+'</div>':'')+'</div>';
  });
 });
 artbody.innerHTML=(h||'<p class="na">нет данных</p>')+colocHtml(r.root); applyLang();
}
// Print co-location by LEAF: the printed page (two columns) this article sits on.
var KOSHA_COLOC='https://gasyoun.github.io/kosha/colocation/';
function koshaHref(col,slp1){return KOSHA_COLOC+'#pwg/'+encodeURIComponent(col)+'?w='+encodeURIComponent(slp1);}
function colWords(c){
 if(!c.words.length)return '<div class="cwords"><span class="cw empty">— здесь ни одна статья не начинается —</span></div>';
 var h='<div class="cwords">';
 c.words.forEach(function(w){
  if(w.self){h+='<span class="cw self">'+esc(w.iast)+'</span>';}
  else if(w.linked){h+='<span class="cw lnk" data-root="'+esc(w.root)+'">'+esc(w.iast)+'</span>';}
  else{h+='<a class="cw" href="'+koshaHref(c.col,w.root)+'" target="_blank" rel="noopener" title="открыть в словаре kosha">'+esc(w.iast)+'</a>';}
 });
 return h+'</div>';
}
function colBox(c){
 return '<div class="colcol"><span class="clab">'+esc(c.col)
  +' <span class="side">'+(c.side==='L'?'левая колонка':'правая колонка')+'</span></span>'
  +'<a class="scan" href="'+esc(c.scan)+'" target="_blank" rel="noopener">🖼 скан</a>'
  +colWords(c);
}
function colocHtml(root){
 var leaves=(window.COLOC||{})[root]||[]; if(!leaves.length)return '';
 var h='<div class="coloc"><h4>🖇 На том же печатном листе PWG</h4>'
  +'<div class="hint">Печатный словарь Бётлингка–Рота набран в <b>две колонки на страницу</b>; ниже — весь лист (левая + правая колонка). '
  +'Красным — уже переведённые статьи (открываются здесь), остальные ведут в '
  +'<a href="'+KOSHA_COLOC+'" target="_blank" rel="noopener">листалку колонок kosha</a>. '
  +'Оговорка: в источнике есть номера <i>колонок</i>, но не книжной страницы, поэтому лево/право <i>колонки</i> точны, а recto/verso листа не выводимы.</div>';
 leaves.forEach(function(lf){
  h+='<div class="leaf"><div class="llab">Печатный лист · том <b>'+esc(lf.vol)+'</b>, лист <b>'+esc(lf.leaf)+'</b> (колонки '+esc(lf.cols[0].col)+' + '+esc(lf.cols[1].col)+')</div>'
   +'<div class="pair">'+colBox(lf.cols[0])+colBox(lf.cols[1])+'</div></div>';
 });
 return h+'</div>';
}
function renderRoot(r){
 cur=r.root;
 var ls=r.ls||0, lsp=ls?Math.round(100*r.ls_linked/ls):0, lsu=ls-(r.ls_linked||0);
 var stats=ls?('<div class="lsstats"><div class="lsn"><b>'+ls+'</b> цитат · <b>'+lsp+'%</b> со ссылками</div>'
  +'<div class="lssub">🖼 сканы '+(r.ls_scan||0)+' · 📄 HTML '+(r.ls_html||0)+' · ✗ без ссылки '+lsu+'</div></div>'):'';
 arthead.innerHTML=stats+'<h2 class="root iast">'+r.iast+'</h2>'
  +'<div class="meta">PWG-статья · '+r.n_subcards+' под-карт., '+r.n_senses+' знач.'
  +' · <b>RU '+r.n_ru_senses+'/'+r.n_senses+'</b> · EN '+r.n_en_senses+'/'+r.n_senses
  +(r.n_ru_senses<r.n_senses?' <span class="cov low">RU неполный</span>':'')+'</div>'
  +'<div class="tabs">'
  +'<button class="tab" data-lang="de">Deutsch (оригинал)</button>'
  +'<button class="tab" data-lang="ru">Русский</button>'
  +'<button class="tab" data-lang="en">English</button></div>';
 // lazy-load this root's data (window.ROOT[root]) via <script src> — works from file:// too
 if((window.ROOT||{})[r.root]){renderBody(r);return;}
 artbody.innerHTML='<p class="na">Загрузка…</p>';
 var sc=document.createElement('script'); sc.src='roots/'+r.safe+'.js';
 sc.onload=function(){ if(cur===r.root) renderBody(r); };
 sc.onerror=function(){ if(cur===r.root) artbody.innerHTML='<p class="na">ошибка загрузки</p>'; };
 document.head.appendChild(sc);
}
// delegated tab handler (survives per-root re-render)
document.getElementById('main').addEventListener('click',function(e){
 var cw=e.target.closest?e.target.closest('.cw.lnk'):null;
 if(cw){var rt=cw.getAttribute('data-root');for(var i=0;i<A.roots.length;i++){if(A.roots[i].root===rt){cur=rt;renderList(q.value.toLowerCase());renderRoot(A.roots[i]);window.scrollTo(0,0);return;}}return;}
 var b=e.target.closest?e.target.closest('.tab'):null;if(!b)return;lang=b.getAttribute('data-lang');applyLang();
});
q.oninput=function(){renderList(q.value.toLowerCase());};
// Deep-link: government.html / abbreviations.html open a full entry via
// index.html#g=<safe> (H1308 V4 — clickable full-entry links). Fall back to the
// first root when the hash is absent or names no known root.
function rootByHash(){
 var m=(location.hash||'').match(/^#g=(.+)$/); if(!m)return null;
 var safe=decodeURIComponent(m[1]);
 for(var i=0;i<A.roots.length;i++){if(A.roots[i].safe===safe||A.roots[i].root===safe)return A.roots[i];}
 return null;
}
function openHash(){var r=rootByHash(); if(r){cur=r.root;renderList(q.value.toLowerCase());renderRoot(r);window.scrollTo(0,0);}}
window.addEventListener('hashchange',openHash);
renderList('');
if(A.roots.length){var start=rootByHash()||A.roots[0];cur=start.root;renderList('');renderRoot(start);}
</script></body></html>
"""


ABBREV_HTML = r"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PWG — словарь сокращений</title>
<style>
:root{--bg:#fff;--fg:#1a1a1a;--mut:#6a6a6a;--line:#e4e4e4;--accent:#7a1f1f;--card:#fafafa}
@media(prefers-color-scheme:dark){:root{--bg:#161616;--fg:#e8e8e8;--mut:#9a9a9a;--line:#333;--accent:#e6928a;--card:#1e1e1e}}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif;color:var(--fg);background:var(--bg)}
#wrap{max-width:1000px;margin:0 auto;padding:20px 24px 60px}
a{color:var(--accent)}
h1{font-size:24px;margin:4px 0 4px}
.back{font-size:13px;color:var(--mut);text-decoration:none;margin-bottom:10px;display:inline-block}
.summary{color:var(--mut);font-size:13px;margin:6px 0 16px;line-height:1.6}
.summary b{color:var(--fg)}
#q{width:100%;max-width:360px;padding:7px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);margin-bottom:14px}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mut);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.03em;position:sticky;top:0;background:var(--bg)}
tr:hover td{background:var(--card)}
.tok{font-family:ui-monospace,monospace;white-space:nowrap}
.bucket{display:inline-block;font-size:10px;border-radius:9px;padding:1px 7px;letter-spacing:.02em}
.bucket.translated{background:#1a7a3a;color:#fff}
.bucket.latin{background:var(--mut);color:#fff}
.bucket.unresolved{background:#a04000;color:#fff}
.ru{color:var(--fg)}.ru.na{color:var(--mut);font-style:italic}
.count{text-align:right;font-variant-numeric:tabular-nums}
</style></head><body><div id="wrap">
<a class="back" href="index.html">← к статьям</a> <a class="back" href="government.html" style="margin-left:14px">⚖ управление (Rektion)</a>
<h1>Словарь сокращений PWG</h1>
<div class="summary" id="summary">Загрузка…</div>
<input id="q" placeholder="фильтр по сокращению / расшифровке…">
<table><thead><tr><th>Сокращение</th><th>×</th><th>Статей</th><th>DE</th><th>EN</th><th>RU (в тексте)</th><th>Статус</th></tr></thead>
<tbody id="rows"></tbody></table>
</div>
<script src="abbreviations.js"></script>
<script>
var ROWS=window.AB_ROWS||[];
var tbody=document.getElementById('rows'), q=document.getElementById('q');
var BUCKET_LABEL={translated:'переведено на RU',latin:'международный (лат.)',unresolved:'не найдено в pwgab'};
function esc(x){return x==null?'':(''+x);}
function render(filter){
 tbody.innerHTML='';
 var f=(filter||'').toLowerCase();
 ROWS.filter(function(r){
  if(!f)return true;
  return r.token.toLowerCase().indexOf(f)>=0||(r.de||'').toLowerCase().indexOf(f)>=0
   ||(r.en||'').toLowerCase().indexOf(f)>=0||(r.ru_display||'').toLowerCase().indexOf(f)>=0;
 }).forEach(function(r){
  var tr=document.createElement('tr');
  var ru = r.ru_display ? '<span class="ru">'+esc(r.ru_display)+'</span>' : '<span class="ru na">— (как в DE)</span>';
  tr.innerHTML='<td class="tok">'+esc(r.token)+'</td>'
   +'<td class="count">'+r.count+'</td>'
   +'<td class="count">'+r.n_roots+'</td>'
   +'<td>'+esc(r.de)+'</td>'
   +'<td>'+esc(r.en)+'</td>'
   +'<td>'+ru+'</td>'
   +'<td><span class="bucket '+r.bucket+'">'+BUCKET_LABEL[r.bucket]+'</span></td>';
  tbody.appendChild(tr);
 });
}
var total=ROWS.reduce(function(a,r){return a+r.count;},0);
var translated=ROWS.filter(function(r){return r.bucket==='translated';}).reduce(function(a,r){return a+r.count;},0);
var latin=ROWS.filter(function(r){return r.bucket==='latin';}).reduce(function(a,r){return a+r.count;},0);
var unresolved=ROWS.filter(function(r){return r.bucket==='unresolved';}).reduce(function(a,r){return a+r.count;},0);
document.getElementById('summary').innerHTML=
 '<b>'+ROWS.length+'</b> различных сокращений · <b>'+total+'</b> употреблений во всём корпусе PWG→RU.<br>'
 +'В колонке RU: <b>'+translated+'</b> ('+Math.round(100*translated/total)+'%) переведены на русский (Bein.→эпит., s.u.→см. и т.п.); '
 +'<b>'+latin+'</b> ('+Math.round(100*latin/total)+'%) — грамматические категории (падеж/наклонение/залог/часть речи), '
 +'оставлены международным латинским сокращением по решению 10-07-2026 (только подсказка при наведении); '
 +(unresolved?('<b>'+unresolved+'</b> ('+Math.round(100*unresolved/total)+'%) не найдены в таблице pwgab (791 запись) — редкие/нестандартные формы.'):'все распознаны таблицей pwgab.');
q.oninput=function(){render(q.value);};
render('');
</script></body></html>
"""


GOVERN_HTML = r"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PWG — управление (Rektion)</title>
<style>
:root{--bg:#fff;--fg:#1a1a1a;--mut:#6a6a6a;--line:#e4e4e4;--accent:#7a1f1f;--card:#fafafa}
@media(prefers-color-scheme:dark){:root{--bg:#161616;--fg:#e8e8e8;--mut:#9a9a9a;--line:#333;--accent:#e6928a;--card:#1e1e1e}}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif;color:var(--fg);background:var(--bg)}
#wrap{max-width:1040px;margin:0 auto;padding:20px 24px 60px}
a{color:var(--accent)}
h1{font-size:24px;margin:4px 0 4px}
.nav{font-size:13px;color:var(--mut);margin-bottom:10px}
.nav a{text-decoration:none;margin-right:14px}
.summary{color:var(--mut);font-size:13px;margin:6px 0 12px;line-height:1.6}
.summary b{color:var(--fg)}
.caveat{font-size:12px;color:var(--mut);background:var(--card);border-left:3px solid var(--accent);padding:8px 12px;border-radius:0 6px 6px 0;margin:10px 0 16px;line-height:1.55}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 8px}
.chip{cursor:pointer;font-size:13px;padding:5px 12px;border:1px solid var(--line);border-radius:16px;background:var(--bg);color:var(--fg);user-select:none;white-space:nowrap}
.chip:hover{border-color:var(--accent)}
.chip.on{background:var(--accent);color:#fff;border-color:var(--accent)}
.chip .n{font-variant-numeric:tabular-nums;opacity:.75;font-size:11px;margin-left:5px}
#q{width:100%;max-width:360px;padding:7px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);margin:6px 0 12px}
.count-line{font-size:12px;color:var(--mut);margin:2px 0 10px}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mut);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.03em;position:sticky;top:0;background:var(--bg)}
tr:hover td{background:var(--card)}
.hw{white-space:nowrap;font-weight:600}
.hw a{text-decoration:none}
.hw a:hover{text-decoration:underline}
.sub{font-family:ui-monospace,monospace;font-size:11.5px;color:var(--mut);white-space:nowrap}
.tag{display:inline-block;font-size:10px;color:var(--mut);border:1px solid var(--line);border-radius:8px;padding:0 6px;margin-right:5px}
.sense{color:var(--fg);max-width:460px}
.gov{white-space:nowrap}
.casebadge{display:inline-block;font-size:10px;background:var(--accent);color:#fff;border-radius:8px;padding:1px 7px;margin:1px 2px 1px 0;letter-spacing:.02em}
.casebadge.var{background:#a04000}
.ab{border-bottom:1px dotted var(--mut)}
.na{color:var(--mut);font-style:italic}
</style></head><body><div id="wrap">
<div class="nav"><a href="index.html">← к статьям</a><a href="abbreviations.html">📖 словарь сокращений</a></div>
<h1>Управление (Rektion) в PWG</h1>
<div class="summary" id="summary">Загрузка…</div>
<div class="caveat" id="caveat"></div>
<div class="chips" id="chips"></div>
<input id="q" placeholder="фильтр по заголовку / значению / под-карте…">
<div class="count-line" id="countline"></div>
<table><thead><tr><th>Заголовок</th><th>Под-карта</th><th>Значение (DE)</th><th>Управление</th></tr></thead>
<tbody id="rows"></tbody></table>
</div>
<script src="government.js"></script>
<script>
var ROWS=window.GOV_ROWS||[], META=window.GOV_META||{per_case:{}};
var CASE_ORDER=['instr','loc','gen','acc','dat','abl'];
var CASE_LABEL={instr:'Instr.',loc:'Loc.',gen:'Gen.',acc:'Acc.',dat:'Dat.',abl:'Abl.'};
var tbody=document.getElementById('rows'), q=document.getElementById('q'), chipbox=document.getElementById('chips');
var active=null; // active case chip ('instr'...), 'var', or null=all
function esc(x){return x==null?'':(''+x);}
function matchesCase(r){ if(active==null)return true; if(active==='var')return r.has_variation; return r.cases.indexOf(active)>=0; }
function matchesText(r,f){ if(!f)return true;
 return (r.iast||'').toLowerCase().indexOf(f)>=0||(r.sense_html||'').toLowerCase().indexOf(f)>=0
  ||(r.key||'').toLowerCase().indexOf(f)>=0||(r.sub_iast||'').toLowerCase().indexOf(f)>=0; }
function govHtml(r){
 var seen={}, order=[]; r.cases.forEach(function(c){if(!seen[c]){seen[c]=1;order.push(c);}});
 var badges=order.map(function(c){return '<span class="casebadge">'+esc(CASE_LABEL[c]||c)+'</span>';}).join('');
 if(r.has_variation)badges+='<span class="casebadge var" title="вариативное управление (und/oder)">вар.</span>';
 var spans=r.markers.map(function(m){return m.span_html;}).join(' ');
 return '<div class="gov">'+badges+'</div><div style="margin-top:3px">'+spans+'</div>';
}
function render(){
 var f=(q.value||'').toLowerCase(); tbody.innerHTML=''; var n=0;
 ROWS.forEach(function(r){
  if(!matchesCase(r)||!matchesText(r,f))return; n++;
  var tr=document.createElement('tr');
  // sense_html / span_html are this builder's own generated, escaped markup
  // (via _render) -> injected as HTML; only plain-text fields go through esc().
  tr.innerHTML='<td class="hw"><a href="index.html#g='+encodeURIComponent(r.safe)+'" title="открыть полную статью">'+esc(r.iast)+'</a></td>'
   +'<td class="sub">'+esc(r.key)+'</td>'
   +'<td class="sense"><span class="tag">'+esc(r.tag)+'</span>'+(r.sense_html||'<span class="na">—</span>')+'</td>'
   +'<td>'+govHtml(r)+'</td>';
  tbody.appendChild(tr);
 });
 document.getElementById('countline').innerHTML='Показано <b>'+n+'</b> из '+ROWS.length+' карточек с управлением'
  +(active?(' · фильтр: <b>'+(active==='var'?'вариативное':CASE_LABEL[active])+'</b>'):'');
}
function buildChips(){
 var pc=META.per_case||{}; var html='<span class="chip'+(active==null?' on':'')+'" data-c="">все<span class="n">'+ROWS.length+'</span></span>';
 CASE_ORDER.forEach(function(c){ var n=pc[c]||0; if(!n)return;
  html+='<span class="chip'+(active===c?' on':'')+'" data-c="'+c+'">'+CASE_LABEL[c]+'<span class="n">'+n+'</span></span>'; });
 if(META.variation_rows)html+='<span class="chip'+(active==='var'?' on':'')+'" data-c="var">вариативное<span class="n">'+META.variation_rows+'</span></span>';
 chipbox.innerHTML=html;
 var chips=chipbox.querySelectorAll('.chip');
 for(var i=0;i<chips.length;i++){chips[i].onclick=function(){var c=this.getAttribute('data-c');active=c===''?null:c;buildChips();render();};}
}
var ceil = META.ceiling_markers?(' Потолок сырого <i>pwg.txt</i> (только PWG-слой, без PW <i>zz_pw*</i>): <b>'+META.ceiling_markers+'</b> помет управления в <b>'+META.ceiling_entries+'</b> статьях (перепись '+esc(META.census_generated)+').'):'';
document.getElementById('summary').innerHTML=
 '<b>'+META.rows+'</b> карточек несут явную помету управления (<b>'+META.markers+'</b> помет, <b>'+META.lemmas+'</b> корней). '
 +'Нажмите падеж ниже — получите <b>все</b> карточки с этим управлением в один клик.'+ceil;
document.getElementById('caveat').innerHTML=
 '⚠️ Это <b>нижняя граница</b>, а не «всё управление». Извлекаются только пометы, явно размеченные тегом <code>&lt;ab&gt;</code> '
 +'(в круглых скобках <code>(&lt;ab&gt;Instr.&lt;/ab&gt;)</code> или в прозе <code>mit dem &lt;ab&gt;…&lt;/ab&gt;</code>), в обоих регистрах — '
 +'строчном (слой PWG) и прописном (слой-добавление PW <code>zz_pw*</code>). Управление, выраженное только прозой без тега, '
 +'и продолжения многопадежных <code>mit</code>-оборотов сюда не попадают — поэтому число занижено, но не завышено.';
q.oninput=render;
buildChips(); render();
</script></body></html>
"""


def emit_abbreviations(model):
    """abbreviations.html + abbreviations.js — the site-wide abbreviation
    dashboard (per-article tooltips live inline in each root's rendered HTML;
    this is the corpus-wide view MG asked for: every distinct <ab> token, its
    frequency, how many articles use it, its authoritative DE/EN expansion,
    and whether/how it renders in the RU column)."""
    rows = ab_frequency(model)
    with open(os.path.join(OUT_DIR, 'abbreviations.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.AB_ROWS=')
        json.dump(rows, f, ensure_ascii=False)
        f.write(';\n')
    with open(os.path.join(OUT_DIR, 'abbreviations.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(ABBREV_HTML)
    return rows


def emit_government(model):
    """government.html + government.js — the one-click case-government (Rektion)
    RETRIEVAL surface (H1308, DA-vote N2). Abbreviations.html is token-frequency
    oriented; this page is card-retrieval oriented: click a case chip -> every card
    governing that case. Rows/meta are computed from the DE source senses, so the
    page carries an honest floor-vs-ceiling coverage banner (never 'all government')."""
    rows = government_index(model)
    meta = government_meta(rows)
    with open(os.path.join(OUT_DIR, 'government.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.GOV_ROWS=')
        json.dump(rows, f, ensure_ascii=False)
        f.write(';\nwindow.GOV_META=')
        json.dump(meta, f, ensure_ascii=False)
        f.write(';\n')
    with open(os.path.join(OUT_DIR, 'government.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(GOVERN_HTML)
    return rows, meta


def emit(model):
    coloc = load_colocation({r['root'] for r in model})
    os.makedirs(os.path.join(OUT_DIR, 'md', 'subcards'), exist_ok=True)
    # per-root + per-subcard markdown
    for r in model:
        with open(os.path.join(OUT_DIR, 'md', '%s.md' % r['root']), 'w',
                  encoding='utf-8', newline='\n') as f:
            f.write(root_md(r))
        for sub in r['subcards']:
            safe = re.sub(r'[^A-Za-z0-9_.~-]', '_', sub['key'])
            with open(os.path.join(OUT_DIR, 'md', 'subcards', '%s.md' % safe), 'w',
                      encoding='utf-8', newline='\n') as f:
                f.write(subcard_md(sub))
    # index markdown
    with open(os.path.join(OUT_DIR, 'md', 'INDEX.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# PWG articles — RU (+EN)\n\n')
        for r in model:
            f.write('- [%s](%s.md) — %d senses%s\n' % (
                r['iast'], r['root'], r['n_senses'],
                ', EN %d' % r['n_en_senses'] if r['en_available'] else ''))
    # LAZY-LOAD: articles.js carries only a tiny per-root INDEX (no senses); each root's
    # heavy pre-rendered HTML goes to roots/<safe>.js as window.ROOT["<root>"] = [...]. The
    # page loads the index (KB) up front and injects one root file on click via <script src>
    # (works from file:// too, unlike fetch). First paint drops from ~13 MB to a few KB + 1 root.
    os.makedirs(os.path.join(OUT_DIR, 'roots'), exist_ok=True)
    index = {'roots': []}
    for r in model:
        safe = re.sub(r'[^A-Za-z0-9_.~-]', '_', r['root'])
        index['roots'].append({
            'root': r['root'], 'safe': safe, 'iast': r['iast'], 'en_available': r['en_available'],
            'n_subcards': r['n_subcards'], 'n_senses': r['n_senses'],
            'n_ru_senses': r['n_ru_senses'], 'n_en_senses': r['n_en_senses'],
            'ls': r['ls'], 'ls_linked': r['ls_linked'],
            'ls_scan': r['ls_scan'], 'ls_html': r['ls_html']})
        subs = [{'key': s['key'], 'h': s['h'], 'iast': s['iast'], 'senses': [
            {'tag': x['tag'], 'de_html': x['de_html'], 'ru_html': x['ru_html'],
             'en_html': x['en_html'], 'dcs': x['dcs'], 'src': x['src']}
            for x in s['senses']]} for s in r['subcards']]
        with open(os.path.join(OUT_DIR, 'roots', '%s.js' % safe), 'w', encoding='utf-8', newline='\n') as f:
            f.write('window.ROOT=window.ROOT||{};window.ROOT[%s]=' % json.dumps(r['root'], ensure_ascii=False))
            json.dump(subs, f, ensure_ascii=False)
            f.write(';\n')
            f.write('window.COLOC=window.COLOC||{};window.COLOC[%s]=' % json.dumps(r['root'], ensure_ascii=False))
            json.dump(coloc.get(r['root'], []), f, ensure_ascii=False)
            f.write(';\n')
    with open(os.path.join(OUT_DIR, 'articles.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.ARTICLES=')
        json.dump(index, f, ensure_ascii=False)
        f.write(';\n')
    with open(os.path.join(OUT_DIR, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(INDEX_HTML)
    ab_rows = emit_abbreviations(model)
    emit_government(model)
    return ab_rows


def selftest_government():
    """Fixture selftest for government_index / government_meta (H1308) — no store,
    no network. Pins the N2 acceptance card and the floor-coverage arithmetic."""
    model = [
        {'root': 'vas', 'iast': 'vas', 'subcards': [
            {'key': 'vas~~h0_zz_pw00', 'h': '0', 'iast': 'vas', 'senses': [
                make_sense('samava',
                           '<div n="m">— <ab>Caus.</ab> {#prativAsita#} {%gehüllt in%} '
                           '[Page6-043-a] (<ab>Instr.</ab>).', None, None, None, ''),
                make_sense('1', '{%plain gloss, no government%} <ls>MBH. 1,1</ls>.',
                           None, None, None, ''),
            ]}]},
        {'root': 'snih', 'iast': 'snih', 'subcards': [
            {'key': 'snih~~h0', 'h': '1', 'iast': 'snih', 'senses': [
                make_sense('2', '{%sich heften auf%} (<ab>loc.</ab> und <ab>gen.</ab>): {#z#}',
                           None, None, None, ''),
            ]}]},
    ]
    rows = government_index(model)
    # vas|samava (CAPITALIZED Instr.) + snih (loc.+gen. variation) = 2 rows; the
    # plain-gloss vas sense governs nothing and is dropped.
    assert len(rows) == 2, rows
    by_key = {(r['key'], r['tag']): r for r in rows}
    n2 = by_key[('vas~~h0_zz_pw00', 'samava')]                 # the N2 acceptance card
    assert n2['cases'] == ['instr'], n2                         # capitalized Instr. captured
    assert n2['safe'] == 'vas' and n2['iast'] == 'vas', n2
    span = n2['markers'][0]['span_html']
    assert 'class=ab' in span and '<ab>' not in span, span     # rendered via _render, not raw
    sn = by_key[('snih~~h0', '2')]
    assert sn['cases'] == ['gen', 'loc'] and sn['has_variation'] is True, sn
    meta = government_meta(rows)
    assert meta['rows'] == 2 and meta['lemmas'] == 2, meta
    assert meta['per_case']['instr'] == 1 and meta['per_case']['loc'] == 1, meta
    assert meta['per_case']['gen'] == 1 and meta['variation_rows'] == 1, meta
    print('build_article_site government selftest: OK')


def selftest_citations():
    """The H3152 citation layer, pinned on MG's own reglue2 review specimens.

    Every case below is a line MG pointed at, so a regression here is a
    regression against a stated complaint rather than against a made-up fixture.
    Runs without the store; needs csl-atlas only for the coordinate cases, which
    are skipped (not failed) where that sibling checkout is absent.
    """
    ok = [True]

    def check(cond, msg):
        print(('  ok   ' if cond else '  FAIL ') + msg)
        ok[0] = ok[0] and bool(cond)

    # ---- review 6a: one <ls>, two addresses, two links
    md = _render('<ls>ṚV. 4,3,13. 10,18,4</ls>', 'md', 'ru')
    check(md.count('](') == 2, 'review 6a: two links, not one — %s' % md)
    check('rv10.018.html#rv10.018.04' in md,
          'review 6a: the second address points at ṚV 10,18,4, not back at the first')
    htm = _render('<ls>ṚV. 4,3,13. 10,18,4</ls>', 'html', 'ru')
    check(htm.count('<a class=ls ') == 2, 'review 6a: html surface splits too')

    # ---- all or nothing: one unresolvable address means the run is left alone
    one = _render('<ls>NOTADICT. 1,1. 2,2</ls>', 'md', 'ru')
    check('](' not in one,
          'a run with an unresolvable address is not half-linked — %s' % one)

    # ---- review 5: an unwrapped ṚV address in an NWS body becomes a link
    nws = _render('идти, входить в; уходить. ṚV 10,108,9', 'md', 'ru')
    check('rv10.108.html#rv10.108.09' in nws,
          'review 5: a bare ṚV address in running text is linked — %s' % nws)
    check('ṚV 10,108,9' in nws,
          'review 5: the visible text the reader sees is unchanged')

    # ---- and the Paippalāda recension is still NOT linked
    avp = _render('идти. AV(P) 9.10,10', 'md', 'ru')
    check(avp == 'идти. AV(P) 9.10,10',
          'AV(P) is a different recension and stays plain text — %s' % avp)

    # ---- review 1: the coordinate triple replaces the mute E
    if _MBH_LOCUS.loaded:
        tri = _render('<ls>MBH. 12,8081.</ls>', 'md', 'ru')
        check('≈Вульг. 12.226.6' in tri,
              'review 1: the vulgate coordinate is visible — %s' % tri)
        check('≈крит. 12,219.6a' in tri,
              'review 1: the critical address is visible at last')
        check('mbh/12.226.html#v6' in tri,
              'review 1: the coordinate leads to OUR fast IAST page, not to the '
              'slow Devanāgarī reader — %s' % tri)
        th_src = _render('<ls>MBH. 12,8081.</ls>', 'html', 'ru')
        check('sanatana.in' in th_src,
              'review 1: sanatana.in stays reachable as the source of record')
        check('≈' in tri,
              'review 1: both fitted coordinates are marked approximate, never asserted')
        th = _render('<ls>MBH. 12,8081.</ls>', 'html', 'ru')
        check('>E<' not in th and '>E†<' not in th,
              'review 1: the mute E superscript is gone from the html surface')
        check('title=' in th and '49%' in th,
              'review 1: the tooltip carries the measured accuracy of the fit')
    else:
        print('  skip  csl-atlas not on this machine — coordinate cases not run')

    # ---- LANG PARITY: the triple prints WORDS, so every edition needs its own.
    # H2845's `E` mark was language-neutral and could be shared byte-for-byte;
    # this cannot, and shipping it unlocalised would put Russian labels on the
    # German and English cards.
    if _MBH_LOCUS.loaded:
        de = _render('<ls>MBH. 12,8081.</ls>', 'md', 'de')
        en = _render('<ls>MBH. 12,8081.</ls>', 'md', 'en')
        check('≈Vulg.' in de and 'Вульг' not in de,
              'the German card carries German chrome, not Russian — %s' % de)
        check('≈vulg.' in en and 'Вульг' not in en,
              'the English card carries English chrome, not Russian — %s' % en)
        for edition in (de, en):
            check('12.226.6' in edition and '12,219.6a' in edition,
                  'every edition gets the same coordinates — only the words differ')
            check('mbh/12.226.html#v6' in edition,
                  'and the same IAST page')

    # ---- a citation with no coordinate layer at all is untouched
    plain = _render('<ls>AIT. BR. 6,33.</ls>', 'md', 'ru')
    check(plain.count('](') == 1 and 'Вульг' not in plain,
          'a non-Mahābhārata citation gains nothing and loses nothing — %s' % plain)

    print('build_article_site citation selftest:', 'OK' if ok[0] else 'FAIL')
    return 0 if ok[0] else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', help='debug: print one root and exit')
    ap.add_argument('--selftest', action='store_true',
                    help='run the fixture selftests (government + citation layer) and exit')
    args = ap.parse_args()
    if args.selftest:
        selftest_government()
        rc = selftest_citations()
        if rc:
            sys.exit(rc)
        return
    model = build_model()
    if args.root:
        r = next((x for x in model if x['root'] == args.root), None)
        if not r:
            sys.exit('no root %r (have %d)' % (args.root, len(model)))
        print(root_md(r))
        return
    emit(model)
    roots = len(model)
    senses = sum(r['n_senses'] for r in model)
    en_roots = sum(1 for r in model if r['en_available'])
    print('article_site/: %d roots, %d senses, %d roots with EN' % (roots, senses, en_roots))
    print('  index.html + articles.js + md/%d root files + md/subcards/' % roots)
    print('  open: %s' % os.path.join(OUT_DIR, 'index.html'))


if __name__ == '__main__':
    main()
