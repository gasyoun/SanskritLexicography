#!/usr/bin/env python
"""Offline, metadata-only print -> RU store -> assembled -> rendered lineage.

A v2 packet carries scope_id, release_id, build_id, snapshots, and dedup. A
separate frozen-manifest file (pwg.ru_lineage_manifest.v1) and its trusted
expected SHA-256 identify mode, the same cohort, all expected source IDs, and
the per-stage capture bindings. Each available binding names a capture_id,
producer_id, artifact_id, and sha256 of the JSON snapshot canonicalized
with sorted keys, ASCII escapes, and separators (",", ":"). A manifest's
digest must come from outside the packet; a digest does not authenticate
who produced the manifest, snapshot or observed evidence.

A snapshot carries the same cohort and capture/producer/artifact IDs, rows,
and (except print) complete_for: exactly the source IDs actually inspected
for presence or absence. Rows carry IDENTITY, with anchor at assembly/render
and visible at render. Renderer must bind an independent capture/producer/
artifact, not clone assembly rows or derive visibility from populated keys.

Dedup needs an exact reversible membership map within one homonym/key1/
section/kind/target; a free-text evidence_id cannot clear cross-homonym HOLD.
The legacy assembly API is unchanged. The optional trace does not establish
which markers the renderer preserves.

CLI: python src/pwg_ru_lineage.py packet.json --manifest expected.json
     --manifest-sha256 EXPECTED_SHA [--synthetic] [--evidence local.evidence.json]
Pass (exit 0) means synthetic contract only, explicitly opted into at both
CLI and manifest. Real cases stay HOLD (exit 2) without externally verified
capture authenticity, which this offline tool does not provide. Diagnostics
computed from real metadata are marked unverified; fail (exit 1) is a
synthetic contract failure, not a verdict about a live endpoint. No data
capture, serving, model, network operation, or default sidecar write.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import re
from pathlib import Path
import sys

from pilot.gate_evidence import GateEvidence


SCHEMA = "pwg.ru_lineage.v2"
MANIFEST_SCHEMA = "pwg.ru_lineage_manifest.v1"
COHORT = ("scope_id", "release_id", "build_id")
CAPTURE = ("capture_id", "producer_id", "artifact_id")
DIGEST_RE = re.compile(r"[0-9a-f]{64}")
GATE = "pwg_ru_lineage"
STAGES = ("print", "store", "assembled", "rendered")
IDENTITY = (
    "key1", "hom_index", "hom_printed", "section", "volume", "column",
    "segment_id", "kind", "target",
)
KINDS = {"sense", "xref", "bibliography", "note"}
STAGE_FIELDS = {
    "print": set(), "store": set(), "assembled": {"anchor"},
    "rendered": {"anchor", "visible"},
}


class ProvenanceHold(ValueError):
    """The evidence expected to support a verdict has not been bound."""


class ContractError(ValueError):
    """Malformed evidence cannot support a lineage finding."""


def _check(condition, message):
    if not condition:
        raise ContractError(message)


def _token(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _int_at_least(value, minimum):
    return type(value) is int and value >= minimum


def _unique_tokens(values):
    return isinstance(values, list) and all(map(_token, values)) and len(set(values)) == len(values)


def _identity(row, stage):
    _check(isinstance(row, dict) and set(row) == set(IDENTITY) | STAGE_FIELDS[stage],
           f"{stage}: invalid row fields")
    for field in ("key1", "segment_id"):
        _check(_token(row[field]), f"{stage}: invalid {field}")
    _check(_int_at_least(row["hom_index"], 0), f"{stage}: invalid hom_index")
    _check(row["hom_printed"] is None or _int_at_least(row["hom_printed"], 1),
           f"{stage}: invalid hom_printed")
    _check(row["section"] in ("MAIN", "VN"), f"{stage}: invalid section")
    for field in ("volume", "column"):
        _check(_int_at_least(row[field], 1), f"{stage}: invalid {field}")
    _check(isinstance(row["kind"], str) and row["kind"] in KINDS, f"{stage}: invalid kind")
    target = row["target"]
    _check(target is None or _token(target), f"{stage}: invalid target")
    _check(row["kind"] != "xref" or target is not None, f"{stage}: missing xref target")
    if "anchor" in row:
        _check(_token(row["anchor"]), f"{stage}: invalid anchor")
    if stage == "rendered":
        _check(type(row["visible"]) is bool, "rendered: invalid visible")
    return tuple(row[field] for field in IDENTITY)


def _snapshot(doc, stage, cohort, *, known=None):
    if doc is None:
        return None, {}
    fields = set(COHORT) | set(CAPTURE) | {"rows"}
    if stage != "print":
        fields.add("complete_for")
    _check(isinstance(doc, dict) and set(doc) == fields, f"{stage}: invalid snapshot fields")
    if tuple(doc[field] for field in COHORT) != cohort:
        raise ProvenanceHold("COHORT_NOT_BOUND")
    _check(all(_token(doc[field]) for field in CAPTURE), f"{stage}: invalid capture identifiers")
    _check(isinstance(doc["rows"], list), f"{stage}: rows must be a list")
    covered = None
    if stage != "print":
        _check(_unique_tokens(doc["complete_for"]), f"{stage}: invalid complete_for")
        covered = set(doc["complete_for"])
        _check(known is None or covered <= known, f"{stage}: source ID outside print scope")
    rows = {}
    for row in doc["rows"]:
        _identity(row, stage)
        source_id = row["segment_id"]
        _check(source_id not in rows, f"{stage}: duplicate source ID")
        if covered is not None:
            _check(source_id in covered, f"{stage}: present row outside complete_for")
        rows[source_id] = row
    return covered if covered is not None else set(rows), rows


def _dedup(doc):
    _check(isinstance(doc, list), "dedup: expected list")
    groups = {}
    members_seen = set()
    for group in doc:
        _check(isinstance(group, dict) and set(group) == {
            "key1", "anchor", "source_ids", "evidence_id",
        }, "dedup: invalid map fields")
        key = (group["key1"], group["anchor"])
        _check(all(map(_token, (*key, group["evidence_id"]))), "dedup: invalid anchor/evidence ID")
        ids = group["source_ids"]
        _check(_unique_tokens(ids) and len(ids) >= 2, "dedup: expected distinct source IDs")
        _check(key not in groups and not members_seen.intersection(ids),
               "dedup: duplicate anchor or non-reversible source membership")
        groups[key] = set(ids)
        members_seen.update(ids)
    return groups


def _finding(status, code, *, segment=None, edge=None, detail=None):
    item = {"status": status, "code": code}
    for key, value in (("segment_id", segment), ("edge", edge), ("detail", detail)):
        if value is not None:
            item[key] = value
    return item


def _trace(snapshots):
    findings = []
    evaluations = coverage_checks = 0
    for source_id, source in snapshots["print"][1].items():
        previous = source
        for left, right in zip(STAGES, STAGES[1:]):
            edge = f"{left}->{right}"
            coverage_checks += 1
            covered, rows = snapshots[right]
            if covered is None or source_id not in covered:
                findings.append(_finding("HOLD", "COVERAGE_NOT_OBSERVED", segment=source_id, edge=edge))
                break
            current = rows.get(source_id)
            evaluations += 1
            if current is None or (right == "rendered" and not current["visible"]):
                findings.append(_finding("FAIL", "LOSS_AT_EDGE", segment=source_id, edge=edge))
                break
            changed = [field for field in IDENTITY if current[field] != source[field]]
            if right == "rendered" and current["anchor"] != previous["anchor"]:
                changed.append("anchor")
            if changed:
                findings.append(_finding("FAIL", "IDENTITY_CHANGED", segment=source_id,
                                         edge=edge, detail=changed))
                break
            previous = current
    return findings, evaluations, coverage_checks


def _check_dedup(groups, snapshots):
    """Check reverse membership on independently observed, lineage-valid rows."""
    findings = []
    evaluated = 0
    for stage in ("assembled", "rendered"):
        covered, rows = snapshots[stage]
        if covered is None:
            continue
        observed = defaultdict(set)
        for source_id, row in rows.items():
            if row.get("visible", True):
                observed[(row["key1"], row["anchor"])].add(source_id)
        for key, ids in sorted(observed.items()):
            if len(ids) < 2:
                continue
            evaluated += 1
            declared = groups.get(key)
            if declared is None or not ids <= declared:
                findings.append(_finding("FAIL", "UNDECLARED_SHARED_ANCHOR", detail=[stage, *key]))
        for key, ids in sorted(groups.items()):
            if not ids <= covered:
                findings.append(_finding("HOLD", "DEDUP_COVERAGE_NOT_OBSERVED", detail=[stage, *key]))
                continue
            evaluated += 1
            if observed[key] != ids:
                findings.append(_finding("FAIL", "DEDUP_MEMBERSHIP_MISMATCH", detail=[stage, *key]))
    return findings, evaluated


def _canonical_bytes(snapshot):
    return json.dumps(snapshot, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def _frozen_manifest(raw, digest, synthetic):
    if raw is None or not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest):
        raise ProvenanceHold("FROZEN_MANIFEST_REQUIRED")
    if sha256(raw).hexdigest() != digest:
        raise ProvenanceHold("FROZEN_MANIFEST_DIGEST_MISMATCH")
    doc = _load(raw)
    _check(isinstance(doc, dict) and set(doc) == set(COHORT) | {
        "schema", "mode", "source_ids", "captures",
    }, "invalid frozen manifest fields")
    _check(doc["schema"] == MANIFEST_SCHEMA, "invalid frozen manifest schema")
    _check(doc["mode"] in ("synthetic", "real"), "invalid frozen manifest mode")
    if synthetic != (doc["mode"] == "synthetic"):
        raise ProvenanceHold("SYNTHETIC_MODE_NOT_BOUND")
    cohort = tuple(doc[field] for field in COHORT)
    _check(all(map(_token, cohort)), "invalid manifest cohort")
    _check(_unique_tokens(doc["source_ids"]) and doc["source_ids"],
           "frozen manifest must list unique nonempty expected source IDs")
    captures = doc["captures"]
    _check(isinstance(captures, dict) and set(captures) <= set(STAGES), "invalid manifest stages")
    for binding in captures.values():
        _check(isinstance(binding, dict) and set(binding) == set(CAPTURE) | {"sha256"},
               "invalid capture binding")
        _check(all(_token(binding[field]) for field in CAPTURE), "invalid manifest capture identifiers")
        _check(isinstance(binding["sha256"], str) and DIGEST_RE.fullmatch(binding["sha256"]),
               "invalid capture digest")
    return cohort, set(doc["source_ids"]), captures


def _bind_captures(raw, bindings):
    for stage, snapshot in raw.items():
        if snapshot is None:
            continue
        expected = bindings.get(stage)
        if expected is None:
            raise ProvenanceHold("CAPTURE_BINDING_REQUIRED")
        if (any(snapshot[field] != expected[field] for field in CAPTURE)
                or sha256(_canonical_bytes(snapshot)).hexdigest() != expected["sha256"]):
            raise ProvenanceHold("CAPTURE_BINDING_MISMATCH")
    captures = [item["capture_id"] for item in raw.values() if item is not None]
    if len(set(captures)) != len(captures):
        raise ProvenanceHold("CAPTURES_NOT_INDEPENDENT")
    assembled, rendered = raw.get("assembled"), raw.get("rendered")
    if assembled is not None and rendered is not None:
        if any(assembled[field] == rendered[field] for field in ("producer_id", "artifact_id")):
            raise ProvenanceHold("RENDER_CAPTURE_NOT_INDEPENDENT")


def _audit(doc, manifest):
    _check(isinstance(doc, dict) and set(doc) == set(COHORT) | {
        "schema", "snapshots", "dedup",
    }, "invalid packet fields")
    _check(doc["schema"] == SCHEMA, "invalid packet schema")
    cohort, expected, bindings = manifest
    if tuple(doc[field] for field in COHORT) != cohort:
        raise ProvenanceHold("COHORT_NOT_BOUND")
    raw = doc["snapshots"]
    _check(isinstance(raw, dict) and set(raw) <= set(STAGES), "invalid stage name")
    snapshots = {"print": _snapshot(raw.get("print"), "print", cohort)}
    source = snapshots["print"][1]
    if snapshots["print"][0] is None:
        return [_finding("HOLD", "PRINT_SCOPE_NOT_OBSERVED")], 0, 0, 0, 0
    if set(source) != expected:
        return [_finding("FAIL", "EXPECTED_SOURCE_INVENTORY_MISMATCH",
                         detail={"missing": sorted(expected - set(source)),
                                 "unexpected": sorted(set(source) - expected)})], len(source), 0, 0, 0
    for stage in STAGES[1:]:
        snapshots[stage] = _snapshot(raw.get(stage), stage, cohort, known=expected)
    _bind_captures(raw, bindings)
    groups = _dedup(doc["dedup"])
    cross_homonym = []
    for key, ids in groups.items():
        _check(ids <= set(source), "dedup: unknown print source ID")
        # MAIN/VN and distinct xref targets must never be hidden by dedup.
        for field in ("key1", "section", "kind", "target"):
            _check(len({source[source_id][field] for source_id in ids}) == 1,
                   f"dedup: members disagree on {field}")
        _check(all(source[source_id]["key1"] == key[0] for source_id in ids),
               "dedup: anchor key1 mismatch")
        homonyms = {(source[source_id]["hom_index"], source[source_id]["hom_printed"])
                    for source_id in ids}
        if len(homonyms) != 1:
            cross_homonym.append(_finding("HOLD", "CROSS_HOMONYM_UNSUPPORTED", detail=list(key)))
    findings, edges, coverage = _trace(snapshots)
    dedup_findings, dedup_checks = _check_dedup(groups, snapshots)
    return findings + dedup_findings + cross_homonym, len(source), edges, coverage, dedup_checks


def _load(payload):
    def unique_object(pairs):
        result = dict(pairs)
        _check(len(result) == len(pairs), "duplicate JSON field")
        return result

    return json.loads(payload.decode("utf-8"), object_pairs_hook=unique_object)


def audit_packet(payload: bytes, *, manifest_payload: bytes | None = None,
                 manifest_sha256: str | None = None, synthetic: bool = False) -> GateEvidence:
    """Audit bounded metadata; real capture authenticity is out of scope."""
    evidence = GateEvidence(GATE, "Scoped print-to-rendered PWG lineage; offline metadata only")
    edges = coverage = dedup_checks = rows = expected = 0
    try:
        manifest = _frozen_manifest(manifest_payload, manifest_sha256, synthetic)
        expected = len(manifest[1])
        findings, rows, edges, coverage, dedup_checks = _audit(_load(payload), manifest)
    except ProvenanceHold as hold:
        findings = [_finding("HOLD", str(hold))]
    except ValueError as error:
        # Avoid echoing submitted content in errors.
        detail = str(error) if isinstance(error, ContractError) else "invalid UTF-8 JSON"
        findings = [_finding("FAIL", "INVALID_PACKET_OR_MANIFEST", detail=detail)]
    evidence.add_input("packet", units=rows, content=payload)
    evidence.add_input("external_frozen_manifest", units=expected, content=manifest_payload,
                       exists=manifest_payload is not None)
    evidence.add_predicate("expected_source_inventory", int(bool(expected)),
                           sum(item["code"] == "EXPECTED_SOURCE_INVENTORY_MISMATCH"
                               for item in findings))
    evidence.add_predicate("adjacent_scope_coverage", coverage,
                           sum(item["code"] == "COVERAGE_NOT_OBSERVED" for item in findings))
    evidence.add_predicate("adjacent_lineage", edges,
                           sum(item["code"] in {"LOSS_AT_EDGE", "IDENTITY_CHANGED"} for item in findings))
    evidence.add_predicate("reversible_anchor_membership", dedup_checks,
                           sum(item["code"].startswith(("UNDECLARED_SHARED", "DEDUP_MEMBERSHIP"))
                               for item in findings))
    if not synthetic:
        # Equality of hash strings is an integrity check, not a trust root.
        # Do not present inferred losses from a real manifest as confirmed.
        findings = [dict(item, status="UNVERIFIED") for item in findings]
        findings.append(_finding("HOLD", "REAL_CAPTURE_AUTHENTICITY_NOT_VERIFIED"))
    evidence.note("findings", findings)
    evidence.note("authority", "synthetic_contract_only" if synthetic else "real_unverified")
    statuses = {item["status"] for item in findings}
    evidence.set_verdict("fail" if "FAIL" in statuses else "inconclusive" if statuses else "pass")
    evidence.assert_nonvacuous()
    return evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path, help="local UTF-8 snapshot packet")
    parser.add_argument("--manifest", type=Path, help="separate frozen source-and-capture manifest")
    parser.add_argument("--manifest-sha256", help="expected manifest SHA-256 from outside the packet")
    parser.add_argument("--synthetic", action="store_true", help="allow contract verdict on synthetic inputs only")
    parser.add_argument("--evidence", type=Path, help="optional local GateEvidence sidecar")
    args = parser.parse_args(argv)
    manifest_payload = None
    if args.manifest is not None:
        if args.manifest.resolve() == args.packet.resolve():
            parser.error("frozen manifest must be separate from the packet")
        try:
            manifest_payload = args.manifest.read_bytes()
        except OSError:
            pass  # Unreadable manifest remains unverified (not a synthetic failure).
    try:
        payload = args.packet.read_bytes()
    except OSError:
        evidence = GateEvidence(GATE, "Scoped print-to-rendered PWG lineage; offline metadata only")
        evidence.add_input("packet", exists=False)
        evidence.note("findings", [_finding("HOLD", "PACKET_NOT_READABLE")])
        evidence.set_verdict("inconclusive")
        evidence.assert_nonvacuous()
    else:
        evidence = audit_packet(payload, manifest_payload=manifest_payload,
                                manifest_sha256=args.manifest_sha256, synthetic=args.synthetic)
    if args.evidence:
        if any(path is not None and args.evidence.resolve() == path.resolve()
               for path in (args.packet, args.manifest)):
            parser.error("evidence must not overwrite an input")
        evidence.emit(args.evidence)
    print(json.dumps(evidence.to_dict(), ensure_ascii=True, sort_keys=True))
    return {"pass": 0, "fail": 1, "inconclusive": 2}[evidence.verdict]


if __name__ == "__main__":
    sys.exit(main())
