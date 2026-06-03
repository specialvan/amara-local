# Handoff: UE5.8 AI/MCP 辅助影视创作

更新时间：2026-06-03 19:40 +08:00

本文给后续 agent 接手使用。当前工作不是“文档完成”状态，真正目标仍是：在 UE5.8 中通过 MCP/toolset 让 AI 辅助完成一个影视创作 PoC，并产出可验证的草稿镜头或 preview render。

## 1. 接手结论

- UE5.8 已安装：`G:\SteamLibrary\UE_5.8`
- UE5.8 的 `ModelContextProtocol` 插件已本机源码验证，可启动 streamable HTTP MCP server。
- MCP 默认路径是 `/mcp`，默认端口源码里是 `8000`，但本机 `8000` 已被 `G:\grok` 的 Python/granian 占用。
- 当前可用 MCP 探针工程：`D:\workspace\ue5-niagara\research\UE58McpProbe\UE58McpProbe.uproject`
- 当前探针 MCP URL：`http://127.0.0.1:8585/mcp`
- 当前探针 UE 进程曾验证为 `UnrealEditor.exe` PID `37084`，接手时必须重新查端口和进程。
- 原始 MetaHumans 项目没有被改动：`D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject`
- UE5.8 PoC 副本已准备：`D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`
- PoC 副本 `EngineAssociation` 已改为 `5.8`，并启用了 MCP、AllToolsets、Sequencer、Niagara、MRQ、Python 相关插件。

## 2. 必守边界

- 不要直接修改原始 MetaHumans 项目。
- AI 生成或写入的 UE 资产只放到 `/Game/AI_Drafts/`。
- 不覆盖 `MetaHumanSample_Sequence` 或其他原始 sample 资产。
- Phase 0 只读盘点完成前，不调用创建、移动、删除、保存、渲染类写操作。
- 生产资产保存、正式 MRQ 渲染、覆盖已有资产前，需要用户明确确认。
- Codex 当前会话通常不会热加载刚加入的 MCP server；配置变更后，新 agent 最好开新 Codex 会话。

## 3. 已完成工作

### 3.1 UE5.8 MCP 源码定位

关键源码位置：

```text
G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ModelContextProtocol\Source\ModelContextProtocol\Public\ModelContextProtocol.h
G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ModelContextProtocol\Source\ModelContextProtocolEngine\Private\ModelContextProtocolSettings.cpp
G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ModelContextProtocol\Source\ModelContextProtocol\Private\ModelContextProtocolServer.cpp
G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ToolsetRegistry\Source\ToolsetRegistry\Public\ToolsetRegistry\ToolsetDefinition.h
```

已确认事实：

- 协议版本：`2025-11-25`
- 启动参数：`-StartModelContextProtocolServer`
- 端口参数：`-ModelContextProtocolPort=<port>`
- 对外 HTTP route：`POST /mcp`、`GET /mcp`、`DELETE /mcp`
- Toolset 暴露依赖 UE 反射和 metadata：`meta=(AICallable)`、`meta=(AIIgnore)`

### 3.2 MCP 探针已验证

已验证握手：

- `initialize` 返回 HTTP `200`
- 返回 `Mcp-Session-Id`
- `notifications/initialized` 返回 HTTP `202`
- 初始 `tools/list` 只出现延迟加载三件套：`list_toolsets`、`describe_toolset`、`load_toolset`

已验证影视相关 toolset 数量：

```text
SequencerTools: 140
SequencerKeyframingTools: 22
SequencerControlRigTools: 72
NiagaraToolset_System: 41
NiagaraToolset_Component: 4
SlateInspectorToolset: 14
AssetTools: 16
ActorTools: 16
SceneTools: 12
EditorAppToolset: 17
```

注意：`load_toolset` 可能先返回 SSE 事件 `notifications/tools/list_changed`，后面才返回带请求 `id` 的结果。脚本必须按 JSON-RPC `id` 取结果，不能只读第一条 `data:`。

### 3.3 只读盘点脚本已验证

脚本：

```text
D:\workspace\ue5-niagara\research\scripts\Invoke-Ue58McpPhase0Inventory.ps1
```

默认输出：

```text
D:\workspace\ue5-niagara\research\docs\ue5-ai-mcp\reports\phase0-inventory.latest.json
```

探针工程最新盘点结果：

- protocol：`2025-11-25`
- current level：`/Temp/Untitled_1`
- actor count：`138`
- asset count：`0`

`asset count = 0` 是预期结果，因为 `UE58McpProbe` 是空探针工程；它只证明 MCP 和盘点脚本可用，不代表 MetaHumans 项目状态。

### 3.4 MetaHumans UE5.8 PoC 副本已准备

准备脚本：

```text
D:\workspace\ue5-niagara\research\scripts\Prepare-Ue58MetaHumansPoc.ps1
```

