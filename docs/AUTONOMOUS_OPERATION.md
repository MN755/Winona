# Winona autonomous operation — finite campaigns, not manual babysitting

## Operating contract
The single researcher runs an authorized scientific goal across turns. Deterministic code owns experiment sequencing, admission, validation, checkpoints, prior reservations and stop decisions. Never ask for a confirmation that already exists in the same task, or for an intermediate screenshot merely because the previous stage completed. No additional researcher, nested Codex, credential access, remote publication of private state, background keepalive or automatic paid spending.

**One-time authorization:** owner provides a finite phase budget, approved stage list and task nonoverlap. The controller consumes the entire envelope once, derives per-stage grants and checks the actual receipts. It does not reset budget, reread a screenshot as current, or make up model usage. If a stage fails or the next stage is not allowed, stop and preserve evidence. No recurring session is authorized by the pilot.

## Same-task autonomous campaign (implemented)

Use the existing task containing the actual F0/F1 private receipts. Fast-forward tracked files only; preserve .winona-private. Read AGENTS.md and config/policy.json. Run the test suite. Do not duplicate completed stages.

1. Obtain any genuinely available documented quota telemetry in the running client. If unavailable, use the existing qualifying manual snapshot with its original timestamps, conservative headroom and cumulative reservations. The existing 5-point pilot reservation is not released automatically. Do not assume an authorization to increase that cap.
2. If the owner explicitly approves additional finite stages and quota reservations in one message, fill templates/campaign.json once in .winona-private/campaigns/. A goal can delegate objective validation of previous local receipts and prerequisites for this specific envelope. A campaign grant is not permission to adjust its own scope.
3. Campaign deadline must include the sum of all stage wall ceilings and fit in the snapshot validity and weekly reset window. If no qualifying telemetry exists and the full approved sequence will not fit, select an explicitly authorized prefix if permitted by owner, or stop before launch. Do not extend the snapshot age, change its timestamp, overrun the reset, or acquire a fresh grant under a fabricated reading.
4. Run:
   ```sh
   python -m unittest discover -s tests -v
   python pilot/campaignctl.py validate --campaign .winona-private/campaigns/approved.json
   python pilot/campaignctl.py run --campaign .winona-private/campaigns/approved.json
   ```
5. The controller inspects previous finished receipts, validates summary/config/checkpoint evidence, and records a private campaign journal. It derives at most one one-use grant per authorized stage, charges prior reservations, starts one bounded foreground numeric process, validates its evidence, and continues only on success. No new LLM call occurs between stages. A used campaign ID is never replayed. An abnormal receipt or uncertain prior campaign blocks automatic takeover. The campaign lock and per-job lock are host-local only.
6. F5-local deliberately interrupts a 60-second CPU Torch workload after a checkpoint and resumes in a new process with identical seed/configuration and cumulative counters. PASS means same-VM checkpoint recovery only; NOT TESTED for a freshly provisioned cloud task.
7. F2 runs the fixed CPU Torch workload for 7,200 numeric seconds with a 7,500 second process ceiling, after F5-local passes and only if supported client/runtime limits permit. The objective is to measure uninterrupted hosting duration, not scientific novelty.
8. Save all actual summaries, checkpoint hashes, timestamps, private quota evidence or unavailable markers and gate decisions. Report one concise summary at campaign end, not per heartbeat.

Current finite controller intentionally does not start arbitrary candidate training. Protected training/evaluation foundation, scientific campaign admission, durable storage, and safe recurrence remain the implementation work after pilot.

## One persistent Codex goal (supported where available)

OpenAI's published documentation describes a durable /goal that can continue work across turns toward a verifiable stop condition. Use it in the **same** Winona task if the control is present; never open another agent or invoke a nested Codex client to obtain it. A goal is a bounded objective, not proof of infinite hosted uptime or automatic restart after its end.

Recommended objective (adapt only within owner's explicitly authorized scope):
- Verify prior evidence and run the authorized finite feasibility campaign without interim prompts.
- Report observed host runtime and recovery, quota telemetry availability, and limitations.
- Work on deterministic control-plane implementation/test fixtures as separately authorized; no unapproved numerical campaign, budget increase, or public push. Complete the goal at its declared boundary or stop on a real blocker.
- Use an actual provider-enforced goal token budget if the current supported client exposes it and the owner approved a cap. Record goal tokens actually measured, not estimated quota percentage. If unavailable, do not claim the cap exists. No replacing a goal to erase prior accounting.

Sources (consulted 2026-12-28): [Follow a goal](https://learn.chatgpt.com/docs/use-cases/follow-goals), [Codex App Server](https://learn.chatgpt.com/docs/app-server), [Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments), [Scheduled tasks](https://learn.chatgpt.com/docs/automations), [Shared usage](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits).

## Quota monitoring capability test

The documented Codex App Server includes account/rateLimits/read and rate-limit update notifications, plus account/usage/read for token-activity summaries. The current cloud task may have no authorized access to this client interface. Check only existing advertised tools/client controls or a documented authenticated interface already exposed to this task; do not discover private endpoints, read host/session tokens, call undocumented service APIs, start another agent or log into a different account. Report AVAILABLE, UNAVAILABLE or INCONCLUSIVE with specific evidence.

pilot/quota_snapshot.py accepts a genuine already-authorized rateLimits/read result saved privately and normalizes an explicitly confirmed weekly quota bucket. It rejects wrong window, missing data and a reported provider limit. It does not fetch the response, authenticate, infer bucket identity or calculate per-task billings. Never manufacture a result to obtain admission. Live usage when available is shared across workloads and still requires reservations, reset handling and conservative attribution. Automatic polling/refresh is a future adapter that requires verified client integration; parser tests are not proof of working telemetry.

## Path to unattended long-term operation

- **Preferred:** a supported same-task goal, durable task lifecycle, real account usage telemetry and a finite goal/campaign budget. Read quota automatically at admission, maintain reservations, pause at reserve or provider warning, and checkpoint. Owner approves research scope and a recurring budget policy once; no per-experiment approval or daily screenshots.
- **Fallback if telemetry is not exposed:** an explicitly accepted finite campaign with a verified model/goal budget (if available), fixed number of model sessions and numerical jobs, deadline and conservative reservations. Fixed caps reduce risk; without fresh account telemetry they cannot enforce an actual percentage of shared account allowance. An alternate production policy that does not rely on a fresh snapshot must be explicitly approved after measurement, including acceptance of the inability to guarantee the reserve; it is not implemented in the P0 launcher. Do not mistake the four-hour manual pilot snapshot tolerance for a viable daily operating model.
- **Continuation after goal completes:** validate the supported scheduler's actual behavior, persistence and exclusive nonoverlap. Current cloud docs distinguish independent task workspaces and recovered saved state. Web scheduled tasks do not retain a worktree between runs; generic scheduling does not establish access to the existing Winona VM. No unattended cross-VM dispatch until the lease/persistence and state restoration gates pass. Do not launch a new scheduled agent on the assumption that it will magically share the old VM.

## Notify only for real reasons
Budget/authority exhausted; unsupported host/runtime/recurrence; unrecoverable or integrity failure; meaningful validated scientific discovery; or requested campaign summary. Store routine training results and progress in private machine-readable evidence. No per-experiment notifications or repeated authorization questions.
