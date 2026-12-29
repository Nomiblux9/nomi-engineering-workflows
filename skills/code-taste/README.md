# Nomi Code Taste v0.4

**先说清要保住的行为，再看设计让谁少做了什么、又让谁多承担了什么。** 如果说不出具体代价，保留现状。

## 使用方式

[SKILL.md](SKILL.md) 是编码和只读审查共用的入口。仓库的 `.agents/skills/code-taste` 指向本目录，支持该目录的 Agent 可按任务描述选择 Skill。当前会话未发现 Skill 或平台不支持符号链接时，直接要求 Agent 读取 `skills/code-taste/SKILL.md`。跨仓库使用可将整个目录放入目标 Agent 的技能目录。无需 Runner 或项目 Profile。

本仓库的 [AGENTS.md](../../AGENTS.md) 将 Code Taste 接入普通编码任务。支持仓库级指令的 Agent 会在第一次编辑前按任务范围检查调用方、测试与历史契约，发现冲突先说明，再按适用规则或用户决定推进。接入其他仓库时，在目标仓库的 `AGENTS.md` 增加同样的编码入口，并改成当地的 Skill 路径。[编码前契约规范与验收场景](references/code-write-contracts.md)

可选的[编辑前契约检查](references/runtime-preflight.md)提供本地证据采集和 Claude Code 编辑工具 hook。它使用 Python 3.11 与 Git，无需启动 CR Runner。

- **编码**　`使用 $code-taste 给现有导出器增加 CSV，保留原格式并验证输出。`
- **重构**　`使用 $code-taste 简化任务取消逻辑，保留超时和资源释放行为。`
- **只读 CR**　`使用 $code-taste 只读审查这个 diff，沿用传入的 findings schema，只返回有具体后果的候选。`

