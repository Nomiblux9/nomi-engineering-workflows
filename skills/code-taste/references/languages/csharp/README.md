# C# Code Taste · 从调用点判断

先看本次变更的调用者、实际绑定的重载和运行时所有者。检查项目的目标框架、语言版本、可空设置、公开 API 及框架约束。以下是设计判断，代码片段省略宿主声明。Microsoft 文档用于核对语言语义，是否重构取决于实际调用证据。

| 看到的现象 | 优先追的一条路径 | 选读 |
|---|---|---|
| 传入 Lambda、多个同签名委托 | 注册 → 捕获对象 → 执行 → 完成信号 | [001 委托与 Lambda](delegates.md) |
| 仅一个实现，接口与类同步修改 | 消费者 → 使用的成员 → 实现与注册 | [002 接口](interfaces.md) |
| 订阅驱动后续工作 | 发布 → 监听 → 失败 → 解绑 | [003 事件](events.md) |
| 返回 Task、取消、超时或释放 | 获取 → 最后一次使用 → 停止 → 释放 | [005 异步与资源](async-resources.md) |
| Manager、Service、Helper 逐层转发 | 一个需求变化 → 必须一起改的层 → 各层维护的约束 | [006 分层](layers.md) |

编号沿用候选清单，004 留给后续 LINQ 专题。语言页按需独立阅读，模式页只在比较替代方案时打开。

## 同一段代码只报告一个主因

假设新增代码位于示例文件 Export.cs 第 42 行，队列接受 Action，调用返回就确认任务完成。

```csharp
queue.Enqueue(async () => await writer.FlushAsync(ct));
```

若实际重载是 Action，队列无法等待异步写入。先修复完成信号。若队列实际接收 Func<Task> 并等待返回的任务，这条推断就不成立。只有写入还使用了即将释放的对象时，才进一步追查所有权。下面是前一种场景的候选示例，行号和文件名仅供演示。

```json
{
  "findings": [{
    "file": "Export.cs",
    "line": 42,
    "severity": "high",
    "category": "bug",
    "title": "导出队列在异步写入完成前确认成功",
    "evidence": "Enqueue 的形参为 Action，消费者调用后立即确认。FlushAsync 首次挂起时控制权已返回，后续失败无法通过队列的同步异常处理上报。",
    "suggestion": "让消费者等待返回 Task 的工作项。人为暂停写入，验证队列不会提前确认，并在写入失败时保留错误。",
    "verification": {"method": "code-trace", "status": "unverified"},
    "taste_ids": ["CS-TASTE-001", "CS-TASTE-005"]
  }]
}
```

若项目已有对应缺陷规则，保留其 rule_id。调用方不支持 taste_ids 时省略该字段。只知道委托数量、接口实现数或调用层数时，不生成 Finding。未检查真实项目之前，不把示例当成实际缺陷。
