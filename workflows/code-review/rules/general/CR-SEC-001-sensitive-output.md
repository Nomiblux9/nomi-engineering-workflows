# CR-SEC-001 — Sensitive data in direct output

- **Title:** Direct stdout/stderr or log output can leak sensitive payloads
- **Severity:** high when the payload may contain user, tenant, token, or
  command-line data; medium for non-sensitive debug noise on protocol channels
- **Scope:** code whose stdout/stderr may be part of a protocol or captured by
  logging infrastructure

## Condition

A change writes raw payloads, tokens, credentials, headers, or sensitive
command/path data to stdout/stderr or logs without using the project's approved
diagnostic abstraction and redaction policy. Direct console output on a hook/
protocol path can also corrupt expected output.

## Verification

Trace the data source and output destination. Confirm whether the project has a
controlled logging/response abstraction and whether the value is redacted.

## Preferred enforcement

- Project-specific lint/Semgrep rule for known forbidden output in sensitive
  components (example: AiTrust `AiTrust.Sensor.Runtime` console-output rule).
- Tests/assertions on redaction at logging boundaries.
- Business/project thresholds belong in L3, not in this generic description.
