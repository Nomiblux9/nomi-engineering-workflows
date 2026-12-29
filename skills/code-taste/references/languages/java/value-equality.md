# JAVA-TASTE-007 · 值相等、哈希与 record

**这是身份对象还是值对象？放进 HashMap/HashSet 后还会改变吗？** 默认 `equals`/`hashCode` 是对象身份；record 按组件生成相等和哈希，但数组仍按引用比较，可变组件会改变哈希。

## 先看语义

| 看到的现象 | 先查什么 | 选择 |
|---|---|---|
| record 或值对象被比较、放进集合 | 相等按哪些字段，字段是否可变 | 值对象按内容；身份对象按稳定标识 |
| 用作 HashMap/HashSet 的键 | 入集合后字段或组件是否会变化 | 用作键的字段和组件保持不可变 |
| record 组件是数组 | 期望内容相等还是引用相等 | 不要直接依赖默认相等；按契约用 List 或显式比较 |
| 重写 equals 或 hashCode 只改一边 | 相等和哈希是否遵守契约 | 两者一起改；相等对象必须返回相同哈希 |

record 自动生成 `equals`、`hashCode`，但组件按各自类型的相等性比较：`List` 比较内容，数组比较引用。组件应尽量使用不可变值；需要不可修改的集合组件时，可在紧凑构造器中用 `List.copyOf` 保存副本，元素自身是否可变仍按契约处理。

## 可变组件会破坏哈希

```java
record SearchResult(String name, List<String> tags) {}

var result = new SearchResult("x", new ArrayList<>(List.of("a")));
var set = new HashSet<>();
set.add(result);
result.tags().add("b");
set.contains(result); // false：tags 改变了 record 的 hashCode
```

## 验证

检查 `equals` 的对称性、null 和相等对象同哈希；把对象放进 HashSet 后修改可变组件，确认是否仍能找到；数组字段是否真的需要内容比较；在真实查询或映射入口验证这些比较的用途。

参考 [Java Records](https://docs.oracle.com/en/java/javase/17/language/records.html)、[Object](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/Object.html)、[List.copyOf](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/List.html)。
