"""Check the static scrolly validator on invented HTML, never on dictionary pages."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


VALIDATOR = Path(__file__).with_name("test_scrolly.py")
STEMS = ("pwg-entry-anatomy", "mw-entry-anatomy")
PROLOGUE = "<!doctype html>\n<html><head>\n"
BASE = PROLOGUE + "<style></style></head><body></body></html>"
SHELL = (
    PROLOGUE.rstrip("\n")
    + '\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
    + """<style>
@media print {}
@page { size: A4; }
@media (prefers-reduced-motion: reduce) {}
</style></head><body>
<!-- window.__TOUR and IntersectionObserver fixture markers -->
<aside class="beat-rail"></aside>
<section id="beat4">NEUTRAL-DIGITAL-RECORD</section>
<section id="beat5">NEUTRAL-SIBLING-RECORD</section>
<div id="fixture-form">Synthetic form</div><div id="fixture-gloss">Synthetic gloss</div>
"""
)
TOUR = {
    "beats": [
        {
            "n": n, "title": f"Fixture beat {n}", "text": f"Neutral beat {n}",
            "match": {2: ["#fixture-form"], 3: ["#fixture-gloss"]}.get(n, []),
        }
        for n in range(1, 6)
    ],
    "digital": {"record": "NEUTRAL-DIGITAL-RECORD"},
    "sibling": {"columns": [{"records": ["NEUTRAL-SIBLING-RECORD"]}]},
}


class ScrollyAcceptanceTest(unittest.TestCase):
    def validate(self, *targets):
        with tempfile.TemporaryDirectory(prefix="scrolly-acceptance-fixture-") as tmp:
            root = Path(tmp)
            script = root / VALIDATOR.name
            shutil.copyfile(VALIDATOR, script)
            (root / "scrolly_tours.json").write_text(
                json.dumps({"tours": dict.fromkeys(STEMS, TOUR)}), encoding="utf-8"
            )
            labels = "".join(
                f'<div class="callout" data-target="{target}" data-nth="0"></div>\n'
                for target in targets
            )
            for stem in STEMS:
                (root / f"{stem}.html").write_text(BASE, encoding="utf-8")
                (root / f"{stem}-scrolly.html").write_text(
                    SHELL + labels + "</body></html>\n", encoding="utf-8"
                )
            return subprocess.run(
                [sys.executable, "-B", str(script)], cwd=root, capture_output=True,
                text=True, check=False, timeout=15,
            )

    def test_missing_both_annotation_beats_fails(self):
        result = self.validate()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("expected callouts in both beats 2 and 3 (beat2=0, beat3=0)"), 2)

    def test_missing_beat_three_fails(self):
        result = self.validate("#fixture-form")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("expected callouts in both beats 2 and 3 (beat2=1, beat3=0)"), 2)

    def test_one_valid_callout_in_each_beat_passes(self):
        result = self.validate("#fixture-form", "#fixture-gloss")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        counts, _ = json.JSONDecoder().raw_decode(result.stdout)
        self.assertEqual(
            counts,
            dict.fromkeys(STEMS, {"callouts": 2, "unresolved": 0, "beat2": 1, "beat3": 1}),
        )

    def test_unresolved_target_still_fails_with_both_beats_present(self):
        result = self.validate("#fixture-form-absent", "#fixture-gloss")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("target unresolved", result.stdout)
        self.assertNotIn("expected callouts in both beats 2 and 3", result.stdout)


if __name__ == "__main__":
    unittest.main()
