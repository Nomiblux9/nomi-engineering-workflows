# JAVA-TASTE-002 · Stream 与显式控制流

**调用者需要最终的值，还是依赖每一步一定执行？** 先找到终止操作，确认顺序、短路、失败后是否继续、数据源是否要关闭，以及结果是否允许修改。

## 保留纯转换

```java
List<String> names = users.stream()
    .filter(User::active)
    .map(User::name)
    .toList();
```

若调用者要按输入顺序读取活跃用户名，保留这段表达。查找首个匹配项也可直接用 findFirst。Java 17 的 Stream.toList() 返回不可修改的列表。若调用者要追加，明确收集到可变集合，例如 `collect(Collectors.toCollection(ArrayList::new))`。不能仅因链长就改写。

## 必须完成的动作应有明确执行点

```java
// 有风险：已知大小的列表可能直接返回长度。
long sent = rows.stream().peek(sender::send).count();
```

若需求是按序发送，首个失败立即抛出，后续项不能启动，显式表达该约定。

```java
long sent = 0;
for (var row : rows) {
    sender.send(row);
    sent++;
}
```

只有 send 返回就代表成功时，这个计数才成立。异步提交还要观察完成结果。简单的逐项同步动作也可用合适的终止操作。不要把必需的持久化、审计或校验放进可能被省略的 peek 或 map。

## 切换实现时检查

- 并行执行需证明各项彼此独立、共享写入安全、顺序符合契约，并有代表性测量。避免在 parallelStream 中向共享 ArrayList 添加结果。
- 短路操作可能只访问部分元素。若要求逐条校验，核对未访问的尾部数据。若只要求存在性，保留 anyMatch。
- 从 Files.lines 等资源获得的流，由所有者用 try-with-resources 关闭。若返回流给调用者，明确转移关闭责任。

**验证**　使用空列表、重复项、第二项失败及有序输入。核对真实发送记录、顺序和失败后的停止位置，不能只断言 count。即使某个 JDK 恰好执行了 peek，也不能把它当成交付保证。

参考 [JDK 17 Stream](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/stream/Stream.html) · [副作用与并行执行](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/stream/package-summary.html) · [行为 TASTE-05](../../principles/05-behavior.md)
