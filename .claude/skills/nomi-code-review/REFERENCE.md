# Nomi Code Review skill reference

The skill is a thin Claude Code entry point. The executable behavior remains in
the repository's Python runner and `workflows/code-review/workflow.yaml`.

## Workspace layout

- Canonical source: `<root>/.claude/skills/nomi-code-review/`.
- User-level install: `~/.claude/skills/nomi-code-review/` (copy the whole folder).
- Keep this skill in sync with the repository copy when editing it.

## Output artifacts

The CLI prints the absolute paths after every run:

- `<out>/review.json` — machine-readable orchestration, scope, deterministic
  evidence, advisory findings/instruments/steps, blockers, verdict.
- `<out>/report.md` — rendered evidence-first report.
- `<out>/steps/collect_context.json` — collected scope and context status.
- `<out>/deterministic.stdout.log` and `.stderr.log` — project gate evidence.
- `<out>/instruments/ocr.json` and OCR logs — when OCR was selected.
- `<out>/instruments/openqodex/` — native OpenQodeX reports when selected.

If `--out` is omitted, the runner uses `<root>/runs/<workflow>-<UTC timestamp>`.

## Status meanings

- Workflow verdicts: `PASS`, `BLOCKED`, `SKIPPED`, `USER_OVERRIDE`.
- Deterministic gate: `PASS`, `BLOCKED`, `NOT_RUN`, `SKIPPED`.
- Advisory aggregate: `COMPLETED`, `PARTIAL`, `NOT_RUN`.
- Per agent/instrument step: `COMPLETED`, `PARTIAL`, `ERROR`, `NOT_RUN`,
  `SKIPPED`. A selected advisory tool failing records `ERROR`; it must not hide
  deterministic evidence or change the deterministic verdict.
- Finding verification: `confirmed`, `refuted`, `unverified`.

## Current AiTrust profile

`projects/aitrust-desktop-sensor.yaml` runs
`sensor/desktop-sensor/verification/Invoke-DeterministicReview.ps1`
in a clean disposable copy without local build caches. Restore may require package access. Its concrete deterministic checks, in order, are Roslyn
build (nullable/analyzers/CA2016), ArchUnitNET HookManagement boundary test,
and Semgrep Runtime rule. A missing Semgrep CLI blocks this gate by design.

The runner implements two model-backed adapters: `--adapter claude` invokes
Claude Code print mode, and `--adapter dsh` invokes DSH headless mode. This
skill defaults to Claude for `semantic_review` and `verify_findings`; OCR and
OpenQodeX are separate advisory instruments that the skill enables by default.
Explicitly omit them only for a deterministic-only request.

The Claude adapter passes the prompt on stdin, reads a single JSON result
envelope, validates the extracted answer against the step schema, and limits
Claude to `Read`, `Grep`, `Glob`, and read-only `git` subcommands. It uses the
Claude Code CLI's configured authentication; a missing login or failed schema
check is recorded as an advisory `ERROR`, never as a deterministic failure.

## Troubleshooting

- `Unknown workflow` or missing workflows: verify `NOMI_WORKFLOWS_HOME` or that
  the editable install points at this repository.
- Advisory `ERROR`: read the instrument record's `error`, `stdout_log`,
  `stderr_log`, and raw output path. OCR needs a working configured provider;
  OpenQodeX needs an authenticated supported reviewer environment.
- Claude semantic/verify failure: inspect `advisory.steps.semantic_review` or
  `verify_findings` for `error`; check `claude --version` and CLI login, or
  override the launcher with `NOMI_WORKFLOWS_CLAUDE_COMMAND`.
- Never repair a failed gate by editing the report, dropping files from scope,
  or overriding the verdict silently.
