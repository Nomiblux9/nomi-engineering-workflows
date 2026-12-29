# Nomi Engineering Workflows

**简体中文** · [English](README.md)

Nomi Engineering Workflows 为本地 Git 变更提供证据优先的代码审查。Python Runner 固定审查输入，运行目标项目的必选检查，并汇总可选的审查意见。0.2.1 提供 `code-review` 工作流，以及用于编码、重构和设计审查的独立 Code Taste 技能。

| 在 Claude Code 里的任务 | 入口 | 产物 |
| --- | --- | --- |
| 代码审查（CR） | `/nomi-code-review` | 固定 Git 快照的只读审查报告，包含门禁结论和带证据的发现 |
| 写代码、修缺陷或重构 | `/code-taste`，或在项目的 `CLAUDE.md` 中接入 | 在目标项目中实现并验证变更 |

## 在 Codex 中使用 Nomi

在 macOS、Linux 或 Windows PowerShell 用同一个 Python 安装器。安装器检查 Git、
Python 3.11+ 和 Codex CLI，再将 Runner、规则和 `$nomi-code-review` 技能安装到用户目录。

```sh
# 从已有 Nomi 克隆安装
python3 install.py

# 从指定版本的候选包或发行包安装，无需克隆
python3 nomi-install-0.2.1.pyz
```

