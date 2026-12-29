# Pilot feasibility runbook (P0)

The objective is measuring real hosted numerical runtime, useful throughput, recovery and incremental shared quota use **before** investing in the larger system. Neither the script nor this runbook promises free compute, unlimited runtime, GPU access or a hard percent-of-subscription limit. Provider constraints override local settings.

## Setup and grants

The standard library runner needs Python 3.10+ on Linux. Use the host's approved PyTorch CPU installation procedure for Torch, pin the exact build and log setup time separately. See the official source links in the research outline. Do not install dependencies during one arm of a matched comparison but not the other. Unknown PyTorch build means Torch stage blocked.

Run read-only checks:

```sh
python -m unittest discover -s tests -v
python pilot/pilotctl.py status
python pilot/Cloud_Runtime_Quota_Pilot.py probe
```

For each **individually approved** stage, create a fresh local grant under ignored state:

```sh
mkdir -p .winona-private/grants
cp templates/grant.json .winona-private/grants/F0-smoke.json
```

Fill this file only from explicit owner authorization and real qualifying readings; no defaults are an authorization. Include unique grant ID, stage, approval reference, UTC issue/expiry, actual model & effort, max wall and numeric time (see config/policy.json for fixed stages and ceilings), finite per-stage and cumulative pilot budget (percentage points), verified remaining global allowance/reserve, conservative spent-upper bound, measurement timestamp and reset, and prerequisite acceptance evidence (for F0-control/F1 add the preceding stage key such as `"F0-smoke": {"decision":"PASS","evidence_ref":"private owner-reviewed record"}`). For subsequent local grants fill prior_receipt_reviews keyed by each previous grant ID: cleanup_verified true, evidence_ref, usage_reconciled true with conservative_upper_pp when verified, or false to carry the old reservation. Include the resulting cumulative upper bound in pilot_spent_upper_pp; incomplete receipts block. Explicitly reconcile cross-task history separately. The owner must personally confirm no other active Winona task; this is not machine-verifiable by the launcher. At most one agent and job. Compute the actual current policy hash from `pilotctl.py status`. Do not commit filled grants. If the owner gives a smaller wall/time cap than needed, stop.

```sh
python pilot/pilotctl.py validate --grant .winona-private/grants/F0-smoke.json
python pilot/pilotctl.py run --grant .winona-private/grants/F0-smoke.json
```

The launcher consumes each grant once before spawning a supervised foreground child. There is a checkout-local exclusive lock (not cloud-distributed), fixed stages and thread limits, bounded timeout, private stdout/stderr, receipts, and process group termination on timeout or interruption. A subprocess already underway may exceed its requested numeric seconds briefly for step/checkpoint overhead; the outer timeout bounds its process group on Linux while the supervisor is alive. This is not a provider-enforced inference or RAM cap. Local files can be modified by an agent with workspace access; approval is cooperative and originates with the owner, not the launcher. A provider/VM crash can kill the supervisor without confirming child or receipt; require lifecycle reconciliation, never silently relaunch.

## Manual snapshot and autonomy policy

The initial fixed-stage pilot does **not** require a screenshot every 15 minutes. A real owner-supplied or supported first-party snapshot can be reused for finite approved stages for up to four hours (including the requested wall ceiling), in the same quota reset window. Never redate a snapshot. If older than 15 minutes, subtract all prior upper-bound pilot usage, the stage reservation, and 10 percentage points of uncertainty headroom from the observed remaining allowance before checking the owner reserve. The margin is a conservative heuristic, not a bound on other account activity. On provider warning/known unexpected usage/owner stop, halt. Record observed timestamp, age and unmeasured actual quota. Missing or expired observations, reset crossing, unknown authority, insufficient headroom or uncertain lifecycle still block. The 4h limit pertains only to this initial pilot, not recurring operation. A distinct explicitly risk-accepted finite-unmetered mode for the remaining F5-local/F2 pilot is documented in AUTONOMOUS_OPERATION.md; it is bounded by stage and deadline, not a live quota reading.

For an already-approved unchanged stage, do not ask the owner to repeat their model/effort/speed/nonoverlap confirmation or approve an identical grant on a new policy hash. The grant is issued close to actual launch; its expiry is not the snapshot age. Use existing owner authorization and preserve all other limits. A genuinely new scope requires approval.

