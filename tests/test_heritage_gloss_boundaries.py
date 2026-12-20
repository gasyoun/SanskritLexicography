"""Exercise the Heritage gloss CLI without downloading the mirror."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "HeadwordLists" / "heritage_dico_gloss_extract.py"


class GlossBoundaryTest(unittest.TestCase):
    def test_inline_anchors_do_not_split_homonym_glosses(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            shutil.copyfile(SCRIPT, home / SCRIPT.name)
            mirror = home / "heritage_mirror" / "DICO"
            mirror.mkdir(parents=True)
            prose = "description de contrôle " * 12
            (mirror / "1.html").write_text(
                '<p></p><span class="deva" lang="sa">वन</span>'
                f'<a class="navy" name="vana#1">vana</a> {prose}un <em>mot</em>'
                '<a class="navy" name="aside1">ici</a> et <span class="latin12">suite</span>'
                '<a class="navy" name="aside2">là</a>, fin.'
                '<p></p><span class="deva" lang="sa">वन</span>'
                '<a class="navy" name="vana#2">vana</a> autre sens.'
                '<p></p><a class="navy" name="third">third</a> fin de page.',
                encoding="utf-8",
            )
            (home / "mw_heritage_crosswalk.tsv").write_text(
                "mw_key1\theritage_entry_anchor\n"
                "vana-1\tDICO/1.html#vana#1\n"
                "vana-2\tDICO/1.html#vana#2\n",
                encoding="utf-8",
            )
            subprocess.run([sys.executable, str(home / SCRIPT.name)], check=True)
            with (home / "heritage_dico_gloss.tsv").open(encoding="utf-8") as output:
                rows = list(csv.DictReader(output, delimiter="\t"))
            self.assertEqual(
                [(row["mw_key1"], row["heritage_entry_anchor"], row["gloss_fr"]) for row in rows],
                [
                    ("vana-1", "DICO/1.html#vana#1", prose + "un mot ici et suite là , fin."),
                    ("vana-2", "DICO/1.html#vana#2", "autre sens."),
                ],
            )


if __name__ == "__main__":
    unittest.main()
