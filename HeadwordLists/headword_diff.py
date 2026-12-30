"""Now-vs-then diff for the HeadwordLists/*-unique-key{1,2}-N.txt snapshots.

Each committed list is a snapshot: its filename count N == its line count, taken
when the list was generated "long ago". This regenerates the same key set from
the *current* csl-orig and reports what changed (added / removed headwords),
writing the full per-list diffs under HeadwordLists/_diff/.

Usage: headword_diff.py [now] [DICT]. A DICT run writes only that dict's
snapshots/diffs and a separate scoped summary, never the global summary.

Recipe (validated against the committed files): the list is the sorted-unique set
of the dictionary's <k1> (key1) or <k2> (key2) field values, verbatim — no
normalisation. A near-zero added+removed with the recipe confirms the match;
a large systematic delta means the generator used a different field/normalisation.
"""
import sys, re, os, collections
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = os.environ.get("CSL_ORIG_V02",
    os.path.abspath(os.path.join(os.path.dirname(HERE), os.pardir, "csl-orig", "v02")))
OUT = os.path.join(HERE, "_diff")
THEN2014 = os.path.join(HERE, "then-2014")   # frozen 2014 Cologne snapshots
NOW2026 = os.path.join(HERE, "now-2026")     # current-csl-orig key1 regeneration

# PD (Deccan, "An Encyclopedic Dictionary of Sanskrit on Historical
# Principles") is not in csl-orig, but its full-text digitization — same
# <k1>/<k2> tag convention as every csl-orig dict — lives on disk in the
# sibling SanskritSpellCheck repo: 107,630 <k1>/<k2>/<L> tags, extracted from
# the same 107,630-record Cologne text the then-2014 snapshots derive from
# (the then-2014 PD files themselves hold ~104.9k lines — not an exact-count
# match). H1365, 20-07-2026. The first extraction, PDhw0.txt (107,620,
# alternateheadwords data/PD/PDhw0.txt), is no longer staged anywhere; the
# canonical re-derivation path is Cologne's PDScan-2020 pdtxt.zip:
#   python detectors/get_external_source.py PD   (in SanskritSpellCheck)
# H7493, 30-10-2026.
PD_SRC = os.environ.get("PD_TXT",
    os.path.abspath(os.path.join(os.path.dirname(HERE), os.pardir,
                                 "SanskritSpellCheck", "external_src", "pd", "pd.txt")))

# HeadwordLists DICT code -> csl-orig/v02 subdir.
# PWK = Böhtlingk's *kürzere Fassung* = csl-orig `pw`. PD (Deccan) is not in csl-orig
# but has an on-disk source at PD_SRC (see above) in the same tag format.
CODE2DIR = {"AP": "ap", "BHS": "bhs", "BUR": "bur", "CAE": "cae", "CCS": "ccs",
            "GRA": "gra", "INM": "inm", "MD": "md", "MW": "mw", "PD": None,
            "PWG": "pwg", "PWK": "pw", "SCH": "sch", "SKD": "skd", "VCP": "vcp",
            "VEI": "vei"}

def src_path(d):
    for cand in (os.path.join(ORIG, d, d + ".txt"),):
        if os.path.exists(cand):
            return cand
    return None

def _iter_tag_values(fh, tag, stop=None, chunk_size=65536):
    """Yield the legacy regex captures without loading unrelated entry bodies."""
    prefix = tag + ">"
    candidate = parts = None
    for chunk in iter(lambda: fh.read(chunk_size), ""):
        for i, segment in enumerate(chunk.split("<")):
            if i:
                if parts is not None:
                    yield "".join(parts)
                candidate, parts = "", None
            if candidate is not None:
                n = len(prefix) - len(candidate)
                candidate += segment[:n]
                segment = segment[n:]
                if not prefix.startswith(candidate):
                    candidate = None
                    continue
                if candidate != prefix:
                    continue
                candidate, parts = None, []
            if parts is not None:
                m = stop.search(segment) if stop else None
                if m:
                    parts.append(segment[:m.start()])
                    yield "".join(parts)
                    parts = None
                else:
                    parts.append(segment)
    if parts is not None:
        yield "".join(parts)


def field_set(path, tag):
    with open(path, encoding="utf-8") as fh:
        return set(_iter_tag_values(fh, tag))


