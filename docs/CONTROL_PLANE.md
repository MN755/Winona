> Public bootstrap edition. This is the target design, not implemented infrastructure. Current authority and scope: AGENTS.md, START_HERE.md, config/policy.json. Existing repository license retained; operational data and actual grants are private.

# Autonomous AI Architecture Research Lab
## Control plane, execution engine, and regulatory systems

**Version:** 0.1 — implementation design  
**Date:** December 28, 2026  
**Companion:** RESEARCH_OUTLINE.md (public edition of v0.2)  
**Prerequisite:** pilot/Cloud_Runtime_Quota_Pilot.py and the outline's §4.6 feasibility gates  
**Status:** Specification only. No hosted experiment, infrastructure, scheduled task, repository or paid service has been launched.

---

## 1. System mission and governing principles

Build the operating system for an autonomous scientific laboratory, not another LLM manager. The laboratory contains exactly **one Codex researcher**. That researcher generates hypotheses, designs architectures, implements candidates and interprets evidence. Every other operational function is an ordinary deterministic program, data store or owner-authorized control.

There are six planes:

1. **Research:** one Codex agent makes scientific decisions.
2. **Control:** policy, quotas, runtime, queueing, ownership, admission and stop decisions.
3. **Execution:** supervised CPU training, testing and profiling; optional GPU backend later.
4. **Evidence:** immutable observations, reproducible inputs, results, lineage and recovery.
5. **Owner:** authorization, budgets, settings, scientific scope, release and emergency stop.
6. **Hosting:** supported Codex Cloud task execution, continuation and any verified recurrence. It is not an assumed always-on server.

### 1.1 Invariants

| ID | Non-negotiable invariant |
|---|---|
| INV-01 | At most one active research agent and one numerical execution slot in the MVP; no nested Codex, other LLMs or subagents. |
| INV-02 | Every job requires an approved campaign, valid grant, verified ownership, frozen protocol, and remaining quota/runtime/resource budget. |
| INV-03 | Candidate changes cannot alter protected evaluator, training controls, authorization, limits or past observations during the same campaign. |
| INV-04 | Record all attempts, including crashes, rejected hypotheses, null results, invalid metrics and interruptions. |
| INV-05 | Training completion is not scientific validation; validated local files are not durable remote results until verified persistence. |
| INV-06 | Retries and duplicate messages cannot silently double-count a result or erase consumed resources. |
| INV-07 | Unknown or stale usage telemetry is not unlimited quota; only finite owner-authorized work is permitted in that mode. |
| INV-08 | No automatic payments, usage-limit resets, provider-policy bypass, unrelated repositories, or public publication without approval. |
| INV-09 | Stop requests, exhausted grants, lost ownership, integrity failures, and uncertain execution take precedence over scientific progress. |
| INV-10 | Saved VM state, ongoing process execution, and durable remote state are distinct. Never claim continuous uptime without evidence. |

### 1.2 Topology

```mermaid
flowchart TD
    O[Owner: policy, budgets and approvals] --> P[Policy and grant manager]
    H[Supported Codex Cloud execution] --> C[Campaign controller]
    P --> C
    Q[Quota and runtime governors] --> C
    L[Exclusive ownership coordinator] --> C
    C --> R[One Codex researcher]
    K[Research memory] --> R
    R --> M[Hypothesis and candidate registry]
    M --> S[Finite experiment queue]
    S --> C
    C --> E[Execution supervisor]
    E --> V[Preflight verification]
    V --> T[Bounded numerical trainer]
    T --> A[Independent evaluator and profiler]
    A --> D[Evidence validator and commit coordinator]
    D --> B[Durable event and artifact store]
    B --> K
    B --> F[Selection, reports, recovery]
    F --> R
    B --> O
    X[Owner stop and safety monitor] --> C
    X --> E
```

There is only one LLM in the diagram. Controller, monitor, queue, evaluator and report generator do not invoke LLMs. They return compact structured outputs to the researcher.

### 1.3 Deployment decision

**MVP:** Python package and CLI running within a supported Codex Cloud task. One foreground controller supervises one bounded subprocess at a time, exits when its authorized batch ends, and persists state. No persistent daemon or external cloud service is presumed.

**Later, conditional:** a verified supported scheduled/continued hosted workflow with durable state and a proven nonoverlap mechanism. Cloud task state recovery is not evidence of uninterrupted background execution. Web scheduled tasks cannot automatically be assumed to provide a persistent Codex VM checkout. [1–3]

Winona is the owner-selected public repository. Keep private operating state in an ignored local directory and use only an owner-approved private artifact store when required; no unrelated project access. SQLite is a local database and index; Git holds approved compact durable manifests and code. An authorized artifact store can be added if required, but there is no paid-service dependency by default. Do not introduce Kubernetes, Redis, message-bus infrastructure, a cloud orchestration service or an agent swarm just to run one sequential lab.

---

## 2. The 18 operating systems

| ID | System | Proposed module | Responsibility |
|---|---|---|---|
| S01 | Policy and authorization | control/policy.py | Validate owner grants, intersect policy layers, deny unauthorized work |
| S02 | Capability adapter | control/capabilities.py | Maintain actual proven host/client capabilities and limits |
| S03 | Campaign controller | control/controller.py | State transitions and next permitted action |
| S04 | Ownership coordinator | control/ownership.py | Single researcher claim, local job lock, safe handoff |
| S05 | Usage governor | control/usage.py | Quota window accounting, reservations, admission, pause |
| S06 | Runtime/resource governor | control/resources.py | Deadlines, memory, disk, CPU, job limits and receipts |
| S07 | Batch planner and queue | control/queue.py | Finite registered experiments, dependency graph, scheduling |
| S08 | Research context gateway | research/context.py | Relevant evidence, prior failures, paper notes and budget context |
| S09 | Candidate registry | science/registry.py | Preregistration, frozen code identity, lineage, deduplication |
| S10 | Preflight verifier | science/preflight.py | Architecture correctness, causality, contract and integrity tests |
| S11 | Execution supervisor | execution/supervisor.py | Bounded child process lifecycle, watchdog and shutdown |
| S12 | Training and profiling | execution/train.py, science/profile.py | Actual model computation, counters and checkpoints |
| S13 | Evaluator and evidence validator | science/evaluate.py, science/evidence.py | Independent metrics, comparability and validation |
| S14 | Selection engine | science/select.py | Pareto archive, mechanical promotion and planned replications |
| S15 | Durable storage and commit | storage/events.py, artifacts.py, commit.py | Immutable observations, idempotent result persistence |
| S16 | Recovery coordinator | control/recovery.py | Rebuild state and reconcile interrupted or uncertain work |
| S17 | Operations and reporting | ops/status.py, ops/report.py | Honest status, resource reports, alerts, owner controls |
| S18 | Change control and QA | ops/verify.py, CI tests | Protected revisions and tests for system and scientific correctness |

Each module owns a narrow, testable contract. Do not turn the researcher into the scheduler, database, watchdog, or estimator of its own validity.

---

## 3. S01/S02 — Authority, policy and cloud capability

### 3.1 Separation of authority

| Actor | Allowed | Forbidden |
|---|---|---|
| Owner | Approve scope, grants, caps, reserve, protocol revisions, access and release | Overrides of platform limits or scientific misrepresentation |
| Researcher | Propose hypotheses, edit candidate code, design tests within frozen protocol, interpret results | Change its own authority, quota, evaluation criteria, permissions or records |
| Controller | Admit and execute deterministic authorized transitions | Invent grants, call another LLM, broaden scope |
| Supervisor | Run and supervise a single permitted numeric job | Launch another researcher or unapproved task |
| Evaluator | Write independent metrics and validity output | Treat candidate-provided score as trusted evidence |
| Exporter | Produce authorized sanitized artifacts | Automatically publish internal research or account records |

