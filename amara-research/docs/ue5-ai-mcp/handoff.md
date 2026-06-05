# Handoff: UE5.8 AI/MCP 辅助虚拟制片

更新时间：2026-06-04 16:45 +08:00

本文给后续 agent 接手使用。当前目标不是“文档完成”，而是在 UE5.8 MetaHumans PoC 副本中，通过 MCP/toolset 做出一个可验证的单镜头虚拟制片草稿：5 秒 camera push-in、漫画冲击 Niagara 粒子流、`/Game/AI_Drafts/` 安全写入、manifest 和截图证据。

当前状态：Phase 0 盘点与截图证据已经推进到 MetaHumans UE5.8 PoC 副本；Phase 1 写入控制层还没有实现，`/Game/AI_Drafts/` 草稿资产还没有创建。不要把目标标记为完成。

## 1. 当前接手结论

- UE5.8 安装路径：`G:\SteamLibrary\UE_5.8`
- UE 编辑器：`G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`
- 原始 MetaHumans 项目：`D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject`
- UE5.8 PoC 副本：`D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`
- 当前建议 MCP endpoint：`http://127.0.0.1:8586/mcp`
- 当前已验证 level：`/Game/Levels/MetaHumanSample`
- 当前已验证盘点：51 actors，728 assets
- 当前截图证据：`amara-research/docs/ue5-ai-mcp/reports/phase1-editor-screenshot.current.png`
- 当前 Phase 1 设计：`docs/superpowers/specs/2026-06-03-ue58-virtual-production-phase1-design.md`
- 当前 Phase 1 实施计划：`docs/superpowers/plans/2026-06-03-ue58-virtual-production-phase1-implementation-plan.md`

接手时必须重新确认进程和端口，因为 `UnrealEditor` PID 会变。本次会话中曾验证 `UnrealEditor` PID 为 `17104`，监听 `127.0.0.1:8586`，但后续不能假设它仍然存在。

## 2. 必守边界

- 不直接修改原始 MetaHumans 项目，只操作 `MetaHumans_UE58_AI_PoC` 副本。
- 所有 AI 写入的 UE 资产只允许在 `/Game/AI_Drafts/` 下。
- 不覆盖、不保存、不重绑定原始 `MetaHumanSample_Sequence`。
- 不自动生成城市、复杂 PCG、自由 Blueprint graph 或大规模环境。
- 不做正式高成本 MRQ render，除非用户明确批准。
- 写操作必须先 dry-run，再显式 `-Execute`。
- 每轮写操作必须有 manifest，记录 tool name、arguments、结果、错误、截图或 blocker。
- 读操作和写操作分开。Phase 0/盘点/截图可以先跑；创建、保存、移动、删除、渲染属于写入或高风险操作。
- 如果 UE 无响应或 MCP 调用 timeout，先查进程和端口，不要连续重试写调用。

## 3. 当前证据矩阵

| 内容 | 证据 | 状态 |
| --- | --- | --- |
| UE5.8 MCP 协议可用 | `amara-research/docs/ue5-ai-mcp/source-deep-dive.md`、`mcp-operations.md` | 已验证 |
| 协议版本 | MCP `initialize` 返回 `2025-11-25` | 已验证 |
| MetaHumans UE5.8 副本存在 | `D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject` | 已验证 |
| PoC 当前 level | `metahumans-phase0.current.json` 中 `currentLevel=/Game/Levels/MetaHumanSample` | 已验证 |
| PoC 当前场景盘点 | `metahumans-phase0.current.json` 中 51 actors、728 assets | 已验证 |
| MetaHuman actor anchor | `BP_Ada_C_1`、`BP_Taro_C_1` 在当前 level | 已验证 |
| 现有 camera anchor | `Cam_Near`、`Cam_Mid`、`Cam_Moving`、`Cam_Far` 在当前 level | 已验证 |
| 原 sample sequence actor | `MetaHumanSample_Sequence` 在当前 level | 只读保护 |
| 原 sample sequence asset | `/Game/Sequencer/MetaHumanSample_Sequence` | 只读保护 |
| Editor screenshot | `phase1-editor-screenshot.current.png`，1280x595，84,437 bytes | 已验证 |
| Sequencer/Niagara schema 摘要 | `phase1-tool-schema-snippets.json` | 已记录 |
| Phase 1 driver | `amara-research/scripts/Invoke-Ue58McpPhase1Draft.ps1` | 未实现 |
| Phase 1 driver test | `tests/integration/test_ue58_phase1_draft_script.py` | 未实现 |
| `/Game/AI_Drafts/` folder checkpoint | UE asset/folder evidence | 未创建 |
| 5 秒 draft LevelSequence | `/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s` | 未创建 |
| manga-impact Niagara draft | `/Game/AI_Drafts/Niagara/NS_AI_MangaImpact` | 未创建 |

