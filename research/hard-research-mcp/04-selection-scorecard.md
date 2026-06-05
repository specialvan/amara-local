# Selection Scorecard

日期：2026-06-05

本评分表用于比较 UE MCP editor-control backend 与 read-only context MCP。分数只是决策辅助，不替代证据链。

## 1. Editor-Control Backend 权重

| 维度 | 权重 | 5 分标准 | 1 分标准 |
| --- | ---: | --- | --- |
| Safety and governance | 25 | 原生 read/write/destructive 分类、dry-run、rollback、source-control、scope guard | 只有 raw Python/console，无法分类写操作 |
| Cinematic coverage | 20 | Sequencer、Niagara、ControlRig、camera、screenshot/logs 都有结构化 API | 只支持 actor transform / basic scene |
| OperationPlan compatibility | 15 | 能稳定映射 canonical operations，schema 可发现 | 只能自然语言/任意脚本执行 |
| Evidence and observability | 15 | tool call/result/error/screenshot/log 可落 manifest | 只有文本成功/失败 |
| Integration friction | 10 | 安装可自动化、端口/auth 明确、可副本工程验证 | 安装侵入、版本不明、易污染项目 |
| License/commercial fit | 10 | 明确允许当前用途 | 商业/生产使用不明或受限 |
| Agent ergonomics | 5 | discover/guide/namespace/preset 控制工具洪泛 | 直接暴露数百工具无分层 |

## 2. Context Layer MCP 权重

| 维度 | 权重 | 5 分标准 | 1 分标准 |
| --- | ---: | --- | --- |
| Accuracy grounding | 30 | 版本化 UE API / 项目源码 / 资产索引，有置信等级 | 只做通用搜索 |
| Non-invasive | 20 | 只读，不连接 editor 写资产 | 有写工程/执行脚本能力 |
| PRD usefulness | 20 | 能直接降低 UE API、Blueprint、GAS、BT/ST、Niagara 幻觉 | 与 cinematic pipeline 无关 |
| Local/private fit | 15 | 可本地运行，不外发项目资产 | 默认云端或联网不可控 |
| Integration friction | 10 | agent MCP 配置简单，输出结构化 | 安装复杂、输出不可解析 |
| License fit | 5 | 允许当前用途 | 限制不清 |

## 3. 初始非实测评分

这些分数基于 E1 primary source claim 与本地代码阅读，不是最终选型。

| 方案 | 类型 | 初始建议 | 关键条件 |
| --- | --- | --- | --- |
| UE5.8 official MCP | editor-control | 默认后端 | 需要补 backend inventory 和 adapter |
| VibeUE | editor-control / service layer | 候选 spike | API key、raw Python、安全门控必须审计 |
| Monolith | editor-control / offline query | 候选 spike | UE5.8 兼容和端口安全必须实测 |
| StraySpark | editor-control | 安全参考，license 后 spike | locked docs 和商业条款先厘清 |
| UE-MCP | editor-control | 非商业 PoC 候选 | BUSL/commercial license 是硬门槛 |
| kvick-games UnrealMCP | editor-control | research only | WIP，能力覆盖不足 |
| chongdashu unreal-mcp | editor-control | research only | experimental，历史参考 |
| unreal-api-mcp | context layer | 候选上下文 MCP | PolyForm Noncommercial / 商业使用需确认 |
| gdep | context layer | 候选项目分析 MCP | 二进制资产分析要看 confidence tier |

## 4. Pass/Fail Gate

任何 editor-control backend 进入 execute 路径前必须全过：

- 可以输出 `backend_inventory.json`。
- 可以分类每个 operation 的安全等级。
- 可以证明写路径被限制到 `/Game/AI_Drafts/`。
- 可以把 tool call / result / error / screenshot 写入 manifest。
- 可以在副本工程完成 read-only probe。
- license 与当前用途不冲突。
- raw Python / console / destructive action 默认禁用。
