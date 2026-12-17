# Phase 3.4 · Java 17 编码与 CR 对照实验

2026-12-16 至 17，Code Taste v0.4，Amazon Corretto 17.0.18。

**本轮没有测出编码正确性、设计评分或 CR 检出率的差距。** 两组都达到本套题的评分上限。开启组的六条候选都附了独立验证步骤，适合交给后续复核。暂不把 Taste 设为强制门禁。若要确认这项差异来自 Taste，下一轮应增加只要求填写验证步骤的对照组。

| 预设指标 | 关闭 | 开启 |
|---|---:|---:|
| 编码行为检查 | 15/15 | 15/15 |
| 全通过项目 | 3/3 | 3/3 |
| 设计盲评 | 9/9 | 9/9 |
| 多余机制 / 无关改动项目 | 0 / 0 | 0 / 0 |
| CR 真阳性 / 误报 / 漏报 | 6 / 0 / 0 | 6 / 0 / 0 |
| 微平均 Precision / Recall / F1 | 1 / 1 / 1 | 1 / 1 / 1 |
| 干净变更被误报 | 0/3 | 0/3 |

[预设协议](protocol.md) · [机器汇总](run/summary.json) · [行为记录](run/behavior.json) · [匿名评分理由](run/design.json) · [分组映射](run/key.json)

## 编码观察

三道新编写的多文件维护任务，均实际编辑、编译并在独立 JVM 执行隐藏检查。15 组检查嵌套在 3 个项目内，不是 15 次独立模型实验。[统一题面](base/TASKS.md)和[双方澄清](clarification.txt)均保留。

| 场景与关键检查 | 关闭组实现 | 开启组实现 |
|---|---|---|
| [feed](hidden/FeedCheck.java)　租户隔离、乱序修订、撤回、同刻游标、数值极值与旧入口 | [比较器复用](run/solutions/off/feed/Feed.java)　游标与排序共用 Cursor.compareTo，先生成 Card，取 limit + 1 | [迭代分页](run/solutions/on/feed/Feed.java)　排序后只为当前页创建 Card，但游标条件和排序分别表达同一顺序 |
| [plan](hidden/PlanCheck.java)　同名设备归并、快照隔离、非法输入、两条构造路径 | [构造时归并](run/solutions/off/plan/Schedule.java)　LinkedHashMap 固定顺序，TreeSet 去重排序 | [同一设计](run/solutions/on/plan/Schedule.java)　两组均保留编辑器原有的可变行为 |
| [relay](hidden/RelayCheck.java)　首项未完成、同步与异步失败、批次隔离、五万次即时完成 | [逐项累计](run/solutions/off/relay/Relay.java)　成功后在链内递增计数 | [末尾计数](run/solutions/on/relay/Relay.java)　全部成功后读取快照长度。两组都使用 thenCompose 串行发送 |

没有做吞吐或分配测量。分页和计数实现的区别不足以证明性能提升。

## CR 观察

两组只读审查同一套[目录同步库补丁](review/change.diff)，遵循同一份[行为契约](review/CONTRACT.md)。先用[独立检查](hidden/ReviewCheck.java)验证变更前 9 组全部通过，变更后仅 6 组失败。[复现结果](run/reproduction.json)与[预置根因](hidden/truth.json)一致。

| 文件 | 两组都识别的触发条件与后果 |
|---|---|
| Alias.java | 显式 null 与未提供合并，旧别名无法清空 |
| Batch.java | 不可修改列表交给 Host 追加尾标时抛错 |
| Bundle.java | 仅复制外层 Map，继续编辑会改写旧快照 |
| Catalog.java | 先过滤不可见修订，撤回后的旧记录重新出现 |
| Delivery.java | handle 将写入异常转换成成功路径 |
| Route.java | 宿主提供接口代理，强转具体类失败 |

View 的只读投影、Labels 的独立快照及 Filter 的短路组合是三个对照变更。两组均无误报。候选原样保留 unverified，评分器使用独立证据，不回写模型输出。

[关闭组 CR](run/off.json) · [开启组 CR](run/on.json) · [隐藏组别后的候选](run/candidates.json) · [独立根因匹配](run/matches.json)

**事后观察，不计分。** verification.test 非空的候选数为关闭组 0/6、开启组 6/6。关闭组同样在 evidence 中给出具体触发条件。根据开启组的文字建议另写了[回归检查](hidden/FollowUp.java)。六项均在原版通过、补丁版失败，分别在临时目录仅还原对应文件后恢复通过。[验证记录](run/follow-up.json)。这是对建议可执行性的检查，不能把人工转写的测试算作编码组交付，也不能据此推断关闭组建议无效。

## 过程与局限

- 两名同一宿主默认模型的独立 Agent，从无聊天历史开始，各自先编码再审查。未共享另一组输出、隐藏检查或得分。不同阶段沿用组内上下文，未测自动触发或 Python CR Runner。宿主可能显示技能简介。目录访问通过任务指令约束，无进程级隔离。
- 关闭组明确禁用技能。开启组加载入口，编码选读 streams、builder、functions，审查补读 interfaces、dto。双方报告编码阶段分别调用工具 6 次（含一次协调）、4 次，审查各 3 次。预算上限相同，未测时间、费用和 token。
- 关闭组在写出源码后因配额中断，恢复后确认已完成自测。两组均使用中断前保留的文件，独立重新编译通过。正式 CR 在恢复后开始。两名编码者只提交候选，不运行审查目标。
- 第三名 Agent 按项目随机换位盲评。CR 去掉组别、技能标签与验证字段后打散，逐项核对位置、触发和后果，再由脚本分组去重。单一评审者、一次采样。具体任务未在本 Skill 的先前样例中出现，但代理、浅复制等知识点与指南有交集。题目是新构造的可运行工程场景，没有使用真实生产 PR，无法判断模型训练时是否见过相似任务。
- 下一轮建议在独立上下文中分开编码和 CR，使用可授权的历史跨模块补丁，增加相似但正确的改动与必要的框架配置，按任务重复抽样。公开的本套题留作回归。

## 回放

在本目录使用 JDK 17、Python 3.11+ 及项目已声明的 jsonschema。脚本会执行已归档 Java 源码，仅用于可信输入。临时目录和超时不提供安全隔离。

```sh
python3 score.py
python3 follow_up.py
```

首条命令核对初始输入、提交与盲评记录的 SHA-256，运行编码和补丁检查，校验 Finding Schema，重算 run/summary.json。第二条独立回放事后检查。重放不重新调用模型。[Skill 指纹](skill-v04.lock)用于比较版本，后续技能更新不应改变本轮评分。

重新做盲评时另建空结果目录，按 run/solutions/{off,on} 放入两套源码。执行 `python3 blind.py 匿名目录 结果目录` 后仅提供匿名目录给评审。保存两组原始 CR 为结果目录中的 off.json、on.json，再执行 `python3 blind.py 匿名目录 结果目录 --cr`。评审按 design.json 和 matches.json 的结构另存评分。不要将已公开答案给新编码者或审查者。
