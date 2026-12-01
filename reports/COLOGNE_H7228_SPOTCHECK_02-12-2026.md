# Cologne entry census v2 — 10-row hand spot-check (H7228)

_Created: 02-12-2026 · Last updated: 02-12-2026_

_Data: csl-orig @ `55e8addb` · census v2 (`reports/cologne_entry_census.tsv.gz`, 4,502,111 rows) · Executor: DeepSeek Flash (`deepseek-v4.1-flash`, OpenCode) · Handoff: [H7228](https://github.com/gasyoun/Uprava/blob/main/handoffs/H7228-DeepSeek_SanskritLexicography_h7223-record-boundary-parser_23.10.26.md)_

Acceptance invariant 4 of [H7228](https://github.com/gasyoun/Uprava/blob/main/handoffs/H7228-DeepSeek_SanskritLexicography_h7223-record-boundary-parser_23.10.26.md): a fixed sample of census rows must be
re-checked against `git show`, independently of the parser. The sample is the deterministic
`random.Random(7228)` draw over the sorted dataset, the same ten rows `--check` prints.

Per row the checker (`tools/cologne_census_spotcheck.py`) locates the record's span in the commit's
**post-image** blob and the same record in the **pre-image**, then compares their text. `CONFIRMED`
means the named commit really changed that record (a new record reads `ABSENT` before, which is also a
real change). The check never consults the parser's line attribution, so a parser that mis-maps added
lines to records cannot pass it.

| # | commit | dict | L | kind | record text after (post-image) | before (pre-image) | verdict |
|---|---|---|---|---|---|---|---|
| 1 | `5e0f026947` | mw | 119755 | add | <L>119755<pc>607,3<k1>paryAkzip<k2>pary-A-kzip<e>1 ⏎ <s>pary-A-√ kzip</s> ¦ <ab>P.</ab> <s>-kzipati</s>, to wind round,  | ABSENT | CONFIRMED |
| 2 | `5e0f026947` | vcp | 27595 | add | <L>27595<pc>3913,a<k1>DmAta<k2>DmAta ⏎ DmAta¦ tri0 DmA--kta . 1 saMDukzite SvAsaBUyizWatayA dIrGaBAvena ⏎ <>2 lakzyamARe | ABSENT | CONFIRMED |
| 3 | `5e0f026947` | wil | 2190 | add | <L>2190<pc>047<k1>apAcya<k2>apAcya ⏎ {#apAcya#}¦ mfn. ({#-cyaH-cyA-cyaM#}) ⏎ .²1 Southern, southerly. | ABSENT | CONFIRMED |
| 4 | `91b6780d1b` | skd | 35576 | mod | <L>35576<pc>5-072<k1>SitaM<k2>SitaM ⏎ SitaM¦, tri, (So tanUkaraRe + ktaH . “SAcCoranya- ⏎ tarasyAm .” 7 . 4 . 41 . iti i | <L>35576<pc>5-072<k1>SitaM<k2>SitaM ⏎ SitaM¦, tri, (So tanUkaraRe + ktaH . “SAcCoranya- ⏎  | CONFIRMED |
| 5 | `fcea99e836` | lrv | 39721 | add | <L>39721<pc>758-04<k1>samara<k2>samara ⏎ samara¦ {%m.n.%} War, battle, {#yadi samaramapAsya nAsti mftyorBayam#} <ls>Ve.< | ABSENT | CONFIRMED |
| 6 | `aaebd7f0b1` | mw | 47893 | mod | <L>47893<pc>271,2<k1>kApizWala<k2>kApizWala<e>1B ⏎ <s>kApizWala</s> ¦ <lex>m. <ab>pl.</ab></lex> <ab>N.</ab> of a people | <L>47893<pc>271,2<k1>kApizWala<k2>kApizWala<e>1B ⏎ <s>kApizWala</s> ¦ <lex>m. <ab>pl.</ab> | CONFIRMED |
| 7 | `37b4e0391f` | lrv | 04458.1 | add | <L>04458.1<pc>088-01<k1>asulaBA<k2>asulaBa(BA)<type>fem<LP>04458<k1P>asulaBa | ABSENT | CONFIRMED |
| 8 | `4597b6355c` | mw | 77597 | mod | <L>77597<pc>413,3<k1>jara<k2>ja/ra<e>1B ⏎ <s>ja/ra</s> ¦ <lex>m.</lex> the act of wearing out, wasting, <ls>RV. i, 164,  | <L>77597<pc>413,3<k1>jara<k2>ja/ra<e>1B ⏎ <s>ja/ra</s> ¦ <lex>m.</lex> the act of wearing  | CONFIRMED |
| 9 | `04d06196fd` | pw | 221984 | add | <L>221984<pc>7-383-d<k1>stanavatI<k2>stanavatI ⏎ {#stanavatI#}¦ VII. <lex>f.</lex> {%Weib%} <ls>HARAVIJAYA 3,23</ls>. <l | ABSENT | CONFIRMED |
| 10 | `8ddb1f0ef6` | sch | 8391 | mod | <L>8391<pc>115-2<k1>udBa<k2>udBa ⏎ °{%udbha%}¦ <ls>S I,361,2</ls> v.u. (Ko.; {%udbhas tiṣṭhati=samāste)%}; 487,7 (Ko.);  | <L>8391<pc>115-2<k1>udBa<k2>udBa ⏎ °{%udbha%}¦ <ls>S</ls> I, 361, 2 v.u. (Ko.; {%udbhas ti | CONFIRMED |

10/10 CONFIRMED against `git show` (pre/post record text differ in the named commit)

## Reproduction

```sh
python3 tools/cologne_census_spotcheck.py            # 10/10 CONFIRMED, exit 0
python3 tools/cologne_entry_census.py --check --out reports/cologne_entry_census.tsv.gz
```

_Dr. Mārcis Gasūns_
