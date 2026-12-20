"""Exercise the actual metrics command with only artificial inputs."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]


class SemdomMetricsCliTest(unittest.TestCase):
    def metrics(self, gold, candidates, domains=("1.1", "2.1", "3.1")):
        fixtures = {
            "semdom_ak_gold.tsv": "eid\tcode\n" + gold,
            "semdom_ak_candidates.tsv": "eid\tvarga\tcandidates\n" + candidates,
            "semdom.json": json.dumps({"items": [{"key": code} for code in domains]}),
            "semdom_varga_crosswalk.csv": "ak_varga_id,semdom_code\nX,1.1\n",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = shutil.copy(REPO / "data" / "semdom_ak_metrics.py", root)
            for name, value in fixtures.items():
                (root / name).write_text(value, encoding="utf-8")
            run = subprocess.run(
                [sys.executable, script, "metrics"],
                cwd=root, capture_output=True, text=True, encoding="utf-8", check=True,
            )
            self.assertEqual(run.stderr, "")
            return run.stdout

    def test_precision_and_coverage_have_different_denominators(self):
        out = self.metrics(
            "1\t1.1\n2\t2.1\n3\t3.1\n4\t1.1\n5\tNONE\n",
            "1\tX\t1.1:2\n2\tX\t2.1:1\n3\tX\t2.1:6;3.1:2\n4\tX\t\n"
            "5\tX\t1.1:9\n6\tX\t2.1:3\n",
        )
        self.assertIn("bridge top-1 exact among answered: 2/3 = 66.7%", out)
        self.assertIn("bridge coverage (judged): 3/4 = 75.0%", out)
        self.assertIn("bridge top-1 exact:  2/4 = 50.0%", out)
        self.assertIn("bridge top-6 exact:  3/4 = 75.0%", out)
        self.assertIn("bridge top-1 coarse: 2/4 = 50.0%", out)
        self.assertIn("bridge top-6 coarse: 3/4 = 75.0%", out)
        self.assertIn("AK->semdom: 5/6 synsets with >=1 candidate (83.3%)", out)

    def test_all_abstain(self):
        out = self.metrics("1\t1.1\n", "1\tX\t\n")
        self.assertIn("bridge top-1 exact among answered: 0/0 = no data", out)
        self.assertIn("bridge coverage (judged): 0/1 = 0.0%", out)
        self.assertIn("bridge top-1 exact:  0/1 = 0.0%", out)
        self.assertIn("AK->semdom: 0/1 synsets with >=1 candidate (0.0%)", out)

    def test_empty_inputs(self):
        out = self.metrics("", "", domains=())
        self.assertIn("bridge top-1 exact among answered: 0/0 = no data", out)
        self.assertIn("bridge coverage (judged): 0/0 = no data", out)
        self.assertIn("bridge top-1 exact:  0/0 = no data", out)
        self.assertIn("AK->semdom: 0/0 synsets with >=1 candidate (no data)", out)
        self.assertIn("semdom<-AK: 0/0 domains receive >=1 AK candidate (no data)", out)
        self.assertIn("subtree set): 0/0 = no data", out)
        self.assertNotIn("100%", out)


if __name__ == "__main__":
    unittest.main()
