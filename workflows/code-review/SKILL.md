---
name: code-review
description: Evidence-first Code Review using the portable nomi-engineering-workflows runner. Use before submitting code for review or merging.
---

# Code Review

## Entry

Run the portable runner for the target project. Do not copy this workflow into a
project or depend on one agent's private format.

```bash
nomi-engineering-workflows run code-review --project <project-profile.yaml> --repo <repo> --out <run-dir>
```

Agent steps use `--adapter claude` or `--adapter dsh`; deterministic steps
always run through the Python runner. When no adapter is available, the runner
still executes deterministic gates and records AI steps as `NOT_RUN`.
Optional advisory review instruments are selected explicitly with repeatable
`--instrument ocr` and/or `--instrument openqodex`; they never change the
deterministic verdict and failures are recorded on their advisory records.
Use `python -m nomi_engineering_workflows` when the console script is not installed.

With an adapter, the runner selects shared [Code Taste](../../skills/code-taste/SKILL.md)
pages from changed lines and language. Default `--taste-mode auto` starts with
compact guidance. For complex findings name the applicable IDs and describe
the exception in `design_question` so the verifier receives the relevant full pages.
Use `--taste-mode lite`, `--taste-mode full` or `--no-taste` for comparisons.
Keep the CR rule ID and cite applicable principles only as supporting metadata.
Review the merged candidates from every source in a fresh verification pass.
Require a binding contract, pinned citation, trigger, consequence and a check
against allowed alternatives before confirmation. Leave unspecified guarantees
unverified, including assumptions about fair scheduling. Use the effective
decision in `review.json` when summarizing results.

## Principles (pstack-inspired orchestration)

- State the goal and the smallest change that satisfies it before reviewing details.
- Prefer executable evidence over opinions. A model's confidence is not evidence.
- Choose verification strategy from change type and risk; never skip the
  project's deterministic baseline to save time.
- Report only actionable, located findings. Do not manufacture style nitpicks.
- Distinguish `confirmed`, `unverified`, and `refuted`; never present a
  hypothesis as fact.
- Do not modify source, stage, commit, push, or create a PR during review.
- Recurring defect classes become `Constraint Candidates`; only a separate
  implementation task turns them into architecture, types, rules, tests, or CI.
- AI review is advisory. Roslyn, tests, deterministic analyzers, and safe
  runtime evidence own the blocking verdict. A user override is recorded as
  `USER_OVERRIDE`, never as `PASS`.

## Inputs

- Target repository and L3 project profile.
- `.scratch/pre-commit-review/context.md` when the project profile supplies it.
- Pinned snapshot and explicit exclusions. Use `--mode staged` for pre-commit,
  `--mode working-tree` for current files or `--mode range --base BASE --head HEAD`
  for two commits. Default auto prefers a changed index. Report the resolved mode
  and tree ID, and include every gate in `deterministic.gates`.
- Tool output and evidence recorded by the runner.

## Output

`review.json` must validate against `schemas/review.schema.json`. The rendered
`report.md` follows this order:

1. pstack-style orchestration strategy, scope, exclusions, Spec status
2. deterministic Pyramid commands and evidence
3. advisory findings and verification status
4. Constraint Candidates
5. blockers and final verdict

Advisory findings from DSH, OCR, and OpenQodeX are kept under `advisory` and
tagged with their source. OCR/OpenQodeX native output stays under
`<out>/instruments` for evidence; neither tool can turn a deterministic
`BLOCKED` into `PASS` or a deterministic `PASS` into `BLOCKED`.
