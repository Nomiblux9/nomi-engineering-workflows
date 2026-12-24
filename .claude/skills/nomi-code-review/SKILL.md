---
name: nomi-code-review
description: Runs the Nomi Engineering Workflows evidence-first code-review runner for local Git changes and returns deterministic gate evidence plus optional advisory findings. Use when asked to run "Nomi CR", "nomi-code-review", the code-review workflow from C:\Project\nomi-engineering-workflows, or an evidence-first pre-commit review with a Nomi project profile.
---

# Nomi Code Review

Drive the existing `code-review` workflow through its Python runner. Do not
reimplement its gates, replace deterministic evidence with your own opinion, or
edit the target during a review.

## Non-negotiable rules

- The review is read-only: do not edit, stage, commit, push, open a PR, or run
  fix steps unless the user separately asks after seeing the report.
- Deterministic gates own `PASS` / `BLOCKED`. DSH, OCR, OpenQodeX, and your own
  comments are advisory and cannot waive a failure.
- Use `--user-override-reason` only when the user explicitly requests an
  override. It records `USER_OVERRIDE`, never `PASS`.
- Report tool status honestly: `ERROR`, `PARTIAL`, and `NOT_RUN` are not
  successful reviews. Never invent findings, coverage, usage, or test results.
- Never print or commit credentials. OCR and OpenQodeX use their own provider
  or reviewer configuration.

## Resolve the runner

On this workstation the repository root defaults to
`C:\Project\nomi-engineering-workflows`; honor `NOMI_WORKFLOWS_ROOT` when set.
Resolve the runner in this order:

1. `NOMI_WORKFLOWS_BIN`, when set.
2. `<root>\.venv\Scripts\nomi-engineering-workflows.exe` on Windows.
3. `<root>/.venv/bin/nomi-engineering-workflows` on Linux/macOS.
4. `nomi-engineering-workflows` or `python -m nomi_engineering_workflows` on PATH.

If the runner is unavailable, stop and show the user the install commands from
`<root>/README.md`; do not simulate the workflow.

## Choose inputs

- `--repo <path>`: the target Git repository. Use the current repo or the path
  the user supplied.
- `--project <profile.yaml>`: use an explicitly supplied profile. The known
  AiTrust Desktop Sensor profile is
  `<root>\projects\aitrust-desktop-sensor.yaml` and applies only to
  `C:\Project\cpvnext-aitrust`. For another project, ask for a profile or help
  create one with a real deterministic gate; never invent a passing command.
- Use `--mode staged` for pre-commit, `--mode working-tree` for all current
  files, or `--mode range --base <commit> --head <commit>` for a commit range.
  Without a specific request, auto selects the index when staged changes exist.
- Structure and naming review focuses on the diff by default. Pass
  `--structure-scope full` when the user asks for a repository-wide structure
  or naming review, independently of the Git snapshot mode.
- `--out <dir>`: optional. Omit it to use the runner default under
  `<root>\runs`, or pass a user-chosen output directory.
- **Default advisory set:** for a normal review always pass
  `--adapter claude --instrument ocr --instrument openqodex`. The user does not
  need to name them: Claude Code runs `semantic_review`. OCR and OpenQodeX
  contribute candidates before Claude independently checks the merged list in
  `verify_findings`. The default `--taste-mode auto` starts compact and expands
  relevant Code Taste pages during verification. Report only independently
  confirmed, contract-backed defects as established findings.
  Pass `--no-taste` when the user requests a comparison without them.
- Omit an optional step only when the user explicitly asks for a
  deterministic-only run or asks to skip that tool. Use `--adapter dsh` only
  when the user explicitly prefers DSH over Claude. Never pass both adapters.

## Execute

PowerShell pattern:

```powershell
$runner = "C:\Project\nomi-engineering-workflows\.venv\Scripts\nomi-engineering-workflows.exe"
& $runner run code-review `
  --project "C:\Project\nomi-engineering-workflows\projects\aitrust-desktop-sensor.yaml" `
  --repo "C:\Project\cpvnext-aitrust" `
  --adapter claude `
  --instrument ocr `
  --instrument openqodex
$code = $LASTEXITCODE
```

Append `--out <dir>` only when the user chose an output location. The runner
prints the `review.json` and `report.md` paths. CLI exit codes: `0` for
`PASS`/`SKIPPED`/`USER_OVERRIDE`, `2` for `BLOCKED`, `1` for input/runtime
errors. Advisory tool failures do not change these exit codes; report them
honestly from `review.json`.

## Interpret and report

Read the generated `review.json` and `report.md`; do not infer results from the
exit code alone. Report, in this order:

1. Final verdict and deterministic status, each gate in `deterministic.gates`, and blockers.
2. Resolved mode, tree ID, reviewed and excluded files, docs-only/skipped state, and Spec context status.
3. The `structure` section, including scope, check failures, new or worsened
   violations, any reported existing issues, and Agent opinions with coverage.
4. Each other advisory source separately: `advisory.adapter` and its `steps`
   (`claude` by default), then `advisory.instruments.ocr` and `.openqodex`
   status, finding count, and any error or warning. State clearly when a tool
   did not run, was partial, or failed (for example missing login/provider).
5. Actionable findings grouped by source, preserving severity and verification
   status (`confirmed` / `refuted` / `unverified`). Keep advisory findings
   separate from deterministic blockers.

Link the generated `report.md` and `review.json`. Do not rewrite `BLOCKED` or
`USER_OVERRIDE` as `PASS`. If the user then asks for fixes, work only on the
findings they name and rerun the review afterward.

See [REFERENCE.md](REFERENCE.md) for artifacts, status meanings, and
troubleshooting.
