"""Offline contract pins for the H8772 census --check canary lane (tools/cologne_census_check_lane.py).

The lane's whole value is that its verdict can be re-read from disk later, so
the pins here cover the three seams a silent failure would rot:

1. **--check stdout parsing** — the four invariants, the 10-row sample digest and
   the PASS/FAIL line are the evidence; a parser that quietly returns empty
   fields would make a red tick look green.
2. **deadman vs failure** — the deadman reads AGE and lane presence only. Its
   verdict must never be swayed by the previous run's verdict, and a fresh
   receipt must never page.
3. **pin constants coupling** — PIN_SHA / EXPECT_ROWS / EXPECT_GZIP_SHA256
   describe the shipped report; a deliberate re-derivation that forgets one of
   them must go red here rather than silently weakening the canary.

No network, no git history, no real Telegram: paging is exercised against a
throwaway shell stub through the CCC_* seams.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import shlex
from pathlib import Path

import pytest

from conftest import REPO, load_module

LANE = "tools/cologne_census_check_lane.py"

# A verbatim slice of the shipped --check output (H7228): three invariants PASS,
# the residual is inside the 1.00 % target, the sample is the fixed seed 7228 set.
CHECK_PASS_STDOUT = """\
== attribution residual (entry files, inside-record coverage): 5389 preamble lines = 0.12% of 4400003 added lines in record-bearing files; 0.12% on the v1 row denominator (5389 of 4502111) ==
== named class, not entry corrections: 0 added lines in 0 files under v02/<dict>/ that carry no <L> records (header XML, README/PAPER/DATASHEET, helper scripts, etymology TSV) ==
== combined unattributed: 5389 of 4400003 added lines (0.12%) ==
== invariants (own-data canary) ==
1. distinct (dict,L) pairs: 1509612 (v1 1508914, delta +698) PASS
2. 2019 additions: 1263901 (v1 1263842, delta +59) PASS
3. per-year commits: 34/262/352/147/159/203/253/635 (v2 34/262/352/147/159/203/253/635) PASS
4. residual: 5389 preamble lines = 0.12% of entry added lines (0.12% on the v1 row denominator) PASS (target <=1.00%)
5. hand spot-check sample (verify each against `git show <commit>`):
   dc_year\tdict\tL\theadword\tkind\tcommit
   2019\tmw\t1\trAma\tadd\t1111111111
   2020\tap90\t2\tdharma\tmod\t2222222222
   2021\tpw\t3\tagni\tadd\t3333333333
   2022\tpwg\t4\tvAyu\tmod\t4444444444
   2023\tbhs\t5\tbuddha\tadd\t5555555555
   2024\tmw72\t6\tsiva\tmod\t6666666666
   2025\tmw\t7\tindra\tadd\t7777777777
   2026\tap90\t8\tsoma\tmod\t8888888888
   2019\tpw\t9\tsUrya\tadd\t9999999999
   2026\tbhs\t10\tkRSNa\tmod\taaaaaaaaaa
