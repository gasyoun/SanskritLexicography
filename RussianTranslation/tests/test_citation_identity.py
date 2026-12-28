"""Synthetic-only proof controls. No corpus, actual scan, network, or resolver I/O."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import citation_identity as ci


def fixture(kind="literary-attestation"):
    source_text = "ENTRY-ONE: marker α; ENTRY-TWO: same target."
    source = source_text.encode("utf-8")
    origin = {"dict": "fixture-dict", "edition_id": "edition-A", "L": "1",
              "source_repo": "fixture/source", "commit": "a"*40, "path": "source.txt",
              "sha256": ci.sha(source), "pc_raw": "1a"}
    origin_source = {k: origin[k] for k in ci.SOURCE_KEYS}
    one_end = len("ENTRY-ONE: marker α; ".encode("utf-8"))
    two = dict(origin, L="2", pc_raw="2b")
    record_rows = [{"origin": origin.copy(), "raw_byte_span": [0, one_end], "sense_ids": ["s1", "s2"]},
                   {"origin": two, "raw_byte_span": [one_end, len(source)], "sense_ids": ["s3"]}]
    if kind == "literary-attestation":
        text = "α 😀 pre agni post; other agni end."
        surface = text.encode("utf-8")
        target_bytes = b"HEADER\n" + surface + b"\nEND"
        target_source = {"source_repo": "fixture/work", "commit": "b"*40, "path": "edition.txt",
                         "sha256": ci.sha(target_bytes)}
        target = {"work_id": "fixture-work", "edition_id": "work-edition-B", "revision": "b"*40,
                  "locator": {"volume": None, "page": "7", "column": None, "line": "3", "verse": None},
                  "source": target_source, "dict": None, "L": None, "sense_id": None}
        exact, prefix, suffix = "agni", "pre ", " post"
        surface_span = [7, 7+len(surface)]
    else:
        target_source = origin_source.copy()
        target_bytes = source
        if kind == "dictionary-print":
            surface_span = [0, one_end]
            exact, prefix, suffix = "marker", "ONE: ", " α"
            dest_L, dest_sense, page = "1", "s1", "1"
        else:
            surface_span = [one_end, len(source)]
            exact, prefix, suffix = "same target", "TWO: ", "."
            dest_L, dest_sense, page = "2", "s3", "2"
        surface = source[surface_span[0]:surface_span[1]]
        text = surface.decode("utf-8")
        target = {"work_id": None, "edition_id": origin["edition_id"], "revision": origin["commit"],
                  "locator": {"volume": None, "page": page, "column": None, "line": None, "verse": None},
                  "source": target_source, "dict": origin["dict"], "L": dest_L, "sense_id": dest_sense}
    at = text.index(exact)
    selector = {"surface_sha256": ci.sha(surface), "exact": exact, "prefix": prefix, "suffix": suffix,
                "offsets_codepoints": [at, at+len(exact)],
                "raw_byte_span": [surface_span[0]+len(text[:at].encode("utf-8")),
                                  surface_span[0]+len(text[:at+len(exact)].encode("utf-8"))],
                "normalization_version": ci.NORMALIZATION}
    img = b"synthetic-image-not-an-actual-encoded-scan"
    scan = {"manifest": "https://fixture.invalid/manifest", "canvas": "https://fixture.invalid/canvas/7",
            "xywh_px": [7, 13, 11, 9], "image_sha256": ci.sha(img),
            "width": 100, "height": 120, "rotation": 90, "page_index": 6}
    candidate = {"kind": kind, "origin": origin, "origin_span_bytes": [11, 17],
                 "sense_id": "s1", "target": target, "selector": selector,
                 "uri": None if kind == "internal-crossref" else "https://fixture.invalid/edition#p7",
                 "scan": None if kind == "internal-crossref" else scan, "rights": "public-domain"}
    ctx = {"selected_sources": {(s["source_repo"], s["path"]): s.copy() for s in (origin_source, target_source)},
           "snapshots": {(s["source_repo"], s["commit"], s["path"]): b
                         for s, b in ((origin_source, source), (target_source, target_bytes))},
           "records": record_rows,
           "surfaces": [{"target": copy.deepcopy(target), "surface_span_bytes": surface_span[:],
                         "rights": "public-domain"}],
           "scan_pages": [{"target": copy.deepcopy(target),
                           **{k: v for k, v in scan.items() if k != "xywh_px"}, "rights": "public-domain"}],
           "image_snapshots": {(scan["manifest"], scan["canvas"], scan["image_sha256"]): img},
           "receipts": {}, "evidence_snapshots": {}}
    return candidate, ctx


def accepted(c, ctx, stage="both"):
    """Fake trusted registry row for tests only; NOT a production receipt writer."""
    surface = ctx["surfaces"][0]["surface_span_bytes"]
    binding = ci.text_binding(c["origin"], c["sense_id"], c["origin_span_bytes"], c["kind"],
                              c["target"], c["selector"], surface, c["uri"], c["rights"])
    rows = [("text", binding)] if stage == "text" else []
    if stage in ("both", "scan"):
        if stage == "both":
            rows.append(("text", binding))
        if c.get("scan") is not None:
            rows.append(("scan", {"text": binding, "scan": c["scan"]}))
    for st, bound in rows:
        key = ci.receipt_key(st, bound)
        ctx["evidence_snapshots"][ci.sha(st.encode())] = st.encode()
        ctx["receipts"][key] = {"binding_sha256": key, "evidence_sha": ci.sha(st.encode()),
                                "method": "synthetic-control", "verified_at": "2026-12-25T00:00:00Z",
                                "author": "fixture-author", "independent_reviewer": "fixture-reviewer"}


class CitationIdentity(unittest.TestCase):
    def result(self, c, ctx, status, reason=None, safe=False):
        r = ci.resolve(c, **ctx)
        self.assertEqual(r["verification"]["status"], status)
        if reason:
            self.assertEqual(r["verification"]["reason"], reason)
        if safe:
            self.assertIsNone(r["scan"])
            self.assertIsNone(r["selector"])
            if r["target"] is not None:
                self.assertIsNone(r["target"]["uri"])
        return r

    def test_full_text_scan_exact_and_stable(self):
        c, ctx = fixture()
        accepted(c, ctx)
        r = self.result(c, ctx, "verified_text_and_scan")
        self.assertEqual(r["target"]["uri"], c["uri"])
        self.assertEqual(r["scan"], c["scan"])
        self.assertEqual(r["selector"], c["selector"])
        self.assertEqual(r["verification"]["scan_receipt"]["evidence_sha"], ci.sha(b"scan"))
        self.assertEqual(r, ci.resolve(copy.deepcopy(c), **copy.deepcopy(ctx)))
        r["scan"]["xywh_px"][0] = 99
        self.assertEqual(c["scan"]["xywh_px"][0], 7)
        self.assertEqual(len(r["id"]), 64)

    def test_map_and_bib_only_hints_never_uri(self):
        for status in ("map", "bib", "orphan", "empty", "verified"):
            with self.subTest(status=status):
                r = ci.citation_edge_hint({"resolver_status": status, "work_id": "x",
                                           "scan_href": "https://fixture.invalid/guessed"})
                self.assertIsNone(r["uri"])
                self.assertEqual(r["status"], "proposed" if status in ("map","bib") else "unavailable")

    def test_no_receipt_is_proposed_and_scan_only_cannot_upgrade(self):
        c, ctx = fixture()
        first = self.result(c, ctx, "proposed", safe=True)
        accepted(c, ctx, "scan")
        self.result(c, ctx, "proposed", safe=True)
        accepted(c, ctx, "text")
        full = self.result(c, ctx, "verified_text_and_scan")
        self.assertEqual(first["id"], full["id"])

    def test_text_only_does_not_authorize_scan(self):
        c, ctx = fixture()
        accepted(c, ctx, "text")
        r = self.result(c, ctx, "verified_text", "independent_scan_receipt_missing")
        self.assertIsNone(r["scan"])
        self.assertEqual(r["target"]["uri"], c["uri"])

    def test_missing_and_duplicate_origin_records(self):
        for n in (0,2):
            with self.subTest(n=n):
                c, ctx = fixture()
                accepted(c, ctx)
                r = ctx["records"][0]
                ctx["records"] = [copy.deepcopy(r) for _ in range(n)]
                self.result(c, ctx, "ambiguous" if n else "unavailable", "origin_record_count", safe=True)

    def test_duplicate_L_across_files_same_edition_commit(self):
        c, ctx = fixture()
        accepted(c, ctx)
        r = copy.deepcopy(ctx["records"][0])
        r["origin"]["path"] = "another.txt"
        ctx["records"].append(r)
        self.result(c, ctx, "ambiguous", "origin_record_count", safe=True)

    def test_homograph_different_L_not_collapsed(self):
        c, ctx = fixture()
        r = self.result(c,ctx,"proposed",safe=True)
        other = copy.deepcopy(c)
        other["origin"] = ctx["records"][1]["origin"].copy()
        other["sense_id"] = "s3"
        other["origin_span_bytes"] = [ctx["records"][1]["raw_byte_span"][0], ctx["records"][1]["raw_byte_span"][0]+3]
        p = self.result(other,ctx,"proposed",safe=True)
        self.assertNotEqual(r["id"],p["id"])

    def test_wrong_origin_sense_or_page_or_span(self):
        for change in ("sense", "page", "span", "straddles", "bool"):
            with self.subTest(change=change):
                c, ctx = fixture()
                accepted(c, ctx)
                if change == "sense": c["sense_id"] = "s9"
                if change == "page": c["origin"]["pc_raw"] = "2b"
                if change == "span": c["origin_span_bytes"] = [0, len(ctx["snapshots"][("fixture/source","a"*40,"source.txt")])]
                if change == "straddles": c["origin_span_bytes"] = [19,20]
                if change == "bool": c["origin_span_bytes"] = [False,1]
                self.result(c,ctx,"unavailable",safe=True)

    def test_stale_origin_selected_revision_and_digest(self):
        for change in ("revision", "bytes", "absent"):
            with self.subTest(change=change):
                c,ctx=fixture()
                accepted(c,ctx)
                if change == "revision": ctx["selected_sources"][("fixture/source","source.txt")]["commit"]="c"*40
                if change == "bytes": ctx["snapshots"][("fixture/source","a"*40,"source.txt")] = b"wrong"
                if change == "absent": ctx["snapshots"].pop(("fixture/source","a"*40,"source.txt"))
                self.result(c,ctx,"unavailable" if change=="absent" else "stale", "origin_source",safe=True)

    def test_stale_or_missing_target_bytes(self):
        for change in ("revision", "bytes", "absent"):
            with self.subTest(change=change):
                c,ctx=fixture()
                accepted(c,ctx)
                if change == "revision": ctx["selected_sources"][("fixture/work","edition.txt")]["commit"]="c"*40
                if change == "bytes": ctx["snapshots"][("fixture/work","b"*40,"edition.txt")] = b"wrong"
                if change == "absent": ctx["snapshots"].pop(("fixture/work","b"*40,"edition.txt"))
                self.result(c,ctx,"unavailable" if change=="absent" else "stale", "target_source",safe=True)

    def test_missing_target_and_edition_or_locator_not_in_inventory(self):
        for change in ("absent","edition","locator","no_locator"):
            with self.subTest(change=change):
                c,ctx=fixture()
                accepted(c,ctx)
                if change=="absent": c["target"]=None
                if change=="edition": c["target"]["edition_id"]="other"
                if change=="locator": c["target"]["locator"]["page"]="8"
                if change=="no_locator": c["target"]["locator"]={k:None for k in ci.LOCATOR_KEYS}
                self.result(c,ctx,"unavailable",safe=True)

    def test_duplicate_target_surface(self):
        c,ctx=fixture(); accepted(c,ctx)
        ctx["surfaces"] *= 2
        self.result(c,ctx,"ambiguous","target_surface_count",safe=True)

    def test_unicode_codepoint_and_raw_byte_offsets_rigor(self):
        c,ctx=fixture()
        self.assertNotEqual(c["selector"]["offsets_codepoints"][0], c["selector"]["raw_byte_span"][0])
        self.result(c,ctx,"proposed",safe=True)
        for field,wrong,status in (("offsets_codepoints",[7,11],"stale"),
                                   ("offsets_codepoints",[False,1],"unavailable"),
                                   ("raw_byte_span",[True,False],"stale"),
                                   ("raw_byte_span",[0,4],"stale"),
                                   ("surface_sha256","0"*64,"stale"),
                                   ("normalization_version","NFC-v2","unavailable"),
                                   ("prefix","wrong","stale"),
                                   ("suffix","wrong","stale"),
                                   ("exact","agni\u0301","stale")):
            with self.subTest(field=field,wrong=wrong):
                altered=copy.deepcopy(c)
                altered["selector"][field] = wrong
                self.result(altered,ctx,status,safe=True)

    def test_repeated_quote_requires_unique_context_not_position_only(self):
        c,ctx=fixture()
        c["selector"]["prefix"]=c["selector"]["suffix"]=""
        accepted(c,ctx)
        self.result(c,ctx,"ambiguous","quote_not_unique",safe=True)

    def test_distinct_occurrence_distinct_id_even_same_target(self):
        c,ctx=fixture()
        first=self.result(c,ctx,"proposed",safe=True)
        c["selector"].update(prefix="other ",suffix=" end.")
        span=ctx["surfaces"][0]["surface_span_bytes"]
        text=ctx["snapshots"][("fixture/work","b"*40,"edition.txt")][span[0]:span[1]].decode()
        at=text.rindex("agni")
        c["selector"]["offsets_codepoints"]=[at,at+4]
        c["selector"]["raw_byte_span"]=[span[0]+len(text[:at].encode()),span[0]+len(text[:at+4].encode())]
        second=self.result(c,ctx,"proposed",safe=True)
        self.assertNotEqual(first["id"],second["id"])

    def test_uri_exactly_bound_never_synthesized(self):
        for bad in ("javascript:alert(1)", "http://fixture.invalid/", "https://u:p@fixture.invalid/",
                    "https://fixture.invalid/a\nb", "https://fixture.invalid:999/"):
            with self.subTest(bad=bad):
                c,ctx=fixture()
                c["uri"]=bad
                accepted(c,ctx)
                self.result(c,ctx,"unavailable","invalid_uri",safe=True)
        c,ctx=fixture(); accepted(c,ctx)
        c["uri"]="https://fixture.invalid/changed"
        self.result(c,ctx,"proposed",safe=True)
        c["uri"]=None
        accepted(c,ctx)
        self.assertIsNone(self.result(c,ctx,"verified_text_and_scan")["target"]["uri"])

    def test_receipt_tampering_and_no_self_review(self):
        for field,value in (("author","fixture-reviewer"),("evidence_sha","nope"),
                            ("binding_sha256","0"*64),("verified_at","today"),
                            ("verified_at","2026-12-25T00:00:00"),
                            ("verified_at","2026-12-25T03:00:00+03:00")):
            with self.subTest(field=field,value=value):
                c,ctx=fixture(); accepted(c,ctx,"text")
                list(ctx["receipts"].values())[0][field]=value
                self.result(c,ctx,"proposed",safe=True)

    def test_evidence_bytes_missing_or_wrong_and_bad_inventory(self):
        c,ctx=fixture(); accepted(c,ctx)
        ctx["evidence_snapshots"][ci.sha(b"text")]=b"wrong"
        self.result(c,ctx,"proposed",safe=True)
        c,ctx=fixture(); accepted(c,ctx)
        ctx["evidence_snapshots"].pop(ci.sha(b"scan"))
        self.assertIsNone(self.result(c,ctx,"verified_text")["scan"])
        c,ctx=fixture(); ctx["records"]=None
        self.result(c,ctx,"unavailable","invalid_authority_inventory",safe=True)

    def test_rights_neither_candidate_claim_nor_receipt_alone_authorizes(self):
        for rights in ("restricted","unknown",None,"licensed"):
            with self.subTest(rights=rights):
                c,ctx=fixture(); accepted(c,ctx)
                ctx["surfaces"][0]["rights"]=rights
                self.result(c,ctx,"unavailable","quote_publication_rights",safe=True)

    def test_dictionary_print_same_record_only(self):
        c,ctx=fixture("dictionary-print"); accepted(c,ctx)
        self.result(c,ctx,"verified_text_and_scan")
        c["target"]["L"]="2"
        self.result(c,ctx,"unavailable","invalid_or_missing_target",safe=True)

    def test_internal_crossref_exact_same_edition_target(self):
        c,ctx=fixture("internal-crossref"); accepted(c,ctx)
        r=self.result(c,ctx,"verified_text","scan_not_requested")
        self.assertEqual(r["target"]["L"],"2")
        self.assertIsNone(r["target"]["uri"])
        self.assertIsNone(r["scan"])
        for change in ("edition","L","source","sense","surface"):
            with self.subTest(change=change):
                c,ctx=fixture("internal-crossref")
                accepted(c,ctx)
                if change=="edition": c["target"]["edition_id"]="other"
                if change=="L": c["target"]["L"]="9"
                if change=="source": c["target"]["source"]["path"]="other.txt"
                if change=="sense": c["target"]["sense_id"]="notknown"
                if change=="surface": ctx["surfaces"][0]["surface_span_bytes"]=[0,5]
                self.result(c,ctx,"unavailable",safe=True)

    def test_crossref_duplicate_target_L_cannot_choose_homograph(self):
        c,ctx=fixture("internal-crossref"); accepted(c,ctx)
        ctx["records"].append(copy.deepcopy(ctx["records"][1]))
        self.result(c,ctx,"ambiguous","target_record_count",safe=True)

    def test_scan_unverified_geometry_and_image_digest_are_never_exported(self):
        for field,value,reason in (("xywh_px",[True,1,4,4],"invalid_scan"),
                                   ("xywh_px",[-1,0,4,4],"invalid_scan"),
                                   ("xywh_px",[0,0,0,4],"invalid_scan"),
                                   ("xywh_px",[99,0,2,4],"invalid_scan"),
                                   ("xywh_px",[7,13,11,10],"independent_scan_receipt_missing"),
                                   ("rotation",45,"invalid_scan"),("rotation",180,"scan_page_binding"),
                                   ("page_index",0,"scan_page_binding"),
                                   ("width",101,"scan_page_binding"),
                                   ("image_sha256","c"*64,"scan_page_binding"),
                                   ("manifest","https://fixture.invalid/other","scan_page_binding"),
                                   ("canvas","https://fixture.invalid/wrong","scan_page_binding")):
            with self.subTest(field=field,value=value):
                c,ctx=fixture(); accepted(c,ctx)
                c["scan"][field]=value
                r=self.result(c,ctx,"verified_text",reason)
                self.assertIsNone(r["scan"])
        for bad in (None,b"bad bytes"):
            c,ctx=fixture(); accepted(c,ctx)
            key=next(iter(ctx["image_snapshots"]))
            if bad is None: ctx["image_snapshots"].pop(key)
            else: ctx["image_snapshots"][key]=bad
            self.assertIsNone(self.result(c,ctx,"verified_text","scan_image_digest")["scan"])

    def test_duplicate_and_conflicting_canvas_metadata(self):
        for conflict in (False, True):
            c,ctx=fixture(); accepted(c,ctx)
            page=copy.deepcopy(ctx["scan_pages"][0])
            if conflict: page["width"] += 1
            ctx["scan_pages"].append(page)
            r=self.result(c,ctx,"verified_text","scan_page_ambiguous" if conflict else "scan_page_binding")
            self.assertIsNone(r["scan"])

    def test_malformed_unicode_and_candidate_fail_closed(self):
        c,ctx=fixture()
        for bad in (None,True,[],{"origin":{},"sense_id":"s","kind":"literary-attestation"}):
            self.result(bad,ctx,"unavailable",safe=True)
        c["selector"]["prefix"]="\ud800"
        self.result(c,ctx,"unavailable","invalid_selector",safe=True)

    def test_no_mutation(self):
        c,ctx=fixture(); accepted(c,ctx)
        a,b=copy.deepcopy(c),copy.deepcopy(ctx)
        ci.resolve(c,**ctx)
        self.assertEqual(c,a); self.assertEqual(ctx,b)


    def test_overlapping_origin_distinct_L_requires_unique_raw_owner(self):
        for case in ("contains", "partial", "adjacent", "different-source", "malformed"):
            with self.subTest(case=case):
                c,ctx=fixture(); accepted(c,ctx)
                other=copy.deepcopy(ctx["records"][1])
                if case=="contains":
                    other["raw_byte_span"]=[0,ctx["records"][0]["raw_byte_span"][1]]
                elif case=="partial":
                    other["raw_byte_span"]=[c["origin_span_bytes"][1]-1,other["raw_byte_span"][1]]
                elif case=="adjacent":
                    other["raw_byte_span"]=[c["origin_span_bytes"][1],other["raw_byte_span"][1]]
                elif case=="different-source":
                    other["origin"]["path"]="another.txt"
                    other["raw_byte_span"]=[0,ctx["records"][0]["raw_byte_span"][1]]
                else:
                    other["raw_byte_span"]=[True,99]
                ctx["records"][1]=other
                if case in ("contains","partial"):
                    self.result(c,ctx,"ambiguous","origin_record_overlap",safe=True)
                elif case=="malformed":
                    self.result(c,ctx,"unavailable","origin_record_inventory_invalid",safe=True)
                else:
                    self.result(c,ctx,"verified_text_and_scan")

    def test_overlapping_crossref_destination_distinct_L_refused(self):
        c,ctx=fixture("internal-crossref")
        accepted(c,ctx)
        self.result(c,ctx,"verified_text","scan_not_requested")
        ctx["records"][0]["raw_byte_span"][1]=ctx["records"][1]["raw_byte_span"][1]
        self.result(c,ctx,"ambiguous","target_record_overlap",safe=True)
        # Dictionary print target can be a wider surface than the originating
        # citation span. The exact same distinction must hold for print.
        c,ctx=fixture("dictionary-print"); accepted(c,ctx)
        ctx["records"][1]["raw_byte_span"][0]=ctx["records"][0]["raw_byte_span"][1]-1
        self.result(c,ctx,"ambiguous","target_record_overlap",safe=True)

    def test_canvas_metadata_conflict_across_targets_preserves_verified_text(self):
        for change in ("identical","width","image","same-slot-other-canvas",
                       "same-canvas-other-manifest","page-index","unrelated","bool"):
            with self.subTest(change=change):
                c,ctx=fixture(); accepted(c,ctx)
                page=copy.deepcopy(ctx["scan_pages"][0])
                page["target"]["locator"]["line"]="4"
                if change=="width": page["width"]+=1
                if change=="image": page["image_sha256"]="c"*64
                if change=="same-slot-other-canvas": page["canvas"]="https://fixture.invalid/other-canvas"
                if change=="same-canvas-other-manifest": page["manifest"]="https://fixture.invalid/other-manifest"
                if change=="page-index": page["page_index"]+=1
                if change=="unrelated":
                    page["canvas"]="https://fixture.invalid/unrelated"
                    page["page_index"]+=1
                    page["width"]+=1
                if change=="bool": page["rotation"]=True
                ctx["scan_pages"].append(page)
                if change in ("identical","unrelated"):
                    self.result(c,ctx,"verified_text_and_scan")
                else:
                    r=self.result(c,ctx,"verified_text","scan_page_ambiguous")
                    self.assertIsNone(r["scan"])
                    self.assertEqual(r["selector"],c["selector"])
                    self.assertEqual(r["target"]["uri"],c["uri"])


    def test_same_raw_L_different_qualified_owner_is_not_unique(self):
        for key,value in (("edition_id","edition-B"),("dict","other-dict")):
            with self.subTest(key=key,stage="origin"):
                c,ctx=fixture(); accepted(c,ctx)
                other=copy.deepcopy(ctx["records"][0])
                other["origin"][key]=value
                ctx["records"].append(other)
                self.result(c,ctx,"ambiguous","origin_record_overlap",safe=True)
            with self.subTest(key=key,stage="adjacent"):
                c,ctx=fixture(); accepted(c,ctx)
                other=copy.deepcopy(ctx["records"][0])
                other["origin"][key]=value
                other["raw_byte_span"]=[c["origin_span_bytes"][1],
                                        ctx["records"][0]["raw_byte_span"][1]]
                ctx["records"].append(other)
                self.result(c,ctx,"verified_text_and_scan")
            with self.subTest(key=key,stage="target"):
                c,ctx=fixture("internal-crossref"); accepted(c,ctx)
                other=copy.deepcopy(ctx["records"][1])
                other["origin"][key]=value
                ctx["records"].append(other)
                self.result(c,ctx,"ambiguous","target_record_overlap",safe=True)

    def test_malformed_https_authority_refused_for_text_and_scan(self):
        for bad in ("https://%zz/", "https://fixture.invalid%2fother/",
                    "https://fixture.invalid|other/", "https://fixture.invalid\u00a0/",
                    "https://fixture.invalid<other/", "https://fixture.invalid^other/"):
            with self.subTest(uri=bad):
                c,ctx=fixture(); c["uri"]=bad; accepted(c,ctx)
                self.result(c,ctx,"unavailable","invalid_uri",safe=True)
            for field in ("manifest","canvas"):
                with self.subTest(scan_field=field,uri=bad):
                    c,ctx=fixture()
                    scan=c["scan"]
                    key=tuple(scan[k] for k in ("manifest","canvas","image_sha256"))
                    img=ctx["image_snapshots"].pop(key)
                    scan[field]=bad
                    ctx["scan_pages"][0][field]=bad
                    ctx["image_snapshots"][tuple(scan[k] for k in ("manifest","canvas","image_sha256"))]=img
                    accepted(c,ctx)
                    r=self.result(c,ctx,"verified_text","invalid_scan")
                    self.assertIsNone(r["scan"])
                    self.assertEqual(r["selector"],c["selector"])
                    self.assertEqual(r["target"]["locator"],c["target"]["locator"])
                    self.assertEqual(r["target"]["uri"],c["uri"])

    def test_scan_authority_alias_conflicting_metadata_is_not_unique(self):
        for change in ("canvas-percent","both-percent","case","default-port"):
            with self.subTest(change=change):
                c,ctx=fixture(); accepted(c,ctx)
                page=copy.deepcopy(ctx["scan_pages"][0])
                page["target"]["locator"]["line"]="4"
                page["width"]+=1
                if change=="canvas-percent":
                    page["canvas"]=page["canvas"].replace("fixture.invalid","%66ixture.invalid")
                    page["page_index"]+=1
                else:
                    host={"both-percent":"%66ixture.invalid","case":"FIXTURE.INVALID",
                          "default-port":"fixture.invalid:443"}[change]
                    for field in ("manifest","canvas"):
                        page[field]=page[field].replace("fixture.invalid",host)
                ctx["scan_pages"].append(page)
                r=self.result(c,ctx,"verified_text","scan_page_ambiguous")
                self.assertIsNone(r["scan"])
                self.assertEqual(r["selector"],c["selector"])
                self.assertEqual(r["target"]["locator"],c["target"]["locator"])
                self.assertEqual(r["target"]["uri"],c["uri"])

    def test_https_authority_policy_preserves_exact_safe_uri(self):
        for uri in ("https://fixture.invalid/edition#p7","HTTPS://fixture.invalid/path",
                    "https://fixture.invalid:443/a%20b?q=x#z",
                    "https://fixture.invalid/path?literal=%3Cscript%3E",
                    "https://fixture.invalid/é"):
            with self.subTest(uri=uri):
                c,ctx=fixture()
                c["uri"]=uri
                accepted(c,ctx,"text")
                r=self.result(c,ctx,"verified_text","independent_scan_receipt_missing")
                self.assertEqual(r["target"]["uri"],uri)
                self.assertEqual(r["selector"],c["selector"])
                self.assertIsNone(r["scan"])
                c["uri"]="https://fixture.invalid/changed"
                self.result(c,ctx,"proposed","independent_text_receipt_missing",safe=True)
        for uri in ("https://@fixture.invalid/","https://%66ixture.invalid/",
                    "https://fixture.invalid:0443/","https://0x7f000001/",
                    "https://127.0.0.1/","https://fixture.invalid./"):
            with self.subTest(uri=uri):
                c,ctx=fixture()
                c["uri"]=uri
                accepted(c,ctx)
                self.result(c,ctx,"unavailable","invalid_uri",safe=True)

    def test_valid_authority_alias_identical_metadata_other_target_only(self):
        for host in ("FIXTURE.INVALID","fixture.invalid:443"):
            with self.subTest(host=host):
                c,ctx=fixture(); accepted(c,ctx)
                page=copy.deepcopy(ctx["scan_pages"][0])
                page["target"]["locator"]["line"]="4"
                for field in ("manifest","canvas"):
                    page[field]=page[field].replace("fixture.invalid",host)
                ctx["scan_pages"].append(page)
                self.result(c,ctx,"verified_text_and_scan")
                page["target"]=copy.deepcopy(c["target"])
                r=self.result(c,ctx,"verified_text","scan_page_ambiguous")
                self.assertIsNone(r["scan"])

    def test_unusable_slot_in_same_manifest_withholds_only_scan(self):
        for index in ("6", "06", None, True, -1, 6.5, "missing"):
            with self.subTest(index=index):
                c, ctx = fixture()
                accepted(c, ctx)
                other = copy.deepcopy(ctx["scan_pages"][0])
                other["target"]["locator"]["line"] = "4"
                other["manifest"] = "https://FIXTURE.INVALID:443/manifest"
                other["canvas"] = "https://fixture.invalid/other-canvas"
                if index == "missing":
                    del other["page_index"]
                else:
                    other["page_index"] = index
                ctx["scan_pages"].append(other)
                r = self.result(c, ctx, "verified_text", "scan_page_ambiguous")
                self.assertEqual(r["selector"], c["selector"])
                self.assertEqual(r["target"]["uri"], c["uri"])
                self.assertIsNone(r["scan"])
                self.assertIsNone(r["verification"]["scan_receipt"])

    def test_disjoint_manifest_and_canvas_do_not_require_shared_slot(self):
        c, ctx = fixture()
        accepted(c, ctx)
        other = copy.deepcopy(ctx["scan_pages"][0])
        other["manifest"] += "/other"
        other["canvas"] += "/other"
        del other["page_index"]
        ctx["scan_pages"].append(other)
        self.result(c, ctx, "verified_text_and_scan")

    def test_malformed_scan_roster_rows_preserve_only_verified_text(self):
        for row in (None, [], "not a page", 7):
            with self.subTest(row=row):
                c,ctx=fixture(); accepted(c,ctx)
                self.result(c,ctx,"verified_text_and_scan")
                ctx["scan_pages"].append(row)
                r=self.result(c,ctx,"verified_text","scan_page_ambiguous")
                self.assertEqual(r["selector"],c["selector"])
                self.assertEqual(r["target"]["locator"],c["target"]["locator"])
                self.assertEqual(r["target"]["uri"],c["uri"])
                self.assertIsNone(r["scan"])
                self.assertIsNone(r["verification"]["scan_receipt"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