PowerShell 用 `py -3` 替代 `python3`。已发布版本可从
[GitHub Releases](https://github.com/Nomiblux9/nomi-engineering-workflows/releases)
下载。macOS 或 Linux 可以把指定版本的发行包链接传给这条命令，一次完成下载和安装：

```sh
python3 -c 'import pathlib, subprocess, sys, tempfile, urllib.request; d=tempfile.TemporaryDirectory(); p=pathlib.Path(d.name)/"nomi-install.pyz"; urllib.request.urlretrieve(sys.argv[1], p); subprocess.check_call([sys.executable, str(p)])' "<release-asset-url>"
```

Windows PowerShell 使用：

```powershell
$nomiPackage = Join-Path ([IO.Path]::GetTempPath()) ("nomi-" + [guid]::NewGuid() + ".pyz"); Invoke-WebRequest "<release-asset-url>" -OutFile $nomiPackage -ErrorAction Stop; py -3 $nomiPackage
```

开发者可运行 `python3 install.py --build /path/to/output` 构建候选包。
升级时重新运行安装器。安装版本独立于开发克隆。

在目标仓库启动新的 Codex 会话，显式调用：

```text
$nomi-code-review 审查暂存区。
```

默认从目标 Git 根目录读取 `.nomi/code-review.yaml`。也可指定其他 Profile 或
`--out` 目录。没有 Profile 时，Codex 根据项目已有检查提出草案，等你确认后再跑。
完整流程包括适用门禁、共用一次 Codex 调用的结构和语义审查，以及有候选或结构意见时的独立复核。
OCR 和 OpenQodeX 按需启用。报告默认保存在 Nomi 用户数据目录，摘要区分门禁裁决
与不完整的 Codex 覆盖。 [Codex 适配器说明](adapters/codex/README.md)

在 macOS 上，外层 Codex 的命令沙箱可能阻止 Runner 启动内层 Codex。如果报告
出现 app-server 初始化的 `Operation not permitted` 错误，可以通过 Codex 的
宿主审批运行已安装的 Runner 命令，或从终端直接运行同一命令。Runner 启动的各个
审查会话仍使用只读访问。

## 安装 Runner

运行 CR 需要 Python 3.11+、Git 2.31+ 和目标项目的 Profile。如果要使用 Claude
进行语义审查和独立复核，需登录 Claude Code CLI，并通过 `claude --version`
确认命令可用。在本仓库的克隆中执行以下步骤，并保留克隆目录。
[Claude Code 安装说明](https://code.claude.com/docs/en/setup)

**macOS 或 Linux**，在 Nomi 仓库根目录执行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/nomi-engineering-workflows list
export NOMI_WORKFLOWS_ROOT="$PWD"
```

**Windows PowerShell**，在 Nomi 仓库根目录执行：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\nomi-engineering-workflows.exe list
$env:NOMI_WORKFLOWS_ROOT = (Get-Location).Path
```

`list` 应列出 `code-review`。在启动 Claude Code 的终端设置
`NOMI_WORKFLOWS_ROOT`。如需使用其他位置的 Runner 可执行文件，设置
`NOMI_WORKFLOWS_BIN`。

## 在 Claude Code 里做 CR

从本仓库启动 Claude Code 时，可以直接使用内置的
[`/nomi-code-review`](.claude/skills/nomi-code-review/SKILL.md)。
要在其他仓库中使用，将整个技能目录复制到 Claude Code 的个人技能目录。
也可以放在目标仓库的 `.claude/skills/` 下供项目使用。
[Claude Code 技能目录](https://code.claude.com/docs/en/skills)

```sh
mkdir -p "$HOME/.claude/skills"
cp -R "$NOMI_WORKFLOWS_ROOT/.claude/skills/nomi-code-review" "$HOME/.claude/skills/"
cd /absolute/path/to/target-repo
claude
```

在 PowerShell 中，先执行
`New-Item -ItemType Directory -Force "$HOME/.claude/skills"`，再执行
`Copy-Item -Recurse "$env:NOMI_WORKFLOWS_ROOT/.claude/skills/nomi-code-review" "$HOME/.claude/skills/"`。
从目标仓库启动 `claude` 后，选择一条请求：

```text
/nomi-code-review 使用 /absolute/path/to/project.yaml 审查暂存区。
/nomi-code-review 使用 /absolute/path/to/project.yaml 审查暂存区。运行 Claude 审查和复核，请跳过 OCR 和 OpenQodeX。
/nomi-code-review 使用 /absolute/path/to/project.yaml 检查当前工作区，只运行确定性门禁。
```

技能默认启用 Claude、OCR 和 OpenQodeX。OCR 和 OpenQodeX 各有自己的安装和账号配置。Runner 用一次 Claude 调用做语义审查，有候选时再独立调用一次做复核。只需要 Claude 的审查意见时，可以明确跳过另外两个工具。也可以直接运行 CLI：

```sh
"$NOMI_WORKFLOWS_ROOT/.venv/bin/nomi-engineering-workflows" run code-review \
  --project /absolute/path/to/project.yaml \
  --repo /absolute/path/to/target-repo \
  --mode staged --adapter claude
```

Windows 下可用
`& "$env:NOMI_WORKFLOWS_ROOT/.venv/Scripts/nomi-engineering-workflows.exe"`
并传入同样的参数。直接调用 CLI 默认只跑门禁。去掉 `--adapter claude`
即可使用该默认行为，按需用 `--instrument ocr` 或
`--instrument openqodex` 启用独立审查工具。

### 配置目标项目 Profile

Profile 定义目标项目必跑的测试、构建或分析命令。命令在隔离副本中执行，应能从干净副本运行，依赖需在 Runner 环境中可用。下面的示例适用于在 `tests/` 下使用 `unittest` 的 Python 项目，依赖已安装到 `python3` 对应环境。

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

将 `command` 改成目标项目实际使用的命令。可以指定解释器的绝对路径，Windows
也可使用 `["py", "-3", ...]`。可选的 `context_file` 和
`exclusions_file` 均相对于目标仓库。随附的
[AiTrust Desktop Sensor Profile](projects/aitrust-desktop-sensor.yaml)
专用于该项目，调用由 AiTrust 仓库维护的 PowerShell 验证脚本。

### 工程结构与命名审查

[Python、C# 与 Java 规则索引](knowledge/rule-index.md)列出规则出处、工具编号和门禁建议。

[Python 结构检查模板](examples/python-structure/README.md)提供可复制的检查器和
Profile，以及验证存量放行、新增阻断的 CLI 示例。

启用 Agent 后，目录结构、文件名和方法名审查与语义审查共用一次调用，分别写出
`structure-advice.json` 和 `semantic-findings.json`。Agent 从仓库代码和实际用法
判断结构问题，无需配置命名或目录规则。`--structure-scope diff` 只报告本次改动
引起的问题，`full` 还覆盖存量问题。纯文档变更可单独运行结构审查。

项目可另外在 Profile 的 `structure_checks` 下登记确定性命令、可选的 `include_globs` 和
`timeout_seconds`。Runner 从同一个目标快照取检查器和规则，在隔离副本中对两侧
各执行一次。命令从 `NOMI_STRUCTURE_ROOT` 读取当次输入树。执行成功时退出码为
`0`，违规明细通过 stdout 按 [JSON 约定](workflows/code-review/schemas/structure-check.schema.json)
返回。符号或跨文件规则用稳定的 `subject` 跟踪同一对象，规则定义的可比
`magnitude` 用于判定加重。[Profile 配置示例](README.md#structure-and-naming-review)

新增、加重的违规，以及已登记检查执行失败或基线不可比，都会阻断。后续适用门禁
继续执行。未配置规则和存量违规只记录。报告分别展示确定性结构检查和 Agent 意见。

### 选择审查范围

| 参数 | 审查内容 |
| --- | --- |
| `--mode auto`（默认） | 暂存区与 HEAD 不同时审查暂存区，否则审查工作区 |
| `--mode staged` | 只审查暂存区，适用于提交前检查 |
| `--mode working-tree` | 审查当前可加入 Git 的工作区内容，包含未忽略的未跟踪文件 |
| `--mode range --base <commit> [--head <commit>]` | 对比两端提交树，`--head` 默认是 HEAD |

Runner 一次性固定输入，报告记录模式和 Git tree ID。确定性门禁与审查工具各自使用隔离副本，原仓库无需切换分支或重新暂存。门禁命令仍会在宿主环境执行。审查输入有变更时，请重新运行。可用 `--out` 指定仓库外的全新目录，或使用默认的 `runs/` 目录。

默认只有 `README.md`、`CHANGELOG.md`、`CONTRIBUTING.md`、`docs/*.md` 和
`docs/*.rst` 匹配纯文档跳过规则。若希望 `README.zh-CN.md` 也适用，在
Profile 的 `docs_only_globs` 中列出所有允许跳过的路径。

### 查看报告

CLI 输出 `report.md` 和 `review.json` 的位置。前者给出门禁结论和发现，后者记录精确范围、各项证据、工具状态和生效裁决。任一必选门禁缺失或失败会产生 `BLOCKED`。语义审查及独立工具给出的候选经复核后可成为 `confirmed`、`refuted` 或 `unverified`。确认需要可核对的契约证据，未解决的契约冲突保留为 `unverified`。

退出码 `0` 覆盖 `PASS`、`SKIPPED` 和 `USER_OVERRIDE`，`2` 表示 `BLOCKED`，`1` 表示输入或运行错误。审查工具报错时，从 `review.json` 查看具体步骤的错误。门禁裁决和审查覆盖状态分别记录。
[快照与裁决细节](README.md#choosing-a-review-snapshot) · [证据引用规范](workflows/code-review/steps/04-verify.md)

## 在 Claude Code 里写代码或重构

安装完整的 [Code Taste 技能](skills/code-taste/README.md)，参考资料随技能一起复制。Claude Code 在目标项目里按技能执行编码任务，这条路径无需 Python Runner 或 Profile。

```sh
mkdir -p "$HOME/.claude/skills"
cp -R "$NOMI_WORKFLOWS_ROOT/skills/code-taste" "$HOME/.claude/skills/"
```

在 PowerShell 中使用
`Copy-Item -Recurse "$env:NOMI_WORKFLOWS_ROOT/skills/code-taste" "$HOME/.claude/skills/"`。
从目标仓库启动 Claude Code 后，可以显式调用：

```text
/code-taste 修复导出任务的取消问题，保留现有资源释放行为并运行相关测试。
```

要让普通编码请求也按此流程执行，在目标项目的 `CLAUDE.md` 中加一条简短规则：

```markdown
实现、修复缺陷或重构时，第一次编辑前加载 code-taste 技能。
涉及现有行为时，按技能的契约取证步骤检查实际调用方、测试和适用的契约历史。
若未解决的契约冲突会改变实现，先说明证据和影响，取得裁决后再编辑相应行为。
```

如果项目的 `AGENTS.md` 已包含同样的指令，可在 `CLAUDE.md` 中单独写一行
`@AGENTS.md` 来导入。本仓库的 [AGENTS.md](AGENTS.md) 已有编码规则。用
`/memory` 查看 Claude Code 实际加载了哪些项目指令。编码规则和样例见
[编码前契约取证规范](skills/code-taste/references/code-write-contracts.md)。
[Claude Code 项目指令和导入语法](https://code.claude.com/docs/en/memory)

实现后，可以用 `/nomi-code-review` 复查。检查未暂存编辑时选
`working-tree`，检查准备提交的暂存区时选 `staged`。

## 工作流与集成

1. **固定快照并执行门禁。** Runner 收集 Git 范围、上下文和排除规则，先审查结构与命名，再运行后续适用的项目门禁。
2. **收集候选。** 可选的 Claude Code、DSH、OCR、OpenQodeX 产出发现。同一位置的不同业务入口或冲突记录可分别裁决。
3. **独立复核并生成报告。** 配置 Agent 且有候选时，复核逐条核对契约、触发条件、结果和反例。Runner 校验 JSON 和引用证据，再输出结构化结果和 Markdown 报告。

Agent 审查默认使用 Code Taste 的 `auto` 模式，先读相关原则的精简内容，再对复杂候选展开。可以使用 `--taste-mode lite`、`--taste-mode full` 或
`--no-taste`。这些选项不改变 Agent 调用次数。
[Code Taste 在 CR 中的选页规则](README.md#code-taste-in-review)

Runner 已实现 Codex、Claude Code 和 DSH 适配器。Copilot 适配器目前有接口说明。OCR 和 OpenQodeX 是可选的审查工具，可通过 CLI 单独开启。
[适配器状态](adapters/README.md) · [Claude Code 适配器](adapters/claude-code/README.md) · [第三方工具配置](README.md#optional-advisory-instruments)

## 仓库结构与评估

| 目录 | 内容 |
| --- | --- |
| [workflows/code-review/](workflows/code-review/) | 工作流 YAML、步骤、Schema、规则和评估样例 |
| [src/nomi_engineering_workflows/](src/nomi_engineering_workflows/) | Python Runner、Git 快照、适配器、审查工具和评分 |
| [adapters/](adapters/) | 集成状态和调用约定 |
| [projects/](projects/) | 目标项目 Profile 及项目自有验证资源的引用 |
| [skills/code-taste/](skills/code-taste/) | 编码与只读设计审查指南 |
| [knowledge/](knowledge/) | 通用工程参考 |
| [benchmarks/](benchmarks/) | 实验报告、归档结果和复现步骤 |

CLI 的 `eval` 用 `--expected <expected.json>` 和
`--predicted <review.json>` 比较标注与结果，输出 TP、FP、FN、精确率、
召回率和 F1。内置的 [CR 评估样例](workflows/code-review/evals/README.md)
用于小规模回归。

[Phase 8.4](benchmarks/cr84/README.md) 评估自主取证和结构化契约冲突。
[Phase 8.5](benchmarks/cr85/README.md) 使用历史补丁和带版本的下游契约进行
CR 评估。[Phase 8.6](benchmarks/cr86/README.md) 复跑两项已知漏报和一项对照。
[Code Write 验收](benchmarks/code-write/README.md) 归档了 Java 和 C# 的
Codex CLI 会话及当时的验证限制。它的测量范围是 Codex CLI。
版本记录见 [CHANGELOG.md](CHANGELOG.md)。
