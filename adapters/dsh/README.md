# DSH adapter

Implemented in `src/nomi_engineering_workflows/adapters/dsh.py`.

## Command

Default: `dsh --profile headless --json -`.

Set `NOMI_WORKFLOWS_DSH_COMMAND` to override, either as a JSON string list or a shell-like
string. The runner appends `--profile headless --json -` and writes the prompt
to stdin.

Packaged Desktop layout (check local installation paths; do not commit machine
paths):

```powershell
$env:ELECTRON_RUN_AS_NODE = '1'
$env:NOMI_WORKFLOWS_DSH_COMMAND = '["C:\\Users\\<user>\\AppData\\Local\\Programs\\DeepSeek Harness\\DeepSeek Harness.exe","C:\\Users\\<user>\\AppData\\Local\\Programs\\DeepSeek Harness\\resources\\app.asar\\dsh\\node_modules\\@deepseek-ai\\dsh\\lib\\bin.js"]'
nomi-engineering-workflows run code-review --project projects\aitrust-desktop-sensor.yaml --repo C:\Project\cpvnext-aitrust --adapter dsh
```

The packaged help output was observed to expose `dsh --profile <name>` and the
installed `dsh-headless` README documents the one-shot contract. This project
does not include credentials. The headless profile uses launch-environment/API
key credentials rather than GUI saved login; a real model run has not been
performed during 0.1.0 validation. The adapter's process protocol, final-event
parsing, JSON extraction, schema validation, and failure handling are covered
by `tests/test_dsh_adapter.py` using a fake launcher.

## Response contract

- stdout: newline-delimited events; the last `{"type":"final", ...}` event holds
  `text` with the final answer.
- Non-zero exit, missing final event, non-completed reason, invalid JSON, or
  schema violation raises `AdapterError`.
- Errors are recorded on the advisory step. They do not hide deterministic
  evidence, and they never turn BLOCKED into PASS.
