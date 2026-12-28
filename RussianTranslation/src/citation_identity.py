"""Pure reference adapter; no parsing, I/O, URL resolution, or trust establishment.

Trusted inputs must be supplied by the existing index and independent evidence
store. Their custody, authorization, and actual browser/scan review are outside
this module. Do not populate receipts from resolver hints or a candidate author.
"""
import hashlib
import json
import re
from urllib.parse import urlsplit
from datetime import datetime, timezone

NORMALIZATION = "raw-utf8-v1"
KINDS = ("dictionary-print", "literary-attestation", "internal-crossref")
SOURCE_KEYS = ("source_repo", "commit", "path", "sha256")
ORIGIN_KEYS = ("dict", "edition_id", "L", *SOURCE_KEYS, "pc_raw")
LOCATOR_KEYS = ("volume", "page", "column", "line", "verse")
TARGET_KEYS = ("work_id", "edition_id", "revision", "locator", "source", "dict", "L", "sense_id")
SELECTOR_KEYS = ("surface_sha256", "offsets_codepoints", "exact", "prefix", "suffix", "raw_byte_span", "normalization_version")
SCAN_KEYS = ("manifest", "canvas", "xywh_px", "image_sha256", "width", "height", "rotation", "page_index")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":")).encode("utf-8"))


def _utf8(value):
    if type(value) is not str:
        return False
    try:
        value.encode("utf-8")
        return True
    except UnicodeError:
        return False


def _str(value):
    return _utf8(value) and bool(value.strip())


def _hex(value, n):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{%d}" % n, value) is not None


def _keys(value, keys):
    return type(value) is dict and set(value) == set(keys)


def _nullable_text(value):
    return value is None or _str(value)


def _span(value, limit):
    return (type(value) is list and len(value) == 2
            and all(type(v) is int for v in value)
            and 0 <= value[0] < value[1] <= limit)


def _source(value):
    return (_keys(value, SOURCE_KEYS) and _str(value["source_repo"])
            and _hex(value["commit"], 40) and _hex(value["sha256"], 64)
            and _str(value["path"]) and not value["path"].startswith("/")
            and all(p not in ("", ".", "..") for p in value["path"].split("/")))


def _origin(value):
    return (_keys(value, ORIGIN_KEYS) and all(_str(value[k]) for k in ("dict", "edition_id", "L"))
            and _nullable_text(value["pc_raw"])
            and _source({k: value[k] for k in SOURCE_KEYS}))


def _source_key(value):
    return (value["source_repo"], value["path"])


def _source_fields(value):
    return {k: value[k] for k in SOURCE_KEYS}


def _target(value, kind, origin):
    if (not _keys(value, TARGET_KEYS) or not _str(value["edition_id"])
            or not _source(value["source"]) or value["revision"] != value["source"]["commit"]
            or not _keys(value["locator"], LOCATOR_KEYS)
            or not all(_nullable_text(v) for v in value["locator"].values())
            or not _nullable_text(value["sense_id"])):
        return False
    if kind == "literary-attestation":
        return (_str(value["work_id"]) and value["dict"] is None and value["L"] is None
                and any(v is not None for v in value["locator"].values()))
    if (value["work_id"] is not None or value["dict"] != origin["dict"]
            or value["edition_id"] != origin["edition_id"] or not _str(value["L"])
            or value["source"] != _source_fields(origin)):
        return False
    return kind != "dictionary-print" or value["L"] == origin["L"]


def _https_identity(value):
    """Conservative HTTPS authority identity; preserve the exact URI suffix.

    Accept ASCII DNS names (use canonical ASCII IDNA labels for international
    names) and an optional literal default port. Host case and explicit :443
    have the same authority; percent-encoded hosts, credentials, IP literals,
    noncanonical ports and ambiguous authorities are not accepted. No DNS,
    network resolution or path/query/fragment normalization is performed.
    """
    if (not _str(value) or value[:8].lower() != "https://"
            or any(ord(c) <= 32 or ord(c) == 127 for c in value) or "\\" in value):
        return None
    try:
        parts = urlsplit(value)
        authority = re.fullmatch(r"([A-Za-z0-9.-]+)(?::443)?", parts.netloc)
        if not authority or parts.scheme != "https":
            return None
        host = authority.group(1).lower()
        labels = host.split(".")
        if (len(host) > 253 or len(labels) < 2 or not labels[-1][:1].isalpha()
                or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                       for label in labels)):
            return None
        for label in labels:
            if label.startswith("xn--"):
                raw = label.encode("ascii")
                if raw.decode("idna").encode("idna") != raw:
                    return None
        # The original exact URI is still bound by its independent receipt.
        return host, value[8 + len(parts.netloc):]
    except (ValueError, UnicodeError):
        return None


