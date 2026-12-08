"""Mechanically verifiable invariants for RussianTranslation/data/cyrillic_proper_noun_slp1.tsv."""

from __future__ import annotations

import csv
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TSV_PATH = REPO_ROOT / "RussianTranslation" / "data" / "cyrillic_proper_noun_slp1.tsv"
REPORTS_DIR = REPO_ROOT / "RussianTranslation" / "reports"


def test_cyrillic_slp1_table_has_authority_for_every_row() -> None:
    """Every row in cyrillic_proper_noun_slp1.tsv must cite an IAST witness or onomasticon."""
    assert TSV_PATH.is_file(), f"Missing lookup table: {TSV_PATH}"
    with TSV_PATH.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        assert reader.fieldnames is not None
        required_cols = {"cyrillic", "slp1", "iast_witness", "validation", "onomasticon"}
        assert required_cols.issubset(set(reader.fieldnames))
        rows = list(reader)
        assert len(rows) > 0, "cyrillic_proper_noun_slp1.tsv must not be empty"
        for idx, row in enumerate(rows, start=2):
            assert row["cyrillic"].strip(), f"Row {idx}: empty cyrillic"
            assert row["slp1"].strip(), f"Row {idx}: empty slp1"
            assert row["validation"].strip(), f"Row {idx}: empty validation"
            has_authority = bool(row["iast_witness"].strip() or row["onomasticon"].strip())
            assert has_authority, (
                f"Row {idx} ({row['cyrillic']} -> {row['slp1']}): "
                "must have iast_witness or onomasticon (zero rule-derived keys)"
            )


def test_cyrillic_slp1_reports_zero_rule_derived_keys() -> None:
    """Validation reports must record rule_derived_keys == 0."""
    for name in ("H3985_cyr_slp1_validation.json", "H4750_cyr_slp1_backfill.json"):
        report_path = REPORTS_DIR / name
        assert report_path.is_file(), f"Missing report: {report_path}"
        data = json.loads(report_path.read_text(encoding="utf-8"))
        assert data.get("rule_derived_keys") == 0, f"{name}: expected rule_derived_keys == 0"