check PASS: /tmp/wt/reports/cologne_entry_census.tsv.gz byte-identical on re-run (4502111 rows)
"""

CHECK_FAIL_STDERR = """\
CHECK FAIL: /tmp/wt/reports/cologne_entry_census.tsv.gz differs from a fresh re-run (4502111 vs 4499000 lines)
"""


@pytest.fixture()
def lane():
    return load_module(LANE)


# ---------------------------------------------------------------- 1. parsing
def test_parse_check_stdout_extracts_the_four_invariants(lane):
    info = lane.parse_check_stdout(CHECK_PASS_STDOUT)
    assert info["pairs"] == 1509612 and info["pairs_delta"] == 698
    assert info["pairs_verdict"] == "PASS"
    assert info["add_2019"] == 1263901 and info["add_2019_delta"] == 59
    assert info["per_year_commits"] == "34/262/352/147/159/203/253/635"
    assert info["per_year_baseline"] == "34/262/352/147/159/203/253/635"
    assert info["residual_lines"] == 5389
    assert info["residual_pct"] == 0.12 and info["residual_row_pct"] == 0.12
    assert info["residual_verdict"] == "PASS"
    assert info["invariants_all_pass"] is True
    assert info["check_pass"] is True
    assert info["row_count"] == 4502111


def test_parse_check_stdout_keeps_the_ten_row_sample_and_digests_it(lane):
    info = lane.parse_check_stdout(CHECK_PASS_STDOUT)
    assert len(info["sample_rows"]) == 10
    assert info["sample_rows"][0].startswith("2019\tmw\t1\trAma")
    assert info["sample_digest"] == hashlib.sha256(
        "\n".join(info["sample_rows"]).encode("utf-8")).hexdigest()


def test_parse_check_stdout_reads_a_failure_into_no_pass(lane):
    info = lane.parse_check_stdout(CHECK_FAIL_STDERR)
    assert info["check_pass"] is False
    assert "differs from a fresh re-run" in info["check_fail_reason"]
    assert info["row_count"] is None
    # nothing invented: no invariants in a failed run means no PASS either
    assert info["invariants_all_pass"] is False


def test_parse_check_stdout_marks_drift_in_one_invariant_as_not_all_pass(lane):
    drifted = CHECK_PASS_STDOUT.replace(
        "1. distinct (dict,L) pairs: 1509612 (v1 1508914, delta +698) PASS",
        "1. distinct (dict,L) pairs: 1609612 (v1 1508914, delta +100698) DRIFT")
    info = lane.parse_check_stdout(drifted)
    assert info["pairs_verdict"] == "DRIFT"
    assert info["invariants_all_pass"] is False
    assert info["check_pass"] is True  # the byte-identity half is independent


# ---------------------------------------------------------------- 2. deadman
@pytest.mark.parametrize(
    "latest, age_s, plist, tripped, needle",
    [
        ({}, None, True, True, "never ticked"),
        ({"run_started_at": "2026-12-01T06:17:00Z"}, 3600.0, False, True, "plist missing"),
        ({"run_started_at": "2026-12-01T06:17:00Z"}, 3600.0, True, False, "fresh"),
        ({"run_started_at": "2026-11-20T06:17:00Z"}, 9 * 86400.0, True, True,
         "window passed without a run"),
        ({"run_started_at": "2026-11-20T06:17:00Z"}, None, True, True, "no parseable"),
    ],
)
def test_deadman_verdict_is_silence_not_failure(lane, latest, age_s, plist, tripped, needle):
    got, why = lane.deadman_verdict(latest, age_s, 8 * 86400, plist)
    assert got is tripped
    assert needle in why


def test_deadman_verdict_ignores_the_previous_verdict(lane):
    """A red tick 1 h ago is NOT the deadman's business — the runner pages that."""
    fresh_red = {"run_started_at": "2026-12-01T06:17:00Z", "verdict": "FAIL"}
    assert lane.deadman_verdict(fresh_red, 3600.0, 8 * 86400, True)[0] is False


# ---------------------------------------------------------------- 3. paging
def _stub_alert(tmp_path: Path, rc: int = 0) -> tuple[Path, Path]:
    capture = tmp_path / "captured.txt"
    script = tmp_path / "fake_alert.sh"
    script.write_text(
        "#!/bin/bash\n"
        f"printf '%s\\n' \"$1\" >> {shlex.quote(capture.as_posix())}\n"
        f"exit {rc}\n",
        encoding="utf-8",
    )
    return script, capture


def _cfg(lane, tmp_path: Path, alert: Path, hour: int, **env):
    lake = tmp_path / "lake"
    saved = {k: os.environ.get(k) for k in
             ("CCC_LAKE", "CCC_ALERT", "CCC_UTC_HOUR", "CCC_REPAGE_S", "CCC_DRY_RUN",
              "CCC_NO_PAGE", "CCC_TOLERANCE_S", "CCC_LAUNCHAGENTS")}
    os.environ.update({"CCC_LAKE": str(lake), "CCC_ALERT": str(alert),
                       "CCC_UTC_HOUR": str(hour), "CCC_REPAGE_S": "21600"})
    os.environ.update({k: str(v) for k, v in env.items()})
    return lake, saved


def _restore(saved):
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def test_page_delivers_inside_the_awake_window(lane, tmp_path):
    alert, capture = _stub_alert(tmp_path)
    _, saved = _cfg(lane, tmp_path, alert, hour=12)
    try:
        c = lane.cfg()
        out = lane.page(c, "failure", "RED text")
    finally:
        _restore(saved)
    assert out["delivered"] is True and out["rc"] == 0 and out["attempted"] is True
    assert "RED text" in capture.read_text(encoding="utf-8")


