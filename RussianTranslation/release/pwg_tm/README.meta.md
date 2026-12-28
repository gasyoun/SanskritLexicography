# Metadoc — release/pwg_tm/README.md

_Created: 24-12-2026 · Last updated: 28-12-2026_

- **Purpose.** Describes the released PWG translation-memory pack: contents, licence, checks, how to cite.
- **Audience.** Anyone downloading or citing the pack; agents building the next version.
- **Not part of the release.** The released pack is 12 files; this note is not one of them.
- **Governing docs.** [Field mapping](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/PWG_TM_EXPORT_PROFILE_TMX_TEI_ONTOLEX.md) ·
  [`rights_for()`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_canonical.py) for the licence.

| Date | Version | Change |
|---|---|---|
| 14-08-2026 | v1.0.0 | First release, 2,392 records, labelled CC BY 4.0 |
| 24-12-2026 | v1.0.1 | Restored the source text in 79 records that held `{Tn}` placeholders |
| 24-12-2026 | v1.0.2 | Licence corrected to CC BY-NC-SA 3.0; 16 Halle cards left out; 2,376 records |
| 28-12-2026 | v1.1.0 | Rebuilt from the live store, 2,544 records; first quality check, [failed](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/pack_gate_2026-12-28/PACK_GATE_VERDICT.md); GitHub only |

**Backlog.**

1. Ask Halle for a licence statement, then decide whether the 78 cards can return.
2. Repair the errors found by the quality check in the store, rebuild, and check again.
3. Run `jing` and `pyshacl`, which were not installed when v1.0.2 and v1.1.0 were checked.

_Dr. Mārcis Gasūns_
