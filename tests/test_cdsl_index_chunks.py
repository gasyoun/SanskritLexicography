"""Deterministic coverage for the sequential CDSL reader."""
import importlib.util
from pathlib import Path
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "HeadwordLists" / "cdsl_index.py"
SPEC = importlib.util.spec_from_file_location("cdsl_index_under_test", SOURCE)
index = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(index)


class ChunksTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        source = Path(work.name) / "fixture.txt"
        sidecar = Path(work.name) / "fixture.idx"
        source.write_bytes(
            "<L>30<pc>1,1<k1>agni<k2>agni\nशब्द\n<LEND>\n".encode("utf-8")
            + b"<L>2<pc>1,2<k1>go<k2>go\nbody \xff\nmore\n<LEND>\n"
            + b"<L>11<pc>1,3<k1>agni<k2>agni\n\n<LEND>\n"
        )
        index.build(str(source), str(sidecar))
        self.reader = index.CdslIndex(str(sidecar))
        self.addCleanup(self.reader.close)

    def test_chunks_match_raw_record_order_and_text(self):
        expected = [
            "30<pc>1,1<k1>agni<k2>agni\nशब्द",
            "2<pc>1,2<k1>go<k2>go\nbody \ufffd\nmore",
            "11<pc>1,3<k1>agni<k2>agni\n",
        ]
        self.assertEqual(list(self.reader.chunks()), expected)
        self.assertEqual(self.reader.ids_for_key("agni"), ["30", "11"])
        self.assertEqual(self.reader.record_text("2"), "<L>" + expected[1])
        self.assertIsNone(self.reader.record_text("missing"))

    def test_chunks_uses_one_sql_select(self):
        statements = []
        self.reader.con.set_trace_callback(statements.append)
        try:
            self.assertEqual(len(list(self.reader.chunks())), 3)
        finally:
            self.reader.con.set_trace_callback(None)
        selects = [s for s in statements if s.lstrip().upper().startswith("SELECT")]
        self.assertEqual(len(selects), 1)


if __name__ == "__main__":
    unittest.main()
