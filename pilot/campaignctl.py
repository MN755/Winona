#!/usr/bin/env python3
"""One finite same-host campaign; no LLM calls, scheduler or grant self-approval."""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import pilotctl as ctl


def check_envelope(env, policy, digest, current=None):
    t = current or ctl.now()
    ctl.require(isinstance(env, dict) and env.get("schema_version") == 1, "Invalid campaign schema")
    cid = ctl.text_field(env, "campaign_id")
    ctl.require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", cid) is not None, "Invalid campaign ID")
    ctl.require(env.get("approved_by_owner") is True and env.get("delegate_local_pass_verification") is True,
                "Explicit finite owner authorization and delegated verification required")
    ctl.text_field(env, "approval_ref")
    ctl.require(env.get("policy_sha256") == digest, "Campaign policy digest mismatch")
    ctl.require(env.get("nonoverlap_verified") is True, "Single-task ownership not confirmed")
    ctl.require(type(env.get("max_agent_sessions")) is int and env["max_agent_sessions"] == 1,
                "One task only")
    ctl.require(type(env.get("paid_spend_allowed_usd")) in (int, float)
                and env["paid_spend_allowed_usd"] == 0, "No paid spend")
    ctl.require(env.get("speed") == "standard", "Standard speed required")
    ctl.text_field(env, "model")
    ctl.text_field(env, "effort")
    issued, expires = ctl.timestamp(env, "issued_utc"), ctl.timestamp(env, "expires_utc")
    observed, reset = ctl.timestamp(env, "usage_observed_utc"), ctl.timestamp(env, "usage_reset_utc")
    ctl.require(issued <= t < expires and 0 <= (t-observed).total_seconds(), "Invalid issuance or snapshot")
    cap = ctl.number(env, "pilot_cap_pp", 0.000001, 100)
    spent = ctl.number(env, "pilot_spent_upper_pp", 0, 100)
    reserve = ctl.number(env, "global_reserve_pp", 0, 100)
    remaining = ctl.number(env, "global_remaining_pp", 0, 100)
    stages = env.get("stages")
    ctl.require(isinstance(stages, list) and 1 <= len(stages) <= len(policy["stages"]), "Finite stages required")
    seen, total_wall, total_pp = set(), 0, 0.0
    for row in stages:
        ctl.require(isinstance(row, dict), "Invalid stage")
        sid = ctl.text_field(row, "stage")
        ctl.require(sid in policy["stages"] and sid not in seen, "Unsupported or duplicate stage")
        stage = policy["stages"][sid]
        wall = ctl.number(row, "max_wall_seconds", stage["numeric_seconds"] + policy["execution"]["termination_grace_seconds"],
                          stage["wall_ceiling_seconds"], integer=True)
        total_wall += wall
        total_pp += ctl.number(row, "quota_reservation_pp", 0.000001, 100)
        seen.add(sid)
    # Require the entire worst-case numerical sequence to fit before admission.
    end = t + dt.timedelta(seconds=total_wall)
    ctl.require(end <= expires and end < reset, "Full campaign would exceed expiry or quota reset")
    max_age = policy["accounting"].get("manual_snapshot_max_age_seconds", ctl.MAX_USAGE_AGE_SECONDS)
    ctl.require((end-observed).total_seconds() <= max_age, "Snapshot too old for full campaign deadline")
    margin = policy["accounting"].get("manual_snapshot_headroom_pp", ctl.MANUAL_SNAPSHOT_HEADROOM_PP)
    ctl.require(spent + total_pp <= cap + 1e-9, "Campaign would exceed cumulative pilot cap")
    ctl.require(remaining - spent - total_pp - margin >= reserve - 1e-9, "Insufficient conservative reserve")
    return total_pp, total_wall


