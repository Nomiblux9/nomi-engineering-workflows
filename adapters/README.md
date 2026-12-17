# Agent adapters

The workflow core never hardcodes one coding agent. Adapters implement one
operation:

```python
invoke(AgentRequest) -> AgentResponse
```

`AgentRequest` carries `step_id`, rendered `prompt`, JSON `schema`, `cwd`,
`run_dir`, and timeout. The adapter must return a JSON object validated against
the schema. The runner records duration and any reported usage.

## Support status in 0.1.0

| Adapter | Status | Mechanism |
| --- | --- | --- |
| DSH | **Implemented; contract-tested with fake one-shot CLI** | `dsh --profile headless --json -`, final NDJSON event, JSON extraction + schema validation |
| Claude Code | **Implemented; contract-tested with fake one-shot CLI, plus live smoke** | `claude -p --output-format json`, stdin prompt, JSON result envelope, schema validation, read-only tool allow-list |
| Codex | Interface documented only; not executed/verified here | expected non-interactive `codex exec` adapter |
| Copilot | Interface documented only; not executed/verified here | expected CLI/agent mode must be verified before claiming support |

Other agents can use the deterministic runner without an adapter (`--adapter
none`). Adding an adapter must not alter the workflow, schemas, project rules,
or deterministic gate semantics. Never silently fall back from a requested
adapter failure to PASS; AI steps are recorded as `ERROR`/`NOT_RUN`.

OCR (Alibaba Open Code Review) and OpenQodeX are **advisory review instruments**,
not coding-agent adapters. They are implemented under
`src/nomi_engineering_workflows/instruments/`, selected with repeatable
`--instrument ocr` / `--instrument openqodex`, recorded under
`advisory.instruments`, and never change the deterministic verdict. See the
top-level README sections "Optional advisory instruments" for command
overrides, output normalization, and platform notes.

See each subdirectory for the intended command surface, credential boundary,
and verification checklist.