def test_page_defers_in_quiet_hours_without_calling_the_channel(lane, tmp_path):
    alert, capture = _stub_alert(tmp_path)
    _, saved = _cfg(lane, tmp_path, alert, hour=3)
    try:
        out = lane.page(lane.cfg(), "failure", "RED text")
    finally:
        _restore(saved)
    assert out["deferred"] is True and out["attempted"] is False
    assert not capture.exists()


def test_page_fails_loud_and_never_silently_succeeds(lane, tmp_path):
    alert, _ = _stub_alert(tmp_path, rc=78)
    _, saved = _cfg(lane, tmp_path, alert, hour=12)
    try:
        out = lane.page(lane.cfg(), "failure", "RED text")
    finally:
        _restore(saved)
    assert out["delivered"] is False and out["rc"] == 78


def test_page_honours_the_repage_floor(lane, tmp_path):
    alert, capture = _stub_alert(tmp_path)
    _, saved = _cfg(lane, tmp_path, alert, hour=12)
    try:
        first = lane.page(lane.cfg(), "failure", "one")
        second = lane.page(lane.cfg(), "failure", "two")
    finally:
        _restore(saved)
    assert first["delivered"] is True
    assert second["attempted"] is False and "repage-floor" in second["reason"]
    assert len(capture.read_text(encoding="utf-8").splitlines()) == 1


# ---------------------------------------------------------------- 4. deadman end-to-end
def _write_receipt(lake: Path, stamp: str, started: str, verdict: str = "PASS") -> Path:
    lake.mkdir(parents=True, exist_ok=True)
    path = lake / f"{stamp}.json"
    path.write_text(json.dumps({"run_started_at": started, "verdict": verdict}) + "\n",
                    encoding="utf-8")
    return path


def test_deadman_cmd_pages_when_the_window_was_skipped(lane, tmp_path):
    alert, capture = _stub_alert(tmp_path)
    lake, saved = _cfg(lane, tmp_path, alert, hour=12)
    la = tmp_path / "LaunchAgents"
    la.mkdir()
    (la / f"{lane.LABEL}.plist").write_text("<plist/>", encoding="utf-8")
    os.environ["CCC_LAUNCHAGENTS"] = str(la)
    # 9 days old > 8-day tolerance = the scheduled Sunday was skipped
    _write_receipt(lake, "20261123T061700Z", "2026-11-23T06:17:00Z")
    try:
        code = lane.cmd_deadman(lane.cfg())
    finally:
        _restore(saved)
    assert code == 1
    body = capture.read_text(encoding="utf-8")
    assert "⚫ H8772" in body and "window passed without a run" in body


def test_deadman_cmd_stays_silent_on_a_fresh_tick(lane, tmp_path):
    alert, capture = _stub_alert(tmp_path)
    lake, saved = _cfg(lane, tmp_path, alert, hour=12)
    la = tmp_path / "LaunchAgents"
    la.mkdir()
    (la / f"{lane.LABEL}.plist").write_text("<plist/>", encoding="utf-8")
    os.environ["CCC_LAUNCHAGENTS"] = str(la)
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_receipt(lake, "20261201T061700Z", now)
    try:
        code = lane.cmd_deadman(lane.cfg())
    finally:
        _restore(saved)
    assert code == 0
    assert not capture.exists()


def test_deadman_cmd_pages_when_the_lane_plist_is_gone(lane, tmp_path):
    alert, capture = _stub_alert(tmp_path)
    lake, saved = _cfg(lane, tmp_path, alert, hour=12)
    la = tmp_path / "LaunchAgents"
    la.mkdir()  # booted out / never armed
    os.environ["CCC_LAUNCHAGENTS"] = str(la)
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_receipt(lake, "20261201T061700Z", now)
    try:
        code = lane.cmd_deadman(lane.cfg())
    finally:
        _restore(saved)
    assert code == 1
    assert "plist missing" in capture.read_text(encoding="utf-8")


