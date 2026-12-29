# Scientific core — initial implementation

This is the transition from infrastructure feasibility to scientific method. The CPU pilot is not a research result. This core is implemented for controlled verification, not unrestricted training.

## Existing components

- **data.py:** reproducible synthetic key/value associative-recall instances, unique keys/values, separate seeded train/development/final-test streams and exact disjointness checks. Immutable examples, dataset and vocabulary fingerprints. The objective is final-token recall; it is not a natural-language corpus or a general intelligence benchmark.
- **models.py:** small causal attention/Transformer and GRU reference implementations, with common token vocabulary and output shape. Neither is presumed tuned or a novel architecture. Parameter counts differ and are measured; never claim parameter-matched comparisons without a parameter-matched cohort.
- **trainer.py:** a fixed-step CPU training primitive with deterministic batch ordering, exact input-token and supervised-target counts, AdamW, finite-gradient validation and clipping. This is a cooperative primitive, not a standalone research launcher. There is no CLI accepting arbitrary candidate code.
- **evaluator.py:** separate development/final-test evaluation on frozen splits and answer-only targets, loss and recall accuracy, no optimizer or model updates. Tests check prefix causality and unchanged weights. Prefix recomputation is not incremental decoding efficiency.
- **ledger.py:** local SQLite immutable manifest, unique planned seed/role reservation, terminal artifact receipt and file digest verification. Does not accept unplanned seed/role pairs; never overwrites a failed or successful outcome. Assembles records for quality_gate.py only after checking actual artifact bytes. Host-local, cooperative, not protected against a workspace administrator rewriting the DB/files; future independent evaluator authority is essential.
- **readiness.py:** read-only dataset integrity and installed-package presence check, no training.

## Reproduce readiness

From the repository root, use the pinned CPU PyTorch environment verified by the pilot:

```sh
python -m research.core.readiness
python -m unittest discover -s tests -v
```

The two Torch test cases are tiny unit fixtures covering both reference models, shape/causality, three optimizer steps, exact accounting, and frozen development evaluation. They do not validate learnability, scientific replication, or generality. The setup workspace has no Torch, so those cases must run in the target environment. Do not reinterpret skips as passes.

## Next controlled milestone — reference calibration

After the owner authorizes a bounded initial scientific campaign, integrate protected supervisor, execution admission, protocol hashes, real artifact binding, and independent evaluator dispatch:

1. Verify actual pilot receipts (F0, F1, F5-local, F2), same-host lifecycle and scope. Fresh-task restoration and live quota access are still unverified; keep the initial scientific campaign in the same task. No new agent or recurring scheduler until verified.
2. Validate Torch fixtures on the actual host. Validate resource/time caps and termination with failure injection. A frozen campaign needs a private approved grant, one-task/nonoverlap evidence, max numerical jobs and wall deadline, zero paid spend, protected policy, and a distinct explicit accounting decision if actual quota remains unavailable. Existing pilot reservations are not released. The previous finite-unmetered pilot grant does not authorize scientific training.
3. Establish baseline learnability before architecture comparison: preregister the baseline tuning space and fixed train/development splits; compare loss and recall against a fixed chance/uniform control. Tune on development only, archive every attempt; freeze the best applicable reference. Never lower a threshold after seeing the outcomes. Use multiple independent seeds for any confirmation.
4. Verify the controlled training/evaluation path replays a seeded configuration and produces actual evaluator-signed or independently bound records. Keep held-out final-test results sealed until the preregistered confirmation. Enforce both exact matched data exposure and independent matched-time cohorts where appropriate. Failed, interrupted or unmatched runs stay incomplete.
5. Use the protected quality gate for internal promotion and require replicate evidence, secondary quality guards, real resource profiles and ablations. No new candidate launches until the evaluator, ledger, admission and anti-leakage boundaries operate together.
6. Only then permit Winona's single researcher to generate novel candidate mechanisms within a finite scientific envelope. Batch deterministic training; spend model reasoning on literature, design and analysis. If quota cannot be measured, state that limitation and adhere to the explicitly accepted workload and goal boundaries instead of promising a percentage cap.

Synthetic recall is the first targeted mechanism benchmark, not the whole research program. Expand to multiple synthetic tasks (copy, retrieval, local pattern and length extrapolation), then a versioned and licensed natural-language dataset as described in the master outline. Fix architecture parameter/compute comparisons upfront. Never extrapolate small synthetic results to frontier LLMs.

## Limitations to resolve

Training/evaluation code is in one Python environment and is not adversarial isolation. The researcher still has access to its workspace; true protected execution/evaluator isolation and immutable durable storage are not proven. SQLite is local, so cross-VM leases and resume need separately verified remote persistence. Scientific admission and control-plane integration remain work, not implied by this module. Normal operation must not invoke fixture primitives to bypass the active candidate-training policy.
