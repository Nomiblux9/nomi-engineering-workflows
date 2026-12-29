# Nomi Engineering Workflows

**English** · [简体中文](README.zh-CN.md)

Nomi Engineering Workflows runs evidence-first code review against local Git
changes. The Python runner pins the review inputs, runs the target project's
required checks, and combines their results with optional advisory findings.
Version 0.2.1 ships the `code-review` workflow and the standalone Code Taste
skill for coding, refactoring, and design review.

| Task in Claude Code | Entry point | Result |
| --- | --- | --- |
| Review code (CR) | `/nomi-code-review` | Read-only review of a pinned Git snapshot, with a gate verdict and evidence-backed findings |
| Write, fix, or refactor code | `/code-taste`, or project instructions in `CLAUDE.md` | Implementation and verification in the target project |

## Use Nomi from Codex

Run the same Python installer on macOS, Linux, or Windows PowerShell. It checks
Git, Python 3.11+, and Codex CLI, then installs the Runner and the
`$nomi-code-review` skill in your user directories.

```sh
# From an existing Nomi checkout
python3 install.py

# From a versioned candidate or release archive, without cloning Nomi
python3 nomi-install-0.2.1.pyz
```

In PowerShell, use `py -3` in place of `python3`. For a published version,
download its `nomi-install-<version>.pyz` from the project's
[GitHub Releases](https://github.com/Nomiblux9/nomi-engineering-workflows/releases).
On macOS or Linux you can also download and install a published version in
one command by passing its release asset URL to this launcher:

```sh
python3 -c 'import pathlib, subprocess, sys, tempfile, urllib.request; d=tempfile.TemporaryDirectory(); p=pathlib.Path(d.name)/"nomi-install.pyz"; urllib.request.urlretrieve(sys.argv[1], p); subprocess.check_call([sys.executable, str(p)])' "<release-asset-url>"
```

In Windows PowerShell:

```powershell
$nomiPackage = Join-Path ([IO.Path]::GetTempPath()) ("nomi-" + [guid]::NewGuid() + ".pyz"); Invoke-WebRequest "<release-asset-url>" -OutFile $nomiPackage -ErrorAction Stop; py -3 $nomiPackage
```

To build a candidate installer from a checkout, run
`python3 install.py --build /path/to/output`. The install contains a copy of the
Runner and rules. Use the installer again to upgrade.

In a new Codex session in the target repository, start the review explicitly:

```text
$nomi-code-review Review the staged changes.
```

Nomi reads `.nomi/code-review.yaml` from the target Git root. You can specify
another profile or output directory. If the profile is missing, Codex proposes
one based on existing project checks and waits for approval. The default
workflow runs the applicable project gates and one Codex call for structure and
semantic review. It calls Codex again when there are candidates or structure
opinions to verify. OCR and OpenQodeX are
optional. Reports go under the Nomi user data directory unless you pass
`--out`. The summary distinguishes the gate verdict from incomplete Codex
coverage. [Codex adapter details](adapters/codex/README.md)

On macOS, an outer Codex shell sandbox can prevent the installed Runner from
starting nested Codex processes. If the report shows an app-server
`Operation not permitted` startup error, use Codex's host approval flow for
the installed Runner command or launch the same command from the terminal.
The Runner still starts the individual review sessions with read-only access.

## Install the runner

Code review requires Python 3.11+, Git 2.31+, and a profile for the target
project. For Claude-powered advisory steps, a signed-in Claude Code CLI must be
available on PATH. Check it with `claude --version`. Install the Python package
from a clone of this repository and keep the clone available at that location.
[Claude Code setup](https://code.claude.com/docs/en/setup)

**macOS or Linux** — from the Nomi checkout:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/nomi-engineering-workflows list
export NOMI_WORKFLOWS_ROOT="$PWD"
```

**Windows PowerShell** — from the Nomi checkout:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\nomi-engineering-workflows.exe list
$env:NOMI_WORKFLOWS_ROOT = (Get-Location).Path
```

`list` should include `code-review`. Set `NOMI_WORKFLOWS_ROOT` in the shell
that launches Claude Code. Set `NOMI_WORKFLOWS_BIN` if the skill should use a
runner executable outside the default virtual environment.

## Review code in Claude Code

The Nomi checkout already supplies
[`/nomi-code-review`](.claude/skills/nomi-code-review/SKILL.md). To use it
from another repository, copy the complete skill directory to your personal
Claude Code skills directory. Claude Code also supports a project-local copy
under the target repository's `.claude/skills/`.
[Claude Code skill locations](https://code.claude.com/docs/en/skills)

```sh
mkdir -p "$HOME/.claude/skills"
cp -R "$NOMI_WORKFLOWS_ROOT/.claude/skills/nomi-code-review" "$HOME/.claude/skills/"
cd /absolute/path/to/target-repo
claude
```

In PowerShell, use
`New-Item -ItemType Directory -Force "$HOME/.claude/skills"` then
`Copy-Item -Recurse "$env:NOMI_WORKFLOWS_ROOT/.claude/skills/nomi-code-review" "$HOME/.claude/skills/"`.
Launch `claude` in the target repository and enter one of these requests:

```text
/nomi-code-review Review staged changes using the profile /absolute/path/to/project.yaml.
/nomi-code-review Review staged changes using the profile /absolute/path/to/project.yaml. Run Claude review and verification only. Skip OCR and OpenQodeX.
/nomi-code-review Run deterministic checks only on the working tree using /absolute/path/to/project.yaml.
```

A regular skill invocation selects Claude, OCR, and OpenQodeX. The latter two
are separate tools with their own prerequisites. The runner invokes Claude
once for structure and semantic review and again for independent verification
when there are candidates or structure opinions. For a smaller advisory run,
explicitly skip OCR and OpenQodeX.
The raw CLI runs deterministic checks by default:

```sh
"$NOMI_WORKFLOWS_ROOT/.venv/bin/nomi-engineering-workflows" run code-review \
  --project /absolute/path/to/project.yaml \
  --repo /absolute/path/to/target-repo \
  --mode staged --adapter claude
```

On Windows, use
`& "$env:NOMI_WORKFLOWS_ROOT/.venv/Scripts/nomi-engineering-workflows.exe"`
with the same arguments. Omit `--adapter claude` for deterministic checks
only. Add `--instrument ocr` or `--instrument openqodex` to run either tool.

### Configure the target profile

The profile defines the actual tests, build, or analysis required for the
target project. These commands run on a disposable copy. Install their
dependencies in the runner environment and use commands that work from a clean
copy. The following example is for a Python project with `unittest` tests in
`tests/` and any dependencies already installed for `python3`:

```yaml
name: my-project
workflow: code-review
gates:
  deterministic:
    source: "."
    cwd: "."
    command: ["python3", "-m", "unittest", "discover", "-s", "tests"]
    timeout_seconds: 300
```

Use the target project's actual gate command and interpreter, such as an
absolute interpreter path or `["py", "-3", ...]` on Windows. Optional
`context_file` and `exclusions_file` paths are relative to the target repo.
The bundled [AiTrust Desktop Sensor profile](projects/aitrust-desktop-sensor.yaml)
is specific to that project and invokes its own PowerShell verification assets.

### Read the results

Open the printed `report.md` for the verdict and `review.json` for the exact
scope, gate evidence, advisory tool status, and effective finding decisions.
Gate failures produce `BLOCKED`. Advisory findings and tool failures are
reported separately. Treat a finding as established when it is independently
`confirmed`. Use the cited evidence to investigate an `unverified` finding.
CLI exit code `0` covers `PASS`, `SKIPPED`, and `USER_OVERRIDE`, `2`
means `BLOCKED`, and `1` means an input or runtime error.

## Write or refactor code in Claude Code

Install the complete [Code Taste skill](skills/code-taste/README.md), including
its reference files. Coding through this skill works directly in the target
repository. It requires no Python runner or project profile.

```sh
mkdir -p "$HOME/.claude/skills"
cp -R "$NOMI_WORKFLOWS_ROOT/skills/code-taste" "$HOME/.claude/skills/"
```

In PowerShell, use
`Copy-Item -Recurse "$env:NOMI_WORKFLOWS_ROOT/skills/code-taste" "$HOME/.claude/skills/"`.
Start Claude Code in the target repository and invoke the skill explicitly:

```text
/code-taste Fix the cancellation bug in the export job. Preserve resource cleanup behavior and run the relevant tests.
```

For ordinary coding requests, add a short rule to the target project's
`CLAUDE.md`:

```markdown
For implementation, bug fixes, and refactoring, load the code-taste skill before
the first edit. For changes that could affect existing behavior, follow its
contract discovery procedure. Check callers, tests, and applicable contract
history. Surface any unresolved conflict that would change the implementation
and ask for a decision before editing the affected behavior.
```

If the project's `AGENTS.md` already contains these instructions, import it
with a standalone `@AGENTS.md` line in `CLAUDE.md`. This Nomi checkout already
has the coding rule in [AGENTS.md](AGENTS.md). Use `/memory` to see which
project instruction files Claude Code loaded. The full procedure and examples
live in the [coding contract guide](skills/code-taste/references/code-write-contracts.md).
[Claude Code project instructions and imports](https://code.claude.com/docs/en/memory)

After implementation, invoke `/nomi-code-review` on the intended snapshot.
Choose `working-tree` for current unstaged edits or `staged` for the index
you intend to commit.

## Structure and naming review

See the [Python, C#, and Java rule index](knowledge/rule-index.md) for rule sources,
analyzer IDs, and guidance on choosing project gates.

With an Agent adapter, structure review examines directory layout, file names,
and method or function names against the code and its callers. It shares one
read-only call with semantic review on code changes. The runner writes separate
`structure-advice.json` and `semantic-findings.json` results. The default
`--structure-scope diff` reports issues caused by the change.
Use `--structure-scope full` for a repository-wide review, including existing
issues and clean snapshots. Full scope honors the profile's exclusions and is
independent of the Git snapshot mode. Docs-only changes can run the structure
portion on its own.

Projects can separately register deterministic `structure_checks` when they
want enforceable rules. The Agent review can run without them. The
[Python structure template](examples/python-structure/README.md) provides a
copyable checker, profile, and CLI demo.

```yaml
structure_checks:
  python-names:
    command: ["python3", "tools/check_names.py"]
    include_globs: ["src/*", "tests/*"]
    timeout_seconds: 60
```

The runner runs the same target snapshot's checker and configuration twice,
each in a fresh copy. The checker runs from the target checkout copy and
reads the input tree from `NOMI_STRUCTURE_ROOT`. That tree contains the
registered paths after project exclusions. The checker must exit zero when it
successfully evaluates the input, including when it finds violations. Its stdout
must match the [checker JSON schema](workflows/code-review/schemas/structure-check.schema.json).
Use stderr for diagnostics. For example:

```json
{"violations":[{"rule_id":"PY-NAME","path":"src/BadName.py","message":"Use snake_case"}]}
```

For single-file rules the path is the default identity, with Git-detected
renames carried across the comparison. For symbol or cross-file rules, supply
a stable `subject` per rule that survives renames and moves. Use
`related_paths` for other involved locations. Optional integer `magnitude`
measures the severity of the same violation, with larger values indicating
an objectively worse result.

New and worsened violations, checker failures, and incomparable results block
the review. Applicable later gates still run. Unconfigured checks and existing
violations do not block. Structure opinions remain advisory. The Markdown report
and `review.json` display checker outcomes and Agent opinions separately.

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
Include `README.zh-CN.md` in the profile list if changes to that file should
qualify for skipping. An empty list disables skipping. Both paths of renames
and excluded changes count toward the decision. An empty review scope still
runs the baseline.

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
   project context file, and exclusions. Identify docs-only changes for later
   code gate skipping.
2. `deterministic_verification` — copy the configured verification source into
   a disposable directory and run the L3 project command there. Any non-zero
   exit, missing tool, or timeout returns deterministic `BLOCKED`. Explicitly
   registered structure checkers run before the project command and also apply
   to docs-only changes.
3. `structure_review` — Agent advice about directory layout, file names, and
   method names. Code changes share the `semantic_review` invocation.
4. `semantic_review` — optional Agent step collecting behavioral findings in a
   separate part of the shared response.
5. `ocr_review` — optional Alibaba Open Code Review via `--instrument ocr`.
6. `openqodex_review` — optional OpenQodeX via `--instrument openqodex`.
7. `merge_findings` — group matching paths, lines, normalized titles, entrypoints and
   conflict presence in `candidates.json`. Keep all observations, sources, rule IDs and highest severity.
8. `verify_findings` — one fresh adapter invocation checks every grouped claim
   against the pinned tree, including tool findings if semantic review failed.
   It also checks the facts of any structure opinions. Empty input or no adapter
   skips this step.
9. `filter_findings` — apply independent decisions. A zero-based `duplicate_of`
   can join differently worded claims only to an earlier root with the same
   entrypoint and confirmed or refuted outcome. Conflicts retain both and degrade coverage.
   Final `candidate_indices` link back to the original verification inputs.
10. `generate_report` — validate against `schemas/review.schema.json` and write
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

With `--adapter none` and no `--instrument` flags, the runner records advisory
steps as `NOT_RUN`. A selected tool that is missing records advisory `ERROR`.
The deterministic result remains available in either case.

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
as a JSON array or shell-like string. Unset the variable to use the default.
An empty or whitespace-only value is a configuration error. For the packaged
Desktop installation the launcher is the Desktop executable with `ELECTRON_RUN_AS_NODE=1` and the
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

The Codex adapter supports `--adapter codex`. The Copilot adapter is documented as an interface. See `adapters/README.md`.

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

## Evaluation

```powershell
.\.venv\Scripts\nomi-engineering-workflows.exe eval `
  --expected .\workflows\code-review\evals\cases\CR-001-missing-cancellation-propagation\expected.json `
  --predicted .\runs\aitrust-code-review\review.json
```

`TP/FP/FN`, precision, recall, and F1 are computed by `nomi_engineering_workflows.eval`.
Refuted findings are excluded from predictions. The seed has five
cases documented in `workflows/code-review/evals/README.md`; it is deliberately
small and not statistically representative. Cost/tokens are fields of the
adapter usage record when a real adapter reports them; no invented costs.


## Repository layout and benchmarks

| Path | Contents |
| --- | --- |
| [workflows/code-review/](workflows/code-review/) | Workflow YAML, steps, schemas, rules, examples, and evaluation fixtures |
| [src/nomi_engineering_workflows/](src/nomi_engineering_workflows/) | Python runner, Git snapshot handling, adapters, instruments, and scoring |
| [adapters/](adapters/) | Integration status and launcher contracts |
| [projects/](projects/) | Target project profiles and references to project-owned verification |
| [skills/code-taste/](skills/code-taste/) | Coding and read-only review guidance |
| [knowledge/](knowledge/) | General engineering references |
| [benchmarks/](benchmarks/) | Experiment reports, archived results, and replay instructions |

The [Phase 8.4 report](benchmarks/cr84/README.md) covers autonomous
evidence collection and structured contract conflicts. The
[Phase 8.5 review benchmark](benchmarks/cr85/README.md) uses historical
patches and versioned downstream contracts. [Phase 8.6](benchmarks/cr86/README.md)
replays two known missed findings and one control. The
[Code Write benchmark](benchmarks/code-write/README.md) archives one Java and
one C# Codex CLI session, with their original validation limits. It does not
measure Claude Code performance. See the [changelog](CHANGELOG.md) for releases.
