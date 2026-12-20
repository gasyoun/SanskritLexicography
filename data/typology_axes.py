"""Keep WS2.4 intact. Export tentative structures or compare blind human readings."""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAME = HERE / "definition_typology_pool_300x7_manifest.tsv"
SAMPLE = HERE / "definition_typology_gold.tsv"
STRUCTURE = {"synonym": "list", "equivalent": "unit",
             "encyclopedic": "extended", "residual": "residual"}
FORMS = set(STRUCTURE.values()) | {"mixed", "uncertain"}
RELATIONS = {"translation", "synonymy", "description", "cross_reference",
             "multiple_senses", "mixed", "uncertain", "inapplicable"}
KEY = ("dict", "l_id", "k1")
FIELDS = KEY + ("reviewer", "form", "relation", "evidence")


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if None in row or None in row.values():
                raise ValueError(f"malformed row in {path}")
            yield row


def frame():
    records = {}
    for r in table(FRAME):
        key = tuple(r[k] for k in KEY)
        if key[:2] in records or not all(key) or r["predicted"] not in STRUCTURE:
            raise ValueError(f"invalid frame record {key}")
        records[key[:2]] = key
    counts = Counter(d for d, _ in records)
    if counts != Counter(dict.fromkeys("ap90 ben mw pw pwg skd vcp".split(), 300)):
        raise ValueError("expected seven dictionaries of 300 records")
    return sorted(records.values())


def emit(mode):
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n",
                        quoting=csv.QUOTE_NONE, quotechar=None)
    if mode == "blind":
        writer.writerow(FIELDS)
        for key in frame():
            writer.writerow((*key, "", "", "", ""))
    else:
        writer.writerow(KEY + ("legacy_gold", "form_hint", "relation", "status"))
        for r in table(SAMPLE):
            label = r["gold"]
            writer.writerow([r[k] for k in KEY] + [label, STRUCTURE[label],
                                                  "unassessed", "legacy_projection"])


def decisions(path, expected):
    result = {}
    reviewers = set()
    for row in table(path):
        if tuple(row) != FIELDS:
            raise ValueError("wrong decision columns")
        key = tuple(row[k] for k in KEY)
        reviewer = row["reviewer"].strip().casefold()
        if key in result or key not in expected or not reviewer:
            raise ValueError(f"invalid key or reviewer {key}")
        if row["form"] not in FORMS or row["relation"] not in RELATIONS:
            raise ValueError(f"invalid or incomplete axes {key}")
        if not row["evidence"].strip():
            raise ValueError(f"missing evidence {key}")
        reviewers.add(reviewer)
        result[key] = (row["form"], row["relation"])
    if len(reviewers) != 1 or result.keys() != expected:
        raise ValueError("need one reviewer and complete coverage per sheet")
    return reviewers.pop(), result


def compare(left, right, expected):
    a, x = decisions(left, expected)
    b, y = decisions(right, expected)
    if a == b:
        raise ValueError("distinct reviewer identifiers required")
    n = len(expected)
    report = {"n": n, "adjudicate": [k for k in sorted(expected) if x[k] != y[k]]}
    for i, axis in enumerate(("form", "relation")):
        u, v = [Counter(row[i] for row in batch.values()) for batch in (x, y)]
        chance = sum(u[c] * v[c] for c in u)
        matches = sum(x[k][i] == y[k][i] for k in expected)
        report[axis] = {"matches": matches, "agreement": matches / n,
                        "kappa": None if chance == n*n else
                        (matches*n - chance) / (n*n - chance)}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--blind", action="store_true")
    group.add_argument("--project", action="store_true")
    group.add_argument("--compare", nargs=2, type=Path, metavar=("A", "B"))
    args = parser.parse_args()
    if args.compare:
        print(json.dumps(compare(*args.compare, set(frame())), ensure_ascii=False, indent=2))
    else:
        emit("blind" if args.blind else "project")