def _https(value):
    return _https_identity(value) is not None


def _receipt(receipts, evidence_snapshots, stage, binding):
    key = digest({"stage": stage, "binding": binding})
    row = receipts.get(key)
    if not _keys(row, ("binding_sha256", "evidence_sha", "method", "verified_at",
                       "author", "independent_reviewer")):
        return None
    if (row["binding_sha256"] != key or not _hex(row["evidence_sha"], 64)
            or not all(_str(row[k]) for k in ("method", "verified_at", "author", "independent_reviewer"))
            or row["author"].strip().casefold() == row["independent_reviewer"].strip().casefold()):
        return None
    evidence = evidence_snapshots.get(row["evidence_sha"])
    if type(evidence) is not bytes or sha(evidence) != row["evidence_sha"]:
        return None
    try:
        dt = datetime.fromisoformat(row["verified_at"].replace("Z", "+00:00"))
        if dt.tzinfo is None or dt.utcoffset() != timezone.utc.utcoffset(dt):
            return None
    except ValueError:
        return None
    return {k: row[k] for k in ("evidence_sha", "method", "verified_at", "independent_reviewer")}


def receipt_key(stage, binding):
    """Stable key for independently accepted evidence, not a receipt generator."""
    if stage not in ("text", "scan"):
        raise ValueError("unsupported stage")
    return digest({"stage": stage, "binding": binding})


def _bytes(source, selected_sources, snapshots):
    """One accepted revision per (repo,path), not a 'latest commit' lookup."""
    selected = selected_sources.get(_source_key(source))
    if selected is None:
        return None, "unavailable"
    if selected != source:
        return None, "stale"
    data = snapshots.get((source["source_repo"], source["commit"], source["path"]))
    if type(data) is not bytes:
        return None, "unavailable"
    if sha(data) != source["sha256"]:
        return None, "stale"
    return data, None


def _record_key(origin):
    return tuple(origin[k] for k in ("dict", "edition_id", "L", "source_repo", "commit"))


def _records(rows, origin):
    # Do not deduplicate duplicate records: identical metadata is not unique evidence.
    return [r for r in rows if type(r) is dict and _origin(r.get("origin"))
            and _record_key(r["origin"]) == _record_key(origin)]


def _record_ownership_error(rows, owner, span, limit):
    """One raw byte owner for the relevant range, within the pinned file.

    Qualified record identity is required: a raw L alone is not unique
    across dictionaries or editions, even in the same pinned file.
    A matching source row with invalid metadata cannot establish disjointness.
    Half-open adjacent spans and rows from other source revisions/files remain
    independent. Same qualified-identity duplicates are handled by _records.
    """
    source = owner["origin"]
    for row in rows:
        if row is owner or type(row) is not dict or type(row.get("origin")) is not dict:
            continue
        other = row["origin"]
        if any(other.get(k) != source[k] for k in ("source_repo", "commit", "path")):
            continue
        other_span = row.get("raw_byte_span")
        if (not _origin(other) or other["sha256"] != source["sha256"]
                or not _span(other_span, limit)):
            return "unavailable", "record_inventory_invalid"
        if (_record_key(other) != _record_key(source)
                and max(span[0], other_span[0]) < min(span[1], other_span[1])):
            return "ambiguous", "record_overlap"
    return None, None


