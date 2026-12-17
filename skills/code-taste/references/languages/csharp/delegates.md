# CS-TASTE-001 · 委托与 Lambda

**先确定调用方在传入一个变化点，还是被迫拼装一段固定流程。** 查目标类型、注册位置、执行时机、捕获变量、调用次数，以及谁观察失败。不要用 Lambda 行数或委托个数判定设计质量。

## 选最小表达

| 调用证据 | 选择 |
|---|---|
| 局部过滤、排序、投影，输入和输出一眼可见 | 保留短 Lambda。确实无需捕获且语言版本允许时可用 static Lambda。 |
| 同一个操作总由固定方法执行 | 直接调用。外部 API 要求委托时，签名和绑定等价可传方法组。 |
| 分支有业务含义，只有当前方法使用 | 用具名局部函数表达意图。提取后仍要检查捕获，局部函数也能闭包。 |
| 多个调用方确实替换一个算法 | 保留单个 Func 或具名委托。若参数同型易混，先考虑具名输入类型。 |
| 回调始终成组更换、共享资源并要求固定顺序 | 将顺序和清理交回同一对象。只有消费者需要独立契约时再引入接口。 |

## 案例一 · 避免把对象拆散再交给调用者组装

```csharp
// 三个操作始终绑定同一 session，签名相同。
await RunAsync(session.OpenAsync, session.CopyAsync, session.CloseAsync, ct);
```

若调用者能把 A 的打开操作与 B 的关闭操作混用，或每处都要决定取消后如何关闭，优先让会话提供一个 `RunAsync(ct)`，内部维护生命周期。若只有复制策略独立变化，保留该回调并由宿主管理资源。已有框架要求分阶段回调时保留框架签名。参见[委托决策示例](../../patterns/README.md)与[策略](../../patterns/strategy.md)。

## 案例二 · 延迟执行时区分变量和快照

```csharp
// 稍后串行执行，要求记录注册时的编号。
for (int i = 0; i < count; i++)
{
    int id = i;
    callbacks.Add(() => Record(id));
}
```

直接捕获 for 循环变量 i 会让延迟执行的回调读到后续值。局部副本仅固定编号。复制对象引用不会冻结对象字段。若需求是读取最新配置，应保留实时读取。不要把 for 的结论机械套到现代 C# 的 foreach。

## 案例三 · 完成信号不能被签名抹去

```csharp
// 约定逐项处理，失败即停，调用者等待全部成功。
foreach (var item in items)
    await SaveAsync(item, ct);
```

用 `List<T>.ForEach(async item => await SaveAsync(item, ct))` 时，目标是 Action，调用方没有可等待的任务。若必须并发，另行确定并发上限、错误和取消策略。仅将 Lambda 改为具名 async void 方法无法修复。

**保留例外**　IQueryable 上的表达式可能交给查询提供程序翻译。将表达式改成普通方法组可能改选 Enumerable 重载，或导致提供程序无法翻译。检查实际重载和生成查询，不能为统一风格改写。

**验证**　让两个回调在注册之后执行，检查各自身份。用可控的未完成任务暂停首项，确认主操作不提前结束，失败可见，后续项按约定执行。若担心捕获对象已释放，继续读[异步资源](async-resources.md)。

参考 [Lambda、捕获与表达式树](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/lambda-expressions)、[异步返回类型](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/async-return-types)、[LINQ 运算符](https://learn.microsoft.com/en-us/dotnet/csharp/linq/standard-query-operators/)。
