# Nomi Engineering Workflows

**English** · [简体中文](README.zh-CN.md)

This repository contains two standalone Agent Skills. There is no runner,
installer, hook, adapter, or Python runtime.

| Skill | When to use | Result |
| --- | --- | --- |
| [`code-review`](skills/code-review/SKILL.md) | The user explicitly asks for a code review of a Git range, PR, or files | A read-only four-step review: directory and naming, architecture, implementation simplicity, and formatting |
| [`code-taste`](skills/code-taste/SKILL.md) | Writing, fixing, refactoring, or design consultation | Risk-scaled contract guidance for scope, abstraction, state, boundaries, and behavior, with C# and Java pages |

## Install

Each skill is a standard Agent Skill directory: `SKILL.md` plus its
`references/`. Keep the whole directory intact when copying it. Choose one
installation method per agent.

This checkout already links both skills under `.agents/skills/` and
`.claude/skills/`, so Claude Code, Codex, and DSH started here can use them
without another install step.

### One command with npx

Run this in the target repository, or add `-g` for a user-wide install:

```sh
# project scope, for Claude Code and Codex
npx skills@latest add Nomiblux9/nomi-engineering-workflows \
  --skill code-review --skill code-taste \
  -a claude-code -a codex -y

# user scope
npx skills@latest add Nomiblux9/nomi-engineering-workflows \
  --skill code-review --skill code-taste \
  -a claude-code -a codex -g -y
```

The skills CLI requires Node.js 22.20 or newer. It installs from the GitHub
repository directly, without a separate npm package.

### Claude Code plugin

This repository is also a Claude Code plugin marketplace:

```text
/plugin marketplace add Nomiblux9/nomi-engineering-workflows
/plugin install nomi-skills@nomi-engineering-workflows
```

From a shell, the same commands are:

```sh
claude plugin marketplace add Nomiblux9/nomi-engineering-workflows
claude plugin install nomi-skills@nomi-engineering-workflows
```

Plugin skills are namespaced: use `/nomi-skills:code-review` and
`/nomi-skills:code-taste`. The manifests are
[`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) and
[`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json).

### Manual install

#### Claude Code

Claude Code reads project skills from `.claude/skills/` and personal skills
from `~/.claude/skills/`.

```sh
# personal: available in every project
mkdir -p ~/.claude/skills
cp -R skills/code-review skills/code-taste ~/.claude/skills/

# project: commit with the target repository
mkdir -p /path/to/target-repo/.claude/skills
cp -R skills/code-review skills/code-taste /path/to/target-repo/.claude/skills/
```

Claude Code ships a bundled `/code-review` skill. A personal or project skill
with that name replaces the bundled one; the bundled `/review` alias does not
run this skill. Use `/code-review` and `/code-taste`, or let their descriptions
trigger them. Start a new session if a newly installed skill is not listed.

#### Codex

Codex reads project skills from `.agents/skills/` (scanned from the working
directory up to the repository root) and personal skills from
`~/.agents/skills/`.

```sh
# personal
mkdir -p ~/.agents/skills
cp -R skills/code-review skills/code-taste ~/.agents/skills/

# project
mkdir -p /path/to/target-repo/.agents/skills
cp -R skills/code-review skills/code-taste /path/to/target-repo/.agents/skills/
```

Use `/skills` or mention `$code-review` / `$code-taste`. Codex detects skill
changes automatically; restart it if a skill does not appear.

#### DeepSeek Harness (DSH)

DSH reads project `.agents/skills/` and user `~/.agents/skills/`. Use the same
copy commands as for Codex; this checkout already has the project links.

#### Other harnesses

Place the skill directories in the directory your harness documents. Harnesses
that follow the shared Agent Skills convention can use `.agents/skills/`.
Official documentation: [Claude Code skills](https://code.claude.com/docs/en/skills)
and [Codex skills](https://learn.chatgpt.com/docs/build-skills).

## Example prompts

```text
$code-review Review the staged changes.
$code-review Review src/export.py.
$code-taste Fix the cancellation bug in the export job and preserve resource cleanup.
```

`code-review` only runs on an explicit review request. `code-taste` is for
writing, fixing, refactoring, and design consultation.

## Repository contents

- [`skills/code-review/SKILL.md`](skills/code-review/SKILL.md) — read-only
  four-step review. Its reference includes pstack's core and architecture
  principles verbatim (MIT).
- [`skills/code-taste/SKILL.md`](skills/code-taste/SKILL.md) — coding and design
  guidance; reference pages live under `skills/code-taste/references/`.
- [`AGENTS.md`](AGENTS.md) — repository instruction that loads Code Taste
  before edits.