# ---------------------------------------------------------------- 5. lake hygiene
def test_rotate_keeps_the_newest_n_receipt_pairs(lane, tmp_path):
    lake = tmp_path / "lake"
    lake.mkdir()
    for i in range(5):
        stamp = f"2026010{i + 1}T060000Z"
        (lake / f"{stamp}.json").write_text("{}", encoding="utf-8")
        (lake / f"{stamp}.receipt.txt").write_text("x", encoding="utf-8")
    dropped = lane.rotate(lake, keep=2)
    assert len(dropped) == 6
    assert sorted(p.stem for p in lake.glob("2*.json")) == [
        "20260104T060000Z", "20260105T060000Z"]


def test_latest_receipt_picks_the_newest_and_skips_unreadable(lane, tmp_path):
    lake = tmp_path / "lake"
    _write_receipt(lake, "20261101T060000Z", "2026-11-01T06:00:00Z", "PASS")
    _write_receipt(lake, "20261108T060000Z", "2026-11-08T06:00:00Z", "FAIL")
    (lake / "20261115T060000Z.json").write_text("{not json", encoding="utf-8")
    path, data = lane.latest_receipt(lake)
    assert path.name == "20261108T060000Z.json" and data["verdict"] == "FAIL"


# ---------------------------------------------------------------- 6. pinned identity
def test_pin_constants_still_describe_the_shipped_report(lane):
    """A re-derived report must bump all three constants in the same pass."""
    report = REPO / lane.REPORT_REL
    if not report.is_file():  # shallow/partial checkout
        pytest.skip(f"{lane.REPORT_REL} absent in this checkout")
    digest = hashlib.sha256(report.read_bytes()).hexdigest()
    assert digest == lane.EXPECT_GZIP_SHA256, (
        "reports/cologne_entry_census.tsv.gz changed: bump EXPECT_GZIP_SHA256, "
        "EXPECT_ROWS and PIN_SHA together with a deliberate re-derivation")
    with gzip.open(report, "rt", encoding="utf-8") as fh:
        rows = sum(1 for _ in fh) - 1
    assert rows == lane.EXPECT_ROWS == 4502111


def test_lane_uses_the_estate_alert_channel_and_never_its_own_bot(lane):
    assert lane.cfg()["alert"].name == "uprava_alert.sh"
    assert lane.cfg()["alert"].parent.name == "tools"
    source = (REPO / LANE).read_text(encoding="utf-8")
    assert "api.telegram.org" not in source  # the channel owns the transport
    assert "sendMessage" not in source


# ------------------------------------------------- 7. environment vs content
def test_environment_break_is_not_a_content_failure(lane):
    """H8772 live 02-12-2026: a vanished pinned worktree is ERROR, never FAIL."""
    broken = ("git grep failed for 3a45c5ab: fatal: cannot change to "
              "'/tmp/h8772-census-x/pin': No such file or directory")
    assert lane.env_broke(broken) is True
    assert lane.env_broke("CHECK FAIL: /x differs from a fresh re-run (1 vs 2 lines)") is False
    assert lane.env_broke("check PASS: /x byte-identical on re-run (4502111 rows)") is False


def test_ephemeral_worktrees_declare_themselves_live_to_the_estate_collector():
    """Measured 02-12-2026: the hourly `uprava-light-salvage-hourly` lane reclaimed
    both ephemeral worktrees mid-tick (`[REMOVED] cologne-census-pin … content on
    origin`). Veche tools/worktree_salvage.py `claim_pid_liveness` (H8510) publishes
    the escape: a `-h<id>-<pid>` directory name with a live creator pid, or a
    `.claim` marker younger than 60 minutes. Both are pinned here, because losing
    either one silently turns every future tick into a 40-minute environment error.
    """
    runner = (REPO / "tools/cologne_census_check/runner.py").read_text(encoding="utf-8")
    body = runner.split('"""', 2)[2] if runner.startswith('"""') else runner  # code, not prose
    assert "tempfile.mkdtemp" in body
    assert "GitHub-worktrees" not in body, (
        "an ephemeral worktree may not live in the shared sweepable tree")
    assert "--no-checkout" in runner, (
        "the pin needs no working-tree files: git log / git grep <sha> read the object store")


def test_worktree_names_match_the_collector_pid_regex(lane):
    """The name the collector probes must actually parse: `-h<id>-<pid>` at the end."""
    for name in ("SanskritLexicography-h8772-4242", "csl-orig-h8772-4242"):
        m = lane.WT_NAME_RE.match(name)
        assert m and m.group("pid") == "4242"
    assert lane.WT_NAME_RE.match("cologne-census-pin") is None
    assert lane.WT_NAME_RE.match("csl-orig-h8772-") is None


