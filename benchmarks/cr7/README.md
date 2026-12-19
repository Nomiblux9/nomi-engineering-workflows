# Phase 7 · 渐进式加载成本回放

复用 [Phase 6.1](../cr61/README.md) 两轮精简组原始候选，固定文件、快照、输出内容和分组，调用当前 Runner 的选页、候选归一化、去重与提示构造逻辑。两轮共 12 次首轮审查，J2 两次为空，实际构造 10 份复核提示。数据只统计注入的 Taste 文本，含适用 ID 和自动模式的选读指引。

| 模式 | 语义审查 token | 复核 token | 合计 |
|---|---:|---:|---:|
| lite | 5,878 | 5,128 | 11,006 |
| auto | 6,382 | 11,691 | 18,073 |
| full | 31,036 | 28,072 | 59,108 |

自动模式比完整模式少 69.4% 的 Taste 文本。10 次复核中 7 次展开了正文。两轮 J1 均展开 Java Builder 与建造者模式，两个 C# 生命周期案例 C1、C3 均展开异步资源页。没有候选的 J2 不触发复核。见[逐题结果](costs.json)。

使用项目依赖、tiktoken 0.14.0 和 [Phase 6.1 所需的两个 Git 仓库](../cr61/README.md)，在仓库根目录执行以下命令核对归档。两个位置参数均为本地路径。

```bash
PYTHONPATH=src python3 benchmarks/cr7/replay.py /path/to/commons-io /path/to/MoreLINQ
```

使用 o200k_base 分词，未计通用提示、源码、diff、候选、schema、系统消息、推理及工具开销。历史输出不含新的主动选读字段 `design_question`。本次没有重新调用模型，不能据此推出整个 CR 的费用降幅或误报改善幅度。
