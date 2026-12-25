---
name: nomi-code-review
description: Runs the installed Nomi workflow for an explicitly requested Nomi CR.
---

# Nomi Code Review

Run this workflow only when the user calls `$nomi-code-review` or explicitly
asks to run Nomi CR. Keep the target repository read-only during review.

Installed runner command prefix (argv as JSON):

```json
__NOMI_RUNNER_ARGV__
```

Run this exact command prefix from the target repository. Quote each path as a
shell argument. Append only options the user requested, such as `--project`,
`--repo`, `--mode`, `--base`, `--head`, `--structure-scope`, `--out`, or
`--instrument ocr` / `--instrument openqodex`. The prefix defaults to the
complete Codex CR. Pass `--adapter none` if the user requests only the gates.

If the command reports PROFILE_REQUIRED, inspect the target's CI, test, and
build configuration read-only. Propose a profile with a real gate. Wait for
the user's confirmation before writing it or running formal CR. The gate must
work from a disposable copy. The profile has this shape:

```yaml
name: project-name
workflow: code-review
gates:
  deterministic:
    source: "."
    command: ["the-project-test-command"]
```

A development checkout with the unexpanded placeholder requires running
`python install.py` to install the skill and Runner together.

Read the generated reports even when the command exits with status 2. Report
the deterministic verdict, scope and mixed-checkout notice, review coverage,
actionable findings, and both report paths. Keep incomplete Codex steps
separate from the deterministic verdict. Do not edit, stage, commit, push,
merge, or run the project checks outside the workflow.
