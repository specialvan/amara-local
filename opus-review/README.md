# Opus Review · 评审报告

各工程评审**独立进行**，互不混入同一判断。接手某工程时，先读该工程 HANDOFF 再读对应评审报告。

## hard-research-mcp（UE5 MCP 社区横向调研）★ 最新

- **被评审**：`research/hard-research-mcp/`（Codex 补的社区后端调研，回应「闭门造车/重复造轮子」质疑）
- **评审**：[hard-research-mcp/2026-06-05-research-package-review.md](hard-research-mcp/2026-06-05-research-package-review.md)
- **结论**：用户质疑**成立**——初版 PRD 后端输入面确实太窄。调研质量高（E0–E5 证据分级、真实 GitHub 数据已独立核验、诚实标注全部 E1 未实测）。**采纳核心结论**：PRD 改 FR-6 后端抽象 + safety class 分级 + context/execute 分离 + 立 V2 的 G9–G11 闸门。两条约束：①E1 结论不进 V1 DoD，要 R0 本地 probe 升 E3；②调研是副线，不能绕开 amara_local 编排主线。

## amara_local（V1 插件本体）

- **HANDOFF**：`UE-AMARA/opus-research/HANDOFF.md`（以此为准，最新）
- **评审**：[amara_local/2026-06-05-codex-work-review.md](amara_local/2026-06-05-codex-work-review.md) ⚠️ **已过时**
- **过时说明**：该评审写于 Codex 首轮（只有消费桩）。此后 Codex 已补 config/safety/manifest/mcp_client/driver/planner/templates/CLI，113 tests / 95% 覆盖。**重新评审前以 HANDOFF §6 的 G1–G8 自评为准**；G5（UE live 端到端）仍是真实缺口。

## study（持续学习知识引擎）

- **HANDOFF**：`study/HANDOFF.md`
- **评审**：独立评审线已完成（`opus-review/SG1-SG9-REVIEW.md` 等，由 study 线维护）
- **结论**：轻量栈跑通，SG6/SG7/SG8/SG9 轻量通过；SG3/SG4 deferred、SG5 未满足（视频处理待授权）。
