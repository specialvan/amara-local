# amara-local · Opus Research（Amara 本地平替评审包）

## Current UE Version Decision

Active `amara-local` plugin development targets UE5.8 and the official `official_ue58_mcp` backend. UE5.7 references in this research package are retained only as historical Amara/third-party context and frozen backup material; they are not active implementation targets.

UE5.8 MCP interface adaptation notes from the Claude handoff are in [ue58-mcp-adaptation-notes.md](ue58-mcp-adaptation-notes.md). Treat toolset counts as live `list_toolsets` evidence, not a hard-coded 18/21-toolset claim.

更新时间：2026-06-05
评审人：Opus
来源需求：用户找到 UE5.7 的 Amara（01C）AI agent 插件——文本提示生成完整 3D 交互世界、所有内容可编辑、甚至为 3D 角色绑定骨骼并制作动画。由于 Amara v2 处于排队内测无法获取权限，用户计划让 Codex 开发**本地平替插件**，并由 Gemini 做了初步功能拆解。本包是 Opus 对该拆解方案的深度评审，以及给 Codex 的修正版开发任务书。

## 一句话结论

Gemini 拆解抓对了三大支柱方向，但**整套实现路径在重复造轮子**：本项目 `amara-research/docs/ue5-ai-mcp/` 已经验证了 UE5.8 官方 MCP 工具栈（296 个工具）和五层生产治理架构，Amara 平替应当作为**编排层叠加在现有 MCP 之上**，而不是另起一套 UE Python Remote Execution + Editor Utility Widget 的平行栈。同时拆解方案存在四个必须修正的硬伤，并漏掉了用户最看重的「绑定+动画」头牌能力。详见 [02-opus-review.md](02-opus-review.md)。

> **后续 Opus 接手请先读 [HANDOFF.md](HANDOFF.md)** —— 一读即知现状、已锁决策、红线与你该干嘛，无需人工交接。

## 文档索引

| 文件 | 用途 | 读者 |
| --- | --- | --- |
| [01-amara-baseline-and-scope.md](01-amara-baseline-and-scope.md) | Amara 真实能力基线 + 本地平替能/不能做什么的诚实界定 | 决策者 / Codex |
| [02-opus-review.md](02-opus-review.md) | **核心评审**：Gemini 拆解的肯定项、四大缺陷、漏项，逐条映射现有基建 | 决策者 / Codex |
| [03-codex-dev-spec.md](03-codex-dev-spec.md) | **工程包**：给 Codex 的修正版可落地开发规格，Phase A–E | Codex |
| [04-amara-deep-dive-and-ue-ai-mechanism.md](04-amara-deep-dive-and-ue-ai-mechanism.md) | **功能深挖 + 机制澄清**：Amara 完整功能集、UE5.7/5.8 AI 集成机制（一手招聘帖证据）、GitHub 插件清单、扩展愿望可行性 | 决策者 / Codex |
| [05-vision-knowledge-base-and-roadmap.md](05-vision-knowledge-base-and-roadmap.md) | **战略升级**：玩具→生产力定位、技法知识库（RAG）层设计、国漫成本/质量诚实判断、升级路线图 M1–M5 | 决策者 / Codex |
| [06-film-vs-world-and-skill-mountain.md](06-film-vs-world-and-skill-mountain.md) | **关键范围判断**：影视镜头≠可交互世界（范围收窄一个量级）、技能山的执行半(AI塌缩)/判断半(留人)、shot-scoped assembly | 决策者 / Codex |
| [v1/PRD-v1.md](v1/PRD-v1.md) | **V1 PRD（单一事实源）**：范围 IN/OUT、FR+验收、NFR、架构、数据 schema、Opus 八闸门 | 决策者 / Codex |
| [v1/TASK-BACKLOG-v1.md](v1/TASK-BACKLOG-v1.md) | **V1 开发任务清单**：Codex 自驱动 runbook + Epic E0–E8 / T01–T27，每任务含验收/依赖/DoD | Codex |

## 与现有知识库的关系

本包**不重复**已有内容，而是引用复用：

- MCP 工具栈与边界：`amara-research/docs/ue5-ai-mcp/toolset-field-guide.md`
- MCP 操作手册：`amara-research/docs/ue5-ai-mcp/mcp-operations.md`
- 五层生产治理架构 + 资产智能层：`amara-research/docs/ue5-ai-mcp/opus-production-feasibility-review.md`
- Niagara/AI-UE 控制层外部参考：`amara-research/docs/ue5-ai-mcp/github-niagara-particle-flow-research.md`

## 给 Codex 的最短路径（V1 开发）

1. 读 [v1/PRD-v1.md](v1/PRD-v1.md)：V1 单一事实源，范围 IN/OUT 与红线、八闸门验收。
2. 按 [v1/TASK-BACKLOG-v1.md](v1/TASK-BACKLOG-v1.md) 的「自驱动运行手册 + Epic E0→E8」逐个 Task 突破（TDD、治理内建、遇阻写 blocker report 不黑箱）。
3. 背景与判断依据：四大硬伤见 [02](02-opus-review.md)，机制见 [04](04-amara-deep-dive-and-ue-ai-mechanism.md)，范围收窄（造镜头≠造世界）见 [06](06-film-vs-world-and-skill-mountain.md)。
4. 所有 UE 写操作遵守治理：`/Game/AI_Drafts/` 作用域、dry-run→execute、每轮 manifest、截图证据、保护资产清单。

> [03-codex-dev-spec.md](03-codex-dev-spec.md) 的 Phase A–E 是早期规格，已被 v1/ PRD+Backlog 收口取代；如有冲突以 v1/ 为准。
