# JAVA-TASTE-001 · Interface + Impl 机械配对

**去掉接口后，哪个调用方会被迫了解实现细节？** 沿一个消费者找到它实际调用的成员，再查构造入口、模块依赖、服务发现、代理、装饰器和测试替身。实现数量只能帮助定位，不能单独决定去留。

## 一个实现，两种结论

- **可简化**　内部 `SlugService` 和 `SlugServiceImpl` 同时声明相同的纯文本转换。每次新增选项都同步改两份签名，调用方既不隔离依赖也不替换行为。优先直接调用 `SlugFormatter.format(text)`。需要配置时注入具体对象，不必改成全局静态工具类。
- **应保留**　订单模块只需要判断库存。仓储客户端还提供批量导入和驱动专属类型。即使生产上只有一个实现，业务模块也可以拥有自己的小接口，让基础设施实现它。实现名说明差异，例如 `JdbcStockLookup`。

```java
interface StockLookup {
    int available(String sku);
}
```

接口需要约定未找到与后端不可用的区别。若仍返回 JDBC 的 ResultSet，抽出接口也没有隐藏协议。若仅在局部替换一个纯函数，比较[函数式接口](functions.md)。

## 简化前的反证

JDK 动态代理通过接口分派。消费者改为依赖实现类，原来的代理对象可能无法注入。也要检查已发布 API、模块导出、ServiceLoader 配置与外部实现。不能仅凭仓内搜索只有一个 Impl 就删除接口。真正的成本可能是接口过宽，应先缩小消费者依赖。

**验证**　用项目真实装配入口获取服务，核对调用仍经过所需代理、事务或缓存。用已有替身验证缺货和不可用两条路径。改动依据应落到具体的签名扩散、依赖反转失效或装配失败，不能只为了改类名而删除接口。

参考 [JDK 17 Proxy](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/reflect/Proxy.html) · [适配器](../../patterns/adapter.md) · [抽象 TASTE-02](../../principles/02-abstraction.md)
