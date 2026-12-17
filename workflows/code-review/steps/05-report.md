# Step 05 — report

The runner renders the report deterministically from structured results; no
model writes free-form verdicts.

Required order:

1. pstack-style orchestration strategy and rationale; scope, exclusions, and
   Spec context status.
2. Deterministic Pyramid evidence for every gate, including command, exit code, duration and output logs.
3. Advisory findings with verification status (`confirmed`, `refuted`,
   `unverified`). AI findings never change the deterministic verdict.
4. Constraint Candidates (or `NONE`).
5. Blockers and final verdict.

Output is `review.json` validated by `schemas/review.schema.json` plus rendered
`report.md`. A user override is recorded explicitly as `USER_OVERRIDE`; it is
never relabelled as PASS. The run leaves the target working tree untouched.
