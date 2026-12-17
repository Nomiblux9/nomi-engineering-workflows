# CS-TASTE-005 · 异步任务、取消与资源所有权

**找出资源最后一次被使用的时间。** 分别标出谁创建、谁借用、谁能取消、谁等待工作结束、谁最终释放。方法已经返回或等待者已超时，都不能单独证明底层工作已经停止。

## 返回 Task 时资源是否还活着

```csharp
// 有风险：CopyToAsync 可能在方法返回后继续读取 input。
Task CopyAsync(string path, Stream output, CancellationToken ct)
{
    using var input = File.OpenRead(path);
    return input.CopyToAsync(output, ct);
}
```

```csharp
// 当前方法拥有 input，调用方拥有 output。
async Task CopyAsync(string path, Stream output, CancellationToken ct)
{
    await using var input = File.OpenRead(path);
    await input.CopyToAsync(output, ct);
}
```

关键改动是让读取在释放前结束。若目标框架只支持同步释放，保留 using 并在作用域内 await。若只是透明转发任务且没有局部资源、异常处理或后置动作，直接返回 Task 可以更简单。还要核对改为 async 后同步参数错误的可观察时机。

## 三种取消语义

| 契约 | 建议 | 错误信号 |
|---|---|---|
| 工作随本次请求结束 | 将可用令牌传入支持取消的操作，等待其收尾 | 上层取消了，内部仍以默认令牌执行 |
| 单个等待者退出，共享工作继续 | 分离等待者令牌与工作所有者令牌。支持时用 WaitAsync 取消等待，所有者继续观察结果并负责释放 | 一个调用者离开使所有人失败，或退出者释放了共享工作仍在用的资源 |
| 取消后仍要回滚、关闭或交接 | 按清理契约选择独立期限和失败上报路径。说明故意不沿用原令牌的原因 | 已取消令牌让清理在开始前退出，或无界清理让关闭无法结束 |

不要用超时包装来掩盖失控的工作。若返回后仍有后台任务，要能指出具体所有者、异常观察路径和停止机制。对容器创建并管理的服务遵循注册生命周期；自行创建的作用域及资源由约定的所有者释放。不要仅凭构造函数收到 IDisposable 就自行释放。

## 如何验证

用可控流或任务暂停 I/O，先确认资源仍有效，再分别完成、抛错和取消。检查自有资源恰好释放一次，借用流仍可用。共享任务用两个等待者，一方退出后另一方仍能完成；两方都退出时验证所有者仍会处理故障。不要只测同步完成的内存路径。

若调用方使用 CR-ASYNC-001，漏传令牌沿用该 rule_id 并核对重载和有意隔离。CA2016 只能支持传播判断，不能证明资源释放时机。提前释放与漏传令牌有独立触发路径时分别记录。

参考 [using 与 await using](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/using)、[Task.WaitAsync](https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.task.waitasync)、[CA2016](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca2016)、[容器释放责任](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection-guidelines)。
