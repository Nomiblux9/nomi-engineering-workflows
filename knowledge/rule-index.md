# Python、C# 与 Java 工程规则索引

用这份索引从语言指南、工具规则和项目约定中选取可执行检查。每一行给出规则出处、工具编号及其适用范围。表中的采用建议需要项目在自己的工具配置和 Nomi profile 中落实。

- **建议门禁**适用于能直接识别常见缺陷的检查。固定工具版本，并在实际构建或测试入口验证命中会产生非零退出码。
- **项目决定**适用于风格、依赖方向和依赖所有权等约定。项目确认范围与例外后，可以升级为门禁。

## Python

| 规则与适用范围 | 规则出处 | 检查工具与规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 引用前确保名称已定义，避免执行路径触发 `NameError`。 | [Python 执行模型 · 名称解析](https://docs.python.org/3/reference/executionmodel.html#resolution-of-names) | Ruff [F821](https://docs.astral.sh/ruff/rules/undefined-name/) | **建议门禁**。对框架注入的全局变量单独配置。 |
| 避免用列表、字典等可变对象作为参数默认值，防止多次调用共享状态。 | [Python 教程 · 默认参数](https://docs.python.org/3/tutorial/controlflow.html#default-argument-values) | Ruff [B006](https://docs.astral.sh/ruff/rules/mutable-parameter-default/) | **建议门禁**。需要有意共享状态时，把生命周期写清楚。 |
| 在循环里保存供以后执行的闭包时，固定本次迭代使用的变量值。 | [Python FAQ · 循环中定义的 lambda](https://docs.python.org/3/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result) | Ruff [B023](https://docs.astral.sh/ruff/rules/function-uses-loop-variable/) | **建议门禁**。闭包在当前迭代同步执行时，按实际调用路径评估例外。 |
| 捕获异常时明确类型，避免普通错误处理吞掉中断或进程退出。 | [PEP 8 · 编程建议](https://peps.python.org/pep-0008/#programming-recommendations) | Ruff [E722](https://docs.astral.sh/ruff/rules/bare-except/) | **建议门禁**。清理后立即重新抛出等边界场景可保留明确例外。 |
| 删除未使用的导入，公开再导出用显式别名或 `__all__` 表达。 | [Ruff · Unused import](https://docs.astral.sh/ruff/rules/unused-import/) | Ruff [F401](https://docs.astral.sh/ruff/rules/unused-import/) | **项目决定**。先确认兼容性再导出和导入触发的注册逻辑，再决定是否阻断。 |
| 模块名用简短的小写名称，需要时用下划线分词。 | [PEP 8 · 包和模块命名](https://peps.python.org/pep-0008/#package-and-module-names) | Ruff [N999](https://docs.astral.sh/ruff/rules/invalid-module-name/)。仓库示例的文件名检查为 [`PY-MODULE-NAME`](../examples/python-structure/README.md)。 | **项目决定**。先约定路径范围、历史模块及生成文件的处理方式。 |
| 标准库、第三方和本地导入分组，并按约定排序。 | [PEP 8 · 导入](https://peps.python.org/pep-0008/#imports) · [Ruff · Unsorted imports](https://docs.astral.sh/ruff/rules/unsorted-imports/) | Ruff [I001](https://docs.astral.sh/ruff/rules/unsorted-imports/) | **项目决定**。先统一导入分组配置，确认依赖导入顺序的初始化代码如何处理。 |
| 按项目约定限制包间依赖，例如 `domain` 不直接导入 `infra`。 | 项目的依赖契约。[Nomi Python 示例](../examples/python-structure/README.md) | Nomi 示例 [`PY-DOMAIN-INFRA-IMPORT`](../examples/python-structure/check_python_structure.py) 检查静态直接导入。Import Linter 支持 [`forbidden` 契约](https://import-linter.readthedocs.io/en/stable/contract_types/forbidden/)，契约名由项目指定。 | **项目决定**。明确包边界、依赖方向和是否覆盖间接依赖，再做架构门禁。 |

## C#

[C# 工程规约索引](csharp/dotnet-analyzer-rules.md)按命名、API、集合、异常、异步并发、资源与分层、日志与测试组织。每条列出官方或项目规约出处、适用条件，以及通过审查、测试、编译器或分析器验证的方式。

## Java

[Java · 阿里巴巴 P3C 规则索引](java/p3c-rules.md)覆盖公开 ruleset 的 56 条规则，按命名、常量、面向对象、集合、并发、异常、控制流、注释、ORM 和其他主题组织。每条列出手册条目或 P3C 实现出处、PMD 规则 ID 和采用建议。

## 接入 Nomi

1. 在目标仓库固定工具版本和规则选择。Python 可从 Ruff 的 `lint.select` 入手。C# 要确认 SDK、分析器和 `.editorconfig` 在实际构建中的生效范围。用一条有意违规的变更验证配置。 [Ruff 规则选择](https://docs.astral.sh/ruff/linter/#rule-selection) · [.NET 分析配置](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/overview)
2. 将返回项目检查结果的 lint、构建或测试命令接入 profile 的 `gates.deterministic`。需要区分存量、新增和加重的结构违规时，将匹配 Nomi checker JSON 契约的命令登记到 `structure_checks`。 [项目门禁配置](../README.md#configure-the-target-profile) · [结构检查契约与示例](../README.md#structure-and-naming-review)
3. 先用实际产物确认规则作用于预期路径，并确认新增违规会阻断。启用普通全量 gate 时，已有违规也可能导致失败。接入 `structure_checks` 后，可用 `--structure-scope full` 查看存量结构违规。 [Python 端到端示例](../examples/python-structure/README.md)
