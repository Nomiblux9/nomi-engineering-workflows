# 编辑前契约检查

`preflight.py` 需要 Python 3.11 及以上版本和带有 HEAD 提交的 Git 工作树。采集只访问本地工作树与 Git 历史。可脱离 hook 采集材料，也可在 Claude Code 启用前置检查。

## 启用 Claude Code hook

接入仓库时，把[配置示例](claude-preflight.example.json)中的 `UserPromptSubmit`、`PreToolUse` 和 `PostToolUse` 条目合并到项目 `.claude/settings.json`，保留已有条目，并将脚本路径改成项目中实际可用的路径。新会话需要信任项目且允许项目 hook。

每条用户消息开启新的检查范围。`Edit`、`Write` 和 `NotebookEdit` 写入仓库时，hook 要求会话和轮次中已有覆盖该文件的决定。每次写入前复核 HEAD、目标指纹与引用完整行。只有匹配的工具成功事件才更新目标指纹；若未安装 `PostToolUse`，首次写入仍会受检，但再次写同一文件前要重新取证。扩大范围要重新采集。`conflict` 和 `blocked_gap` 阻止本轮编辑涉及的文件，其他文件可单独取证。用户处理分歧后，在新一轮重新取证。

macOS 上，普通 Bash 工具命令由系统 zsh 的 `sh` 兼容模式在系统沙箱内运行，只支持可移植的 shell 语法，只能写本次命令的 `TMPDIR` 和 `/dev/null`。适合 `git diff` 及支持临时输出目录的测试；提交、格式化回写和原地构建需要在受控的编辑工具或用户自己的终端完成。其他平台可通过 Bash 使用下述取证命令，也可用 `Read`、`Glob`、`Grep`，普通 Bash 命令会被拦截。配置拦截 `PowerShell`、终端 MCP 的 `run_in_terminal` 和 `open_terminal_tab`。覆盖范围由宿主触发的匹配事件决定，用户自己的终端、外部编辑器、其他客户端以及未配置的扩展工具需要各自的约束。

## 采集与提交决定

```bash
python3 -I skills/code-taste/scripts/preflight.py collect --symbol dispatch src/engine.py tests/test_engine.py
```

带上 hook 拦截消息给出的 `--session` 参数，即可登记本轮证据包。`--symbol` 可重复，省略时用目标文件名去掉扩展名。自动采集按符号和路径形态找调用方、测试、签字验收、接口手册、部署和版本映射，同时从当前 HEAD 的历史找已删除的签字验收文件。候选摘录每类最多自动读取四个路径，历史扫描覆盖首父链上最近十二次匹配的删除提交。无候选、结果过多或命名不合惯例时，可继续用 `git log -S`、`git show`、静态引用查找或项目已有工具核查。用 `--source manual=docs/api.md:42` 或 `--source signed=<完整提交号>:qa/example.cs:17` 补录实际来源。只读采集可以随时执行。

核对引用针对的入口、输入、部署和版本，比较当前和预期的可观察结果。令采集时的 `--symbol` 包含决策中的 `entrypoint`。提交时，将下列 JSON 作为单一参数传给 `python3 -I skills/code-taste/scripts/preflight.py decide --session <会话 ID> --json '<JSON>'`，或从用户终端通过标准输入传入。`id` 取自本轮证据包，`line` 是原文件的一基行号，`anchor` 是引用行中可与其他来源核对的入口、版本或部署名称。

```json
{
  "packet_id": "填写证据包的 packet_id",
  "status": "ready",
  "entrypoint": "dispatch",
  "input": "生产 oak 通道收到空批次",
  "before": "发送一封空信件，登记计数为 1",
  "after": "跳过发送，登记计数为 0",
  "reason": "接口手册禁止发送空信件。生产调用者用登记计数决定是否启动投递重试。",
  "reason_ref": {"id": "manual-1", "line": 8},
  "verify": {"action": "从 oak 生产适配器调用 dispatch([])", "expected": "发送次数和登记计数均为 0"},
  "reviews": {
    "caller": {"refs": [{"id": "caller-1", "line": 12, "anchor": "dispatch"}], "fact": "生产适配器将空批次传给 dispatch"},
    "test": {"refs": [{"id": "test-1", "line": 25, "anchor": "dispatch"}], "fact": "测试断言 dispatch([]) 不产出批次"},
    "signed": {"gap": "git log 及 qa/approval 无相关签字样例", "fact": "当前可用历史中无该入口的签字断言"},
    "manual": {"refs": [{"id": "manual-1", "line": 8, "anchor": "dispatch"}], "fact": "dispatch 不得为空批次发送信件"},
    "deployment": {"refs": [{"id": "deployment-1", "line": 2, "anchor": "oak"}], "fact": "dispatch 采用 oak"},
    "mapping": {"refs": [{"id": "mapping-1", "line": 5, "anchor": "oak"}], "fact": "oak 对应 v1"}
  }
}
```

`ready` 至少引用一条直接包含入口名称的调用方、测试、签字或手册原文。每个目标还需在当前小型文本文件中包含该入口，或由一条同时包含入口与目标仓库相对路径的引用建立联系；新增文件使用后者。无关入口分别取证。其他引用需通过原文中的共同锚点连回入口。例如 `dispatch=oak` 将 `oak` 关联到 `dispatch`，然后 `oak,v1` 可补充版本含义。若来源有别名或存在中间映射，用 `--source` 补录桥接行。真实引用也可能碰巧包含同名符号，入口和版本的语义、理由的可信度以及实际结果仍需核对调用路径与测试。

`conflict` 至少引用两处互斥证据，并向用户说明分歧。缺失信息可能改变实现时记录 `blocked_gap`。每个证据类别都要说明引用支持的事实或已核查的缺口。`reason` 写明该入口在所述输入下为何需要改动，以及调用方可观察的代价或收益。`ready` 还要用 `reason_ref` 指向一条已核查的支持引用，并在 `verify.action` 中写出怎样执行该入口。

`mechanical` 只需本轮 `packet_id` 和 `status`。该决定仅适用于已有且可编译的小型 Python 文件，并通过 `Write` 提供完整内容。Hook 对每次写入比较原文和新内容，只允许增减文件尾的空白 LF 行，至少保留一个末尾 LF。其余改动按常规取证。

## 已验证的覆盖

[cr82 采集回放](../../../benchmarks/cr82/score_preflight.py) 使用六个冻结项目，仅以变更源文件为输入，检查六类目标路径及其实际摘录，历史签字引用要求匹配原始提交。结果为 36/36 个来源、6/6 份完整证据包。另一次[取证辅助盲评](../../../benchmarks/cr82/PREFLIGHT_BLIND_REPORT.md)在六个冻结部署上识别出 6/6 个未决冲突，18 次固定复核均正确。盲评使用现行 Runner，未设置同版本的无证据包对照。[原 Agent 重跑基线](../../../benchmarks/cr82/REDO_REPORT.md)
