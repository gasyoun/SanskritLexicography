# GLOSSARY — canonical Sanskrit-data terminology

_Created: 08-07-2026 · Last updated: 20-12-2026_

**Epistemic sibling of [`FINDINGS.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md).** FINDINGS holds facts; this file holds the act it cannot: **defining** the terms those facts are stated in. **It aggregates, it does not supersede** (MG ruling, 08-07-2026): each entry gathers where a term is already used/defined and states the working definition, but existing in-context definitions stand — an entry's job is "here is what this means and everywhere it appears," not "this overrides all other definitions." One of the seven episteme registries minted under [H356](https://github.com/gasyoun/Uprava/blob/main/handoffs/archive/H356-Opus_csl-corrections_epistemic-sibling-registries_08.07.26.md); the full set is on the [episteme dashboard](https://gasyoun.github.io/SanskritLexicography/episteme/). Its infra twin is [`Uprava/GLOSSARY.md`](https://github.com/gasyoun/Uprava/blob/main/GLOSSARY.md).

**How to read an entry.** Each opens with the shared **importance dot** (🔴 3 · 🟠 2 · 🟡 1) — here rating **how costly the term is to get wrong** (🔴 = a confusion that has actually poisoned data). Then `Means:`, `Not:` (the common confusion to avoid), `Canonical in:` (where the term is authoritative), and an `↔ Interlinks:` line (the episteme entries that use or depend on the term). Auto-assist only: token-frequency across the hubs *surfaces* undefined jargon; humans write the definitions.

**Categories** (below) group the terms by *what kind of thing the term names* — keying/normalization, record structure, grammar/morphology, citation — so a reader can scan by concern rather than alphabetically.

---

## A. Transliteration & normalization keys
*Terms for the machine keys that join Sanskrit strings across schemes — where most poison-the-data confusions live.*

### form_key
🔴 **Means:** a comparison key for IAST forms that preserves vowel quantity. Transcode SLP1 first. Lossy folds such as final visarga removal make a match a candidate for review.
**Not:** blanket NFD-decompose + strip-combining-marks — that destroys vowel length (`ā`→`a`) and retroflex (`ṣ`→`s`), and collides `ś`'s acute with the pitch mark (see [FINDINGS §36](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#36-iast-unicode-collides-and-normalises-lossily); the abandoned path is [DEAD_ENDS §5](https://github.com/gasyoun/SanskritLexicography/blob/master/DEAD_ENDS.md)).
**Examples:** `ā` ≠ `a` and `ś` ≠ `ṣ`. Under [Unicode normalization](https://www.unicode.org/reports/tr15/), `ś` and `s` + U+0301 are canonically equivalent. Preserve the source string and its accent convention. An acute on the vowel of `agní` marks pitch, while the acute in `ś` belongs to the consonant.
**Canonical in:** [`form_key` in sanskrit_util](https://github.com/sanskrit-lexicon/sanskrit-util/blob/main/py/sanskrit_util/__init__.py).
↔ Interlinks: [ASSUMPTIONS §2](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) (one-scheme-keys-all premise) leans on this key existing · [DEAD_ENDS §5](https://github.com/gasyoun/SanskritLexicography/blob/master/DEAD_ENDS.md) is the NFD+strip anti-pattern this term is defined *against* · [RECIPES §2](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) is the transcode-then-join that uses it correctly.

### SLP1 vs IAST
🔴 **Means:** two transliteration schemes — SLP1 (ASCII-safe, one char per phoneme, native PWG `key1` join key) and IAST (diacritic Unicode).
**Not:** interchangeable in DCS-derived files — `dcs_lemma_summary.json` is SLP1-keyed, `dcs_lemma_renou.json` is IAST-keyed; a join must transcode one side (FINDINGS §7; [ASSUMPTIONS §2](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md)).
**Examples:** SLP1 `aByAsa` = IAST `abhyāsa` · SLP1 `S` = `ś`, `z` = `ṣ` · SLP1 `M` = anusvāra `ṃ`.
**Canonical in:** [FINDINGS §7](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#7-dcs-lemma-data-is-keyed-in-two-transliterations) · transcoder in [`sanskrit-util`](https://github.com/sanskrit-lexicon/sanskrit-util).
↔ Interlinks: [ASSUMPTIONS §2](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) is the premise that a single scheme keys all DCS files (false) · [DEAD_ENDS §5](https://github.com/gasyoun/SanskritLexicography/blob/master/DEAD_ENDS.md) is the lossy NFD bridge between the two · [RECIPES §2](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) transcodes one side before the DCS↔CDSL join.

### key1 vs key2
🟠 **Means:** `key1` is a computational headword key. `key2` is a source-oriented transcription which can carry accents, boundaries or editorial marks.
**Not:** a unique record identifier or proof of identity across dictionaries. Check the snapshot, scheme, morphology and homonyms.
**Examples:** PWG `agni/` (agní) retains accent information absent from `agni`. Compare [AP and BHS](HeadwordLists/README.md) for different conventions within a single snapshot year.
**Canonical in:** [FINDINGS §23](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#23-apte-is-three-dictionaries-keys-differ-stem-vs-nominative).
↔ Interlinks: [ASSUMPTIONS §1](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) (DCS lemma == CDSL headword) is a join that uses `key1` to retrieve candidates · [RECIPES §5](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) (union headword index) is built by folding every dict on `key1`, never `key2`.

---

## B. Dictionary record structure
*Terms for how a dictionary's records are laid out — what a walk over them will (and will not) reach.*

### headword vs lemma
🔴 **Means:** a *headword* is a dictionary heading. CDSL encodes a lookup form in `key1` and a source-oriented form in `key2`. A *lemma* groups corpus forms under a lexical analysis. A DCS lemma identifier and a CDSL record identifier belong to separate systems.
**Not:** interchangeable — 18.6% of DCS lemmas have no CDSL headword at all (FINDINGS §12); they are keyed and populated independently (see [ASSUMPTIONS §1](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md)).
**Examples:** In the [archived PWG XML](HeadwordLists/then-2014/PWG-fehlerhaft-1661.txt), `<key1>aSvakandikA</key1>` gives the key and `<L>7038</L>` identifies the record within that dictionary snapshot.
**Canonical in:** [FINDINGS §12](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#12-a-fifth-of-dcs-lemmas-have-no-cdsl-headword) · [union_headwords.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/union/union_headwords.tsv).
↔ Interlinks: [ASSUMPTIONS §1](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) is the join that blurs the two, measured 81.4% linked · [RECIPES §2](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) is the DCS↔CDSL crosswalk that keeps them distinct · [GAPS §4](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md) (homonym token freq) is the frontier the unlinked lemmas fall into.

### homonym index
🔴 **Means:** distinguish a printed homonym number, a record’s position among equal keys in one ordered snapshot, and the senses within that record.
**Not:** interchangeable identifiers. Preserve the dictionary, snapshot and record ID. Keep a missing printed number unknown.
**Examples:** PWG sub-card suffix `~~h0` denotes the first record in the group. Its printed number can be 1 or absent. Reordering records can change positions. See the [PWG conventions](AGENTS.md).
**Canonical in:** [FINDINGS §16](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#16-giant-verb-roots-sit-at-non-zero-homonym-indexes).
↔ Interlinks: [ASSUMPTIONS §3](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) is the `bufs[0]` premise this term refutes · [GAPS §4](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md) (homonym token frequency) is what stays unreachable while a walk mis-assumes index 0.

### ls source map
🟠 **Means:** `ls_source_map.json` / `ls_resolver.py` — the mapping from a PWG `<ls>` citation siglum to a dated primary source (and its scanned-edition page URL).
**Not:** complete — recognises 72.4% of PWG `<ls>` keys (45 dated sources); the unrecognised 27.6% is late catalogues/secondary literature (FINDINGS §20). Also not a fold-key: sigla families bundle several works (§45).
**Examples:** `<ls>RV.</ls>` → Ṛgveda · `<ls>MBh.</ls>` → Mahābhārata · an unrecognised late-catalogue siglum (the 27.6%).
**Canonical in:** [FINDINGS §20](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#20-the-ls-source-map-recognises-724-percent-of-pwg-citations) · tool `ls_resolver.py`.
↔ Interlinks: [ASSUMPTIONS §5](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) (a shared tag means one thing) is the confound that makes an `<ls>` siglum polysemous · [CONTRADICTIONS §6](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) (SKD/VCP fusion) is why a raw `<ls>` count under-reads indigenous citation.

---

### Definition form and semantic relation

🔴 **Means:** definition form describes the presentation of a gloss or group of glosses. Semantic relation describes what the source asserts about the headword and its explanation.
**Not:** a comma between translations cannot establish synonymy of Sanskrit lexemes or a boundary between senses.
**Examples:** MW *pratipad* has a list of English glosses. A reference to a second Sanskrit headword may instead express a cross-reference.
**Canonical in:** [review protocol](data/LEXICAL_AUDIT.md#independent-review).
↔ Interlinks: [definition typology](data/DEFINITION_TYPOLOGY_WS2_4_2026.md).

## C. Grammar & morphology
*Terms naming grammatical or morphological categories — most need accent or catalogue data the corpus alone cannot supply.*

### gaṇa
🟠 **Means:** a Pāṇinian verb present-class group (bhvādi = class 1, tudādi = class 6, …); the axis on which some homonym roots split.
**Not:** recoverable from an unaccented corpus — only 5 of 38 DCS-lumped homonym groups are gaṇa-splittable; class I vs VI needs pitch accent the corpus lacks (FINDINGS §2, §8).
**Examples:** bhvādi = class 1 (`bhū`) · tudādi = class 6 (`tud`) · divādi = class 4 (`div`).
**Canonical in:** [FINDINGS §2](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#2-homonym-token-splitting-has-a-hard-morphological-ceiling) · vidyut dhātupāṭha.
↔ Interlinks: [CONTRADICTIONS §1](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) (Whitney accent) is the accent signal a gaṇa split would need · [RECIPES §1](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) (accent recipe) is where that signal is recovered when it exists.

### Renou period-state
🟠 **Means:** a diachronic era tag I–V (Vedic → late) assigned per entry from multi-signal evidence (`ls`/`dcs`/`bhs`/`wl`), covering 770k entries in 8 dicts.
**Not:** reliable on high-frequency closed-class words — DCS homograph collapse gives `ca`/`idam` the union of all their homographs' eras (spuriously broad); apply a min-support gate (FINDINGS §14).
**Examples:** Vedic (I) `índra` · a kāvya-only word tagged Classical (later) · a closed-class word (`ca`) spuriously spanning all eras.
**Canonical in:** [`RENOU.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/RENOU.md).
↔ Interlinks: [ASSUMPTIONS §1](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) (DCS==CDSL) is the join feeding the `dcs` era signal · [GAPS §5](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md) (Stopovye) is the closed-class residue the min-support gate leaves unmeasured.