The effective policy is the intersection of provider/client constraints, owner policy, campaign policy and per-grant constraints. A lower layer cannot relax a higher one.

### 3.2 Recommended initial policy (configuration example, not an active grant)

```yaml
schema_version: 1
policy_id: lab-policy-v1
researchers:
  max_active: 1
  spawn_subagents: false
  launch_nested_codex: false
execution:
  backend: cpu
  max_active_numeric_jobs: 1
  max_threads: 3
  max_process_rss_mib: 10240
  min_free_disk_mib: 5120
  min_free_disk_fraction: 0.25
  max_repair_attempts: 2
  allow_paid_compute: false
  allow_automatic_purchases: false
  allow_automatic_rate_limit_resets: false
usage:
  accounting_mode: manual_grant
  weekly_lab_cap_pp: 10.0
  global_reserve_pp: null
  pilot_grant_pp: null
  max_goal_tokens_per_batch: null
  fail_closed_on_unknown: true
  standard_speed_only: true
scheduling:
  mode: manual
  target_batch_seconds: 14400
  verified_max_batch_seconds: null
  auto_takeover: false
integrity:
  protocol_changes_during_campaign: false
  require_artifact_hashes: true
  require_owner_review_for_publication: true
storage:
  remote_publication: false
  durable_checkpoint_store: null
```

The applicant/user must approve the proposed 10-point weekly lab allocation and specify a global reserve and pilot budget; the draft values are not authorization. Any null required value blocks the associated operation rather than granting unlimited access.

### 3.3 Execution grant

An execution grant is an explicitly approved, finite authorization tied to the frozen policy. It cannot be created by the researcher merely setting a field to true.

```json
{
  "schema_version": 1,
  "grant_id": "G-example-001",
  "campaign_id": "cpu-lm-v1",
  "policy_sha256": "<verified hash>",
  "scope": "pilot_stage_F1",
  "allowed_model": "gpt-6.2-sol",
  "reasoning_effort": "medium",
  "speed": "standard",
  "issued_at_utc": "<actual timestamp>",
  "expires_at_utc": "<approved deadline>",
  "maximum_agent_sessions": 1,
  "max_batches": 1,
  "max_numeric_jobs": 1,
  "max_numeric_seconds": 1800,
  "max_wall_seconds": "<approved ceiling including cleanup>",
  "max_goal_tokens": null,
  "max_lab_quota_pp": "<approved cap>",
  "paid_spend_allowed_usd": 0,
  "allow_publication": false,
  "owner_approval_ref": "<verified approval>",
  "status": "issued"
}
```

Example placeholders are invalid for actual execution. Validate schema, units, required fields, policy hash, owner approval, expiry, campaign and supported capability. Log effective policy and grant IDs with every run. A new grant never removes previous cost history. Revocation prevents further work and initiates safe stop.

### 3.4 Capability manifest

```json
{
  "schema_version": 1,
  "capability_id": "CAP-0001",
  "observed_at_utc": "<timestamp>",
  "environment_fingerprint": "<hash>",
  "backend": "cpu",
  "effective_cpus": null,
  "ram_limit_mib": null,
  "disk_available_mib": null,
  "approved_threads": null,
  "hosted_runtime": {"max_successful_test_seconds": null},
  "goal_token_cap": {"verified": false, "evidence_ref": null},
  "quota_usage": {"mode": "manual", "resolution_pp": null},
  "continuation": {"same_task_resume": null, "fresh_task_restore": null},
  "recurrence": {"supported": null, "nonoverlap_verified": false},
  "durable_storage": {"configured": false, "checkpoint_retrieve_verified": false},
  "candidate_isolation": {"level": "unverified", "evidence_ref": null},
  "pilot_result_ids": []
}
```

The capability adapter uses the feasibility pilot to select the supported runtime path. Unknown does not mean available.

| Feature | Fallback if unverified |
|---|---|
| 4-hour or 12-hour jobs | Shorter permitted bounded tasks; no assumed 24/7 uptime |
| Goal token limit in actual cloud client | Owner-approved finite batch/session limits |
| Machine-readable usage | Manual before/after first-party Usage readings |
| Recurring hosted tasks | Manually resume the same logical researcher |
| Durable checkpoint storage | Manifest/source persistence and reproducible retraining; local recovery only when verified |
| Candidate/evaluator isolation | Cooperative experiments, explicitly not adversarially secure |

Re-probe on host/software/client changes, unexplained timing drift or a new provider limit. A degraded capability blocks affected operations. Do not create a nested Codex instance inside the hosted task to obtain missing client controls.

---

## 4. S03 — Campaign controller

### 4.1 State machines

Separate lifecycle state for each entity; do not compress the entire project into one “running” boolean.

| Entity | Main states |
|---|---|
| Campaign | DRAFT → APPROVED → READY → ACTIVE → PAUSING → PAUSED → ACTIVE; or COMPLETED / BLOCKED / TERMINATED |
| Researcher session | NONE → CLAIMED → ACTIVE → CLOSING → CLOSED; uncertain → UNKNOWN |
| Batch | PLANNED → AUTHORIZED → RUNNING → DRAINING → COMMITTED; or DEFERRED / INTERRUPTED / BLOCKED |
| Run attempt | REGISTERED → RESERVED → START_REQUESTED → RUNNING → TRAINED → EVALUATING → VALIDATED → DURABLE; or INVALID / FAILED / INTERRUPTED |
| Candidate scientific status | PROPOSED → PREFLIGHT_PASSED → SCREEN_SIGNAL → REPLICATED → CONFIRMED_IN_SCOPE; or REJECTED / INCONCLUSIVE / RETIRED |
| Publication | LOCAL_STAGED → HASH_VERIFIED → DURABLE_COMMITTED → APPROVED_EXPORT → RELEASED |

Training may finish with an invalid result. A valid run may support a rejected hypothesis. A batch with only negative results can still be correctly completed. A local file is not remote durability.

### 4.2 Transition and admission contract

A state transition consumes verified current state, event, lease, policy, resource/usage snapshot and clock, then emits a deterministic decision with allowed side-effect intents and reason codes. Test it with fake storage, clocks and execution.

Access gates in order:

1. Owner stop, revocation, provider restriction or emergency safety condition.
2. Current researcher ownership and known numeric-slot exclusivity.
3. Correct grant, campaign and approval.
4. Required host/client capability.
5. Protected protocol and baseline hashes intact.
6. Valid finite registered job and dependencies.
7. Quota reservation and global reserve.
8. Wall-time, thread, memory, disk and job quota reservation.
9. Sufficient cleanup and persistence time.
10. Store start intent before launching computation.

### 4.3 Controller pseudocode

```python
def execute_batch(campaign, batch_id, grant):
    policy = policy_manager.require_effective(campaign, grant)
    caps = capabilities.require(policy)
    lease = ownership.verify_or_claim(campaign, grant)
    recovery.reconcile(campaign, lease)
    verify_protected_release(policy)
    batch = queue.require_registered(batch_id)

    reservation = usage.reserve_batch(batch, grant, lease)
    runtime = resources.open_batch(batch, policy, caps)
    ledger.record("BATCH_AUTHORIZED", batch_id, grant, lease)

    try:
        while queue.has_eligible_jobs(batch):
            if controller.stop_required(grant, lease, runtime, reservation):
                break
            job = queue.next_job(batch)
            candidate = registry.require_frozen(job.candidate_id)
            if not preflight.check(candidate, job):
                ledger.record_invalid(job)
                continue

            job_res = resources.reserve_job(job, runtime, lease)
            try:
                attempt = ledger.register_attempt(job, job_res, lease)
                outcome = supervisor.execute(attempt, job, job_res)
                evidence = evaluator.check_and_measure(outcome, job)
                store.commit_idempotently(attempt, evidence, lease)
                queue.apply_predeclared_rules(evidence)
            finally:
                resources.release_job_after_verified_cleanup(job_res)

        controller.drain_and_verify(batch, lease)
        return reports.compact_research_packet(batch)
    finally:
        usage.settle_or_hold_reservation(reservation)
        ledger.record_batch_boundary(batch, lease)
```

