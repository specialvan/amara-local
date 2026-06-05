# Opus Review Brief

日期：2026-06-05

本文件给 Opus 后续评审使用。评审目标不是“同不同意选型”，而是找出调研包中证据不足、推理跳跃、商业/安全/工程边界遗漏的位置。

## 1. 高风险审查点

| 审查点 | 应抓的问题 |
| --- | --- |
| Evidence inflation | 是否把 README/docs claim 写成 E4/E5 实测 |
| Tool count bias | 是否把 296/305/359/513/约 1.4k 这类数量当作质量 |
| Backend confusion | 是否混淆 editor-control MCP 和 context/query MCP |
| License ambiguity | BUSL、PolyForm Noncommercial、商业 license、API key 是否写清 |
| Escape hatch | raw Python、console、filesystem、project settings 是否被默认禁用 |
| Write safety | 是否所有写入仍受 `/Game/AI_Drafts/`、protected assets、manifest、rollback 约束 |
| UE version gap | UE5.7 插件是否被误判为 UE5.8 可用 |
| Source-control claims | source-control aware 是否只是公开宣称，还是本地实测 |
| Network exposure | 本地 server 是否仅 loopback，auth/CORS 是否足够 |

## 2. 对每个方案的复核问题

### UE5.8 official MCP

- 本地 296 tools 是哪次 inventory 得出？是否可重跑？
- 推荐 toolset 是否覆盖当前 cinematic V1 的最小闭环？
- `load_toolset` SSE-by-id 是否在 `mcp_client.py` 测过异常路径？
- Niagara `SetSystemData` 当前是否只是参数字符串占位，是否真能改目标 user variable？

### VibeUE

- API key 校验会不会外发项目/资产上下文？
- `execute_python_code` 如何在 adapter 层禁用或审批？
- 31 services / 1049 methods 是否来自 README，还是本地 introspection？
- Niagara scratch pad 对国漫 FX 模板是真需求还是范围蔓延？

### StraySpark

- 359 tools、scope gates、dry-run preview 是否来自公开页，还是 license 后文档？
- closed-loop PIE / source-control aware 是否有可运行 demo？
- 商业条款、价格、离线可用性是否明确？
- 没有 license 前，是否只把它当 safety concept reference？

### Monolith

- 端口 9316 是否监听 LAN？防火墙/配置如何收紧？
- 29 tools / 约 1.4k actions 的 namespace dispatch 是否有 schema 可 machine-read？README body 与 GitHub About/title 的 action count 差异是否已用 inventory 解释？
- UE5.8 是否兼容，还是只证明 UE5.7+？
- Niagara HLSL direct-edit 是否越过 V1 模板边界？

### UE-MCP

- BUSL 1.1 与当前商业动漫生产目标是否冲突？
- YAML flow rollback/hooks 能否映射到 `OperationPlan`，还是会形成第二套计划系统？
- `npx ue-mcp init` 是否会修改项目插件/配置，是否只在副本工程运行？

### kvick-games / chongdashu

- 是否只是历史参考，避免被误纳入候选后端？
- 若引用其架构，是否说明 WIP/experimental 和能力缺口？

### unreal-api-mcp / gdep

- 是否明确它们不控制 editor、不执行 UE 写操作？
- license 是否允许当前使用？
- gdep 对 Blueprint/asset binary 的 confidence tier 是否被保留？

## 3. PRD 修改审核

任何 PRD 修改都应满足：

- 不把未实测社区后端写成 V1 DoD。
- FR-6 改成 backend abstraction，但默认 backend 仍是 official UE5.8 MCP。
- 新增 backend inventory gate，但不要求 V1 一次支持所有后端。
- context MCP 进入“辅助检索/验证层”，不进入 UE execute backend。
- 所有 execute 继续走 dry-run、manifest、screenshot、rollback、blocker report。

## 4. 最小可接受下一步

Opus 可以要求下一轮 Codex 交付：

1. `outputs/mcp-backends/official_ue58_mcp/inventory.json` 的可重跑生成脚本。
2. `amara-local/src/amara_local/backends/` 的最小 interface 草案。
3. VibeUE 或 Monolith 二选一，在副本工程完成 read-only probe。
4. PRD FR-6 / G9-G11 草案，不改 V1 execute 范围。
