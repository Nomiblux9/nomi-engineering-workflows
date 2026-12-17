# JAVA-TASTE-006 · 函数式接口与回调拼装

**调用者到底能替换哪一项行为？** 追到 Lambda 目标类型、捕获对象、调用次数、发生异常的位置和完成信号。函数参数应使真正的变化点更清楚。

| 证据 | 选择 |
|---|---|
| 固定算法、固定接收者 | 直接调用具名方法，避免传入随后立即执行的 Supplier |
| 简单筛选、投影、独立计算 | 保留 Predicate、Function、ToLongFunction 或方法引用 |
| 同一个动作有领域单位、受检异常或必须说明的语义 | 考虑具名函数式接口，仍可用方法引用 |
| 多个回调共享连接或顺序，必须配套使用 | 将生命周期还给对象或一个具名方法，只暴露独立变化点 |

## 例子 · 写入步骤与失败传播

假设调用者总是传入同一目标的 open、write、close。三个回调可被误配，且每个调用者都要决定失败后如何关闭。若目标由当前方法创建且实现 AutoCloseable，让所有者用 try-with-resources 管理它。若目标由调用方借出，不能擅自关闭。

若只有逐行写入策略可替换，且调用者必须处理 IOException，可以保留一个具名契约。

```java
@FunctionalInterface
interface RowWriter {
    void write(String row) throws IOException;
}
```

Consumer.accept 不声明 IOException。不要仅为适配 Consumer 就吞掉异常或悄悄改变调用方依赖的异常类型。若已有具名方法且无需替换，直接调用即可。若多个阶段确实允许独立组合，保留组合能力并明确每一步失败后由谁清理。

## 防止隐藏调用契约

- Consumer 接收的 Lambda 可以丢弃方法返回值。若写入返回 CompletionStage 且后续必须等待，保留并组合完成信号。仅提交工作不能代表写入成功。
- 捕获的引用即使有效 final，引用对象仍可变。回调延迟执行时检查它应读取注册时快照还是最新值，以及资源届时是否仍开放。
- 标准接口能清晰表达局部行为时，不用为每个 Lambda 新建业务接口。单个方法也可能是稳定的模块边界，参见[接口判断](interfaces.md)。

**验证**　令第二项写入失败，检查第三项是否按契约停止、原异常是否可见、资源是否只由所有者释放。对异步工作，先返回未完成的结果，再模拟失败，确保外层没有提前确认成功。

参考 [JDK 17 函数式接口](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/function/package-summary.html) · [策略](../../patterns/strategy.md) · [行为 TASTE-05](../../principles/05-behavior.md)
