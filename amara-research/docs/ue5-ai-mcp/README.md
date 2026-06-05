# UE5.8 AI MCP 深挖与影视创作交接

本文档集记录 `D:\workspace\ue5-niagara\research` 当前对 UE5.8 AI 插件体系的验证结果，面向后续 agent 继续开发“UE 内 AI 辅助影视创作”工作流。

## 当前事实状态

- UE5.8 安装目录：`G:\SteamLibrary\UE_5.8`
- MCP 探针工程：`D:\workspace\ue5-niagara\research\UE58McpProbe\UE58McpProbe.uproject`
- 当前 UE MCP 进程：`UnrealEditor.exe` PID `37084`
- MCP URL：`http://127.0.0.1:8585/mcp`
- `8000` 被 `G:\grok` 的 Python/granian 服务占用，所以不要默认使用 `8000`
- Codex 全局 MCP 配置：`unreal-mcp -> http://127.0.0.1:8585/mcp`
- UE5.8 MetaHumans PoC 副本已准备：`D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`
- 原始 MetaHumans 项目未改动：`D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject`

## 已验证的 MCP 能力

- `initialize` 返回 HTTP `200`
- 返回 `Mcp-Session-Id`
- 协议版本协商为 `2025-11-25`
- `notifications/initialized` 返回 HTTP `202`
- 初始 `tools/list` 返回延迟加载工具：
  - `list_toolsets`
  - `describe_toolset`
  - `load_toolset`
- 影视相关 toolset 可以通过 `describe_toolset` 读取 schema
- 核心影视 toolset 通过 `load_toolset` 后，当前会话 `tools/list` 可扩展到 296 个 MCP tools

## 文档索引

- [source-deep-dive.md](source-deep-dive.md)：文章观点到 UE5.8 本机源码的映射。
- [mcp-operations.md](mcp-operations.md)：启动、握手、`load_toolset`、Codex 连接的操作手册。
- [toolset-field-guide.md](toolset-field-guide.md)：影视 PoC 常用 toolset 的用途、读写边界和推荐调用顺序。
- [cinematic-poc-plan.md](cinematic-poc-plan.md)：AI 辅助影视创作 PoC 路线。
- [handoff.md](handoff.md)：后续 agent 快速接手清单。
- [reports/phase0-inventory.latest.json](reports/phase0-inventory.latest.json)：当前 UE MCP 探针工程的只读盘点结果。

## 可复用脚本

- `scripts/Invoke-Ue58McpPhase0Inventory.ps1`：执行 MCP 握手、加载 Phase 0 基础 toolset、只读盘点当前 level/assets/actors/open assets/editor camera/Slate windows，并写入 JSON 报告。
- `scripts/Prepare-Ue58MetaHumansPoc.ps1`：复制 MetaHumans 项目到 UE5.8 PoC 副本，排除缓存/构建目录，启用 MCP、Sequencer、Niagara、MRQ、Python 相关插件，并写入项目本地 Codex MCP 配置。

## 当前下一步

下一位 agent 应启动 `D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`，建议使用新端口 `8586`，然后运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Invoke-Ue58McpPhase0Inventory.ps1 `
  -Uri 'http://127.0.0.1:8586/mcp' `
  -OutPath 'docs/ue5-ai-mcp/reports/metahumans-phase0.json' `
  -AssetLimit 200 `
  -ActorLimit 200
```

只读盘点确认 MetaHuman、LevelSequence、MRQ preset 和当前 level 后，再进入 `/Game/AI_Drafts/` 的 Sequencer/Niagara 草稿创建阶段。

## 关键判断

UE5.8 的 AI 插件不是单个聊天入口，而是“外部 agent -> MCP server -> ToolsetRegistry -> UE 编辑器能力”的工具协议栈。对影视创作最有价值的不是让 AI 写 Python 脚本，而是让 AI 通过已注册 toolset 直接操作 Sequencer、Niagara、ControlRig、资产、场景和 Slate UI。
