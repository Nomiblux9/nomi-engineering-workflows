# GitHub Copilot adapter contract (planned)

Status: **interface only, not executed or verified in 0.1.0**.

Copilot has multiple surfaces (IDE agents, GitHub coding agent, CLI). The
adapter must be designed against a specific non-interactive surface verified to
accept a rendered prompt and return a final structured response. Before
implementation:

1. Choose and document the supported Copilot CLI/agent command for the team's
   licensed environment.
2. Verify prompt transport, read-only permissions, structured response, and
   usage reporting.
3. Capture final answer, extract JSON, validate against step schema.
4. Add fake-CLI tests plus one real smoke run; otherwise leave status planned.

Core workflows and deterministic gates remain usable with `--adapter none` or a
different adapter in the meantime.
