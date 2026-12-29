# Nomi Engineering Workflows

**简体中文** · [English](README.md)

本仓库只包含两个独立的 Agent Skill，不包含 Runner、安装器、hook、适配器或 Python 运行时。

| Skill | 何时使用 | 结果 |
| --- | --- | --- |
| [`code-review`](skills/code-review/SKILL.md) | 用户明确要求审查 Git 变更范围、PR 或指定文件 | 只读四步审查：目录与命名、架构、实现简洁性、格式 |
| [`code-taste`](skills/code-taste/SKILL.md) | 写代码、修复缺陷、重构或进行设计咨询 | 按改动风险取证的契约与设计指导，含 C# 与 Java 专项 |

## 安装

每个 Skill 都是标准的 Agent Skill 目录：`SKILL.md` 加上 `references/`。复制时保留整个目录。每个 Agent 选择一种安装方式即可。

本仓库已经在 `.agents/skills/` 和 `.claude/skills/` 下为两个 Skill 建好符号链接，因此在这里启动 Claude Code、Codex 或 DSH 时不需要额外安装。

### 用 npx 一条命令安装

在目标仓库运行，或加 `-g` 安装到用户级：

```sh
# 项目级，安装到 Claude Code 和 Codex
npx skills@latest add Nomiblux9/nomi-engineering-workflows \
  --skill code-review --skill code-taste \
  -a claude-code -a codex -y

# 用户级
npx skills@latest add Nomiblux9/nomi-engineering-workflows \
  --skill code-review --skill code-taste \
  -a claude-code -a codex -g -y
```

skills CLI 需要 Node.js 22.20 或更高版本。它直接从 GitHub 仓库安装，不需要单独发布 npm 包。

### Claude Code Plugin

本仓库同时也是一个 Claude Code plugin marketplace：

```text
/plugin marketplace add Nomiblux9/nomi-engineering-workflows
/plugin install nomi-skills@nomi-engineering-workflows
```

在 shell 中使用：

```sh
claude plugin marketplace add Nomiblux9/nomi-engineering-workflows
claude plugin install nomi-skills@nomi-engineering-workflows
```

Plugin 的 Skill 会带插件命名空间：`/nomi-skills:code-review` 和 `/nomi-skills:code-taste`。清单文件是 [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) 和 [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json)。

### 手动安装

#### Claude Code

Claude Code 从项目的 `.claude/skills/` 和用户的 `~/.claude/skills/` 读取 Skill。

```sh
# 用户级：所有项目都可用
mkdir -p ~/.claude/skills
cp -R skills/code-review skills/code-taste ~/.claude/skills/

# 项目级：跟随目标仓库提交
mkdir -p /path/to/target-repo/.claude/skills
cp -R skills/code-review skills/code-taste /path/to/target-repo/.claude/skills/
```

Claude Code 自带一个内置的 `/code-review` Skill。个人或项目目录里的同名 Skill 会替换它；内置别名 `/review` 不会运行这个 Skill。使用 `/code-review` 和 `/code-taste`，或让描述自动触发。新安装的 Skill 没有出现时，新开一个会话。

#### Codex

Codex 从 `.agents/skills/` 读取项目 Skill（从当前工作目录向上扫描到仓库根），并从 `~/.agents/skills/` 读取用户级 Skill。

```sh
# 用户级
mkdir -p ~/.agents/skills
cp -R skills/code-review skills/code-taste ~/.agents/skills/

# 项目级
mkdir -p /path/to/target-repo/.agents/skills
cp -R skills/code-review skills/code-taste /path/to/target-repo/.agents/skills/
```

使用 `/skills`，或通过 `$code-review` / `$code-taste` 调用。Codex 会自动检测 Skill 变动；没有出现时重启 Codex。

#### DeepSeek Harness（DSH）

DSH 读取项目的 `.agents/skills/` 和用户的 `~/.agents/skills/`，复制命令与 Codex 相同；本仓库已有项目级链接。

#### 其他 harness

把 Skill 目录放到对应 harness 文档指定的位置；遵循共享 Agent Skills 约定的 harness 可以使用 `.agents/skills/`。官方文档：[Claude Code skills](https://code.claude.com/docs/en/skills)、[Codex skills](https://learn.chatgpt.com/docs/build-skills)。

## 示例

```text
$code-review 审查暂存区的变更。
$code-review 审查 src/export.py。
$code-taste 修复导出任务的取消问题，保留现有资源释放行为并运行相关测试。
```

`code-review` 只在用户明确提出审查请求时使用。`code-taste` 用于写代码、修复缺陷、重构和设计咨询；只读审查使用 `code-review`。

## 仓库内容

- [`skills/code-review/SKILL.md`](skills/code-review/SKILL.md)：只读四步审查；参考文件收录 pstack 的 core 与 architecture 原则原文。
- [`skills/code-taste/SKILL.md`](skills/code-taste/SKILL.md)：编码与设计指导，参考资料位于 `skills/code-taste/references/`。
- [`AGENTS.md`](AGENTS.md)：仓库级指令，要求编辑前加载 Code Taste。
