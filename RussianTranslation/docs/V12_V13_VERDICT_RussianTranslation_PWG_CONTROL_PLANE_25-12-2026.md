# V12/V13 VERDICT — PWG translation control plane

_Created: 25-12-2026 · Last updated: 25-12-2026_

Handoff: [H8976](https://github.com/gasyoun/Uprava/blob/main/handoffs/H8976-GLM_SanskritLexicography_sanskritlexicography-pwg-v12-v13-verification_14.12.26.md)
· Reviewed: [Wave 1 report](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/WAVE1_REPORT_RussianTranslation_PWG_CONTROL_PLANE_31-08-2026.md)
at commit `f7703f08b8f57c809c1c175939ca485bb692235a`
· Reviewer: Opus 5.6 (`claude-opus-5-6`), a fresh context, not the Wave 1 implementer (Opus 4.8, `claude-opus-4-8`).

**Second review, 25-12-2026 (GLM-5.4):** the packet is rebuilt at commit `8dd21c56…`, the six probes below now exit 0, and a scoped V12 receipt is signed — see the [second-review verdict](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/V12_V13_SECOND_REVIEW_VERDICT_RussianTranslation_PWG_CONTROL_PLANE_25-12-2026.md). The findings on this page are unchanged.

## Verdict: **PARTIAL** — no legacy writer may be disabled

| ID | Criterion | Result |
|---|---|---|
| V12 | Independent review approves the money and store paths | ❌ **Not approved.** Six documented contracts were broken in the reviewed code. No receipt was signed. |
| V13 | Live canaries obey the fence | ⏸ **Not run: 0 calls, USD 0.** The [verification contract](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/VERIFICATION_RussianTranslation_PWG_CONTROL_PLANE.md) allows the canary only after the review passes, and F4 and F5 were defects in the canary command itself. |

## V12 findings

Each finding has a probe with a positive control that fired, in
[`h8976_v12_review_probes.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/tools/h8976_v12_review_probes.py).
Results: [before](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H8976/v12_probes_before.json) (6 broken)
and [after the repair](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H8976/v12_probes_after.json) (1 broken).

| # | Path | Defect in the reviewed code | State |
|---|---|---|---|
| F1 | store | The canonical-store fence did not list `pwg_ru_translated.jsonl`, the store the promoters write. It listed `final_cards.jsonl`, which no other Python file names. | Repaired |
| F2 | store | The fence compared case-sensitively, so a case variant of a fenced path passed on Windows and macOS. | Repaired |
| F3 | review | `review.verify` accepted a receipt signed over a different bundle, if the commit matched. | Repaired |
| F4 | money | A global stop on the first provider did not halt the wave: the second provider was still called. | Repaired |
| F5 | money | A billed call that ended in a global stop was missing from the canary's call count and cost. | Repaired |
| F6 | review | The sealed Wave 1 packet names its commit as `working-tree`, so no receipt can name a real commit. | Command repaired; **packet still to be rebuilt** |

No harm resulted: `pwg_pipeline` has made no provider call and is not connected
to a production writer.

The repair makes this reviewer an implementer of the new code, so this document
is **not** a V12 receipt for it. A different reviewer has to sign.

The DeepSeek settings of the canary were also out of date (**F7**, repaired):
the default model `deepseek-v4-flash` is a [retired alias](https://api-docs.deepseek.com/quick_start/pricing)
of `deepseek-flash`, which the kernel's exact-model rule would be expected to
refuse, and the price card (USD 0.28 in, 0.42 out per million tokens) was below
the peak price (0.30 in, 1.20 out), so the ceiling check under-estimated.

An independent advisory review of the repair diff by DeepSeek (served model
`deepseek-flash`) confirmed F1–F5 and the F6 command change and reported no new
defect. It ran before F7 was repaired and is not a V12 receipt.

Two observations, not counted as broken contracts:

1. The packet also describes old data: 2,392 canonical TM rows with 79 defective.
   The file now has 2,376 rows and none defective, after #2602 and #2605.
2. `PromotionService.prepare` checks a receipt without comparing its commit or
   bundle with anything. That is tolerable while only scratch stores can be
   written, and needs closing before cutover.

## What held

- Offline gate at the reviewed commit: 142 tests passed, four replays exact with
  0 unexplained mismatches, four-tier selftest OK.
- After the repair: 154 passed, including 12 new regression tests.
- Recursive validation of the canonical TM made no change to the file (SHA-256
  `bfa7d39d3f73809aadf1a794a55fa00448bb24842e27acef6e3eb5e4a93da654`, 2,376 rows).

## Store evidence

No store was written: no `--apply` and no promotion command was run. The live
card store `pwg_ru_translated.jsonl` is gitignored and was **not present** in the
main checkout on either machine checked (the Windows workstation and the Mac), so
there is no before/after hash of it to report.

## V13 readiness

| Provider | Credential | Note |
|---|---|---|
| DeepSeek | present | In the opencode auth store on both machines; not exported as `DEEPSEEK_API_KEY`. The key on the workstation works. Thinking is on by default and can use up the output limit, leaving an empty reply. |
| xAI | **not found** | `XAI_API_KEY` is unset on both machines, and the auth store has no xAI entry. |

OpenRouter is not a substitute: the canary refuses it, and it would test a
different route from the one being approved.

## Remaining steps

H8976 stays open and owns these steps.

1. A reviewer who wrote neither Wave 1 nor this repair rebuilds the packet at the
   merged commit, repeats the probes and signs or rejects.
2. With an xAI key in place, run the canary once.
3. Even a `GO` only makes the old writer's shutdown eligible for a human
   decision. The [shutdown criterion](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_pipeline/compat.py)
   also needs a production-equivalent replay and two exact parity runs.

## Reproduce

```bash
cd RussianTranslation
export PYTHONPATH=src
python -m pytest tests/test_pwg_pipeline_*.py -q
python tools/h8976_v12_review_probes.py
python -m pwg_pipeline replay --matrix tests/fixtures/pwg_pipeline --exact
python -m pwg_pipeline validate --canonical release/pwg_tm_canonical/canonical.v1.jsonl --recursive --read-only --fence-existing
python src/microstructure_four_tier_selftest.py
```

The probe command exits 1 until the packet is rebuilt (F6).

_Dr. Mārcis Gasūns_
