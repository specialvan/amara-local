# UE5 MCP 社区方案地图

日期：2026-06-05

## 0. 本地基线

本仓库已有 `amara-research/docs/ue5-ai-mcp/`，重点是 UE5.8 官方/实验 MCP：

- `ModelContextProtocol` + `ToolsetRegistry` + `Toolsets` 三层。
- 初始 `tools/list` 只有 `list_toolsets` / `describe_toolset` / `load_toolset`。
- 本地文档记录：加载影视相关 toolset 后，单 session 扩展到 296 个 MCP tools。
- 已重点覆盖 Sequencer、Keyframing、ControlRig、Niagara System/Component、SlateInspector、Asset/Scene/Actor/EditorApp 等。

这说明之前不是完全没有 MCP 调研，但它是 **official UE5.8-first**，没有做社区横向。

## 1. 候选方案速览

| 方案 | 类型 | 当前公开规模 | 主要价值 | 对 amara_local 的判断 |
| --- | --- | ---: | --- | --- |
| UE5.8 official MCP / ToolsetRegistry | 官方/实验内置 | 本地实测 296 tools | Sequencer/Niagara/Slate/Asset 原生反射，当前已验证 | 保留默认执行后端 |
| VibeUE | 开源 UE 插件 + MCP + Python service | 10 MCP tools, 31 services, 1049 methods, 34 skills | Python-first 服务层、skill packs、日志/资产/深研工具、Niagara scratch pad | 高价值参考；可做第二后端 spike |
| StraySpark Unreal MCP Server | 商业 UE 插件 | 359 tools, 50+ categories | 生产安全、preset/scope/dry-run/source-control/PIE | 高价值安全参考；需 license 后验证 |
| UE-MCP (`db-lyon/ue-mcp`) | Node MCP + C++ bridge | 21 category tools, 513+ actions | 自动部署、flow engine、rollback/hooks、广域 UE 能力 | 候选后端；license 与 UE5.8 兼容需确认 |
| Monolith | Native C++ UE plugin | 29 tools, README body 1389 actions / GitHub About-title 1,387 actions, 25 namespaces | 命名空间分发、离线 index、Niagara HLSL、reflection/risk/network | 很契合“少 MCP tools + 多 action”模式 |
| `chongdashu/unreal-mcp` | 早期 C++ plugin + Python MCP | 实验 | Blueprint/Actor/Editor 基础桥 | 历史参考，不宜作为主后端 |
| `kvick-games/UnrealMCP` | 早期 C++ plugin + Python client | WIP | TCP server、基础 scene/python/material | 历史参考；作者明确 WIP |
| `Codeturion/unreal-api-mcp` | 离线 UE API 文档 MCP | 5 tools, UE API DB | 函数签名/include/deprecation 防幻觉 | 应接入上下文层 |
| gdep | 代码/资产分析 MCP | 30 tools | C++/Blueprint/GAS/BT/ST/ABP 分析、impact/risk | 应接入项目结构层 |

## 2. 重点方案

### VibeUE

VibeUE 把 MCP 工具数控制得很少，用 `discover_python_*`、`execute_python_code`、`manage_skills`、`manage_asset`、`read_logs`、`terrain_data`、`deep_research` 等工具统一进入 UE Python 服务层。公开 README 写明：

- UE 5.7+。
- 10 个 MCP tools。
- 31 个 Python API services / 1049 methods。
- 34 个 lazy-loaded skill packs。
- 支持 Blueprint、Materials、Widgets、Landscape、Animation、Niagara system/emitter/scratch-pad、StateTree、MetaSound、Viewport、Screenshot、Project Settings 等。
- 需要 VibeUE API key；MCP server 启动时会校验 key。

对 `amara_local` 的启发：

- `manage_skills(action="load")` 模式适合把“墨迹攻击/推镜/国漫 FX”等技法做成可懒加载技能包。
- `manage_asset` 的“先 search 再 open/save/move”的统一资产门面，比让 agent 直接猜 `EditorAssetLibrary` 更稳。
- `read_logs` 和 screenshot 服务非常适合做失败定位和视觉证据。
- 风险是 `execute_python_code` 太强，必须被 `OperationPlan` + safety gate 包住，不能作为生产自由入口。

### StraySpark Unreal MCP Server

公开 Getting Started 页写明：

- UE 5.7，Windows/macOS/Linux。
- `UnrealMCPServer/` 插件复制进 `Plugins/`，预编译 binary，无需 build。
- 自动启动 HTTP endpoint：`http://localhost:13579/mcp`。
- 启动日志样例包含 `Registered 359 tools (preset: Full)` 和 `MCP server ready with 359 tools on port 13579`。
- 默认 CORS 只接受 localhost / 127.0.0.1；auth token 可选开启。
- 支持 Claude Code、Claude Desktop、Cursor、VS Code、Windsurf、Antigravity、OpenCode。

公开总览页还写到 v3.0 特性：closed-loop PIE control、source-control aware、runtime debug、test authoring、MetaSound parity、MetaHumans、Modeling、Material Layers、Chaos、Read/Scene/Destructive scope gates、multi-call transactions、dry-run previews、structured errors with did-you-mean。

