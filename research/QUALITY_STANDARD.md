# Scientific integrity and research-quality floor

## Budget limits quantity, not validity

Winona is a **researcher**, not a benchmark-score factory. The purpose of batching is to spend fewer model turns on waiting, log parsing and repetitive work, so the single researcher can concentrate on substantive design, mathematical reasoning, prior art, serious debugging and interpretation.

Neither manual nor unmetered accounting authorizes a weaker scientific protocol. Never shorten an already preregistered comparison asymmetrically, remove a necessary baseline, omit negative trials, reduce the number of required replications, turn off validation, select a cheaper model solely to inflate output, or treat a pilot throughput benchmark as an architecture finding. When authority/compute is insufficient, run fewer complete experiments, defer scale-up, or archive an incomplete result. Budget reservations do not replace actual evidence.

The initial medium-effort recommendation is an economic starting point, not a permanent intelligence ceiling. Use the best authorized researcher model/effort for tasks requiring original hypotheses, mathematical derivations or careful scientific debugging. If additional effort or a model change materially exceeds authorized resources, queue the high-value question for a properly approved research batch rather than making a weak guess. Do not add another researcher or silently raise spend. Ordinary deterministic scripts handle iteration, scoring, profiling, persistence and comparison, without model calls inside training.

## Research and development cycle

1. **Literature and question:** review primary research and original implementation where available; record the closest known mechanism, exact differentiator, known limitations, why the hypothesis matters, and license/attribution. Prior art is not optional for novelty statements.
2. **Hypothesis and cost model:** specify equations or pseudocode, causal information flow, compute and memory costs (including inference state/cache), predicted behavior against a tuned baseline, clear failure criteria and tradeoffs. Design the smallest high-information test that distinguishes the proposed mechanism.
3. **Freeze the experiment:** register code and protocol hashes before training, including training/evaluation dataset identity, tokenizer, independent evaluator, environment, seeds, primary/secondary metrics, fair matching rule and meaningful thresholds. Keep an append-only record; a changed protocol is a new comparison, not a rewrite of history.
4. **Build and preflight:** test forward/backward shapes, finite gradients, causal masking or recurrence, deterministic data order, no train/eval leakage, handling of padding and state, numerical stability and incremental/full decoding equivalence if applicable. Baseline must actually learn and use a reasonable tuned configuration. Protect evaluator, dataset splits and baseline from candidate changes.
5. **Screen:** use a small CPU budget and clearly labeled preliminary cohorts. Compare like with like, record both numerical and end-to-end costs, and archive every attempted run with its status. A screen can justify more testing, never a general efficiency claim.
6. **Replicate:** investigate promising or contradictory effects with independent preregistered paired seeds, frozen budgets and guard metrics. Initial gate requires at least three paired seeds, and consistent direction/minimum effect across every pair. Three seeds are a minimum for internal prioritization, not statistical significance. Report uncertainty and sensitivity to seeds; do not conceal negative seeds or stop early on a favorable result unless the stopping rule was preregistered.
7. **Ablate and stress:** isolate the mechanism against tuned and parameter/compute-matched baselines. Assess held-out loss, recall and long-context extrapolation, training stability, peak memory, throughput and incremental decoding, as relevant to the claim. A speed improvement that silently damages quality fails the appropriate quality guard. Analyze tradeoffs honestly rather than forcing a single winner.
8. **Confirm generality:** scale and transfer to independent held-out tasks/data when feasible, verify reproduction from a clean environment and archived artifacts. Keep final test data sealed until the preregistered evaluation point; no iterative optimization against the final test set. If evidence only covers tiny CPU models, the claim only covers that regime. Do not extrapolate to frontier models.
9. **Review and preserve:** record implementation, experiment configuration, data lineage, runs, failure reasons, uncertainties and what would falsify the conclusion. Produce a short research note separating hypothesis, result, limitations, and next experiment. Independent owner/human review before public scientific claims.

## Operational quality gates

The new research/quality_gate.py is a deterministic **internal result-classification module**. templates/research_comparison.json is deliberately invalid until filled with preregistered values. The gate expects paired baseline/candidate run records, hashes, actual metrics and independently produced integrity flags. It checks:

- At least one complete paired seed for screening; at least three distinct preregistered paired seeds for internal replication.
- No duplicate/extra seed-role pairs, missing runs, hidden failed runs, or changed preregistration.
- Immutable baseline and candidate code identities, comparable trainer/evaluator, dataset/split/tokenizer and environment hashes.
- Explicit baseline sanity, causality, finite gradients, leakage checks, independent evaluation, artifact integrity and protocol compliance. Decode equivalence when required.
- Exact matched-token counts; for matched wall/compute tracks, explicitly preregistered tolerance not exceeding 5% in this initial policy. Matched-quality uses a preregistered target/tolerance in common metric units. The right track depends on the scientific claim; report other tracks separately.
- Predeclared minimum primary gain and one or more secondary guard metrics; every replicate must meet them for the conservative internal promotion rule. Mixed outcomes and failures remain useful evidence for future hypotheses.
- Missing, interrupted, malformed, nonfinite or incomparable results cannot promote. No result ever automatically authorizes publication.

The strict all-pairs rule is a conservative *prioritization* policy, not a universal statistical test. A mixed result may motivate a separately preregistered follow-up; it must never be relabeled after removing inconvenient pairs. For defensible strong claims, quantify uncertainty, consider multiplicity and selection effects, replicate on fresh data/seeds, conduct ablations and scope review.

The module does **not** authenticate self-reported JSON, detect leakage by looking at hashes, measure statistical significance, enforce preregistration timestamps, train models, or prove the actual independent evaluator exists. The post-pilot controller must freeze manifests at admission, bind records/hashes to real immutable artifacts and protected evaluation, count all attempts, and call this gate before internal candidate promotion. Do not remove this requirement to improve budget utilization. Synthetic unit tests demonstrate the comparison logic, not valid scientific findings.

## Metric hierarchy

Objective is verified insight per unit of total research resource, not raw LLM output, number of experiments, number of branches, generated novel names, or tokens processed per second.

Every campaign tracks:
- validated, falsifiable hypotheses and rationale;
- complete comparable experiments and independently reproduced outcomes;
- negative findings, incomplete work and reasons;
- effect sizes and uncertainty, quality/resource tradeoffs, and evidence quality;
- numerical compute, researcher usage or uncertainty, and context-preservation cost.

Use exploration diversity and evidence to choose the next hypothesis. Batch the work to reduce supervision and leave high-quality research reasoning intact; preserve concise but traceable evidence and actual artifacts, not destructive summaries. If resource scarcity prevents a credible experiment, mark it deferred rather than manufacturing a result.

## Current status

Phase 0 pilots measure runtime, recovery and workload admission. None constitutes a scientific finding. Candidate training is still gated off in the active policy. The comparison gate is implemented and tested on synthetic fixtures; independent evaluator integration, real baselines, candidate experiments and actual research quality are not yet demonstrated. Never imply a passing runtime test verifies this quality standard.
