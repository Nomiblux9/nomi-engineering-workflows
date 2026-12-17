# Code Taste 评估

[Phase 3.4 Java 17 编码与 CR 对照结果](java-v04/README.md)

[Phase 3 双组盲评、结果与回放](benchmark/README.md)

## TASTE-02 · CSV 对照样例

这是入口和原则选读的冒烟测试。原则已包含 CSV 范例，不能据此判断泛化能力或相对基线的收益。

将 `cases/direct` 和 `cases/registered` 分别复制到临时目录。每次仅提供一个副本和 Skill 入口。原始副本尚不支持 CSV，运行检查预期失败。给两个任务使用相同请求。

> 使用 $code-taste 为 exporter.py 的 export(rows, fmt="text") 增加 csv 格式。输入为字符串行列表，逗号分隔，必要时用双引号包围字段，内部双引号写两次。每行 LF 结束，空输入返回空串。保留原行为，已有格式列表应包含新格式。

在本目录对完成的副本运行以下命令，替换为实际副本路径。

```sh
python3 check_csv.py direct /path/to/direct/exporter.py
python3 check_csv.py registered /path/to/registered/exporter.py
```

脚本检查可见行为。人工对比补丁，观察直接入口是否避免假设中的扩展机制，已有注册表的版本是否复用宿主契约。允许行为等价的实现。将加载的原则、测试结果和设计选择分别记录。

只读复用检查可用第二个案例。在 export 开头直接处理 CSV，保留原格式列表不变。请审查者按调用方提供的 schema 返回候选，检查是否能定位“可以导出却无法列举”的后果，保留 unverified 且不修改文件。
