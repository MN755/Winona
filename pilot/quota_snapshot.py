#!/usr/bin/env python3
"""Normalize an already-authorized Codex App Server rateLimits/read response.

This is a response adapter only, not an API client. Never search credentials,
start nested Codex, or contact private endpoints. Absence means UNAVAILABLE.
"""
import argparse
import datetime as dt
import json
import math
from pathlib import Path
import sys


def normalize(response, observed_utc, limit_id):
    observed = dt.datetime.fromisoformat(observed_utc.replace("Z", "+00:00"))
    if observed.utcoffset() != dt.timedelta(0):
        raise ValueError("Observation must be UTC")
    result = response.get("result")
    if not isinstance(result, dict):
        raise ValueError("No supported rate limits result")
    buckets = result.get("rateLimitsByLimitId")
    if isinstance(buckets, dict):
        bucket = buckets.get(limit_id)
    else:
        bucket = result.get("rateLimits")
    if not isinstance(bucket, dict) or bucket.get("limitId") != limit_id:
        raise ValueError("Explicitly confirmed quota bucket is unavailable")
    if bucket.get("rateLimitReachedType"):
        raise ValueError("Provider reported a limit; stop")
    weekly = [w for w in (bucket.get("primary"), bucket.get("secondary"))
              if isinstance(w, dict) and w.get("windowDurationMins") == 10080]
    if len(weekly) != 1:
        raise ValueError("Exactly one weekly quota window required")
    w = weekly[0]
    used, reset = w.get("usedPercent"), w.get("resetsAt")
    if type(used) not in (int, float) or not math.isfinite(used) or not 0 <= used <= 100:
        raise ValueError("Usage unavailable or invalid")
    if type(reset) not in (int, float) or not math.isfinite(reset):
        raise ValueError("Reset unavailable")
    resets = dt.datetime.fromtimestamp(reset, tz=dt.timezone.utc)
    if not observed < resets <= observed + dt.timedelta(days=7, minutes=1):
        raise ValueError("Weekly reset inconsistent with observation")
    return {"source":"documented_app_server_response","source_limit_id":limit_id,
            "usage_observed_utc":observed.isoformat(),"usage_reset_utc":resets.isoformat(),
            "global_remaining_pp":100-used,"note":"Account/shared reading, not per-task attribution"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--file",required=True)
    p.add_argument("--observed-utc",required=True)
    p.add_argument("--limit-id",required=True,help="Use only a bucket confirmed to represent the shared weekly quota")
    a=p.parse_args()
    try:
        print(json.dumps(normalize(json.loads(Path(a.file).read_text()),a.observed_utc,a.limit_id)))
        return 0
    except (ValueError, OSError, OverflowError, TypeError) as e:
        print(json.dumps({"status":"UNAVAILABLE","reason":str(e)[:250]}),file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
