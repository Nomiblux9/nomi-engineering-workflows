# Changelog

## Unreleased

- Pin staged, working-tree or commit-range review snapshots. Auto prefers a changed index.
- Preserve all mandatory gate results, restrict docs-only skips and require independent finding verification.
- The AiTrust profile now allows restore because snapshots omit ignored build caches.

- Renamed the distribution, Python package, CLI command, and environment variables to `nomi-engineering-workflows`.
- Added optional OCR (Alibaba Open Code Review) and OpenQodeX advisory instruments to `code-review`, with repeatable `--instrument` selection, normalized findings tagged by source, per-instrument status/raw artifacts, and failure isolation from deterministic verdicts.
- Added a thin Claude Code skill at `.claude/skills/nomi-code-review/` for invoking the runner and reporting evidence without changing deterministic semantics.
- Added an implemented Claude Code print-mode adapter (`--adapter claude`) for `semantic_review` and `verify_findings`, and made the Claude Code skill default to `--adapter claude --instrument ocr --instrument openqodex` so users do not pass those flags.

## 0.1.0 - 2026-12-15

- Initial independent `code-review` workflow vertical slice.
- Added a Python runner for `script`, `project_gate`, and `agent` steps.
- Added JSON Schemas for semantic findings, finding verification, and final reviews.
- Added the DSH adapter contract and a working headless-command adapter.
- Added evaluation metrics and an initial small benchmark seed set.
- Added the L3 AiTrust Desktop Sensor profile referencing its existing verification assets.
