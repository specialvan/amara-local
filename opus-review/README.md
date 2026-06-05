# Opus Review · 评审报告

各工程评审**独立进行**，互不混入同一判断。接手某工程时，先读该工程 HANDOFF 再读对应评审报告。

## 拆分状态

- **三工程边界事实源**：`UE-AMARA/opus-research/v1/PROJECT-BOUNDARIES.md`
- **拆分状态证据**：[PROJECT-SPLIT-STATUS.md](PROJECT-SPLIT-STATUS.md)
- **根级评审入口**：`OPUS_REVIEW_HANDOFF.md`

## hard-research-mcp（UE5 MCP 社区横向调研）★ 最新

- **被评审**：`research/hard-research-mcp/`（Codex 补的社区后端调研，回应「闭门造车/重复造轮子」质疑）
- **评审**：[hard-research-mcp/2026-06-05-research-package-review.md](hard-research-mcp/2026-06-05-research-package-review.md)
- **结论**：用户质疑**成立**——初版 PRD 后端输入面确实太窄。调研质量高（E0–E5 证据分级、真实 GitHub 数据已独立核验、诚实标注全部 E1 未实测）。**采纳核心结论**：PRD 改 FR-6 后端抽象 + safety class 分级 + context/execute 分离 + 立 V2 的 G9–G11 闸门。两条约束：①E1 结论不进 V1 DoD，要 R0 本地 probe 升 E3；②调研是副线，不能绕开 amara_local 编排主线。

## amara_local（V1 插件本体）

- **HANDOFF**：`UE-AMARA/opus-research/HANDOFF.md`（以此为准，最新）
- **V1 验收**：[amara_local/2026-06-05-v1-acceptance.md](amara_local/2026-06-05-v1-acceptance.md) ★ 最新
- **首轮评审**：[amara_local/2026-06-05-codex-work-review.md](amara_local/2026-06-05-codex-work-review.md) ⚠️ 已过时
- **V1 结论**：113 tests / 95% 覆盖，编排/执行/模板/CLI 全铺开。八闸门 **5 通过 / 2 部分 / 1 未通过**。**未签署 V1**——卡 G5（UE live 端到端，全是 mock 无真机证据）。差距 = 一次真连 UE 跑通 + 两个证据文件。
- **V2 规划**：`UE-AMARA/opus-research/v2/PRD-v2.md`（社区 MCP 后端落地，待 V1 签署后启动）

## study（持续学习知识引擎）

- **HANDOFF**：`study/HANDOFF.md`
- **Opus 评审目录**：[study/](study/)
- **评审**：[study/SG1-SG9-REVIEW.md](study/SG1-SG9-REVIEW.md)
- **评审交接**：[study/HANDOFF.md](study/HANDOFF.md)
- **结论**：轻量栈跑通，SG6/SG7/SG8/SG9 轻量通过；SG3/SG4 deferred、SG5 未满足（视频处理待授权）。
