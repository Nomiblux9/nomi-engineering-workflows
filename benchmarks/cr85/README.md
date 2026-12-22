# Phase 8.5 · 自主取证、引用校验与契约冲突

本轮沿用 Phase 8.2 的 Commons IO 与 MoreLINQ 完整项目、六种部署和预置行为标签。每轮覆盖 18 个合同判断，两轮使用相同部署并交换语言顺序与配对。每题使用真实上游提交的暂存差异。调用方、部署配置和历史签字样例由实验构造。

自由审查、自然候选复核、固定候选复核各由六名独立 Agent 承担。另有两名盲判员按轮接收打乱的答卷，逐候选映射行为并识别明确上报的冲突。文件桥接使用生产 Runner 的默认 Taste 策略和实际 Schema。Git 校验确认工作副本对应指定输入树，Gate 检查指定文件存在且非空。现有 Java、C# 行为探针的定义和预期输出沿用上一阶段。

## 可复现流程

本地 Git 仓库须包含原始父子提交。可用 `CR81_JAVA` 和 `CR81_CSHARP` 指定镜像路径。新采样设置 `CR85_WORK` 为一个空目录，并在独立副本保存原始归档。

```bash
export PYTHONPATH=src
python3 benchmarks/cr85/bench.py
python3 benchmarks/cr85/score.py prepare0
python3 benchmarks/cr85/score.py prepare1
python3 benchmarks/cr85/score.py collect
python3 benchmarks/cr85/score.py audit
```

`bench.py` 生成 `r` 自由审查和 `p` 固定复核输入包。Agent 在各自包的 `repo` 中只读取证，逐题提交同级 `out.json`。`prepare0` 和 `prepare1` 在对应轮自由答卷交齐后运行，生成 `v` 自然复核包和匿名盲判输入。独立盲判员按格式交 `grade0.json` 和 `grade1.json`。`collect` 要求所有应交答卷和盲判齐全。自然审查空卷时按 Runner 规则跳过复核。`audit` 用归档重新构造工程和 Runner 裁决，无需访问 Agent 工作目录。所有角色的答卷和计分写入 `results`。实验协议、盲判格式和输入快照见下方文件。

- [预注册协议](protocol.md)
- [盲判格式](GRADING.md)
- [冻结清单](lock.json)
- [机器可读结果](results/report.json)
