# Code-review rules

Rules are layered like the workflow itself:

- **L1 generic** (`general/`, `csharp/` in this workflow): rules that apply to
  any repository using this language/engineering context.
- **L2 technology**: stack-specific implementation examples are grouped under
  `csharp/`.
- **L3 project**: AiTrust-specific rules and executable assets stay in the
  AiTrust repository and are referenced by an L3 profile under `projects/`.

A useful rule is a contract, not a slogan. It names the failure mode, scope,
how to verify it, and the preferred enforcement layer. If a rule can be checked
deterministically, migrate the enforcement to an analyzer, Semgrep rule, test,
or architecture rule and keep this document as the rationale/index.
