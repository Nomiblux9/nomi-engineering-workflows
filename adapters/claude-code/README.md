# Claude Code adapter

Implemented in `src/nomi_engineering_workflows/adapters/claude.py` and selected
with `--adapter claude`.

## Command

Default: `claude -p --output-format json`. Override the launcher with
`NOMI_WORKFLOWS_CLAUDE_COMMAND` as a JSON list or shell-like string.

The adapter:

- sends the rendered workflow prompt and required JSON Schema instructions on
  stdin;
- uses `--no-session-persistence`, `--permission-mode dontAsk`, and
  `--permission-prompts none`;
- restricts built-in tools to `Read`, `Grep`, `Glob`, and read-only git
  subcommands (`git diff`, `status`, `log`, `show`, `rev-parse`, `ls-files`);
- reads the single JSON result envelope from print mode, extracts the final
  answer (or `structured_output` when present), and validates it against the
  step response schema;
- records elapsed time and reported fields such as `total_cost_usd`,
  `duration_ms`, `num_turns`, and token `usage`.

Non-zero exit, an `is_error: true` envelope (for example not logged in),
missing/invalid JSON, no final result, or schema violation raises
`AdapterError`. The engine records the advisory step as `ERROR`; deterministic
evidence and verdict are unaffected.

The adapter contract is covered by `tests/test_claude_adapter.py` with a fake
one-shot CLI. A live smoke on 2026-12-16 also completed both `semantic_review`
and `verify_findings` against a controlled fixture. It uses the Claude Code CLI's configured model and
authentication; this repository does not store credentials or hardcode a
workstation path.

## Related skill wrapper

`.claude/skills/nomi-code-review/SKILL.md` lets Claude Code operate the runner
and defaults to `--adapter claude --instrument ocr --instrument openqodex`.
The skill is an instruction/entry layer; this module is the actual adapter that
fills `semantic_review` and `verify_findings`.