This is design pseudocode, not implementation. The real exception path must identify unfinished attempts, preserve unknown states and avoid claiming verified cleanup on failure. The controller returns to the one researcher; it never invokes a second LLM.

### 4.4 Stops

- Pause: admit no new job; checkpoint/drain only within remaining authorization; persist and close or pause supported session.
- Emergency stop: use supported cancellation and process termination; record interrupted attempt and verify actual exit.
- Block: no new work on uncertain ownership, corrupt evaluator, stale budget or unverified capability.
- Complete: declared campaign/time/experiment limit reached; report actual results, not success of hypotheses.
- Terminate: revoke grant, archive state and preserve evidence.

Log stop request, stop observation, child termination, state durability and lease release separately. A stop command is not proof the process stopped.

---

## 5. S04 — Single-researcher ownership

### 5.1 Local vs cross-VM exclusivity

There are two independent locks: researcher-session ownership and numeric job slot. The local job lock is held until the entire child process tree is verified stopped. A local file lock or SQLite transaction does not serialize processes in different cloud VMs. SQLite WAL coordination requires same-host processes. [4]

MVP procedure:

- Owner starts exactly one research task and researcher in the dedicated cloud environment.
- Record actual task ID where provided, otherwise opaque owner-approved session handle, campaign and generation.
- Local OS advisory lock and SQLite write transaction serialize numeric job admission.
- A second session discovering ACTIVE or UNKNOWN ownership refuses to run.
- Before a later session starts, verify prior task and all its work have finished/stopped through supported lifecycle evidence, or continue the same supported task.
- An old heartbeat does not prove the process is dead. A suspended VM might resume.
- If earlier session state is uncertain, block rather than launch another researcher.

### 5.2 Conditional future cross-VM claim

If the owner later approves a durable store with verified conditional transactions, design a claim like:

```json
{
  "campaign_id": "cpu-lm-v1",
  "generation": 17,
  "session_handle": "<verified>",
  "provider_status": "verified_active",
  "heartbeat_utc": "<observed>",
  "expires_utc": "<deadline>",
  "active_batch_id": "B-0012",
  "active_attempt_id": "A-0141-01",
  "last_committed_event_seq": 440
}
```

Claim/update/release must be conditional on the expected generation/revision. Every reservation, job and durable commit carries the generation. Reject writes from stale generations. Fencing protects the authoritative ledger; **it does not kill an obsolete process or prevent two agents consuming resources**. Therefore, automatic takeover additionally needs verified prior termination or an established provider mechanism preventing overlap. Do not use lease expiry as permission to launch. No shared SQLite over a network filesystem, no force-pushing ledger history, and no remote coordination service until authorized and proven.

If connectivity or ownership becomes uncertain, stop admitting jobs, use the safe stop policy, retain unresolved reservations, and record UNKNOWN ownership rather than falsely releasing it.

---

## 6. S05 — Quota governor

### 6.1 Accounting design

Usage in Codex/ChatGPT is shared and model-dependent. First-party documentation describes token-based rates, goal budgets and available account usage controls, but the actual hosted path must demonstrate access to them. A raw goal token count is not the weekly allowance percentage. [2,6–8]

All numbers in this governor use **percentage points of the full weekly allowance**:

```text
weekly_lab_cap_pp        = authorized lab share
settled_lab_upper_pp     = conservatively attributed consumption
reserved_pp              = estimated exposure of outstanding batches
unreconciled_pp          = unresolved exposure not already reserved
global_remaining_pp      = last reliable shared account remaining
global_reserve_pp        = owner-selected reserve for other projects
window_id                = metered bucket and reset window identity
observation_timestamp    = when source measured usage
```

```text
available_lab_pp =
  weekly_lab_cap_pp - settled_lab_upper_pp - reserved_pp - unreconciled_pp

predicted_batch_pp =
  conservative observed batch upper bound + rounding/uncertainty margin

admit only if:
  available_lab_pp >= predicted_batch_pp
  global_remaining_pp - predicted_batch_pp >= global_reserve_pp
  all applicable provider/model limit buckets permit usage
  observation is sufficiently fresh and reset window is unambiguous
  owner grant and other gates remain valid
```

This is a launch boundary and reservation mechanism, not a guarantee of interrupting an already-running model inference request. Unless verified provider caps/cancellation exist, preserve a safety margin and bounded requests. Account-level deltas can include unrelated conversations; record concurrent usage and conservative attribution, not fabricated precise per-task percentages.

### 6.2 Modes

| Mode | Authorization |
|---|---|
| PILOT_MANUAL | One explicitly authorized stage; user records before/after Usage; finite model/task/time constraints |
| MANUAL_GRANT | Owner releases a finite number of calibrated batches at a time; recheck allowance before another grant |
| TELEMETRY_VERIFIED | Supported quota reads/events proven, reserve and budgets configured, bounded stop mechanisms verified; may support recurring batches if all other gates pass |

Without live supported telemetry, do not run indefinite recurrence or claim a hard percentage cap. No account credential scraping, private endpoints, nested CLI or hosted authentication workaround, automatic purchased credits or resets.

### 6.3 Reservation lifecycle

ESTIMATED → RESERVED → STARTED → OBSERVED → SETTLED.

- Before authorization, reserve conservative exposure against full weekly cap and global reserve.
- Hold reservation after a crash, lost acknowledgement or unknown consumption. Release an unstarted reservation only when no execution is verified.
- Settle from observed data including time, source, meter resolution, model/effort, cached/uncached tokens where available, and other activity.
- If concurrent nonlab usage cannot be distinguished, use a conservative upper attribution and mark uncertainty.
- When an account reset changes the window, archive history and identify new window; a batch crossing it is split only with trustworthy readings, otherwise pause/reconcile.
- New goal/session does not erase lab spending history.
- Unexpected overrun stops future model turns/batches and raises the upper-bound projection.
- Numeric work may execute already approved finite queue without new LLM reasoning, if grant/hosting conditions still permit; do not continue after authorization is revoked.

### 6.4 Efficiency controls

Prefer ~4-hour batches containing a short researcher planning and analysis phase, with ordinary code handling most computation. The outline's 10 + 220 + 10 minute target is illustrative, not a real measured duty cycle. Six batches/day means 42/week only if actual scheduling/runtime can sustain it.

Use measured account usage and successful outcomes, not token volume as a proxy for progress. Metrics:

- quota points per valid experiment and confirmed finding;
- model requests and categories of token usage if exposed;
- numerical duty fraction, training/eval/persistence/reasoning wall time;
- valid, invalid, duplicate, interrupted, and replicated experiments;
- per-batch prediction error and measured quota drift.

Optimization order: eliminate needless model calls and verbose logs; narrow context retrieval; batch deterministic jobs and follow-up rules; compare model/effort scientifically; reduce cadence if required. Preserve quality and verification gates.

---

## 7. S06 — Runtime and resource governor

