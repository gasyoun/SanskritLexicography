"""Synthetic-only snapshot tests for the reverse coding legend builder."""

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


SCRIPT = Path(__file__).with_name("h4475_build_reverse_index.py")
CLASSES = "sanskrityatina_reverse_index_coding_classes.tsv"
EXAMPLES = "sanskrityatina_reverse_index_examples.tsv"
RECEIPT = "provenance.json"
BEFORE = (
    b"4 headwords coded as 0: SYNTH_TOTAL\r\n"
    b"2 headwords coded as X: SYNTH_CLASS\r"
    b"\x60\x60\x60text\r\nFAKE1:ZZ,YY\n\x60\x60\x60\r"
)
AFTER = b"17 headwords coded as 0: SYNTH_CHANGED\n"


def invoke(raw, output):
    env = {"__name__": "_h4475_snapshot_subject", "__file__": str(SCRIPT)}
    exec(compile(SCRIPT.read_bytes(), str(SCRIPT), "exec"), env)
    fake = SimpleNamespace(
        __version__="fixture",
        from_slp1=lambda _: "fixture-iast",
        slp1_form_key=lambda _: "fixture-form",
        slp1_norm=lambda _: "fixture-cdsl",
        norm=lambda _: "fixture-exact",
    )
    env.update(HERE=output, _import_sanskrit_util=lambda: fake)
    with mock.patch.object(sys, "argv", [str(SCRIPT), "--raw", str(raw)]):
        with contextlib.redirect_stdout(io.StringIO()):
            return env["main"]()


class SnapshotReceiptTest(unittest.TestCase):
    def test_rows_and_receipt_match_the_same_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            raw = output / "legend.txt"
            raw.write_bytes(BEFORE)
            reads = []

            def replace_after_first_read(reader, kind):
                def wrapped(path, *args, **kwargs):
                    value = reader(path, *args, **kwargs)
                    if path == raw:
                        reads.append(kind)
                        if len(reads) == 1:
                            raw.write_bytes(AFTER)
                    return value

                return wrapped

            read_bytes = replace_after_first_read(Path.read_bytes, "bytes")
            read_text = replace_after_first_read(Path.read_text, "text")
            with mock.patch.object(Path, "read_bytes", read_bytes):
                with mock.patch.object(Path, "read_text", read_text):
                    self.assertEqual(invoke(raw, output), 0)

            self.assertEqual(raw.read_bytes(), AFTER)
            self.assertEqual(
                (output / CLASSES).read_bytes(),
                b"class_code\theadwords\tdescription\tis_stock_total\n"
                b"0\t4\tSYNTH_TOTAL\t1\nX\t2\tSYNTH_CLASS\t0\n",
            )
            self.assertEqual(
                (output / EXAMPLES).read_bytes(),
                b"headword_slp1\theadword_iast\tform_key\tcdsl_key\texact_key\t"
                b"sources\trev_class\tsource_page_ref\n"
                b"FAKE1\tfixture-iast\tfixture-form\tfixture-cdsl\tfixture-exact\tZZ,YY\t0\t\n",
            )
            receipt = json.loads((output / RECEIPT).read_text(encoding="utf-8"))
            self.assertEqual(
                (reads, receipt["source_size_bytes"], receipt["source_sha256"]),
                (["bytes"], len(BEFORE), hashlib.sha256(BEFORE).hexdigest()),
            )

    def test_non_ascii_still_fails_before_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            raw = output / "legend.txt"
            raw.write_bytes(BEFORE + b"\xff")
            with self.assertRaises(UnicodeDecodeError):
                invoke(raw, output)
            self.assertFalse(any((output / name).exists() for name in (CLASSES, EXAMPLES, RECEIPT)))


if __name__ == "__main__":
    unittest.main()
