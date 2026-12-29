# JAVA-TASTE-003 · DTO 转换与契约边界

**每次映射改变了哪项约定？** 选本次变更的一个字段，追踪从输入到输出的名称、单位、缺失含义、可见范围、版本与所有者。判断哪些差异必须由独立类型维护。

## 对照一条订单查询

假设调用链是 OrderRow → OrderData → OrderInfo → OrderResponse。新增 currency 后，Data 和 Info 位于同一模块、生命周期一致、逐字段复制，第二次映射遗漏 currency 导致响应丢值。把内部重复搬运合并为一次投影，保留有明确边界职责的响应。

```java
record OrderResponse(String id, long cents, String currency) {
    static OrderResponse from(OrderRow row) {
        return new OrderResponse(row.id(), row.cents(), row.currency());
    }
}
```

这个片段只适用于映射处有权同时依赖两种类型的场景。若 API 层不能依赖持久层，改由适配器产出应用层读模型。不要为了省一次转换引入跨层反向依赖。

## 哪些看似重复的映射应保留

- 外部响应只允许公开部分字段，实体还含内部备注或延迟加载关联。保留显式白名单，避免直接序列化持久化实体。
- 两个协议今天字段相同，但独立发布，或旧版本仍需旧枚举与单位。让兼容逻辑集中在协议边界。
- 部分更新区分“未提供”和“显式清空”。若中间构造把二者都写成 null，删除冗余转换或保留能表达差异的输入类型。
- record 提供浅层不可变性。若交付后列表不应随源对象改变，按契约复制，并检查元素本身是否可变。映射生成器只能减轻写法，无法决定边界。

**验证**　用非默认币种、零金额、缺失值及内部字段构造样本。检查实际输出字段和单位，若有序列化框架再检查线上格式。需要定位在哪一步丢字段或泄漏内部信息；只有类型名相似不足以构成问题。

参考 [JDK 17 Record](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/Record.html) · [适配器](../../patterns/adapter.md) · [边界 TASTE-04](../../principles/04-boundary.md)