def _scan_metadata_conflict(scan_pages, page):
    """A physical canvas or manifest/page slot has one immutable metadata tuple.

    Different target locators may legitimately share exactly the same canvas.
    Do not count such rows as duplicate target receipts; incompatible metadata
    anywhere on that identity does invalidate the scan, not verified text.
    """
    canvas = _https_identity(page["canvas"])
    manifest = _https_identity(page["manifest"])
    for candidate in scan_pages:
        if type(candidate) is not dict:
            return True  # Unknown page authority cannot establish disjointness.
        other_canvas = _https_identity(candidate.get("canvas"))
        other_manifest = _https_identity(candidate.get("manifest"))
        if other_canvas is None or other_manifest is None:
            # Invalid or noncanonical authority cannot establish disjointness.
            return True
        same_canvas = other_canvas == canvas
        same_manifest = other_manifest == manifest
        index = candidate.get("page_index")
        # A different canvas in this manifest may occupy the very same slot.
        # Only a valid integer index can establish that the slots are disjoint.
        if same_manifest and (type(index) is not int or index < 0):
            return True
        same_slot = same_manifest and index == page["page_index"]
        if (same_canvas or same_slot) and (
                other_canvas != canvas or other_manifest != manifest or any(
                    type(candidate.get(k)) is not type(v) or candidate.get(k) != v
                    for k, v in page.items() if k not in ("canvas", "manifest"))):
            return True
    return False


def _selector(selector, surface_bytes, surface_byte_span):
    if (not _keys(selector, SELECTOR_KEYS) or selector["normalization_version"] != NORMALIZATION
            or not _hex(selector["surface_sha256"], 64)
            or not _str(selector["exact"]) or not _utf8(selector["prefix"])
            or not _utf8(selector["suffix"])):
        return "unavailable", "invalid_selector"
    if sha(surface_bytes) != selector["surface_sha256"]:
        return "stale", "surface_digest"
    try:
        surface = surface_bytes.decode("utf-8")
    except UnicodeError:
        return "unavailable", "invalid_surface"
    offsets = selector["offsets_codepoints"]
    if not _span(offsets, len(surface)):
        return "unavailable", "invalid_offsets"
    a, b = offsets
    exact, prefix, suffix = (selector[k] for k in ("exact", "prefix", "suffix"))
    if surface[a:b] != exact:
        return "stale", "exact_offset_mismatch"
    def context(pos):
        stop = pos + len(exact)
        return (pos >= len(prefix) and surface[pos-len(prefix):pos] == prefix
                and surface[stop:stop+len(suffix)] == suffix)
    if not context(a):
        return "stale", "quote_context_mismatch"
    hits = []
    pos = -1
    while True:
        pos = surface.find(exact, pos + 1)
        if pos == -1:
            break
        if context(pos):
            hits.append(pos)
            if len(hits) > 1:
                return "ambiguous", "quote_not_unique"
    if hits != [a]:
        return "stale", "quote_position"
    raw = selector["raw_byte_span"]
    first = surface_byte_span[0] + len(surface[:a].encode("utf-8"))
    last = surface_byte_span[0] + len(surface[:b].encode("utf-8"))
    if (type(raw) is not list or len(raw) != 2 or any(type(v) is not int for v in raw)
            or raw != [first, last]):
        return "stale", "quote_byte_position"
    return None, None


def _scan(scan):
    if not _keys(scan, SCAN_KEYS) or not _https(scan["manifest"]) or not _https(scan["canvas"]):
        return False
    if (not _hex(scan["image_sha256"], 64) or not all(type(scan[k]) is int for k in
          ("width", "height", "rotation", "page_index")) or scan["width"] <= 0 or scan["height"] <= 0
            or scan["rotation"] not in (0, 90, 180, 270) or scan["page_index"] < 0):
        return False
    xywh = scan["xywh_px"]
    if type(xywh) is not list or len(xywh) != 4 or any(type(x) is not int for x in xywh):
        return False
    x, y, w, h = xywh
    return x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= scan["width"] and y+h <= scan["height"]


def text_binding(origin, sense_id, origin_span, kind, target, selector, surface_span, uri, rights):
    """The exact independent text-review scope. URI is never inferred."""
    return {"origin": origin, "sense_id": sense_id, "origin_span_bytes": origin_span,
            "kind": kind, "target": target, "selector": selector,
            "surface_span_bytes": surface_span, "uri": uri, "rights": rights}


