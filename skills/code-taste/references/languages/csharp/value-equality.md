# CS-TASTE-007 · 值与相等性

**两个实例在什么意义上相等？相等之后，它们会被拿来做什么？** 先区分对象身份和值，再看字段是否可变、是否作为哈希键或跨边界传输。

## 先看语义

| 看到的现象 | 先查什么 | 选择 |
|---|---|---|
| record、DTO 或值对象被比较 | 相等是按字段还是按引用，集合字段是否共享 | 明确相等范围；可变引用字段按契约复制或自定义相等 |
| 类型要放进 Dictionary/HashSet | 哪些字段参与 Equals/GetHashCode，入集合后是否会变 | 用作键的字段保持不可变；身份和值不要混用 |
| 类型里包含 List、数组或集合 | 比较内容还是比较引用 | 按契约使用 SequenceEqual 或自定义相等，不默认内容相等 |
| 只重写 Equals 或只重写 GetHashCode | 相等与哈希是否遵守契约 | 两者一起改，并用真实键验证 |

record 提供按字段的相等和 `with` 复制，但 `with` 是浅复制；List、数组等引用字段不会自动变成内容快照。相等和哈希仍取决于字段各自类型的相等性。

## record 里的 List 仍然共享

```csharp
public record Export(string Id, List<string> Tags);

var a = new Export("1", new List<string> { "a" });
var b = new Export("1", new List<string> { "a" });
var copy = a with { };
copy.Tags.Add("b");

// a == b 为 false：Tags 按引用比较。
// a.Tags 也被修改：with 只复制了列表引用。
```

如果 Tags 的内容相等或不可变属于契约，使用不可变集合、防御性复制或显式 Equals/GetHashCode。否则在 API 边界说明它是可变共享引用，不要把 record 当成完整的值对象。

## 验证

检查相等对象是否返回相同哈希；把对象放进 HashSet 或作为 Dictionary 键后修改字段，确认查找仍符合契约；复制后修改集合，观察原对象是否受影响；在真实查询或序列化入口验证这些比较的用途。

参考 [record](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/record)、[EqualityComparer 文档](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.equalitycomparer-1)、[Object.GetHashCode](https://learn.microsoft.com/en-us/dotnet/api/system.object.gethashcode)。
