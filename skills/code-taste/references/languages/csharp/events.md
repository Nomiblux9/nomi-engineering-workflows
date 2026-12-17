# CS-TASTE-003 · 事件与必经流程

**删掉所有订阅者，发布者还能正确完成吗？** 如果不能，追查谁保证订阅存在、先后顺序和失败传播。对于新业务流程，优先把必须成功的操作显式写出来。已有框架的取消事件、验证事件或 UI 协议有自己的约定，先核对契约。

## 保存与刷新

假设旧流程订阅 Saving 做权限校验，订阅 Saved 做持久化，窗口也靠 Saved 重新加载。新窗口先订阅时可能读到旧数据。改成让保存者明确等待校验和持久化，完成后再通知。

```csharp
await EnsureAllowedAsync(document, ct);
await store.SaveAsync(document, ct);
Saved?.Invoke(this, EventArgs.Empty);
```

这里假定 Saved 是同步通知，允许处理器异常传播。若保存已经提交，监听失败不能导致调用者误以为写入失败并重试。此时应按项目约定区分“保存成功、刷新失败”，并明确其他监听器是否继续。通知也不保证跨进程可靠投递。

## 三个容易漏掉的调用点

- **注册与解绑**　长寿命发布者会通过委托持有订阅者。窗口每次显示时注册，应在对应关闭或停用路径解绑。用具名处理器或保存同一委托实例。不要指望重新写一个相似 Lambda 就能移除原订阅。重复注册后仅解绑一次可能仍有回调。
- **同步与异步**　框架要求 void 的异步事件处理器可以保留 async void，内部等待可独立测试的 Task 方法，并在事件边界按应用策略处理异常。发布者无法通过普通事件调用等待该处理器完成。
- **多个异步参与者**　直接 await 多播 Func<Task> 的返回值只等待最后返回的任务。若每项都必须完成，使用显式任务集合或逐个等待，定义顺序与失败策略。若只允许首个处理者接手，比较[责任链](../../patterns/chain-of-responsibility.md)。

**验证**　零订阅时检查核心操作。重复打开、关闭同一视图后，每次发布只触发仍活跃的订阅。首个监听者抛错、最后一个先完成时，分别检查保存结果和其他处理者的行为。已有[观察者](../../patterns/observer.md)满足这些契约时保留。

参考 [事件订阅与解绑](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/events/how-to-subscribe-to-and-unsubscribe-from-events)、[多播委托](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/delegates/using-delegates)、[异步返回类型](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/async-return-types)。