def key2_forms(path):
    """Current <k2> headword forms as clean SLP1 (the print/citation form: keeps
    `/` accent, `-`, `(...)`, `*`, `˚`). The capture stops at the `¦` headword
    separator / next tag / newline; `{#..#}` markup is stripped; comma-lists are
    split into individual forms. This recovers clean lemmas where a naïve
    `<k2>([^<]*)` over-captures entry body text or compound blobs."""
    out = set()
    with open(path, encoding="utf-8") as fh:
        for value in _iter_tag_values(fh, "k2", re.compile(r"[¦\n]")):
            v = value.replace('{#', '').replace('#}', '')
            for part in v.split(','):
                p = part.strip()
                if p and len(p) <= 80 and '“' not in p:
                    out.add(p)
    return out

def now_set(src, kt):
    """current key set for a dict source: raw <k1> for key1, clean key2_forms for key2."""
    return field_set(src, "k1") if kt == "1" else key2_forms(src)

# SLP1 Sanskrit (varṇa-krama) collation, to match the committed snapshots' order
# (vowels incl. vocalic ṛ/ḷ, then anusvāra/visarga, then the consonant series).
_SLP1_ORDER = "aAiIuUfFxXeEoOMHkKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzshL"
_ORD = {c: i for i, c in enumerate(_SLP1_ORDER)}
def sanskrit_key(s):
    return tuple(_ORD.get(c, 200 + ord(c) % 200) for c in s)

def _snapshot_files(code=None):
    if not os.path.isdir(THEN2014):
        return []
    return sorted(f for f in os.listdir(THEN2014)
                  if re.fullmatch(r"[A-Z]+-unique-key[12]-\d+\.txt", f)
                  and (code is None or f.startswith(code + "-")))


def _source(code):
    d = CODE2DIR.get(code)
    return src_path(d) if d else (PD_SRC if code == "PD" and os.path.exists(PD_SRC) else None)


def _scan_dict(job):
    code, files = job
    src = _source(code)
    keys = {}
    result = []
    for f in files:
        kt = re.fullmatch(r"[A-Z]+-unique-key([12])-\d+\.txt", f).group(1)
        if src and kt not in keys:
            keys[kt] = now_set(src, kt)
        result.append((f, code, kt, keys.get(kt)))
    return result


def _scans(files, workers=4):
    """Bound the number of retained dictionaries; consume in serial order."""
    jobs = [(code, list(group)) for code, group in
            groupby(files, key=lambda f: f.split("-", 1)[0])]
    if not jobs:
        return
    workers = min(workers, len(jobs))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(jobs), workers):
            for rows in pool.map(_scan_dict, jobs[start:start + workers]):
                yield from rows


