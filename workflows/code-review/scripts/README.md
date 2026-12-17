# Workflow scripts

In the 0.1.0 vertical slice the deterministic steps `collect_context`,
`filter_findings`, and `generate_report` are implemented as small Python
callables in `nomi_engineering_workflows.engine` and selected by `workflow.yaml`. The
`project_gate` step invokes the L3 project's own deterministic command in a
disposable copy.

Keeping this directory makes it clear where a later workflow version can put
standalone deterministic script entry points once they need to be reused outside
the Python runner. Do not move project-specific AiTrust verification scripts
here; they stay in the project repository as L3 assets.
