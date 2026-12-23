### Fixed — PWG TM: placeholders restored in the 79 defective rows (#1987)

- 609 `{Tn}` placeholders are gone from `canonical.v1.jsonl`, the publication TM and the
  `corpus_tm/public_full` bundle; all 2,392 rows are now publishable (was 2,313). The other
  2,313 rows are unchanged.
- The publication TM was exported before H1080 repaired the store and was never refreshed.
  Values come from that repaired store (511 fields), the fragments' own German text (15) and
  the PWG source line (4, the two `banD` rows H1080 had quarantined). No model was called.
  Evidence per field: `RussianTranslation/docs/evidence/PWG_TM_PLACEHOLDER_RESTORE_2026-12-23/ledger.json`.
- The reconciliation gate no longer exempts any row.
- Eight entry IDs contained a placeholder. Three now carry the restored label; five had only
  a layout tag (`<div n="p">`) as label and fall back to the plain entry ID.
