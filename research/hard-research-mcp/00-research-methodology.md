# Research Methodology

日期：2026-06-05

本包的目标不是“证明某个 MCP 很强”，而是把每条方案判断拆成可复核的 claim、source、confidence、fit-gap 和后续 spike。Opus 后续评审应按本文件抓错漏。

## 1. Claim 等级

| 等级 | 名称 | 可写成什么 | 不可写成什么 |
| --- | --- | --- | --- |
| E0 | 未证实传闻 | “待确认 claim” | 不得写成事实 |
| E1 | Primary source claim | 官方 docs、项目 README、license、release、源码写明 | 不可写成已在本机可用 |
| E2 | Static source inspection | 源码/配置静态审查显示接口存在 | 不可写成已可运行 |
| E3 | Local read-only probe | 副本工程只读 probe 通过，有命令/输出/路径 | 不可写成写入安全已验证 |
| E4 | Controlled write probe | dry-run + execute + manifest + screenshot 通过 | 不可写成生产默认可用 |
| E5 | Repeatable closed loop | 多次复验 + rollback + failure injection 通过 | 可作为默认能力候选 |

最低要求：

- 进入 `README.md` 结论区的 claim 至少需要 E1。
- 进入 PRD 验收闸门的 claim 必须 E4；默认能力候选必须 E5。
- 商业/license、安全、联网、写资产能力必须单独标注 evidence level。

## 2. 引用格式

每个方案文件必须用表格列出：

| Claim | Source | Level | Confidence | Notes |
| --- | --- | --- | --- | --- |

`Source` 可以是本地路径或 URL。本地路径必须可从仓库根目录打开。URL 必须是 primary source 优先。

## 3. 禁止误写规则

- 不把 README 宣称写成“本项目已验证”。
- 不把 action count / tool count 写成质量指标，只能写成复杂度/发现成本指标。
- 不把 raw Python / console / project settings 类 escape hatch 放进自动 execute。
- 不把 license-locked 文档的目录标题扩展成 API 事实。
- 不把 UE5.7 插件默认推定兼容 UE5.8。
- 不把 context MCP（API 查询、项目分析）和 editor-control MCP 混为同类后端。

## 4. Fit-Gap 维度

| 维度 | 解释 |
| --- | --- |
| OperationPlan fit | 是否能映射到 `amara_local` 的 canonical operation，而不是让 agent 自由调用 |
| Safety fit | 是否能区分 read / scene write / asset write / destructive / escape hatch |
| Evidence fit | 是否能把 tool calls、截图、日志、失败写入 manifest |
| Cinematic fit | Sequencer、Niagara、ControlRig、MRQ、camera、viewport/screenshot 支持 |
| Knowledge fit | 是否能支持 skill/RAG/API/project context，而不污染执行后端 |
| License fit | 是否允许当前商业/本地生产方向 |
| Operational fit | 安装、端口、auth、跨 session、editor restart、CI/headless 可维护性 |

## 5. Opus 复核策略

Opus 评审不要只看“选型结论”，应逐条问：

- 这条 claim 的 source 是 E3/E4/E5 本地验证，还是 E1 primary claim？
- 是否把公开宣称误写成实测？
- 是否忽略 license/commercial 限制？
- 是否绕过 `/Game/AI_Drafts/` 与 manifest/rollback？
- 是否把 tool count 当作能力质量？
- 是否说明了 stop condition？
