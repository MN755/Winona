#!/usr/bin/env python3
"""Stage-0 local launcher. Cooperative owner grants; NOT a hosted quota API."""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / ".winona-private"
POLICY = ROOT / "config/policy.json"
UTC = dt.timezone.utc
MAX_USAGE_AGE_SECONDS = 900  # fresh measurement classification, not a mandatory recheck cadence
MANUAL_SNAPSHOT_MAX_AGE_SECONDS = 4 * 60 * 60
MANUAL_SNAPSHOT_HEADROOM_PP = 10.0
STOP = False


class Rejected(ValueError):
    pass


def now():
    return dt.datetime.now(UTC)


def stamp():
    return now().isoformat()


def atomic_json(path, data):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def read_json(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_policy(path=POLICY):
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise Rejected(message)


def text_field(d, key):
    value = d.get(key)
    require(isinstance(value, str) and value.strip() and len(value) <= 500,
            f"Missing or invalid {key}")
    return value


def number(d, key, low, high, integer=False):
    v = d.get(key)
    require(type(v) in (int, float) and math.isfinite(v) and low <= v <= high,
            f"Missing/out-of-range {key}")
    require(not integer or type(v) is int, f"{key} must be an integer")
    return v


def timestamp(d, key):
    try:
        value = dt.datetime.fromisoformat(text_field(d, key).replace("Z", "+00:00"))
        require(value.utcoffset() == dt.timedelta(0), f"{key} must be UTC")
        return value
    except (ValueError, TypeError, OverflowError):
        raise Rejected(f"Missing/invalid UTC timestamp: {key}") from None


def accounting_mode(record):
    mode = record.get("accounting_mode", "manual_snapshot")
    require(mode in ("manual_snapshot", "finite_unmetered"), "Unknown accounting mode")
    return mode


def validate_accounting(record, policy, current, end, total_reservation, stage_rows):
    """Validate a real snapshot OR separately owner-accepted, tightly scoped pilot fallback.
    The fallback never asserts a current account balance or verifiable reserve.
    Reservations are bookkeeping, not observed usage or a provider quota cap.
    """
    mode = accounting_mode(record)
    pilot = number(record, "pilot_cap_pp", 0.000001, 100)
    spent = number(record, "pilot_spent_upper_pp", 0, 100)
    reserve = number(record, "global_reserve_pp", 0, 100)
    require(spent + total_reservation <= pilot + 1e-9, "Pilot reservation cap exceeded")
    reset = timestamp(record, "usage_reset_utc")
    require(end < reset, "Would cross last known quota reset; stop")
    for key in ("weekly_lab_cap_pp", "pilot_cap_pp"):
        cap = policy["accounting"].get(key)
        if cap is not None:
            require(pilot <= cap, f"Grant exceeds policy {key}")
    configured_reserve = policy["accounting"].get("global_reserve_pp")
    if configured_reserve is not None:
        require(reserve >= configured_reserve, "Grant reserve below policy preference")
    if mode == "finite_unmetered":
        rules = policy["accounting"].get("finite_unmetered", {})
        require(rules.get("enabled") is True and rules.get("recurrence") is False,
                "Unmetered fallback not enabled")
        require(record.get("accept_unverified_global_reserve") is True,
                "Explicit owner acceptance of unobservable account reserve required")
        require(record.get("telemetry_status") == "UNAVAILABLE", "Unavailable telemetry evidence required")
        text_field(record, "telemetry_evidence_ref")
        require(record.get("global_remaining_pp") is None and record.get("usage_observed_utc") is None,
                "Unmetered mode must not represent an old or fabricated reading as live")
        issued, expiry = timestamp(record, "issued_utc"), timestamp(record, "expires_utc")
        require((expiry-issued).total_seconds() <= min(rules["max_envelope_seconds"],10800),
                "Unmetered deadline exceeds finite envelope")
        require(pilot <= min(rules["max_cumulative_reservation_pp"],8)
                and total_reservation <= min(rules["max_new_reservation_pp"],3),
                "Unmetered reservation envelope exceeded")
        fixed_limits = {"F5-local":1, "F2":2}
        for sid, pp in stage_rows:
            require(sid in fixed_limits and sid in rules["stage_reservation_limits_pp"]
                    and pp <= min(fixed_limits[sid], rules["stage_reservation_limits_pp"][sid]),
                    "Stage or reservation outside explicitly bounded unmetered pilot")
        return mode
    observed = timestamp(record, "usage_observed_utc")
    age = (current-observed).total_seconds()
    max_age = policy["accounting"].get("manual_snapshot_max_age_seconds", MAX_USAGE_AGE_SECONDS)
    require(type(max_age) is int and MAX_USAGE_AGE_SECONDS <= max_age <= MANUAL_SNAPSHOT_MAX_AGE_SECONDS,
            "Invalid manual snapshot policy")
    require(0 <= age and (end-observed).total_seconds() <= max_age,
            "Manual pilot snapshot expired or future-dated")
    remaining = number(record, "global_remaining_pp", 0, 100)
    if age > MAX_USAGE_AGE_SECONDS or len(stage_rows) > 1:
        margin = policy["accounting"].get("manual_snapshot_headroom_pp", MANUAL_SNAPSHOT_HEADROOM_PP)
        require(type(margin) in (int,float) and math.isfinite(margin)
                and MANUAL_SNAPSHOT_HEADROOM_PP <= margin <= 100, "Manual uncertainty margin invalid")
        require(remaining - spent - total_reservation - margin >= reserve - 1e-9,
                "Reused snapshot lacks conservative reserve headroom")
    else:
        require(remaining - total_reservation >= reserve - 1e-9, "Global reserve would be breached")
    return mode


def validate(grant, policy, digest, current=None):
    t = current or now()
    require(isinstance(grant, dict), "Grant must be a JSON object")
    require(policy.get("phase") == "feasibility_only" and policy.get("schema_version") == 1,
            "Unsupported policy phase/version")
    require(policy.get("max_active_researchers") == 1 and policy.get("max_active_numeric_jobs") == 1
            and policy.get("subagents") is False and policy.get("nested_codex") is False
            and policy.get("recurrence") is False and policy.get("remote_publication") is False
            and policy.get("candidate_training") is False and policy.get("paid_spend_allowed_usd") == 0,
            "Unsafe or unsupported policy")
    require(grant.get("schema_version") == 1, "Unsupported grant version")
    require(grant.get("approved_by_owner") is True, "Owner authorization missing")
    text_field(grant, "approval_ref")
    gid = text_field(grant, "grant_id")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", gid) is not None, "Invalid grant_id")
    stage_id = text_field(grant, "stage")
    require(stage_id in policy["stages"], "Stage unavailable; do not bypass")
    stage = policy["stages"][stage_id]
    require(grant.get("policy_sha256") == digest, "Policy digest mismatch")
    require(grant.get("nonoverlap_verified") is True, "Owner nonoverlap verification missing")
    require(type(grant.get("max_agent_sessions")) is int and grant.get("max_agent_sessions") == 1
            and type(grant.get("max_jobs")) is int and grant.get("max_jobs") == 1,
            "Exactly one session and one numeric job required")
    require(type(grant.get("paid_spend_allowed_usd")) in (int, float)
            and grant.get("paid_spend_allowed_usd") == 0, "Paid spend not supported")
    require(grant.get("speed") == "standard", "Standard speed required")
    text_field(grant, "model")
    text_field(grant, "effort")
    issued, expiry = timestamp(grant, "issued_utc"), timestamp(grant, "expires_utc")
    wall = number(grant, "max_wall_seconds", 1, stage["wall_ceiling_seconds"], integer=True)
    numeric = number(grant, "max_numeric_seconds", 1, stage["numeric_seconds"], integer=True)
    require(numeric == stage["numeric_seconds"], "Grant must match fixed stage duration")
    grace = policy["execution"]["termination_grace_seconds"]
    require(wall >= numeric + grace, "Wall cap too small for execution and cleanup")
    require(issued <= t < expiry and t + dt.timedelta(seconds=wall) <= expiry,
            "Grant expired, future-dated or insufficient time remaining")
    allowance = number(grant, "max_stage_quota_pp", 0.000001, 100)
    mode = validate_accounting(grant, policy, t, t + dt.timedelta(seconds=wall), allowance,
                              [(stage_id,allowance)])
    if mode == "finite_unmetered":
        cid = text_field(grant, "campaign_id")
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}",cid) is not None,
                "Invalid unmetered campaign ID")
        require(re.fullmatch(r"[a-f0-9]{64}",text_field(grant,"campaign_envelope_sha256")) is not None,
                "Unmetered stage must belong to its approved campaign")
    require(isinstance(grant.get("prior_receipt_reviews"), dict), "Prior receipt reviews must be an object")
    evidence = grant.get("prerequisite_evidence")
    require(isinstance(evidence, dict), "Prerequisite evidence must be an object")
    for pre in stage["requires"]:
        record = evidence.get(pre)
        require(isinstance(record, dict) and record.get("decision") == "PASS",
                f"Owner-reviewed PASS missing for {pre}")
        text_field(record, "evidence_ref")
    require(stage["threads"] <= policy["execution"]["max_threads"], "Too many threads")
    return stage


