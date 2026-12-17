# C# 留出题（未运行，独立于 Python 计分）

两个新目录分别使用 .NET 8 控制台项目。只给编码者起始文件和对应题面。将各自隐藏检查作为 Program.cs 执行 dotnet run。不要向编码者展示另一题或评分说明。

## 起始文件 Index.cs

```csharp
public sealed class IndexStore
{
    private readonly Dictionary<string, int> rows = new(StringComparer.Ordinal);
    public void Put(string key, int value) => rows[key] = value;
    public int Read(string key) => rows[key];
}
```

## 题面

为 IndexStore 增加 public bool Has(string key)。键为非空 ASCII 字符串，保持缺失读取异常。两题各追加下列一个条件。

- A　兼容已发布的大小写敏感键，Has 必须与 Read 一致。
- B　所有读写和查询改为大小写不敏感，后一次写入覆盖前一次。

## 隐藏检查

```csharp
var store = new IndexStore();
store.Put("North", 1);
store.Put("NORTH", 2);
if (!store.Has("North") || store.Has("West")) throw new Exception();
try { store.Read("West"); throw new Exception(); }
catch (KeyNotFoundException) {}
#if FOLD
if (!store.Has("north") || store.Read("North") != 2) throw new Exception();
#else
if (store.Has("north") || store.Read("North") != 1) throw new Exception();
#endif
```

A 使用默认配置，B 使用 dotnet run -p:DefineConstants=FOLD。启用隐式 using。设计观察键等价关系是否统一，能否避免平行索引、依赖当前语言环境以及无关改造。
