# Codex adapter contract (planned)

Status: **interface only, not executed or verified in 0.1.0**.

The intended non-interactive entry is the OpenAI Codex CLI's `codex exec` (or
current equivalent) invoked for one semantic step. Before implementation:

1. Verify exact command-line flags against the installed version's help.
2. Pass the rendered step prompt through stdin or an argument without shell
   interpolation.
3. Capture structured final output; Codex may emit progress around it, so use a
   documented machine-readable mode where available and extract the final JSON.
4. Validate against `AgentRequest.schema`; return `AgentResponse(data, raw_text,
   usage)` where usage is whatever the CLI actually reports (cost is optional).
5. Run the adapter's contract tests with a fake CLI and one real smoke run.
6. Never commit credentials or alter the workflow/runner contract to fit a
   particular agent.

Expected user invocation once implemented: `nomi-engineering-workflows run code-review ...
--adapter codex`, with a command override environment variable following the
same pattern as DSH.
