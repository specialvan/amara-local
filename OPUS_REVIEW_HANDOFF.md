# OPUS_REVIEW_HANDOFF - 2026-06-05

> Opus 接入评审的根级入口。先读本文，再进入具体工程 handoff。不要从历史对话推断当前状态。

## 1. 当前暂停点

- 当前分支：`master`。
- 当前仓库内有三条工程线，彼此独立：
  - `src/amara_local/` / `UE-AMARA/opus-research/`：本地 Amara V1 包。
  - `study/`：持续学习知识生产侧。
  - `research/hard-research-mcp/`：社区 MCP 方案调研线。
- 本次 handoff 更新只聚焦 `src/amara_local/` 本地 Amara 开发进度是否可交给 Opus 评审。
- `study/` 与 `research/hard-research-mcp/` 不参与本轮 amara_local 评审；如有未跟踪或未提交内容，不 staging、不提交、不混合解释。
- runtime evidence 和本地 outputs 默认不提交；除非后续验收包任务明确要求纳入仓库。

## 2. 阅读顺序

1. `UE-AMARA/opus-research/HANDOFF.md`
   - amara_local 当前状态、提交链、已实现模块、PRD G1-G8 状态、下一步评审动作。
2. `UE-AMARA/opus-research/v1/PRD-v1.md`
   - V1 范围、红线、schema、Opus 验收闸门的单一事实源。
3. `UE-AMARA/opus-research/v1/TASK-BACKLOG-v1.md`
   - T01-T27 任务与验收映射。
4. `opus-review/amara_local/2026-06-05-codex-work-review.md`
   - 首轮历史评审。该报告已过期，不能覆盖当前代码事实。
5. `study/HANDOFF.md`
   - 仅当 Opus 同时评审 Study 生产侧时阅读；不纳入本轮 amara_local 结论。

不要在本轮阅读或提交 `research/hard-research-mcp/`，那是独立社区 MCP 方案调研线。

## 3. amara_local 当前摘要

当前 amara_local 已不再只是只读消费桩，已包含：

- safety/config/manifest 基线。
- MCP JSON-RPC client 和 recommended toolset loading。
- 资产目录 build、thumbnail capture、本地 SQLite index、store-backed retrieval。
- Study knowledge query adapter 和非侵入式 `kb ingest` handoff。
- placement solver 与 operation planner。
- Niagara 与 Sequencer seed template bindings。
- dry-run/execute driver、blocker reports、screenshot persistence、draft asset/actor rollback。
- V1 acceptance pack 生成器，能保守汇总 G1-G8 证据和缺口。
- acceptance、catalog、retrieve、kb、shot plan/apply/rollback CLI。

本 handoff 更新前最新 scoped 验证：

```powershell
python -m pytest src/amara_local/tests/ -q
# 113 passed

python -m pytest src/amara_local/tests/ --cov=src/amara_local -q
# 113 passed, TOTAL 95%
```

## 4. 尚未完成

不要签署 V1 完成。当前缺口：

- 尚无 connected UE live execution proof。
- 尚无真实 UE-created draft sequence/Niagara evidence。
- 尚无 live UE editor screenshot。
- 已有逐条映射 PRD G1-G8 的 acceptance pack 生成命令，但尚无带 live UE evidence 的最终可签署验收包。
- local embedding 是确定性 fixture-safe bridge，不是完整 bge-m3 + CLIP/SigLIP。
- 三门真实教程入库证明属于 Study 线证据，不在本次 amara_local handoff 内完成。

## 5. 评审规则

- 以当前 worktree 和命令输出为准。
- 不要把 `study/` 或 `research/hard-research-mcp/` 改动混进 amara_local review commit。
- 生成的本地 outputs 只有在验收包任务明确纳入时才算 committed evidence。
- 旧 Opus review 只做历史背景；凡与当前代码冲突，以当前代码和测试为准。
- UE 写入闭环没有 live manifest + screenshot 时，对应闸门只能判 partial 或 failed。

## 6. 建议 Opus 评审路径

1. 确认状态：

```powershell
git status --short
git log --oneline -12
```

2. 验证 amara_local：

```powershell
python -m pytest src/amara_local/tests/ -q
python -m pytest src/amara_local/tests/ --cov=src/amara_local -q
```

3. 核心文件审查：

- `src/amara_local/safety.py`
- `src/amara_local/manifest.py`
- `src/amara_local/mcp_client.py`
- `src/amara_local/driver.py`
- `src/amara_local/assets/`
- `src/amara_local/orchestrate/`
- `src/amara_local/templates/`
- `src/amara_local/cli.py`

4. 新评审报告建议落到 `opus-review/amara_local/`，按 Critical / Important / Minor 分类。

## 7. 本次 handoff 提交边界

预期 handoff/doc 提交内容：

- 根级评审入口：`OPUS_REVIEW_HANDOFF.md`。
- amara_local 工程 handoff：`UE-AMARA/opus-research/HANDOFF.md`。

本次排除：

- `study/`。
- `research/hard-research-mcp/`。
- `opus-review/hard-research-mcp/`。
- runtime outputs。
- 新 Opus 评审结论。评审结论应由 Opus 在独立 review commit 中写入。

## 8. 下一步开发边界

Opus review 后，Codex 下一步应优先补 live evidence：

1. 通过 UE MCP 在 `/Game/AI_Drafts/` 下执行一次受控 live draft。
2. 捕获真实 screenshot + manifest，并喂给 `amara-local acceptance pack`。
3. 增加 G8 failure-injection evidence。
4. 环境允许后升级 local embedding 实现。

在这些证据完成前，持续目标仍保持 active；本 handoff 只负责准备评审面。
