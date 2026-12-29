---
name: code-taste
description: 写代码、修复缺陷或重构时使用。首次编辑前按改动风险核对受影响行为的调用方、测试和历史契约，发现冲突先说明。按需选读设计取舍及 Java、C# 专项。
---

# Nomi Code Taste v0.4

先从需求、调用方和测试确定要改变的行为与必须保留的契约。以用户任务决定权限。编码请求直接实施，设计咨询只给建议。

编码、修复或重构任务先执行下方「编码与重构」的编辑前检查，再按需选读设计原则。

## 按当前决策选读

相对本文件打开最相关的一条。遇到另一项独立取舍再补读。简单改动没有设计分歧时直接完成并验证。无需预读总纲、研究资料或其余原则。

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
- [CS-TASTE-004 LINQ 与延迟执行](references/languages/csharp/linq.md)　延迟查询、多次枚举、IQueryable 和查询中的副作用。
- [CS-TASTE-005 异步资源](references/languages/csharp/async-resources.md)　取消等待、停止工作、最后使用与释放顺序。
- [CS-TASTE-006 分层](references/languages/csharp/layers.md)　跨层透传、签名扩散与隐藏的运行时职责。
- [CS-TASTE-007 值与相等性](references/languages/csharp/value-equality.md)　record、Equals/GetHashCode、可变键和集合相等。

## Java 专项

按项目编译目标和真实调用契约选读一页。跨项判断与设计案例见[Java 总览](references/languages/java/README.md)。

- [JAVA-TASTE-001 接口](references/languages/java/interfaces.md)　Interface + Impl 配对、代理和模块边界。
- [JAVA-TASTE-002 Stream](references/languages/java/streams.md)　必需副作用、短路、并行与结果可变性。
- [JAVA-TASTE-003 DTO](references/languages/java/dto.md)　重复映射、字段丢失、对外契约。
- [JAVA-TASTE-004 Builder](references/languages/java/builder.md)　构造时机、默认值与快照隔离。
- [JAVA-TASTE-005 Optional](references/languages/java/optional.md)　返回值的缺失、空集合与失败的区别。
- [JAVA-TASTE-006 函数式接口](references/languages/java/functions.md)　可替换行为、异常与完成信号。
- [JAVA-TASTE-007 值相等、哈希与 record](references/languages/java/value-equality.md)　record、equals/hashCode、可变键和数组字段。

## 设计模式选型与简化

优先选择合适的设计模式。先识别变化点、对象生命周期、协作顺序或扩展需求，再选能更清楚表达这些约束的模式；用当前语言能直接表达模式意图时，采用最小结构，不为套模式增加无用层次。需要引入、保留或移除某种结构时再选读。已知问题直接读对应页，拿不准时先看[决策表与 C# 委托示例](references/patterns/README.md)。

- 选择算法看[策略](references/patterns/strategy.md)，阶段决定行为看[状态](references/patterns/state.md)。
- 选择创建方式看[工厂](references/patterns/factory.md)，分步组装看[建造者](references/patterns/builder.md)。
- 翻译外部契约看[适配器](references/patterns/adapter.md)，保留契约叠加行为看[装饰器](references/patterns/decorator.md)。
- 独立订阅看[观察者](references/patterns/observer.md)，有序接手或短路看[责任链](references/patterns/chain-of-responsibility.md)。

## 编码与重构

首次编辑前判断变更是否可能影响既有行为。纯格式或无语义改动只确认不改变行为；内部小改动检查直接调用方和相关测试；涉及公共接口、数据、兼容性、并发或跨模块重构时，再按[编码前契约取证](references/code-write-contracts.md)检查历史、文档、验收样例并记录证据。

直接用仓库搜索工具和 Git 核对证据，例如搜索调用方与测试、查看 `git log` / `git show`、阅读接口手册和部署配置。证据应能指到具体文件与行或提交。用实际入口、输入与可观察结果说明改动和验证方法。

发现会影响实现的冲突时，先向用户给出双方证据和受影响的行为。适用版本、明确优先级或用户授权的迁移已解决冲突时，说明依据后继续。仍需业务选择时，仅暂停受影响的修改。

用现有结构下最直接的实现作比较。先检查所选原则的例外，尤其是旧调用方、现有扩展契约和失败恢复。只有具体输入或调用路径能说明收益时才引入额外机制。遵守明确需求和项目约束，代价相近时沿用现有结构。

改动后通过调用方能观察到的结果验证目标。重构时对比改动前后的行为。检查补丁，去掉本次引入且与目标无关的改动。按任务要求交付，只说明有实际影响的取舍、验证结果与尚未验证的部分，无需逐条汇报原则。
