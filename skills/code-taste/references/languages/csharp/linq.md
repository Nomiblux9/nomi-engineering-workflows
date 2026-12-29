# CS-TASTE-004 · LINQ 与延迟执行

**这段查询是在描述结果，还是在枚举时才执行动作？** 先确认源是内存集合、迭代器、数据库查询还是其他提供程序，再判断查询何时执行、会被枚举几次，以及动作和异常由谁观察。

## 先看执行方式

| 看到的现象 | 先查什么 | 选择 |
|---|---|---|
| 构造查询后没有立刻得到结果 | 结果何时需要、源能否重复枚举 | 只需当前遍历时保留延迟；需要稳定快照时物化一次 |
| 同一查询被 Count、Any、ToList、foreach 重复使用 | 源是否昂贵、是否只可枚举一次 | 一次物化或在一次遍历中完成，不重复执行 |
| Select、Where 中调用保存、发送、日志等动作 | 动作是否必须执行、顺序和失败是否重要 | 用显式循环或明确方法承载必需副作用 |
| IEnumerable 与 IQueryable 之间转换 | 表达式能否被提供程序翻译、是否发生客户端求值 | 保持提供程序能翻译的表达式，在明确边界再切换 |

`First`、`Single`、`FirstOrDefault` 是不同契约：有多个元素是否算错误，没有元素是否可接受。不要为了少抛异常把 `Single` 改成 `FirstOrDefault`。

## 同一查询被枚举两次

```csharp
var query = ReadRows().Where(IsActive);
var count = query.Count();
foreach (var row in query)
    Write(row);
```

若 `ReadRows` 每次枚举都会重新读取外部源，`Count` 和后面的循环会执行两次查询，甚至看到不同结果。需要同一快照时先 `ToList()`，只需要一次处理时让一个循环同时计数；不要无意中把查询当数组使用。

延迟查询在变量取值时执行，捕获的是变量而不是构造查询时的值；需要注册时快照就复制变量，需要读取最新值就保持延迟。

## 验证

用会记录枚举次数的源检查执行次数、顺序和重复读取；把副作用放到可观察的记录中，确认查询元素没有被跳过或重复执行。IQueryable 还要检查生成的查询和是否发生了未预期的客户端求值。

参考 [LINQ](https://learn.microsoft.com/en-us/dotnet/csharp/linq/)、[标准查询运算符按执行方式分类](https://learn.microsoft.com/en-us/dotnet/standard/linq/classification-standard-query-operators-by-manner-of-execution)。
