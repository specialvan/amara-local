# Hard Research MCP Package

日期：2026-06-05

本包补齐 `amara_local` / UE5 MCP 方向的社区横向调研。它不是实现包；它是把“只围绕 UE5.8 官方 MCP 往前写”的风险摊开，并给出可验证的替代/互补方案。

## 结论先行

当前 V1 PRD 的问题不是方向错，而是输入面太窄：它把 UE5.8 官方 MCP 当成唯一执行后端，治理边界做得不错，但没有吸收社区已经形成的几类成熟模式：

- **工具洪泛 vs 命名空间分发**：官方 UE5.8 本地盘点曾扩展到 296 个 tools；StraySpark 公开文档写 359 tools；UE-MCP 写 513+ actions；Monolith README body 写 1389 actions、GitHub About/title 当前写 1,387 actions，但只暴露 29 个 MCP tools。工具数量不是核心，核心是如何让 agent 能发现、选择、约束这些能力。
- **Python-first 服务层**：VibeUE 只暴露 10 个 MCP tools，但背后有 31 个 UE Python API services、1049 个方法、34 个 lazy-loaded skills。它对 `amara_local` 最有价值的不是“更多工具”，而是“服务层 + skill packs + always discover first”的产品化方式。
- **生产安全包络**：StraySpark 的公开页强调 preset、scope gate、dry-run preview、source-control aware、structured errors、auth/CORS；这正好击中 `amara_local` 后续写 UE 资产的风险点，但其详细文档/产品本体需要 license 才能验证。
- **离线知识 MCP**：unreal-api-mcp 和 gdep 不控制编辑器，却能显著降低 UE API/项目结构幻觉。它们应该进入 `amara_local` 的“上下文层”，而不是和编辑器控制 MCP 混为一谈。

推荐路线：**保留 UE5.8 官方 MCP 作为当前默认后端，但把 `amara_local` 改成多后端能力模型**。短期不追“全量工具数”，而是新增 backend inventory / capability map，把 VibeUE、Monolith、UE-MCP、StraySpark 等统一映射到 `OperationPlan` 的受控操作语义。

## 包内文件

- [00-research-methodology.md](00-research-methodology.md)：证据等级、claim 写法、调研边界和禁止误写规则。
- [01-community-map.md](01-community-map.md)：UE5 MCP 社区方案地图、来源和关键事实。
- [02-amara-fit-gap.md](02-amara-fit-gap.md)：各方案对 `amara_local` 的契合点、风险和取舍。
- [03-adoption-roadmap.md](03-adoption-roadmap.md)：建议的三阶段验证/接入路线。
- [04-selection-scorecard.md](04-selection-scorecard.md)：后端/上下文层方案的加权评分框架。
- [05-opus-review-brief.md](05-opus-review-brief.md)：给 Opus 后续评审用的抓错漏清单。
- [backends/official_ue58_mcp.md](backends/official_ue58_mcp.md)：UE5.8 official MCP / ToolsetRegistry 本地基线。
- [backends/vibeue.md](backends/vibeue.md)：VibeUE Python-first 服务层、skills、能力漂移和安全边界。
- [backends/strayspark.md](backends/strayspark.md)：StraySpark public claims、license-locked unknowns、采购/安全 spike。
- [backends/monolith_ue_mcp.md](backends/monolith_ue_mcp.md)：Monolith 与 db-lyon/UE-MCP 架构、许可、适配取舍。
- [backends/early_bridges_context_mcp.md](backends/early_bridges_context_mcp.md)：kvick/chongdashu 早期桥与 unreal-api-mcp/gdep 上下文层。
- [source-registry.md](source-registry.md)：外部来源、GitHub 元数据和调研边界。
- [backend_inventory.schema.json](backend_inventory.schema.json)：后续实测每个 MCP backend 时使用的统一证据 schema。
- [claim-register.schema.json](claim-register.schema.json)：把方案结论拆成可追踪 claim 的统一 schema。
- [claim-register.seed.json](claim-register.seed.json)：本轮核心 claim 的初始登记，供 Opus 逐条复核。
- [reviews/opus/review-template.md](reviews/opus/review-template.md)：Opus 评审本 research 包时可直接填写的模板。
- [reviews/opus/review-template.md](reviews/opus/review-template.md)：Opus 后续审查模板。

## 对现有 PRD 的直接修正建议

`UE-AMARA/opus-research/v1/PRD-v1.md` 应增加一个前置调研闸门：

1. V1 继续只承诺 `src/amara_local/` 的安全 dry-run/manifest/rollback。
2. FR-6 从“UE5.8 MCP 客户端”升级为“UE 控制后端抽象”，默认 backend 为 `official_ue58_mcp`。
3. 新增 `backend_inventory.json` 证据：记录每个候选 backend 的 endpoint、tool/action count、读写分类、安全控制、实测结果。
4. 未实测或 license-locked 的社区工具不得写进 DoD，只能写进风险/候选路线。
