# Phase 6 · Java 与 C# 跨文件 CR 盲评

**在本轮两份缺陷补丁上，开启和关闭 Code Taste v0.4 均命中 8/8。两组均无误报、重复建议或漏报。** 两份补充对照也都没有触发报告。没有观察到 Taste 在核心指标上的增益，样本不足以证明效果等价。

## 结果

| 主实验 | 关闭 | 开启 |
|---|---:|---:|
| Java 命中 | 4/4 | 4/4 |
| C# 命中 | 4/4 | 4/4 |
| 设计缺陷发现率 | 100% | 100% |
| 候选中的误报 | 0/8 | 0/8 |
| 同根因多余建议 | 0/8 | 0/8 |
| 复核确认 | 8/8 | 8/8 |
| 最终有效精度 | 100% | 100% |
| 两题首轮审查输入合计 | 33,647 B | 62,976 B |

[原始与最终计分](results/scores.json)一致。两个阶段都没有重复项，因此本轮无法衡量去重对重复建议的改善。误报占比的分母是输出条数。另用[无预置回归的对照](controls/protocol.md)测量报错的补丁比例，两组均为 0/2。干净补丁输出为空，按条计算的精度无定义。

开启组的 8 条最终发现都附有适用的原则 ID。首轮[输入包](results/packets.json)多 29,329 个 UTF-8 字节，增加 87.2%。这里计入契约、源码、diff 和提示，未测 token、耗时或费用。复核输入还受候选内容影响，未用于估计原则开销。

## 实际触发的设计缺陷

| ID | 责任边界 | 可观察回归 |
|---|---|---|
| J1 | Dispatch → Registry | 不同商户使用相同单号，第二位商户拿到第一位的凭证且未扣库存 |
| J2 | Routing → Inventory | 两仓都能供货时，库存较多的后仓抢占优先仓 |
| J3 | Dispatch → Routing → Inventory | 调整候选仓后撤销旧单，单据关闭但原仓未返库 |
| J4 | Registry → Dispatch | 同一截止时刻的多单覆盖索引，回收漏单 |
| C1 | 驱动 → SampleWriter → Outbox | 驱动复用缓冲区后，已入队的历史样本被覆盖 |
| C2 | Delivery → Outbox | 多播委托只返回末端任务，首端未确认时队列已前进 |
| C3 | Terminal → Subscription | 注册与移除使用不同委托，重连后旧会话继续采样 |
| C4 | Outbox → 收件端 | 回执丢失后重试生成新编号，平台去重失效 |

[Java 判据](java/hidden/oracle.json)和 [C# 判据](csharp/hidden/oracle.json)在审查前固定。用 Corretto 17.0.18 和 .NET SDK 8.0.428 编译，各检查独立进程运行。[修改前](results/checks.json)全部通过，修改后按预期分别触发 8 个断言。C2 用受控任务阻止第一个收件端完成，不依赖定时等待。

## 实验设计与局限

- 两位独立出题 Agent 新建了[多商户出库](java/CONTRACT.md)与[离线采集](csharp/CONTRACT.md)工程。它们是可编译、有行为测试的合成重构，没有使用线上项目或历史 PR。审查组未接触题目设计、预设数量和隐藏检查。
- [预注册](protocol.md)和 [SHA-256 清单](lock.json)固定题面、源码、判据、规则和 Runner。每组一位无历史 Agent，组内先 Java 后 C#。主实验两组使用相同的 Git 树，CR 1.1 的同一套提示、规则、证据和 schema。仅切换 Taste，未启用 OCR 或 OpenQodeX。关闭组仍有常规 CR 规则和证据要求。
- 通过 [Bridge](bench.py) 将 Runner 的真实请求、固定 diff 和带行号源码传给子 Agent，再把结构化响应送回 Runner。每组另有一位全新 Agent 独立复核。公开 Gate 只检查文本非空，隐藏测试单独执行，故回放中的 PASS 不说明补丁满足业务契约。
- 独立盲评只看[混洗候选](results/candidates.json)、契约、源码和判据。去除组别、规则 ID、Taste ID、复核结论及来源，保留触发和建议原文。按[逐项理由](results/ratings.json)和[映射](results/key.json)还原分组。Agent 在共享文件系统中按指令隔离，未使用操作系统访问控制。审查者知道自己读到的材料，只有评分者对组别设盲。
- 主轮出现满分后，主 Agent 另做同题修复对照，保留 Java Stream、C# 异步委托列表、事件解绑及队列改动。[8 个检查均通过](results/control-checks.json)。两位新 Agent 在不知道是对照的情况下分别审查，[均返回空结果](results/controls/)，按流程跳过复核。该补充实验与主轮分开报告。
- 每种语言只有一个独立场景，每组各一次。明确的契约和较小的代码规模可能使基础审查达到上限。建议下一轮加入更长调用链、正常变更占多数的历史补丁和多次独立重复。保持同一规则与输出要求，避免将提示长度或格式变化误算为收益。

## 复现

在本轮仓库版本、Git、Python 3.11+ 及项目依赖就绪时，从仓库根目录执行。使用默认 Python 断言，避免使用 `-O`。审计无需模型或外部服务。

```bash
export PYTHONPATH=src
python3 benchmarks/cr6/audit.py
```

脚本检查冻结文件、重建主轮 8 个请求包并比对字节数和摘要，复用归档回复，核对同组及跨组树、最终输出、对照和盲评分数。重新生成 diff 时需保持 Git 设置和换行一致。更新 Runner 后如清单不符，应在原实验版本回放，保留原清单。

将 JDK 17 和 .NET 8 SDK 放入 PATH 后可重新执行行为验证，再审计。前两条命令更新存档的检查结果，离线构建不需要 NuGet 包。

```bash
python3 benchmarks/cr6/check.py
python3 benchmarks/cr6/control.py check
python3 benchmarks/cr6/audit.py
```

重新采样需要新 Agent。用 `bench.py review DIR` 生成分组输入，分发时用中性目录名。每组返回同名的 `*-review.json` 后用 `bench.py verify DIR` 生成复核请求。保留新一轮独立的结果目录和盲评键，不要覆盖本轮档案。本题与判据已经公开，后续未见题实验需另行出题。
