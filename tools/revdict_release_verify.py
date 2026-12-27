#!/usr/bin/env python3
"""Reverse Dictionary of Sanskrit (rd-v1.1.0) — release-asset verifier.

Recomputes the headline numbers of the released master list
`266820-reverse-Gasuns.txt` from the bytes alone and checks them against the
frozen invariants stated in the release documentation
(ReverseDictionary/DATASHEET.md, LICENSE-DATA.md, SCHEMA.md, README.md and the
rd-v1.1.0 release notes, 27-12-2026).

This is the reproducibility instrument behind the A76 JOHD data-paper draft
(GTD ZRD6): the paper quotes the numbers printed here, and this script is the
only place they are computed. It does not trust any derived file; it reads the
downloaded release asset.

What it checks
--------------
* integrity   — SHA-256 925e696f…150b9970, 4,135,335 bytes, 266,820 data lines
* shape       — UTF-8 with leading BOM, CRLF everywhere except the final line
                (unterminated), one tab per line, exactly 2 columns
* uniqueness  — every `headword` string distinct (266,820 of 266,820); zero
                exact-duplicate lines; all lines Unicode NFC
* composition — the 12 `source_code` values and their exact row counts
* residue     — the documented 99 encoding-residue rows (69 Devanagari,
                26 HTML-entity fragments, 4 `$`) plus the further 63 rows
                that carry `|`, `L`, digits, `ṉ` or `:`
* distribution— top final letters, headword-length min/max/mean, and the
                legacy `ç` spelling count (occurrences and rows; `ś` is absent)

Usage
-----
    python3 tools/revdict_release_verify.py --file 266820-reverse-Gasuns.txt
    python3 tools/revdict_release_verify.py --file 266820-reverse-Gasuns.txt --json

The file is the GitHub release asset
(https://github.com/gasyoun/SanskritLexicography/releases/tag/rd-v1.1.0) or
the identical Zenodo deposit; `sha256sum -c SHA256SUMS` is the one-line form.

Exit codes: 0 all invariants hold · 1 a mismatch was found · 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# --- frozen invariants (rd-v1.1.0, 27-12-2026) ------------------------------

EXPECTED_SHA256 = "925e696f533d5a9607ea90fb71fae2d2e51d2cc3cb21f332c81cc43e150b9970"
EXPECTED_BYTES = 4_135_335
EXPECTED_LINES = 266_820

EXPECTED_SOURCE_COUNTS = {
    "": 131_916,  # implicit default: PWK + Schmidt Nachträge
    "M": 57_177,  # Monier-Williams 1899
    "A": 21_081,  # Apte (rev. 1957-59)
    "H": 12_552,  # Edgerton, BHS 1953
    "S": 10_311,  # Schmidt, Nachträge 1928
    "G": 7_551,   # Böhtlingk & Roth, PWG 1855-75
    "B": 6_851,   # Burnouf 1866
    "I": 6_714,   # Dīkshitar, Purana Index 1951-55
    "R": 6_620,   # Shabda-Sagara
    "N": 3_551,   # Sørensen, Index to the Names in the Mahabharata 1904-14
    "P": 1_919,   # Vettam Mani, Puranic Encyclopaedia 1979
    "V": 577,     # Tarkavācaspati, Vachaspatyam 1873-84
}

EXPECTED_CEDILLA_OCCURRENCES = 40_029  # legacy `ç` for ś; `ś` occurs 0 times
EXPECTED_RESIDUE_DOCUMENTED = 99        # 69 Devanagari + 26 entity + 4 '$'
EXPECTED_RESIDUE_DEVANAGARI = 69
EXPECTED_RESIDUE_ENTITY = 26            # 25 `&tod;` + 1 `&dcirc;`
EXPECTED_RESIDUE_DOLLAR = 4
EXPECTED_RESIDUE_EXTRA = 63             # | 25 L, 23 |, 12 digits, 2 ṉ, 1 :

# The IAST character set the headwords are expected to use (plus the legacy
# ç that stands for ś throughout the compilation, and the diacritic ṇ etc.).
_IAST = set("aāiīuūṛṝḷḹeoṃḥkhgṅcjñṭḍṇtdnpbmyrlvśṣsç")


def _devanagari(s: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in s)


def analyse(path: Path) -> dict:
    """Return the measured summary for one release-asset file."""
    raw = path.read_bytes()
    out: dict = {
        "file": str(path),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bom": raw[:3] == b"\xef\xbb\xbf",
    }
    out["crlf"] = raw.count(b"\r\n")
    out["lf"] = raw.count(b"\n")
    out["final_line_terminated"] = raw.endswith(b"\n")

    text = raw.decode("utf-8-sig")
    lines = text.split("\r\n")
    out["data_lines"] = len(lines)

    rows = [ln.split("\t") for ln in lines]
    out["bad_columns"] = sum(1 for r in rows if len(r) != 2)
    if out["bad_columns"]:
        return out
    codes = collections.Counter(r[0] for r in rows)
    out["source_counts"] = dict(codes)
    out["source_codes_used"] = len(codes)

    headwords = [r[1] for r in rows]
    out["unique_headwords"] = len(set(headwords))
    out["duplicate_lines"] = len(lines) - len(set(lines))
    out["nfc_ok"] = all(unicodedata.normalize("NFC", h) == h for h in headwords)

    out["cedilla_occurrences"] = sum(h.count("ç") for h in headwords)
    out["cedilla_rows"] = sum("ç" in h for h in headwords)
    out["sacute_occurrences"] = sum(h.count("ś") for h in headwords)

    dev = {h for h in headwords if _devanagari(h)}
    ent = {h for h in headwords if "&" in h}
    dol = {h for h in headwords if "$" in h}
    documented = dev | ent | dol
    extra = {
        h for h in headwords
        if h not in documented and any(ch not in _IAST for ch in h)
    }
    out["residue_documented"] = len(documented)
    out["residue_devanagari"] = len(dev)
    out["residue_entity"] = len(ent)
    out["residue_dollar"] = len(dol)
    out["residue_extra"] = len(extra)

    out["final_letters_top"] = collections.Counter(
        h[-1] for h in headwords
    ).most_common(10)
    lengths = [len(h) for h in headwords]
    out["headword_len_min"] = min(lengths)
    out["headword_len_max"] = max(lengths)
    out["headword_len_mean"] = round(sum(lengths) / len(lengths), 2)
    out["headword_len_mode"] = collections.Counter(lengths).most_common(1)[0]
    return out


def compare(m: dict) -> list[str]:
    """List human-readable mismatches against the frozen invariants."""
    problems: list[str] = []

    def want(label: str, got, exp) -> None:
        if got != exp:
            problems.append(f"{label}: got {got!r}, expected {exp!r}")

    want("sha256", m.get("sha256"), EXPECTED_SHA256)
    want("bytes", m.get("bytes"), EXPECTED_BYTES)
    want("bom", m.get("bom"), True)
    want("data_lines", m.get("data_lines"), EXPECTED_LINES)
    want("final_line_terminated", m.get("final_line_terminated"), False)
    want("bad_columns", m.get("bad_columns"), 0)
    want("source_counts", m.get("source_counts"), EXPECTED_SOURCE_COUNTS)
    want("source_codes_used", m.get("source_codes_used"), len(EXPECTED_SOURCE_COUNTS))
    want("unique_headwords", m.get("unique_headwords"), EXPECTED_LINES)
    want("duplicate_lines", m.get("duplicate_lines"), 0)
    want("nfc_ok", m.get("nfc_ok"), True)
    want("cedilla_occurrences", m.get("cedilla_occurrences"), EXPECTED_CEDILLA_OCCURRENCES)
    want("sacute_occurrences", m.get("sacute_occurrences"), 0)
    want("residue_documented", m.get("residue_documented"), EXPECTED_RESIDUE_DOCUMENTED)
    want("residue_devanagari", m.get("residue_devanagari"), EXPECTED_RESIDUE_DEVANAGARI)
    want("residue_entity", m.get("residue_entity"), EXPECTED_RESIDUE_ENTITY)
    want("residue_dollar", m.get("residue_dollar"), EXPECTED_RESIDUE_DOLLAR)
    want("residue_extra", m.get("residue_extra"), EXPECTED_RESIDUE_EXTRA)
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file", required=True, help="path to 266820-reverse-Gasuns.txt")
    ap.add_argument("--json", action="store_true", help="emit the summary as JSON")
    args = ap.parse_args(argv)

    path = Path(args.file)
    if not path.is_file():
        print(f"error: no such file: {path}", file=sys.stderr)
        return 2
    try:
        m = analyse(path)
    except (OSError, UnicodeDecodeError) as exc:  # unreadable / not UTF-8
        print(f"error: {exc}", file=sys.stderr)
        return 2

    problems = compare(m)
    if args.json:
        print(json.dumps({"summary": m, "problems": problems}, ensure_ascii=False, indent=2))
    else:
        print(f"file:  {m['file']}")
        print(f"sha256 {m['sha256']}  ({m['bytes']} bytes)")
        print(f"lines {m['data_lines']}  BOM {m['bom']}  CRLF {m['crlf']}  "
              f"final line terminated: {m['final_line_terminated']}")
        print(f"source codes ({m['source_codes_used']}): "
              + ", ".join(f"{k or '(empty)'}={v}" for k, v in
                          sorted(m["source_counts"].items(),
                                 key=lambda kv: (-kv[1], kv[0]))))
        print(f"unique headwords {m['unique_headwords']}  duplicates {m['duplicate_lines']}"
              f"  NFC ok {m['nfc_ok']}")
        print(f"ç occurrences {m['cedilla_occurrences']} (rows {m['cedilla_rows']}), "
              f"ś occurrences {m['sacute_occurrences']}")
        print(f"residue documented {m['residue_documented']} "
              f"(devanagari {m['residue_devanagari']}, entity {m['residue_entity']}, "
              f"dollar {m['residue_dollar']}); extra {m['residue_extra']}")
        print("final letters top: " + ", ".join(f"{ch} {n}" for ch, n in m["final_letters_top"]))
        print(f"headword length: min {m['headword_len_min']} max {m['headword_len_max']} "
              f"mean {m['headword_len_mean']} mode {m['headword_len_mode'][0]} "
              f"({m['headword_len_mode'][1]})")
        if problems:
            print("\nINVARIANT MISMATCHES:")
            for p in problems:
                print("  -", p)
        else:
            print("\nALL INVARIANTS HOLD — rd-v1.1.0 release asset verified.")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