## 4. 已验证资产和场景锚点

当前 MetaHumans PoC 盘点报告：

```text
amara-research/docs/ue5-ai-mcp/reports/metahumans-phase0.current.json
```

关键 actor refPath：

```text
/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.BP_Ada_C_1
/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.BP_Taro_C_1
/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.Cam_Near
/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.Cam_Mid
/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.Cam_Moving
/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.Cam_Far
/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.MetaHumanSample_Sequence
```

关键 asset path：

```text
/Game/Sequencer/MetaHumanSample_Sequence
```

Phase 1 可以把 Ada、现有 cameras 和当前 level 作为定位参考，但不能改原 sample sequence。若需要绑定相机，优先创建 draft camera 或复制到 draft 范围，再绑定到新建 draft sequence。

## 5. 工具 schema 摘要

详细 schema 片段在：

```text
amara-research/docs/ue5-ai-mcp/reports/phase1-tool-schema-snippets.json
```

已确认的关键工具：

- `toolset_registry.toolsets.core.asset.AssetTools.create_folder`
  - input: `{ path: string }`
  - 用途：创建 `/Game/AI_Drafts/`、`/Game/AI_Drafts/Sequences`、`/Game/AI_Drafts/Niagara`、`/Game/AI_Drafts/Reports`
- `toolset_registry.toolsets.core.asset.AssetTools.exists`
  - input: `{ path: string }`
  - 用途：验证 draft 目标是否存在
- `ToolsetRegistry.EditorAppToolset.CaptureEditorImage`
  - input: `{}`
  - output: `{ mimeType: string, data: base64 }`
  - 用途：当前已成功产出 editor screenshot
- `ToolsetRegistry.EditorAppToolset.FocusOnActors`
  - input: `{ actors: [{ refPath: string }] }`
  - 用途：让 viewport 聚焦 Ada 或 draft actor 后再截图
- `ToolsetRegistry.EditorAppToolset.SetCameraTransform`
  - input: `ToolsetTransform`
  - 用途：可作为写 sequence 前的低风险视觉定位步骤；它会改变 editor viewport，不应当替代 sequence 资产证据
- `NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem`
  - input: `{ assetName: string, assetPath: string, templateSystem: { refPath: string } }`
  - 注意：必须先找到稳定 template system；不要凭空创建复杂 Niagara graph
- `NiagaraToolsets.NiagaraToolset_System.AddEmitter`
  - input: `{ system, templateEmitter, emitterName }`
  - 注意：必须基于 template emitter，先 inspect schema/topology
- `animation_toolset.toolsets.sequencer.SequencerTools.add_actors_by_name`
  - input: `{ actor_names: string[] }`
  - 注意：作用于当前打开 sequence，使用前必须确认打开的是 draft sequence，不是原 sample sequence
- `animation_toolset.toolsets.sequencer.SequencerTools.set_camera_cut_binding`
  - input: `{ section, camera_binding_id }`
  - 注意：需要已有 camera cut section 和 camera binding

## 6. 已知失败和降级策略

### 6.1 `CaptureAssetImage` 当前 level 截图超时

尝试调用：

```text
ToolsetRegistry.EditorAppToolset.CaptureAssetImage
assetPath=/Game/Levels/MetaHumanSample
bShowUI=false
```

结果：180 秒 timeout，无输出文件。之后 `UnrealEditor` 仍 responding，`8586` 仍监听，MCP `initialize` 仍返回 HTTP 200。

结论：不要把当前 level 的 `CaptureAssetImage` 作为 Phase 1 必经截图路径。当前安全截图路径是 `CaptureEditorImage`。如果要更干净的截图，先关闭 Message Log/弹窗或用 `FocusOnActors` 聚焦后再调用 `CaptureEditorImage`。

### 6.2 宽泛 `find_assets` 批量查询容易超时

一次性批量查询 `NS_`、`FX_`、`Niagara`、`Template`、`Smoke`、`Trail` 等 broad name 时 180 秒 timeout，未写出 discovery report。UE/MCP 之后仍健康。

降级策略：

- 不要一次跑很多 broad `find_assets`。
- 优先用已有 Phase 0 inventory report 的 asset sample。
- 如果必须查模板，使用窄查询，并单次调用后立即记录结果。
- PowerShell 函数如果要返回 hashtable，不要混入 `Write-Output` 调试文本，否则调用方会收到 `System.Object[]`，导致 `-Session` 参数绑定失败。

## 7. 接手后先执行