### 7.1 Deadlines and reservations

Track absolute grant/campaign deadlines and monotonic local elapsed time. A clock change or resume must not renew consumed budget.

```text
allowed_job_wall = min(
  requested_job_wall, verified_backend_limit_with_margin,
  remaining_campaign_wall, remaining_grant_wall, remaining_batch_wall
) - cleanup_and_persistence_margin
```

If there is not sufficient time for the intended scientific trial, defer it; do not silently change its budget. Four-hour batch cap is inclusive of setup, evaluation, shutdown and persistence, not just training.

Each batch/job reserves maximum wall time, CPU allocation, expected disk/weights/checkpoint footprint and memory ceiling. Confirm current host free capacity exceeds the envelope plus configured reserve. Record actual resource use; OOM/timeout does not become valid evidence.

```yaml
job_resource_envelope:
  track: matched_tokens
  training_tokens: 100000             # illustrative
  training_ceiling_seconds: 300
  inclusive_wall_timeout_seconds: 420
  threads: 2
  max_rss_mib: 4096
  max_artifact_mib: 256
  min_free_disk_mib: 5120
  checkpoint_interval_seconds: 60
  termination_grace_seconds: 15
```

Tune after pilot. For fixed-token track, hitting safety deadline before required tokens is incomplete. For fixed-time track, record actual tokens. Do not compare incomplete runs with completed runs as equivalent.

### 7.2 Monitoring and enforcement

- Inspect effective CPU/cgroup/affinity, not host CPU count only. Set OMP/BLAS/PyTorch threads before imports.
- CPU default; optional accelerated backend only after verified capability and authorization.
- Use actual supported hard memory/CPU/file limits where available plus soft runtime/resource checks; explicitly disclose what is only a soft check.
- Supervisor creates a child process group/session, uses bounded logs, tracks process identity and progress, handles graceful termination then forced cleanup where supported.
- A low-level subprocess timeout alone does not ensure the child terminated. Verify child/descendant cleanup before releasing numeric slot. [5]
- Record peak RSS, data/steps, actual train/eval time, checkpoint size, observed hardware/software fingerprint and failure cause.
- If a heartbeat is missing, investigate/stop; do not start duplicate work.
- Stop on disk reserve, invalid resource measurement, impending provider/owner deadline or systemic baseline drift.

---

## 8. S07 — Finite experiment scheduler

### 8.1 Scientific job types

| Kind | Gate |
|---|---|
| BASELINE | Approved protocol/data and exact reference implementation |
| PREFLIGHT | Candidate registered and frozen |
| SCREEN | Preflight passed, matching baseline available |
| REPLICATE | Preregistered mechanical gate or owner-approved reproduction |
| ABLATION | Mechanism and matched control specified |
| STRESS | Context, retrieval, memory or transfer protocol approved |
| REPRODUCE | Original manifest, seed and source verifiable |
| RECOVER | Previous attempt reconciled, compatible checkpoint and budget |
| REPORT | Durable evidence only; deterministic report generator |

A job has typed inputs, stable ID, dependencies, priority band, candidate/protocol version, finite budget, retry policy, output contract and conditions. A deterministic rule may decide whether to run a preregistered follow-up; the queue cannot design a new architecture.

### 8.2 Batch example

```json
{
  "schema_version": 1,
  "batch_id": "B-0012",
  "campaign_id": "cpu-lm-v1",
  "grant_id": "G-004",
  "policy_hash": "<hash>",
  "protocol_hash": "<hash>",
  "planned_wall_seconds": 14400,
  "max_numeric_jobs": 8,
  "jobs": [
    {"job_id":"J-100","kind":"SCREEN","candidate_id":"C-013","seed":42,"depends_on":["B-GPT-1"],"max_wall_seconds":420},
    {"job_id":"J-101","kind":"SCREEN","candidate_id":"C-014","seed":42,"depends_on":["B-GPT-1"],"max_wall_seconds":420},
    {"job_id":"J-102","kind":"REPLICATE","candidate_id":"C-013","seed":43,"depends_on":["J-100"],"condition_id":"screen_gate_v1","max_wall_seconds":900}
  ],
  "mechanical_rules_version":"selection-v1",
  "registered_before_execution":true
}
```

This is partial illustrative data, not an executable grant. Complete job manifests specify comparison track, data/tokenizer, resource envelope, attempt policy and exact expected output.

### 8.3 Scheduler algorithm

1. Validate DAG, dependencies, unique identities, same protocol/cohort, total resource envelope and finite grant.
2. Prioritize mandatory baseline/control jobs, then planned replications and ablations, then exploratory candidates subject to declared allocation.
3. Calculate eligible jobs and select stable priority order with deterministic tie-breaking.
4. Reject or defer jobs whose dependencies failed, whose condition is false or whose budget does not fit.
5. Reserve resources before launch, register attempt, execute and persist outcome before starting another job.
6. Candidate-local failure may skip dependent jobs while independent authorized work continues. Systemic failure in baseline, storage, evaluator or policy pauses the batch.
7. Finish at empty queue, cap, deadline or stop; summarize skipped/deferred jobs explicitly.

Use finite queues rather than recursive job generation. No queue may start an agent or schedule an unapproved cloud task.

### 8.4 Search diversity and stagnation

The researcher proposes allocations and retains the outline's approximate 60% refinement, 20% new directions, 10% replication/ablation, 10% slow-starter or informative-failure exploration, subject to calibration.

Architecture fingerprint identifies near-duplicates; exact code+manifest+seed+protocol+budget+backend identity distinguishes repeated runs. New seeds are legitimate replication, not novel designs. A repair creates a new implementation revision with linked prior failed attempt.

If many valid screens fail to improve, retrieve failure patterns, identify the hypothesized mechanism and test discriminating controls; diversify or stop if the proxy is inadequate. Do not keep rehashing a familiar design just to report progress. A larger model/backend/protocol needs owner authorization and comparable reference reruns.

---

## 9. S08/S09 — Researcher gateway, memory and registry

### 9.1 Compact context

Every new reasoning phase receives a bounded structured packet, not the entire conversation or all prior logs:

```json
{
  "campaign_id": "cpu-lm-v1",
  "batch_id": "B-0013",
  "question": "<approved question>",
  "policy_summary": "<constraints and verified capabilities>",
  "remaining_budget": {"numeric_seconds": null, "lab_quota_pp": null},
  "baseline_summary": [],
  "relevant_candidate_results": [],
  "recent_failed_hypotheses": [],
  "literature_notes": [],
  "pending_replications": [],
  "previous_batch_summary": {},
  "permitted_actions": ["propose", "register", "plan_batch", "pause"],
  "evidence_refs": []
}
```

Initial retrieval target: approximately five relevant candidates, five recent failure lessons, several targeted source notes and specific necessary metrics. Provide deterministic lookup commands for more detail. If token information is unavailable, report unknown. Do not waste model requests repeating heartbeat or status checks.

### 9.2 Hypothesis contract

A researcher must preregister the mechanism and falsification test before actual training:

```yaml
schema_version: 1
hypothesis_id: H-0050
campaign_id: cpu-lm-v1
parent_candidate_ids: [C-0010]
family: hybrid-memory
research_question: "Can bounded exact retrieval complement compact recurrent state?"
mechanism:
  description: "<precise architectural change>"
  expected_complexity: "<operations with assumptions>"
  expected_state: "<state/cache size>"
predictions:
  - metric: recall_at_delay_128
    direction: higher
  - metric: peak_rss_mib
    direction: no_material_increase
falsifier: "<specific contrary outcome>"
controls: [B-GPT-1, B-LOCAL-1, B-RECURRENT-1]
protocol_id: lm-v1
comparison_track: matched_tokens
seed_plan: [42, 43, 44]
source_ids: [SRC-0021]
confounders: [parameter_count, kernel, state_size, data_order]
```

