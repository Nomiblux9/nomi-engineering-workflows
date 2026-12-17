# Step 01 — pstack-style orchestration

This is the top methodology layer, not an external tool invocation.

1. Read the goal, acceptance criteria, scope, non-goals, and known trade-offs
   from the context file. If it is absent, record `Spec 未审查`; do not invent
   requirements.
2. Classify the change: docs-only, config/script, product behavior,
   security-sensitive, or runtime/platform.
3. Select a verification strategy appropriate to that class. The deterministic
   baseline in `workflow.yaml` is mandatory. Add deeper checks for higher risk.
4. Record the selected strategy and rationale in the report before tool output.
5. After evidence is collected, decide what must be rerun. The orchestrator may
   add or repeat checks but may never waive a deterministic failure.
6. When a defect class recurs, produce a `Constraint Candidate`; do not change
   the constraint inside this read-only review task.