### varga
🟠 **Means:** a consonant series (5 groups: guttural/palatal/cerebral/dental/labial) aggregating the 25 sparśa varṇas; the unit of the DCS diachrony analysis.
**Not:** a phonetically shifting distribution over time — series composition is near epoch-stable (Cramér's V = 0.037 across ~2 kyr); p-values carry no signal at DCS scale (FINDINGS §62).
**Examples:** guttural (ka-varga: k kh g gh ṅ) · dental (ta-varga: t th d dh n) · labial (pa-varga: p ph b bh m).
**Canonical in:** [FINDINGS §62](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#62-varga-distribution-is-almost-epoch-stable-cramérs-v--0037--and-the-gasūns-2014-dissertation-prose-read-its-own-χ²-table-backwards) · manifest `varga-series-diachrony`.
↔ Interlinks: [CONTRADICTIONS §2](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) is the prose-vs-χ² reversal this stability result corrects · [RECIPES §4](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) is the varga-diachrony recipe that produces the series counts.

### Zaliznyak index (a–f accent axis)
🟡 **Means:** a compact per-word grammar token scheme (335 tokens over 98,639 PWG headwords) plus a Vedic accent-mobility axis (a–f schemes) encoded from Whitney's declension rules.
**Not:** a proven translation aid — a blind A/B showed injecting the grammar token does NOT improve DE→RU translation, so it stays structured-data-only (FINDINGS §4); the accent axis is Vedic-only (Classical entries lack `/`).
**Examples:** a compact grammar token on a PWG headword · the Vedic a–f accent-mobility scheme · Classical entries lack the `/` mark (no axis).
**Canonical in:** [`ZALIZNYAK_INDEX.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/ZALIZNYAK_INDEX.md) · manifest `zaliznyak-grammar-index`.
↔ Interlinks: [CONTRADICTIONS §1](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) (Whitney accent) is the source the a–f axis is encoded from · [RECIPES §1](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) (accent recipe) shares that accent-mobility groundwork.

### dhātupāṭha citation form
🟠 **Means:** the canonical listing form of a verbal root in the Pāṇinian root-catalogue, used as the normalization target (CANON) for root-recovery joins.
**Not:** the same as vidyut's surface forms (which keep the thematic `-a` and must NOT seed CANON), nor a stem grab (`sada` for `sad`) — normalize to citation form before comparing; grep vidyut as `ancu`, not SLP1 `aYc`, and strip anubandha `~ \ ^` (§63).
**Examples:** `sad` (root) not `sada` (stem grab) · vidyut surface `ancu` not SLP1 `aYc` · strip anubandha markers `~ \ ^`.
**Canonical in:** [`mw_roots.tsv`](https://github.com/sanskrit-lexicon/csl-orig/blob/main/v02/mw/mw_roots.tsv) · [FINDINGS §35](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#35-root-recovery-tiers-err-on-root-form-not-identity).
↔ Interlinks: [CONTRADICTIONS §5](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) (Krylov/vidyut) is where vidyut's surface forms diverge from CANON · [GAPS §11](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md) (verb-form frequency) is the layer these root joins feed.

---

## D. Citation
*The term for how a source-reference is expressed — the register confound that breaks any raw cross-dict citation count.*

### `<ls>` / iti register
🟠 **Means:** the two ways dictionaries cite sources — Western `<ls>` markup tags (PWG/MW) vs the indigenous `iti`/quotation register (SKD/VCP/KRM).
**Not:** comparable by a raw `<ls>` counter — SKD's ~80k citations, KRM's densest-in-corpus 6.00/entry all score zero under an `<ls>` detector; and a "space-preceded" `iti` counter hides `<s>iti` (~2/3 of KRM's citations). Control for register before ranking (FINDINGS §26).
**Examples:** Western `<ls>RV.</ls>` (PWG/MW) · indigenous `… iti` quotation (SKD/VCP) · `<s>iti` hidden from a space-preceded counter.
**Canonical in:** [FINDINGS §26](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md#26-citation-density-is-register-bound-not-comparable-raw).
↔ Interlinks: [ASSUMPTIONS §5](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) (a shared tag means one thing) is the premise this register split breaks · [CONTRADICTIONS §6](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) (SKD/VCP fusion) is the same register confound seen at corpus scale.

---

## Conclusions

- **The vocabulary is dominated by keying and scheme traps.** Category A alone (form_key, SLP1 vs IAST, key1 vs key2) accounts for the terms most costly to get wrong — the 🔴 dots cluster where a machine key is mistaken for a universal join surface. Nearly every entry's `Not:` line is a real confusion that has poisoned data, not a hypothetical.
- **The other six episteme docs are written *in* this vocabulary.** Each term's `↔ Interlinks:` line lands on an ASSUMPTIONS premise, a CONTRADICTIONS reversal, a DEAD_ENDS anti-pattern, or a RECIPES fix that only makes sense once the term is pinned down — the glossary is the shared language, not a side reference.
- **The recurring lesson matches ASSUMPTIONS:** transcode/normalize through [`sanskrit-util`](https://github.com/sanskrit-lexicon/sanskrit-util) and count meanings, not markers. `form_key` vs NFD, `key1` vs `key2`, `<ls>` vs `iti` are three faces of the same rule.
- **Grammar/morphology terms (category C) share one ceiling:** gaṇa, the Zaliznyak accent axis, and the Renou period-state all need accent or catalogue evidence the unaccented corpus cannot supply — a definitional limit, not a bug to fix.
- **It aggregates, it does not supersede.** Each entry points at where the term is already authoritative; the glossary's job is to make those scattered in-context definitions findable and consistent, so a fresh session reads the other registries without re-deriving what a word means.

---

_Dr. Mārcis Gasūns_
