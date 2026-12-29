# Winona status — initialization

**Current stage: P0 / initial feasibility.** No hosted workload or recurrence verified. Manual finite pilot snapshot tolerance revised; no automatic recurrence enabled.

| Gate | State |
|---|---|
| Public bootstrap and design | Prepared |
| Stdlib local tests | PASS in setup workspace; 31 synthetic tests; repeat in target host |
| F0 host probe + smoke | NOT TESTED in target Codex Cloud |
| F0 Torch control | NOT TESTED |
| F1 30-minute Torch comparison | NOT TESTED |
| F5 interruption and fresh-task recovery | NOT TESTED |
| F2/F3/F4 extended durations | NOT TESTED; optional and gated |
| F6 consecutive scheduled/continued batches | NOT TESTED; disabled |
| Full control plane | DESIGN ONLY |
| Scientific baseline/candidates | NOT STARTED |
| Weekly quota cap and pilot allowance | NOT GRANTED |
| Durable private checkpoint storage | NOT CONFIGURED |

Actual task IDs, usage, grants, runs, metrics and environment details are private. Track them in ignored local state and a separately authorized persistent store when available. No permanent hosted state is assumed. Scope changes, verified gate decisions and sanitized public milestones may be published only with owner authorization.
