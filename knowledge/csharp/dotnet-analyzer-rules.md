# C# · 工程规约索引

这份索引以 Microsoft 的 C# 编码约定和 .NET Framework Design Guidelines 为基础，补充异常、异步、资源和应用框架的官方实践。编码约定主要适用于代码风格，框架设计指南主要适用于可复用库与公开 API。具体规则的适用范围见各条。 [C# 编码约定](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/coding-style/coding-conventions) · [.NET 框架设计指南](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/)

**建议门禁**表示可以用具体的编译诊断、可重复测试或项目断言判定违规。**项目决定**表示需要结合 API 契约、项目类型、调用者或受支持版本判断。两类规则均可用于人工审查，项目可把已经明确的约定固化为检查。

## 命名与代码风格

| 工程规约 | 出处 | 采用与验证 |
| --- | --- | --- |
| 类型和公开成员使用 PascalCase，接口名用 I 前缀。参数和局部变量使用 camelCase。 | [Microsoft · 命名指南](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/naming-guidelines) · [C# 编码约定](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/coding-style/coding-conventions) | **项目决定**。项目可用 EditorConfig 的 [IDE1006](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/style-rules/naming-rules) 检查选定的符号范围。公开 API 改名时还要核对兼容性。 |
| 返回可等待操作的异步 API 按 TAP 约定使用 Async 后缀，让调用方能从名称识别异步入口。 | [Microsoft · 基于任务的异步模式](https://learn.microsoft.com/en-us/dotnet/standard/asynchronous-programming-patterns/task-based-asynchronous-pattern-tap) | **项目决定**。框架固定签名、接口实现和事件处理器按相应契约处理。 |
| 使用一致的缩进、括号和换行风格。采用 .NET Runtime 的内部字段约定时，用 _ 前缀区分私有实例字段。 | [.NET Runtime · C# 代码风格](https://github.com/dotnet/runtime/blob/main/docs/coding-guidelines/coding-style.md) | **项目决定**。选定规范后可用 EditorConfig 统一维护。 |

## API、类型与事件

| 工程规约 | 出处 | 采用与验证 |
| --- | --- | --- |
| 公开 API 明确参数、返回值与属性的可空契约。调用方按契约处理缺值。 | [Microsoft · 可空引用类型](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/null-safety/nullable-reference-types) | **建议门禁**。启用 nullable 后，可对明确范围启用 CS8602 等诊断。外部 API 的注解和已有调用方仍需核对。 |
| 属性用于表达对象状态。可能耗时、触发外部 I/O 或产生明显副作用的操作，优先暴露为方法。 | [Microsoft · 属性设计](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/property) | **项目决定**。走查调用频率和实际实现，例如数据绑定是否会反复读取属性。 |
| 在公开入口提前校验调用者可控制的无效参数，使用准确的异常类型和参数名。 | [Microsoft · 参数设计](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/parameter-design) | **建议门禁**。对明确的公共输入约束写边界测试，例如越界值和无效标识符。 |
| 按消费者实际所需的能力设计接口。发布后扩展前先核对现有实现方、目标运行时及调用方。 | [Microsoft · 接口设计](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/interface) · [Code Taste · 接口](../../skills/code-taste/references/languages/csharp/interfaces.md) | **项目决定**。审查时列出现有实现、注册点和消费者，确认接口变更可独立迁移。 |
| 兼容的公开 API 升级保留既有签名和已承诺的行为。变更默认值、重载或异常契约时，先检查受影响的调用方式。 | [Microsoft · .NET 库变更与兼容性](https://learn.microsoft.com/en-us/dotnet/core/compatibility/library-change-rules) | **建议门禁**。对承诺兼容的库检查公共 API，并用旧客户端测试行为兼容性。 |
| 事件负责通知。若发送者需要确认每个处理者完成或取得结果，使用能表达完成和失败的显式契约。 | [Microsoft · 事件设计](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/event) · [Code Taste · 事件](../../skills/code-taste/references/languages/csharp/events.md) | **项目决定**。核对发布顺序、订阅者异常的影响和解绑责任。 |

## 集合与 LINQ

| 工程规约 | 出处 | 采用与验证 |
| --- | --- | --- |
| 集合返回值用空集合表达无元素。业务上确实存在未知或未加载状态时，明确表达这种状态。 | [Microsoft · 集合设计指南](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/guidelines-for-collections) | **项目决定**。公开 API 迁移先查看调用方是否依赖原来的 null 语义。 |
| 公开集合接口表达调用者需要的读写权限。提供只读视图时说明它是否随源集合更新。 | [Microsoft · 集合设计指南](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/guidelines-for-collections) | **项目决定**。针对公开属性确认调用者能否间接修改所有者的状态。 |
| 查询依赖资源生命周期或需要稳定快照时，在合适边界执行查询。对延迟查询明确由谁枚举、允许枚举几次。 | [Microsoft · 查询执行与延迟执行](https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/ef/language-reference/query-execution) | **项目决定**。测试 DbContext 释放后的访问和重复枚举。对大数据流保留真正需要的惰性。 |

## 异常与故障恢复

| 工程规约 | 出处 | 采用与验证 |
| --- | --- | --- |
| 在能恢复、补偿或翻译错误的层捕获异常。全局边界负责记录并转成对调用者约定的错误。 | [Microsoft · 异常最佳实践](https://learn.microsoft.com/en-us/dotnet/standard/exceptions/best-practices-for-exceptions) | **项目决定**。查看入口和异常中间件，确认失败不会被误报为成功。 |
| 在 catch 内重新抛出当前异常时保留原始堆栈。转换异常时保留底层原因。 | [Microsoft · 异常最佳实践](https://learn.microsoft.com/en-us/dotnet/standard/exceptions/best-practices-for-exceptions) | **建议门禁**。可用 [CA2200](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca2200) 检查破坏堆栈的重新抛出方式。 |
| 预计会频繁失败的探测，用适当的 Try 模式表达。意外故障按异常契约传播。 | [Microsoft · 异常最佳实践](https://learn.microsoft.com/en-us/dotnet/standard/exceptions/best-practices-for-exceptions) | **项目决定**。审查时区分非法输入、正常查询落空和依赖服务故障。 |
| 改动多个外部状态时，明确中途失败如何恢复。补偿也可能失败时，保留足够的信息供后续处理。 | [Microsoft · 异常最佳实践](https://learn.microsoft.com/en-us/dotnet/standard/exceptions/best-practices-for-exceptions) | **建议门禁**。在关键副作用之间注入故障，验证回滚结果、错误传播和重试后状态。 |

## 异步、取消与并发

| 工程规约 | 出处 | 采用与验证 |
| --- | --- | --- |
| 能被调用方等待的异步工作返回 Task 或适合的可等待类型。将 async void 留给需要 void 签名的事件处理器等边界。 | [Microsoft · 异步返回类型](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/async-return-types) · [Code Taste · 委托](../../skills/code-taste/references/languages/csharp/delegates.md) | **建议门禁**。让测试暂缓实际工作，验证上层在工作结束前不会确认成功，并能观察异常。 |
| 已有 CancellationToken 时，把取消意图传到支持取消的工作。明确哪些阶段允许中止，哪些收尾仍要完成。 | [Microsoft · 协作式取消](https://learn.microsoft.com/en-us/dotnet/standard/threading/cancellation-in-managed-threads) | **建议门禁**。[CA2016](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca2016)辅助检查参数传播，取消时序和收尾由测试验证。 |
| 消费 ValueTask 时遵守该返回值的约束。需要复用、共享或并行等待结果时，明确转换成 Task 的位置。 | [Microsoft · 异步返回类型](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/async-return-types) · [Microsoft · ValueTask 使用约束](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca2012) | **建议门禁**。可用 CA2012 检查常见错误，例如重复消费同一个 ValueTask。 |
| 同步共享状态时，为同一份状态使用一致、专用的锁对象，缩小临界区。异步互斥时选择适合等待的机制。 | [Microsoft · lock 语句](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/lock) | **项目决定**。审查所有写入路径、锁顺序和临界区里的外部调用。 |
| 后台工作应有明确的生命周期所有者，停止时等待必要的工作结束，并记录无法处理的失败。 | [Microsoft · BackgroundService 服务作用域](https://learn.microsoft.com/en-us/dotnet/core/extensions/scoped-service) · [Code Taste · 异步与资源](../../skills/code-taste/references/languages/csharp/async-resources.md) | **建议门禁**。测试宿主停止、后台工作仍在进行和后台工作失败的场景。 |

## 资源、依赖与分层

| 工程规约 | 出处 | 采用与验证 |
| --- | --- | --- |
| 创建、借用和转移资源时明确谁负责释放。同步和异步资源分别采用适合的释放方式，释放发生在最后一次使用之后。 | [Microsoft · Dispose](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/implementing-dispose) · [Microsoft · DisposeAsync](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/implementing-disposeasync) | **项目决定**。先核对所有权，再采用 [CA2000](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca2000) 或测试覆盖漏释放和提前释放。 |
| 重复释放应安全。组合类型应释放它拥有的可释放依赖。 | [Microsoft · Dispose](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/implementing-dispose) | **建议门禁**。对自有资源和借用资源分别验证重复释放、部分初始化失败及清理次数。 |
| 由依赖注入容器管理的服务随其作用域释放。单例和后台服务需要作用域服务时，为工作显式建立作用域。 | [Microsoft · 依赖注入指南](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/guidelines) · [Microsoft · BackgroundService 服务作用域](https://learn.microsoft.com/en-us/dotnet/core/extensions/scoped-service) | **建议门禁**。对使用对应容器的项目启用适用的作用域验证，并测试后台工作结束后的资源释放。 |
| 分层规则按项目定义的依赖方向来写，例如领域程序集不依赖基础设施。跨层抽象应对应可说明的责任或变化点。 | [Code Taste · 分层](../../skills/code-taste/references/languages/csharp/layers.md) · [ArchUnitNET](https://github.com/TNG/ArchUnitNET) | **项目决定**。用架构测试执行已经确定的程序集或命名空间边界。 |

## 日志与测试

| 工程规约 | 出处 | 采用与验证 |
| --- | --- | --- |
| 用稳定的消息模板和具名字段记录关键事件。记录失败原因时把异常对象传给日志框架。 | [Microsoft · C# 日志](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/overview) | **项目决定**。检查实际日志能否按字段聚合和追踪失败。 |
| 对日志中的敏感数据执行项目的数据分类、脱敏和输出策略。 | [Microsoft · .NET 数据脱敏](https://learn.microsoft.com/en-us/dotnet/core/extensions/data-redaction) | **建议门禁**。使用合成敏感值测试正常和失败路径的实际输出。 |
| 用测试验证调用者能观察到的行为。每个用例说明场景和预期，覆盖触发缺陷的输入与相邻正常输入。 | [Microsoft · 单元测试最佳实践](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-best-practices) · [Code Taste · 可观察行为](../../skills/code-taste/references/principles/05-behavior.md) | **建议门禁**。执行对应测试套件，并检查测试是否能在关键行为退化时失败。 |

分析器的完整目录和 SDK 默认严重级别可按项目所用版本查阅。 [Microsoft Learn · .NET 源码分析](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/overview)
