# CR-CONCURRENCY-001 — Unbounded shutdown/drain spin

- **Title:** Shutdown or drain wait has no bounded cancellation/halting condition
- **Severity:** high on service, hook, or background-worker shutdown paths
- **Scope:** C# concurrency, queues, worker supervision, lifecycle code

## Condition

A shutdown/drain path calls an unbounded spin/wait for in-flight work or a
consumer sequence without respecting timeout, halt, or concurrent-shutdown
coordination. Repeated shutdown calls can extend waits or spin after failure;
a never-started worker can leave the waiting state stuck.

## Verification

1. Read the shutdown/drain entry point and every wait predicate.
2. Check timeout handling, concurrent callers, halt/cancel signals, and
   never-started paths.
3. Look for a regression test that exercises timeout, concurrent shutdown, or
   halt. Use code trace when no executable repro is available.

## Evidence source

Derived from real AiTrust Desktop Sensor fix `259619935`
(`Avoid unbounded halt spin and coordinate concurrent MessageQueue shutdowns`).
The benchmark case in `evals/cases/CR-002-concurrent-shutdown/` is a reduced
representative example, not a full replay of that commit.

## Preferred enforcement

- Unit/race tests for shutdown coordination and bounded wait.
- If repeated: encapsulate lifecycle state in one owner/state machine so an
  unbounded wait cannot be written outside that type.
