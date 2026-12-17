# Step 04 — verify advisory findings

You receive the candidate findings from the semantic review step. For each
candidate, verify it against the actual code and available deterministic
evidence. You may inspect call chains, tests, or command output already
collected. Do not edit source or rerun expensive unrelated checks.

Return JSON matching `schemas/verification.schema.json` with one entry per
candidate. Use the zero-based `finding_index` from the input array exactly once.
Do not infer confirmation from the candidate’s own claims.

- `confirmed`: the code path and failure mode are supported by concrete evidence.
- `refuted`: the claim is contradicted by code, a type, or reproducible evidence.
- `unverified`: evidence is insufficient.

Include a short rationale and evidence references. `confirmed` means the finding
is real; it does not make an AI advisory finding blocking. Only deterministic
gates own the blocking verdict.

Record the verification method as `static-analysis`, `execution`, or
`code-trace`. Do not claim execution unless a command was actually run and its
result is present in the run inputs.