def test_workspace_root_is_the_pinned_runtime_root(lane, monkeypatch):
    """Veche worktree_gc.PINNED_RUNTIME_ROOTS must contain this lane's root.

    The two trees are clean+detached+ancestor-of-origin by design, so any sweeper
    reads them as "content on origin"; the pin is what keeps them alive for the
    40-60 minutes a tick needs. A one-word drift here is invisible until a tick
    dies mid-run.
    """
    from pathlib import Path

    assert lane.cfg()["ws_root"] == Path.home() / "cologne-census-wt"
    monkeypatch.setenv("CCC_WS_ROOT", "/tmp/cologne-bench-wt")
    assert lane.cfg()["ws_root"] == Path("/tmp/cologne-bench-wt")


def test_pin_is_a_full_sha_and_short_is_its_prefix(lane):
    """A truncated or copied-from-prose pin is the exact defect this lane found."""
    assert len(lane.PIN_SHA) == 40 and all(c in "0123456789abcdef" for c in lane.PIN_SHA)
    assert lane.PIN_SHORT == lane.PIN_SHA[:8]


# ------------------------------------------------ 8. invariant drift policy
def test_moved_invariants_only_reports_values_that_changed(lane):
    """A stable baseline gap is a receipt field; a value that MOVED is news."""
    parsed = {"pairs": 1508919, "add_2019": 1263842,
              "per_year_commits": "34/262/352/147/159/203/253/635", "residual_pct": 0.12}
    same = {"pairs": 1508919, "add_2019": 1263842,
            "per_year_commits": "34/262/352/147/159/203/253/635", "residual_pct": 0.12}
    assert lane.moved_invariants(same, parsed) == []
    older = dict(same, per_year_commits="32/248/326/141/151/200/245/580")
    assert lane.moved_invariants(older, parsed) == ["per_year_commits"]
    none_yet = {"pairs": None, "per_year_commits": None}
    assert lane.moved_invariants(none_yet, parsed) == []


def test_byte_identity_is_the_verdict_and_drift_is_named_not_swallowed():
    """The canary answers 'does the shipped number reproduce'; the invariants ride along."""
    source = (REPO / "tools/cologne_census_check/runner.py").read_text(encoding="utf-8")
    assert 'return finish("PASS_DRIFT", 0' in source
    assert '"invariants_drift"' in source, "drift must be recorded in the receipt"
    assert 'if not parsed["invariants_all_pass"]' not in source, (
        "invariant 3 compares against constants baked into the tool, which do not "
        "describe the shipped artifact — it must not gate the tick by itself")
    # ...but it is still RECORDED verbatim in the receipt
    assert '"all_pass": parsed["invariants_all_pass"]' in source


def test_lock_is_exclusive_readable_and_released(lane, tmp_path):
    from cologne_census_check.lake import lock

    held = lock(tmp_path, "run")
    assert held is not None
    assert lock(tmp_path, "run") is None, "a second holder must be refused"
    owner = (tmp_path / "_state" / "run.lock").read_text(encoding="utf-8")
    assert owner.split()[0] == str(os.getpid())
    held.close()
    again = lock(tmp_path, "run")
    assert again is not None, "closing the handle releases the lock"
    again.close()


def test_census_git_calls_run_in_the_c_locale(monkeypatch, tmp_path):
    census = load_module("tools/cologne_entry_census.py")
    seen = []

    class Log:
        stdout = (line for line in ())

        def wait(self):
            return 0

    class Grep:
        returncode, stdout, stderr = 1, b"", b""

    monkeypatch.setenv("LC_ALL", "en_US.UTF-8")
    monkeypatch.setattr(census.subprocess, "Popen",
                        lambda cmd, **kw: seen.append(kw.get("env")) or Log())
    monkeypatch.setattr(census.subprocess, "run",
                        lambda cmd, **kw: seen.append(kw.get("env")) or Grep())
    list(census.run_git_log(tmp_path))
    census.grep_records(tmp_path, "abc", ["v02/mw/mw.txt"])
    assert [env and env.get("LC_ALL") for env in seen] == ["C", "C"]
