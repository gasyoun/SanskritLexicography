"""Synthetic locator integrity checks for the H4533 SCH XML export."""

import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


SCRIPT = Path(__file__).with_name("h4533_build_sch_cases.py")
SOURCE = "fixture-sch.xml"
EXPORT = "sanskrityatina_sch_cases.tsv"
RECEIPT = "sanskrityatina_sch_cases_provenance.json"


def row(l_id, pc):
    locator = "" if pc is None else f"<pc>{pc}</pc>"
    return (
        "<H1><h><key1>ka</key1><key2>ka</key2></h><body>fixture</body>"
        f"<tail><L>{l_id}</L>{locator}</tail></H1>"
    )


def invoke(root, *rows):
    raw = root / "raw"
    raw.mkdir()
    (raw / SOURCE).write_bytes(("\ufeff" + "\r\n".join(rows)).encode("utf-16-le"))
    scope = {"__name__": "_sch_test_subject", "__file__": str(SCRIPT)}
    exec(compile(SCRIPT.read_bytes(), str(SCRIPT), "exec"), scope)
    transliterator = SimpleNamespace(
        from_slp1=lambda key: key,
        slp1_form_key=lambda key: key,
    )
    scope.update(
        HERE=root,
        CASE_FILES={SOURCE: ("fixture", len(rows))},
        _import_sanskrit_util=lambda: transliterator,
    )
    with mock.patch.object(sys, "argv", [str(SCRIPT), "--raw-dir", str(raw)]):
        with contextlib.redirect_stdout(io.StringIO()):
            return scope["main"]()


class SchLocatorTest(unittest.TestCase):
    def test_same_headword_keeps_each_records_own_locator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(invoke(root, row(11, "73-1"), row(22, "74-3")), 0)
            with (root / EXPORT).open(encoding="utf-8", newline="") as fh:
                actual = [
                    (r["key1_slp1"], r["L"], r["pc"])
                    for r in csv.DictReader(fh, delimiter="\t")
                ]
            self.assertEqual(actual, [("ka", "11", "73-1"), ("ka", "22", "74-3")])

    def test_missing_pc_stops_export_without_taking_adjacent_locator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(SystemExit, "1 line.*format drift"):
                invoke(root, row(11, None), row(22, "74-3"))
            self.assertFalse((root / EXPORT).exists())
            self.assertFalse((root / RECEIPT).exists())


if __name__ == "__main__":
    unittest.main()
