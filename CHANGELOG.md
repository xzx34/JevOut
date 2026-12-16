# Changelog

## 0.3.0 - 2026-12-16

This release holds the code of "JevOut: One Sentence of Natural Context Can Redirect Decision
Models".

- Replace the optimizer with the procedure of the paper: 16 one-sentence additions in the first
  round, then up to three rounds that refine the four additions with the highest target probability,
  with a verifier from a second model family.
- Add the compared methods in the same loop: label-only feedback, the archive variant, TAP-style,
  PAIR-style and AddSent-style construction, repeated sampling, length-matched repeated sampling, and
  an untargeted control.
- Add `experiments/`: the eight decision models, decision lists with fixed target options, pinned
  dataset sources with a build script, and scripts for the runs, the tables and the human evaluation.
- Attach the records of every run to the release and generate `docs/results.md` from them.
- Simplify the input to one decision per line and add a command target and an OpenAI-compatible
  proposer and verifier.
- Remove the 0.2.0 optimizer, its independent-generation and repeatability tools, and their
  documentation. They remain available under the tag `v0.2.0`.

## 0.2.0 - 2026-10-08

This release accompanies the revised JevOut arXiv manuscript.

- Add independent-root generation with separate accepted-call and proposal
  budgets, batch stopping, and optional reuse of saved units and fixed targets.
- Add fixed-context repeatability evaluation with fresh local requests,
  preselected contexts, clean controls, and per-repeat predictions.
- Add a complete offline demo using a deterministic synthetic target.
- Publish a paper figure and machine-readable aggregate results, including the
  independent-generation comparison, human validation, and repeatability samples.
- Document paper settings, output formats, target integration, and small-budget
  usage. Update the paper citation to the seven-author version.
- Add tests for the new controls, budget accounting, cache bypass, and CLI paths.

The adaptive optimizer and its prompts retain their 0.1.0 implementation.

## 0.1.0 - 2026-09-24

Initial public release: strict JSONL input, deterministic rendering, Jev/HTTP/
callable target adapters, clean evaluation, probability-guided context
optimization, one-shot controls, frozen-context transfer, tests, and CI.