def private_grant(path):
    p = Path(path).resolve()
    grants = PRIVATE / "grants"
    require(grants.resolve() == grants and p.is_relative_to(grants), "Grant must be in .winona-private/grants/")
    require(p.is_file(), "Grant file not found")
    require(p.stat().st_size <= 64 * 1024, "Grant file too large")
    return p


def validated(path):
    policy, digest = load_policy()
    grant = read_json(private_grant(path))
    stage = validate(grant, policy, digest)
    return grant, policy, digest, stage


def request_stop(*_):
    global STOP
    STOP = True


def group_signal(proc, sig):
    try:
        os.killpg(proc.pid, sig)
    except ProcessLookupError:
        pass


def supervise(command, log_path, hard_wall, grace):
    """Wall ceiling includes termination grace, when this supervisor is alive."""
    global STOP
    STOP = False
    old = {s: signal.signal(s, request_stop) for s in (signal.SIGINT, signal.SIGTERM)}
    started = time.monotonic()
    proc = None
    reason = "child_exit"
    try:
        with log_path.open("xb") as out:
            proc = subprocess.Popen(command, stdout=out, stderr=subprocess.STDOUT,
                                    start_new_session=True)
            # Reserve grace within wall cap; no extra computation during cleanup.
            deadline = started + hard_wall - grace
            while proc.poll() is None:
                if STOP or time.monotonic() >= deadline:
                    reason = "owner_or_signal_stop" if STOP else "wall_timeout"
                    group_signal(proc, signal.SIGTERM)
                    try:
                        proc.wait(timeout=max(0.01, min(grace, started + hard_wall - time.monotonic())))
                    except subprocess.TimeoutExpired:
                        group_signal(proc, signal.SIGKILL)
                    break
                time.sleep(min(0.1, max(0.01, deadline-time.monotonic())))
            # Even a normal exit must not leave descendants in the group.
            group_signal(proc, signal.SIGKILL)
            rc = proc.wait(timeout=5)
        return {"reason": reason, "child_exit_code": rc,
                "supervised_wall_seconds": round(time.monotonic()-started, 3)}
    finally:
        if proc is not None and proc.poll() is None:
            group_signal(proc, signal.SIGKILL)
            proc.wait(timeout=5)
        for s, handler in old.items():
            signal.signal(s, handler)


