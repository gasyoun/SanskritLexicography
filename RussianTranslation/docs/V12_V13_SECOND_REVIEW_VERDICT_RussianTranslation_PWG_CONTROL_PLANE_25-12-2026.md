# V12/V13 SECOND REVIEW VERDICT — PWG translation control plane

_Created: 25-12-2026 · Last updated: 25-12-2026_

Handoff: [H8976](https://github.com/gasyoun/Uprava/blob/main/handoffs/H8976-GLM_SanskritLexicography_sanskritlexicography-pwg-v12-v13-verification_14.12.26.md)
· Reviewed: the code at commit `8dd21c568ba40fc120c1b10622e9487569123946`, the merge of [#2615](https://github.com/gasyoun/SanskritLexicography/pull/2615)
· Follows: the [first-pass verdict](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/V12_V13_VERDICT_RussianTranslation_PWG_CONTROL_PLANE_25-12-2026.md), whose findings stand unchanged
· Reviewer: GLM-5.4 (`glm-5.4`, ZCode), a fresh context — not the Wave 1 implementer (Opus 4.8, `claude-opus-4-8`) and not the repair author (Opus 5.6, `claude-opus-5-6`)

## Verdict: **PARTIAL** — no legacy writer may be disabled

| ID | Criterion | Result |
|---|---|---|
| V12 | Independent review approves the money and store paths | ✅ **Approved, scoped.** A [receipt](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H8976/v12_second_review_receipt.json) is signed against the packet rebuilt at commit `8dd21c56`. The approval covers what the code does today — the offline gates and one bounded canary. It is **not** a cutover approval: four conditions (S2–S5) are open. |
| V13 | Live canaries obey the fence | ⏸ **Not run: 0 calls, USD 0.** No xAI key exists on this machine. |

Step 1 of the handoff is done: the packet is rebuilt, the first pass's six
probes are repeated and all hold, and the receipt is signed. Step 2, the
canary, is still owed.

## Per-criterion result

| # | Criterion (handoff acceptance) | Result | Evidence | Rerun |
|---|---|---|---|---|
| 1 | V12 second-reviewer sign-off, committed artifacts only | **PASS** | receipt bound to the packet | `review verify` |
| 2 | First-pass probes repeated at the merged commit | **PASS** | F1–F6 hold, exit 0 | `h8976_v12_review_probes.py` |
| 3 | Packet rebuilt at the merged commit | **PASS** | the packet names `8dd21c56…` | `wave1_evidence` |
| 4 | V13 canary within two non-promotable calls and USD 4 | **INCONCLUSIVE** — not run | ledger below | needs `XAI_API_KEY` |
| 5 | Canary outputs hashed, zero promotions | **INCONCLUSIVE** — no run; zero promotions | ledger below | — |
| 6 | Zero store writes; row count and hash identical before and after | **PASS** | store evidence | `validate` |
| 7 | No `--apply` | **PASS** | no apply or promote command was run | — |
| 8 | Legacy writers remain fenced | **PASS** | `writer_disabled: false`; F1, F2 | `compat` |
| 9 | Read-only selftests green (cohort engine, four-tier) | **PASS** | gate transcript | two selftests |
| 10 | CI-listed offline gates green | **PASS** | gate transcript | gate commands |

Missing evidence is INCONCLUSIVE, never PASS. Rows 4 and 5 are the canary's,
and nothing stands in for a run.

## V12 receipt and packet

| Artifact | SHA-256 | What it is |
|---|---|---|
| [`H3714_review_packet.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H3714_review_packet.json) | `96984be7…003e35af9` | The packet, rebuilt at `8dd21c56…` with every author named as implementer. Bundle `18943150…62192f28`. |
| [`H3714_cutover_verdict.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H3714_cutover_verdict.json) | `e25b4e81…d82849b9` | The builder's sealed verdict: PARTIAL, `authorizes_writer_disable: false`. |
| [`v12_second_review_receipt.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H8976/v12_second_review_receipt.json) | `cb9a9e23…01d9d64441` | Reviewer, commit, bundle, 14 findings, disposition `approved`. |
| [`v12_second_review_probes.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H8976/v12_second_review_probes.json) | `3b10f0d3…0677956` | All 18 probes with their controls. |
| [`v12_second_review_offline_gates.txt`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/H8976/v12_second_review_offline_gates.txt) | — | Every gate command with its exit status and output. |

```text
96984be79914815f192f846b58e6e72b2ad22b890b1b2ce45f6a551003e35af9  docs/evidence/H3714_review_packet.json
e25b4e812189fb4398e59ee0eaf93c0f69e158682f824ab1ccdb5ac9d82849b9  docs/evidence/H3714_cutover_verdict.json
cb9a9e2360d001afe85d16e2eb6a7bf132973c3156815f243b60ad01d9d64441  docs/evidence/H8976/v12_second_review_receipt.json
3b10f0d31fd2325b3ce832de0ffecae92b7b223a2eaa2239bbe1d46490677956  docs/evidence/H8976/v12_second_review_probes.json
bundle 1894315033d19963674d862851b78187169a27099422dfa7a7a8a97a62192f28
```

The builder's sealed verdict says PARTIAL and cannot say more: `build()` passes
`receipt_verified=False` as a literal, so a signature can live only in the
separate receipt.

[`h8976_v12_second_review_sign.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/tools/h8976_v12_second_review_sign.py)
issued the receipt. It re-runs all 18 probes and refuses to sign unless the
committed report reproduces, no contract is broken, and the open sets are
exactly S2–S5 and S6, S7, S12.

The probes report reproduced byte for byte over five runs. A packet rebuild in
another clone does not (advisory S12), so the receipt is checked against the
committed packet, never against a fresh build.

## Probes

Each probe exercises the shipped code against its documented contract and
carries a positive control that must fire. The run stops if one does not.
Sources: [`h8976_v12_review_probes.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/tools/h8976_v12_review_probes.py) (F),
[`h8976_v12_second_review_probes.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/tools/h8976_v12_second_review_probes.py)
and [`…_store_probes.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/tools/h8976_v12_second_review_store_probes.py) (S).

| Probe | Class | Result | What it shows |
|---|---|---|---|
| F1–F5 | contract | hold | As in the first pass, after the repair. |
| F6 | contract | holds now | The rebuilt packet names commit `8dd21c56…`, not `working-tree`. |
| S1 | contract | holds | A second canary run in the same workdir dispatches nothing. |
| S8 | contract | holds | An empty reply with usage is billed at list price and counted: 2 calls, 1 successful, PARTIAL. |
| S9 | contract | holds | A provider exception is counted as a call and reported unevaluable: 2 calls, PARTIAL. |
| S10 | contract | holds | The paid client is built with `max_retries=0` and a timeout; `max_tokens` is the kernel's ceiling. |
| S11 | contract | holds | Five bound breaches are refused with exit 2 before any dispatch. |
| S2 | cutover condition | open | An adapter raising after dispatch leaves its call row unfinalized. |
| S3 | cutover condition | open | The packet names one implementer; only that exact reviewer is refused. |
| S4 | cutover condition | open | `prepare` accepts a hand-typed receipt when no implementer is passed. |
| S5 | cutover condition | open | The store fence is a six-name deny-list, not "scratch only". |
| S6 | advisory | open | The fault matrix never runs the suite; one green flag is a literal. |
| S7 | advisory | open | The canary's `--workdir` is not checked. |
| S12 | advisory | open | The packet's bundle hash embeds the build checkout's path. |

No probe made a provider call. Provider keys are removed from the environment
before any probe runs.

## Open before any cutover

True today, harmless while only scratch stores can be written, and each one
must close before any legacy writer is disabled.

| # | Path | What the code does | Why it is harmless today | Closes when |
|---|---|---|---|---|
| S2 | `kernel.py` `execute` | `normalize_usage` and `parse_result` run outside the block that finalizes a call. An adapter raising a non-`ProviderError` there leaves its `Call` row unfinalized (`pending_calls=1`). | Shipped adapters raise there only on NaN or infinite token counts. The exception also aborts a canary run before the next provider is called. | Those two steps finalize on their own failure, as dispatch does. |
| S3 | `review.py` `sign`, `verify` | The packet carries one implementer string and only that exact reviewer is refused. A receipt by the repair author `claude-opus-5-6` is accepted. | No promotion depends on a receipt today. | The packet lists every author, and each is refused. |
| S4 | `promotion.py` `prepare` | With `implementer=None` a hand-typed receipt with no packet behind it is accepted and a scratch store is written. Commit and bundle are compared with nothing. | The only shipped caller is `replay.py`, with a stub receipt, over scratch stores. | `prepare` verifies the receipt against the sealed packet itself. |
| S5 | `promotion.py` fence | "Only scratch stores may be written" is enforced by a six-name deny-list. 46 of 49 tracked files under `release/pwg_tm_canonical` are accepted as store destinations: 17 `.jsonl` receipts and slices, 29 others, canonical `.json` inputs among them. | No shipped caller lets an operator name a store path. | The fence refuses a directory, not a list of names. |

S4 is the second of the first pass's two observations, now probed.

## Advisories

- **S6.** `FAULT_COVERAGE` names 7 distinct tests over 11 boundaries and all
  exist. But `fault_section()` sets `green` from that name mapping alone and
  never runs the suite, and `build()` passes `offline_green=True` as a literal.
  The sealed verdict's green flags are not a measurement of a test run.
- **S7.** The canary opens no canonical file, but `--workdir` is not checked. A
  mistyped workdir inside the release tree would leave canary artifacts there.
- **S12.** The packet's bundle hash embeds the build checkout's absolute path
  (`validation_fence.path`, `shadow.legacy_import.absent`). The same
  2,376-row file read from another directory gives a different bundle.
- **One run is the operator's rule.** The two-call bound holds per invocation.
  A second run in the same workdir is refused by the campaign primary key, as
  an unhandled `IntegrityError`; a run in a new workdir pays again.
- **Output limit.** `--max-output-tokens` defaults to 256. A reasoning model on
  the DeepSeek leg can spend it on thinking and return an empty reply, which is
  accounted as malformed (S8) and yields PARTIAL.

## Independence

By the handoff's letter this review is independent: GLM-5.4 wrote neither Wave 1
nor the repair. One fact belongs beside that.

Four of the six commits that touch `src/pwg_pipeline` came through the OxAlpha
lane: H4057 `54df829a`, H5712 `68225455`, H5798 `97714804`, H6128 `ecc8bdfb`.
H4057 was executed by `glm-5.3-flash` — the same vendor family as this reviewer,
per the [Uprava archive](https://github.com/gasyoun/Uprava/blob/main/handoffs/archive/H4057-OxAlpha_SanskritLexicography_pwg-glm-route-offline-qualification_04.09.26.md).
H4057 added the GLM route and the fail-closed price-card check; H5712 set the
input-token estimate; the other two are mechanical sweeps.

The first pass had the same shape: Opus 5.6 reviewed Wave 1, which Opus 4.8
wrote. Whether a same-family reviewer satisfies the cross-family standard is
the owner's ruling. The receipt carries this disclosure as its second finding.

## What held

Run on the Mac in a worktree whose `src/pwg_pipeline` is at the reviewed
commit; `git status` was identical before and after the gates.

- 154 pipeline tests (`tests/test_pwg_pipeline_*.py`), 141 of them in the
  eight files CI lists. 25 TM tests.
- Four frozen replays exact, 0 unexplained mismatches. `compat` reports
  `writer_disabled: false`.
- TM verify: 2,376 of 2,376 rows publishable; 111,624 fragments over 2,376
  parents; the 5,000-row priority queue is OK.
- Four-tier selftest OK (unit 11/11; corpus tests skipped on this machine).
  Cohort-engine selftest PASS (12 pins).

## Store evidence

No store was written: no `--apply`, no promotion command and no provider call
was run.

| File | Before | After |
|---|---|---|
| `release/pwg_tm_canonical/canonical.v1.jsonl` | SHA-256 `bfa7d39d…`, 2,376 rows | identical |
| `src/pwg_ru_translated.jsonl` (live card store) | absent — gitignored, not in this checkout | absent |
| `src/pilot/store/final_cards.jsonl` | absent | absent |

The recursive validator reports `mutation: none` on the canonical TM. The live
card store was not present on this machine, so there is no hash of it to
report — the same limit as the first pass.

## V13 ledger

| Item | Bound | Observed |
|---|---|---|
| Provider calls | at most 2 — one xAI, one DeepSeek | 0 |
| Cost | at most USD 4 | USD 0 |
| Promotions | 0 | 0 |
| Retries | 0 | 0 |
| Store writes | 0 | 0 |
| Canary outputs, hashed | one report, two envelopes | none — no run |

**Result: INCONCLUSIVE.** `XAI_API_KEY` is unset on this machine: not in the
environment, no xAI entry in the opencode auth store. The DeepSeek key is in
the opencode auth store and is not exported. OpenRouter is not a substitute: the
canary refuses it, and it would test a different route.

The run, once the key is in place, is one command in a new, empty workdir:

```bash
python -m pwg_pipeline canary --providers xai,deepseek --max-calls 2 --cost-ceiling-usd 4 --no-retry --non-promotable --max-output-tokens 2048 --workdir <new empty dir>
```

`--max-output-tokens 2048` makes the empty-reply case above unlikely and still
bounds the run far below USD 4. It is the operator's choice.

## Remaining

H8976 stays open and owns these.

1. The owner rules on the independence disclosure: accept this receipt, or ask
   a reviewer from another family to countersign.
2. With `XAI_API_KEY` in place, run the canary once and seal its report here.
3. Close S2–S5 before any legacy writer is disabled. Even a `GO` only makes
   that shutdown eligible for a human decision, and the
   [shutdown criterion](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_pipeline/compat.py)
   also needs a production-equivalent replay and two exact parity runs.

## Rerun

```bash
cd RussianTranslation
export PYTHONPATH=src
python tools/h8976_v12_review_probes.py
python -m pwg_pipeline.wave1_evidence --commit 8dd21c568ba40fc120c1b10622e9487569123946 --out /tmp/h8976-packet
python tools/h8976_v12_second_review_probes.py
python tools/h8976_v12_second_review_sign.py
python -m pwg_pipeline review verify --packet docs/evidence/H3714_review_packet.json --receipt docs/evidence/H8976/v12_second_review_receipt.json
python -m pytest tests/test_pwg_pipeline_*.py -q
python -m pwg_pipeline replay --matrix tests/fixtures/pwg_pipeline --exact
python -m pwg_pipeline compat
python -m pwg_pipeline validate --canonical release/pwg_tm_canonical/canonical.v1.jsonl --recursive --read-only --fence-existing
python src/microstructure_four_tier_selftest.py
python src/pilot/cohort_engine_selftest.py
```

The rebuild goes to a temporary directory on purpose: `seal()` refuses to
overwrite the committed packet, and in another clone its bundle hash would
differ (S12). Compare the sections other than `validation_fence.path`.

_Dr. Mārcis Gasūns_
