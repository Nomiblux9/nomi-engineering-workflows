# CS-TASTE-002 · 接口是否隔离真实依赖

**从消费者需要的能力出发。** 找实际调用方、组合入口、替身、外部实现及公共兼容承诺。区分“需要隐藏实现细节”和“需要让不同类型履行同一契约”。

## 同一实现，两个结论

- 内部纯计算类 MoneyFormatter 只提供 Format，IMoneyFormatter 逐字镜像它。每新增格式参数都要同步改接口、类和注册，消费者没有隔离要求。新代码直接调用具名方法或注入具体类。已有代码在本次变更确实触及这些成本且能协调迁移时才合并。
- 生产环境只有一个远端目录客户端。业务层只需要查询用户，不能依赖供应商 SDK，离线测试也必须替代远端。保留由消费者定义的窄契约，即使生产实现只有一个。

```csharp
public interface IUserLookup
{
    Task<User?> FindAsync(UserId id, CancellationToken ct);
}
```

只有调用方约定 null 代表未找到时才使用该返回值。保留网络失败与不存在的区别。若接口仍暴露供应商响应、分页游标和异常约定，先修正[适配边界](../../patterns/adapter.md)，新增一层同签名接口不会自动隔离这些细节。

## 动手前的反证

- 只有一个独立、局部算法需要传入时，可用[委托](delegates.md)。多个操作共享状态或释放约束时，不要将一个对象拆成一组 Func。
- 检查装饰器、动态代理、依赖扫描、配置、插件、外部包与架构测试。仓内引用少无法证明公共接口没有消费者。构造函数注入本身也不要求每个服务都有自定义接口。
- 测试替身若只验证内部调用顺序，先看能否直接验证结果。若它隔离时钟、昂贵 I/O 或不可控失败，已有明确价值。

**验证**　走真实注册入口解析服务，执行一条成功和一条失败路径。若要简化，确认原有生命周期、装饰顺序、替身和项目依赖方向不变。CR 应指出新增接口使哪个具体变化扩散，或哪项外部细节穿透了边界。

参考 [C# 接口契约](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/types/interfaces)、[.NET 依赖注入指南](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection-guidelines)。
