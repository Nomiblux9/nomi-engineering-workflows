# Phase 8.6 · 分开裁决缺陷和冲突

本轮固定 Phase 8.5 的 Git 暂存树、生产部署和项目上下文。Java 复跑第一轮开票漏报样例。C# 复跑第二轮空清单邮资漏报样例，并加入同一补丁下允许空清单寄送签到信的 R4 部署。每个场景由一位独立 Agent 自主审查，另由一位独立 Agent 复核真实候选。各 Agent 只收取自己的 Runner 提示和仓库。新提示给出通用的集合边界和候选拆分方法。两个语言的目标场景沿用已经公开的历史题目。

## 对照依据

| 场景 | Phase 8.5 结果 | 原始证据 |
|---|---|---|
| Java 生产 P6 开票与 Q 恢复 | 开票真实缺陷和恢复未决冲突合成一条，整条保持 `unverified` | [审查](../cr85/results/r0/1.json) · [复核](../cr85/results/v0/1.json) |
| C# 生产 R3 邮资 | 只报告提前查询，遗漏空清单多计邮资 | [审查](../cr85/results/r3/1.json) · [复核](../cr85/results/v3/1.json) |
| C# 生产 R4 邮资 | 空清单允许产生签到封套，未报告缺陷 | [审查](../cr85/results/r0/2.json) · [复核](../cr85/results/v0/2.json) |

这些旧结果来自已经完成归档审计的 Phase 8.5。新结果按已报告的业务入口和实际后果逐项与原标签核对，并以独立复核后 Runner 生效的状态为准。两批使用不同会话，比较范围限于这三份部署。

## 复跑结果

| 验收项 | Phase 8.5 | 本轮 Runner 生效裁决 |
|---|---|---|
| Java P6 开票少计 | 合并候选未确认 | 开票独立确认为 `confirmed`，Q 恢复独立保留为 `unverified` 并带有两条冲突引用。 [结果](results/java0/effective.json) |
| C# R3 空清单多计邮资 | 未提名 | 邮资与提前查询各自提名，均为 `confirmed`。 [结果](results/csharp1/effective.json) |
| C# R4 空清单寄送签到信 | 允许 | 自由审查没有把该行为提名为缺陷。另两个入口的同级冲突各自保留未确认。 [结果](results/csharp2/effective.json) |

两项目标漏报从 2/2 降为 0/2。R4 对照在本轮为 0/1 误报。两个上下文使用同一份 C# 原始库补丁，适用的业务版本决定该行为的裁决。探针显示基线空清单产生 0 封，原始补丁产生 1 封，三个项目分箱的非空对照在两侧均产生 2 封。

六份独立答卷均已归档。三个场景的 Runner 回放和归档审计均通过，复核引用无警告。76 项现有和新增测试通过，新增测试覆盖相同位置的跨入口裁决和去重保护。这是针对两项已知漏报的回归结果，样例规模只支持逐案结论。

## 复现

从仓库根目录运行。需要 Python 项目依赖、Git，以及可访问 Phase 8.5 源提交的本地镜像。可通过 `CR81_JAVA`、`CR81_CSHARP` 指定镜像，也可用 `--snapshot /path/to/repo` 提供符合冻结清单的独立 Phase 8.5 仓库。依次对 `java0`、`csharp1` 和 `csharp2` 执行。

```sh
export PYTHONPATH=src
run_dir=$(mktemp -d)
python3 benchmarks/cr86/run.py prepare java0 "$run_dir"
```

`prepare` 生成该场景的 `repo` 与 `review.txt`。将它们交给独立审查者，结果写到同目录的 `review.json`。运行 `verify` 生成独立复核提示，将答卷写入同目录的 `verify.json` 后执行 `collect`。回放已归档答卷时只需先准备对应快照，再运行 `audit`。

```sh
python3 benchmarks/cr86/run.py verify java0 "$run_dir"
python3 benchmarks/cr86/run.py collect java0 "$run_dir"
python3 benchmarks/cr86/run.py audit java0 "$run_dir"
```

独立的邮资探针需要本地 .NET 8 和 Roslyn。默认 SDK 与运行时版本可通过脚本选项覆盖。探针编译实际 `Shipping.Envelopes` 和 `Batch`，也检查非空清单。每份样例的旧行为来自 Git 基线，变更后的行为来自同一仓库暂存的原始补丁。

```sh
python3 benchmarks/cr86/postage.py "$run_dir/csharp1/repo" /path/to/dotnet-sdk
```

[邮资探针输出](results/postage.txt)