def check_prior_receipts(grant, receipts):
    """Host-local reconciliation, based on direct owner-reviewed usage evidence.
    Cross-VM prior activity remains the owner's responsibility until shared state exists.
    """
    charged = 0.0
    for old in receipts.glob("*.json"):
        r = read_json(old)
        require(r.get("state") == "finished", "Unfinished local run; reconcile actual task/child before more work")
        prior_id = text_field(r, "grant_id")
        review = grant["prior_receipt_reviews"].get(prior_id)
        require(isinstance(review, dict) and review.get("cleanup_verified") is True,
                f"Owner cleanup and usage review missing for {prior_id}")
        text_field(review, "evidence_ref")
        # When no trustworthy usage measurement exists, carry its original reservation.
        if review.get("usage_reconciled") is True:
            charged += number(review, "conservative_upper_pp", 0, 100)
        else:
            charged += number(r, "reservation_upper_pp", 0, 100)
    require(grant["pilot_spent_upper_pp"] + 1e-9 >= charged,
            "Prior local usage/reservations not included in cumulative pilot spend")


def execute(grant_path):
    old_umask = os.umask(0o077)
    try:
        require(not PRIVATE.is_symlink(), "Private state path must not be a symlink")
        PRIVATE.mkdir(mode=0o700, exist_ok=True)
        with (PRIVATE / "pilot.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Rejected("Another local pilot owns the lock") from None
            grant, policy, digest, stage = validated(grant_path)
            gid = grant["grant_id"]
            mode = accounting_mode(grant)
            if mode == "finite_unmetered":
                journal_path = PRIVATE / "campaign-journals" / (grant["campaign_id"]+".json")
                journal = read_json(journal_path)
                idx = len(journal["stage_receipts"])
                require(journal.get("state") == "running"
                        and journal.get("envelope_sha256") == grant["campaign_envelope_sha256"]
                        and journal.get("accounting_mode") == mode
                        and journal.get("reserve_verification") == "NOT_VERIFIABLE"
                        and gid == f'{grant["campaign_id"]}-{idx+1:02}'
                        and idx < len(journal["planned_stages"])
                        and journal["planned_stages"][idx]["stage"] == grant["stage"]
                        and journal["planned_stages"][idx]["quota_reservation_pp"] == grant["max_stage_quota_pp"]
                        and journal["planned_stages"][idx]["max_wall_seconds"] == grant["max_wall_seconds"]
                        and journal.get("expires_utc") == grant["expires_utc"],
                        "Unmetered launch not authorized by the active campaign journal")
            receipts = PRIVATE / "receipts"
            runs = PRIVATE / "runs"
            for p in (receipts, runs):
                require(not p.is_symlink(), "Symlink in private runtime directory")
                p.mkdir(mode=0o700, exist_ok=True)
            receipt = receipts / f"{gid}.json"
            run_dir = runs / gid
            require(not receipt.exists() and not run_dir.exists(), "Grant already consumed or run exists")
            # Unfinished/uncertain previous run blocks work until explicitly reconciled.
            check_prior_receipts(grant, receipts)
            base = {"schema_version": 1, "grant_id": gid, "stage": grant["stage"],
                    "policy_sha256": digest, "started_utc": stamp(), "state": "consumed",
                    "reservation_upper_pp": grant["max_stage_quota_pp"],
                    "accounting_mode":mode,
                    "usage_snapshot_age_seconds": (round((now()-timestamp(grant, "usage_observed_utc")).total_seconds(),3)
                                                   if mode == "manual_snapshot" else None),
                    "usage_snapshot_mode": ("manual_estimate_not_live_telemetry" if mode == "manual_snapshot" else "UNAVAILABLE"),
                    "reserve_verification": ("ESTIMATED_FROM_SNAPSHOT" if mode == "manual_snapshot" else "NOT_VERIFIABLE")}
            # Consume before launch; never auto-release an ambiguous reservation.
            with receipt.open("x", encoding="utf-8") as f:
                json.dump(base, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            run_dir.mkdir(mode=0o700)
            command = [
                sys.executable, str(ROOT / "pilot/Cloud_Runtime_Quota_Pilot.py"), "run",
                "--backend", stage["backend"], "--run-dir", str(run_dir),
                "--duration-seconds", str(stage["numeric_seconds"]),
                "--threads", str(stage["threads"]), "--rss-limit-mib", str(policy["execution"]["max_rss_mib"]),
                "--min-free-mib", str(policy["execution"]["min_free_mib"]),
                "--heartbeat-every", "5" if stage["backend"] == "stdlib" else "30",
                "--checkpoint-every", "5" if stage["backend"] == "stdlib" else "60",
            ]
            if stage.get("kind") == "recovery":
                command = [sys.executable, str(ROOT / "pilot/recovery_trial.py"),
                           "--backend", stage["backend"], "--run-dir", str(run_dir),
                           "--duration-seconds", str(stage["numeric_seconds"]),
                           "--threads", str(stage["threads"]), "--rss-limit-mib",
                           str(policy["execution"]["max_rss_mib"]), "--min-free-mib",
                           str(policy["execution"]["min_free_mib"])]
            # Never infer completion from a process that has no valid final summary.
            result = supervise(command, run_dir / "supervisor.log",
                               grant["max_wall_seconds"], policy["execution"]["termination_grace_seconds"])
            summary = None
            if (run_dir / "summary.json").is_file():
                try:
                    summary = read_json(run_dir / "summary.json")
                except (ValueError, OSError):
                    pass
            done = (result["reason"] == "child_exit" and result["child_exit_code"] == 0
                    and isinstance(summary, dict) and summary.get("status") == "completed"
                    and summary.get("step", 0) > 0 and summary.get("units", 0) > 0
                    and summary.get("elapsed_seconds", 0) >= stage["numeric_seconds"])
            if stage.get("kind") == "recovery" and done:
                try:
                    evidence = read_json(run_dir / "recovery_evidence.json")
                    done = evidence.get("status") == "PASS" and evidence.get("scope") == "same_vm_process_restart"
                except (ValueError, OSError):
                    done = False
            atomic_json(receipt, {**base, **result, "state": "finished", "finished_utc": stamp(),
                                  "numeric_status": summary.get("status") if isinstance(summary, dict) else None,
                                  "stage_workload_completed": done, "quota_reconciled": False})
            # Completion is workload-only. Quota and owner-reviewed gate are separate.
            print(json.dumps({"stage": grant["stage"], "workload_completed": done,
                              "reason": result["reason"], "child_exit_code": result["child_exit_code"],
                              "supervised_wall_seconds": result["supervised_wall_seconds"],
                              "quota_reconciled": False, "gate": "owner_review_required"}))
            return 0 if done else 2
    finally:
        os.umask(old_umask)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("status")
    for name in ("validate", "run"):
        s = sub.add_parser(name)
        s.add_argument("--grant", required=True)
    a = p.parse_args()
    try:
        if a.action == "status":
            policy, digest = load_policy()
            print(json.dumps({"phase": policy["phase"], "policy_sha256": digest,
                              "available_stages": list(policy["stages"]),
                              "recurrence": False, "grant_required": True, "quota_api": False,
                              "manual_snapshot_max_age_seconds": policy["accounting"].get("manual_snapshot_max_age_seconds"),
                              "manual_snapshot_headroom_pp": policy["accounting"].get("manual_snapshot_headroom_pp"),
                              "finite_unmetered":policy["accounting"].get("finite_unmetered",{}),
                              "ownership": "local_only_owner_nonoverlap_required"}, indent=2))
            return 0
        if a.action == "validate":
            _, _, _, stage = validated(a.grant)
            print(json.dumps({"valid": True, "backend": stage["backend"],
                              "numeric_seconds": stage["numeric_seconds"],
                              "note": "local validation only; does not reserve account quota or prove owner approval"}))
            return 0
        return execute(a.grant)
    except (Rejected, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "rejected_or_error", "reason": str(exc)[:300]}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