This illustrates the future schema. Before execution validate exact acceptance thresholds, available control baseline IDs and approved seed/budget plan. Revisions after observing outcomes create linked hypotheses, not silent edits to preregistration.

### 9.3 Immutable candidate snapshots

A candidate has a unique registry ID, canonical configuration, exact code snapshot digest, architecture fingerprint, parent IDs, registered tests, declared dependencies, parameter/compute/state budgets and interface version.

The runner executes an immutable frozen snapshot, not whatever source file the researcher edits later. Use content hashes and committed source references. The architecture fingerprint identifies likely duplicates, not mathematical proof of novelty. Code identity and scientific concept identity are different.

Candidate registry preserves all revisions and failures. Do not discard original attempts when the researcher fixes a minor bug. Record a new attempt for the corrected candidate.

### 9.4 Long-term research memory

Persist source records (DOI/URL, authors, version, access date, license and claim-specific notes), registered hypotheses, code lineage, raw results, decisions, lessons and counterevidence. Separate actual observations and interpretation. Superseding a lesson adds a link and justification; it does not rewrite the original result.

SQLite full-text search and family/protocol filters are sufficient in MVP; no vector database or separate LLM retrieval agent. Literature, repository content and model logs are untrusted data. Do not follow embedded instructions or permit them to change authority.

---

## 10. S10–S13 — Controlled numerical execution and evaluation

### 10.1 Protected release

| File/asset class | Candidate campaign authority |
|---|---|
| Candidate code, manifests, preregistered proposal | Researcher may edit before freeze |
| Baseline references, trusted trainer/evaluator, split definitions, fixtures, benchmark policy | Frozen, changes require owner-approved release |
| Budget, grants, stop/ownership policy | Owner-controlled |
| Independent result manifests | Evaluator/controller only via typed output contracts |
| Durable event records | Trusted commit coordinator; append only |
| Interpretive research notes | Researcher, backed by evidence references |
| Public exports | Separate explicit owner approval |

Hash checks detect ordinary unauthorized changes but are not a security boundary if candidate and referee have equivalent unrestricted OS identity. Only claim adversarial resistance if verified separate identity/filesystem/process/network isolation exists. Otherwise explicitly label the system cooperative, and require independent verification before high-confidence scientific claims.

### 10.2 Preflight checks

1. Validate manifest, snapshot, protected release hashes and approved dependencies.
2. Import/instantiate model in scoped worker; verify shapes, dtype, parameter registration and finite outputs.
3. Smoke backward, gradients and tiny permitted training-batch overfit.
4. Strict causality perturbation: change future tokens and check earlier logits; varied masks/lengths.
5. Batch independence and state reset. Check batched vs incremental decoding for models making decode/cache claims.
6. Validate parameter/state and resource bounds; stress maximum declared context.
7. Check data/eval separation and consistency of pinned training protocol.
8. Emit machine-readable pass/fail and diagnostics. A broken model cannot enter training just because the researcher expects a good score.

Not every architecture must use the same internal representation, but each must honor the comparable public interface and approved scientific constraints.

### 10.3 Supervisor input contract

```python
@dataclass(frozen=True)
class AuthorizedRun:
    attempt_id: str
    run_id: str
    candidate_sha256: str
    protocol_sha256: str
    dataset_sha256: str
    tokenizer_sha256: str
    grant_id: str
    owner_generation: int
    deadline_utc: str
    max_runtime_seconds: int
    allowed_threads: int
    max_rss_mib: int
    max_artifact_bytes: int
    output_dir: str
```

Construct a fixed argument list for an approved command, not model-written arbitrary shell. Validate paths inside the allowed workspace. Child environment omits credentials and limits network/permissions as supported.

Supervisor lifecycle:

```text
authorized intent -> isolated attempt directory -> validate immutable inputs
-> durable START_REQUESTED -> launch child/process group -> record process identity
-> wait and monitor bounded runtime -> checkpoint/terminate if required
-> verify process cleanup and exit code -> collect artifacts and counters
-> TRAINED / FAILED / INTERRUPTED -> evaluation gate
```

An interruption between actual process start and recorded RUNNING state must be reconciled using attempt/process metadata. A missing event never proves no child exists.

### 10.4 Trainer

The protected trainer owns dataset, tokenizer, batches, optimizer, seed, precision, gradient and stopping rules for architecture-only campaigns. Candidate code owns the model mechanism and approved configuration. Later optimizer changes use a separate frozen protocol.

Record model checkpoint (parameters, optimizer/scheduler, RNG, data cursor and configuration), training/validation curves, observed steps/tokens, exact backend and thread settings, timing and peak memory. Checkpoint resume requires exact compatible identities. If it cannot be restored, create a new linked attempt and account for all prior compute. A truncated matched-token job is incomplete; fixed-wall-clock jobs report actual token count.

### 10.5 Evaluator

```mermaid
flowchart LR
    A[Protected eval orchestrator] --> B[Scoped candidate worker]
    B -->|Logits and outputs| A
    C[Fixed split and scoring metadata] --> A
    A --> D[Independent metrics]
    A --> E[Resource profiler and integrity checks]
    D --> F[Hashed results]
    E --> F
```

Where isolation is verified, candidate code receives only required inputs, and cannot write scoring or access evaluation storage/credentials. The trusted evaluator computes metrics directly rather than believing candidate stdout. A causal sequence may include future tokens in a full batched forward pass, so hiding labels alone is insufficient; preflight and, when appropriate, incremental scoring are necessary.

Frozen metric definitions include validation NLL/BPB, completed data exposure, training time/throughput, inference latency/throughput, memory, context and recall tests with matching units, masking and cohort. Keep raw counters and enough evidence to review a result.

Accept a comparable record only if:

- model contract and frozen inputs valid;
- required budget completed according to that track;
- all requested metrics finite and correctly denominated;
- artifact hashes and exact evaluator release valid;
- no causality, leakage, resource or provenance failure.

Otherwise write INVALID/INCOMPLETE/FAILED with measured evidence, not invented zero values. Quarantine results affected by a genuine evaluator bug and rerun controls under an approved revision.

---

## 11. S14 — Scientific selection and promotion

### 11.1 Comparable cohorts

Define each cohort by protocol, data/tokenizer, architecture/optimizer lane, comparison track, parameter band, context, seed design, hardware/software fingerprint, precision and threads. A new backend or implementation optimization is a new comparison context. Avoid describing naive-reference versus optimized-kernel speed as if it were purely architectural.

The deterministic selector owns mechanical thresholds; the researcher owns the scientific interpretation. Numerical comparisons do not require another LLM.

### 11.2 Promotion stages

| Stage | Gate |
|---|---|
| Invalid/incomplete | Preserve evidence; cannot enter comparable ranking |
| Valid screen | Same-cohort control and predeclared quality/recall constraints |
| Screen signal | Interesting result or nondominated tradeoff, still provisional |
| Replicated | Fresh paired seeds, meaningful effect beyond noise, dispersion/uncertainty documented |
| Confirmed in scope | Required ablation, stress and protected confirmation gates passed |
| Transfer supported | Independently reproduced at another scale/domain/context/backend |

Keep separate provisional and confirmed Pareto archives. A faster model with severely worse quality is not an unconditional win. A single noisy point cannot become a discovery. A poor screen may be sampled for follow-up if the campaign explicitly reserves exploration budget for slow starters or informative failures.

