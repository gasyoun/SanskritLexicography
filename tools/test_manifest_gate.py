#!/usr/bin/env python3
"""test_manifest_gate.py — fail CI when a test module is not registered (H8766).

One file, stdlib only, travels into every repository. It answers one question:
does the set of test modules on disk equal the reviewed set in
`.test-manifest.json`? A test that exists but is unregistered is silent rot —
CI stays green while the suite nobody wired never runs.

Contract (exit codes a workflow can branch on):
  0  disk and manifest agree
  1  violation: unregistered module, vanished row, or a stale `no-tests` verdict
  2  cannot judge: manifest missing / unreadable / malformed (fail-closed)

Schema of `.test-manifest.json` (path-keyed, version 1):

    {"version": 1, "generated_utc": "...", "verdict": "tests",
     "tests": {"tests/test_a.py": "unreviewed"}}

A repository with zero test modules records the explicit verdict instead of an
empty file — silence is never a verdict:

    {"version": 1, "generated_utc": "...", "verdict": "no-tests",
     "why": "docs-only repository; no executable surface (01-12-2026)"}

Usage:
    python3 tools/test_manifest_gate.py --check
    python3 tools/test_manifest_gate.py --bootstrap
    python3 tools/test_manifest_gate.py --json
    python3 tools/test_manifest_gate.py --selftest
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

MANIFEST_NAME = ".test-manifest.json"
MANIFEST_VERSION = 1
VERDICTS = ("tests", "no-tests")
DISCOVERY_GLOBS = ("tests/**/test_*.py", "tools/test_*.py", "test_*.py")
SKIP_DIRS = {".git", ".hg", "node_modules", ".venv", "venv", "env", "build",
             "dist", "__pycache__", "_maintree_quarantine", "_stash_rescue"}


def discover_tests(repo: Path) -> list[str]:
    """Every test module on disk, repo-relative, POSIX separators, sorted."""
    found: set[str] = set()
    for pattern in DISCOVERY_GLOBS:
        for path in repo.glob(pattern):
            if not path.is_file() or path.name == "conftest.py":
                continue
            rel = path.relative_to(repo)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            found.add(rel.as_posix())
    return sorted(found)


def load_manifest(repo: Path) -> tuple[dict | None, str]:
    """(manifest, error). error == '' means parsed cleanly."""
    path = repo / MANIFEST_NAME
    if not path.is_file():
        return None, f"{MANIFEST_NAME} missing — run --bootstrap and commit the result"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"{MANIFEST_NAME} unreadable: {exc}"
    if not isinstance(data, dict):
        return None, f"{MANIFEST_NAME} is not an object"
    if data.get("version") != MANIFEST_VERSION:
        return None, f"{MANIFEST_NAME} version {data.get('version')!r} != {MANIFEST_VERSION}"
    verdict = data.get("verdict", "tests")
    if verdict not in VERDICTS:
        return None, f"{MANIFEST_NAME} verdict {verdict!r} not in {VERDICTS}"
    tests = data.get("tests", {})
    if not isinstance(tests, dict):
        return None, f"{MANIFEST_NAME} 'tests' is not an object"
    if verdict == "no-tests" and not str(data.get("why", "")).strip():
        return None, f"{MANIFEST_NAME} verdict no-tests without a 'why' reason"
    return data, ""


def check(repo: Path) -> tuple[int, list[str]]:
    """(exit_code, messages)."""
    on_disk = discover_tests(repo)
    manifest, error = load_manifest(repo)
    if manifest is None:
        return 2, [f"CANNOT JUDGE: {error}"]
    listed = {str(k).replace("\\", "/"): v for k, v in manifest.get("tests", {}).items()}
    verdict = manifest.get("verdict", "tests")

    problems: list[str] = []
    if verdict == "no-tests":
        if on_disk:
            problems.append(
                f"verdict 'no-tests' is stale: {len(on_disk)} test module(s) exist "
                f"(first: {on_disk[0]}) — run --bootstrap and review")
        else:
            return 0, ["OK  no test modules on disk and the verdict records why: "
                       + str(manifest.get("why", "")).strip()[:120]]
    unregistered = sorted(set(on_disk) - set(listed))
    vanished = sorted(set(listed) - set(on_disk))
    for rel in unregistered:
        problems.append(f"UNREGISTERED test module not in {MANIFEST_NAME}: {rel} "
                        "— run --bootstrap and review the new row")
    for rel in vanished:
        problems.append(f"STALE row in {MANIFEST_NAME}: {rel} no longer exists on disk")
    if problems:
        return 1, problems
    return 0, [f"OK  {len(on_disk)} test module(s), all registered"]


def bootstrap(repo: Path) -> tuple[int, str]:
    """Write/refresh the manifest from disk, keeping reviewed roles."""
    path = repo / MANIFEST_NAME
    existing: dict = {}
    if path.is_file():
        loaded, error = load_manifest(repo)
        if loaded is not None:
            existing = loaded
        elif error:
            print(f"note: {error} — regenerating", file=sys.stderr)
    on_disk = discover_tests(repo)
    prior = {str(k).replace("\\", "/"): v for k, v in existing.get("tests", {}).items()}
    tests = {rel: prior.get(rel, "unreviewed") for rel in on_disk}
    stamp = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
    if on_disk:
        payload = {"version": MANIFEST_VERSION, "generated_utc": stamp,
                   "verdict": "tests", "tests": tests}
    else:
        why = str(existing.get("why", "")).strip()
        payload = {"version": MANIFEST_VERSION, "generated_utc": stamp,
                   "verdict": "no-tests",
                   "why": why or "no test modules on disk at bootstrap; fill in the real reason"}
    # Path.open(newline=) forwards to io.open and exists on every 3.x; only
    # read_text/write_text grew newline= in 3.13 (H3541). pyfloor cannot be
    # imported here: this file travels into every repo as one stdlib-only
    # module, and the selftest below pins that import set.
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    added = len(set(tests) - set(prior))
    return 0, (f"wrote {MANIFEST_NAME}: {len(tests)} row(s), {added} new, "
               f"verdict={payload['verdict']}")


def selftest() -> int:
    import tempfile
    results: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td)
        (repo / "tests").mkdir()
        (repo / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n")
        results.append(("unbootstrapped repo cannot be judged (exit 2)", check(repo)[0] == 2))
        bootstrap(repo)
        results.append(("bootstrap makes a clean repo green (exit 0)", check(repo)[0] == 0))
        (repo / "tests" / "test_b.py").write_text("def test_b():\n    assert True\n")
        code, msgs = check(repo)
        results.append(("NEGATIVE CONTROL: seeded unregistered module fails (exit 1)",
                        code == 1 and "UNREGISTERED" in msgs[0]))
        bootstrap(repo)
        results.append(("bootstrap registers the seeded module", check(repo)[0] == 0))
        (repo / "tests" / "test_b.py").unlink()
        stale = check(repo)
        results.append(("vanished module fails the stale-row check",
                        stale[0] == 1 and "STALE" in stale[1][0]))
    ok = True
    for name, passed in results:
        print(("PASS  " if passed else "FAIL  ") + name)
        ok &= passed
    print("selftest:", "ALL GREEN" if ok else "RED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="test_manifest_gate.py",
                                 description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=".", help="repository root (default: cwd)")
    ap.add_argument("--check", action="store_true", help="verify (default action)")
    ap.add_argument("--bootstrap", action="store_true", help="write/refresh the manifest")
    ap.add_argument("--json", action="store_true", help="machine-readable result")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"not a directory: {repo}", file=sys.stderr)
        return 2
    if args.bootstrap:
        code, message = bootstrap(repo)
        print(message)
        return code
    code, messages = check(repo)
    if args.json:
        print(json.dumps({"repo": str(repo), "exit": code, "messages": messages},
                         ensure_ascii=False))
    else:
        for message in messages:
            print(message)
    return code


if __name__ == "__main__":
    sys.exit(main())
