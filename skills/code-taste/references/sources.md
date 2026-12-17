# Phase 1 研究记录

2026-12-16 读取三个公开仓库的 main 浅克隆。以下链接固定到所读提交。研究的是这些仓库如何指导决策，没有运行上游 Agent、验证其效果，或逐一复核其引用的所有书籍与生产系统。编号 M、S、P 代表原文索引。各原则的适用阈值、案例和取舍由 Nomi 制定。

## M · Matt Pocock Skills

[版本 0cf239c](https://github.com/mattpocock/skills/blob/0cf239c83ccd814b53e8d526dd7bef0e9a49aca3/README.md) · [MIT，Matt Pocock](https://github.com/mattpocock/skills/blob/0cf239c83ccd814b53e8d526dd7bef0e9a49aca3/LICENSE)

- **M1** [Codebase Design](https://github.com/mattpocock/skills/blob/0cf239c83ccd814b53e8d526dd7bef0e9a49aca3/skills/engineering/codebase-design/SKILL.md) 把使用前必须知道的顺序、错误和配置也计入接口成本。尝试撤去模块，追踪责任去了哪里，可以识别纯转发和真正的信息隐藏。方法数或文件长度不能替代这个判断。
- **M2** [Deepening](https://github.com/mattpocock/skills/blob/0cf239c83ccd814b53e8d526dd7bef0e9a49aca3/skills/engineering/codebase-design/DEEPENING.md) 按依赖是否进程内、能否本地替代、是否由自己控制选择测试位置。[Design It Twice](https://github.com/mattpocock/skills/blob/0cf239c83ccd814b53e8d526dd7bef0e9a49aca3/skills/engineering/codebase-design/DESIGN-IT-TWICE.md) 要求在共同约束下比较不同接口。Nomi 保留方案比较，不要求每次并行生成候选。先看是否需要隔离责任，再看是否值得开放替换点。
- **M3** [TDD](https://github.com/mattpocock/skills/blob/0cf239c83ccd814b53e8d526dd7bef0e9a49aca3/skills/engineering/tdd/SKILL.md) 从调用者观察结果。[Code Review](https://github.com/mattpocock/skills/blob/0cf239c83ccd814b53e8d526dd7bef0e9a49aca3/skills/engineering/code-review/SKILL.md) 分开检查需求符合性和编码标准。我们据此区分“用户要求什么”和“当前设计是否增加负担”。缺少需求证据时，不能把设计偏好写成需求违反。

## S · Software Taste

[版本 d5c6818](https://github.com/w31r4/software-taste/blob/d5c68183d2b53cdad1684a92deae7a33cafee355/README.md) · [MIT，software-taste contributors](https://github.com/w31r4/software-taste/blob/d5c68183d2b53cdad1684a92deae7a33cafee355/LICENSE)。这是社区整理的教学材料，文中的人物归纳不视为本人背书。

- **S1** [Workshop 的阅读、对话和八个问题](https://github.com/w31r4/software-taste/blob/d5c68183d2b53cdad1684a92deae7a33cafee355/software-taste/SKILL.md#L72-L154) 先还原现有设计的理由，再改变一个条件看判断是否成立。八个视角分别涉及特殊情况、隐藏决策、状态、可观察契约、概念耦合、失败路径、修改范围和可删除性。Nomi 把对话改为内部判断，保留能改变选择的问题。
- **S2** [数据模型](https://github.com/w31r4/software-taste/blob/d5c68183d2b53cdad1684a92deae7a33cafee355/software-taste/SKILL.md#L155-L181) 和 [上传案例](https://github.com/w31r4/software-taste/blob/d5c68183d2b53cdad1684a92deae7a33cafee355/software-taste/REFERENCES.md#L393-L421) 展示了两种代价。简化持久模型可能需要清理未关联对象，委托外部系统维护传输进度仍可能需要本地恢复标识。外部协议能说明调用者看见的生命周期，无法据此推断服务内部表结构。
- **S3** [实践反馈](https://github.com/w31r4/software-taste/blob/d5c68183d2b53cdad1684a92deae7a33cafee355/software-taste/SKILL.md#L225-L245) 允许保持原状、补材料或改判断方式。Nomi 要求先找能改变原结论的反例，避免每次复盘都新增一条通用原则。

## P · pstack

[插件 0.15.51，cursor/plugins 提交 ddb8f8d](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/plugin.json) · [MIT，Lauren Tan](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/LICENSE)。版本与许可指向 pstack 子目录。

- **P1** [先减后增](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-subtract-before-you-add/SKILL.md)、[迁移调用方](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md) 和 [可验证的小步骤](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-sequence-verifiable-units/SKILL.md) 形成改动顺序。删除旧约定需要先证明调用方可协调迁移。
- **P2** [领域建模](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-model-the-domain/SKILL.md)、[边界](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-boundary-discipline/SKILL.md) 和 [失败根因](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-fix-root-causes/SKILL.md) 让判断落在首次产生错误的地方。Nomi 只在已验证且保证仍然成立的范围内省去重复校验。
- **P3** [直接验证](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-prove-it-works/SKILL.md)、[行为测试](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-test-behavior-not-implementation/SKILL.md) 和 [幂等操作](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-make-operations-idempotent/SKILL.md) 共同提示检查真实结果、重复执行及中断残留。外部结果未知时，先确认操作能否安全重试。
- **P4** [把经验变成结构约束](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-encode-lessons-in-structure/SKILL.md) 优先消除重复提醒。Nomi 只在能列出违反条件和合法例外时提议自动检查。具体实施与是否阻断交给项目决定。

## 分歧与取舍

| 容易误用的经验 | 如何区分 | Nomi 选择 |
|---|---|---|
| M2 用多个适配器证明替换需求，P2 要求隔离外部输入 | 去掉解析模块和去掉可替换接口的后果是否相同？ | 单一供应商也可保留解析函数。没有替换需求时省去注册机制。 |
| P1 鼓励删旧接口，S1 提醒可观察行为可能已有依赖 | 能否枚举消费者并同步发布？ | 内部调用可同步迁移，对外格式先保留或明确版本迁移。 |
| M2 建议替换旧测试，P3 要求测试能识别行为破坏 | 新测试能否捕获旧测试唯一覆盖的失败？ | 先证明覆盖等价，再删除重复测试。 |
| S3 允许修订指导，P4 倾向结构性约束 | 反例是否可以无歧义复现？ | 可判定的交给工程检查，仍依赖上下文的保留成对案例。 |

上述材料按原意归纳，未引入上游实现。后续更新时对比固定提交与新版相关段落，记录改变了哪个判断及对应反例。