def resolve(candidate, *, selected_sources, snapshots, records, surfaces, scan_pages, image_snapshots, receipts, evidence_snapshots):
    """Project one extracted candidate to a canonical citation or safe HOLD.

    records: list of trusted {origin, raw_byte_span, sense_ids}.
    surfaces: list of trusted {target, surface_span_bytes, rights}; target must be unique.
    scan_pages: list of trusted {target, manifest, canvas, image_sha256, width,
      height, rotation, page_index, rights}; geometry additionally requires scan receipt.
    image_snapshots: trusted immutable image bytes by (manifest, canvas, image_sha256).
    Page dimensions/rotation require separately trusted canvas metadata; fixture only.
    receipts: trusted independent read-only evidence mapping by receipt_key.
    evidence_snapshots: immutable receipt evidence bytes keyed by SHA256.
    All authorities are injected; this cannot itself establish their authenticity.
    """
    out = {"id": None, "sense_id": None, "kind": None, "origin": None, "origin_span_bytes": None,
           "target": None, "selector": None, "surface_span_bytes": None, "scan": None, "rights": None}
    def finish(status, reason, receipt=None, scan_receipt=None):
        out["verification"] = {"status": status, "reason": reason,
                               "method": None, "evidence_sha": None, "verified_at": None,
                               "independent_reviewer": None, "scan_receipt": scan_receipt}
        if receipt:
            out["verification"].update(receipt)
        return out
    if (not all(type(v) is dict for v in (selected_sources, snapshots, image_snapshots, receipts, evidence_snapshots))
            or not all(type(v) is list for v in (records, surfaces, scan_pages))):
        return finish("unavailable", "invalid_authority_inventory")
    if type(candidate) is not dict:
        return finish("unavailable", "invalid_candidate")
    origin, sense_id, kind = (candidate.get(k) for k in ("origin", "sense_id", "kind"))
    if not _origin(origin) or not _str(sense_id) or kind not in KINDS:
        return finish("unavailable", "invalid_origin")
    out.update(origin=origin.copy(), sense_id=sense_id, kind=kind)
    source = _source_fields(origin)
    source_bytes, err = _bytes(source, selected_sources, snapshots)
    if err:
        return finish(err, "origin_source")
    choices = _records(records, origin)
    if len(choices) != 1:
        return finish("ambiguous" if choices else "unavailable", "origin_record_count")
    bound = choices[0]
    span = candidate.get("origin_span_bytes")
    rec_span = bound.get("raw_byte_span")
    senses = bound.get("sense_ids")
    if (bound["origin"] != origin or not _span(rec_span, len(source_bytes))
            or type(senses) is not list or senses.count(sense_id) != 1
            or not _span(span, len(source_bytes))
            or not (rec_span[0] <= span[0] < span[1] <= rec_span[1])):
        return finish("unavailable", "origin_record_binding")
    ownership, reason = _record_ownership_error(records, bound, span, len(source_bytes))
    if ownership:
        return finish(ownership, "origin_" + reason)
    # Validate UTF-8 boundaries without parsing or changing the input.
    try:
        source_bytes[:span[0]].decode("utf-8")
        source_bytes[span[0]:span[1]].decode("utf-8")
    except UnicodeError:
        return finish("unavailable", "origin_byte_boundary")
    out["origin_span_bytes"] = span.copy()
    target = candidate.get("target")
    if not _target(target, kind, origin):
        return finish("unavailable", "invalid_or_missing_target")
    # Keep identity even while proposed; no unverified href or geometry.
    from copy import deepcopy
    out["target"] = deepcopy(target)
    out["target"]["uri"] = None


    if kind != "literary-attestation":
        dest_origin = dict(origin, L=target["L"])
        dest = _records(records, dest_origin)
        if len(dest) != 1:
            return finish("ambiguous" if dest else "unavailable", "target_record_count")
        # Exact target sense if one is explicitly supplied; no guessing a sense.
        if _source_fields(dest[0]["origin"]) != target["source"]:
            return finish("unavailable", "target_record_source")
        ts = target["sense_id"]
        if ts is not None and (type(dest[0].get("sense_ids")) is not list
                               or dest[0]["sense_ids"].count(ts) != 1):
            return finish("unavailable", "target_sense_binding")
    data, err = _bytes(target["source"], selected_sources, snapshots)
    if err:
        return finish(err, "target_source")
    matches = [row for row in surfaces if type(row) is dict and row.get("target") == target]
    if len(matches) != 1:
        return finish("ambiguous" if matches else "unavailable", "target_surface_count")
    surface_span = matches[0].get("surface_span_bytes")
    if not _span(surface_span, len(data)):
        return finish("unavailable", "target_surface_span")
    if kind != "literary-attestation":
        dest_span = dest[0].get("raw_byte_span")
        if not _span(dest_span, len(data)) or not (dest_span[0] <= surface_span[0] < surface_span[1] <= dest_span[1]):
            return finish("unavailable", "target_surface_outside_record")
        ownership, reason = _record_ownership_error(records, dest[0], surface_span, len(data))
        if ownership:
            return finish(ownership, "target_" + reason)
    selector = candidate.get("selector")
    status, reason = _selector(selector, data[surface_span[0]:surface_span[1]], surface_span)
    if status:
        return finish(status, reason)
    out["id"] = digest({"origin": origin, "sense_id": sense_id, "origin_span_bytes": span,
                        "kind": kind, "target": target, "selector": selector})
    # The selector contains a quote; unknown/restricted rights cannot publish it.
    rights = matches[0].get("rights")
    if rights not in ("public-domain", "licensed") or rights != candidate.get("rights"):
        return finish("unavailable", "quote_publication_rights")
    out["rights"] = rights
    uri = candidate.get("uri")
    if uri is not None and not _https(uri):
        return finish("unavailable", "invalid_uri")
    binding = text_binding(origin, sense_id, span, kind, target, selector, surface_span, uri, rights)
    text_receipt = _receipt(receipts, evidence_snapshots, "text", binding)
    if not text_receipt:
        return finish("proposed", "independent_text_receipt_missing")
    out["selector"] = deepcopy(selector)
    out["surface_span_bytes"] = surface_span.copy()
    out["target"]["uri"] = uri
    scan = candidate.get("scan")
    if scan is None:
        return finish("verified_text", "scan_not_requested", text_receipt)
    if kind == "internal-crossref":
        return finish("verified_text", "scan_not_applicable", text_receipt)
    if not _scan(scan):
        return finish("verified_text", "invalid_scan", text_receipt)
    page = {k: scan[k] for k in SCAN_KEYS if k != "xywh_px"}
    pages = [p for p in scan_pages if type(p) is dict and p.get("target") == target]
    exact_pages = [p for p in pages if p == {"target": target, **page, "rights": rights}]
    if len(exact_pages) != 1:
        return finish("verified_text", "scan_page_binding", text_receipt)
    # An identical canvas/page identifier with conflicting metadata is not unique.
    canvas = _https_identity(scan["canvas"])
    manifest = _https_identity(scan["manifest"])
    if sum(1 for p in pages if _https_identity(p.get("canvas")) == canvas
           or (_https_identity(p.get("manifest")) == manifest
               and p.get("page_index") == scan["page_index"])) != 1:
        return finish("verified_text", "scan_page_ambiguous", text_receipt)
    if _scan_metadata_conflict(scan_pages, page):
        return finish("verified_text", "scan_page_ambiguous", text_receipt)
    img = image_snapshots.get((scan["manifest"], scan["canvas"], scan["image_sha256"]))
    if type(img) is not bytes or sha(img) != scan["image_sha256"]:
        return finish("verified_text", "scan_image_digest", text_receipt)
    scan_receipt = _receipt(receipts, evidence_snapshots, "scan", {"text": binding, "scan": scan})
    if not scan_receipt:
        return finish("verified_text", "independent_scan_receipt_missing", text_receipt)
    out["scan"] = deepcopy(scan)
    return finish("verified_text_and_scan", "exact_evidence", text_receipt, scan_receipt)


def citation_edge_hint(edge):
    """Adapter for citation_edges.extract_citation_edges output; no parsing.
    Hints are not clickable, do not supply edition/pin/quote, and cannot verify.
    The existing resolver remains the only source of its proposed work match.
    """
    if type(edge) is not dict:
        return {"status": "unavailable", "work_id": None, "uri": None}
    return {"status": "proposed" if edge.get("resolver_status") in ("map", "bib") else "unavailable",
            "work_id": edge.get("work_id") if _str(edge.get("work_id")) else None,
            "uri": None}
