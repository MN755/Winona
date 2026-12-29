#!/usr/bin/env python3
"""One supervised, deliberately interrupted workload; resume exact own checkpoint.

Child processes inherit the outer supervisor process group. No detached work.
This tests same-VM process recovery, not restoration by the cloud provider.
"""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

import pilotctl as ctl


def run_trial(root, backend, numeric, threads, rss, disk, interrupt_after=10):
    root = Path(root)
    root.mkdir(exist_ok=True, parents=True)
    if (root / "events.jsonl").exists() or (root / "STOP").exists():
        raise ValueError("Recovery trial needs a new run directory")
    if not 2 <= interrupt_after < numeric - 2:
        raise ValueError("Invalid intentional interruption threshold")
    cmd = [sys.executable, str(Path(__file__).with_name("Cloud_Runtime_Quota_Pilot.py")),
           "run", "--backend", backend, "--duration-seconds", str(numeric), "--threads", str(threads),
           "--run-dir", str(root), "--rss-limit-mib", str(rss), "--min-free-mib", str(disk),
           "--heartbeat-every", "2", "--checkpoint-every", "2"]
    progress = root / "progress.json"
    checkpoint = root / ("checkpoint.pt" if backend == "torch" else "checkpoint.json")
    proc = None
    try:
        with (root / "interrupt.log").open("xb") as out:
            proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + min(120, numeric + 45)
            while proc.poll() is None and time.monotonic() < deadline:
                if progress.is_file() and checkpoint.is_file():
                    state = ctl.read_json(progress)
                    if state["elapsed_seconds"] >= interrupt_after:
                        proc.send_signal(signal.SIGTERM)
                        break
                time.sleep(0.05)
            else:
                raise RuntimeError("No checkpoint reached before interruption deadline")
            try:
                rc = proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
                raise RuntimeError("Interrupted worker failed graceful exit") from None
            first = ctl.read_json(root / "summary.json")
            if not (rc == 2 and first.get("status") == "interrupted"
                    and 0 < first["elapsed_seconds"] < numeric and first["step"] > 0
                    and first["units"] > 0 and checkpoint.is_file()):
                raise RuntimeError("No valid interrupted receipt")
        saved_hash = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
        ctl.atomic_json(root / "interrupted_summary.json", first)
        # A new process, same run ID, seed, config, duration and local checkpoint.
        with (root / "resume.log").open("xb") as out:
            proc = subprocess.Popen(cmd + ["--resume"], stdout=out, stderr=subprocess.STDOUT)
            rc = proc.wait(timeout=numeric + 45)
        final = ctl.read_json(root / "summary.json")
        events = [json.loads(s) for s in (root / "events.jsonl").read_text().splitlines()]
        resumed = [e for e in events if e.get("event") == "resumed"]
        ok = (rc == 0 and final.get("status") == "completed" and len(resumed) == 1
              and final["config_sha256"] == first["config_sha256"] == resumed[0]["config_sha256"]
              and all(resumed[0][k] == first[k] for k in ("step", "units", "elapsed_seconds"))
              and final["elapsed_seconds"] >= numeric and final["step"] > first["step"]
              and final["units"] > first["units"])
        evidence = {"status": "PASS" if ok else "FAIL", "scope": "same_vm_process_restart",
                    "initial_checkpoint_sha256": saved_hash,
                    "final_checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                    "interrupted_step": first["step"], "resumed_step": resumed[0]["step"] if resumed else None,
                    "final_step": final["step"], "config_sha256": final["config_sha256"],
                    "fresh_task_restore": "NOT_TESTED"}
        ctl.atomic_json(root / "recovery_evidence.json", evidence)
        print(json.dumps(evidence))
        return 0 if ok else 2
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-dir", required=True)
    p.add_argument("--backend", choices=["torch", "stdlib"], required=True)
    p.add_argument("--duration-seconds", type=int, required=True)
    p.add_argument("--threads", type=int, required=True)
    p.add_argument("--rss-limit-mib", type=int, required=True)
    p.add_argument("--min-free-mib", type=int, required=True)
    p.add_argument("--interrupt-after", type=int, default=10)
    a = p.parse_args()
    return run_trial(a.run_dir, a.backend, a.duration_seconds, a.threads,
                     a.rss_limit_mib, a.min_free_mib, a.interrupt_after)


if __name__ == "__main__":
    sys.exit(main())
