# JAVA-TASTE-004 · Builder 与合法构造

**调用方何时掌握全部输入？** 先明确必填项、默认值与跨字段约束。分别判断是否需要分步收集、是否需要具名参数效果，以及最终由谁保证产物合法。

## 一次可构造

分页范围已知且没有可选项时，若 Builder 只是复制两个 setter，调用方还可能漏掉必填参数，用值类型集中校验更直接。

```java
record Page(int offset, int limit) {
    Page {
        if (offset < 0 || limit <= 0) throw new IllegalArgumentException();
    }
}
```

若多个同类型参数互换也能通过校验，考虑表达业务含义的工厂方法、独立值类型，或保留可读的具名构建步骤。不要将清晰的调用改成一串位置难辨的数字和布尔值。

## 值得分步构造

报表向导先选列，再按权限加入过滤条件，最后添加排序。中间状态可以暂缺字段，不能作为成品执行。保留 Builder 收集步骤，build 时生成独立快照。若构造器也对外开放，确保绕过 Builder 仍会进行必要校验。

- 必填与显式零值有区别时，用构造参数或明确的缺失状态表达。检查原 Builder 的默认值、空值处理和重复调用语义。
- 复用 Builder 时，第二次加入字段不能改写第一次的结果。List.copyOf 拒绝 null 元素，且只复制容器语义。不要无意改变原来的元素契约。
- 删除公共 Builder 前查生成代码、反序列化配置及外部调用。可先保留兼容入口，将校验集中到最终类型。

**验证**　分别检查缺必填项、显式默认值、非法组合、两种构造路径及连续构造两次。判断要落到具体的非法产物、默认值漂移或共享引用路径，不能只看构造器代码是否相似。

参考 [JDK 17 记录类](https://docs.oracle.com/en/java/javase/17/language/records.html) · [List.copyOf](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/List.html) · [建造者](../../patterns/builder.md)
