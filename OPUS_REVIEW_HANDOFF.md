# OPUS_REVIEW_HANDOFF - 2026-06-05

> Opus 接入评审的根级入口。先读本文，再进入具体工程 handoff。不要从历史对话推断当前状态。

## 1. 当前暂停点

- 当前分支：`master`。
- 三工程边界单一事实源：`UE-AMARA/opus-research/v1/PROJECT-BOUNDARIES.md`。
- 三工程拆分状态证据：`opus-review/PROJECT-SPLIT-STATUS.md`。
- 当前仓库内有三条工程线，彼此独立：
  - `src/amara_local/` / `UE-AMARA/opus-research/`：本地 Amara V1 包。
  - `study/`：持续学习知识生产侧。
  - `research/hard-research-mcp/`：社区 MCP 方案调研线。
- 接手哪个工程，只读该工程入口，不跨读、不混判、不混提交。
- runtime evidence 和本地 outputs 默认不提交；除非后续验收包任务明确要求纳入仓库。

## 2. 工程入口

| 工程 | 入口 | 评审落点 | 当前用途 |
| --- | --- | --- | --- |
| amara_local | `UE-AMARA/opus-research/HANDOFF.md` | `opus-review/amara_local/` | 本地 Amara 插件开发/验收 |
| study | `study/HANDOFF.md` | `opus-review/study/` | 教学视频转知识库 |
| research | `research/hard-research-mcp/README.md` | `opus-review/hard-research-mcp/` | 社区 MCP 方案调研 |

根级 `opus-review/README.md` 只做评审索引；具体事实以各工程 handoff 为准。
根级 `opus-review/PROJECT-SPLIT-STATUS.md` 只做拆分状态核验；不替代各工程 handoff。

## 3. 提交纪律

- 一个 commit 只动一个工程的文件；跨工程契约拆成多个 commit。
- `git add` 只加当前工程目录，不用 `git add -A` / `git add .`。
- `docs(opus)` 只用于根级 `opus-review/` 或总入口路由；不要夹带工程实现。
- runtime/IP 产物和本地 outputs 默认不提交。
- amara_local 只读消费 Study store 是明确设计契约；不要为了“拆工程”删除这个契约。

## 4. 当前提醒

- 当前主要开发线仍是 amara_local；V1 未签署，缺 UE live 端到端证据。
- amara_local 已补 official UE5.8 MCP R0 只读后端盘点入口；它只产出 inventory/probe 证据，不等同 live execute proof。
- Study 评审已迁移到 `opus-review/study/`。
- Research 评审保留在 `opus-review/hard-research-mcp/`，调研结论进入 amara_local V2，不进入 V1 DoD。
