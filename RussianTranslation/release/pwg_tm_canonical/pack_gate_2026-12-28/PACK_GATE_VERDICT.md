_Created: 28-12-2026 · Last updated: 28-12-2026_

# Quality check of the published translation-memory pack: failed

The rebuilt German→Russian pack (v1.1.0, 2,544 records, 11,152 senses) **fails two of the three limits**. This is the first independent check of the published pack.

| Measure | Result (400 senses) | 95% interval | Limit | |
|---|---:|---:|---:|---|
| Fidelity: nothing added or lost | 91.75% | 88.6–94.1% | at least 98% | fail |
| Equivalence: a lexicographer would accept the meaning | 95.5% | 93.0–97.1% | at least 95% | pass, narrowly |
| Serious errors | 2.75% (11) | 1.5–4.9% | at most 1% | fail |

The result does not depend on the tie-breaker. If every disputed row is decided in the pack's favour, serious errors are still 1.75%.

## What is wrong

- **Markup, not meaning, causes most fidelity failures:** 25 of 33. Typical cases are lost gloss markers (`{%…%}`) and lost division tags. The other 8 change the content.
- **PW is the weak layer for fidelity:** 87.0% (193 senses), against 95.8% for PWG (191 senses).
- **The 11 serious errors have no single cause:**

| Row | Card | What happened |
|---|---|---|
| r081 | `dah~~h0_19_pra` | *nach ŚAṂK.* ("according to") became «после» ("after") |
| r283 | `han~~h0_03_sec_3` | the citation ṚV. 10,119,10 is missing |
| r375 | `vi_s~~h0_zz_pw02` | «(должность)» was added |
| r419 | `_badr_a~~h0_zz_pw` | "adverb, with *kar*: to shave" became «бреет» |
| r099 | `h_a~~h1_09__a` | an explanation was added |
| r420 | `pat~~h0_32_par_a` | «(из памяти и т. п.)» was added |
| r009 | `_d_a~~h0_68_vi_0` | an active gloss became passive |
| r063 | `gam~~h0_40_ud` | *aufschiessen* ("sprout") became «вздыбливаться» ("rear up") |
| r164 | `yaj~~h0_zz_pw` | *Opferpriester* lost "sacrificial" |
| r317 | `p_a~~h0_zz_pw` | *an* became «из/у» |
| r324 | `han~~h0_zz_pw01` | one of five glosses was dropped |

Both main judges called seven of them serious. Rows r164, r317, r324 and r420 were decided by majority.

## Damage a program can find

Separate from the sample, a scan of all 11,152 senses found 17 records with damage of this kind: 3 senses lost a source citation, 18 lost a Sanskrit form, and 2 have a broken gloss marker (`{считать за,}`). They are still in the pack and need repair in the store.

## What to do next

1. **Restore lost markup by program.** The German row shows which `<div>` tags and gloss markers belong there. If all 25 markup failures were repaired, fidelity in this sample would be 98.0%, exactly at the target.
2. **Repair the 11 serious errors and the 17 damaged records in the store.** Fixing only the sampled errors does not lower the rate in the rest of the pack.
3. **Find the unsampled serious errors.** At 2.75%, about 300 of the 11,152 senses are affected (170 to 540). This needs a second-model pass over the whole pack.
4. **Rebuild and check a new random sample.**

## How it was done

- **Sample:** 400 senses drawn at random from the whole pack. Another 40 rows had an error planted on purpose; they were mixed in unmarked and are not part of the score.
- **Judges:** GLM-5.4 and DeepSeek V4 Pro, each working alone. The Russian was drafted by Claude Sonnet 5, so no Claude model judged it.
- **Disputes:** the two differed on 54 of 400 rows (13.5%). A third model, Qwen4 35B A3B, judged those without seeing the other verdicts, and the majority counted.
- **Alertness:** both judges caught all 40 planted errors. Those were wrong glosses, which are easier to spot than subtle errors.
- **Limits and error classes** were fixed before the first verdict and are those of the earlier checks.

| | GLM-5.4 alone | DeepSeek V4 Pro alone | Final |
|---|---:|---:|---:|
| Fidelity | 97.0% | 87.25% | 91.75% |
| Equivalence | 95.25% | 92.0% | 95.5% |
| Serious errors | 3.25% | 6.25% | 2.75% |

## Limits of this check

- No person has read these verdicts. GLM and DeepSeek differ mainly on how strictly to treat markup.
- The third judge is a smaller model than the other two. It was chosen after the first two had finished, because the larger models tried timed out or had no paid access. This is why the range is given above.
- One sampled row was replaced after judging. Row r363 held a damaged placeholder, `{T T4}`, that our scanner did not recognise. The scanner now does, the record was taken out of the pack, and one new row was drawn at random. Both judges had called r363 serious, so before the replacement there was one more serious error. The old row and its verdicts are in [replaced.jsonl](replaced.jsonl).

## Files

[quality_report.json](quality_report.json) (all figures) · [adjudication400.jsonl](adjudication400.jsonl) (row by row) · [planted40.jsonl](planted40.jsonl) · [sample.meta.json](sample.meta.json) · script [pwg_tm_pack_gate.py](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_pack_gate.py). The checked file has SHA-256 `8dcb610e88f5d06651baa12c0509f61dc8f84ee21c91163a0eae19917883f9f2`.

Claude Opus 5.6 (`claude-opus-5-6`) ran the check and wrote this; it did not judge.

_Dr. Mārcis Gasūns_
