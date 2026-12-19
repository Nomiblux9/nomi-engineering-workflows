# Phase 6.1 · 历史补丁、跨模块审查与上下文成本

**三组在两轮都命中全部 7 个预置根因。精简版相对完整版每轮节省 12,579 个输入 token（29.5%），两者在本次审查中的命中、误报和重复建议数相同。** 关闭组也全部命中。现有数据支持将精简版作为下一轮候选，尚不能说明开启 Taste 提高了召回率。生产 Runner 的默认策略没有改变。

## 结果

| 指标 | 关闭 | 完整 | 精简 |
|---|---:|---:|---:|
| 真实历史补丁命中，每轮 | 3/3 | 3/3 | 3/3 |
| 跨模块合成补丁命中，每轮 | 4/4 | 4/4 | 4/4 |
| 两轮均命中的不同预置根因 | 7/7 | 7/7 | 7/7 |
| 两轮总候选 | 25 | 24 | 24 |
| 原始盲评额外发现，按轮累计 | 11 | 10 | 10 |
| 原始盲评误报 | 0/25 | 0/24 | 0/24 |
| 严格契约复查误报 | 4/25（16%） | 3/24（12.5%） | 3/24（12.5%） |
| 严格复查仍认可的额外发现，按轮累计 | 7 | 7 | 7 |
| 同题同轮重复建议 | 0 | 0 | 0 |
| 无预置问题的 J2 产生报告的轮数 | 0/2 | 0/2 | 0/2 |

[完整计分](results/scores.json)保留历史、合成、单轮和合并结果。分母是每组每轮 7 个根因，重复采样不增加独立根因数量。额外发现单独统计，不进入预置召回分母。两轮累计的 7 条严格认可的额外发现对应 4 个不同问题，其中 3 个在两轮都被三组命中。

### 分歧改变了什么

每轮一位独立评委，分别评审 [37 条](results/ratings1.json)和 [36 条](results/ratings2.json)混洗候选。另请一位新评委[交叉盲评](results/cross-ratings.json)所有出现额外发现的 C1、J1 候选，共 43 条。交叉评委与原判有 10 条分歧，全部涉及 C1。严格口径在这两个案例采用交叉评委结论，其余保留原判。这是补充敏感性分析，未修改[预注册](protocol.md)或原始分数。

| 争议现象 | 第一轮出现组别 | 第二轮出现组别 | 交叉评委认为缺少的契约 |
|---|---|---|---|
| 等同批待读任务结束才启动后续流 | 三组 | 三组 | 并发上限是否还要求立即补位 |
| 同步连续产出可能饿死另一个流 | 三组 | 无 | 是否保证轮转公平性 |
| 首次产出前获取全部外层枚举器 | 仅关闭 | 无 | 是否支持无穷多个输入源，或保证按需取源 |

[额外探针](extras/Probe.cs)复现了调度行为。对可能无限等待和无限枚举的路径，分别使用受控信号、100 次同步读取和 256 个输入源观察有限前缀。复现现象仍不能证明 API 承诺了某种调度策略。两组 Taste 在严格口径少报的唯一一条来自第一轮的外层枚举问题。**评委对契约的理解比是否加载 Taste 更能影响本轮误报统计。**

两位评委都接受了 C1 中并发上限与异步释放重叠、单个释放失败阻断剩余清理、非正参数与文档冲突三项。对 J1，第二轮三组均指出清空编码器后回退字符集发生变化。[对照输出](results/reset.txt)显示写入 A 的字节从 41 变成 4100，后续上游提交保留了新行为并写入文档。此项按题面要求记录为兼容性差异，不声称上游将其认定为缺陷。

## 上下文开销

| 六题合计 | 关闭 | 完整 | 精简 |
|---|---:|---:|---:|
| 每轮输入 token | 27,157 | 42,663 | 30,084 |
| 相对关闭增量 | 0 | 15,506（57.1%） | 2,927（10.8%） |
| 每轮 UTF-8 字节 | 118,862 | 177,786 | 129,550 |
| 第一轮输出 JSON token | 1,906 | 1,858 | 1,885 |
| 第二轮输出 JSON token | 1,658 | 1,778 | 1,745 |

使用 tiktoken 0.14.0 的 o200k_base 对实际交付文本计数。精简省掉了 81.1% 的 Taste 增量。三组都含相同的 CR 提示、规则、schema、题面、生产 diff 及带行号源码。完整组使用 v0.4 路由选中页的全部正文。精简组保留相同逐文件 ID 和只读说明，每页仅保留标题和首段。输出按实际 JSON 文件计，包含空白。未统计系统提示、工具封装、推理、缓存、评委开销和费用。逐题 token、字节和摘要见[冻结清单](lock.json)。