**Operational target:** first test availability of documented, authorized usage telemetry in the actual client. If it works, the eventual controller must capture and reserve usage automatically. If it does not, propose a finite owner-approved campaign envelope covering a fixed number of sessions, jobs, duration, reserved usage and expiration, with provider hard caps if accessible; charge conservative reservations until reconciled and never pretend to enforce a global account-percent cap without telemetry. Daily screenshots or manual per-job approvals are not an acceptable unattended operating design. No indefinite recurrence under unknown usage. A campaign/recurrence controller and supported cross-VM nonoverlap/persistence must be verified before enabling that mode. One manual before/after calibration of a pilot campaign can be sufficient to decide whether further automation is viable; absence of stage-level readings makes per-stage attribution inconclusive, not zero.

## Stage progression (separate grants; one owner authorization may specify a finite sequence)

| Stage | Workload | Current launcher support |
|---|---|---|
| F0-smoke | 10 sec stdlib SGD; runner, artifacts, termination | Yes |
| F0-control | 60 sec CPU Torch, fixed synthetic LM | Yes, after F0-smoke reviewed |
| F1 | 30 min same Torch workload, unchanged build/model/effort | Yes, after F0-control reviewed |
| F5-local | Controlled interruption, same-config same-VM process resume | Implemented; owner-authorized finite campaign |
| F5-fresh-task | New cloud task restores prior durable state | NOT IMPLEMENTED |
| F2 | 2h fixed numerical run | Implemented after verified F5-local; supported host and finite grant required |
| F3/F4 | 4h/optional 12h bounded run/batch | Disabled until prior gates and supervisor review |
| F6 | 2–3 supported hosted continuation/scheduled batches, no overlaps | Disabled until ownership, quota and persistence verified |

Never equate the synthetic LM with a trained useful architecture. The workload is only a compute and reliability calibration. If a configured stage exceeds platform supported runtime, do not launch; approve revised bounded design. After each stage return a concise summary, verify terminated task/numeric process and review receipts before further grant. An interrupted, failed, or ambiguous stage is not a prerequisite pass. To stop safely within the supported environment, use task cancellation or the runner's STOP marker at the run directory; supervisor on SIGINT/SIGTERM attempts to terminate process group. Do not remove a stop marker or consume another grant unless explicitly approved.

## Measurement

When available, automatically record weekly usage before/after each task from first-party supported telemetry, after accounting settles, plus display resolution, reset UTC, other usage and actual model/effort. Otherwise use the qualifying initial owner snapshot plus conservative reservations for an approved finite pilot; request an aggregate settled reading once at campaign end for calibration. Do not invent stage-level usage or claim a per-stage measurement when unavailable. Use private copy of templates/usage.csv; no real usage in public Git. Keep prompt structure, fixed seed, host/thread settings, driver/build, training workload and output identical between short/long arms. Include startup, dependency setup, task elapsed, numerical step time, quiet waits, actual steps and throughput. Record provider timeouts/interruptions and observed model telemetry only if exposed.

```text
delta_pp = used_settled_pct - used_before_pct
upper_pp = max(valid_delta_pp, 0) + display_resolution_pp
additional_long_pp ≈ delta_long_pp - delta_short_pp
weekly_upper_pp ≈ conservative_batch_upper_pp × planned_batches_per_week
```

Rounded zero is not free. Account-level delta includes shared usage; ambiguous measurements, resets, unknown concurrent use, negative deltas and inconsistent display resolution are inconclusive. Repeat matched measurements only within newly approved limits. Actual model-token/percentage costs are unknown until measured. No inference-cost guarantee from reservations.

## Gates and private continuity

Review all artifacts: config, progress, checkpoint hash (own trusted file only), event log, summary, supervisor receipt; review provider lifecycle and quota evidence. Preserve a private decision using templates/pilot_decision.md. Use owner-approved private persistence if cloud checkout does not persist; no git push of filled grants, checkpoints, logs, quota or host metadata. A fresh VM is not a continuation unless restoration and previous-job termination are evidenced.

Go/no-go to full build: F0 Torch and first duration trial stable, acceptable quota projection/reserve, basic tested recovery, no overlapping or unexpected charges. Extended or recurrent operation requires separate longer-duration and scheduling/nonoverlap tests. If failed, shorter batches or alternative approved compute, not workaround. The target design and broader experiment matrix are in RESEARCH_OUTLINE.md §4.6 and CONTROL_PLANE.md. Ask owner for next phase grant after evidence; do not implement the full pipeline prematurely.

For one-time authorized sequences and automatic prerequisite verification, see [AUTONOMOUS_OPERATION.md](AUTONOMOUS_OPERATION.md).
