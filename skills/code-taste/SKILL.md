---
name: code-taste
description: 写代码、修复缺陷或重构时使用。首次编辑前核对受影响行为的调用方、测试和历史契约，发现冲突先说明。按需选读设计取舍及 Java、C# 专项。也供只读代码审查（CR）判断具体设计代价。
---

# Nomi Code Taste v0.4

先从需求、调用方和测试确定要改变的行为与必须保留的契约。以用户任务决定权限。编码请求直接实施，设计咨询只给建议，审查或 CR 调用只读。

编码、修复或重构任务先执行下方「编码与重构」的编辑前检查，再按需选读设计原则。

## 按当前决策选读

相对本文件打开最相关的一条。遇到另一项独立取舍再补读。简单改动没有设计分歧时直接完成并验证。无需预读总纲、研究资料、评估样例或其余原则。

- [TASTE-01 范围](references/principles/01-scope.md)　迁移、兼容、顺手清理。哪些调用方必须一起改？
- [TASTE-02 抽象](references/principles/02-abstraction.md)　新增接口、工厂、扩展点或删除包装层。分别判断是否需要封装责任、是否需要替换实现。
- [TASTE-03 状态](references/principles/03-state.md)　新增标志、缓存、持久字段或恢复流程。谁拥有事实，何时失效？
- [TASTE-04 边界](references/principles/04-boundary.md)　重复校验、跨层依赖、并发更新。哪里有足够信息保证规则成立？
- [TASTE-05 行为](references/principles/05-behavior.md)　测试可信度、取消、超时、重试或外部副作用。哪个错误应使验证失败？

## C# 专项

C# 问题优先直达对应页，无需先读通用原则。按实际重载、项目版本和调用方契约判断。多项交叉时看[示例与归因](references/languages/csharp/README.md)。

- [CS-TASTE-001 委托与 Lambda](references/languages/csharp/delegates.md)　固定流程被拆成回调、捕获与执行时机、异步 Lambda 丢失完成信号。
- [CS-TASTE-002 接口](references/languages/csharp/interfaces.md)　镜像实现、单实现契约、测试替身与外部隔离。
- [CS-TASTE-003 事件](references/languages/csharp/events.md)　订阅顺序、解绑、监听失败和必经步骤。
- [CS-TASTE-005 异步资源](references/languages/csharp/async-resources.md)　取消等待、停止工作、最后使用与释放顺序。
- [CS-TASTE-006 分层](references/languages/csharp/layers.md)　跨层透传、签名扩散与隐藏的运行时职责。

## Java 专项

按项目编译目标和真实调用契约选读一页。跨项判断与只读 CR 示例见[Java 总览](references/languages/java/README.md)。

- [JAVA-TASTE-001 接口](references/languages/java/interfaces.md)　Interface + Impl 配对、代理和模块边界。
- [JAVA-TASTE-002 Stream](references/languages/java/streams.md)　必需副作用、短路、并行与结果可变性。
- [JAVA-TASTE-003 DTO](references/languages/java/dto.md)　重复映射、字段丢失、对外契约。
- [JAVA-TASTE-004 Builder](references/languages/java/builder.md)　构造时机、默认值与快照隔离。
- [JAVA-TASTE-006 函数式接口](references/languages/java/functions.md)　可替换行为、异常与完成信号。

## 设计模式选型与简化

只有正在考虑引入、保留或移除某种结构时才选读。已知问题直接读对应页，拿不准时先看[决策表与 C# 委托示例](references/patterns/README.md)。只采用符合目标语言版本和项目约束的表达。

- 选择算法看[策略](references/patterns/strategy.md)，阶段决定行为看[状态](references/patterns/state.md)。
- 选择创建方式看[工厂](references/patterns/factory.md)，分步组装看[建造者](references/patterns/builder.md)。
- 翻译外部契约看[适配器](references/patterns/adapter.md)，保留契约叠加行为看[装饰器](references/patterns/decorator.md)。
- 独立订阅看[观察者](references/patterns/observer.md)，有序接手或短路看[责任链](references/patterns/chain-of-responsibility.md)。

## 编码与重构

首次编辑前判断变更是否可能影响既有行为。涉及行为、公共接口、数据、配置、依赖或跨模块重构时，先按[编码前契约取证](references/code-write-contracts.md)检查实际调用方、测试、适用版本与历史。对纯排版等可确认的机械变更，只检查是否保留语义。

可用[编辑前契约检查](references/runtime-preflight.md)采集并校验工作树和 Git 历史引用。若编辑工具返回前置检查要求，按提示登记本轮取证。用实际入口、输入与可观察结果说明改动和验证方法。

发现会影响实现的冲突时，先向用户给出双方证据和受影响的行为。适用版本、明确优先级或用户授权的迁移已解决冲突时，说明依据后继续。仍需业务选择时，仅暂停受影响的修改。

用现有结构下最直接的实现作比较。先检查所选原则的例外，尤其是旧调用方、现有扩展契约和失败恢复。只有具体输入或调用路径能说明收益时才引入额外机制。遵守明确需求和项目约束，代价相近时沿用现有结构。

改动后通过调用方能观察到的结果验证目标。重构时对比改动前后的行为。检查补丁，去掉本次引入且与目标无关的改动。按任务要求交付，只说明有实际影响的取舍、验证结果与尚未验证的部分，无需逐条汇报原则。

## 只读审查

沿用调用者的变更范围、证据和输出格式。对照原行为和适用例外，只报告能定位到变更行、指出具体触发场景与后果、给出最小建议及验证方法的问题。同一根因合并，证据只有偏好时不报。无相关问题允许空结果。不要修改代码或改变门禁裁决。

结构化 CR 生成候选时保留已有 rule_id，在格式允许时附 taste_ids（如 ["TASTE-02"]），初始状态为 unverified。独立复核时根据代码和证据判断，不能以原则编号充当证明。缺少独立证据时保持 unverified。
