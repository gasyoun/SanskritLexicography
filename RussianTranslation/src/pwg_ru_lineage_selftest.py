"""Offline PWG lineage canaries. All source/translation metadata is invented."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pwg_ru_entry_join import assemble_entry, assemble_entry_with_lineage
from pwg_ru_lineage import GATE, MANIFEST_SCHEMA, SCHEMA, STAGES, audit_packet
from pilot.gate_evidence import require_sidecar


def row(key, suffix, *, internal=0, printed=None, section="MAIN", kind="sense", target=None):
    return {"key1": key, "hom_index": internal, "hom_printed": printed,
            "section": section, "volume": 42, "column": 101, "kind": kind,
            "target": target, "segment_id": f"fake-{key}-{suffix}"}


def packet():
    source = [
        row("a", "zero", internal=0, printed=2),
        row("a", "one", internal=1, printed=5),
        row("sya", "numbered", internal=3, printed=8),
        row("tuhinAdri", "pointer", kind="xref", target="fake-target"),
        row("tuhinAdri", "addendum", section="VN", kind="bibliography", target="fake-bib"),
        row("kar", "gloss"),
    ]
    cohort = {"scope_id": "synthetic-only", "release_id": "fake-release", "build_id": "fake-build"}
    snapshots = {}
    for stage in STAGES:
        copy = deepcopy(source)
        if stage in ("assembled", "rendered"):
            for i, item in enumerate(copy, 1):
                item["anchor"] = f"b{i}"
                if stage == "rendered":
                    item["visible"] = True
        snap = {**cohort, "capture_id": f"fake-observation-{stage}",
                "producer_id": f"fake-producer-{stage}", "artifact_id": f"fake-artifact-{stage}",
                "rows": copy}
        if stage != "print":
            snap["complete_for"] = [x["segment_id"] for x in source]
        snapshots[stage] = snap
    return {"schema": SCHEMA, **cohort, "snapshots": snapshots, "dedup": []}


def payload(doc):
    return json.dumps(doc).encode("utf-8")


def frozen(doc, *, expected=None, mode="synthetic"):
    if expected is None:
        expected = [row["segment_id"] for row in rows(doc, "print")]
    fields = ("capture_id", "producer_id", "artifact_id")
    bindings = {}
    for stage, snapshot in doc["snapshots"].items():
        canonical = json.dumps(snapshot, ensure_ascii=True, sort_keys=True,
                               separators=(",", ":")).encode("ascii")
        bindings[stage] = {**{field: snapshot[field] for field in fields},
                           "sha256": sha256(canonical).hexdigest()}
    names = ("scope_id", "release_id", "build_id")
    raw = payload({"schema": MANIFEST_SCHEMA, "mode": mode, "source_ids": expected,
                   **{field: doc[field] for field in names}, "captures": bindings})
    return raw, sha256(raw).hexdigest()


def rows(doc, stage):
    return doc["snapshots"][stage]["rows"]


def drop(doc, stage, i):
    del rows(doc, stage)[i]


def share_a(doc, *, same_homonym=True):
    if same_homonym:
        for stage in STAGES:
            for field in ("hom_index", "hom_printed"):
                rows(doc, stage)[1][field] = rows(doc, stage)[0][field]
    for stage in ("assembled", "rendered"):
        rows(doc, stage)[1]["anchor"] = rows(doc, stage)[0]["anchor"]
    return {"key1": "a", "anchor": "b1", "source_ids": ["fake-a-zero", "fake-a-one"],
            "evidence_id": "fake-approval-by-reviewer"}


class LineageTests(unittest.TestCase):
    def result(self, doc, verdict, code=None, edge=None, *, manifest=None, synthetic=True):
        raw, digest = manifest if manifest is not None else frozen(
            doc, expected=None if "print" in doc["snapshots"] else ["fake-lost-source"],
            mode="synthetic" if synthetic else "real")
        receipt = audit_packet(payload(doc), manifest_payload=raw,
                               manifest_sha256=digest, synthetic=synthetic)
        self.assertEqual(receipt.verdict, verdict, receipt.notes)
        if code is not None:
            self.assertTrue(any(item["code"] == code and item.get("edge") == edge
                                for item in receipt.notes["findings"]), receipt.notes)
        return receipt

    def test_clean_separates_homonyms_MAIN_VN(self):
        receipt = self.result(packet(), "pass")
        self.assertEqual(receipt.evaluations, 37)
        self.assertEqual(receipt.notes["findings"], [])
        self.assertEqual(len(receipt.inputs[0]["sha256"]), 64)

    def test_print_index_and_printed_number_are_distinct(self):
        for field in ("hom_printed", "hom_index"):
            with self.subTest(field=field):
                doc = packet()
                rows(doc, "store")[2][field] = 9
                self.result(doc, "fail", "IDENTITY_CHANGED", "print->store")

    def test_unknown_printed_h_is_not_zero(self):
        doc = packet()
        rows(doc, "store")[3]["hom_printed"] = 0
        self.result(doc, "fail", "INVALID_PACKET_OR_MANIFEST")

    def test_store_loss(self):
        doc = packet()
        drop(doc, "store", 2)
        self.result(doc, "fail", "LOSS_AT_EDGE", "print->store")

    def test_assembled_xref_loss_is_not_hidden_by_VN(self):
        doc = packet()
        drop(doc, "assembled", 3)
        self.result(doc, "fail", "LOSS_AT_EDGE", "store->assembled")

    def test_rendered_VN_loss_is_not_hidden_by_MAIN(self):
        doc = packet()
        drop(doc, "rendered", 4)
        self.result(doc, "fail", "LOSS_AT_EDGE", "assembled->rendered")

    def test_rendered_hidden_is_not_present(self):
        doc = packet()
        rows(doc, "rendered")[-1]["visible"] = False
        self.result(doc, "fail", "LOSS_AT_EDGE", "assembled->rendered")

    def test_wrong_target_or_anchor_is_not_preservation(self):
        for stage, i, field, val, edge in (
            ("store", 3, "target", "other-fake-target", "print->store"),
            ("assembled", 4, "section", "MAIN", "store->assembled"),
            ("rendered", 3, "anchor", "fake-replacement", "assembled->rendered"),
        ):
            with self.subTest(field=field):
                doc = packet()
                rows(doc, stage)[i][field] = val
                self.result(doc, "fail", "IDENTITY_CHANGED", edge)

    def test_missing_intermediate_is_a_hold_even_if_render_is_missing(self):
        doc = packet()
        del doc["snapshots"]["store"]
        drop(doc, "rendered", 2)
        receipt = self.result(doc, "inconclusive", "COVERAGE_NOT_OBSERVED", "print->store")
        self.assertTrue(all(x["code"] != "LOSS_AT_EDGE" for x in receipt.notes["findings"]))

    def test_incomplete_and_complete_empty_coverage_differ(self):
        doc = packet()
        drop(doc, "assembled", 3)
        doc["snapshots"]["assembled"]["complete_for"].remove("fake-tuhinAdri-pointer")
        self.result(doc, "inconclusive", "COVERAGE_NOT_OBSERVED", "store->assembled")
        doc["snapshots"]["assembled"]["complete_for"].append("fake-tuhinAdri-pointer")
        self.result(doc, "fail", "LOSS_AT_EDGE", "store->assembled")

    def test_vacuity_is_never_green(self):
        doc = packet()
        del doc["snapshots"]["print"]
        self.result(doc, "inconclusive", "PRINT_SCOPE_NOT_OBSERVED")
        doc["snapshots"] = {}
        self.result(doc, "inconclusive", "PRINT_SCOPE_NOT_OBSERVED")

    def test_duplicate_observation_or_scope_mismatch_refused(self):
        for field, value, code in (("scope_id", "not-this-run", "COHORT_NOT_BOUND"),
                                   ("release_id", "fake-other-release", "COHORT_NOT_BOUND"),
                                   ("build_id", "fake-other-build", "COHORT_NOT_BOUND"),
                                   ("capture_id", "fake-observation-store", "CAPTURES_NOT_INDEPENDENT")):
            with self.subTest(field=field):
                doc = packet()
                doc["snapshots"]["assembled"][field] = value
                self.result(doc, "inconclusive", code)
        doc = packet()
        rows(doc, "rendered").append(rows(doc, "rendered")[0])
        self.result(doc, "fail", "INVALID_PACKET_OR_MANIFEST")

    def test_shared_anchor_requires_reversible_map(self):
        doc = packet()
        approved = share_a(doc)
        self.result(doc, "fail", "UNDECLARED_SHARED_ANCHOR")
        doc["dedup"] = [approved]
        self.result(doc, "pass")
        drop(doc, "rendered", 1)
        self.result(doc, "fail", "DEDUP_MEMBERSHIP_MISMATCH")

    def test_free_text_cannot_approve_cross_homonym_merge(self):
        doc = packet()
        doc["dedup"] = [share_a(doc, same_homonym=False)]
        self.result(doc, "inconclusive", "CROSS_HOMONYM_UNSUPPORTED")

    def test_frozen_inventory_not_reconstructed_from_survivors(self):
        doc = packet()
        raw, digest = frozen(doc)
        removed = "fake-sya-numbered"
        for stage in STAGES:
            drop(doc, stage, 2)
            if stage != "print":
                doc["snapshots"][stage]["complete_for"].remove(removed)
        self.result(doc, "fail", "EXPECTED_SOURCE_INVENTORY_MISMATCH", manifest=(raw, digest))
        recomputed, _ = frozen(doc)
        self.result(doc, "inconclusive", "FROZEN_MANIFEST_DIGEST_MISMATCH",
                    manifest=(recomputed, digest))

    def test_cloned_render_rows_do_not_establish_public_observation(self):
        doc = packet()
        rendered = deepcopy(doc["snapshots"]["assembled"])
        rendered["capture_id"] = "fake-cloned-capture"
        for item in rendered["rows"]:
            item["visible"] = True
        doc["snapshots"]["rendered"] = rendered
        self.result(doc, "inconclusive", "RENDER_CAPTURE_NOT_INDEPENDENT")
        doc = packet()
        raw, digest = frozen(doc)
        doc["snapshots"]["rendered"]["artifact_id"] = "fake-extra-claim"
        self.result(doc, "inconclusive", "CAPTURE_BINDING_MISMATCH", manifest=(raw, digest))

    def test_distinct_capture_labels_and_matching_hashes_never_prove_real_PASS(self):
        doc = packet()
        receipt = self.result(doc, "inconclusive", "REAL_CAPTURE_AUTHENTICITY_NOT_VERIFIED",
                              synthetic=False)
        self.assertEqual(receipt.notes["authority"], "real_unverified")
        manifest = frozen(doc, mode="real")
        self.result(doc, "inconclusive", "SYNTHETIC_MODE_NOT_BOUND", manifest=manifest)
        drop(doc, "rendered", 4)
        receipt = self.result(doc, "inconclusive", "REAL_CAPTURE_AUTHENTICITY_NOT_VERIFIED",
                              synthetic=False)
        self.assertTrue(any(x["code"] == "LOSS_AT_EDGE" and x["status"] == "UNVERIFIED"
                            for x in receipt.notes["findings"]))

    def test_missing_manifest_cannot_PASS(self):
        doc = packet()
        receipt = audit_packet(payload(doc), synthetic=True)
        self.assertEqual(receipt.verdict, "inconclusive")
        self.assertEqual(receipt.notes["findings"][0]["code"], "FROZEN_MANIFEST_REQUIRED")

    def test_map_cannot_bridge_M_and_VN_or_overlap(self):
        doc = packet()
        doc["dedup"] = [{"key1": "tuhinAdri", "anchor": "b4",
                         "source_ids": ["fake-tuhinAdri-pointer", "fake-tuhinAdri-addendum"],
                         "evidence_id": "fake-proof"}]
        self.result(doc, "fail", "INVALID_PACKET_OR_MANIFEST")
        doc = packet()
        approval = share_a(doc)
        doc["dedup"] = [approval, dict(approval, anchor="elsewhere")]
        self.result(doc, "fail", "INVALID_PACKET_OR_MANIFEST")

    def test_renderer_never_derives_coverage_from_anchor_count(self):
        doc = packet()
        doc["dedup"] = [share_a(doc)]
        drop(doc, "rendered", 1)
        doc["snapshots"]["rendered"]["complete_for"].remove("fake-a-one")
        self.result(doc, "inconclusive", "DEDUP_COVERAGE_NOT_OBSERVED")

    def test_legacy_join_and_opt_in_trace_same_text_and_stats(self):
        inputs = [("x", "<b>synthetic identical phrase</b>"),
                  ("y", "Synthetic identical phrase!"),
                  ("z", "another invented block"),
                  ("u", ""), ("s1", "x"), ("s2", "x")]
        text, stat, trace = assemble_entry_with_lineage(inputs)
        self.assertEqual((text, stat), assemble_entry([block for _, block in inputs]))
        self.assertEqual([(x["anchor"], x["disposition"]) for x in trace],
                         [("b1", "kept"), ("b1", "collapsed"), ("b2", "kept"),
                          (None, "empty"), ("b3", "kept"), ("b4", "kept")])
        with self.assertRaises(ValueError):
            assemble_entry_with_lineage(inputs + [("x", "other synthetic block")])
        with self.assertRaises(ValueError):
            assemble_entry_with_lineage([("one", "first\n\nsecond")])

    def test_cli_exit_and_gate_evidence(self):
        script = Path(__file__).with_name("pwg_ru_lineage.py")
        doc = packet()
        with tempfile.TemporaryDirectory() as folder:
            raw = Path(folder) / "synthetic.json"
            sidecar = Path(folder) / "synthetic.evidence.json"
            manifest = Path(folder) / "frozen.synthetic.json"
            for expected, verdict in ((0, "pass"), (2, "inconclusive"), (1, "fail")):
                raw.write_bytes(payload(doc))
                frozen_bytes, expected_sha = frozen(doc)
                manifest.write_bytes(frozen_bytes)
                run = subprocess.run([sys.executable, "-B", str(script), str(raw),
                                      "--manifest", str(manifest), "--manifest-sha256", expected_sha,
                                      "--synthetic", "--evidence", str(sidecar)],
                                     capture_output=True, check=False)
                self.assertEqual(run.returncode, expected, run.stderr.decode())
                self.assertEqual(json.loads(run.stdout)["verdict"], verdict)
                require_sidecar(sidecar, GATE, verdict=verdict)
                if expected == 0:
                    del doc["snapshots"]["store"]
                elif expected == 2:
                    doc = packet()
                    drop(doc, "store", 2)


if __name__ == "__main__":
    unittest.main()
