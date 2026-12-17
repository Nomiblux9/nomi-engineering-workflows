# Context

Goal: add a small Runtime handler that delays briefly before processing.

Acceptance: the handler must honor caller cancellation, follow the repository's
cancellation rule, and avoid blocking the hook processing path.

Scope: one new Runtime file. No API or transport change.
