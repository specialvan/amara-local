# UE5.8 MCP 操作手册

## 1. 启动探针工程

当前探针工程不改动用户已有 UE 项目，只用于验证 MCP 和 toolset：

```powershell
$exe = 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$uproject = 'D:\workspace\ue5-niagara\research\UE58McpProbe\UE58McpProbe.uproject'

Start-Process -FilePath $exe -ArgumentList @(
  "`"$uproject`"",
  '-NoSplash',
  '-StartModelContextProtocolServer',
  '-ModelContextProtocolPort=8585',
  '-EnablePlugins=ModelContextProtocol,AllToolsets,SequencerAnimMixerToolset,MovieRenderPipeline,NiagaraMRQ'
)
```

不要默认用 `8000`，当前它被 Python/granian 服务占用。

如果要进入影视 PoC，不要继续使用空探针工程。启动已准备好的 MetaHumans UE5.8 副本，建议使用 `8586`，避免和探针端口冲突：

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

## 2. 检查端口

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object { $_.LocalPort -in 8585,8000,1985 } |
  Select-Object LocalAddress,LocalPort,OwningProcess,
    @{Name='Process';Expression={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}
```

预期 MCP 探针：

```text
127.0.0.1  8585  <UnrealEditor PID>  UnrealEditor
```

## 3. Codex MCP 配置

```powershell
codex mcp add unreal-mcp --url http://127.0.0.1:8585/mcp
codex mcp get unreal-mcp
```

预期：

```text
transport: streamable_http
url: http://127.0.0.1:8585/mcp
```

当前 Codex 会话通常不会热加载新 MCP server。添加配置后，需要新开或重启 Codex 会话，才能看到 `unreal-mcp` 暴露的工具命名空间。

## 4. 手动 JSON-RPC 握手

```powershell
$body = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"probe","version":"0.1"}}}'

$init = Invoke-WebRequest `
  -Uri 'http://127.0.0.1:8585/mcp' `
  -Method Post `
  -Body $body `
  -ContentType 'application/json' `
  -Headers @{ Accept='application/json, text/event-stream' }

$session = $init.Headers['Mcp-Session-Id']
$session
$init.Content
```

初始化后发送：

```powershell
$headers = @{
  Accept='application/json, text/event-stream'
  'Mcp-Session-Id'=$session
  'Mcp-Protocol-Version'='2025-11-25'
}

Invoke-WebRequest `
  -Uri 'http://127.0.0.1:8585/mcp' `
  -Method Post `
  -Body '{"jsonrpc":"2.0","method":"notifications/initialized","params":{}}' `
  -ContentType 'application/json' `
  -Headers $headers
```

## 5. 列出 toolset

初始 `tools/list` 只返回延迟加载三件套：

```json
["list_toolsets", "describe_toolset", "load_toolset"]
```

调用 `list_toolsets`：

```json
{
  "jsonrpc": "2.0",
  "id": 10,
  "method": "tools/call",
  "params": {
    "name": "list_toolsets",
    "arguments": {}
  }
}
```

调用 `describe_toolset`：

```json
{
  "jsonrpc": "2.0",
  "id": 11,
  "method": "tools/call",
  "params": {
    "name": "describe_toolset",
    "arguments": {
      "toolset_name": "animation_toolset.toolsets.sequencer.SequencerTools"
    }
  }
}
```

## 6. 正确解析 `load_toolset`

`load_toolset` 的响应是 SSE，可能先返回：

```json
{"jsonrpc":"2.0","method":"notifications/tools/list_changed","params":{}}
```

然后才返回：

```json
{"jsonrpc":"2.0","id":12,"result":{...}}
```

所以解析时必须按请求 `id` 找结果。

建议先加载：

```text
animation_toolset.toolsets.sequencer.SequencerTools
animation_toolset.toolsets.keyframing.SequencerKeyframingTools
animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools
NiagaraToolsets.NiagaraToolset_System
NiagaraToolsets.NiagaraToolset_Component
SlateInspectorToolset.SlateInspectorToolset
toolset_registry.toolsets.core.asset.AssetTools
toolset_registry.toolsets.core.actor.ActorTools
toolset_registry.toolsets.core.scene.SceneTools
ToolsetRegistry.EditorAppToolset
```

## 7. 安全边界

- 对真实项目先复制副本，再用 UE5.8 打开。
- 资产草稿只写 `/Game/AI_Drafts/`。
- 不覆盖现有 `MetaHumanSample_Sequence`。
- 生产资产保存、MRQ 正式渲染、覆盖内容前要让用户确认。
- MCP 能直接操作编辑器，后续 agent 必须把读操作和写操作分开。

## 8. Phase 0 只读盘点脚本

运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Invoke-Ue58McpPhase0Inventory.ps1
```

默认输出：

```text
docs/ue5-ai-mcp/reports/phase0-inventory.latest.json
```

脚本只执行：

- MCP `initialize`
- `notifications/initialized`
- `load_toolset`
- 只读 inventory tool calls

默认不会创建、移动、删除、保存或修改 UE 资产。

可选参数：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Invoke-Ue58McpPhase0Inventory.ps1 `
  -Uri 'http://127.0.0.1:8585/mcp' `
  -OutPath 'docs/ue5-ai-mcp/reports/phase0-inventory.custom.json' `
  -AssetLimit 80 `
  -ActorLimit 120 `
  -IncludeSlateSnapshot
```

`-IncludeSlateSnapshot` 会记录浅层 Slate snapshot，可能明显增大报告体积。

对 MetaHumans PoC 副本建议先跑：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Invoke-Ue58McpPhase0Inventory.ps1 `
  -Uri 'http://127.0.0.1:8586/mcp' `
  -OutPath 'docs/ue5-ai-mcp/reports/metahumans-phase0.json' `
  -AssetLimit 200 `
  -ActorLimit 200
```
