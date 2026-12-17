# Code-review evaluation seed

Each case contains:

- `before.patch` — the change under review (small controlled or representative example).
- `context.md` — goal, acceptance criteria, scope, non-goals.
- `expected.json` — ground-truth expected findings and provenance.

These cases are a seed benchmark, not a statistically representative sample.
Run the workflow (or an agent) on a case and save its final `review.json`
under a results directory; then score it with:

```bash
nomi-engineering-workflows eval \
  --expected workflows/code-review/evals/cases/CR-001-missing-cancellation-propagation/expected.json \
  --predicted runs/<run>/review.json
```

Metrics:

- `TP`: expected finding matched one-to-one by a reported finding.
- `FP`: reported finding not matching any expected finding.
- `FN`: expected finding with no matching report.
- `precision = TP / (TP + FP)`, `recall = TP / (TP + FN)`, `F1` harmonic mean.
- Matching uses expected rule id + file + line tolerance when available;
  otherwise file plus any expected keyword. Refuted advisory findings are not
  counted as predicted.
- adapter runtime and reported usage should be attached when available.

Known provenance: CR-005 is a reduced representation of real AiTrust fix
`259619935` (`Avoid unbounded halt spin and coordinate concurrent MessageQueue
shutdowns`). CR-001/002/003 are controlled examples grounded in the repository's
CA2016, ArchUnitNET, and Semgrep checks; CR-004 is a negative control.