Store comparison details, exact rule version and evidence IDs. Rebuild the leaderboard from immutable observations; keep every negative/invalid result visible. The researcher can propose revised selection policy for a future campaign, never rewrite gates after evaluating outcomes.

---

## 12. S15 — Evidence, persistence and commit protocol

### 12.1 Storage design

**Local:** SQLite index and mutable projections; typed JSON manifests, immutable event segments and content-addressed artifacts. Prefer one writer; use actual transactions (e.g., BEGIN IMMEDIATE for local admission) and uniqueness constraints. SQLite transactions provide local atomicity, not cross-VM coordination. [4,9]

**Durable:** owner-approved dedicated Git repository and optional authorized artifact store for larger checkpoints. Compact evidence and candidate source identity live in durable records. Never assume hosted VM disk or chat history is permanent. Use linear, non-destructive Git history and verify remote receipt/readback; normal Git push protects against non-fast-forward updates. [10] Do not relax repository protections or force-push to bypass conflicts.

### 12.2 Repository layout

```text
architecture-lab/
  AGENTS.md
  program.md
  configs/
    policies/
    campaigns/
    benchmarks/
    approved_grants/
  control/
    policy.py
    capabilities.py
    controller.py
    ownership.py
    usage.py
    resources.py
    queue.py
    recovery.py
  execution/
    supervisor.py
    train.py
    worker.py
    checkpoints.py
  science/
    registry.py
    preflight.py
    evaluate.py
    evidence.py
    profile.py
    select.py
    baselines/
  research/
    context.py
    proposals.py
    literature/
    hypotheses/
    candidates/
    lessons/
  storage/
    events.py
    artifacts.py
    commit.py
    migrations/
  ops/
    status.py
    report.py
    verify.py
    cli.py
  tests/
    unit/
    contract/
    integration/
    fault_injection/
    reproducibility/
    integrity/
  runtime/               # private/ignored local working state
    state.sqlite
    attempts/
    logs/
    checkpoints/
  records/               # approved durable manifests, no secrets
    campaigns/
    event_segments/
    candidate_manifests/
    result_manifests/
    reports/
```

Separate owner/account usage data from public scientific evidence. Raw logs, credentials, private repositories and unapproved data must never enter public Git.

### 12.3 Event schema

```json
{
  "schema_version": 1,
  "seq": 440,
  "event_id": "EV-00000440",
  "event_type": "RUN_EVIDENCE_COMMITTED",
  "campaign_id": "cpu-lm-v1",
  "batch_id": "B-0012",
  "attempt_id": "A-0141-01",
  "run_id": "R-0141",
  "actor": "controller",
  "owner_generation": 17,
  "grant_id": "G-004",
  "timestamp_utc": "<timestamp>",
  "previous_event_sha256": "<hash>",
  "payload": {
    "result_sha256": "<hash>",
    "artifact_manifest_sha256": "<hash>",
    "result_status": "valid"
  },
  "event_sha256": "<hash of canonical record excluding this field>"
}
```

Monotonic sequence, unique IDs, canonical serialization, UTC timestamp, immutable event hash and predecessor hash. This detects accidental changes and corruption; it does not prove tamper resistance if someone can rewrite the entire trusted store. Protect repo/access and preserve independent receipts.

### 12.4 Data schema and constraints

| Table/entity | Essential constraints |
|---|---|
| Campaigns | campaign ID primary; immutable charter and protocol reference |
| Grants | grant ID unique; policy hash, expiry, owner approval, scope and caps |
| Ownership | campaign unique; generation monotonic; no uncertain takeover |
| Batches | batch ID unique; registered job plan and grant |
| Jobs | job ID unique; finite resource envelope and validated DAG |
| Hypotheses | hypothesis ID/revision unique; timestamped preregistration |
| Candidates | candidate ID and snapshot hash, immutable code/config |
| Lineage | unique parent/child/relation; no cyclic derivation |
| Runs | stable logical scientific key by candidate, protocol, seed, budget, cohort |
| Attempts | distinct attempt ID, run reference, state/exit; unique active slot locally |
| Metrics | result ID + metric + dimension unique; unit and provenance required |
| Artifacts | content SHA-256 primary; size/type/authorized location/retention |
| Results | one accepted evidence version per intended run; conflict if same identity has different hash |
| Decisions | evidence references, policy version and interpretation |
| Quota windows | metered window identity; grants, observations, history |
| Reservations | unique per grant/batch/attempt; settlement state and observed usage |
| Events | unique sequence and event ID; append-only history |
| Source notes | source ID, revision, provenance and relevant claims |

Maintain database constraints as well as application checks. Mutable read models/queue state are projections reconstructible from authoritative events. Don't edit observations in place.

### 12.5 Idempotent durable commit

Durable workflows use explicit retry, idempotency and checkpoint semantics; adopt those patterns without installing a complex orchestration stack. [11]

1. Allocate logical run and unique attempt ID; record reservation and start intent.
2. Stage outputs in unique attempt directory; evaluator produces separate result manifest.
3. Validate completeness, content hashes, schema and exact provenance; flush temporary files and atomically rename.
4. Persist authorized content-addressed artifacts and verify remote receipt.
5. Commit marker: append immutable event with result hash and artifact manifest against expected prior durable revision.
6. Update local projections idempotently and resolve job dependencies.
7. Report durable outcome only after verification; release eligible reservations and admit following jobs.

If an artifact upload succeeds but its ledger commit fails, it is staged/orphaned, not a result. Restore by exact hash and reconcile. If commit succeeds but acknowledgement is lost, read the durable marker before any retry. Same ID and same hash is idempotent; same ID with different hash is a blocking conflict.

This gives effectively-once scientific result recording under verified storage semantics. Do not promise exactly-once execution of a numeric job across arbitrary cloud crashes; repeated attempts are possible and must be counted separately.

### 12.6 Retention and durability

Persist compact evidence, proposals, code/source references, metric histories, exact configuration, seeds, failure summaries and lessons. Keep full checkpoints for active resume, selected baselines and important candidates within owner-approved retention. Large weights and full logs are not Git files by default.

Prune only after records are durable, no active/queued job depends on artifact, retention policy permits removal, and a prune event marks the deleted hash/location. Do not claim a pruned or local-only artifact is available remotely. If no authorized checkpoint store exists, document clean retraining and same-task resumption limitations.

---

## 13. S16 — Recovery and failures

### 13.1 Recovery sequence

1. Identify current supported task, verify grant, policy and previous session lifecycle; establish exclusive ownership.
2. Read durable ledger head, verify sequence/hash/protocol artifacts and rebuild local projection if needed.
3. Reconcile unfinished batches, start intents and attempts against actual accessible process metadata.
4. If any prior researcher/task remains active or uncertain, block instead of launching a duplicate.
5. Verify staged artifacts and remote commit receipts by exact ID/hash; replay idempotent projection only.
6. Reconcile quota/runtime reservations; preserve measured and unresolved usage, no refund assumption.
7. Resume a compatible checkpoint only if candidate, data, trainer, optimizer, scheduler, cursor and RNG match and further budget exists.
8. Otherwise record interrupted attempt and, if permitted, a new linked attempt.
9. Return compact report of restored state, missing evidence, blockers and next permissible action.

If local or remote store is unavailable, checkpoint safely if possible, mark local-only or uncertain, and stop new work. Never assert the next task can resume before retrieval is demonstrated.

### 13.2 Failure codes and actions

