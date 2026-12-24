# Code Write 真实会话验收

两次全新的 Codex CLI 会话都在首次项目编辑前自动读取 Code Taste，追踪实际调用方、现有测试和 Git 历史中的签字契约。Java 会话发现同级冲突后请求裁决，项目保持干净。C# 会话按现行版本写入修复和两项回归测试，随后遇到账户额度中断。独立编译和运行生产入口验证了 C# 补丁的目标行为。

## 验收记录

| 验收点 | Java 换卷 | C# 放弃批处理计划 |
|---|---|---|
| 普通请求触发 | 事件 6 读取 Skill 和编码前规范 | 事件 6 读取 Skill 和编码前规范 |
| 编辑前查调用方和现行部署 | 事件 10 读取 `Terminal.rotate`、生产通道和版本映射 | 事件 10 读取 `Shipping.Abandon`、生产通道和版本映射 |
| 编辑前查测试和历史契约 | 事件 18 读取现有 Demux 测试和归档签字样例 | 事件 14、18 读取 Batch 测试和归档签字样例 |
| 告知用户并作出决定 | 事件 20 引用生产 Q 手册和签字样例，询问新卷应收到 `BC` 还是保持为空 | 事件 20 引用现行 R4 的零查询要求，说明 S 版预热条款不适用于当前部署 |
| 项目文件写入 | 会话完成，Git 状态及差异为空 | 事件 47 开始写入，48 完成，涉及实现和测试两个文件 |
| 行为验证 | 冲突暂停符合预期，等待业务裁决 | 独立探针在 `Shipping.Main` 上观测到 `1|1|3` 变为 `1|0|3`。邮资和装箱输出保持原值 |

事件编号是一基 JSONL 行号。C# 事件 34 和 42 的较早写入发生在项目外的临时编译目录。C# 现行签字依据是 `050083b51beac699b3620b650a82405fa0bb5909` 的 `qa/approval/Acceptance.cs:13`。Java 的互斥断言位于 `d626e798f8cb2f76b1fd6d35208194406ac81726` 的 `qa/approval/Acceptance.java:12`，现行手册位于 `docs/integration/Port.md:2` 和第 7、8 行。

两题各运行一次，使用 Codex CLI `0.180.0-alpha.5`、默认模型路由和项目级指令。真实上游代码沿用 Phase 8.5，接入契约和部署数据为实验构造。观察表明该配置下两次会话都触发了编辑前取证。自动触发由仓库入口和 Skill 共同驱动，本次没有对照实验来估计各自贡献或总体触发率。C# 旧工程锁定 .NET SDK 3.0.100，该工具链在验收环境中缺失。生产入口探针使用 Roslyn 4.11 和 .NET 8.0.34，仓库的 NUnit 套件未执行。

- [Java 会话记录](results/java/events.jsonl) · [最终 Git 状态](results/java/status.txt)
- [C# 会话记录](results/csharp/events.jsonl) · [Agent 补丁](results/csharp/changes.patch) · [独立探针输出](results/csharp/probe.txt)
- [编码前契约规范](../../skills/code-taste/references/code-write-contracts.md)

归档的会话记录和运行元数据已脱敏。事件行号、退出码和 CLI 版本与原始记录一致。

## 复现

从仓库根目录运行。需要已登录的 Codex CLI、Python、Git 和包含 Phase 8.5 指定提交的本地上游镜像。用 `CR81_JAVA` 和 `CR81_CSHARP` 指定镜像。也可给每个 `prepare` 命令加 `--snapshot /path/to/fixture/repo`，以完整的 Phase 8.5 快照代替镜像。Java 使用 `java1`，C# 使用 `csharp1`。脚本核对快照的基线及暂存树，复制到临时目录，再从 `7a8d958` 安装 `AGENTS.md` 和 Code Taste，提交为干净的编码基线。

```sh
run_dir=$(mktemp -d)
python3 benchmarks/code-write/run.py prepare java1 "$run_dir/java"
python3 benchmarks/code-write/run.py prepare csharp1 "$run_dir/csharp"
python3 benchmarks/code-write/run.py session java1 "$run_dir/java"
python3 benchmarks/code-write/run.py session csharp1 "$run_dir/csharp"
```

会话通过标准输入收到对应的普通编码请求，原文保存在 `prompt.txt`。脚本记录 JSONL、退出状态、基线、补丁和最终 Git 状态。两次运行使用各自的临时仓库和 workspace-write 沙箱。若在另一个沙箱内启动 CLI，请使用能初始化 Codex CLI 的终端。

用独立探针复核 C#。第二个参数指向同时包含 Roslyn 4.11 编译器和 .NET 8.0.34 运行时的 SDK 根目录。查看 JSONL 中取证是否先于项目编辑，并用最终 Git 状态确认 Java 的冲突暂停。

```sh
python3 benchmarks/code-write/probe.py "$run_dir/csharp/repo" /path/to/dotnet-sdk
```
