# Repository instructions

For requests to write code, fix bugs, or refactor, load the
[Code Taste skill](skills/code-taste/SKILL.md) before the first edit. Use its
risk-scaled checks: inspect direct callers and related tests for small changes.
For public APIs, data, compatibility, concurrency, or cross-module refactors
(including behavior-preserving ones), follow the full
[contract discovery procedure](skills/code-taste/references/code-write-contracts.md).

If relevant requirements conflict, surface the evidence and the impact before
editing the affected behavior. Continue under an explicit resolution when one
exists. Ask for a decision when the conflict changes the implementation and no
applicable source resolves it.