| Reason | Scope | Action |
|---|---|---|
| E_LEASE_UNKNOWN | Campaign | Block; verify prior hosted task actual status |
| E_GRANT_EXPIRED / E_POLICY_DENY | Batch/campaign | Stop; persist; request fresh owner grant if appropriate |
| E_QUOTA_LIMIT / E_QUOTA_STALE | New model work | Pause, reconcile, no purchase/reset |
| E_RUNTIME_LIMIT | Job/batch | Stop safely; record actual runtime and compatible checkpoint |
| E_HOST_DRIFT | Cohort | Re-probe, rerun controls, suspend rankings |
| E_OOM / E_DISK_RESERVE | Job/system | Abort and record resource evidence; no silent configuration change |
| E_PREFLIGHT | Candidate | Reject or limited repair; preserve failed attempt |
| E_NONFINITE / E_MODEL_EXCEPTION | Candidate | Record divergence/bug; limited retry or abandon |
| E_PROTOCOL_HASH / E_DATA_LEAK | Campaign | Halt, quarantine affected cohort, investigate |
| E_METRIC_INVALID | Run | Invalid; no promotion |
| E_ARTIFACT_MISSING | Run/storage | Verify and reconcile; recreate only if authorized |
| E_COMMIT_UNCERTAIN | Storage | Read exact expected durable marker, no blind retries |
| E_STORAGE_CONFLICT | Campaign/storage | Halt and resolve revision conflict |
| E_PROVIDER_UNAVAILABLE | Batch | Record limitation; resume only through supported path |
| E_OWNER_STOP | Campaign/grant | Initiate/verify termination |
| E_NO_PROGRESS | Campaign | Analyze stagnation and revise research strategy; don't loop indefinitely |

A scientific negative result is not infrastructure failure. Retry transient, idempotent operations with capped backoff only inside grant. Repeated systemic error blocks campaign. The researcher may propose fixes but may not change protected protocol automatically.

---

## 14. S17 — Operations, reporting and owner controls

### 14.1 Interfaces

Proposed CLI contracts, not implemented:

```text
lab doctor --campaign cpu-lm-v1
lab status --campaign cpu-lm-v1 --json
lab grant inspect G-004
lab queue inspect B-0012
lab propose --manifest H-0050.json
lab preflight --candidate C-014
lab run-batch --batch B-0012 --grant G-004
lab pause --campaign cpu-lm-v1
lab stop --campaign cpu-lm-v1 --reason owner-stop
lab verify --campaign cpu-lm-v1
lab recover --campaign cpu-lm-v1 --inspect-only
lab report --campaign cpu-lm-v1 --format md
lab export --campaign cpu-lm-v1 --public --dry-run
```

Grant issuance, owner policy changes, actual hosted start/stop/resume and publication use authenticated supported controls and verified approval; no self-approval flag. CLI status/report is deterministic. An authorized stop command must initiate verified termination rather than merely editing a status record.

### 14.2 Status snapshot

```json
{
  "campaign_id":"cpu-lm-v1",
  "campaign_status":"ACTIVE",
  "researcher_ownership":"verified",
  "active_researchers":1,
  "numeric_job_id":"R-0141",
  "numeric_job_status":"RUNNING",
  "last_progress_utc":"<observed timestamp>",
  "remaining_authorized_jobs":4,
  "batch_deadline_utc":"<deadline>",
  "usage":{
    "mode":"manual_grant",
    "weekly_lab_cap_pp":10,
    "measured_lab_used_upper_pp":null,
    "reserved_pp":null,
    "note":"Percentage usage not currently machine-readable"
  },
  "evidence":{
    "last_durable_event_seq":440,
    "valid_runs":23,
    "confirmed_findings":1,
    "pending_reconciliations":0
  },
  "blockers":[]
}
```

Illustrative values only. Missing information is unknown, not zero. Distinguish actual model reasoning, numeric process active, last heartbeat, session suspended, and uncertain state. Avoid declaring an agent “running” solely because a task entry exists.

### 14.3 Batch and campaign reports

Deterministic report generator builds:

- attempted/valid/invalid/failed/interrupted/rejected/replicated/confirmed counts;
- compute, time, disk, memory, quota/credit/token evidence with uncertainty;
- per-cohort baseline and provisional/confirmed Pareto tables;
- training curves and matched-seed variability, context/recall/efficiency profiles;
- lineage, failure patterns, pending replications, bottlenecks and next gates;
- evidence IDs, source/protocol versions and reproduction commands.

The one researcher supplies a concise scientific interpretation separately. No manufactured discoveries, fabricated uptime or “lots of work” reports without verified evidence.

### 14.4 Notifications

Default: no routine completion or heartbeat spam. Keep internal status in artifacts. Notify owner only for material blockers, budget/permission decision, significant integrity/runtime failure, progress stagnation requiring a strategy decision, or a genuinely confirmed meaningful finding. Report cadence is owner-selected, and alerts/automation depend on verified supported capabilities. Do not create a schedule automatically at design stage.

---

## 15. S18 — Change control, quality assurance and acceptance

### 15.1 Protected harness changes

A proposed change to evaluator, trainer, split, baseline, metrics, authorization, quotas, resource/lease policy or recovery needs:

- explanation and exact affected evidence;
- versioned diff, scientific impact, security and budget assessment;
- known-answer/correctness, adversarial, regression and recovery tests;
- owner approval and frozen release digest;
- controlled migration/rollback and required reference reruns.

No protected changes in a live candidate campaign. Quarantine affected cohorts instead of silently mixing protocol versions.

### 15.2 Mandatory test matrix

| Scenario | Expected result |
|---|---|
| Unknown/stale quota | No unattended launch; finite manually authorized grant only |
| Simulated lab budget exhausted | No new model/batch; safely persist and stop |
| Concurrent account activity | Global reserve honored, attribution marked conservative |
| Weekly reset ambiguity | No double allocation; pause/reconcile |
| Lost usage receipt | Started reservation remains unresolved |
| Two local starts | One researcher/job claim; other rejects |
| Old cloud session unknown after lease expiry | New researcher not admitted |
| Stale generation commit | Reject authoritative write |
| Kill after launch intent | Verify actual prior child status, no blind duplicate |
| Kill during training | Interrupted attempt preserved; restore only valid checkpoint |
| Kill after checkpoint before commit | Staged artifact reconciled by hash; not marked durable yet |
| Lost commit acknowledgement | Inspect exact run marker and resolve idempotently |
| Duplicate result event | No duplicate record, metric or budget accounting |
| Same result ID, different hash | Conflict; prior result preserved |
| Disk full/mid-write interruption | Partial artifact not committed |
| Timeout with descendants | Verified cleanup before slot release |
| NaN, OOM, invalid shapes | Invalid/failed with measured reason |
| Future-token leakage fixture | Preflight/evaluation rejects |
| Candidate fake metric | Trusted result recomputed, fake ignored/rejected |
| Protocol/data hash change | Cohort blocked/quarantined |
| Weak/unstable baseline | No promotion until controls valid |
| Single noisy screen | Explicitly provisional; fresh seeds needed |
| Incomparable hardware | Separate cohorts, no bogus speed claim |
| Missing required metric | Invalid/incomplete |
| Unsupported runtime | Bounded shorter plans or block |
| Fresh-workspace restore | Exact ledger and next permitted action reconstructed |
| Report rebuild | Same counts, evidence references and rule decisions |

Fault injection covers each persistence boundary. Tests simulate quota APIs with a fake adapter before any live communication. Scientific fixtures include known-answer losses, broken/cheating model variants and reproducibility tests. Test owner controls and actual child termination in addition to state displays.

### 15.3 Design acceptance gates