### 7.1 检查 MCP 端口

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object { $_.LocalPort -eq 8586 } |
  Select-Object LocalAddress,LocalPort,OwningProcess,
    @{Name='Process';Expression={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}
```

预期：`127.0.0.1:8586` 由 `UnrealEditor` 监听。

### 7.2 如未启动，启动 MetaHumans UE5.8 PoC 副本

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

### 7.3 重新跑只读盘点

从 repo 根目录运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\research\scripts\Invoke-Ue58McpPhase0Inventory.ps1 `
  -Uri 'http://127.0.0.1:8586/mcp' `
  -OutPath 'amara-research/docs/ue5-ai-mcp/reports/metahumans-phase0.current.json' `
  -AssetLimit 250 `
  -ActorLimit 250
```

盘点结果必须确认：

- `currentLevel` 是 `/Game/Levels/MetaHumanSample`
- actor count 非 0
- 能看到 `BP_Ada_C_1`
- 能看到 `Cam_Near`、`Cam_Mid`、`Cam_Moving`、`Cam_Far`
- 能看到 `MetaHumanSample_Sequence`，并把它视为 protected/read-only

## 8. 下一步开发顺序

下一步不是直接写 Sequencer/Niagara，而是先实现安全控制层。

1. 新增静态安全测试：
   - `tests/integration/test_ue58_phase1_draft_script.py`
   - 先看它因为脚本不存在而失败
2. 新增 Phase 1 driver：
   - `amara-research/scripts/Invoke-Ue58McpPhase1Draft.ps1`
   - 默认 dry-run
   - 只有 `-Execute` 才允许写操作
   - 所有写路径经过 `Assert-AiDraftPath`
   - `MetaHumanSample_Sequence` 进入 `ProtectedAssets`
   - 输出 `phase1-draft.latest.json`
3. 先 dry-run：
   - 只加载 toolsets、读取当前 level、验证目标路径、记录将要执行的写操作
4. 再 execute folder checkpoint：
   - `/Game/AI_Drafts/`
   - `/Game/AI_Drafts/Sequences/`
   - `/Game/AI_Drafts/Niagara/`
   - `/Game/AI_Drafts/Reports/`
5. 验证 folder checkpoint：
   - `AssetTools.exists`
   - `SceneTools.find_actors` 查 draft actor，如暂无 actor 要记录为空
   - `CaptureEditorImage` 产出截图
   - manifest 记录 `status=executed`
6. folder checkpoint 成功后，再写窄计划：
   - 优先 Option A：创建 draft LevelSequence 和 camera binding
   - 如果 Sequencer schema 受阻，再转 Option B：基于 template Niagara system 创建 draft Niagara

## 9. 当前还不能宣称完成的内容

- `/Game/AI_Drafts/` 尚未创建或验证。
- `/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s` 尚未创建。
- `/Game/AI_Drafts/Niagara/NS_AI_MangaImpact` 尚未创建。
- 尚未完成 5 秒 camera push-in sequence。
- 尚未完成 Niagara manga impact flow。
- 尚未完成低成本 preview render。
- 当前截图只是 editor screenshot 证据，不是最终镜头 preview。

## 10. 可复用文件

```text
amara-research/docs/ue5-ai-mcp/README.md
amara-research/docs/ue5-ai-mcp/source-deep-dive.md
amara-research/docs/ue5-ai-mcp/mcp-operations.md
amara-research/docs/ue5-ai-mcp/toolset-field-guide.md
amara-research/docs/ue5-ai-mcp/cinematic-poc-plan.md
amara-research/docs/ue5-ai-mcp/handoff.md
amara-research/docs/ue5-ai-mcp/opus-production-feasibility-review.md
amara-research/docs/ue5-ai-mcp/reports/metahumans-phase0.current.json
amara-research/docs/ue5-ai-mcp/reports/phase1-editor-screenshot.current.png
amara-research/docs/ue5-ai-mcp/reports/phase1-tool-schema-snippets.json
amara-research/scripts/Invoke-Ue58McpPhase0Inventory.ps1
amara-research/scripts/Prepare-Ue58MetaHumansPoc.ps1
research/UE58McpProbe/UE58McpProbe.uproject
docs/superpowers/specs/2026-06-03-ue58-virtual-production-phase1-design.md
docs/superpowers/plans/2026-06-03-ue58-virtual-production-phase1-implementation-plan.md
```

## 11. 给下一位 agent 的判断

当前路线是正确的：Codex/AI 不做自由导演、自由美术或自由蓝图 TD，而是做受控 UE 操作员。它负责 MCP 连接、tool schema 读取、路径保护、重复性写入、manifest、截图和失败定位；视觉审美、镜头取舍和正式渲染批准仍交给人。

下一步要把 Phase 1 driver 做出来并跑通 folder checkpoint。只要没有 `phase1-draft.latest.json`、`/Game/AI_Drafts/` 写入证据和截图/报告闭环，就不能把 UE5.8 虚拟制片目标标记为完成。
