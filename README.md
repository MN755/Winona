# Winona

**An experimental, single-researcher laboratory for discovering more efficient neural network architectures.**

Winona investigates how alternative causal language-model architectures compare with tuned transformer baselines in quality, training time, compute, memory, recall, and inference. A single Codex researcher designs, implements and interprets experiments; deterministic programs execute, evaluate, record and regulate them.

## Current status

**Phase 0 — feasibility only.** This repository contains the design, agent handoff, a bounded CPU workload, a local pilot launcher, tests, private-state templates and explicit go/no-go criteria. It does not yet contain a fully implemented autonomous research loop. No hosted runtime, subscription quota efficiency, continuous execution or architecture improvement has been demonstrated.

## Start

- Agent: read [AGENTS.md](AGENTS.md), then [START_HERE.md](START_HERE.md).
- Owner: [Pilot runbook](docs/PILOT_RUNBOOK.md), [autonomous operating handoff](docs/AUTONOMOUS_OPERATION.md), [policy](config/policy.json), [status](STATUS.md).
- Design: [research outline and literature](docs/RESEARCH_OUTLINE.md), [control plane](docs/CONTROL_PLANE.md).
- Science: [research charter](research/CHARTER.md), [scientific quality standard](research/QUALITY_STANDARD.md), [scientific core](research/core/README.md), [hypothesis template](templates/hypothesis.json).

Local verification needs Python 3.10+ on Linux (hosted target), and no extra dependency for stdlib tests:

```sh
python -m unittest discover -s tests -v
python pilot/pilotctl.py status
python pilot/Cloud_Runtime_Quota_Pilot.py probe
```

A real hosted workload requires explicit owner authorization, a private one-use grant, verified nonoverlap and a supported host. The Torch workload requires an approved, exact CPU PyTorch build; no install is performed automatically.

## Guardrails

- One researcher, one numerical job, finite authorized work.
- No API charges, automatic purchases, subagents, nested Codex, keepalive workarounds or automatic recurrence.
- Public code and designs only; no private quota readings, credentials, raw run logs, checkpoints or unrelated repositories.
- Synthetic pilot training is a runtime benchmark, not evidence of scientific progress.
- Failures and negative evidence are first-class outcomes.

The existing [GNU AGPL-3.0 license](LICENSE) is retained. Review third-party code/data terms before importing them; do not assume all research artifacts may be distributed.