对 `amara_local` 的启发：

- `Read / Scene / Destructive` scope gate 很适合转成本项目 backend capability 分类。
- `preset` 是解决 300+ tools 上下文污染的实际产品机制。
- source-control aware + dry-run preview 是 `manifest/rollback` 的上位能力。
- 但详细 docs/API locked，需要购买/试用后才可写成实测结论。

### UE-MCP (`db-lyon/ue-mcp`)

公开 README 写明：

- `npx ue-mcp init` 自动找 `.uproject`、选择工具分类、部署 C++ bridge、启用 UE plugins、配置 MCP client。
- TypeScript/Node MCP server 通过 WebSocket JSON-RPC 连接 Unreal Editor 内 C++ bridge。
- 21 category tools / 513+ actions。
- 覆盖 Blueprints、materials、levels、actors、animation、VFX、landscape、PCG、foliage、audio、UI、physics、navigation、AI、GAS、networking、sequencer、build pipeline、logs、reflection。
- 支持 Windows UE 5.4-5.7，Linux UE 5.6+。
- 许可证是 BUSL 1.1，商业使用需要商业 license。

对 `amara_local` 的启发：

- YAML flow engine / rollback / hooks 是 `OperationPlan` 的强参照。
- 自动部署和 client 配置可以作为 `amara-research/scripts/` 后续自动化目标。
- license 是严肃门槛，不能未经确认纳入商业主线。

### Monolith

公开 README 写明：

- UE 5.7+，MIT，native C++，zero Python dependency。
- 29 MCP tools，但通过 namespace-dispatch 暴露大量 actions：README body 写 1389 actions / 25 namespaces；GitHub About/title 当前写 1,387 actions。
- 覆盖 Blueprints、Materials、Animation、Niagara、Mesh、UI/CommonUI、AI、GAS、Logic Driver、ComboGraph、Audio、Editor、Engine source search、Project asset search、INI config、Level Sequences、reflection/risk/network/pipeline。
- 新版本强调 Niagara HLSL direct-editing、ParameterMap bridge、Niagara search/discovery。
- 提供 `monolith_proxy.exe` 和 `monolith_query.exe`，支持 editor restart 后保持 AI session。
- 安全警告：本地 HTTP server 端口 9316 可能监听所有网络接口，需要防火墙或关闭 server。

对 `amara_local` 的启发：

- “29 tools + discover/guide + namespace action”比直接暴露 1000+ tools 更适合 agent。
- 离线 `monolith_query.exe` 说明“编辑器控制”和“项目/引擎索引”可以拆开。
- Niagara HLSL/ParameterMap 能力对国漫 FX 模板有潜力，但必须先在副本工程实测。

### kvick-games / chongdashu

两者都是社区早期 Unreal MCP 桥的代表：

- `kvick-games/UnrealMCP`：作者明确 VERY WIP；UE 5.5；TCP server + JSON command + Python companion；目前偏 scene/python/material，Niagara/Blueprint/asset tools 在 roadmap。
- `chongdashu/unreal-mcp`：UE 5.5+，Python 3.12+，C++ plugin + Python FastMCP server；覆盖 Actor、Blueprint、Blueprint graph、Editor control；实验状态，生产不推荐。

对 `amara_local` 的启发主要是“早期桥接形态”和安装/通信模型，不适合作为当前主路线。

### unreal-api-mcp / gdep

这两个不是 UE Editor control 后端，但应被纳入 `amara_local` 的 agent 上下文：

- `unreal-api-mcp`：按 UE version 提供 SQLite API 数据库，工具包括 search API、函数签名、include path、class reference、deprecated warning；覆盖 UE 5.7 DB 中 10k+ classes、23k+ functions、66k+ properties 等。
- gdep：扫描 UE5/Unity/Axmol 项目，MCP 提供 30 个工具，覆盖 project context、impact/risk、C++->Blueprint flow、GAS、BehaviorTree、StateTree、Animation、Blueprint mapping、unused assets；强调 warm scan <0.5s。

对 `amara_local` 的价值：

- 减少写 UE API / C++ 插件时的幻觉。
- 给 `OperationPlan` 增加“影响面/依赖/项目结构”证据。
- 不直接越过 `/Game/AI_Drafts/` 安全边界。

## 3. 关于“305 个工具”

本轮没有找到稳定公开来源指向“305 tools”这个固定数。当前可核验数字如下：

- 本仓库本地 UE5.8 official MCP 文档：加载推荐 toolset 后 296 tools。
- StraySpark 公开文档：359 tools。
- UE-MCP README：513+ actions。
- Monolith README：README body 1389 actions / 29 MCP tools；GitHub About/title 当前写 1,387 actions。
- VibeUE README：10 MCP tools / 1049 service methods。

判断：`305 tools` 很可能是某个 UE5.8 official session、preset、版本或社区插件旧版本的瞬时计数。后续不能用“工具数”做设计依据，必须用脚本实测每个 backend 的 tool/action inventory。