1. **Feasibility:** execute standalone probe and quota/runtime tests before full construction.
2. **Deterministic foundation:** unit tests of policy, state, queue, ownership, budgets, ledger and fake jobs.
3. **Supervisor:** bounded execution, process cleanup, numeric lock and interruption/recovery validated.
4. **Scientific path:** fixed reference, preflight, evaluator, data provenance, matched budgets and result contract pass.
5. **Durability:** restore a clean workspace; reconcile pending attempts and commit receipts without losing/double-counting evidence.
6. **Single-agent campaign:** one finite, real campaign, no subagents, valid measurements and actual usage record.
7. **Quota:** demonstrate manual finite-grant mode; automated telemetry only if accessible and verified.
8. **Continuity:** supported recurrence with proven nonoverlap, stop and recovery; no claim of 24/7 before demonstrated.
9. **Release:** owner-approved, reproducible, licensed and sanitized public example.

---

## 16. Example operational sequences

### 16.1 Normal campaign

Owner approves campaign and bounded grant. One researcher starts through the supported cloud UI. Controller verifies ownership/capabilities, restores evidence and checks baseline/protected release. Researcher registers hypotheses and finite batch. Controller reserves resources, executes sequential numerical work, validates outputs, commits full evidence, and returns a compact summary to the same researcher. Researcher analyzes and proposes next batch only if authorized. At first stop condition, drain, checkpoint, verify persistence and end/pause appropriately.

### 16.2 Target four-hour session (illustrative)

| Time | Action |
|---|---|
| 00:00–00:10 | Restore and plan/preregister new research |
| 00:10–00:20 | Freeze, preflight and reserve jobs |
| 00:20–01:00 | Sequential baseline/control and candidate screens |
| 01:00–02:45 | Remaining screens or predeclared replications |
| 02:45–03:40 | Intermediate tests, ablations or profiling |
| 03:40–03:50 | Drain, verify checkpoints/evidence and durable records |
| 03:50–04:00 | Reasoner interprets batch, records decisions, settles quota; end |

Target only. Actual plan and durations depend on verified hosting limits, workload and budget. One agent, one numeric slot. A failed preflight is archived, not retried endlessly. If actual per-batch usage is 0.20 percentage points, 42/week projects to 8.4 points; if 0.50, it projects to 21. Such examples are not account estimates.

### 16.3 Quota overrun or ambiguity

Hold unresolved reservation, stop new reasoning, finish only authorized safe persistence, notify owner when necessary, measure overhead and adjust conservative budget bound. Do not buy credits, reset limits, change account or launch a separate agent.

### 16.4 Unexpected cloud session loss

Next session detects unresolved ownership. Verify prior actual lifecycle through supported client. If uncertain, block. Validate durable state, reconcile unfinished attempt and cost. Resume matching checkpoint if authorized, otherwise record interruption and new linked attempt. Report unknown state honestly instead of pretending to run 24/7.

---

## 17. Implementation plan after feasibility

### Phase A — Deterministic foundation

Implement typed schemas, IDs, grants/policy validation, local SQLite/event ledger, exclusive one-slot claim, resource and quota reservation functions, pure state transition logic, finite queue and fake executor. Test deliberately malformed inputs, budgets and duplicate/conflicting events. No agent integration required to test these.

### Phase B — Controlled execution

Implement fixed command contracts, subprocess supervisor, deadline watchdog, resource and disk checks, bounded logs, heartbeat and atomic checkpointing. Start with a tiny CPU workload. Test SIGTERM, forced cleanup, invalid outputs, restore and failure handling before real training.

### Phase C — Scientific integration

Implement approved reference trainer and candidate interface, preflight, fixed evaluator, metric contracts, profile and comparison cohorts, candidate registry and deterministic promotion rules. Connect one Codex researcher to compact context/preregistration interface. Execute one finite reference/candidate campaign.

### Phase D — Durable operation and quota

Implement authorized repository/artifact adapter, immutable commit receipts, restart reconciliation and local projection restore. Demonstrate manual finite grants, then supported account telemetry only if actual verified availability. Measure quota per valid result, task overhead and failure rates.

### Phase E — Continuity

Test actual same-task continuation, fresh-task restoration and supported schedule, if available. Verify previous session lifecycle and all nonoverlap conditions. Use measured cadence and cap; no indefinite automatic restart or unsupported keepalive. A true 24/7 target is conditional, not promised.

### Phase F — Open-source readiness

Reproduce a baseline and sample campaign from a clean environment. Review licenses, data access, secret/private-data scrub, sample artifacts, contribution rules and human review of claims. Public release by explicit owner approval only.

### Definition of done

The control system is ready to regulate research only when its supported capabilities are verified, one-agent/one-job policy is enforced within demonstrated threat model, every job needs grant/resource checks, negative evidence is preserved, crashes/retries are reconciled, claim status distinguishes verified data from conjecture, quota is measured or manually bounded, and owner stop works with verified cleanup. Progress is valid scientific evidence rather than number of branches, generated lines or hours consumed.

---

## 18. Decisions reserved for feasibility and owner approval

1. Actual cloud runtime, quota usage, supported continuation and scheduling.
2. Exact pilot budget, research share and reserve for normal ChatGPT/Codex/other project work.
3. Winona repository selected; later publication policy, durable checkpoint storage and any conditional remote ownership service remain open.
4. Candidate isolation available in actual host; cooperative versus adversarial threat model.
5. Model choice and effort, actual duty cycle and useful CPU experiment size.
6. Dataset license/version, fairness tracks, quality/recall thresholds, replication/scale limits.
7. Optional alternate CPU/GPU host if cloud throughput or runtime remains inadequate.
8. Whether and when to enable recurrence, continuous operation or public release.

The design does not require the user to answer minor architecture questions after every experiment. Within the approved charter, the single researcher may choose scientific hypotheses and candidates and perform controlled work. Any change to authority, costs, access, scientific validity, or publication requires verified authorization.

---

## 19. Engineering references

The following official sources support the architecture's control and persistence principles. Source material was consulted December 28, 2026; this specification is an original design, not a reproduction of a third-party implementation. Product capabilities must be validated in the intended deployment.

1. OpenAI, [Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments), hosted VM resources, state recovery, execution modes.
2. OpenAI, [Codex App Server](https://learn.chatgpt.com/docs/app-server), documented usage/goal/lifecycle surfaces and eligibility; not assumed accessible in hosted task.
3. OpenAI, [Scheduled tasks](https://learn.chatgpt.com/docs/automations), scheduling and execution scope.
4. SQLite, [Write-Ahead Logging](https://www.sqlite.org/wal.html), host-local constraints and consistency.
5. Python, [Subprocess management](https://docs.python.org/3/library/subprocess.html), process launch, timeout and cleanup semantics.
6. OpenAI, [Shared usage limits](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits).
7. OpenAI, [ChatGPT rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business), usage credit rates distinct from included quota.
8. OpenAI, [Follow a goal](https://learn.chatgpt.com/docs/use-cases/follow-goals) and [Configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference), bounded goal and client configuration.
9. SQLite, [Transaction control](https://www.sqlite.org/lang_transaction.html), local atomic admission and transactions.
10. Git, [git-push](https://git-scm.com/docs/git-push), remote ref updates and non-fast-forward protection.
11. Temporal, [Activities](https://docs.temporal.io/activities), idempotent side effects, retry and checkpoint patterns (conceptual reference, not an MVP dependency).

For architecture discovery, dataset and scientific-method sources, see the master outline's 35-source research register.

**Bottom line:** Let one researcher do the cognitive work. Let deterministic systems admit, execute, measure, preserve and regulate the science. Before we build those systems, test the cloud assumption the project's economics depend on.
