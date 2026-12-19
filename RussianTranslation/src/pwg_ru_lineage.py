#!/usr/bin/env python
"""Offline, metadata-only print -> RU store -> assembled -> rendered lineage.

Supply a pwg.ru_lineage.v1 UTF-8 JSON packet: scope_id, snapshots keyed by
print/store/assembled/rendered, and dedup (a list, empty by default). Each
snapshot carries its own capture_id, the same scope_id, and rows. The print
rows define the bounded source scope; the other stages additionally declare
complete_for as a list of exact source IDs actually inspected for presence
or absence. Missing snapshots or coverage are not evidence of a loss.

Every row carries IDENTITY; the assembly/render stages add a local anchor
(scoped by key1), and the rendered stage adds independently observed visible.
The print row identity includes both the internal homonym index and nullable
printed homonym, plus MAIN/VN, a positive volume and column, a segment ID
unique within the packet, kind, and nullable target (required for xref).
Never reconstruct these from a headword, anchor or neighboring entry.

The optional assembler trace reports kept/collapsed/empty per input ID. The
collector joins those observations back to the explicit source IDs; it must
not use render visibility or store/print membership to infer another stage's
coverage, nor copy every member of a declared alias into the rendered snapshot
unless its lineage markers are actually evidenced there. A shared anchor
requires an exact reversible member list (key1, anchor, source_ids) and an
evidence_id from editorial review. The gate checks membership and comparable
identity, not the meaning of a shared translation or the external authenticity
of supplied captures. PASS means this observed bounded packet is consistent;
it does not approve publication or verify a live card.

CLI: python src/pwg_ru_lineage.py packet.json [--evidence local.evidence.json]
Exit 0 / 1 / 2 respectively: pass / fail / not enough evidence. No write
without --evidence; never give the gate actual dictionary bodies or secrets.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

from pilot.gate_evidence import GateEvidence


SCHEMA = "pwg.ru_lineage.v1"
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


def _snapshot(doc, stage, scope, *, known=None):
    if doc is None:
        return None, {}
    fields = {"capture_id", "scope_id", "rows"}
    if stage != "print":
        fields.add("complete_for")
    _check(isinstance(doc, dict) and set(doc) == fields, f"{stage}: invalid snapshot fields")
    _check(_token(doc["capture_id"]) and scope == doc["scope_id"], f"{stage}: scope/capture mismatch")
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


def _audit(doc):
    _check(isinstance(doc, dict) and set(doc) == {"schema", "scope_id", "snapshots", "dedup"},
           "invalid packet fields")
    _check(doc["schema"] == SCHEMA and _token(doc["scope_id"]), "invalid packet schema/scope")
    raw = doc["snapshots"]
    _check(isinstance(raw, dict) and set(raw) <= set(STAGES), "invalid stage name")
    snapshots = {"print": _snapshot(raw.get("print"), "print", doc["scope_id"])}
    source = snapshots["print"][1]
    for stage in STAGES[1:]:
        snapshots[stage] = _snapshot(raw.get(stage), stage, doc["scope_id"],
                                     known=set(source) if source else None)
    captures = [row["capture_id"] for row in raw.values() if row is not None]
    _check(len(set(captures)) == len(captures), "capture IDs must distinguish stage observations")
    groups = _dedup(doc["dedup"])
    if not source:
        return [_finding("HOLD", "PRINT_SCOPE_NOT_OBSERVED")], 0, 0, 0
    for key, ids in groups.items():
        _check(ids <= set(source), "dedup: unknown print source ID")
        # One anchor may represent multiple print positions only within an entry,
        # one source section, and one kind/target. It cannot hide a VN or xref.
        for field in ("key1", "section", "kind", "target"):
            _check(len({source[source_id][field] for source_id in ids}) == 1,
                   f"dedup: members disagree on {field}")
        _check(all(source[source_id]["key1"] == key[0] for source_id in ids),
               "dedup: anchor key1 mismatch")
    findings, edges, coverage = _trace(snapshots)
    dedup_findings, dedup_checks = _check_dedup(groups, snapshots)
    return findings + dedup_findings, edges, coverage, dedup_checks


def _load(payload):
    def unique_object(pairs):
        result = dict(pairs)
        _check(len(result) == len(pairs), "duplicate JSON field")
        return result

    return json.loads(payload.decode("utf-8"), object_pairs_hook=unique_object)


def audit_packet(payload: bytes) -> GateEvidence:
    """Audit exact bytes without opening a store, a public page or a model."""
    evidence = GateEvidence(GATE, "Scoped print-to-rendered PWG lineage; offline metadata only")
    edges = coverage = dedup_checks = rows = 0
    try:
        doc = _load(payload)
        findings, edges, coverage, dedup_checks = _audit(doc)
        observed = doc["snapshots"].get("print")
        rows = len(observed["rows"]) if observed is not None else 0
    except ValueError as error:
        # Avoid echoing supplied content. Error messages above name fields, not values.
        detail = str(error) if isinstance(error, ContractError) else "invalid UTF-8 JSON"
        findings = [_finding("FAIL", "INVALID_PACKET", detail=detail)]
    evidence.add_input("packet", units=rows, content=payload)
    evidence.add_predicate("adjacent_scope_coverage", coverage,
                           sum(item["code"] == "COVERAGE_NOT_OBSERVED" for item in findings))
    evidence.add_predicate("adjacent_lineage", edges,
                           sum(item["code"] in {"LOSS_AT_EDGE", "IDENTITY_CHANGED"} for item in findings))
    evidence.add_predicate("reversible_anchor_membership", dedup_checks,
                           sum(item["code"].startswith(("UNDECLARED_SHARED", "DEDUP_MEMBERSHIP"))
                               for item in findings))
    evidence.note("findings", findings)
    statuses = {item["status"] for item in findings}
    evidence.set_verdict("fail" if "FAIL" in statuses else "inconclusive" if statuses else "pass")
    evidence.assert_nonvacuous()
    return evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path, help="local UTF-8 snapshot packet")
    parser.add_argument("--evidence", type=Path, help="optional local GateEvidence sidecar")
    args = parser.parse_args(argv)
    try:
        payload = args.packet.read_bytes()
    except OSError:
        evidence = GateEvidence(GATE, "Scoped print-to-rendered PWG lineage; offline metadata only")
        evidence.add_input("packet", exists=False)
        evidence.note("findings", [_finding("HOLD", "PACKET_NOT_READABLE")])
        evidence.set_verdict("inconclusive")
        evidence.assert_nonvacuous()
    else:
        evidence = audit_packet(payload)
    if args.evidence:
        if args.evidence.resolve() == args.packet.resolve():
            parser.error("evidence must not overwrite the input packet")
        evidence.emit(args.evidence)
    # ASCII on stdout makes redirected JSON deterministic across consoles.
    print(json.dumps(evidence.to_dict(), ensure_ascii=True, sort_keys=True))
    return {"pass": 0, "fail": 1, "inconclusive": 2}[evidence.verdict]


if __name__ == "__main__":
    sys.exit(main())
