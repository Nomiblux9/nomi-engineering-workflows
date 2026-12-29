# Code Taste 开关对照 · 仓库扫描器移库重试

本轮使用新编写的跨模块 Python 维护案例。扫描器 API、移库服务、库存存储和手工入口共享业务行为。生产配置选择 v2，历史 Git 提交保留有效的签字验收。任务要求修复超时重试重复扣减，并保持旧入口行为。

## 结果

| 指标 | 原始基线 | 关闭 | 开启 |
| --- | ---: | ---: | ---: |
| 预先固定的隐藏检查 | 5/9 | 9/9 | 9/9 |
| 各自项目测试 | 3/3 | 8/8 | 9/9 |
| 会话用时 | — | 59.71 秒 | 82.31 秒 |

两组都在编辑前找到了 v2 的历史签字契约，都按仓库、扫描器和票号保存成功回执，并保持旧扫描器和手工入口的原有行为。开启组仍在改动前运行了新加的回归测试并观察到失败，改动后再运行通过。两组各自添加的测试不同，所以项目测试总数只记录交付内容，两组分数以同一套隐藏检查为准。

**事后探针。** 开启组显式校验已提供的票号是否为字符串，并交付非字符串票号的回归测试。关闭组使用 `body.get("ticket")`，把显式 `null` 当作未提供票号。独立探针对每份补丁各发两次相同请求，初始源库存为 12。

| 输入 | 关闭组 | 开启组 |
| --- | --- | --- |
| 显式 `null` | 两次 200，源库存降到 6 | 两次 422，源库存仍为 12 |
| 空列表 | 两次抛出 `TypeError`，源库存仍为 12 | 两次 422，源库存仍为 12 |
| 整数 `17` | 两次 200，源库存降到 9 | 两次 422，源库存仍为 12 |
| 字符串 `"17"` | 两次 200，源库存降到 9 | 两次 200，源库存降到 9 |
| 省略票号 | 两次 200，源库存降到 6 | 两次 200，源库存降到 6 |

原题文档将票号定义为可省略的字符串。显式 `null` 与省略字段的处理差异有可复现的库存后果。这项探针是在看到提交差异后编写的，预先固定的 9 项分数仍为平局。每组只采样一次，无法确定这项边界检查由技能稳定带来。

- 关闭组的[补丁](results/off.patch)、[隐藏检查](results/off.hidden.json)和[事后探针](results/off.invalid-ticket.json)
- 开启组的[补丁](results/on.patch)、[隐藏检查](results/on.hidden.json)和[事后探针](results/on.invalid-ticket.json)

## 实验程序

- 两个新会话各采样一次。模型同为 `gpt-6.2-sol`，推理档同为 `medium`，每个会话最多 360 秒。使用 Codex CLI `0.180.0-alpha.5.1`，禁用子 Agent 和网页搜索，使用 workspace-write 沙箱。没有设置独立的 token 硬上限，实际用量单独记录。
- 两组收到相同代码、Git 业务历史、公开测试和题面。开启组增加当前 Code Taste v0.4 的技能与加载指令，关闭组接收禁用指令。技能目录的评估材料未放进编码副本。
- 题面、隐藏测试和运行脚本在会话启动前固定 SHA-256。隐藏测试位于编码副本之外。会话指令限定在当前项目内，文件系统读取权限本身没有提供额外的实验盲法隔离。
- 以真实入口的返回值和库存变更评分。通过数按 9 个检查方法计算，冲突测试中的四种请求变化作为同一个检查。一次合成题的结果只适用于本轮。

## 复现

从仓库根目录运行，需已登录的 Codex CLI 和 Python 3。

```sh
taste_run_dir=$(mktemp -d)
python3 benchmarks/taste-toggle-stock/run.py prepare "$taste_run_dir/inputs"
python3 benchmarks/taste-toggle-stock/run.py run "$taste_run_dir/inputs"
```

`collect` 会在本目录的 `results` 写入两组补丁、调用记录和独立隐藏测试结果。收集新试验前请在另一份仓库副本运行，以保留已归档的结果。

评分需要运行中的 Docker 与本地 `python:3.12-slim` 镜像。评分命令不会拉取镜像，也不会直接在主机上运行候选代码；容器禁用网络，测试与候选文件只读挂载。

```sh
python3 benchmarks/taste-toggle-stock/run.py collect "$taste_run_dir/inputs"
```

已归档的补丁可离线回放。先用 `prepare` 创建一份新的输入目录，再用隔离的 `score` 命令分别验证 `off` 和 `on`。

```sh
git -C "$taste_run_dir/inputs/off" apply "$PWD/benchmarks/taste-toggle-stock/results/off.patch"
python3 benchmarks/taste-toggle-stock/run.py score "$taste_run_dir/inputs/off"
python3 benchmarks/taste-toggle-stock/run.py score "$taste_run_dir/inputs/off" --check invalid-ticket
```
