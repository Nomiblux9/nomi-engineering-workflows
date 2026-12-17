# Java Code Taste · 从实际调用判断

先确认项目的 JDK、编译目标、框架装配、序列化配置和外部消费者。示例采用 Java 17。旧项目用等价的普通类或循环，不为使用示例升级工具链。下列采用与退出条件是 Nomi 的设计判断，语言契约见各页 JDK 文档。

| 变更信号 | 先找一项能改变判断的证据 | 选读 |
|---|---|---|
| 新增 XxxService 与 XxxServiceImpl | 改为具体类后，代理、外部实现或模块依赖是否失效？ | [001 接口](interfaces.md) |
| 把循环改成 Stream | 结果正确时，必要动作是否仍可能被跳过？ | [002 Stream](streams.md) |
| 新增 DTO 与映射 | 哪个字段的语义、可见范围或版本发生变化？ | [003 DTO](dto.md) |
| 为值对象加 Builder | 输入什么时候齐备，谁保证最终产物合法？ | [004 Builder](builder.md) |
| 将业务步骤改成一组 Lambda | 哪个行为确实可换，谁观察错误和完成信号？ | [006 函数式接口](functions.md) |

005 留给 Optional 专题。多个信号同时出现时，优先追查造成实际代价的那一个。例如错误在转换时引入，即使转换写在 Stream 内也先看 DTO。避免为同一根因生成多条建议。

## 只读 CR 示例

下面是虚构的 ExportJob.java 变更，约定 send 是同步操作，正常返回表示成功。第 42 行改为 `return rows.stream().peek(sender::send).count();`，rows 是 ArrayList，调用者用返回值确认发送数量。

```json
{
  "findings": [{
    "file": "ExportJob.java",
    "line": 42,
    "severity": "high",
    "category": "bug",
    "title": "发送步骤可能被省略，返回值仍显示全部发送",
    "evidence": "输入列表长度已知，peek 不改变元素数量。count 可以直接使用长度，调用方仍会把长度当成成功数。用三个元素和记录调用次数的 sender 对照返回值即可验证。",
    "suggestion": "按顺序调用 send，成功后再累加。测试重复项、空列表和第二项失败时的实际发送记录。",
    "verification": {"method": "code-trace", "status": "unverified"},
    "taste_ids": ["JAVA-TASTE-002"]
  }]
}
```

若 peek 只用于允许缺失的调试观察，且返回值只表示输入数量，不报告上述缺陷。真实 CR 沿用项目的 rule_id、位置、严重性与格式，不能把示例当作真实代码证据。

## 可执行示例

[JavaTasteExamples.java](../../../evals/java/JavaTasteExamples.java) 用标准库覆盖上述五类决策。从仓库根目录运行以下命令，编译产物写到临时目录。

```sh
out=$(mktemp -d)
javac --release 17 -Xlint:all -Werror -d "$out" skills/code-taste/evals/java/JavaTasteExamples.java &&
java -cp "$out" JavaTasteExamples
```

检查代理对象的可用类型、Stream 的观察次数与实际遍历、DTO 公开字段、Builder 快照隔离、写入异常与异步完成信号。观察次数允许随 JDK 实现变化。示例不覆盖真实项目的 DI、数据库或 JSON 序列化，也不用于盲测。
