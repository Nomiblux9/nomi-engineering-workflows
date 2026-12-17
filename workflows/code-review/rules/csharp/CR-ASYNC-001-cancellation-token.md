# CR-ASYNC-001 — Cancellation token propagation

- **Title:** Missing cancellation token propagation
- **Severity:** medium by default; high when the call blocks a bounded hook or
  shutdown path
- **Scope:** C# async/background code that accepts a `CancellationToken`

## Condition

An async method or callback accepts a `CancellationToken` but calls a method
that has a cancellable overload without forwarding the token, or discards it
without an explicit `CancellationToken.None` decision.

## Verification

1. Trace the called method signature and confirm it accepts a cancellation token.
2. Confirm the token is available in the caller's scope and no intentional
   decoupling comment/decision exists.
3. Prefer the Roslyn `CA2016` diagnostic as deterministic evidence.

## Preferred enforcement

- **Roslyn analyzer:** CA2016 as an error for product code (`src/**/*.cs`) was
  introduced in the AiTrust Desktop Sensor L3 profile on 2026-12-15.
- Add a focused test when cancellation behavior matters at runtime.

## False positives

- The callee has no cancellable overload.
- The API deliberately decouples lifetime; the code states why and passes
  `CancellationToken.None` explicitly.
- Generated code excluded from the project's deterministic baseline.
