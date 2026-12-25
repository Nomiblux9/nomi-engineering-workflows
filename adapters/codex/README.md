# Codex adapter

Use the installed `$nomi-code-review` skill or pass `--adapter codex` to the
Runner. The adapter starts separate ephemeral `codex exec` turns in read-only
mode. Each turn starts outside the target checkout and can query a dedicated
evidence server for the pinned Git diff, source, baseline history, and gate
logs. The Runner executes the configured gates. The adapter disables shell,
app, memory, web, and subagent access and avoids loading user MCP servers.

It uses the Codex CLI's existing login. It reads the configured top-level
model and reasoning effort from the user's Codex configuration so the turns
do not need a separate API key. It validates the final JSON against the step
schema and records the CLI version, model when reported, and available usage.
A failed turn leaves its review coverage incomplete and preserves the
deterministic verdict.

The default launcher is `codex` on PATH. Advanced deployments can set
`NOMI_WORKFLOWS_CODEX_COMMAND` as a JSON argv list or shell-like command.