def verified_local(private, policy):
    """Only objectively completed, zero-exit local work qualifies for delegated pass.
    Old reservations remain charged; no actual account usage inferred.
    """
    receipts = private / "receipts"
    reviews, stages, charged = {}, {}, 0.0
    for p in sorted(receipts.glob("*.json")):
        r = ctl.read_json(p)
        gid = ctl.text_field(r, "grant_id")
        sid = r.get("stage")
        ctl.require(p.stem == gid and sid in policy["stages"], "Unrecognized prior receipt")
        ctl.require(r.get("state") == "finished" and r.get("reason") == "child_exit"
                    and r.get("child_exit_code") == 0 and r.get("stage_workload_completed") is True,
                    "Prior workload failed or cleanup uncertain; stop for reconciliation")
        summary_path = private / "runs" / gid / "summary.json"
        summary = ctl.read_json(summary_path)
        stage = policy["stages"][sid]
        ctl.require(summary.get("status") == "completed" and summary.get("elapsed_seconds", 0) >= stage["numeric_seconds"]
                    and summary.get("step", 0) > 0 and summary.get("units", 0) > 0,
                    "Prior receipt lacks successful numerical evidence")
        config = ctl.read_json(summary_path.parent / "config.json").get("config")
        ctl.require(isinstance(config, dict), "Prior configuration missing")
        checksum = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        ctl.require(checksum == summary.get("config_sha256") and config.get("duration_seconds") == stage["numeric_seconds"]
                    and config.get("threads") == stage["threads"] and
                    isinstance(config.get("identity"), dict) and config["identity"].get("backend") == stage["backend"],
                    "Prior configuration or identity mismatch")
        checkpoint = summary_path.parent / ("checkpoint.pt" if stage["backend"] == "torch" else "checkpoint.json")
        ctl.require(checkpoint.is_file() and checkpoint.stat().st_size > 0, "Prior checkpoint missing")
        if stage.get("kind") == "recovery":
            evidence = ctl.read_json(summary_path.parent / "recovery_evidence.json")
            ctl.require(evidence.get("status") == "PASS" and evidence.get("scope") == "same_vm_process_restart",
                        "Recovery evidence missing")
        ref = str(p.relative_to(private))
        reviews[gid] = {"cleanup_verified": True, "usage_reconciled": False, "evidence_ref": ref}
        stages[sid] = {"decision": "PASS", "evidence_ref": ref}
        charged += ctl.number(r, "reservation_upper_pp", 0, 100)
    return reviews, stages, charged


def derive(env, row, index, policy, digest, reviews, evidence, spent, current=None):
    t = current or ctl.now()
    stage = policy["stages"][row["stage"]]
    grant = {k:env[k] for k in ("schema_version", "approved_by_owner", "approval_ref",
             "model", "effort", "speed", "nonoverlap_verified", "paid_spend_allowed_usd",
             "max_agent_sessions", "pilot_cap_pp", "global_reserve_pp", "global_remaining_pp",
             "usage_observed_utc", "usage_reset_utc")}
    grant.update({"grant_id": f'{env["campaign_id"]}-{index:02}', "stage": row["stage"],
                  "policy_sha256": digest, "issued_utc": t.isoformat(), "expires_utc": env["expires_utc"],
                  "max_wall_seconds":row["max_wall_seconds"], "max_numeric_seconds":stage["numeric_seconds"],
                  "max_jobs":1,"max_stage_quota_pp":row["quota_reservation_pp"],"pilot_spent_upper_pp":spent,
                  "prior_receipt_reviews":reviews,"prerequisite_evidence":evidence})
    ctl.validate(grant, policy, digest, t)
    return grant


def load(path):
    p = Path(path).resolve()
    expected = ctl.PRIVATE / "campaigns"
    ctl.require(expected.resolve() == expected and p.is_relative_to(expected) and p.is_file()
                and p.stat().st_size <= 65536, "Campaign must be a private JSON file")
    env = ctl.read_json(p)
    policy, digest = ctl.load_policy()
    bounds = check_envelope(env, policy, digest)
    return env, policy, digest, bounds


