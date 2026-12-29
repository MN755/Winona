# Scientific charter

## First question
Can a small causal language model achieve comparable held-out loss and recall at lower compute/time/memory cost than a properly tuned GPT-style baseline? Treat the answer as unknown.

## Initial curriculum (post-pilot only)
- Build sanity controls: tiny bigram/MLP then compact causal transformer. Prove learnability and protected evaluator first.
- Test targeted synthetic recall, copy, associative retrieval and length extrapolation with separate splits/seeds. Then use a licensed, pinned small language-model dataset if approved.
- Establish tuned baseline first; examine one mechanism per candidate: local/global mixing, linear/stateful mixers, recurrence, convolution, gated memory, hybrids. Read and cite closest primary research first.
- Matched-token, matched-time, matched-compute/quality comparison tracks are separate. Record train-only and end-to-end time, parameter counts, estimated FLOPs where supportable, peak RSS, throughput and decoding cost. Avoid comparing perplexities across tokenizers without common denominators.
- Freeze execution/evaluation protocol and data lineage. Check shapes, causality, finite gradients, determinism, no leakage, equivalent incremental decode when applicable. Archive failures.
- Screen cheaply, replicate plausible gains over multiple seeds, test secondary metrics and scale only within authorized resources. Report uncertainty and negative evidence. Label preliminary and noncomparable results honestly.
- Independent owner/human review before public claims. No automated scientific publication and no self-modifying evaluation/budget policies.

## Literature
See docs/RESEARCH_OUTLINE.md §17 (source register) for ASI-Arch, Autoresearch, transformer, state-space, recurrent and linear attention work, scientific-method references and public sources. Verify relevant source revisions and licenses during implementation; this is an original research pipeline, not a copy of another project.

## Success
A reproducible independently evaluated finding, not lines of code, generated candidates, runtime, token counts or apparent novelty. Repeated null findings are evidence; do not cherry-pick improvements or make a weaker baseline to win.

## Non-negotiable quality floor

[QUALITY_STANDARD.md](QUALITY_STANDARD.md) governs every future research campaign. Computational efficiency is the research question, not permission to lower the research standard. Preregister, protect validation, compare tuned baselines, retain all observations, reproduce, and report the actual scope. The deterministic internal quality gate is a required integration before real candidate promotion; runtime pilots remain feasibility evidence only.
