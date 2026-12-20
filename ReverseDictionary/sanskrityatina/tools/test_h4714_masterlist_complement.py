"""Synthetic set-difference contract for the H4714 SCH/master join."""
import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


SCRIPT = Path(__file__).with_name("h4714_masterlist_complement.py")


def invoke(root, source_b):
    scope = {"__name__": "_h4714_fixture", "__file__": str(SCRIPT)}
    exec(compile(SCRIPT.read_bytes(), str(SCRIPT), "exec"), scope)
    master = root / "master.tsv"
    master.write_text(f"fixture\ta\n{source_b}\tb\n", encoding="utf-8")
    sch = root / "sanskrityatina_sch_cases.tsv"
    rows = [f"{key}\t{key}\t{key}\t{key}\tfixture\t{i}\t1-1\tfixture.xml\n"
            for i, key in enumerate("bcd", 1)]
    sch.write_text("\t".join(scope["SCH_COLS"]) + "\n" + "".join(rows), encoding="utf-8")
    legend = root / "sanskrityatina_reverse_index_coding_classes.tsv"
    legend.write_text("code\tcount\tlabel\n0\t3\tfixture\n", encoding="utf-8")
    names = ("JOIN_TSV", "COMPLEMENT_TSV", "SAMPLE_TSV", "PROVENANCE")
    outputs = {k: root / scope[k].name for k in names}
    scope.update(outputs, HERE=root, SANSKRIT_UTIL_CANDIDATES=[root])
    # The test keys are already simple SLP1; no live clone is needed to
    # exercise the loader, the set difference, and the exported flags.
    util = SimpleNamespace(
        SLP1_ALPHABET="abcd",
        to_slp1=lambda key: key,
        slp1_form_key=lambda key: key,
    )
    with (
        mock.patch.dict(sys.modules, {"sanskrit_util": util}),
        mock.patch.object(sys, "path", sys.path[:]),
        mock.patch.object(sys, "argv", [str(SCRIPT), "--master", str(master)]),
        contextlib.redirect_stdout(io.StringIO()),
    ):
        result = scope["main"]()
    return result, outputs["JOIN_TSV"].read_bytes(), outputs["COMPLEMENT_TSV"].read_bytes()


def rows(raw_tsv):
    return [(r["form_key"], r["in_master"])
            for r in csv.DictReader(io.StringIO(raw_tsv.decode("utf-8")), delimiter="\t")]


class MasterlistComplementTest(unittest.TestCase):
    def test_complement_keeps_master_keys_with_empty_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            status, join, complement = invoke(root, "fixture")
            self.assertEqual(status, 0)
            self.assertEqual(rows(join), [("b", "1"), ("c", "0"), ("d", "0")])
            self.assertEqual(rows(complement), [("c", "0"), ("d", "0")])
            self.assertEqual(invoke(root, ""), (0, join, complement))


if __name__ == "__main__":
    unittest.main()
