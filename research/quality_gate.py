#!/usr/bin/env python3
"""Conservative INTERNAL evidence classification, not a scientific claim generator.

The future protected evaluator and append-only admission ledger must bind these
records to actual artifacts and freeze the manifest before execution. A JSON
self-report alone is not evidence. No network, LLM, quota or training calls.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

TRACKS = {"matched_tokens": "training_tokens", "matched_wall": "training_wall_seconds",
          "matched_compute": "estimated_training_flops", "matched_quality": "match_quality"}
FROZEN = ("protocol_sha256", "training_data_sha256", "evaluation_data_sha256",
          "tokenizer_sha256", "trainer_sha256", "evaluator_sha256", "environment_sha256")
CHECKS = ("causality", "finite_gradients", "no_data_leakage", "baseline_sanity",
          "independent_evaluation", "artifact_integrity", "protocol_compliance")


class Invalid(ValueError):
    pass


def need(test, message):
    if not test:
        raise Invalid(message)


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def digest(v):
    need(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) is not None,
         "Expected immutable SHA-256")
    return v


def manifest_digest(m):
    return hashlib.sha256(json.dumps(m, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def field_text(value, name):
    need(isinstance(value,str) and bool(value.strip()), f"Missing {name}")
    return value


def validate_manifest(m):
    need(isinstance(m,dict) and m.get("schema_version")==1, "Invalid manifest version")
    for k in ("hypothesis_id","mechanistic_rationale","falsifiable_prediction","claim_scope","nearest_prior_work"):
        field_text(m.get(k),k)
    need(m.get("baseline_id") != m.get("candidate_id"), "Candidate and baseline must differ")
    field_text(m.get("baseline_id"),"baseline_id"); field_text(m.get("candidate_id"),"candidate_id")
    digest(m.get("baseline_code_sha256")); digest(m.get("candidate_code_sha256"))
    for k in FROZEN: digest(m.get(k))
    need(m["training_data_sha256"] != m["evaluation_data_sha256"], "Training/evaluation identity must differ")
    need(m.get("phase") in ("screen","replication"),"Invalid phase")
    seeds=m.get("seeds")
    need(isinstance(seeds,list) and 1<=len(seeds)<=100 and all(type(s) is int and s>=0 for s in seeds)
         and len(set(seeds))==len(seeds),"Distinct preregistered seeds required")
    if m["phase"]=="replication":
        need(len(seeds)>=3,"At least three independent paired seeds for internal replication")
    track=m.get("track")
    need(track in TRACKS,"Unknown comparison track")
    match=m.get("match")
    need(isinstance(match,dict) and match.get("metric")==TRACKS[track],"Wrong match metric")
    target=match.get("target")
    tol=match.get("absolute_tolerance")
    need(finite(target) and target>0 and finite(tol) and 0<=tol<target,"Invalid matching target/tolerance")
    if track=="matched_tokens":
        need(type(target) is int and tol==0,"Matched-token cohort requires exact integer target")
    if track in ("matched_wall","matched_compute"):
        need(tol<=target*0.05,"Matching tolerance exceeds initial 5% policy")
    primary=m.get("primary")
    need(isinstance(primary,dict) and primary.get("direction") in ("higher","lower"),"Primary direction missing")
    field_text(primary.get("metric"),"primary metric")
    need(finite(primary.get("minimum_gain")) and primary["minimum_gain"]>0,
         "Preregister positive minimum meaningful improvement in metric units")
    guards=m.get("guards")
    need(isinstance(guards,list) and len(guards)>0,"Secondary quality guard required")
    names={primary["metric"]}
    for g in guards:
        need(isinstance(g,dict) and g.get("direction") in ("higher","lower"),"Invalid guard direction")
        name=field_text(g.get("metric"),"guard metric")
        need(name not in names,"Repeated primary/guard metric")
        names.add(name)
        need(finite(g.get("max_degradation")) and g["max_degradation"]>=0,"Invalid guard tolerance")
    need(m.get("decoder_test") in ("required","not_applicable"),"Decoder scope must be declared")
    if m["decoder_test"]=="not_applicable":
        field_text(m.get("decoder_test_rationale"),"decoder test rationale")
    return manifest_digest(m)


def improvement(a,b,direction):
    return (b-a) if direction=="higher" else (a-b)


def classify(manifest, rows):
    """Never promotes missing, incomparable, failed or cherry-picked observations."""
    try:
        freeze=validate_manifest(manifest)
        need(isinstance(rows,list),"Run records must be an array")
        expected={(seed,role) for seed in manifest["seeds"] for role in ("baseline","candidate")}
        records={}
        runids=set()
        for r in rows:
            need(isinstance(r,dict),"Invalid run record")
            rid=field_text(r.get("run_id"),"run_id")
            need(rid not in runids,"Duplicate run ID")
            runids.add(rid)
            need(type(r.get("seed")) is int,"Invalid run seed")
            key=(r["seed"],r.get("role"))
            need(key in expected and key not in records,"Unexpected or duplicate seed/role; no subset selection")
            records[key]=r
            need(r.get("preregistration_sha256")==freeze,"Manifest hash mismatch")
            for k in FROZEN: need(r.get(k)==manifest[k], f"Incomparable {k}")
            role=r["role"]
            need(r.get("architecture_id")==manifest[role+"_id"] and
                 r.get("code_sha256")==manifest[role+"_code_sha256"],"Architecture identity mismatch")
            digest(r.get("evidence_sha256"))
            need(r.get("status") in ("completed","failed","interrupted"),"Unknown run status")
            if r["status"]!="completed": continue
            checks=r.get("checks")
            need(isinstance(checks,dict) and all(checks.get(k) is True for k in CHECKS),
                 "Protected integrity/evaluation check absent or failed")
            if manifest["decoder_test"]=="required":
                need(checks.get("decode_equivalence") is True,"Decoder equivalence not verified")
            metrics=r.get("metrics")
            need(isinstance(metrics,dict),"Missing independent metrics")
            match=manifest["match"]
            for k in {manifest["primary"]["metric"],match["metric"]}|{g["metric"] for g in manifest["guards"]}:
                need(finite(metrics.get(k)),f"Missing/non-finite metric: {k}")
            matched=metrics[match["metric"]]
            if manifest["track"]=="matched_tokens":
                need(type(matched) is int,"Training-token cardinality not exact")
            need(abs(matched-match["target"])<=match["absolute_tolerance"]+1e-12,
                 "Measured matching constraint failed")
        missing=expected-set(records)
        failed=[r["run_id"] for r in rows if r["status"]!="completed"]
        if missing or failed:
            return {"classification":"INCOMPLETE","missing_pairs":len(missing),"failed_runs":failed,
                    "promotion_allowed":False,"publication_allowed":False}
        primary=manifest["primary"]; results=[]
        for seed in manifest["seeds"]:
            a,b=[records[(seed,r)]["metrics"] for r in ("baseline","candidate")]
            gain=improvement(a[primary["metric"]],b[primary["metric"]],primary["direction"])
            guards={g["metric"]:improvement(a[g["metric"]],b[g["metric"]],g["direction"]) for g in manifest["guards"]}
            need(finite(gain) and all(finite(x) for x in guards.values()),"Non-finite paired effect")
            passed=gain>=primary["minimum_gain"] and all(guards[g["metric"]]>=-g["max_degradation"] for g in manifest["guards"])
            results.append({"seed":seed,"primary_gain":gain,"guard_changes":guards,"meets_thresholds":passed})
        all_pass=all(r["meets_thresholds"] for r in results)
        classification=("SCREEN_PROMISING" if manifest["phase"]=="screen" else "REPLICATED_DIRECTIONAL") if all_pass else "MIXED_OR_NEGATIVE"
        return {"classification":classification,"paired_seeds":len(results),"paired_results":results,
                "promotion_allowed":all_pass and manifest["phase"]=="replication",
                "publication_allowed":False,
                "warning":"Internal manifest-level evidence only; independent artifact verification, uncertainty, ablations, scale and claim review still required."}
    except (Invalid, ValueError, TypeError, KeyError) as e:
        return {"classification":"INVALID","reason":str(e),"promotion_allowed":False,"publication_allowed":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",required=True)
    p.add_argument("--records",required=True)
    a=p.parse_args()
    try:
        result=classify(json.loads(Path(a.manifest).read_text()),json.loads(Path(a.records).read_text()))
        print(json.dumps(result,indent=2,allow_nan=False))
        return 0 if result["classification"] not in ("INVALID","INCOMPLETE") else 2
    except (OSError,ValueError) as e:
        print(json.dumps({"classification":"INVALID","reason":str(e),"promotion_allowed":False,"publication_allowed":False}))
        return 2

if __name__=="__main__": sys.exit(main())
