# Witness origin and claim scope

This addendum complements [the dictionary-family corroboration contract](witness_corroboration_contract.json). It does **not** change P3, the existing family joins, the number of dictionary entries, or the final-card schema. [Machine-readable policy and synthetic canaries](witness_origin_contract.json).

A carrier (web page, book scan, dataset, export) can give access to a witness; it is not necessarily a new witness. A new record states **who or what generated the evidence** (`origin_id`, parent when derivative) and **exactly which claim it can support** (`claim`, `claim_scope`, locator and version when relevant). The same carrier can contain different kinds of evidence, such as source text, translation and editorial notes; register them separately.

| Evidence | What is counted | What it does not count as |
|---|---|---|
| Traditional dictionary or root-list tradition | Independent attribution of the cited gloss/class for the same lemma, homonym and tradition; list membership for inventory | Attestation in a running text; every repetition of a traditional gloss as independent; distinct homonyms agreeing by accident |
| Sanskrit work, edition and passage | An occurrence by work/passage/span; a reading by the particular edition/recension, recording dependence | New occurrences for each mirror or new edition of the same passage; a nearby passage as exact |
| Published translation | Independently attributed translation version, relevant original locus and target language | A new Sanskrit occurrence; an independent source for each host of the same wording |
| Commentary | A separately attributed interpretation at a known locus; quotations retain the origin of the quoted claim | A new translation witness merely because a commentator repeats one |
| OCR, scans, transliteration, model output and mirrors | A route to the original witness, or a candidate pending confirmation against the original | An additional direct reading without checking the parent; a printed source ref if there is a cycle or the origin is unknown |

For readings, an exact match needs a proved correspondence of the actually read text, not merely identical verse numbers. For token counts, preserve text version, passage boundaries and tokenization policy; an independent re-run is a reproducibility check, not a second manuscript. For chronology, keep the separately documented DCS–Dharmamitra lineage in its original scope.

**How to adopt.** Preserve existing family counters. First attach this information as a separate evidence ledger for a small manually checked batch. Then consume it in translation QA without changing the meaning of the legacy member-count interface. Deduplicate by qualified origin and claim scope; keep advisory evidence and unresolved origins visible but out of independent counts. Use only synthetic fixtures for public tests; preserve attribution, rights and access boundaries for actual materials.
