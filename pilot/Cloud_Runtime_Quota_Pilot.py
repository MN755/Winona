#!/usr/bin/env python3
"""Bounded single-process CPU training and cloud-liveness pilot.

No cloud APIs, agent spawning, network calls, quota resets, or keepalive tricks.
Use with an authorized Codex Cloud task. See the outline (§4.6) for quota
measurements, staged runtime caps, and acceptance criteria. Python 3.10+.
Torch path: install a pinned CPU PyTorch build in the approved environment.
Stdlib backend tests the runner itself, not realistic transformer throughput.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import resource
import shutil
import signal
import subprocess
import sys
import time

MAX_SECONDS = 12 * 60 * 60
STOP = False


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def atomic_json(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(value, f, sort_keys=True, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def emit(path, event, **fields):
    record = {"event": event, "utc": utc(), **fields}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def peak_rss_mib():
    # Linux reports ru_maxrss in KiB; macOS in bytes.
    n = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return n / (1024 * 1024 if sys.platform == "darwin" else 1024)


def effective_cpus():
    try:
        n = len(os.sched_getaffinity(0))
    except AttributeError:
        n = os.cpu_count() or 1
    quota = read("/sys/fs/cgroup/cpu.max")
    if quota:
        q, p = quota.split()
        if q != "max":
            n = min(n, float(q) / float(p))
    return n


def probe(path="."):
    try:
        gpu = subprocess.run(["nvidia-smi", "-L"], capture_output=True,
                             text=True, timeout=5, check=False)
        gpu_result = gpu.stdout.strip() if gpu.returncode == 0 else "not available"
    except (OSError, subprocess.TimeoutExpired):
        gpu_result = "not available"
    meminfo = read("/proc/meminfo")
    cpuinfo = read("/proc/cpuinfo")
    model = next((line.split(":", 1)[1].strip() for line in (cpuinfo or "").splitlines()
                  if line.startswith("model name") and ":" in line), platform.processor())
    return {
        "utc": utc(), "python": sys.version.split()[0],
        "platform": platform.platform(), "cpu_model": model,
        "logical_cpu_count": os.cpu_count(), "effective_cpus": effective_cpus(),
        "cpu_max": read("/sys/fs/cgroup/cpu.max"),
        "memory_max": read("/sys/fs/cgroup/memory.max"),
        "memory_current": read("/sys/fs/cgroup/memory.current"),
        "meminfo": "\n".join((meminfo or "").splitlines()[:4]),
        "free_disk_mib": round(shutil.disk_usage(path).free / 2**20, 2),
        "gpu_enumeration": gpu_result,
    }


def handler(*_):
    global STOP
    STOP = True


class PythonBackend:
    """Small actual SGD training task for smoke tests; single-threaded."""
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.weights = [self.rng.uniform(-0.1, 0.1) for _ in range(64)]

    def step(self):
        loss = 0.0
        for _ in range(64):
            x = [self.rng.uniform(-1, 1) for _ in self.weights]
            y = 1.0 if sum(x[:8]) > 0 else 0.0
            z = sum(a*b for a, b in zip(self.weights, x))
            p = 1 / (1 + math.exp(-max(-60, min(60, z))))
            loss -= y*math.log(max(p, 1e-12))+(1-y)*math.log(max(1-p, 1e-12))
            self.weights = [w - 0.02*(p-y)*v for w, v in zip(self.weights, x)]
        return loss/64, 64

    def save(self, path, metadata):
        atomic_json(path, {**metadata, "weights": self.weights, "rng": self.rng.getstate()})

    def load(self, path):
        state = json.loads(path.read_text())
        self.weights = state.pop("weights")
        rng = state.pop("rng")
        self.rng.setstate((rng[0], tuple(rng[1]), rng[2]))
        return state

    @property
    def identity(self):
        return {"backend": "stdlib", "units": "samples", "parameters": len(self.weights)}


class TorchBackend:
    """Tiny causal LM on synthetic tokens; real forward/backward/AdamW steps.
    This workload measures execution, not language-model scientific quality.
    """
    def __init__(self, seed, threads):
        import torch
        from torch import nn
        self.torch = torch
        torch.set_num_threads(threads)
        torch.set_num_interop_threads(1)
        torch.manual_seed(seed)
        self.generator = torch.Generator(device="cpu").manual_seed(seed + 1)
        vocab, width, seq = 256, 128, 128
        class LM(nn.Module):
            def __init__(self):
                super().__init__()
                self.tok = nn.Embedding(vocab, width)
                self.pos = nn.Embedding(seq, width)
                layer = nn.TransformerEncoderLayer(width, 4, 4*width,
                            dropout=0.0, batch_first=True, norm_first=True)
                self.blocks = nn.TransformerEncoder(layer, 2, enable_nested_tensor=False)
                self.norm = nn.LayerNorm(width)
                self.head = nn.Linear(width, vocab, bias=False)
            def forward(self, ids):
                t = ids.shape[1]
                h = self.tok(ids) + self.pos(torch.arange(t))
                mask = torch.ones(t, t, dtype=torch.bool).triu(diagonal=1)
                return self.head(self.norm(self.blocks(h, mask=mask)))
        self.model = LM()
        self.opt = torch.optim.AdamW(self.model.parameters(), lr=0.001)
        self.batch = 8
        self.seq = seq

    def step(self):
        t = self.torch
        # Learn a simple deterministic pattern with variable starting tokens.
        start = t.randint(0, 256, (self.batch, 1), generator=self.generator)
        row = (start+t.arange(self.seq+1)) % 256
        logits = self.model(row[:, :-1])
        loss = t.nn.functional.cross_entropy(logits.reshape(-1, 256), row[:, 1:].reshape(-1))
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        self.opt.step()
        return float(loss.detach()), self.batch*self.seq

    def save(self, path, metadata):
        tmp = path.with_suffix(path.suffix + ".tmp")
        self.torch.save({"metadata": metadata, "model": self.model.state_dict(),
                         "optimizer": self.opt.state_dict(),
                         "generator": self.generator.get_state(),
                         "torch_rng": self.torch.get_rng_state()}, tmp)
        with tmp.open("rb+") as f:
            os.fsync(f.fileno())
        os.replace(tmp, path)

    def load(self, path):
        # Load only our own trusted local artifact, using restricted loading.
        s = self.torch.load(path, map_location="cpu", weights_only=True)
        self.model.load_state_dict(s["model"])
        self.opt.load_state_dict(s["optimizer"])
        self.generator.set_state(s["generator"])
        self.torch.set_rng_state(s["torch_rng"])
        return s["metadata"]

    @property
    def identity(self):
        return {"backend": "torch", "torch_version": str(self.torch.__version__),
                "units": "tokens", "parameters": sum(p.numel() for p in self.model.parameters()),
                "batch": self.batch, "context_length": self.seq}


def run(args):
    import fcntl  # supported target is Linux Codex Cloud
    global STOP
    STOP = False
    setup_started = time.monotonic()
    root = Path(args.run_dir)
    root.mkdir(parents=True, exist_ok=True)
    if (root / "STOP").exists():
        raise SystemExit("STOP marker present; remove it explicitly to resume.")
    with (root / "run.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("A process already owns this run directory.")
        if args.threads > effective_cpus() and args.backend == "torch":
            raise SystemExit("Requested threads exceed effective CPU allocation.")
        if shutil.disk_usage(root).free / 2**20 < args.min_free_mib:
            raise SystemExit("Insufficient free disk.")
        if args.backend == "torch":
            os.environ["OMP_NUM_THREADS"] = str(args.threads)
            os.environ["MKL_NUM_THREADS"] = str(args.threads)
            try:
                model = TorchBackend(args.seed, args.threads)
            except ImportError:
                raise SystemExit("PyTorch unavailable; install an approved CPU build or use stdlib for a runner smoke test.")
        else:
            model = PythonBackend(args.seed)

        config = {"identity": model.identity, "seed": args.seed, "threads": args.threads,
                  "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  "duration_seconds": args.duration_seconds, "rss_limit_mib": args.rss_limit_mib,
                  "min_free_mib": args.min_free_mib, "checkpoint_every": args.checkpoint_every,
                  "heartbeat_every": args.heartbeat_every}
        config_hash = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        events = root / "events.jsonl"
        ckpt = root / ("checkpoint.pt" if args.backend == "torch" else "checkpoint.json")
        meta = {"config_sha256": config_hash, "step": 0, "units": 0, "elapsed_seconds": 0.0,
                "loss": None, "step_seconds": 0.0}
        if args.resume:
            if not ckpt.exists():
                raise SystemExit("No checkpoint to resume.")
            saved_config = json.loads((root / "config.json").read_text())["config"]
            if saved_config != config:
                raise SystemExit("Saved configuration mismatch before checkpoint load.")
            meta = model.load(ckpt)
            if meta["config_sha256"] != config_hash:
                raise SystemExit("Checkpoint configuration mismatch.")
        elif ckpt.exists() or events.exists():
            raise SystemExit("Use a new directory or explicitly --resume.")
        original = root / "config.json"
        if not original.exists():
            atomic_json(original, {"config": config, "probe": probe(root)})
        signal.signal(signal.SIGTERM, handler)
        signal.signal(signal.SIGINT, handler)
        start = time.monotonic()
        session_setup_seconds = start-setup_started
        session_checkpoint_seconds = 0.0
        initial = meta["elapsed_seconds"]
        last_checkpoint = start
        last_event = start
        emit(events, "resumed" if args.resume else "started", **meta)
        status = "completed"
        error = None

        def elapsed():
            return initial + time.monotonic()-start

        def save():
            nonlocal session_checkpoint_seconds
            checkpoint_started = time.monotonic()
            meta["elapsed_seconds"] = elapsed()
            model.save(ckpt, meta)
            atomic_json(root / "progress.json", {**meta, "utc": utc(),
                        "peak_rss_mib": peak_rss_mib()})
            session_checkpoint_seconds += time.monotonic()-checkpoint_started

        try:
            while elapsed() < args.duration_seconds:
                if STOP or (root / "STOP").exists():
                    status = "interrupted"
                    break
                if peak_rss_mib() > args.rss_limit_mib:
                    status = "rss_limit"
                    break
                if shutil.disk_usage(root).free / 2**20 < args.min_free_mib:
                    status = "disk_reserve"
                    break
                step_started = time.monotonic()
                loss, units = model.step()
                meta["step_seconds"] += time.monotonic()-step_started
                if not math.isfinite(loss):
                    status = "nonfinite_loss"
                    break
                meta["step"] += 1
                meta["units"] += units
                meta["loss"] = loss
                now = time.monotonic()
                if now-last_event >= args.heartbeat_every:
                    emit(events, "heartbeat", step=meta["step"], units=meta["units"],
                         elapsed_seconds=elapsed(), loss=loss, peak_rss_mib=peak_rss_mib())
                    last_event = now
                if now-last_checkpoint >= args.checkpoint_every:
                    save()
                    last_checkpoint = now
            # A resumed run may already be finished; this never resets its time cap.
            meta["elapsed_seconds"] = elapsed()
            if status not in ("rss_limit", "disk_reserve", "nonfinite_loss"):
                save()
        except Exception as exc:
            status = "failed"
            error = f"{type(exc).__name__}: {str(exc)[:300]}"
        result = {"status": status, **meta, "utc": utc(), "identity": model.identity,
                  "session_setup_seconds": session_setup_seconds,
                  "session_checkpoint_seconds": session_checkpoint_seconds,
                  "session_wall_seconds": time.monotonic()-setup_started,
                  "observed_cumulative_wall_seconds": elapsed(),
                  "peak_rss_mib": peak_rss_mib(), "units_per_second":
                  meta["units"]/max(meta["elapsed_seconds"], 1e-9),
                  "units_per_step_second": meta["units"]/max(meta["step_seconds"], 1e-9),
                  "error": error}
        atomic_json(root / "summary.json", result)
        emit(events, "ended", **result)
        print(json.dumps(result, sort_keys=True))
        return 0 if status == "completed" else 2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="command", required=True)
    subs.add_parser("probe", help="Read hardware and quota-independent resource metadata.")
    a = subs.add_parser("run", help="Execute a bounded CPU training workload.")
    a.add_argument("--backend", choices=["torch", "stdlib"], default="torch")
    a.add_argument("--run-dir", required=True)
    a.add_argument("--duration-seconds", required=True, type=int)
    a.add_argument("--threads", type=int, default=2)
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--heartbeat-every", type=int, default=30)
    a.add_argument("--checkpoint-every", type=int, default=60)
    a.add_argument("--rss-limit-mib", type=int, default=10240)
    a.add_argument("--min-free-mib", type=int, default=5120)
    a.add_argument("--resume", action="store_true")
    args = p.parse_args()
    if args.command == "probe":
        print(json.dumps(probe(), indent=2))
        return 0
    if not (1 <= args.duration_seconds <= MAX_SECONDS and
            1 <= args.threads <= 4 and args.seed >= 0 and
            1 <= args.heartbeat_every <= 3600 and 1 <= args.checkpoint_every <= 3600 and
            256 <= args.rss_limit_mib <= 10240 and args.min_free_mib >= 128):
        p.error("Invalid duration, thread, seed, interval, RSS or disk limits.")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