def run(path):
    old_umask = os.umask(0o077)
    try:
        return _run(path)
    finally:
        os.umask(old_umask)


def _run(path):
    ctl.require(not ctl.PRIVATE.is_symlink(), "Unsafe private path")
    env, policy, digest, bounds = load(path)
    private = ctl.PRIVATE
    with (private / "campaign.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        journals = private / "campaign-journals"
        grants = private / "grants"
        for p in (journals, grants):
            ctl.require(not p.is_symlink(), "Unsafe private directory")
            p.mkdir(exist_ok=True, mode=0o700)
        journal = journals / (env["campaign_id"] + ".json")
        ctl.require(not journal.exists(), "Campaign ID already used; no automatic replay")
        for old in journals.glob("*.json"):
            ctl.require(ctl.read_json(old).get("state") == "finished", "Unresolved prior campaign; verify termination")
        reviews, evidence, charged = verified_local(private, policy)
        ctl.require(env["pilot_spent_upper_pp"] + 1e-9 >= charged, "Prior reservations not carried forward")
        # Verify entire dependency chain before consuming the envelope.
        available = set(evidence)
        for row in env["stages"]:
            ctl.require(row["stage"] not in available, "Stage already completed; no automatic duplicate")
            ctl.require(set(policy["stages"][row["stage"]]["requires"]) <= available, "Prerequisite missing")
            available.add(row["stage"])
        state = {"campaign_id":env["campaign_id"],"state":"running","started_utc":ctl.stamp(),
                 "envelope_sha256": hashlib.sha256(json.dumps(env,sort_keys=True).encode()).hexdigest(),
                 "planned_reservation_pp":bounds[0],"stage_receipts":[],"quota_measured":False}
        ctl.atomic_json(journal, state)
        spent = env["pilot_spent_upper_pp"]
        outcome = "PASS"
        try:
            for i,row in enumerate(env["stages"],1):
                if (private / "STOP").exists():
                    raise ctl.Rejected("Owner STOP marker")
                reviews, evidence, charged = verified_local(private, policy)
                ctl.require(spent + 1e-9 >= charged, "Unplanned concurrent receipt")
                g = derive(env,row,i,policy,digest,reviews,evidence,spent)
                grant_path = grants / (g["grant_id"]+".json")
                ctl.require(not grant_path.exists(), "Grant ID already used")
                ctl.atomic_json(grant_path,g)
                # Same task/process; existing launcher independently checks authority and one-job lock.
                rc = ctl.execute(grant_path)
                spent += row["quota_reservation_pp"]
                state["stage_receipts"].append({"stage":row["stage"],"grant_id":g["grant_id"],"exit":rc})
                ctl.atomic_json(journal,state)
                if rc != 0:
                    outcome = "BLOCKED"
                    break
        except (ValueError, OSError, KeyError) as e:
            outcome = "BLOCKED"
            state["error"] = str(e)[:300]
        state.update({"state":"finished","outcome":outcome,"finished_utc":ctl.stamp(),
                      "actual_quota":"UNMEASURED","cumulative_reserved_pp":spent})
        ctl.atomic_json(journal,state)
        print(json.dumps({"campaign":env["campaign_id"],"outcome":outcome,"stages_completed":sum(r["exit"] == 0 for r in state["stage_receipts"]),
                          "quota":"UNMEASURED","next":"boundary reached; no automatic recurrence"}))
        return 0 if outcome == "PASS" else 2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["validate", "run"])
    p.add_argument("--campaign", required=True)
    a = p.parse_args()
    try:
        if a.action == "validate":
            _,_,_,bounds = load(a.campaign)
            print(json.dumps({"valid":True,"reserved_pp":bounds[0],"wall_ceiling_seconds":bounds[1]}))
            return 0
        return run(a.campaign)
    except (OSError, ValueError, KeyError) as e:
        print(json.dumps({"status":"blocked","reason":str(e)[:300]}),file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
