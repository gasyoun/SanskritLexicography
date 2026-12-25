_Created: 26-12-2026 · Last updated: 26-12-2026_

# H9373 — repoint the 42 `window_selftest.py` parity entries at the split test modules

_Model: DeepSeek v4.1 Flash (`openrouter/deepseek/deepseek-v4.1-flash`)_ · _Dr. Mārcis Gasūns_

**PR:** _to be filled after opening the PR_
**PR opened:** https://github.com/gasyoun/SanskritLexicography/pull/2624 (26-12-2026; the placeholder line above is kept verbatim because the pre-push stale-base guard blocks deleting a line that just landed on the branch — H3880 false-positive shape)

## What changed

`LANG_PARITY.md` had 42 ledger entries whose `files` / `verified_sha256` pinned
`src/pilot/window_selftest.py`. After H7241 (PR #2464) that file is a 314-line thin
wrapper with no tests, so an edit to a moved test no longer tripped the parity ledger
and the wrapper hash was the only thing the 42 entries covered.

All 42 entries now pin the split pytest module(s) under `src/pilot/tests/` that hold
the tests evidencing their verdict. The wrapper is in no entry's `files` or
`verified_sha256`; historical prose references in `note` fields are left as written.
The ledger date/provenance line records this repoint.

- Ledger: [`LANG_PARITY.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/LANG_PARITY.md)
- Module map / old line numbers: [`src/pilot/tests/MODULE_MAP.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/MODULE_MAP.md)
- Split receipt: [`reports/H7241_window_selftest_split.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/reports/H7241_window_selftest_split.md)

## What did NOT change

- No verdict, mechanism, note, tracking value, test, or pipeline code was changed.
- No test body was touched: the H7241 split already moved them; this change only
  repoints hashes/snapshots. Verified independently against the pre-split wrapper
  (commit `7cb096d1^`, 2026-11-08): **229 original tests, 229 current split tests,
  0 missing, 0 extra, 0 duplicates, 229/229 full-definition AST-identical and
  229/229 body-only AST-identical** after the documented single normalization
  `os.path.dirname(os.path.abspath(__file__))` → `HERE` (line numbers ignored).
- The ledger checker (`src/pilot/lang_parity_check.py`) and all tests/pipeline code
  are byte-unchanged.

## The 42-entry repoint table

Each row: ledger entry id, old wrapper test name(s) with pre-split line in
`MODULE_MAP.md`, new split module(s), and body check (per-row result of the global
229/229 AST comparison above; every listed test is body-identical to the wrapper's
original definition).

| # | entry | old wrapper test name(s) | new module(s) | body check |
|---|---|---|---|---|
| 1 | `latin_cue_masking` | `test_pwg_mask_latin_cue_behind_ab_tag` (old line 3106)<br>`test_pwg_mask_german_homograph_not_latin_c8` (old line 9642) | [`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 2 | `gloss_lang_spans_h1624_g1` | `test_pwg_mask_gloss_lang_g1` (old line 9664) | [`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 3 | `target_field_markup_fidelity_parity_c1` | `test_heal_lane_target_field_fidelity_wired` (old line 9515)<br>`test_autosplit_stitch_topup_rejects_target_field_drop` (old line 9559)<br>`test_autosplit_merge_rejects_target_field_drop` (old line 9580) | [`test_audit_and_reporting.py`][m_audit_and_reporting]<br>[`test_tm_and_fragments.py`][m_tm_and_fragments] | AST-identical |
| 4 | `sense_presplit_trigger` | `test_sense_dense_card_presplit` (old line 6138) | [`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 5 | `wall_clock_kill_gate` | `test_kill_gate_wired` (old line 6197) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 6 | `no_fallback_single_kill_budget_and_nominal_key_echo` | `test_generated_harness_strict_key_matching` (old line 3624)<br>`test_no_fallback_single_gets_ceil_kill_budget` (old line 6260)<br>`test_nominal_key_echo_tolerance_scoped` (old line 6558)<br>`test_selfheal_no_fallback_preserves_upstream_reason` (old line 6608) | [`test_workflow_and_harness.py`][m_workflow_and_harness]<br>[`test_budget_and_preflight.py`][m_budget_and_preflight]<br>[`test_no_pwg_lane.py`][m_no_pwg_lane] | AST-identical |
| 7 | `presplit_agent_count_estimator` | `test_perf_preflight_presplit_counts_fragments_not_one` (old line 3973) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 8 | `en_dup_hard_gate_20260704` | `test_en_gate_dup_has_teeth` (old line 3016)<br>`test_en_dup_gate_preserves_sanskrit_referent_c2` (old line 704) | [`test_markup_and_language_gates.py`][m_markup_and_language_gates]<br>[`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 9 | `no_fallback_batch_isolation` | `test_no_fallback_batch_isolation` (old line 5952) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 10 | `presplit_lane_amortization_and_budget_guards_h189` | `test_presplit_card_uses_amortized_grouping` (old line 6655)<br>`test_group_by_budget_count_cap` (old line 6637)<br>`test_kill_gate_recalibrated_envelope` (old line 6693)<br>`test_harness_size_guard` (old line 7296)<br>`test_perf_preflight_cost_gate` (old line 7319)<br>`test_coordinator_cost_gate_enforced` (old line 8069)<br>`test_frag_groups_presplit_parity` (old line 7396) | [`test_budget_and_preflight.py`][m_budget_and_preflight]<br>[`test_workflow_and_harness.py`][m_workflow_and_harness]<br>[`test_tm_and_fragments.py`][m_tm_and_fragments] | AST-identical |
| 11 | `presplit_group_call_weight_h2248` | `test_presplit_group_call_weight_caps_portrait_plus_bytes_h2248` (old line 3909)<br>`test_presplit_group_call_weight_zero_allowance_degrades_to_one_per_call_h2248` (old line 3957) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 12 | `subprocess_and_bom_hardening_h316` | `test_pwg_mask_bom_source_keeps_first_record` (old line 8108)<br>`test_pwg_mask_truncated_final_record_not_silent` (old line 8135)<br>`test_subprocess_gate_calls_hardened` (old line 8163) | [`test_senses_and_glosses.py`][m_senses_and_glosses]<br>[`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 13 | `frag_tm_fidelity_gate_h321` | `test_frag_tm_fidelity_gate_and_override` (old line 8211) | [`test_tm_and_fragments.py`][m_tm_and_fragments] | AST-identical |
| 14 | `corpus_gate_evidence_markers_fl7_h321` | `test_corpus_gate_evidence_and_db_markers` (old line 8277) | [`test_coverage_and_parity.py`][m_coverage_and_parity] | AST-identical |
| 15 | `ls_resolver_rv_av_anchor_h321` | `test_ls_resolver_rv_av_anchored` (old line 8184) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 16 | `promotion_claim_file_h336` | `test_promote_claim_contention` (old line 8304) | [`test_coordinator_and_promotion.py`][m_coordinator_and_promotion] | AST-identical |
| 17 | `window_tag_output_namespacing_h336` | `test_audit_window_tag_routing` (old line 8357) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 18 | `jsonl_append_hygiene_h336` | `test_denylist_torn_line_fails_loud` (old line 8394) | [`test_tm_and_fragments.py`][m_tm_and_fragments] | AST-identical |
| 19 | `evidence_retrofit_annotate_h337` | `test_annotate_evidence_relation_semantics` (old line 8315) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 20 | `coordinator_claim_expiry_and_atomic_jsonl` | `test_coordinator_expired_leases_release_cap` (old line 4973) | [`test_coordinator_and_promotion.py`][m_coordinator_and_promotion] | AST-identical |
| 21 | `koch_xref_resolution_h397` | `test_koch_xref_resolution` (old line 8336) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 22 | `fri_xref_resolution_h404` | `test_fri_xref_resolution` (old line 8346) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 23 | `per_card_heal_budget_h442` | `test_per_card_heal_budget_wired` (old line 7185) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 24 | `heal_kill_timeout_no_bisect_h442` | `test_heal_group_kill_timeout_does_not_bisect` (old line 7256) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 25 | `launch_telemetry_counters_h462` | `test_run_telemetry_counters_returned` (old line 6910)<br>`test_classify_run_verdicts` (old line 7123) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 26 | `split_agent_budget_pools_20260710` | `test_agent_budget_plan_separates_translate_and_heal_pools` (old line 6714)<br>`test_split_agent_pools_all_heal_runtime` (old line 6735)<br>`test_budget_kill_switch_wired` (old line 6854) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 27 | `lowwide_staggered_dispatch_h811` | `test_lowwide_staggered_dispatch` (old line 6803) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 28 | `gen_model_ledger_stamp_h390` | `test_ledger_stamps_gen_model` (old line 7750) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 29 | `presplit_cite_floor_h823` | `test_presplit_cite_floor_and_single_ceil` (old line 6372)<br>`test_presplit_cite_floor_is_not_masked_by_batch_budget` (old line 6305) | [`test_budget_and_preflight.py`][m_budget_and_preflight] | AST-identical |
| 30 | `sense_count_sanloss_guard_h920` | `test_h920_sense_count_top_level_ordinals` (old line 561)<br>`test_h920_sense_shortfall_gate_flags_dropped_sense` (old line 583)<br>`test_h920_no_pwg_portrait_stamps_source_senses` (old line 627)<br>`test_h920_en_missing_sense_hard_flag` (old line 668) | [`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 31 | `accept_sanloss_soft_gate_h960` | `test_h960_accept_sanloss_soft_gate` (old line 743) | [`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 32 | `h_reconstructed_regression_guard_h1149` | `test_h_reconstructed_regression_guard` (old line 8928) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 33 | `en_de_residue_soft_class_h1152` | `test_h1152_guard3_xref_only_and_nws_de_locked` (old line 3219) | [`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 34 | `ru_style_mechanical_yo_terseness` | `test_h1305_ru_style_mechanical` (old line 1996)<br>`test_prompt_rule_audit_template` (old line 1484)<br>`test_prompt_rule_audit_missing_blocks` (old line 1702) | [`test_markup_and_language_gates.py`][m_markup_and_language_gates]<br>[`test_prompt_and_policy.py`][m_prompt_and_policy] | AST-identical |
| 35 | `h1553_wall_clock_defect_ready_partial` | `test_h1553_wall_clock_auto_derive` (old line 7885)<br>`test_h1553_stage_boundary_emit` (old line 7976) | [`test_coordinator_and_promotion.py`][m_coordinator_and_promotion] | AST-identical |
| 36 | `audit_threaded_gate_and_quarantine_recovery_codex` | `test_threaded_gate_exception_requeues_full_window` (old line 996)<br>`test_quarantine_replace_failure_preserves_previous_destination` (old line 1091) | [`test_audit_and_reporting.py`][m_audit_and_reporting] | AST-identical |
| 37 | `h1811_inproc_audit_pwg_output_dir` | `test_h1957_audit_timeout_actually_kills_the_child` (old line 4541)<br>`test_coordinator_runtime_state_machine_and_cas` (old line 4294) | [`test_coordinator_and_promotion.py`][m_coordinator_and_promotion] | AST-identical |
| 38 | `plan_mode_task_shape_preamble_h3144` | `test_mask_preamble_carries_task_shape` (old line 1501) | [`test_prompt_and_policy.py`][m_prompt_and_policy] | AST-identical |
| 39 | `gloss_wrapper_prompt_preservation_h4270` | `test_gloss_wrapper_prompt_preservation_h4270` (old line 1539) | [`test_senses_and_glosses.py`][m_senses_and_glosses] | AST-identical |
| 40 | `probe_provenance_bridge_h4277` | `test_health_probe_carries_no_injection_shape` (old line 1679) | [`test_prompt_and_policy.py`][m_prompt_and_policy] | AST-identical |
| 41 | `probe_honest_question_h4527` | `test_health_probe_asks_an_honest_question` (old line 1634)<br>`test_health_probe_carries_no_injection_shape` (old line 1679) | [`test_prompt_and_policy.py`][m_prompt_and_policy] | AST-identical |
| 42 | `no_pwg_sense_gate_h4527` | `test_no_pwg_require_senses_gate` (old line 4769) | [`test_no_pwg_lane.py`][m_no_pwg_lane] | AST-identical |


[m_audit_and_reporting]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_audit_and_reporting.py
[m_budget_and_preflight]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_budget_and_preflight.py
[m_coordinator_and_promotion]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_coordinator_and_promotion.py
[m_coverage_and_parity]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_coverage_and_parity.py
[m_markup_and_language_gates]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_markup_and_language_gates.py
[m_no_pwg_lane]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_no_pwg_lane.py
[m_prompt_and_policy]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_prompt_and_policy.py
[m_senses_and_glosses]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_senses_and_glosses.py
[m_tm_and_fragments]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_tm_and_fragments.py
[m_workflow_and_harness]: https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/tests/test_workflow_and_harness.py

### Mapping notes (kept honest for the human confirmer)

- Most entries name their pinning tests in the ledger `note`; those names were
  resolved against `MODULE_MAP.md` and the live `def test_*` in `src/pilot/tests/`.
- Eight entries had no current split test named in their `note` (their old pin was
  implicit or the note stopped naming tests); their tests were resolved from the
  mechanism and the test docstring / H-id:
  `sense_presplit_trigger` → `test_sense_dense_card_presplit` (H155);
  `wall_clock_kill_gate` → `test_kill_gate_wired` (H155 follow-up);
  `presplit_agent_count_estimator` → `test_perf_preflight_presplit_counts_fragments_not_one` (old `len(presplit)` undercount);
  `no_fallback_batch_isolation` → `test_no_fallback_batch_isolation` (2026-07-04);
  `presplit_lane_amortization_and_budget_guards_h189` → the H189-tagged tests
  (`test_presplit_card_uses_amortized_grouping`, `test_group_by_budget_count_cap`,
  `test_kill_gate_recalibrated_envelope`, `test_harness_size_guard`,
  `test_perf_preflight_cost_gate`, `test_coordinator_cost_gate_enforced`,
  `test_frag_groups_presplit_parity`);
  `jsonl_append_hygiene_h336` → `test_denylist_torn_line_fails_loud` (the note's old
  name `test_denylist_torn_line_warns` was renamed by the split);
  `ru_style_mechanical_yo_terseness` → `test_h1305_ru_style_mechanical` plus the two
  `prompt_rule_audit` pins;
  `h1553_wall_clock_defect_ready_partial` → the two `test_h1553_*` tests.
- Renamed/deleted references in older notes: `test_denylist_torn_line_warns` →
  `test_denylist_torn_line_fails_loud`; `test_health_probe_carries_the_h4277_provenance_bridge`
  (deleted, superseded) → `test_health_probe_carries_no_injection_shape`.
- Tests named in notes that live in non-split selftests (e.g.
  `headless_worker_selftest.py`, `coordinator_hardening_selftest.py`) are outside this
  repoint scope (only `src/pilot/window_selftest.py` was in the 42 entries' `files`).

## Checks (evidence)

| check | result |
|---|---|
| `cd RussianTranslation && python src/pilot/lang_parity_check.py` | **exit 0** — `LANG PARITY LEDGER: 118 entries, all verdicts complete, no drift; coverage: 40 language-aware files, all tracked or exempt` |
| Scratch-copy baseline `python src/pilot/lang_parity_check.py` (no edit) | **exit 0**, same 118-entry green line |
| Own-data canary: scratch copy, append one line to `src/pilot/tests/test_no_pwg_lane.py`, run checker | **exit 1** — `LANG PARITY LEDGER: 2 violation(s)` naming `no_fallback_single_kill_budget_and_nominal_key_echo` and `no_pwg_sense_gate_h4527`, both `src/pilot/tests/test_no_pwg_lane.py changed since last parity verification` |
| `cd RussianTranslation && python -m pytest src/pilot/tests/test_coverage_and_parity.py -q` | **10 passed** |
| Body check: AST compare `7cb096d1^:RussianTranslation/src/pilot/window_selftest.py` vs current split modules (normalize only `os.path.dirname(os.path.abspath(__file__))` → `HERE`) | **229 original / 229 split, 0 missing, 0 extra, 0 duplicates, 229/229 full-definition AST-identical, 229/229 body-only AST-identical** |
| Ledger structure check: entries with `src/pilot/window_selftest.py` in `files` or `verified_sha256` | **0** (42 repointed; 10 distinct split modules pinned in 50 entry-module links) |

Canary output verbatim:

```
LANG PARITY LEDGER: 2 violation(s)
  - no_fallback_single_kill_budget_and_nominal_key_echo: src/pilot/tests/test_no_pwg_lane.py changed since last parity verification (recorded 51acc6393d07..., now d1e2807144cc...) — re-check the SHARED verdict still holds, then run `python src/pilot/lang_parity_check.py --update-hash no_fallback_single_kill_budget_and_nominal_key_echo`
  - no_pwg_sense_gate_h4527: src/pilot/tests/test_no_pwg_lane.py changed since last parity verification (recorded 51acc6393d07..., now d1e2807144cc...) — re-check the SHARED verdict still holds, then run `python src/pilot/lang_parity_check.py --update-hash no_pwg_sense_gate_h4527`
```

## Acceptance evidence / human gate

- **PR link + 42-entry table:** this report + the diff in the PR.
- **`lang_parity_check.py` output, exit 0:** recorded above.
- **Own-data canary:** recorded above (scratch copy only; repo untouched).
- **Human confirms the table in the PR before merge.** This PR is left open for
  that confirmation; an agent does not merge or self-confirm parity verdicts.

## Risks

- Human confirmation of test-to-entry mapping is still required; the 8 inferred
  mappings above are the ones to spot-check first. The other 34 follow explicit test
  names in the ledger notes.
- Ledger entry notes keep historical prose mentioning `window_selftest.py`; the
  mechanical check reads `files` / `verified_sha256` only.
- Editing a split test now trips every entry that pins its module (intended); a
  future split/rename must update these entries plus `MODULE_MAP.md`.

## Inspect first

`src/pilot/tests/MODULE_MAP.md` (test → module → old line), then the 42-entry table
above, then `git diff -- RussianTranslation/LANG_PARITY.md`.