def main(code=None, workers=4):
    files = _snapshot_files(code)
    if not files:
        print("ERROR: no matching snapshots", file=sys.stderr)
        return 2
    if code is not None and not _source(code):
        print(f"ERROR: no csl-orig source for {code}", file=sys.stderr)
        return 1
    os.makedirs(OUT, exist_ok=True)
    rows = []   # (file, then, now, added, removed, overlap_pct, growth_pct, verdict)
    for f, dict_code, kt, now in _scans(files, workers):
        then = set(l.rstrip('\n') for l in open(os.path.join(THEN2014, f), encoding='utf-8-sig') if l.strip())
        if now is None:
            rows.append((f, len(then), None, None, None, None, None,
                         "no csl-orig source (PD not in csl-orig)")); continue
        added, removed = now - then, then - now
        kept = len(then) - len(removed)
        overlap = 100 * kept / max(1, len(then))
        growth = 100 * (len(now) - len(then)) / max(1, len(then))
        verdict = ("comparable" if overlap >= 50
                   else "low overlap (inspect scheme and source)")
        rows.append((f, len(then), len(now), len(added), len(removed), overlap, growth, verdict))
        base = f[:-4]
        for tag, s in (("added", added), ("removed", removed)):
            with open(os.path.join(OUT, base + "." + tag + ".txt"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(sorted(s)))
    # console table
    w = max(len(r[0]) for r in rows)
    print(f"{'file':<{w}} {'then':>8} {'now':>8} {'added':>7} {'removed':>8} {'overlap':>8} {'growth':>8}  verdict")
    for f, t, nw, a, rm, ov, gr, v in rows:
        print(f"{f:<{w}} {t:>8} {('' if nw is None else nw):>8} {('' if a is None else a):>7} "
              f"{('' if rm is None else rm):>8} {('' if ov is None else f'{ov:.1f}%'):>8} "
              f"{('' if gr is None else f'{gr:+.1f}%'):>8}  {v}")
    # totals over the comparable lists (the only meaningful aggregate)
    comp = [r for r in rows if r[7] == "comparable"]
    tot_then = sum(r[1] for r in comp); tot_now = sum(r[2] for r in comp)
    tot_add = sum(r[3] for r in comp); tot_rm = sum(r[4] for r in comp)
    tot_growth = 100 * (tot_now - tot_then) / max(1, tot_then)
    grand_then = sum(r[1] for r in rows)   # every list's then line-count
    # summary markdown
    md = ["# HeadwordLists — now (2026) vs then (2014)",
          "",
          "Each `*-unique-key{1,2}-N.txt` in [`then-2014/`](then-2014/) is a snapshot whose "
          "filename count `N` is its line count when extracted (first committed **2014-10-05**, "
          "\"Cologne headwords\"). This compares each against the **current** csl-orig (\"now\", "
          "2026), regenerating the same field (`<k1>`/`<k2>`). The current key1 lists are written "
          "to [`now-2026/`](now-2026/). Reproduce with [`headword_diff.py`](headword_diff.py); "
          "full word-level diffs land in `_diff/`.",
          "",
          "- **growth** = (now − then) / then. **overlap** = share of the *then* keys still present now.",
          "- **comparable** means at least 50% raw set overlap. This screening rule does not establish lexical identity or a common transliteration.",
          "- **low overlap** means less than 50%. Check for scheme changes (BHS `am2s4a`), extraction differences and editorial revision before interpreting deltas. AP already has SLP1 `aMSaH` in 2014.",
          "- **PD** is not in csl-orig, but its headword export lives in the sibling "
          "[`alternateheadwords`](https://github.com/sanskrit-lexicon/alternateheadwords) repo "
          "(`data/PD/PDhw0.txt`, 107,620 entries, `pageid:headword:start,end` per line) — "
          "compared here the same way as the csl-orig-backed dicts (H1365, 20-07-2026).",
          "",
          "| List | then (2014) | now (2026) | added | removed | overlap | growth | verdict |",
          "|---|--:|--:|--:|--:|--:|--:|---|"]
    for f, t, nw, a, rm, ov, gr, v in rows:
        md.append(f"| [{f}](then-2014/{f}) | {t} | {'' if nw is None else nw} "
                  f"| {'' if a is None else a} | {'' if rm is None else rm} "
                  f"| {'' if ov is None else f'{ov:.1f}%'} | {'' if gr is None else f'{gr:+.1f}%'} | {v} |")
    md.append(f"| **TOTAL (comparable, {len(comp)} lists)** | **{tot_then}** | **{tot_now}** "
              f"| **{tot_add}** | **{tot_rm}** | — | **{tot_growth:+.1f}%** | — |")
    md.append("")
    md.append(f"_Grand total of all {len(rows)} snapshots' *then* distinct-key counts: **{grand_then}**._")
    md += ["",
           "## Use cases",
           "",
           "1. **Refresh the snapshots.** Several lists have drifted hard from the 2014 "
           "extraction (AP 36,030 → 88,867; PWK 131,918 → 151,349); the current key1 **and** key2 "
           "lists are in [`now-2026/`](now-2026/) (regenerate with `headword_diff.py now`).",
           "2. **`removed` = a data-loss / correction audit.** Headwords present *then* and "
           "gone *now* are merges, corrections, or accidental deletions — review the "
           "`_diff/<list>.removed.txt` lists to catch anything dropped by mistake.",
           "3. **Print-ready key2.** The 2014 key2 schemes vary by dictionary. "
           "`now-2026/` carries the **current key2 as clean SLP1** (the print/citation form — "
           "keeps `/` accent, `-`, `(...)`), ready for a printed headword list.",
           "4. **Provenance / dictionary-growth tracking.** The then→now deltas record how "
           "each dictionary's headword count has evolved — useful for citation and for "
           "deciding which `csl-orig` dictionaries have changed enough to re-run downstream "
           "analyses (e.g. the Catalan/Huet coverage studies).",
           "",
           "## Candidate changes (comparable lists)",
           "",
           "For the comparable lists, `removed` headwords (present then, gone now — merged, "
           "corrected, or deleted) are the sharpest QA signal; `added` are new/expanded keys. "
           "Full lists in `_diff/<list>.added.txt` and `_diff/<list>.removed.txt`.",
           ""]
    for f, t, nw, a, rm, ov, gr, v in rows:
        if v != "comparable":
            continue
        removed_words = sorted(set(l.rstrip('\n') for l in
                          open(os.path.join(OUT, f[:-4] + ".removed.txt"), encoding="utf-8") if l.strip()))
        md.append(f"### {f} — {t} → {nw}  (+{a} / −{rm})")
        if removed_words and rm <= 60:
            md.append("removed: " + ", ".join(f"`{x}`" for x in removed_words))
        elif removed_words:
            md.append(f"removed ({rm}): " + ", ".join(f"`{x}`" for x in removed_words[:40]) + " … (full list in `_diff/`)")
        md.append("")
    report_name = "NOW_VS_THEN.md" if code is None else f"NOW_VS_THEN.{code}.md"
    if code is not None:
        md[0] += f" — scoped to {code}"
    with open(os.path.join(HERE, report_name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md))
    print(f"\nWrote {report_name}; full per-list diffs in {OUT}/")
    return 0

def _has_bom(path):
    """True iff the file byte-begins with a UTF-8 BOM (efbbbf)."""
    with open(path, "rb") as fh:
        return fh.read(3) == b"\xef\xbb\xbf"

def _pin_name(code, kt):
    """Pinned alias: the existing now-2026 output filename for this dict+keytype,
    whose count N was true when it was first written. Regen OVERWRITES it in
    place (no rename churn); the name only changes in a data-refresh PR that
    deliberately re-pins. If several legacy files exist for the pair (should
    not happen), the highest-N one is the pin and the rest are stale."""
    best, n_best = None, -1
    for old in os.listdir(NOW2026):
        m2 = re.match(rf"^{code}-unique-key{kt}-(\d+)\.txt$", old)
        if m2 and int(m2.group(1)) > n_best:
            best, n_best = old, int(m2.group(1))
    return best, n_best

def write_now(code=None, workers=4):
    """Regenerate every list from current csl-orig into now-2026/, Sanskrit-
    collated. THEN files in then-2014/ are kept untouched for comparison.
    key1 = raw <k1> (machine key, accent-stripped); key2 = clean SLP1 print
    form via key2_forms() (keeps `/` accent, `-`, `(...)`, `*`, `˚`).

    Write contract (H6518):
    1. STABLE / PINNED-ALIAS NAMES — when a now-2026 file already exists for
       the dict+keytype it is the pin: output is OVERWRITTEN IN PLACE, never
       renamed, so consecutive regens diff in place instead of churning
       add/delete pairs. Only a first generation (no pin) mints the
       count-bearing name `<CODE>-unique-key<k>-<count>.txt`. If the live
       count drifts off the pin's N, the name is kept and the drift is
       recorded in now-2026/NOW_COUNT_DELTA.md + printed loudly (re-pinning
       is a data-refresh decision: test floors, prose numbers, consumers).
    2. BOM PRESERVATION — the output retains its own existing BOM state;
       first-generation outputs are BOM-free.
    3. FAIL-CLOSED — exits non-zero when ZERO snapshots were written (missing
       csl-orig is a loud error naming the CSL_ORIG_V02 override, never a
       silent exit-0); 2 when then-2014 has no snapshot inputs at all.

    Returns the process exit code (0 ok · 1 zero-written · 2 no inputs)."""
    if not os.path.isdir(THEN2014):
        print(f"ERROR: then-2014 snapshot dir not found: {THEN2014}", file=sys.stderr)
        return 2
    files = _snapshot_files(code)
    if not files:
        print(f"ERROR: no *-unique-key[12]-N.txt snapshots in {THEN2014} — nothing to regenerate",
              file=sys.stderr)
        return 2
    os.makedirs(NOW2026, exist_ok=True)
    written, skipped, delta, drifted = [], [], [], []
    for f, dict_code, kt, raw_keys in _scans(files, workers):
        if raw_keys is None:
            skipped.append(f"{dict_code} key{kt} (no csl-orig source)")
            continue
        keys = sorted(raw_keys, key=sanskrit_key)
        pin, pin_n = _pin_name(dict_code, kt)
        out_name = pin if pin else f"{dict_code}-unique-key{kt}-{len(keys)}.txt"
        if pin:
            # stale same-pair duplicates (legacy multi-snapshot) must not linger
            for old in os.listdir(NOW2026):
                if old != pin and re.match(rf"^{dict_code}-unique-key{kt}-\d+\.txt$", old):
                    os.remove(os.path.join(NOW2026, old))
        out = os.path.join(NOW2026, out_name)
        # BOM PRESERVATION — preserve the BOM state OF THE FILE BEING WRITTEN.
        # BUGHUNT §1 (19-10-2026): this used to read the THEN-2014 sibling's BOM
        # (`_has_bom(then_path)`), i.e. the encoding of the file being overwritten
        # was decided by a different file. The one pair where that bites is
        # MW-unique-key1: then-2014 carries EF BB BF, now-2026 does not, and
        # tests/test_headword_snapshots.py pins "no BOM" for every now-2026 list —
        # so the first real regeneration injected a BOM, turned the first headword
        # into "\ufeffa" for every plain-utf-8 reader (dropping `a` from the set)
        # and reddened that pin. The standing rule (FINDINGS §37, CLAUDE.md
        # "Encoding") is "preserve the file's existing BOM state on write" — the
        # file's OWN state, never the ancestor's. A brand-new output is BOM-free.
        enc = "utf-8-sig" if os.path.exists(out) and _has_bom(out) else "utf-8"
        with open(out, "w", encoding=enc, newline="\n") as fh:
            fh.write("\n".join(keys) + "\n")
        written.append(out_name + (" [BOM]" if enc == "utf-8-sig" else ""))
        if pin and pin_n != len(keys):
            drifted.append((out_name, pin_n, len(keys)))
        delta.append((f, out_name, pin_n, len(keys), enc == "utf-8-sig"))
    print(f"\nWrote {len(written)} now-2026/ snapshots (pinned names, written in place):")
    for w in written:
        print("  now-2026/" + w)
    if skipped:
        print(f"\nSkipped {len(skipped)}:")
        for s in skipped:
            print("  " + s)
    report_name = "NOW_COUNT_DELTA.md" if code is None else f"NOW_COUNT_DELTA.{code}.md"
    if drifted:
        print(f"\nPIN DRIFT — pinned name kept, drift recorded in {report_name} "
              "(re-pinning = data-refresh PR: test floors, prose numbers, consumers):")
        for name, was, now_n in drifted:
            print(f"  {name}: pinned {was}, regenerated {now_n}")
    if not written:
        print("ERROR: 0 now-2026/ snapshots written — every list lacked its source. "
              "This exporter is FAIL-CLOSED (H6518): exiting NON-ZERO instead of "
              "reporting success.\n"
              f"  Looked for csl-orig under: {ORIG}\n"
              + (f"  PD source: {PD_SRC} (exists: {os.path.exists(PD_SRC)})\n" if code in (None, "PD") else "") +
              "  Point CSL_ORIG_V02 at the csl-orig/v02 checkout and retry, e.g.:\n"
              "    CSL_ORIG_V02=/path/to/csl-orig/v02 python3 HeadwordLists/headword_diff.py now",
              file=sys.stderr)
        return 1
    # count-delta sidecar: the pinned name freezes its first-generation count;
    # this table is where the live counts live between deliberate re-pins.
    md = ["# now-2026/ — pinned-name count delta (regeneration record)",
          "",
          "_Generated by [`headword_diff.py now`](../headword_diff.py). Output names are "
          "PINNED: a regen overwrites the existing file in place and never renames it "
          "(H6518), so a pin's `N` is the count at first generation. This table carries "
          "the live counts; re-pinning a name is a deliberate data-refresh PR "
          "(test floors, prose numbers, downstream consumers)._",
          "",
          "| then-2014 snapshot | pinned now-2026 file | pin count | regenerated count | BOM |",
          "|---|---|--:|--:|:-:|"]
    for then_f, out_name, pin_n, now_n, bom in delta:
        pin_txt = str(pin_n) if pin_n is not None else "— (first generation)"
        mark = "" if pin_n in (None, now_n) else " ⚠️"
        md.append(f"| [`{then_f}`](../then-2014/{then_f}) | `{out_name}` | {pin_txt} "
                  f"| {now_n}{mark} | {'✅' if bom else '—'} |")
    md.append("")
    if code is not None:
        md[0] += f" — scoped to {code}"
    with open(os.path.join(NOW2026, report_name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")
    print(f"\nCount-delta record: {os.path.join(NOW2026, report_name)}")
    return 0

def cli(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    now = bool(args and args[0] == "now")
    if now:
        args.pop(0)
    if len(args) > 1 or (args and args[0] not in CODE2DIR):
        print("Usage: headword_diff.py [now] [DICT]", file=sys.stderr)
        return 2
    code = args[0] if args else None
    return write_now(code) if now else main(code)


if __name__ == "__main__":
    sys.exit(cli())