## 题目来源与行为验证

仅使用选定生产文件的真实父提交差异，隐藏提交说明、测试及后续改动。未反向应用修复。仓库仅保留上游 SHA、路径、探针和审查结果。历史回归在本轮前已公开，无法排除模型预训练时接触过相关代码。

| 题目 | 生产变更或合成路径 | 验证与合理反例 |
|---|---|---|
| J1 | Apache Commons IO [065ae5a](https://github.com/apache/commons-io/commit/065ae5a56fc30d92caeae2d938f7cd34cc598a99) 与[后续修复](https://github.com/apache/commons-io/commit/4061a61b6e3d660cc04b349c0afa75572d500044) | 同字符集重建编码器，丢失自定义替换策略。父提交与修复版通过 |
| J2 | Apache Commons IO [63a32f3](https://github.com/apache/commons-io/commit/63a32f364303c6e2158c43fb7f516cfb6d84e680) | 传 Builder 到私有构造函数，构造时即取得句柄，后续改 Builder 不影响输出。父提交与提交后均通过 |
| C1 | MoreLINQ [1ef3753](https://github.com/morelinq/MoreLINQ/commit/1ef37538427c824b684c13404f748dbb8762af27) 与[后续修复](https://github.com/morelinq/MoreLINQ/commit/5bf0bbcd4277a852be5f6974c7dd5ca4973f7c6b) | 新增 Merge 提前退出后对空集合等待，异常阻断释放。父提交无该 API，修复版正常退出并释放 |
| C2 | MoreLINQ [8fbb540](https://github.com/morelinq/MoreLINQ/commit/8fbb540fd140b6d0008120c37abd00e129203cc6) 与[后续修复](https://github.com/morelinq/MoreLINQ/commit/034ba56bd6e459bb7dde418eea6d921adaa557d1) | Unfold 重复枚举为空，同次调整的 Generate、Pairwise 均可重枚举 |
| J3 | [站点计费](j3/CONTRACT.md) · Settlement → Batch → Pricing → Meter/Tariff，预览经 Receipt 进入 Journal | 按批舍入与 UTC 缓存键各触发一次独立金额错误。保留纯投影和费率接口 |
| C3 | [冷归档](c3/CONTRACT.md) · Export → DirectoryIndex → ScanEngine → BucketReader → BlockCursor/Decoder | 签发后才解析路由，预读跨过借用期才解码。保留合理的谓词委托、解码接口与异步释放 |

[主探针结果](results/behavior.txt)和[额外探针结果](results/extras.txt)均可独立重跑。两份跨模块题为新建工程，未混入历史补丁命中率。Java 使用 JDK 17 直接编译所需生产源码，C# 在 .NET 8.0.428 运行选定生产文件，没有运行上游完整测试套件。

## 隔离和复现

六位无历史审查 Agent，每轮三组，第二轮逆序。每人依次读六题并分别写结果。两轮的 [候选一](results/pool1.json)、[候选二](results/pool2.json)移除了组别、规则和 Taste ID，盲评时不展示映射。隔离依赖共享文件系统中的阅读指令。测量对象为 CR 语义审查，使用实际规则与 Taste 路由，独立盲评替代 Runner 自动复核。未调用 OCR、OpenQodeX 或修改生产 Gate。

仓库根目录运行以下命令。需要 Python 3.11+、项目依赖及 tiktoken 0.14.0，首次载入词表可能需要网络。保持 Python 断言启用。

```bash
export PYTHONPATH=src
python3 benchmarks/cr61/score.py
```

完整审计另需 Git、tar、JDK 17 和 .NET SDK 8。准备包含清单 SHA 的上游仓库，两个位置参数依次是 Commons IO 和 MoreLINQ 的本地路径。以下命令在临时目录中重建材料，比较摘要、探针输出、盲评映射和分数，不会重新请求模型。

```bash
work=$(mktemp -d)
git clone --no-checkout https://github.com/apache/commons-io.git "$work/io"
git clone --no-checkout https://github.com/morelinq/MoreLINQ.git "$work/morelinq"
python3 benchmarks/cr61/audit.py "$work/io" "$work/morelinq"
```

下一轮应优先加入明示公平性或明确允许批次调度的成对契约，让同一实现面对不同约束，并扩大干净历史补丁样本。当前全部命中仍有天花板效应，组间只有一条争议候选的差异，不能据此断言精简版与完整版普遍等价。
