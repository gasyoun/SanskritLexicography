# PWG → Russian: first local window, no service calls

Use this from `RussianTranslation/` to check the PWG-only offline translation
memory path. It extracts and gates material for review. It is **not** a
substitute for the merged edition, or a way to promote it. The route label
is required by the existing CLI; none of these commands uses `--live`.
Local copies and suggestions are not newly generated model translations.

## Clean checkout

Python 3, UTF-8. For a dry check without sibling repositories:

```sh
python3 src/pwg_tm_generate.py --verify
python3 src/pwg_tm_gates.py --selftest
python3 src/pilot/lang_parity_check.py
```

For actual headwords, obtain the permitted Cologne `csl-orig/v02/pwg/pwg.txt`
and materialize any Git LFS inputs. Keep the output in **a new private
directory outside the checkout**. POSIX example:

```sh
PWG=/absolute/path/to/csl-orig/v02/pwg/pwg.txt
work="$(mktemp -d)" || exit 1
echo "$work"
python3 src/pwg_tm_generate.py drain --route grok-4.6 --pwg "$PWG" \
  --window-size 2 --max-keys 4 --out-dir "$work/window"
python3 src/pwg_tm_generate.py reconcile --out-dir "$work/window"
```

The default queue is pinned. `--max-keys` limits **new** keys for each
`drain`; omitting it means the remaining queue. To process four more, repeat
the drain command with `--resume`. To repeat a fixed selection instead, use
`run --limit 4` with the same route, source and a separate output directory;
repeating that command with `--resume` does no new work.

- `checkpoint.json` commits one complete window at a time. Keep it together
  with all three sealed JSONL files. Input, queue or version drift, a missing
  key or a modified output prefix stops the run. Interrupted offline tails
  are archived in `.uncommitted-*`. An interrupted live window requires
  manual cost reconciliation; there is no automatic live replay.
- `ok` checks accounting, **not translation readiness**. Inspect
  `pending_count`, `all_fragments_pass`, `by_class_quarantine` and
  `quarantine_reasons` in `reconciliation.json`. The two buckets must sum
  to `extracted_fragments`. Inspect `source_error.json` on missing keys.
  Count glosses and senses separately; citations, grammar labels, Sanskrit
  examples and immutable abbreviations do not measure translation coverage.
- `promoted.jsonl` means *passed local mechanical gates*, not published or
  editor-approved. Review `quarantine.jsonl` and `gate_receipts.jsonl`.
  Do not concatenate them into the canonical store.
- To supply a private glossary, add `--glossary /path/to/pairs.tsv` on the
  first and every resumed run. Each UTF-8 line is one **complete** German
  gloss, tab, Russian rendering, without the surrounding `{%…%}`. No header,
  blank lines, conflicting keys or fuzzy matching. Proposals and assembled
  senses require review; preserve embedded source markup exactly.
- To request missing work for the first four keys, use the command below.
  Keep the generated ID, source hash, source locator and context. For local
  editorial suggestions use `origin: editorial_draft`, supply the full
  `target_string`, and remove any placeholders or model usage fields that
  do not apply. Use `--no-reuse` consistently to test drafts in isolation.
  Add the same optional glossary flag to all stages that use that glossary.

```sh
python3 src/pwg_tm_generate.py needed --route grok-4.6 --pwg "$PWG" \
  --max-keys 4 --out-dir "$work/request"
# Save the reviewed filled rows as "$work/drafts.jsonl" before proceeding.
python3 src/pwg_tm_generate.py drain --route grok-4.6 --pwg "$PWG" \
  --drafts "$work/drafts.jsonl" --max-keys 4 --out-dir "$work/recheck"
```

V1 checkpoints are not resumable as v2: source addressing and preservation
changed. Retain previous files, regenerate requests and re-bind drafts by
verified source and context. For changed inputs or new drafts always run into
a **new directory**, not an in-place `refill`.

## Production is a different route

See [RUN_FREQ_MAX.md](pilot/RUN_FREQ_MAX.md) for the merged frequency-window
manifest-v2 process. Before any paid step, check sibling repositories,
frequency manifest, input rootmaps and the existing translation store. In a
split checkout `CSL_SIBLING_ROOT` is the **parent** of `PWG/` and `csl-orig/`,
`PWG_RU_STORE` is the translated JSONL **file**, `PWG_FREQ_MANIFEST` the
frequency JSON, and `PWG_INPUT_DIR` / `PWG_OUTPUT_DIR` the pilot directories.
Use `python3 src/pilot/verb_worklist.py --top 3` to check the inventory.
Do not fabricate an empty store to clear a missing-data error.
This local procedure neither selects a live profile nor bypasses the
production canary, call/cost limits, audit or stop-before-promotion gates.