原项目：

```text
D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject
```

PoC 副本：

```text
D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject
```

副本状态：

- `EngineAssociation = "5.8"`
- 存在 `.codex\config.toml`
- MCP URL 写入为 `http://127.0.0.1:8585/mcp`
- 内容目录存在，`Content\MetaHumans\Ada\BP_Ada.uasset` 已确认存在
- 复制时排除了 `Binaries`、`DerivedDataCache`、`Intermediate`、`Saved`

副本已启用插件：

```text
ModelContextProtocol
AllToolsets
SequencerAnimMixerToolset
NiagaraMRQ
PythonScriptPlugin
SequencerScripting
MovieRenderPipeline
```

原始 MetaHumans sample 自带插件也保留，包括 `RigLogic`、`HairStrands`、`LiveLink`、`LiveLinkControlRig` 等。

## 4. 接手后先执行

### 4.1 检查当前 8585 是否仍是 UE

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object { $_.LocalPort -eq 8585 } |
  Select-Object LocalAddress,LocalPort,OwningProcess,
    @{Name='Process';Expression={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}
```

如果 8585 仍是探针工程，而你要启动 MetaHumans 副本，建议用 `8586`，避免两个 UE MCP server 冲突。

### 4.2 启动 MetaHumans UE5.8 PoC 副本

```powershell
$exe = 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$uproject = 'D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject'

Start-Process -FilePath $exe -ArgumentList @(
  "`"$uproject`"",
  '-NoSplash',
  '-StartModelContextProtocolServer',
  '-ModelContextProtocolPort=8586',
  '-EnablePlugins=ModelContextProtocol,AllToolsets,SequencerAnimMixerToolset,MovieRenderPipeline,NiagaraMRQ,PythonScriptPlugin,SequencerScripting'
)
```

如果选择 `8586`，后续命令和 Codex MCP 配置都要改成：

```text
http://127.0.0.1:8586/mcp
```

### 4.3 跑 MetaHumans Phase 0 只读盘点

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Invoke-Ue58McpPhase0Inventory.ps1 `
  -Uri 'http://127.0.0.1:8586/mcp' `
  -OutPath 'docs/ue5-ai-mcp/reports/metahumans-phase0.json' `
  -AssetLimit 200 `
  -ActorLimit 200
```

盘点后重点确认：

- 当前 level/map
- `/Game/MetaHumans/Ada/BP_Ada` 或同类 Blueprint/SkeletalMesh 是否能被 `AssetTools.find_assets` 找到
- LevelSequence 和 MRQ preset 是否存在
- 当前场景有没有已经放置的 MetaHuman actor
- Slate 窗口和 editor camera 是否可读

## 5. 推荐下一步开发顺序

1. 启动 `MetaHumans_UE58_AI_PoC`，端口建议 `8586`。
2. 更新 Codex MCP 指向当前活跃 UE MCP server，并新开 Codex 会话加载工具命名空间。
3. 对 MetaHumans 副本跑 Phase 0 只读盘点，生成 `reports/metahumans-phase0.json`。
4. 根据盘点结果决定：复用已有 map/sequence，还是在 `/Game/AI_Drafts/` 新建草稿 map/sequence。
5. 创建 `/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s`，做 5 秒 camera push-in。
6. 创建或复制 `/Game/AI_Drafts/Niagara/NS_AI_MangaImpact`，放入镜头背景或角色侧后方。
7. 用 SlateInspector 和 EditorAppToolset 截图验证 Sequencer/viewport。
8. 做低成本 MRQ preview render，输出到草稿目录。

不要在第 3 步前进入写操作。

## 6. 可复用文件

```text
docs/ue5-ai-mcp/README.md
docs/ue5-ai-mcp/source-deep-dive.md
docs/ue5-ai-mcp/mcp-operations.md
docs/ue5-ai-mcp/toolset-field-guide.md
docs/ue5-ai-mcp/cinematic-poc-plan.md
docs/ue5-ai-mcp/handoff.md
docs/ue5-ai-mcp/reports/phase0-inventory.latest.json
scripts/Invoke-Ue58McpPhase0Inventory.ps1
scripts/Prepare-Ue58MetaHumansPoc.ps1
UE58McpProbe/UE58McpProbe.uproject
```

## 7. 当前未完成

- MetaHumans UE5.8 PoC 副本尚未通过 MCP 跑 Phase 0 盘点。
- 尚未创建 `/Game/AI_Drafts/` 草稿资产。
- 尚未完成 5 秒 Sequencer 镜头。
- 尚未完成 Niagara 漫画冲击特效。
- 尚未完成 MRQ preview render。

因此，后续 agent 不应把当前目标标记为完成。当前状态是“源码/MCP/脚本/副本准备完成，等待进入 MetaHumans 副本的只读盘点和 PoC 写入阶段”。
