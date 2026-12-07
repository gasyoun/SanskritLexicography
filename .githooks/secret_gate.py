#!/usr/bin/env python3
"""secret_gate.py — stdlib secret gate for git hooks and CI (H8764).

Judges the CHANGE, not the repository: only added lines of the pushed range can
leak, and a range is read per commit. Modes --staged / --pushed / --range /
--all-files. Exit 0 clean, 1 BLOCKED, 2 cannot-judge (a hook treats 2 as BLOCKED);
hits are masked. Patterns are a superset of Uprava tools/secret_sweep.py, whose
parity battery does not travel with this copy — the measured rationale for each
clause lives in Uprava tools/secret_gate/README.md.

_Dr. Mārcis Gasūns_
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from secret_rules import scan_line  # noqa: E402 - sibling module, same directory

GATE_VERSION = "1.10.0"
_QUIET = False
MARKER = "secret_gate.py"

EXCLUDE_DIR_NAMES = {
    ".git", "node_modules", "vendor", "vendors", "vendored",
    "tests", "test", "fixtures", "fixture", "testdata", "test_data",
    "__snapshots__", "__pycache__", ".venv", "venv", "dist", "build",
    ".tox", ".mypy_cache", ".pytest_cache", "coverage",
}

ZERO_SHA = "0" * 40
MAX_TREE_BYTES = 8_000_000  # above this a text file is a data blob: reviewed glob, never silent

def is_zero_sha(value: str) -> bool:
    """A deletion: all-zero object id, 40 hex for sha1 repos and 64 for sha256."""
    return bool(value) and set(value) == {"0"} and len(value) in (40, 64)

IGNORE_FILE = ".secret-gate-ignore"

def ignore_changed(text: str) -> bool:
    """The judged diff touches the exception list: a secret plus its own exemption in
    one push defeats the model, so that range is cannot-judge without an explicit ack."""
    return bool(re.search(rf"^diff --git .*? b/{re.escape(IGNORE_FILE)}$", text, re.M))

def load_ignore(root: Path) -> list[str]:
    """`.secret-gate-ignore`, one glob per line (`#` comments). SECRET_GATE_IGNORE
    overrides the path — CI materializes it from the BASE commit."""
    override = os.environ.get("SECRET_GATE_IGNORE")
    path = Path(override) if override else root / IGNORE_FILE
    if not path.is_file():
        return []
    patterns = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(line)
    except OSError as exc:
        print(f"secret-gate: WARNING — could not read {path}: {exc}", file=sys.stderr)
        return []
    return patterns

def ignored(path: str, patterns: list[str]) -> bool:
    from fnmatch import fnmatchcase

    for pat in patterns:
        if fnmatchcase(path, pat) or path.startswith(pat.rstrip("/") + "/"):
            return True
    return False

def is_excluded_path(path: str) -> bool:
    """Fixture/test/bulk standoff: a gate that cries on every fixture trains --no-verify."""
    parts = Path(path).parts[:-1]
    if any(part in EXCLUDE_DIR_NAMES or "fixture" in part or part.endswith(("_drill", "_fixtures"))
           for part in parts):
        return True
    name = Path(path).name
    return name.startswith("test_") or name.endswith(("_test.py", "_test.go", ".min.js"))

def _c_unescape(body: str) -> str:
    """git writes UTF-8 bytes as octal escapes: decode to bytes, then UTF-8."""
    if "\\" not in body:
        return body
    out, i = [], 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and len(body[i + 1:i + 4]) == 3 and body[i + 1:i + 4].isdigit():
            out.append(chr(int(body[i + 1:i + 4], 8)))
            i += 4
        elif ch == "\\" and i + 1 < len(body):
            out.append(body[i + 1])
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out).encode("latin-1", "replace").decode("utf-8", "replace")


def _unquote_path(raw: str) -> str:
    if raw.startswith('"') and raw.endswith('"') and len(raw) >= 2:
        body = raw[1:-1]
        try:
            raw = _c_unescape(body)
        except (UnicodeDecodeError, UnicodeEncodeError, ValueError):
            raw = body
    return raw[2:] if raw[:2] in ("a/", "b/") else raw


DIFF_FILE_RE = re.compile(r"^diff --git a/(.+?) b/(.+?)$")
GIT_DIRECTIVE_RE = re.compile(r"^diff --git (.*)$")
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")


def parse_diff_file(line: str) -> str | None:
    """Path of a `diff --git` line, quoted or not (C-quoted non-ASCII names are
    everyday here; ignoring them was a silent bypass)."""
    m = DIFF_FILE_RE.match(line)
    if m and not line.startswith('diff --git "'):
        return m.group(2)
    d = GIT_DIRECTIVE_RE.match(line)
    if not d:
        return None
    rest = d.group(1)
    parts = re.findall(r'"(?:[^"\\]|\\.)*"|\S+', rest)
    if len(parts) >= 2:
        return _unquote_path(parts[-1])
    if len(parts) == 1:
        return _unquote_path(parts[0])
    return None

def scan_diff(text: str, patterns: list[str]) -> list[dict]:
    """Added lines only; header slots are counted, so `++` CONTENT is still scanned."""
    findings = []
    cur_file, cur_line = None, 0
    headers_left = 0
    in_hunk = False
    for line in text.split("\n"):
        if line.startswith("diff --git "):
            parsed = parse_diff_file(line)
            if parsed is not None:
                cur_file, cur_line = parsed, 0
                in_hunk = False
                headers_left = 4  # index, ---, +++, (hunk) are handled below
                continue

        if headers_left and (line.startswith("--- ")
                             or line.startswith("index ") or line.startswith("new file")
                             or line.startswith("deleted file") or line.startswith("similarity")
                             or line.startswith("rename ")):
            headers_left -= 1
            continue
        hm = HUNK_RE.match(line)
        if hm:
            cur_line = int(hm.group(1))
            headers_left = 0
            in_hunk = True
            continue
        if not in_hunk:
            continue  # still in this file's header block: nothing here is content
        if cur_file is None or not line.startswith("+"):
            continue
        if not ignored(cur_file, patterns) and not is_excluded_path(cur_file):
            for h in scan_line(line[1:]):
                findings.append({"file": cur_file, "line": cur_line, **h})
        cur_line += 1
    return findings

def scan_tree(root: Path, patterns: list[str], max_bytes: int = MAX_TREE_BYTES,
              skipped: list[str] | None = None) -> list[dict]:
    findings = []
    skipped = skipped if skipped is not None else []
    for path in root.rglob("*"):
        try:
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if any(part in EXCLUDE_DIR_NAMES for part in rel.parts[:-1]):
                continue
            if path.name == MARKER or is_excluded_path(str(rel)):
                continue  # the gate's own patterns and fixture paths are not findings
            if ignored(str(rel), patterns):
                continue
            if path.stat().st_size > max_bytes:
                skipped.append(f"{rel} (>{max_bytes} B)")
                continue
            with open(path, "rb") as fh:
                if b"\x00" in fh.read(4096):
                    continue  # binary
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            skipped.append(f"{path.name} (unreadable)")
            continue
        for i, line in enumerate(text.split("\n"), 1):
            for h in scan_line(line):
                findings.append({"file": str(rel), "line": i, **h})
    return findings

def git(*args: str, cwd: Path | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=str(cwd) if cwd else None,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", input=stdin, check=False)

def repo_root() -> Path:
    out = git("rev-parse", "--show-toplevel")
    if out.returncode != 0:
        raise SystemExit(2)
    return Path(out.stdout.strip())

NEW_BRANCH_PREFIX = "@new-branch:"

def diff_for_spec(repo: Path, spec: str) -> str:
    """One diff for either an explicit range or the commits no remote carries."""
    if spec.startswith(NEW_BRANCH_PREFIX):
        sha = spec[len(NEW_BRANCH_PREFIX):]
        out = git("log", "-p", "--diff-merges=first-parent", "--no-color",
                  "--unified=0", "-M", "--diff-filter=ACMR", sha, "--not", "--remotes=origin", cwd=repo)
        if out.returncode != 0:
            raise RuntimeError(f"git log -p {sha} --not --remotes: {out.stderr.strip()[:200]}")
        return out.stdout
    return diff_for_range(repo, spec)

def diff_for_range(repo: Path, spec: str) -> str:
    """Per-COMMIT patches for a range (a secret added and deleted before the tip shows
    no `+` line in a net diff, yet its blob is uploaded); `--cached` stays a plain diff."""
    if spec == "--cached":
        out = git("diff", "--cached", "--no-color", "--unified=0", "-M",
                  "--diff-filter=ACMR", cwd=repo)
    else:
        out = git("log", "-p", "--diff-merges=first-parent", "--no-color", "--unified=0",
                  "-M", "--diff-filter=ACMR", spec, cwd=repo)
    if out.returncode != 0:
        raise RuntimeError(f"git log/diff {spec}: {out.stderr.strip()[:200]}")
    return out.stdout

def pushed_ranges(repo: Path, stdin_text: str) -> tuple[list[tuple[str, str]], int]:
    """(label, diff-spec) per pushed ref + ref-line count. Zero refs = mis-wired hook
    (2); all deletions = CLEAN."""
    ranges = []
    seen = 0
    for line in stdin_text.split("\n"):
        parts = line.split()
        if len(parts) != 4:
            continue
        seen += 1
        local_ref, local_sha, remote_ref, remote_sha = parts
        if is_zero_sha(local_sha):
            continue  # deleting a branch pushes nothing
        if not is_zero_sha(remote_sha):
            ranges.append((local_ref, f"{remote_sha}..{local_sha}"))
            continue
        base = git("merge-base", local_sha, "origin/HEAD", cwd=repo)
        if base.returncode == 0 and base.stdout.strip():
            ranges.append((local_ref, f"{base.stdout.strip()}..{local_sha}"))
        else:
            ranges.append((local_ref, NEW_BRANCH_PREFIX + local_sha))
    return ranges, seen

def scan_commit_messages(repo: Path, spec: str) -> list[dict]:
    """A token in a commit message leaves the machine verbatim."""
    # NUL-separated records: a message body contains newlines and spaces, so any
    # line-oriented parse loses exactly the stand-alone secret line.
    fmt = "--format=%H%x1f%B%x1e"  # unit/record separators: a NUL in a body cannot shift pairs
    if spec.startswith(NEW_BRANCH_PREFIX):
        sha = spec[len(NEW_BRANCH_PREFIX):]
        out = git("log", fmt, sha, "--not", "--remotes=origin", cwd=repo)
    else:
        out = git("log", fmt, spec, cwd=repo)
    if out.returncode != 0:
        raise RuntimeError(f"git log {spec}: {out.stderr.strip()[:200]}")
    findings = []
    for record in out.stdout.split("\x1e"):
        if "\x1f" not in record:
            continue
        sha, _, body = record.partition("\x1f")
        sha = sha.strip()
        for j, line in enumerate(body.split("\n"), 1):
            for h in scan_line(line):
                findings.append({"file": f"<commit message {sha[:10]}>", "line": j, **h})
    return findings

def report(findings: list[dict], context: str) -> int:
    if not findings:
        if not _QUIET:
            print(f"secret-gate v{GATE_VERSION}: clean ({context})")
        return 0
    print(f"secret-gate v{GATE_VERSION}: BLOCKED — {len(findings)} secret-shaped addition(s) ({context})",
          file=sys.stderr)
    for f in findings[:50]:
        print(f"  {f['file']}:{f['line']}  {f['class']}  {f['match']}", file=sys.stderr)
    if len(findings) > 50:
        print(f"  … {len(findings) - 50} more", file=sys.stderr)
    print("  Masked on purpose. Fixture: add a reviewed .secret-gate-ignore glob. "
          "Credential: rotate first (D3) — removing the commit does not un-leak it.",
          file=sys.stderr)
    return 1

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="secret_gate.py", description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true", help="scan `git diff --cached`")
    mode.add_argument("--pushed", action="store_true", help="scan the refs a pre-push hook receives on stdin")
    mode.add_argument("--range", help="scan an explicit range, e.g. abc123..def456")
    mode.add_argument("--all-files", action="store_true", help="scan the working tree (CI fallback)")
    ap.add_argument("--root", default=None, help="repo root (default: git rev-parse --show-toplevel)")
    ap.add_argument("--quiet", action="store_true", help="print nothing on a clean verdict")
    ap.add_argument("--allow-partial", action="store_true",
                    help="a tree scan that skipped oversized/unreadable files may report clean")
    args = ap.parse_args(argv)
    global _QUIET
    _QUIET = args.quiet

    try:
        repo = Path(args.root).resolve() if args.root else repo_root()
        patterns = load_ignore(repo)
        if args.staged:
            text = diff_for_range(repo, "--cached")
            if ignore_changed(text) and os.environ.get("SECRET_GATE_IGNORE_CHANGE_OK") != "1":
                print(f"secret-gate: cannot judge — this change edits {IGNORE_FILE}; the exception list "
                      f"is a reviewed decision (set SECRET_GATE_IGNORE_CHANGE_OK=1 to accept it)", file=sys.stderr)
                return 2
            return report(scan_diff(text, patterns), "staged")
        if args.pushed:
            stdin_text = sys.stdin.read() if not sys.stdin.isatty() else ""
            ranges, ref_lines = pushed_ranges(repo, stdin_text)
            if ranges == [] and ref_lines > 0:
                return report([], "pre-push (deletion only — nothing leaves the machine)")
            if not ranges:
                # A hook that cannot see what is being pushed must not pass it.
                print("secret-gate: cannot judge — no refs on stdin (an empty pre-push "
                      "input is a mis-wired hook, not a clean push)", file=sys.stderr)
                return 2
            findings = []
            for label, spec in ranges:
                text = diff_for_spec(repo, spec)
                if ignore_changed(text) and os.environ.get("SECRET_GATE_IGNORE_CHANGE_OK") != "1":
                    print(f"secret-gate: cannot judge — the pushed range edits {IGNORE_FILE}; the "
                          f"exception list is a reviewed decision (set SECRET_GATE_IGNORE_CHANGE_OK=1)",
                          file=sys.stderr)
                    return 2
                findings.extend(scan_diff(text, patterns))
                findings.extend(scan_commit_messages(repo, spec))
            return report(findings, "pre-push")
        if args.range:
            text = diff_for_range(repo, args.range)
            if ignore_changed(text) and os.environ.get("SECRET_GATE_IGNORE_CHANGE_OK") != "1":
                print(f"secret-gate: cannot judge — this range edits {IGNORE_FILE}; the exception list "
                      f"is a reviewed decision (set SECRET_GATE_IGNORE_CHANGE_OK=1 to accept it)", file=sys.stderr)
                return 2
            findings = scan_diff(text, patterns)
            findings.extend(scan_commit_messages(repo, args.range))
            return report(findings, args.range)
        skipped: list[str] = []
        findings = scan_tree(repo, patterns, skipped=skipped)
        if skipped and args.allow_partial:
            print(f"secret-gate: accepted a PARTIAL tree scan — {len(skipped)} file(s) skipped: "
                  f"{', '.join(skipped[:5])}{' …' if len(skipped) > 5 else ''}", file=sys.stderr)
        if skipped and not args.allow_partial:
            print(f"secret-gate: cannot judge — {len(skipped)} file(s) skipped (size/unreadable): "
                  f"{', '.join(skipped[:5])}{' …' if len(skipped) > 5 else ''}. "
                  f"Re-run with --allow-partial to accept a partial tree scan.", file=sys.stderr)
            if findings:
                report(findings, f"working tree {repo}")
            return 2  # cannot-judge outranks BLOCKED: the scan was partial
        return report(findings, f"working tree {repo}")
    except (RuntimeError, OSError) as exc:
        print(f"secret-gate: cannot judge — {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
