# Winona autonomous operation — finite campaigns, not manual babysitting

## Operating contract
The single researcher runs an authorized scientific goal across turns. Deterministic code owns experiment sequencing, admission, validation, checkpoints, prior reservations and stop decisions. Never ask for a confirmation that already exists in the same task, or for an intermediate screenshot merely because the previous stage completed. No additional researcher, nested Codex, credential access, remote publication of private state, background keepalive or automatic paid spending.

**One-time authorization:** owner provides a finite phase budget, approved stage list and task nonoverlap. The controller consumes the entire envelope once, derives per-stage grants and checks the actual receipts. It does not reset budget, reread a screenshot as current, or make up model usage. If a stage fails or the next stage is not allowed, stop and preserve evidence. No recurring session is authorized by the pilot.

## Same-task autonomous campaign (implemented)

Use the existing task containing the actual F0/F1 private receipts. Fast-forward tracked files only; preserve .winona-private. Read AGENTS.md and config/policy.json. Run the test suite. Do not duplicate completed stages.

1. Obtain genuinely available documented quota telemetry if exposed. If unavailable, use a qualifying manual snapshot, or the explicit finite-unmetered authorization below. Prior reservations are not released automatically. Never assume authority to increase the cap.
2. If the owner explicitly approves additional finite stages and quota reservations in one message, fill templates/campaign.json once in .winona-private/campaigns/. A goal can delegate objective validation of previous local receipts and prerequisites for this specific envelope. A campaign grant is not permission to adjust its own scope.
3. Campaign deadline must include the sum of stage wall ceilings. Snapshot mode must fit the true observation validity and reset window. Finite-unmetered mode uses the separate three-hour deadline and the last known weekly reset boundary. Without either authority, stop before launch. Never redate a reading or fabricate quota data.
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

## Finite-unmetered fallback (implemented for the remaining pilot only)

The actual account percentage is unobservable when the supported client has no quota reader. The owner may explicitly authorize a one-time bounded workload despite inability to verify the global reserve (no daily screenshot). This is not a bypass of provider restrictions or a promise that actual usage stays within a percentage. The original reserve remains a preference and is reported NOT_VERIFIABLE. By default all grants still require a qualifying snapshot.

After explicit owner acceptance in the same task, set in the **private** campaign:
- accounting_mode: finite_unmetered
- accept_unverified_global_reserve: true
- telemetry_status: UNAVAILABLE; telemetry_evidence_ref: actual private capability evidence
- global_remaining_pp: null; usage_observed_utc: null. Keep the old screenshot and timestamp separately as historical evidence, never as a live reading.
- usage_reset_utc: last known reset boundary; no execution crossing it.
- preserve prior reservations. The fixed fallback permits only F5-local (up to 1 reservation point, 60 numeric seconds / 240 wall seconds) and F2 (up to 2 points, 7200 numeric seconds / 7500 wall seconds), up to 3 additional points, at most 8 cumulative bookkeeping points, one single task, a maximum three-hour envelope, no replay and no recurrence.
- Use actual provider goal/token budget controls if supported and separately authorized. Never treat a prompt, estimated reservation, numeric runtime cap, or absence of a meter as a provider model-token cap.
- Continue the existing goal; no replacement goal or task merely to refresh accounting.

Use campaignctl, not a standalone unmetered stage grant. Unmetered child grants must match the active campaign journal and authorized stage. No new quota screenshot required for this specific accepted envelope. Failed or unknown work stops, prior reservations stay charged, actual account quota remains unmeasured, and no additional pilot or scientific workload is admitted under this fallback.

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
- **Fallback if telemetry is not exposed:** an explicitly accepted finite campaign with a verified model/goal budget (if available), fixed number of model sessions and numerical jobs, deadline and conservative reservations. Fixed caps reduce risk; without fresh account telemetry they cannot enforce an actual percentage of shared account allowance. A production policy without live telemetry still needs an explicit standing risk decision and verified bounded recurrence. The finite-unmetered P0 pilot is implemented, but does not authorize recurring or scientific campaigns. Do not mistake the four-hour manual pilot snapshot tolerance for a viable daily operating model.
- **Continuation after goal completes:** validate the supported scheduler's actual behavior, persistence and exclusive nonoverlap. Current cloud docs distinguish independent task workspaces and recovered saved state. Web scheduled tasks do not retain a worktree between runs; generic scheduling does not establish access to the existing Winona VM. No unattended cross-VM dispatch until the lease/persistence and state restoration gates pass. Do not launch a new scheduled agent on the assumption that it will magically share the old VM.

## Notify only for real reasons
Budget/authority exhausted; unsupported host/runtime/recurrence; unrecoverable or integrity failure; meaningful validated scientific discovery; or requested campaign summary. Store routine training results and progress in private machine-readable evidence. No per-experiment notifications or repeated authorization questions.
