# 设计模式决策指南

先指出当前代码中必须一起改的地方、调用方可能犯的错误，或必须维持的协作顺序。用最简单的实现解决同一问题，再看引入模式能省掉哪些责任、增加哪些概念。**如果说不出哪个现有调用方会受益，就先保留直接实现。**

## 从问题选读

| 当前变化 | 先试什么 | 什么时候再往下读 |
|---|---|---|
| 同一操作有几种算法 | 具名函数、局部分支 | [策略 Strategy](strategy.md)　算法由调用方独立选择 |
| 创建时需要选实现 | 直接构造、具名创建函数 | [工厂 Factory](factory.md)　多个入口重复组装同一组依赖 |
| 同一对象需要分步组装 | 命名参数、值对象 | [建造者 Builder](builder.md)　中间态不应泄漏，步骤之间有约束 |
| 同一命令在不同阶段有不同含义 | 枚举与转换表 | [状态 State](state.md)　合法动作与副作用分散在多个方法 |
| 事实发生后有多个接收方 | 显式调用 | [观察者 Observer](observer.md)　发布方不决定谁监听 |
| 保持原接口，增加可组合行为 | 一个包装函数 | [装饰器 Decorator](decorator.md)　多个入口需要不同组合 |
| 同一概念在外部协议中表达不同 | 局部转换函数 | [适配器 Adapter](adapter.md)　单位、错误或生命周期差异泄漏到调用方 |
| 一组处理者决定谁接手 | 条件判断、顺序循环 | [责任链 Chain of Responsibility](chain-of-responsibility.md)　处理顺序可变且存在接手或短路 |

## 分不清时，先追一次真实调用

- **策略与状态**　谁决定下一次行为？调用者选择计价算法看策略。订单完成付款后自行改变可执行动作看状态。
- **工厂与建造者**　难点在选择哪种实现，还是保证逐步组装出合法对象？前者关注创建决策，后者关注构造过程。两者都简单时直接构造。
- **适配器与装饰器**　需要翻译契约看适配器。调用方仍使用同一契约，只增加外围行为看装饰器。
- **观察者与责任链**　多个独立订阅者都可能收到通知看观察者。前一个处理者可以让后续处理者不再参与看责任链。每一步必须成功且顺序固定时，优先写出完整流程。

## C# 示例：三个委托是否值得保留

针对捕获、异步回调和重载选择，另见 [C# 委托与 Lambda](../languages/csharp/delegates.md)。

假设当前入口是 `RunAsync(open, process, close)`，参数都是 `Func<CancellationToken, Task>`。先查实际传入的方法、捕获的对象和异常路径。

| 调用证据 | 选择 | 可以推翻该选择的事实 |
|---|---|---|
| 三个方法始终来自同一会话，打开后必须成对关闭 | 让会话或一个具名方法维护顺序和清理；具体类型即可 | 框架明确要求三个独立回调，保留框架入口并在内部协调 |
| 只替换处理算法，资源始终由宿主持有 | 宿主管理打开与关闭，仅保留处理委托 | 算法还各自拥有初始化和释放约束，考虑具名策略对象 |
| 完成后可选地刷新多个视图 | 将完成通知与必经流程分开，按订阅生命周期决定是否用事件 | 任一回调失败必须使主操作失败，此时需要显式结果或异常传播 |

代码示意，假设会话实现 `IAsyncDisposable`，由当前方法独占，成功打开后必须释放。这里只开放一个真实变化点。

```csharp
async Task RunAsync(Func<Session, CancellationToken, Task> process,
                    CancellationToken ct)
{
    await using var session = await OpenAsync(ct);
    await process(session, ct);
}
```

若会话是借用的，释放仍由所有者负责。若关闭包含提交或回滚，显式保留相应业务操作，不能假定释放等同于提交。若处理方式也固定，直接调用具名方法。验证成功、打开失败、处理中异常与取消时的清理次数和调用方收到的结果。

## 编码与 CR 共用

编码时按实际变化选择最轻的表达，只有实质取舍才解释理由。重构已有模式时，先查公共扩展点、配置、测试替身和资源所有权。没有足够证据表明移除有收益时维持原状。

CR 中先定位变更行和调用路径，再找能证伪建议的合法场景。示例：“新增的完成回调排在释放回调之前。完成回调抛错时，后续释放不会运行。把释放移回资源所有者，并测试完成失败时只释放一次。”仅凭出现委托、类名或缺少某个模式不报问题。沿用原有 TASTE 编号和调用方输出约定，模式名不决定严重性。

## 参考范围

[模式目录](https://refactoring.guru/design-patterns/catalog)提供经典术语，工厂一页同时讨论更轻的创建函数。采用、保留和简化条件是本仓库的判断。语言列以现代 C#、Java 17、Python 3.11 为例，具体项目按实际工具链选择。语言表达可以直接实现模式意图，无需额外的类层次。

- C# 参考 [委托与事件](https://learn.microsoft.com/en-us/dotnet/csharp/distinguish-delegates-events)、[委托调用](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/delegates/using-delegates) 和 [记录类型](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/types/records)。
- Java 参考 [函数式接口](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/function/package-summary.html) 和 [记录类](https://docs.oracle.com/en/java/javase/17/language/records.html)。
- Python 参考 [高阶函数](https://docs.python.org/3/library/functools.html)、[数据类](https://docs.python.org/3/library/dataclasses.html) 和 [枚举](https://docs.python.org/3/library/enum.html)。
