# OPUS_REVIEW_HANDOFF · 2026-06-05

> 给 Opus 接入评审的根级入口。先读本文，再进入两个子 handoff；不要直接从历史对话推断状态。

## 1. 当前暂停点

- 当前分支：`master`。
- 评审对象分两条线：`UE-AMARA/opus-research/` 的 amara_local V1 方案，以及 `study/` 持续学习知识引擎。
- `src/amara_local/` 已有最小只读消费端：`knowledge.retrieve` 和 `assets.catalog`。这不是完整 V1 插件闭环；V1 编排、UE 写入治理、manifest、截图、回滚仍未按 `v1/TASK-BACKLOG-v1.md` 完整启动。
- `study/` 已经跑出轻量工程/文档路径、只读联调、审计和验收包草案。视频转录、OCR、VLM 暂缓，不应在评审接入时自动开启。
- 本轮 Codex 目标是完成轻量 Source 规则文件学习、深度梳理 handoff、按内容拆分 git commit，然后暂停等待 Opus 评审。
- 本地 evidence 在 `study/outputs/`，属于忽略目录；评审可读本机文件，但不要把课程/IP 输出提交进仓库。

## 2. 阅读顺序

1. `UE-AMARA/opus-research/HANDOFF.md`：确认产品边界、V1 红线、amara_local 当前真实状态。
2. `study/HANDOFF.md`：确认知识供给侧已完成和未完成的 SG1–SG9 证据。
3. `study/outputs/STUDY-acceptance-pack.md`：按 SG1–SG9 看本地验收包草案。
4. `study/outputs/STUDY-audit.md` / `study/outputs/STUDY-audit.json`：看质量/IP 审计证据。
5. `UE-AMARA/opus-research/v1/PRD-v1.md` 与 `study/PRD.md`：只在需要追溯验收定义时再读。

## 3. 评审口径

- 对 amara_local V1：当前只能评审规划和最小只读消费端，不能把它判为完整 V1 通过。
- 对 study：可以评审轻量工程/文档路径、资产馈送、跨工程检索、增量学习、质量/IP 审计；SG3 转录、SG4 OCR、SG5 完整多模态卡按当前用户指令为 deferred / not yet satisfied。
- 对 evidence：无截图/manifest 的 UE 写入闭环不能算完成；无 hython 的 `.hip/.hiplc/.hda` 只能接受 blocker 与低置信字符串摘要，不能接受伪造节点图。
- 对安全：源目录 `E:\` / `G:\` 只读；`study/work`、`study/store`、`study/outputs`、课程内容与本地 SQLite 均不提交。

## 4. 建议评审动作

- 先跑 `python -m pytest -q` 确认当前代码基线。
- 若只评审 handoff，重点检查两个子 handoff 是否与代码事实一致，尤其是 `src/amara_local` 的“最小只读端已存在但 V1 主线未完成”。
- 若评审 study 验收包，逐条挑战 `STUDY-acceptance-pack.md` 中每个 SG 的状态，不要把 deferred 项当通过。
- 评审报告建议落到 `claude-review/`，并按 Critical / Important / Minor 列问题。

## 5. 下一步边界

- 继续开发时，优先补 amara_local V1 的治理骨架，不要覆盖现有只读消费端。
- 继续 study 时，优先扩大轻量工程/文档覆盖或完善验收材料；除非用户重新授权，不启动大规模视频转录、OCR 或 VLM。当前暂停点是等待 Opus 按上述口径评审。
