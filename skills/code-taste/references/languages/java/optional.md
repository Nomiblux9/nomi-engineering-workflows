# JAVA-TASTE-005 · Optional 与缺失值

**这里是“没找到”、空集合，还是“调用失败”？** `Optional` 适合把“可能没有结果”写进返回契约，不适合替代所有 null、字段或参数约定。

## 先看用法

| 看到的现象 | 先查什么 | 选择 |
|---|---|---|
| 方法可能找不到结果 | 调用方是否需要区分缺失、空结果和失败 | 用 Optional 返回；失败走异常或独立结果 |
| Optional 作为字段、参数或集合元素 | 谁保证外层对象存在，序列化/框架是否支持 | 字段用明确的可空契约、重载或必填值；集合用空集合表示空 |
| 用 isPresent/get 层层判断 | 调用方真正要做什么 | 用 map/filter/orElseGet/orElseThrow 或显式分支，不用 get 猜存在 |
| 用 orElse(null) 把缺失又变回 null | 调用方能否安全处理 null | 在边界明确处理缺失，不把 Optional 当装饰器 |

Optional 本身不应为 null。缺失、可预期的空集合、参数非法和调用失败是不同的事实，不要用同一个 `empty()` 或 `null` 混在一起。

## 返回 Optional，不要在下一层重新制造歧义

```java
Optional<Customer> findById(UserId id);

var name = repository.findById(id)
    .map(Customer::displayName)
    .orElseThrow(() -> new CustomerNotFound(id));
```

若领域结果还需要区分“查询失败”和“客户不存在”，为失败保留异常或其他结果类型，不要都压成 empty。若对象已经存在、只是某个属性可选，让字段自己的契约表达可空性，不要把 Optional 泄漏到 DTO 或序列化边界。

## 验证

分别检查缺失、存在但属性为空、查询失败三条路径；检查 map/orElseGet 中的动作是否只在预期分支执行；orElseThrow 是否保留失败原因；Optional 本身是否可能被返回 null。

参考 [Optional](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Optional.html)、[OptionalInt](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/OptionalInt.html)。
