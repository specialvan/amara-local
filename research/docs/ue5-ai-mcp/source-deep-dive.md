# UE5.8 AI 插件源码深挖

本文把本地文章《我拆了 UE 5.8 的 AI 插件源码，Epic 在下一盘很大的棋》的核心观点映射到当前机器上的 UE5.8 源码和运行证据。

## 1. 三层架构

文章将 UE5.8 AI 体系概括为三层：

1. `ModelContextProtocol`：MCP server/client 协议栈。
2. `ToolsetRegistry`：工具注册、schema 生成、执行分发。
3. `Toolsets`：Sequencer、Niagara、SlateInspector、GAS、UMG、Automation 等具体能力。

本机源码证据：

- `G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ModelContextProtocol\ModelContextProtocol.uplugin`
- `G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ToolsetRegistry\ToolsetRegistry.uplugin`
- `G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\Toolsets\AllToolsets\AllToolsets.uplugin`

当前 `Toolsets` 目录包含 18 个 `.uplugin`：

- `AIModuleToolset`
- `AllToolsets`
- `AnimationAssistantToolset`
- `AutomationTestToolset`
- `ConversationToolset`
- `DataflowAgent`
- `GameFeaturesToolset`
- `GameplayTagsToolset`
- `GASToolsets`
- `LiveCodingToolset`
- `MCPClientToolset`
- `NiagaraToolsets`
- `PhysicsToolsets`
- `SequencerAnimMixerToolset`
- `SlateInspectorToolset`
- `StateTreeToolset`
- `UMGToolSet`
- `WorldConditionsToolset`

## 2. MCP server 的真实路由

文章中使用了旧式说明：`POST /message` 和 `GET /sse`。当前 UE5.8 安装实际采用同一个 `/mcp` 路径：

- `POST /mcp`：JSON-RPC 请求
- `GET /mcp`：SSE 流
- `DELETE /mcp`：session cleanup

源码证据：

- `ModelContextProtocol.h:19`：默认协议 `2025-11-25`
- `ModelContextProtocol.h:45`：默认端口 `8000`
- `ModelContextProtocol.h:46`：默认路径 `/mcp`
- `ModelContextProtocolServer.cpp:402`：绑定 POST
- `ModelContextProtocolServer.cpp:405`：绑定 GET
- `ModelContextProtocolServer.cpp:408`：绑定 DELETE
- `ModelContextProtocolServer.cpp:541`：`ProcessJsonRpcCall`
- `ModelContextProtocolServer.cpp:587`：`tools/list`
- `ModelContextProtocolServer.cpp:593`：`tools/call`
- `ModelContextProtocolServer.cpp:597`：`resources/list`
- `ModelContextProtocolServer.cpp:603`：`resources/read`

## 3. MCP 启动条件

默认设置里 `bAutoStartServer = false`，所以仅打开 UE 不会自动启动 MCP。

源码证据：

- `ModelContextProtocolSettings.cpp:12`：`-StartModelContextProtocolServer`
- `ModelContextProtocolSettings.cpp:23`：`-ModelContextProtocolPort=<port>`
- `ModelContextProtocolSettings.cpp:32`：未指定端口时回落到设置里的 `ServerPortNumber`

当前运行命令使用了：

```powershell
-StartModelContextProtocolServer
-ModelContextProtocolPort=8585
-EnablePlugins=ModelContextProtocol,AllToolsets,SequencerAnimMixerToolset,MovieRenderPipeline,NiagaraMRQ
```

## 4. ToolsetRegistry 暴露机制

`ToolsetRegistry` 的核心是 UE 反射系统。继承 `UToolsetDefinition` 的 UObject/C++/Python toolset 中，标记为 `meta=(AICallable)` 的函数会进入工具 schema；标记 `meta=(AIIgnore)` 的函数会被忽略。

源码证据：

- `ToolsetDefinition.h:14`：函数需要 `meta=(AICallable)`
- `ToolsetDefinition.h:15`：`meta=(AIIgnore)` 用于忽略
- `ToolsetDefinition.h:18`：`class UToolsetDefinition`
- `ToolsetDefinition.h:32`：`IsFunctionAICallable`

这意味着后续自定义影视工具时，不必从零写 MCP server。更合理的路径是创建 UE 插件或 Python toolset，把函数注册到 `ToolsetRegistry`，由 `ModelContextProtocol` 自动暴露给外部 agent。

## 5. 延迟加载设计

当前 UE5.8 MCP 不会把所有工具一次性暴露给客户端。初始 `tools/list` 只返回：

- `list_toolsets`
- `describe_toolset`
- `load_toolset`

源码证据：

- `ModelContextProtocolToolsetRegistryAdapter.cpp:179`：注册 `load_toolset`
- `ModelContextProtocolToolsetRegistryAdapter.cpp:194`：日志显示 deferred tools
- `ModelContextProtocolToolsetRegistryAdapter.cpp:337`：加载具体 toolset 后记录 loaded toolset

运行证据：

- `describe_toolset` 可读取具体 toolset 的完整 schema
- `load_toolset` 成功后，同一 MCP session 的 `tools/list` 变为 296 个 tools

注意：`load_toolset` 的响应是 SSE，第一条 `data:` 可能是 `notifications/tools/list_changed`，第二条才是带请求 `id` 的结果。解析脚本必须按 `id` 匹配结果，不能拿第一条 `data:`。

## 6. 对影视创作最关键的 toolset

已通过 `describe_toolset` 验证：

| Toolset | 工具数 | 影视用途 |
| --- | ---: | --- |
| `animation_toolset.toolsets.sequencer.SequencerTools` | 140 | 创建/打开/编辑 Level Sequence，管理绑定、轨道、section、camera、播放区间 |
| `animation_toolset.toolsets.keyframing.SequencerKeyframingTools` | 22 | channel key、curve editor、关键帧增删查改 |
| `animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools` | 72 | Sequencer 内 Control Rig 控制、key 控制值、姿态/层/空间切换 |
| `NiagaraToolsets.NiagaraToolset_System` | 41 | 创建 Niagara System、查 topology/schema、改 emitter/module/renderer/user variables |
| `NiagaraToolsets.NiagaraToolset_Component` | 4 | 场景中 NiagaraComponent 的 system 和 user variable 操作 |
| `SlateInspectorToolset.SlateInspectorToolset` | 14 | 编辑器 UI snapshot、screenshot、click、type、wait |
| `toolset_registry.toolsets.core.asset.AssetTools` | 16 | 查找、加载、保存、移动、删除资产 |
| `toolset_registry.toolsets.core.actor.ActorTools` | 16 | actor transform、component、tag、parent 等 |
| `toolset_registry.toolsets.core.scene.SceneTools` | 12 | 当前 level、加载 level、添加/删除 actor、截图、trace |
| `ToolsetRegistry.EditorAppToolset` | 17 | 编辑器视口、选择、内容浏览器、打开资产、截图 |