后续 CR 调用时传入本次变更、可访问的上下文和输出契约，允许按入口相对路径读取原则。若调用方只能传文本，需提供选中的原则正文。[CR Runner](../../README.md#code-taste-in-review) 在启用 Agent 时默认从固定快照选读本目录，语义审查先读标题和首段，独立复核按具体候选展开已选页面。可用 `--no-taste` 关闭。

[研究记录与固定版本](references/sources.md) · [实施计划](../../docs/plans/code-taste.md) · [CSV 验证样例](evals/README.md) · [Phase 3 盲评报告](evals/benchmark/README.md)

## C# 专项

[五类决策与 CR 示例](references/languages/csharp/README.md)供编码、重构与只读审查使用。已知问题可直接从 SKILL.md 进入单页。

- `使用 $code-taste 检查这些委托是否在拼装固定流程，保留真正可替换的行为。`
- `使用 $code-taste 只读追踪这次导出的取消、任务完成和资源释放顺序，说明实际失败条件。`

## Java 专项

[Java 选读、CR 示例与运行方式](references/languages/java/README.md)覆盖接口、Stream、DTO、Builder 和函数式接口。可用 JDK 17 独立运行[五组示例](evals/java/JavaTasteExamples.java)。

- `使用 $code-taste 判断能否合并这组 Service 和 Impl，先检查代理和跨模块使用。`
- `使用 $code-taste 只读审查这个 Stream 改写，核对必须执行的业务动作及失败顺序。`

## 设计模式

[八种模式决策指南](references/patterns/README.md)按实际问题选读，包含 C#、Java 和 Python 的简化方式、保留条件与验证案例。比如可以问「使用 $code-taste 判断这组 C# 委托是否应保留，先检查调用方和会话的生命周期」。

Phase 3 的 Python 盲评对应 v0.1。[Phase 3.4 Java 编码与 CR 对照](evals/java-v04/README.md)评估了 v0.4 的显式使用。[Phase 6 Java 与 C# CR 盲评](../../benchmarks/cr6/README.md)比较了 Runner 自动选页与关闭 Taste 两组，均命中 8/8，未观察到额外检出。[Phase 6.1](../../benchmarks/cr61/README.md) 加入历史补丁和两轮盲评，精简组比完整组节省 29.5% 的审查输入 token。

## 遇到什么问题，读哪条原则

| 当前决策 | 首先找什么证据 | 原则 |
|---|---|---|
| 要不要顺便改这几处？ | 验收行为、现有调用方、兼容承诺 | [01 限定改动范围](references/principles/01-scope.md) |
| 要不要加接口或删除一层？ | 去掉这层后调用方要重新学什么 | [02 让抽象承担具体责任](references/principles/02-abstraction.md) |
| 要不要加字段、标志或分支？ | 事实由谁写入，什么时候失效 | [03 让状态表达真实生命周期](references/principles/03-state.md) |
| 这条规则该放在哪里？ | 哪些代码必须因同一原因一起改 | [04 把规则放在能维护它的边界](references/principles/04-boundary.md) |
| 这个改动怎么才算有效？ | 哪种错误能让验证失败，失败后留下什么 | [05 用可观察行为证明结果](references/principles/05-behavior.md) |

按问题选择。小改动通常只需想清目标和验证办法。只有当多种实现确实改变兼容性、状态归属、外部副作用或长期维护成本时，才展开比较。

## 原则冲突时

1. 写清必须发生和必须避免的结果，核对项目契约。若需求与现有承诺冲突，指出具体冲突，不能靠品味替产品决定。
2. 把最直接的可行方案作为基线。对结构性改动，给现有设计找一个成立的理由，再找一个能推翻该理由的具体输入、调用方或失败场景。
3. 排除破坏契约的方案。在其余方案中比较调用方需要知道的事、必须同步修改的位置、额外持久状态和出错后的恢复成本。代价相近时保留既有结构。多改几行能消除真实的重复责任时，允许扩大到必要的调用方。
4. 用最能区分两个方案的观察验证判断。证据不足时说明未知项。只有答案会改变实现且无法从仓库查明时，才向用户追问。

## 同一问题的完整推演

本仓库的 [run_review](../../src/nomi_engineering_workflows/engine.py) 曾用一个变量保存最近一次 Gate 的结果。此前本地复现中，必选检查 A 失败、B 成功，最终报告仍为 PASS。当前实现保留全部 Gate 结果，任何必选检查失败都会使结论为 BLOCKED；`tests/test_engine.py` 的回归测试覆盖了该行为。下表保留当时的设计推演。

| 判断 | 可选方案与取舍 |
|---|---|
| 01 | 目标是必选检查的失败不被后续成功覆盖。保留逐项证据，避免顺带改造调度器。 |
| 02 | 比较在循环内遇错即停和完成后统一裁决。若报告需要所有结果，前者丢失后续证据。一个聚合函数足以表达规则，暂时不需要可插拔策略。 |
| 03 | 每个 step 的执行事实独立保存。最终结论从必选集合和结果推导，不能靠一个可覆盖的“最近状态”。 |
| 04 | 检查负责产出结果，聚合处负责裁决。CLI 和 Markdown 消费同一结论。原有单 Gate 输出若有外部消费者，应先确定兼容方式。 |
| 05 | 对调 A 和 B，两个顺序都应 BLOCKED 且保留两项证据。全部成功应 PASS。必选项无结果时不能 PASS。文档跳过和用户覆盖另按各自契约验证。 |

**反向条件**：如果契约明确要求首次失败立即停止，允许提前返回，并显式标记后续检查未执行。此时为收齐结果继续运行会违背要求。

## 给后续工作流的约定

编码时直接采用有证据支持的方案。重构时先明确要保持的行为。CR 只采纳能指到本次变更、解释实际后果并给出验证方法的建议。同一问题只保留一个主因，其他原则可以作为佐证。Taste 本身不产生阻断结论。

能精确描述反例且可重复验证的约束，优先提议交给类型、测试或分析器。涉及业务取舍的例外保留在项目。只有跨项目仍成立、且现有原则解释不了的反例，才值得修改这套通用指导。
