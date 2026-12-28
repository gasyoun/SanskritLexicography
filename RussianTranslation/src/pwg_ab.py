#!/usr/bin/env python
"""Authoritative PWG <ab> grammatical-abbreviation resolver — from PWG's pwgab table.

PWG's general abbreviations (Interj., ved., Bein., m., Pl., Acc. …) expand from
csl-pywork .../pwgab/pwgab_input.txt (~791 entries: ABBREV<tab><id>..</id>
<disp>German - English</disp>). This gives authoritative grammar / diasystem /
usage labels, replacing the hand DIA map in microstructure.

  python pwg_ab.py lookup <abbrev>
  python pwg_ab.py coverage          <ab> coverage of pwg.txt
"""
import os, re, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
from sibling_root import sibling_root, require_sibling
GH = sibling_root(HERE)
AB = os.path.join(GH, 'csl-pywork', 'v02', 'distinctfiles', 'pwg', 'pywork', 'pwgab', 'pwgab_input.txt')
PWG = os.path.join(GH, 'csl-orig', 'v02', 'pwg', 'pwg.txt')
DISP = re.compile(r'<disp>(.*?)</disp>')
ABTAG = re.compile(r'<ab\b([^>]*)>(.*?)</ab>', re.S)
NATTR = re.compile(r'\bn\s*=\s*"([^"]*)"')

# which English labels are diachronic/register (diasystem) vs plain grammar
DIASYSTEM = {'vedic', 'classical', 'epic', 'late'}


def norm(s):
    return re.sub(r'\s+', ' ', (s or '').strip())


#: Two pwgab expansions are wrong for PWG itself (FINDINGS §660, counted in
#: csl-orig pwg.txt): 6,528 of 6,566 `v. a.` stand in "so v. a." = "so viel als",
#: and 39 of 40 sampled `med.` are the middle voice, not medicine ("medicinisch"
#: is printed `medic.`). pwgab_input.txt is Cologne's file, so the reading is
#: corrected here; an entry the table does not have is not invented.
EXPANSION_FIXES = {
    'v. a.': ('(so) viel als', '(as) much as, i.e. the same as'),
    'med.': ('Medium', 'middle voice'),
}


_AB = None
def table():
    global _AB
    if _AB is None:
        _AB = {}
        if not require_sibling(AB, 'pwg_ab table'):
            # The pwgab tooltip source lives in the sibling csl-pywork repo, which is
            # not checked out in every environment (CI runs only this repo). A missing
            # OPTIONAL tooltip table must degrade to "no expansion", never crash the
            # site build (H1308): resolve() then returns None and <ab> tags render
            # without a hover title. Warn once so a genuinely misconfigured local run
            # stays visible. `require_sibling` upgrades this to a hard failure instead
            # when CSL_SIBLING_ROOT was explicitly set (H1902) — that is the operator
            # asserting the siblings exist, so a missing table there is an error, not
            # a degradation.
            sys.stderr.write('pwg_ab: table source not found ({}); <ab> tooltips disabled\n'.format(AB))
            return _AB
        for line in open(AB, encoding='utf-8'):
            if '\t' not in line:
                continue
            ab, rest = line.split('\t', 1)
            d = DISP.search(rest)
            disp = d.group(1).strip() if d else ''
            de, en = (disp.split(' - ', 1) + [disp])[:2] if ' - ' in disp else (disp, disp)
            k = norm(ab)
            if k and k not in _AB:
                de, en = EXPANSION_FIXES.get(k, (de, en))
                _AB[k] = {'abbrev': ab.strip(), 'de': de.strip(), 'en': en.strip()}
    return _AB


#: H2849 — the RU store's case-marker sweep ships `Ins.` (MG's newer review
#: instruction), but PWG's own authoritative table (pwgab_input.txt, sourced
#: from the printed dictionary itself) still keys the instrumental case as
#: `Instr.` and is out of this repo's control. Without this alias, every
#: RU-column `<ab>Ins.</ab>` tag would silently lose its tooltip (resolve()
#: returning None) the moment the store token stopped matching the table key.
RENAME_ALIASES = {'Ins.': 'Instr.'}


def resolve(token):
    tok = norm(token)
    r = table().get(tok)
    if r is None and tok in RENAME_ALIASES:
        r = table().get(RENAME_ALIASES[tok])
    return r


def label(token):
    r = resolve(token)
    return r['en'] if r else None


def is_diasystem(en):
    return any(d in (en or '').lower() for d in DIASYSTEM)


def cmd_lookup(args):
    r = resolve(args[0])
    print('{} = {} / {}'.format(r['abbrev'], r['de'], r['en']) if r else '(not in pwgab)')


def cmd_coverage(args):
    freq = collections.Counter()
    data = open(PWG, encoding='utf-8').read()
    for attrs, content in ABTAG.findall(data):
        if NATTR.search(attrs):          # local <ab n="Y"> carries its own expansion
            continue
        k = norm(re.sub(r'<[^>]+>', '', content))
        if k:
            freq[k] += 1
    total = sum(freq.values())
    res = sum(c for k, c in freq.items() if resolve(k))
    print('pwgab entries: %d' % len(table()))
    print('PWG <ab> (global): %d uses, %d distinct' % (total, len(freq)))
    print('resolved: %d/%d distinct (%.1f%%), %d/%d uses (%.1f%%)'
          % (sum(1 for k in freq if resolve(k)), len(freq),
             100.0 * sum(1 for k in freq if resolve(k)) / len(freq), res, total, 100.0 * res / total))
    print('top unresolved:')
    for k, c in [(k, c) for k, c in freq.most_common() if not resolve(k)][:15]:
        print('  %-16s %d' % (k, c))


def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    {'lookup': cmd_lookup, 'coverage': cmd_coverage}.get(
        sys.argv[1], lambda *_: print(__doc__))(sys.argv[2:])


if __name__ == '__main__':
    main()
