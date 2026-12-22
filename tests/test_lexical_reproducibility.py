"""Include the standalone lexical audit in the repository's offline pytest job."""
import subprocess
import sys
import unittest
from pathlib import Path


class LexicalAudit(unittest.TestCase):
    def test_offline_audit(self):
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "data",
             "-p", "test_typology*.py", "-v"],
            cwd=Path(__file__).resolve().parents[1], check=True, timeout=120,
        )


if __name__ == "__main__":
    unittest.main()
