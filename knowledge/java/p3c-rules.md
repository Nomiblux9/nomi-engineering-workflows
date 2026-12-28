# Java · 阿里巴巴 P3C 规则索引

覆盖 [P3C-PMD 公开 ruleset](https://github.com/alibaba/p3c/tree/master/p3c-pmd/src/main/resources/rulesets/java) 中的 10 个 XML 和 56 个具名规则，以 2026-12-26 查到的仓库内容为基线。使用 XML 的 `<rule name>` 作为 P3C/PMD ID。条号默认对应[官方英文在线手册](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/)，中文读者也可按章节查阅[黄山版](https://github.com/alibaba/p3c/blob/master/Java%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%28%E9%BB%84%E5%B1%B1%E7%89%88%29.pdf)。

少数条目注明采用可核对的中文版本。采用建议依据规则命中能否直接说明缺陷，以及是否依赖 JDK、框架或项目契约。手册分级和 P3C priority 见原始出处。

## 命名

PMD 规则集 [`ali-naming.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 类型名使用 UpperCamelCase，按项目约定处理模型缩写。 | [命名第 3 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`ClassNamingShouldBeCamelRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L8) | **项目决定**。保留公共类型兼容性并排除生成代码。 |
| 抽象类使用 Abstract 或 Base 前缀。 | [命名第 6 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`AbstractClassShouldStartWithAbstractNamingRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L15) | **项目决定**。按框架和现有命名约定启用。 |
| 异常类型使用 Exception 后缀。 | [命名第 6 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`ExceptionClassShouldEndWithExceptionRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L30) | **项目决定**。确认公共异常类型的兼容性。 |
| 测试类使用 Test 后缀。 | [命名第 6 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`TestClassShouldEndWithTestNamingRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L44) | **项目决定**。与测试发现配置和测试类型约定对齐。 |
| 方法、参数和变量使用 lowerCamelCase。 | [命名第 4 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`LowerCamelCaseVariableNamingRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L57) | **项目决定**。先处理生成代码与既有 API。 |
| 名称避免以下划线或美元符号开头。 | [命名第 1 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`AvoidStartWithDollarAndUnderLineNamingRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L64) | **项目决定**。手册也约定结尾，按工具实际覆盖验证。 |
| 常量名用大写及下划线。 | [命名第 5 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`ConstantFieldShouldBeUpperCaseRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L71) | **项目决定**。先明确适用字段和公共 API 例外。 |
| Service、DAO 实现类使用 Impl 后缀。 | [命名第 13 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`ServiceOrDaoClassShouldEndWithImplRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L87) | **项目决定**。项目采用接口与实现分离约定时启用。 |
| 包名使用小写。 | [命名第 9 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`PackageNamingRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L107) | **项目决定**。词义和单复数仍需人工判断。 |
| 约束布尔字段的 is 前缀。 | [命名第 8 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`BooleanPropertyShouldNotStartWithIsRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L119) | **项目决定**。以实际 JavaBeans、序列化和 ORM 映射为准。 |
| 把数组方括号放在类型旁。 | [命名第 7 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#naming-conventions) | [`ArrayNamingShouldHaveBracketRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-naming.xml#L134) | **项目决定**。可交给格式规范统一。 |

## 常量

PMD 规则集 [`ali-constant.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-constant.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 长整数字面量后缀用大写 L。 | [常量第 2 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#constant-conventions) | [`UpperEllRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-constant.xml#L7) | **项目决定**。适合借助自动修复落实。 |
| 对有业务含义的字面量使用命名常量。 | [常量第 1 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#constant-conventions) | [`UndefineMagicConstantRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-constant.xml#L25) | **项目决定**。准备测试值和常见字面量的例外。 |

## 面向对象

PMD 规则集 [`ali-oop.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 在可空比较中避免对可能为 null 的对象调用 equals。 | [面向对象第 6 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#oop-rules) | [`EqualsAvoidNullRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml#L7) | **建议门禁**。无空值风险的接收者可以保留。 |
| 包装对象的值比较使用 equals 或 Objects.equals。 | [面向对象第 7 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#oop-rules) | [`WrapperTypeEqualityRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml#L24) | **建议门禁**。有意比较对象身份时按契约处理。 |
| 按手册要求，适用的 POJO 字段用包装类型表达缺值。 | [面向对象第 9 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#oop-rules) | [`PojoMustUsePrimitiveFieldRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml#L41) | **项目决定**。按序列化契约确定 POJO 范围。规则 ID 保留上游拼写。 |
| 适用的数据对象字段避免隐式掩盖缺值的默认初始化。 | [面向对象第 10 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#oop-rules) | [`PojoNoDefaultValueRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml#L57) | **项目决定**。取决于反序列化及领域默认值约定。 |
| 适用的 POJO 提供有用的 toString。 | [面向对象第 13 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#oop-rules) | [`PojoMustOverrideToStringRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml#L72) | **项目决定**。先明确生成方法和敏感字段输出策略。 |
| 避免在循环中反复用拼接累积字符串。 | [面向对象第 18 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#oop-rules) | [`StringConcatRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml#L100) | **项目决定**。结合循环规模和编译器行为判断。 |
| 创建精确十进制值时避免把 double 直接传给 BigDecimal 构造器。 | [黄山版 · OOP 规约第 12 条](https://github.com/alibaba/p3c/blob/master/Java%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%28%E9%BB%84%E5%B1%B1%E7%89%88%29.pdf) | [`BigDecimalAvoidDoubleConstructorRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-oop.xml#L126) | **建议门禁**。适用于金额等要求精确表示的路径。 |

## 集合

PMD 规则集 [`ali-set.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-set.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 转为具体数组类型时使用有类型的 toArray 重载。 | [集合第 6 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#collection) | [`ClassCastExceptionWithToArrayRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-set.xml#L7) | **建议门禁**。避免把无参调用返回的 Object[] 强转为具体数组。 |
| 避免对 Arrays.asList 的固定大小视图执行增删。 | [集合第 7 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#collection) | [`UnsupportedExceptionWithModifyAsListRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-set.xml#L24) | **建议门禁**。需要改变大小时先复制为可变列表。 |
| 避免把 subList 视图强转为 ArrayList。 | [集合第 4 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#collection) | [`ClassCastExceptionWithSubListToArrayListRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-set.xml#L41) | **建议门禁**。需要 ArrayList 时显式复制。 |
| 持有 subList 视图时，避免从原列表改变结构。 | [集合第 5 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#collection) | [`ConcurrentExceptionWithModifyOriginSubListRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-set.xml#L62) | **建议门禁**。适用于视图仍需使用的路径。 |
| 增强 for 遍历期间避免直接增删同一集合。 | [集合第 9 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#collection) | [`DontModifyInForeachCircleRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-set.xml#L78) | **建议门禁**。按集合的迭代契约处理支持并发修改的例外。 |
| 有可靠规模估算时为集合指定初始容量。 | [集合第 11 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#collection) | [`CollectionInitShouldAssignCapacityRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-set.xml#L106) | **项目决定**。按吞吐、内存和规模证据采用。 |

## 并发

PMD 规则集 [`ali-concurrent.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 显式决定线程池的资源上限与拒绝策略。 | [并发第 4 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`ThreadPoolCreationRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L7) | **项目决定**。核对受管执行器、目标 JDK 和虚拟线程策略。 |
| 多任务调度优先使用 ScheduledExecutorService。 | [并发第 11 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`AvoidUseTimerRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L53) | **项目决定**。按遗留接口和调度框架决定。 |
| 普通业务任务由统一执行器管理生命周期。 | [并发第 3 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`AvoidManuallyCreateThreadRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L73) | **项目决定**。基础设施或线程工厂通常需要专项约定。 |
| 为线程或线程池提供有诊断意义的名称。 | [并发第 2 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`ThreadShouldSetNameRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L93) | **项目决定**。检查框架线程工厂是否已经命名。 |
| 避免并发调用静态共享的 SimpleDateFormat。 | [并发第 5 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`AvoidCallStaticSimpleDateFormatRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L120) | **项目决定**。核对同步或线程隔离策略。 |
| 在线程复用时清理任务设置的 ThreadLocal。 | [并发第 6 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`ThreadLocalShouldRemoveRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L161) | **项目决定**。以实际清理责任和异常路径为准。 |
| 避免热点路径共享同一个 Random 实例造成争用。 | [并发第 13 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`AvoidConcurrentCompetitionRandomRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L208) | **项目决定**。依据负载和可复现随机序列的要求决定。 |
| 负责递减计数的任务在 finally 执行 countDown。 | [并发第 12 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`CountDownShouldInFinallyRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L248) | **建议门禁**。任务体以外的取消和提交失败另用测试覆盖。 |
| 成功获取阻塞锁后进入 try，并在 finally 释放。 | [并发第 9 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#concurrency) | [`LockShouldWithTryFinallyRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-concurrent.xml#L276) | **建议门禁**。tryLock 等条件获取场景按其返回值和控制流验证。 |

## 异常

PMD 规则集 [`ali-exception.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-exception.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 避免将可能为 null 的包装值作为基本类型结果返回。 | [异常第 10 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#exception) | [`MethodReturnWrapperTypeRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-exception.xml#L7) | **建议门禁**。核对是否存在导致自动拆箱失败的路径。 |
| 避免从 finally 返回并覆盖原有结果或异常。 | [异常第 7 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#exception) | [`AvoidReturnInFinallyRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-exception.xml#L22) | **建议门禁**。检查原有返回值和异常传播。 |
| 异常退出时按事务契约回滚。 | [异常第 5 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#exception) | [`TransactionMustHaveRollbackRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-exception.xml#L45) | **项目决定**。框架回滚规则、显式回滚和补偿的责任由项目定义。 |

## 控制流

PMD 规则集 [`ali-flowcontrol.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-flowcontrol.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 传统 switch 明确处理分支退出、贯穿和 default。 | [控制流第 1 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#flow-control-statements) | [`SwitchStatementRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-flowcontrol.xml#L7) | **项目决定**。适用范围按目标 Java 的 switch 语法和穷尽性确定。 |
| 控制语句的单行体也使用花括号。 | [控制流第 2 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#flow-control-statements) | [`NeedBraceRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-flowcontrol.xml#L25) | **项目决定**。可随团队格式规则统一执行。 |
| 用有语义的名称拆解过于复杂的条件。 | [控制流第 4 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#flow-control-statements) | [`AvoidComplexConditionRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-flowcontrol.xml#L39) | **项目决定**。按可读性和副作用评估。 |
| 简单关系式优先使用直接比较表达意图。 | [阿里巴巴中文手册 · 控制语句](https://techforum-img.cn-hangzhou.oss-pub.aliyun-inc.com/Java_1512024443940.pdf#page=18) | [`AvoidNegationOperatorRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-flowcontrol.xml#L63) | **项目决定**。确认改写保留浮点 NaN 等边界语义。 |

## 注释

PMD 规则集 [`ali-comment.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-comment.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 类型、字段和方法的文档使用 Javadoc 格式。 | [注释第 1 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#code-comments) | [`CommentsMustBeJavadocFormatRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-comment.xml#L7) | **项目决定**。明确对外 API、内部方法和生成代码的范围。 |
| 给抽象方法与接口方法写明参数、返回值和异常契约。 | [注释第 2 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#code-comments) | [`AbstractMethodOrInterfaceMethodMustUseJavadocRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-comment.xml#L43) | **项目决定**。核对继承文档的约定。 |
| 类文档按团队约定记录作者和日期。 | [注释第 3 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#code-comments) | [`ClassMustHaveAuthorRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-comment.xml#L62) | **项目决定**。团队可采用 Git 记录作为代码所有权依据。 |
| 给枚举常量补充 Javadoc。 | [注释第 5 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#code-comments) | [`EnumConstantsMustHaveCommentRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-comment.xml#L80) | **项目决定**。按业务含义和公共 API 需求采用。 |
| 行注释放在对应语句上方。 | [注释第 4 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#code-comments) | [`AvoidCommentBehindStatementRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-comment.xml#L108) | **项目决定**。与格式和抑制注释约定一并配置。 |
| 清理无继续维护价值的注释掉的代码。 | [注释第 8 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#code-comments) | [`RemoveCommentedCodeRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-comment.xml#L126) | **项目决定**。先约定示例和临时说明的例外。 |

## ORM

PMD 规则集 [`ali-orm.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-orm.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 避免使用 iBatis 的内存分页重载。 | [ORM第 5 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#orm-rules) | [`IbatisMethodQueryForListRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-orm.xml#L7) | **项目决定**。仅适用于实际仍使用该 API 的项目。 |

## 其他

PMD 规则集 [`ali-other.xml`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml)。

| 规则 | 手册出处 | P3C/PMD 规则 ID | 采用建议 |
| --- | --- | --- | --- |
| 在高频路径复用固定的已编译正则。 | [其他第 1 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#other) | [`AvoidPatternCompileInMethodRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml#L7) | **项目决定**。运行时变化的表达式和缓存规模由项目评估。 |
| 谨慎使用 Apache BeanUtils 的属性拷贝。 | [嵩山版 · 其他第 2 条](https://cloud.tencent.com/developer/article/2179649#:~:text=Apache%20BeanUtils) | [`AvoidApacheBeanUtilsCopyRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml#L26) | **项目决定**。根据类型转换、空值语义和依赖决定。 |
| 只需要当前毫秒值时直接取系统时间。 | [其他第 5 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#other) | [`AvoidNewDateGetTimeRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml#L40) | **项目决定**。可测试的时钟抽象与计时语义按项目约定。 |
| 生成随机整数时使用对应的整数随机接口。 | [其他第 4 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#other) | [`AvoidMissUseOfMathRandomRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml#L60) | **项目决定**。先确认边界分布和随机源的要求。 |
| 用方法长度识别需要人工检查的复杂实现。 | [黄山版 · 代码格式第 11 条](https://github.com/alibaba/p3c/blob/master/Java%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%28%E9%BB%84%E5%B1%B1%E7%89%88%29.pdf) | [`MethodTooLongRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml#L77) | **项目决定**。按代码类型设定阈值并排除生成代码。 |
| 核对日期格式字母的大小写语义，例如月份 M 和分钟 m。 | [黄山版 · 日期时间第 1–2 条](https://github.com/alibaba/p3c/blob/master/Java%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%28%E9%BB%84%E5%B1%B1%E7%89%88%29.pdf) | [`UseRightCaseForDateFormatRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml#L83) | **项目决定**。按实际格式化 API 验证，尤其是跨年格式。 |
| 审查浮点数精确相等比较。 | [OOP 规约第 8 条](https://alibaba.github.io/Alibaba-Java-Coding-Guidelines/#oop-rules) | [`AvoidDoubleOrFloatEqualCompareRule`](https://github.com/alibaba/p3c/blob/master/p3c-pmd/src/main/resources/rulesets/java/ali-other.xml#L101) | **项目决定**。精确哨兵和业务容差具有不同契约。 |
