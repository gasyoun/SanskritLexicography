"""Recompute the pinned input inventory from raw bytes, without network access."""
import argparse
import codecs
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "data/lexical_inventory.tsv"


def inventory():
    yield "path\tbytes\tsha256\tbom\trows\tblank\tdistinct_nonblank\tsample_line_2"
    archive = ROOT / "HeadwordLists/then-2014"
    files = sorted(archive.glob("*-unique-key[12]-*.txt"))
    if len(files) != 26:
        raise ValueError("review changes to the 26-list archive before rebasing")
    files.append(archive / "PWG-fehlerhaft-1661.txt")
    for stem in ("gold", "per_dict", "pool_300x7_manifest"):
        files.append(ROOT / f"data/definition_typology_{stem}.tsv")
    for path in files:
        data = path.read_bytes()
        lines = data.decode("utf-8-sig").splitlines()
        if path.suffix == ".tsv":
            lines = lines[1:]
        is_list = "-unique-" in path.name
        if is_list and len(lines) != int(path.stem.split("-")[-1]):
            raise ValueError(f"{path.name}: filename row count mismatch")
        nonblank = [line for line in lines if line.strip()]
        row = (path.relative_to(ROOT).as_posix(), len(data), hashlib.sha256(data).hexdigest(),
               int(data.startswith(codecs.BOM_UTF8)), len(lines), len(lines) - len(nonblank),
               len(set(nonblank)), lines[1] if is_list else "NA")
        yield "\t".join(map(str, row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace derived inventory only")
    args = parser.parse_args()
    result = ("\n".join(inventory()) + "\n").encode()
    if args.write:
        TARGET.write_bytes(result)
    elif TARGET.read_bytes() != result:
        raise SystemExit("input inventory drift; inspect source changes and line endings")
    print("Verified 30 inputs")


if __name__ == "__main__":
    main()
