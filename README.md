# Nomi Engineering Workflows

**Versionable, executable, evaluable engineering workflows.** The core is
agent-neutral: a Python runner owns deterministic steps, JSON contracts, and
evaluation; thin adapters connect optional coding-agent CLIs for semantic steps,
and optional advisory instruments add independent second opinions.
Codex, Claude Code, Copilot, and DSH are consumers, not owners, of the workflow.

Current status: **0.1.0 vertical slice**, only the `code-review` workflow is
implemented. This is our own declarative YAML contract, not a native Codex,
Claude, or Copilot format.

[Nomi Code Taste](skills/code-taste/SKILL.md) is a standalone skill for coding, refactoring and read-only design review. The project links it under `.agents/skills/code-taste` for discovery. See the [usage and principles](skills/code-taste/README.md). The [review runner](#code-taste-in-review) loads relevant pages for agent reviews. See the [Java and C# blind benchmark](benchmarks/cr6/README.md) and [historical patches and context costs](benchmarks/cr61/README.md).

For coding in this repository, agents that read repository instructions load
Code Taste before their first edit. They check affected callers, tests and
contract history, and surface conflicting requirements before editing the
affected behavior. See the [repository instructions](AGENTS.md) and
[code-writing specification](skills/code-taste/references/code-write-contracts.md).

## Layout

```text
workflows/code-review/
  workflow.yaml                 executable step graph for this runner
  SKILL.md                      generic agent entry and principles
  steps/                        orchestration and review/verify instructions
  schemas/                      findings, verification, final review JSON Schema
  scripts/                      reserved for standalone deterministic scripts
  rules/                        L1/L2 generic rule contracts (C#, general)
  examples/                     illustrative structured result
  evals/                        small ground-truth benchmark seed + docs
src/nomi_engineering_workflows/ portable Python 3 runner, schemas, evals, adapters, instruments
adapters/                       agent adapter contracts and per-agent notes
projects/                       L3 project profiles (AiTrust Desktop Sensor)
knowledge/                      generic engineering knowledge / references
CHANGELOG.md
```

Project-specific rules and verification stay in the project repository. The
new repository does not copy AiTrust's ArchUnitNET test, Semgrep rule, CA2016
configuration, or business knowledge. The L3 profile references them.

## Quick start (Windows PowerShell)

```powershell
cd C:\Project\nomi-engineering-workflows
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\nomi-engineering-workflows.exe list
.\.venv\Scripts\nomi-engineering-workflows.exe run code-review `
  --project .\projects\aitrust-desktop-sensor.yaml `
  --repo C:\Project\cpvnext-aitrust `
  --out .\runs\aitrust-code-review
```

Agent steps and independent advisory reviews are opt-in at the CLI; the bundled
Claude Code skill enables Claude, OCR, and OpenQodeX by default for its runs.
At the CLI, select them explicitly:

```powershell
.\.venv\Scripts\nomi-engineering-workflows.exe run code-review `
  --project .\projects\aitrust-desktop-sensor.yaml `
  --repo C:\Project\cpvnext-aitrust `
  --out .\runs\aitrust-code-review `
  --adapter claude --instrument ocr --instrument openqodex
```

On Linux/macOS use `python3 -m venv .venv`, `.venv/bin/python`, and
`.venv/bin/nomi-engineering-workflows`. `python -m nomi_engineering_workflows` is equivalent when the
package is installed or `src/` is on `PYTHONPATH`.

## Choosing a review snapshot

The CLI prints the resolved mode and Git tree ID. Use a fresh output directory
outside the target repository or an ignored output path. Git 2.31+ is required.

| CLI | Content reviewed |
| --- | --- |
| `--mode auto` (default) | Index when it differs from HEAD, otherwise the working tree. In a mixed checkout only staged changes are reviewed. |
| `--mode staged` | Exactly the index. Use explicitly in pre-commit hooks, including hooks with a temporary Git index. |
| `--mode working-tree` | Current Git-addable content including untracked, non-ignored files. A local edit may undo a staged change. |
| `--mode range --base <commit> [--head <commit>]` | Compare the two resolved commit trees directly. Target defaults to HEAD. Use the merge base as the base if desired. |

The runner captures the selected content once using a private Git index and
object directory. No checkout, staging or commits happen in the source repo.
Each gate works on a fresh copy of its configured subtree. Each reviewer gets
a fresh temporary Git repository with the baseline as HEAD and the selected
tree staged. Use `git diff --cached` there. An initial commit uses an unborn
baseline. See `scope.repository`, `scope.mode`, `scope.base`, `scope.head`
and `scope.tree` for provenance. Later edits require another review.
A working-tree tree ID identifies the inputs but uncommitted objects are temporary.

Ignored local context and exclusions are captured separately when configured.
Other ignored caches are absent. The AiTrust profile now allows restore on a
clean copy, so it may require package access. Gate command directories must stay
inside the copy. Even `disposable_copy: false` operates on an isolated copy.
Submodules and links outside the snapshot are rejected. Temporary copies
isolate changes between steps but do not sandbox executable project commands.

Only ordinary non-executable files matching `README.md`, `CHANGELOG.md`,
`CONTRIBUTING.md`, `docs/*.md` or `docs/*.rst` may skip by default. Profile
`docs_only_globs` replaces this case-sensitive list (fnmatch, * spans /).
An empty list disables skipping. Both paths of renames and excluded changes
count toward the decision. An empty review scope still runs the baseline.

Every manifest `project_gate` invocation is required. Add another step with
a distinct step ID and a matching profile gate to run additional checks.
`deterministic.gates` preserves the ordered results and separate log paths.
Legacy command and exit fields describe the first failure or first success,
with total duration across gates. Missing or failing required gates block.
The original explicit override records the blockers and is never labeled PASS.

All advisory candidates start unverified. A unique zero-based verification index
with a valid verdict is required to confirm or refute a finding. Missing,
duplicate and out-of-range indices leave affected claims unverified, record
warnings, and degrade advisory coverage to PARTIAL. Valid independent decisions
for other indices survive.

## What the runner does

For `code-review`, `workflow.yaml` drives these steps:

1. `collect_context` — pin the selected Git tree and collect changes,
   project context file, and exclusions. Pure docs changes return `SKIPPED`.
2. `deterministic_verification` — copy the configured verification source into
   a disposable directory and run the L3 project command there. Any non-zero
   exit, missing tool, or timeout returns deterministic `BLOCKED`.
3. `semantic_review` — optional agent step via an adapter, response validated
   against `schemas/findings.schema.json`.
4. `ocr_review` — optional Alibaba Open Code Review via `--instrument ocr`.
5. `openqodex_review` — optional OpenQodeX via `--instrument openqodex`.
6. `merge_findings` — group matching paths, lines and normalized titles in
   `candidates.json`. Keep all observations, sources, rule IDs and highest severity.
7. `verify_findings` — one fresh adapter invocation checks every grouped claim
   against the pinned tree, including tool findings if semantic review failed.
   Empty input or no adapter skips this step.
8. `filter_findings` — apply independent decisions. A zero-based `duplicate_of`
   can join differently worded claims only to an earlier root with the same
   confirmed or refuted outcome. Conflicts retain both and degrade coverage.
   Final `candidate_indices` link back to the original verification inputs.
9. `generate_report` — validate against `schemas/review.schema.json` and write
   `review.json` and `report.md`.

### Code Taste in review

Agent reviews enable `--taste` by default. The runner pins the read-only section
and selected reference text from [`skills/code-taste`](skills/code-taste/SKILL.md)
under the workflow home. Keep this directory alongside `workflows/` when deploying.
The compact version contains each selected heading and first decision paragraph.

| Option | Semantic review | Independent verification |
|---|---|---|
| `--taste-mode auto` (default) | Compact | Expand relevant pages for complex candidates |
| `--taste-mode lite` | Compact | Compact |
| `--taste-mode full` | Full routed pages | Full routed pages |
| `--no-taste` | Disabled | Disabled regardless of mode |

No option adds an agent call. The router uses included paths and changed lines
in the pinned index, with Java and C# guidance in addition to general principles
and design patterns. Docs-only, configuration-only and adapter-free runs inject
no pages. Missing references degrade advisory coverage and leave gates intact.

In auto mode, a concrete candidate can include a short `design_question` and
applicable `taste_ids` to check an exception. Two specific principles on one
observation also trigger expansion. Scope and general behavior IDs do not
count toward that threshold. A single C# event or async resource ID, a Java
Builder ID with the Builder pattern, or a concurrency observation in a file
routed to C# async resources can qualify. Severity and tool votes alone never
trigger expansion. Selection uses each original observation before combining
pages, so merged claims cannot combine unrelated tags to trigger escalation.
Only preselected pages are eligible. Each page appears at most once per prompt.

`review.json` records mode, version, applicable IDs by file, full pages, reasons
and UTF-8 Taste prompt bytes per agent step in `advisory.taste`. Findings retain
`rule_id`, contributing `rule_ids`, and only applicable `taste_ids`. See
[Phase 7 cost replay](benchmarks/cr7/README.md).

### Contract verification

Every confirmed candidate, including tool findings and runs with `--no-taste`,
needs an independent `contract` record. The verifier specifies the requirement,
trigger, observed outcome, counterexample checked, and supporting citation.
Allowed bases are API, project specification, test, caller reliance, invariant
and compatibility. Use the one-based line in the supplied trimmed `context`,
`index:relative/path` for the pinned tree, `base:relative/path` for its baseline,
or `history@<full-commit-id>:relative/path` for a commit in the baseline's history.
The quote must be an exact substring of the cited line. See the
[verification instructions](workflows/code-review/steps/04-verify.md).

The runner checks the fields and citation against the pinned input. The verifier
judges whether that evidence binds the caller. A reproduced behavior without
a demonstrated guarantee remains unverified. Explicitly permitted behavior
is refuted. A valid unverified decision counts as completed review. A missing
or unmatched citation on a confirmation leaves it unverified and records
partial coverage. Inspect `review.json` for the effective decision and
`verification.json` for the adapter response. Tool-only runs remain unverified.
Semantic review can supply structured evidence citations at the review and
finding levels. The runner validates each citation and records invalid entries
as partial coverage. An unresolved conflict includes two distinct verified
citations and an explanation. Its effective decision is `unverified`.
AI decisions never alter deterministic blockers or the gate verdict.
The [Phase 8 blind benchmark](benchmarks/cr8/README.md) varies the business
contract while keeping the Java and C# patches fixed. It measures both discovery
and independent verification. [Phase 8.1](benchmarks/cr81/README.md) uses
historical Commons IO and MoreLINQ patches with downstream callers, versioned
acceptance tests and conflicting interface documentation.

The report order is fixed: pstack-style orchestration strategy and scope →
deterministic evidence → advisory findings → Constraint Candidates → blockers
and verdict (`PASS`, `BLOCKED`, `SKIPPED`, `USER_OVERRIDE`). A user override is
the only non-deterministic escape hatch and is recorded explicitly; never
presented as `PASS`.

With `--adapter none`, no `--instrument` flag, or no installed tool, the runner
still produces a deterministic result and records the skipped advisory steps
as `NOT_RUN`.

## DSH adapter

`src/nomi_engineering_workflows/adapters/dsh.py` invokes DeepSeek Harness in one-shot headless
mode:

```text
<command> --profile headless --json -
```

The prompt is sent on stdin. The adapter reads the final NDJSON event, extracts
one JSON object from the final answer, validates it against the step response
schema, and records duration (and reported usage when present).

Default `<command>` is `dsh` when on PATH. Override it with `NOMI_WORKFLOWS_DSH_COMMAND`
as a JSON array or shell-like string. For the packaged Desktop installation the
launcher is the Desktop executable with `ELECTRON_RUN_AS_NODE=1` and the
`dsh/node_modules/@deepseek-ai/dsh/lib/bin.js` entrypoint; configure that via
environment variables, not by hardcoding a workstation path in this repository.
Headless uses API-key/launch-environment credentials and does not use the GUI
saved login; verify credentials before relying on it. The adapter contract is
covered by automated tests with a fake one-shot CLI. No model-backed DSH run is
claimed by this version's validation.

## Claude Code adapter

`src/nomi_engineering_workflows/adapters/claude.py` implements `--adapter claude`
for `semantic_review` and `verify_findings`. It invokes Claude Code in print
mode with a JSON result envelope:

```text
<command> -p --output-format json --no-session-persistence
          --permission-mode dontAsk --permission-prompts none
          --tools Read,Grep,Glob,Bash --allowedTools Read,Grep,Glob,<read-only git commands>
```

The prompt is sent on stdin, with the required step JSON Schema appended. The
adapter reads the JSON result envelope, extracts the final answer or
`structured_output`, validates it against the step schema, and records elapsed
time plus reported cost/token usage when present. Default `<command>` is
`claude` on PATH; override it with `NOMI_WORKFLOWS_CLAUDE_COMMAND` as a JSON
list or shell-like string. Claude uses its own CLI login/model configuration.
A missing login, non-zero exit, `is_error` envelope, or schema violation is
recorded as advisory `ERROR` and never changes deterministic evidence.

OpenAI Codex and Copilot adapters are interface documentation only until their
non-interactive invocation is verified. See `adapters/README.md`.

## Optional advisory instruments

OCR and OpenQodeX are independent review tools, not coding-agent adapters and
not deterministic gates. Select them explicitly at the CLI with repeatable
`--instrument` choices; no instrument runs there by default. The Claude Code
skill supplies both choices by default. Their findings are added to
`advisory.findings` with `source_tool` set to `ocr` or `openqodex`, and each
run is recorded under `advisory.instruments` with its own status, duration,
raw output path, and any warnings or error. Selected-tool failures are recorded
as `ERROR` and never hide deterministic evidence. Advisory status becomes
`PARTIAL` when usable evidence exists but a selected advisory source was
partial or failed, and `NOT_RUN` when no advisory source produced usable data.

### Alibaba Open Code Review (`ocr`)

`src/nomi_engineering_workflows/instruments/ocr.py` invokes OCR in agent mode:

```text
<command> review --repo <repo> --audience agent --format json --output <run>/instruments/ocr.json
          [--exclude <profile exclusions>] [--background-file <project context>]
```

Default `<command>` is `ocr` resolved on PATH (including npm's `ocr.CMD` shim
on Windows). Override it with `NOMI_WORKFLOWS_OCR_COMMAND` as a JSON array or
shell-like string. OCR reviews its pinned copy; the runner passes its
exclusion patterns and project context when available. A successful JSON
envelope's `comments` become normalized advisory findings with mapped
severity/category, file/line, evidence, suggestion, and `unverified` status.
Warnings or a partial envelope mark the instrument `PARTIAL`; a non-zero exit,
missing tool, timeout, invalid JSON, or failed status marks it `ERROR`. Raw
OCR JSON and stdout/stderr logs stay under `<out>/instruments`. OCR uses its
own configured LLM provider and credentials; the runner neither reads nor
stores API keys.

### OpenQodeX (`openqodex`)

`src/nomi_engineering_workflows/instruments/openqodex.py` invokes:

```text
<command> review --cwd <repo> --uncommitted --report-dir <run>/instruments/openqodex
          --no-install --no-color --quiet
```

Default `<command>` is `openqodex` on PATH; override it with
`NOMI_WORKFLOWS_OPENQODEX_COMMAND` as a JSON array or shell-like string, for
example `["npx", "--yes", "openqodex@0.30.1"]`. The runner reads the tool's
own `report.json`, accepts exit code `1` when it only reflects a configured
blocking-severity finding, and treats exit code `2`, missing/invalid reports,
timeouts, or failed/incomplete completion as `ERROR`/`PARTIAL` as appropriate.
Only counted `findings` are normalized into advisory findings; `possible`,
`low_confidence`, `not_reviewed`, and `dropped` are retained as counts in the
instrument record and in the raw report. Severity is mapped as
`critical -> critical`, `major -> high`, `minor -> medium`, and
`nitpick/info -> low`; category aliases such as `logic -> bug` are normalized.
OpenQodeX uses its own repository/tool configuration and reviewer login.
Upstream currently targets macOS/Linux rather than native Windows; automated
tests validate the adapter contract with a fake one-shot CLI, and actual
availability/authentication is environment-dependent.

## Claude Code skill

`.claude/skills/nomi-code-review/SKILL.md` is a Claude Code skill wrapper for
this runner. It tells Claude when to invoke `code-review`, how to locate the
runner and project profile, and how to report evidence. By default the skill
passes `--adapter claude --instrument ocr --instrument openqodex`, so a normal
`/nomi-code-review ...` request runs Claude-powered `semantic_review` /
`verify_findings` plus both independent advisory instruments without the user
passing flags. The user can explicitly request a deterministic-only run or omit
individual tools. The skill is still an instruction layer: executable behavior
and schema validation live in the runner and its Claude Code adapter.

Use it from this repository directly, or copy the
`.claude/skills/nomi-code-review/` folder into `~/.claude/skills/` to make it
available to Claude Code in other target repositories. Keep the canonical copy
in this repository and re-copy after editing it.

## Evaluation

```powershell
.\.venv\Scripts\nomi-engineering-workflows.exe eval `
  --expected .\workflows\code-review\evals\cases\CR-001-missing-cancellation-propagation\expected.json `
  --predicted .\runs\aitrust-code-review\review.json
```

`TP/FP/FN`, precision, recall, and F1 are computed by `nomi_engineering_workflows.eval`.
`Report refuted findings` are excluded from predictions. The seed has five
cases documented in `workflows/code-review/evals/README.md`; it is deliberately
small and not statistically representative. Cost/tokens are fields of the
adapter usage record when a real adapter reports them; no invented costs.

## Relation to the AiTrust DSH automation task

The existing AiTrust `verification/` assets remain the L3 project layer. The
DSH Automation task should become a thin trigger for this runner rather than a
second copy of the workflow. The runner can execute deterministic gates,
Claude Code or DSH semantic steps, and OCR/OpenQodeX advisory passes. The
Claude Code skill enables Claude plus both instruments by default; raw CLI
calls remain explicit and deterministic-only unless flags are supplied.
Model-backed runs and external instruments remain environment-dependent.

## Non-goals for 0.1.0

- No generic workflow engine beyond the step types used by `code-review`.
- No plugin/UI/CI distribution, MCP server, or automatic commits/PRs.
- No pstack Cursor skills bundled here; the pstack-style orchestration is a
  methodology reflected in steps and contract, not a dependency.
- No project-specific business rules copied from AiTrust.

### Phase 8.3

CR 现在保留语义审查提交的证据来源，并支持复核阶段的结构化契约冲突记录。来源包含相对路径、行号和事实说明，非法冲突证据会产生复核警告。回归测试覆盖证据保留和冲突校验。

### Phase 8.4

[自主取证改进报告](PHASE84_REPORT.md)使用全新 Agent 和输入包验证 `sources` 保留、引用校验和契约冲突记录。12/12 自主答卷和 12/12 固定复核完成，9/12 自主答卷包含结构化来源。固定复核结果为 confirmed 12、refuted 10、unverified 14。盲判归因格式不足以支持稳定的冲突识别率，因此没有给出误报率和漏报率的伪精确估计。
