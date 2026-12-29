# Start here — owner and Codex Cloud handoff

## Owner setup (manual; no task is launched by setup)

1. Connect Winona to Codex Cloud using the supported GitHub environment flow. Select **MN755/Winona**, branch `main`. Use a dedicated hosted environment; no laptop or other project needed.
2. Select a standard-speed moderately capable model at medium reasoning effort where available. Record actual identity rather than assuming model availability.
3. Start exactly one manual task. No schedule, multi-agent workflow, fast mode or additional paid credits. Verify no unfinished Winona task.
4. Before initiating a workload stage, confirm an explicit finite quota allocation, a qualifying usage snapshot/reset window, remaining reserve, single-task authority and deadline. Use the first-party Usage display or supported telemetry. Do not add account screenshots or quota records to GitHub.
5. F0 smoke uses only Python. For the Torch stages, approve an exact CPU PyTorch build for the actual Python/host, install via the supported environment setup, and record version and installation overhead. No other dependency installation required for F0-smoke. If unavailable, stop at the smoke result, do not substitute it for ML evidence.

## Paste into the agent's first task (initialization, not training authorization)

> You are Winona's only researcher. Read AGENTS.md, START_HERE.md, STATUS.md, config/policy.json and docs/PILOT_RUNBOOK.md. Verify the bootstrap and run the read-only hardware probe and tiny stdlib unit test suite. Confirm model/effort and supported task lifecycle/timeout if exposed. Do not spawn agents or other tasks, install unapproved packages, publish changes, run a hosted training stage, or use paid credits. Ask me for the F0-smoke grant parameters and before/after usage readings, if not supplied. Return one concise readiness report. Wait for authorization before starting the first pilot workload.

Once owner grants F0-smoke, use the runbook to create a private one-use grant and launch exactly that stage. If the owner has already provided unambiguous parameters in the task, no redundant question is needed. Reuse an unconsumed owner authorization and prior model/effort/speed/nonoverlap confirmations for unchanged scope. The manual pilot snapshot can be up to four hours old with a conservative deduction and no reset crossing. Request a new observation only when actually necessary. Never refresh a timestamp without a new observation. A launch authorization is not approval to increase duration or to publish operational data.

## Reading order after successful authorized feasibility

1. docs/CONTROL_PLANE.md §17 and §15
2. docs/RESEARCH_OUTLINE.md §§5–13
3. research/CHARTER.md
4. Draft implementation plan from these specifications; present evidence, not a claim that the control plane already exists.

Large documents need not be injected into every reasoning turn. Use the focused agent instructions and relevant sections; update a compact private handoff after each run. Do not restart tasks simply to reset context or limits.

## Continuing an existing task

For subsequent finite sequences, read docs/AUTONOMOUS_OPERATION.md and use pilot/campaignctl.py. Prefer an available same-task /goal, not repeated prompts, with explicit limits and one campaign-boundary report. Do not assume a goal can be restarted automatically after termination.
