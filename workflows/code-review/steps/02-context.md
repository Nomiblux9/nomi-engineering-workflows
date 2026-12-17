# Step 02 — context and scope

Collect:

- original repository, resolved mode, baseline, target revision and tree ID;
- the exact changed paths in that snapshot, keeping both sides of renames.
  All paths, including exclusions, must qualify under the docs-only allowlist
  for a nonempty included scope to skip;
- project-supplied context (goal, acceptance criteria, scope, non-goals, known
  trade-offs);
- exclusions from the project profile and the explicit local exclusion list.

The context collector is deterministic and never changes Git state. Reports must
list actual changed files, excluded files, and whether the context file was
available. A missing context file marks Spec as not reviewed but does not skip
deterministic checks.
