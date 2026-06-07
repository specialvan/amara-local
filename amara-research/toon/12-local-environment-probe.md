# 本地 UE 实测环境探针

日期：2026-06-06

本文件记录本轮研究包之后的最小本地环境检查。它不替代 [10-local-reproduction-spike-plan.md](10-local-reproduction-spike-plan.md)；它只说明当前机器离真正跑通 3-shot UE5 Toon/VFX spike 还差什么。

## 已发现的 UE 工程

| 项 | 结果 | 影响 |
| --- | --- | --- |
| `.uproject` | `D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject` | 可以作为第一轮 `/Game/Amara/Toon/` sandbox 候选 |
| EngineAssociation | `5.8` | 与当前 UE5.8 MCP / ToolsetRegistry 研究方向一致 |
| MCP 插件 | `ModelContextProtocol`、`AllToolsets`、`SequencerAnimMixerToolset` enabled | 可以承接后续 MCP/Sequencer 自动化 spike |
| Render 插件 | `MovieRenderPipeline` enabled | 可以承接 MRQ preview/render manifest |
| VFX 插件 | `NiagaraMRQ` enabled | 可以承接 Niagara + MRQ 联动验证 |

## UE 5.8 editor 探针更新

| 检查 | 结果 | 说明 |
| --- | --- | --- |
| `Get-Command UnrealEditor.exe` | 未找到 | 当前 shell PATH 中没有 UE editor 可执行文件 |
| `C:\Program Files\Epic Games` | 未找到 UE 安装目录 | 默认 Epic Games 安装路径不是本机 UE 安装位置 |
| Registry `HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.8` | `G:\SteamLibrary\UE_5.8` | 本机已安装 UE 5.8 |
| `UnrealEditor.exe` | `G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe` | 可作为交互 editor |
| `UnrealEditor-Cmd.exe` | `G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe` | 可作为 headless smoke/spike 入口 |
| Build.version | `5.8.0` / changelist `53629095` / branch `++UE5+Release-5.8` | 版本与 `EngineAssociation=5.8` 对齐 |

## Headless smoke 结果

执行过一次：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -unattended -nop4 -NullRHI -nosplash -stdout -FullStdOutLogOutput -ExecCmds='quit'
```

结果：命令在 184 秒后超时，已清理本次 `UnrealEditor-Cmd` 进程；没有清理用户已有的交互 `UnrealEditor.exe` 进程。

最新 `UE58McpProbe.log` 已出现以下正向信号：

- `(Engine Initialization) Total time`。
- `LogModelContextProtocol`。
- `LogToolsetRegistry: Registering Toolset`，当前日志中可见 46 个 toolsets。
- `MovieRenderPipeline/Content/Python/init_unreal.py`。
- `Cmd: quit`。

但没有形成干净退出证据，因此状态是：**partial project load passed, clean headless exit unproven**。

随后定位到命令行 smoke 的真实退出问题：`GameFeatures` 插件在 commandlet 收尾时报告 `Asset manager settings do not include a rule for assets of type GameFeatureData`。项目原本没有 `Config/DefaultGame.ini`，因此缺少项目级 `PrimaryAssetTypesToScan` 覆盖。

已新增最小配置：

```ini
[/Script/Engine.AssetManagerSettings]
+PrimaryAssetTypesToScan=(PrimaryAssetType="GameFeatureData",AssetBaseClass=/Script/GameFeatures.GameFeatureData,bHasBlueprintClasses=False,bIsEditorOnly=False,Directories=((Path="/Game")),SpecificAssets=,Rules=(Priority=-1,ChunkId=-1,bApplyRecursively=True,CookRule=Unknown))
```

修正后，UE Python commandlet 已通过：

- `toon/ue_scripts/toon_smoke_probe.py` 在 UE 内部执行成功。
- [ue_smoke_probe.latest.json](ue_smoke_probe.latest.json) 已写出。
- `LevelSequence`、`MoviePipelineQueue`、`MoviePipelineQueueEngineSubsystem`、`NiagaraSystem`、`NiagaraComponent`、`AssetToolsHelpers`、`EditorAssetLibrary`、`EditorLevelLibrary` 均可见。
- 最新日志显示 `Success - 0 error(s), 0 warning(s)`。
- `UnrealEditor-Cmd.exe` 退出码为 0。

## 可重复探针

```bash
python toon/probe_local_ue_environment.py --write toon/local_ue_environment.latest.json
python toon/validate_toon_package.py
```

[local_ue_environment.latest.json](local_ue_environment.latest.json) 记录当前 project、engine、plugin、log signal 和下一步 gate。

UE 内部 smoke probe 脚本：

```powershell
$env:AMARA_TOON_UE_PROBE_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_smoke_probe.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_smoke_probe.py' `
  -unattended -nop4 -NullRHI -nosplash -stdout -FullStdOutLogOutput
```

## S2 Sequencer sandbox 结果

已执行：

```powershell
$env:AMARA_TOON_OPERATION_PLAN='D:\workspace\ue5-niagara\amara-research\toon\fixtures\operation_plan.three_shot_vfx.sample.json'
$env:AMARA_TOON_UE_APPLY_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_sandbox_apply.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_create_sequence_sandbox.py' `
  -unattended -nop4 -NullRHI -nosplash -stdout -FullStdOutLogOutput
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- 最新日志显示 `Success - 0 error(s), 0 warning(s)`。
- 已生成/加载 `/Game/Amara/Toon/Sequencer/LS_EpisodePreview`。
- 已生成/加载 `/Game/Amara/Toon/Sequencer/LS_Shot_010_Dash`、`LS_Shot_020_Impact`、`LS_Shot_030_Aura`。
- `LS_EpisodePreview` 已创建 3 个 cinematic shot sections，对应 plan 中的 3 个 shot。
- [ue_sandbox_apply.latest.json](ue_sandbox_apply.latest.json) 状态为 `applied_sequence_sandbox`。

## S3 Niagara placeholder 结果

已执行：

```powershell
$env:AMARA_TOON_OPERATION_PLAN='D:\workspace\ue5-niagara\amara-research\toon\fixtures\operation_plan.three_shot_vfx.sample.json'
$env:AMARA_TOON_UE_NIAGARA_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_niagara_primitives.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_create_niagara_placeholders.py' `
  -unattended -nop4 -NullRHI -nosplash -stdout -FullStdOutLogOutput
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- 最新日志显示 `Success - 0 error(s), 0 warning(s)`。
- 已创建/加载 5 个 `NiagaraSystem` 占位资产：`NS_MangaFocusBurst_Placeholder`、`NS_SwordSlashArc_Placeholder`、`NS_ToonImpactListener_Placeholder`、`NS_AuraLoop_Placeholder`、`NS_MagicCircleGround_Placeholder`。
- [ue_niagara_primitives.latest.json](ue_niagara_primitives.latest.json) 状态为 `placeholder_assets_created`。

边界：这些是 `placeholder_only`，证明 UE asset path 和 pipeline handoff，不证明 FX graph 已经有可见动漫效果。

## S4 VFX 可重复性 API surface 结果

已执行：

```powershell
$env:AMARA_TOON_VFX_REPRO_API_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_vfx_repro_api.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_vfx_repro_api.py' `
  -unattended -nop4 -nosplash -nullrhi
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- 最新日志显示 `Success - 0 error(s), 0 warning(s)`。
- [ue_vfx_repro_api.latest.json](ue_vfx_repro_api.latest.json) 已写出并通过 [ue_vfx_repro_api.schema.json](ue_vfx_repro_api.schema.json)。
- `sim_cache_surface` 为 `python_class_and_component_methods`：本地 UE Python 可见 `NiagaraSimCache`、`NiagaraSimCacheCreateParameters`、`MovieSceneNiagaraCacheSection/Track`，且 `NiagaraComponent` 有 `get_sim_cache`、`set_sim_cache`、`clear_sim_cache`。
- `flipbook_baker_surface` 为 `python_classes_detected`：本地 UE Python namespace 可见 `NiagaraBakerFunctionLibrary` 等 Baker 符号。
- `lightweight_emitter_surface` 为 `stateless_classes_detected`：可见 Niagara stateless/lightweight 相关符号。
- `sparse_volume_surface` 为 `python_classes_or_plugin_detected`：可见 `SparseVolumeTexture`、`HeterogeneousVolume` 相关 Python surface。
- `substrate_surface` 为 `python_symbols_detected`：可见 `MaterialExpressionSubstrateToonBSDF` 等 Substrate material expression。
- `animation_event_bridge_surface` 为 `sequencer_event_classes_detected`：可见 Sequencer event/animation bridge 所需基础类。

边界：这是 read-only API surface probe，证明本机 UE 5.8 具备下一轮 commandlet spike 的入口；不证明已经生成 populated Sim Cache frames、Flipbook texture、SVT/VDB import、Substrate toon material 或 MRQ frames。

## S5 VFX cache/bake apply report 结果

已执行：

```powershell
$env:AMARA_TOON_VFX_CACHE_BAKE_APPLY_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_vfx_cache_bake_apply.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_create_vfx_cache_bake_apply_report.py' `
  -unattended -nop4 -nosplash -nullrhi
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- 最新日志显示 `Success - 0 error(s), 0 warning(s)`。
- [ue_vfx_cache_bake_apply.latest.json](ue_vfx_cache_bake_apply.latest.json) 已写出并通过 [ue_vfx_cache_bake_apply.schema.json](ue_vfx_cache_bake_apply.schema.json)。
- `cache_bake_001_sim_cache_asset_shell` 创建 `/Game/Amara/Toon/FX/CacheBake/NSC_SwordSlashArc_Probe`，asset class 为 `NiagaraSimCache`。
- `cache_bake_003_stateless_template_asset` 创建 `/Game/Amara/Toon/FX/CacheBake/NSET_ToonProbe_Template`，asset class 为 `NiagaraStatelessEmitterTemplate`。
- `cache_bake_002_flipbook_static_mesh_capture` 状态为 `skipped_runtime_capture_not_attempted`：`NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh` 可见，但当前 commandlet 未创建 preview world 或 configured `NiagaraComponent`。

边界：S5 证明受控 asset-shell 写入和 Baker API callable 证据；不证明 Sim Cache 已有帧数据、Flipbook texture 已输出、Niagara emitter 可见、Sequencer 已绑定 cache/bake asset，或 MRQ 已渲染。

## S6 VFX preview capture report 结果

已执行：

```powershell
$env:AMARA_TOON_VFX_PREVIEW_CAPTURE_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_vfx_preview_capture.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_create_vfx_preview_capture_report.py' `
  -unattended -nop4 -nosplash -nullrhi
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- 最新日志显示 `Success - 0 error(s), 7 warning(s)`；其中关键 Niagara warning 是 `No valid simulation data`，对应当前 placeholder system 没有 authored emitter。
- [ue_vfx_preview_capture.latest.json](ue_vfx_preview_capture.latest.json) 已写出并通过 [ue_vfx_preview_capture.schema.json](ue_vfx_preview_capture.schema.json)。
- 已创建 `/Game/Amara/Toon/Preview/LV_VFXCaptureProbe`。
- 已生成 `Amara_Toon_S6_NiagaraCaptureProbe` 的 `NiagaraActor`/`NiagaraComponent`，并执行 `advance_simulation`。
- `capture_niagara_sim_cache_immediate` 已调用，返回 `capture_returned_false`，`frame_count_after` 为 0，`cache_valid` 为 false。
- `NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh` 已请求，目标 `/Game/Amara/Toon/FX/CacheBake/SM_SwordSlashArc_BakerProbe` 已存在，class 为 `StaticMesh`。

边界：S6 证明 preview world、component spawn/tick、Sim Cache immediate capture attempt 和 Baker capture request；它也证明当前主要 blocker 已从“没有工程入口”变成“placeholder NiagaraSystem 没有有效 simulation data”。不证明可见 FX、正帧 Sim Cache、可用 flipbook/static mesh 内容、Sequencer 绑定或 MRQ 渲染。

## S7 Niagara template source report 结果

已执行：

```powershell
$env:AMARA_TOON_NIAGARA_TEMPLATE_SOURCE_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_niagara_template_source.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_create_niagara_template_source_report.py' `
  -unattended -nop4 -nosplash -nullrhi
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- 最新日志显示 `Success - 0 error(s), 14 warning(s)`；其中关键 Niagara warning 仍是 template-derived system 的 `No valid simulation data`。
- [ue_niagara_template_source.latest.json](ue_niagara_template_source.latest.json) 已写出并通过 [ue_niagara_template_source.schema.json](ue_niagara_template_source.schema.json)。
- 已加载 Epic Niagara template `/Niagara/DefaultAssets/Templates/Systems/SimpleExplosion`。
- 已复制为 `/Game/Amara/Toon/FX/Niagara/NS_SwordSlashArc_TemplateDerived`，asset class 为 `NiagaraSystem`。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_VFXTemplateSourceProbe`。
- 已生成 `Amara_Toon_S7_TemplateSourceProbe` 的 `NiagaraActor`/`NiagaraComponent`，并执行 `advance_simulation`。
- `capture_niagara_sim_cache_immediate` 已调用，返回 `capture_returned_false`，`frame_count_after` 为 0，`cache_valid` 为 false。
- `NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh` 已请求，目标 `/Game/Amara/Toon/FX/CacheBake/SM_SwordSlashArc_TemplateDerived_BakerProbe` 已存在，class 为 `StaticMesh`。

边界：S7 证明本机可以从 engine/plugin Niagara template 获取非空来源资产并复制到 `/Game/Amara/Toon/` 受控目录；但该资产仍是 Epic template-derived local evidence，不是 project-owned toon FX primitive。Sim Cache frame count 仍为 0，因此不能声称已跑通 populated cache、Baker 可用输出、Sequencer 绑定或 MRQ 渲染。

## S8 Niagara capture diagnostics 结果

已执行：

```powershell
$env:AMARA_TOON_NIAGARA_CAPTURE_DIAGNOSTICS_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_niagara_capture_diagnostics.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -run=pythonscript `
  -script='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_create_niagara_capture_diagnostics_report.py' `
  -unattended -nop4 -nosplash -nullrhi
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- 最新日志显示 `Success - 0 error(s), 6 warning(s)`；关键 Niagara warning 仍是 `No valid simulation data`。
- [ue_niagara_capture_diagnostics.latest.json](ue_niagara_capture_diagnostics.latest.json) 已写出并通过 [ue_niagara_capture_diagnostics.schema.json](ue_niagara_capture_diagnostics.schema.json)。
- `NiagaraComponent` Python surface 可见 `activate`、`reinitialize_system`、`advance_simulation`、`set_force_solo`、`set_tick_behavior`、`clear_sim_cache`、`get_sim_cache`。
- `NiagaraTickBehavior` 可见 `FORCE_TICK_FIRST`、`FORCE_TICK_LAST`、`USE_COMPONENT_TICK_GROUP`、`USE_PREREQS`；`NiagaraAgeUpdateMode` 可见 `TICK_DELTA_TIME`、`DESIRED_AGE`、`DESIRED_AGE_NO_SEEK`。
- 组件在 `before_configure`、`after_reinitialize`、`after_activate_before_advance`、`after_advance_one` 四个快照中都报告 `is_active=false`、`is_component_tick_enabled=false`；`force_solo` 已从 false 改为 true，`tick_behavior` 已改为 `FORCE_TICK_FIRST`。
- 默认 immediate capture 与 Debug create-params immediate capture 都返回 `capture_returned_false`，`frame_count_after=0`，`cache_valid=false`。
- Python namespace 中 `capture_niagara_sim_cache_immediate` 与 `create_niagara_sim_cache` 可见，但 `capture_niagara_sim_cache_multi_frame`、`capture_niagara_sim_cache_until_complete`、`capture_niagara_sim_cache` 不可见。
- 另执行一次省略 `-nullrhi` 的同一脚本，输出 [ue_niagara_capture_diagnostics.non_nullrhi.latest.json](ue_niagara_capture_diagnostics.non_nullrhi.latest.json)；结果仍为 `component_active_after_configure=false`、`max_cache_frame_count=0`，且 UE 日志仍记录 `rhiname="Null"`，因此该尝试不能算真正的非 NullRHI 验证。

边界：S8 把 blocker 从泛泛的 “No valid simulation data” 缩小为 **commandlet 中 template-derived Niagara component 不能进入 active/tick-enabled 状态，且 Python 不暴露 multi-frame Sim Cache helper**。省略 `-nullrhi` 仍是 Null RHI commandlet；这仍不证明交互 editor tick、Sequencer evaluation 或 project-owned CPU emitter 也失败。

## S9 editor-environment capture 结果

S9 使用同一个 [ue_scripts/toon_create_niagara_capture_diagnostics_report.py](ue_scripts/toon_create_niagara_capture_diagnostics_report.py)，但入口从 commandlet 的 `-run=pythonscript` 改为 editor-environment 的 `-ExecutePythonScript`：

```powershell
$env:AMARA_TOON_NIAGARA_CAPTURE_DIAGNOSTICS_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_niagara_capture_diagnostics.editor_exec.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_create_niagara_capture_diagnostics_report.py' `
  -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- UE 日志记录 `rhiname="D3D12"`、adapter 为 `NVIDIA GeForce RTX 3060`、脚本写出 [ue_niagara_capture_diagnostics.editor_exec.latest.json](ue_niagara_capture_diagnostics.editor_exec.latest.json)、随后执行 `Cmd: QUIT_EDITOR` 并卸载 D3D12 RHI。
- [ue_niagara_editor_exec_capture.latest.json](ue_niagara_editor_exec_capture.latest.json) 已写出并通过 [ue_niagara_editor_exec_capture.schema.json](ue_niagara_editor_exec_capture.schema.json)。
- S9 的 `state_snapshots` 中 component 在 `after_reinitialize`、`after_activate_before_advance`、`after_advance_one` 均为 `is_active=true`、`is_component_tick_enabled=true`。
- 默认 immediate capture 与 Debug create-params immediate capture 都得到 `captured_frames`；`frame_count_after=1`，`cache_valid=true`，`return_type=NiagaraSimCache`。
- Python namespace 仍不暴露 `capture_niagara_sim_cache_multi_frame`，因此多帧 capture 仍未跑通。

边界：S9 证明 S8 的 0 帧主要是 commandlet/NullRHI lifecycle 边界，而不是 template-derived Niagara source 一定无法缓存。它仍只是 Epic template-derived local evidence 的 1 帧 immediate Sim Cache，不证明 project-owned toon FX、多帧 deterministic cache、Baker 可用输出、Sequencer cache 绑定、Data Channel payload、rollback manifest 或 MRQ 渲染。

## S10 project-owned Niagara authoring 结果

S10 使用新的 [ue_scripts/toon_probe_project_owned_niagara_authoring.py](ue_scripts/toon_probe_project_owned_niagara_authoring.py)，入口仍为 editor-environment：

```powershell
$env:AMARA_TOON_NIAGARA_PROJECT_AUTHORING_OUTPUT='D:\workspace\ue5-niagara\amara-research\toon\ue_niagara_project_owned_authoring.latest.json'
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_project_owned_niagara_authoring.py' `
  -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0，并在日志中记录 `QUIT_EDITOR` 与 D3D12 shutdown。
- [ue_niagara_project_owned_authoring.latest.json](ue_niagara_project_owned_authoring.latest.json) 已写出并通过 [ue_niagara_project_owned_authoring.schema.json](ue_niagara_project_owned_authoring.schema.json)。
- 已在 `/Game/Amara/Toon/FX/NiagaraAuthoring` 下创建/加载 `NE_SwordSlashArc_ProjectOwnedProbe`，asset class 为 `NiagaraEmitter`。
- 已在同目录创建/加载 `NS_SwordSlashArc_ProjectOwnedAuthoringProbe`，asset class 为 `NiagaraSystem`。
- Python namespace 中 `NiagaraEmitterFactoryNew`、`NiagaraEmitter`、`NiagaraSystemFactoryNew`、`NiagaraSystem`、`NiagaraSpriteRendererProperties` 可见。
- Python namespace 中 `VersionedNiagaraEmitter`、`VersionedNiagaraEmitterBase`、`NiagaraEditorUtilities`、`NiagaraSystemViewModel`、`NiagaraAssetBuilder`、`NiagaraSystemAssetBuilder` 不可见。
- `NiagaraSystem.add_emitter_handle`、`get_num_emitters`、`request_compile`、`wait_for_compilation_complete`、`is_ready_to_run` 未暴露给 Python；`emitter_handles` 也不能通过 `get_editor_property` 读取。
- `summary.highest_evidence_level` 为 `project_owned_system_shell`，`primary_blocker` 为 `NiagaraSystem.add_emitter_handle is not exposed to Python.`。

边界：S10 证明 project-owned Niagara authoring 已经推进到受控 asset shell gate，但还没有证明 `NiagaraSystem` 内部有 project-owned emitter handle，更没有证明可见 toon FX graph、Sim Cache、多帧、Baker、Sequencer 绑定、Data Channel payload、rollback manifest 或 MRQ 输出。

## S11 project-owned Niagara system wrapper build 结果

S11 新增 `UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring` editor-only C++ plugin 源码，并提供 [ue_scripts/toon_probe_project_system_wrapper.py](ue_scripts/toon_probe_project_system_wrapper.py) 与 [ue_niagara_project_system_wrapper.schema.json](ue_niagara_project_system_wrapper.schema.json)。目标是把 `FNiagaraEditorUtilities::AddEmitterToSystem` 包成 Python 可调用的 `AddEmitterToSystemJson`。

执行过的 build gate：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Build\BatchFiles\Build.bat' UE58McpProbeEditor Win64 Development `
  -Project='D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -WaitMutex
```

结果：

- UBT 在编译源码前失败，exit code 为 1。
- `vswhere` 只找到 `D:\vs2022` 下的 MSVC `14.43.34808`；未找到 `clang-cl.exe`。
- UE 5.8 UBT 明确拒绝 MSVC `14.40.0-14.43.99999`，并要求安装不同 toolchain，例如 `14.50.35717`。
- [ue_niagara_project_system_wrapper.latest.json](ue_niagara_project_system_wrapper.latest.json) 已记录为 `wrapper_build_blocked`。
- 为避免工程打开时强制编译失败，`UE58McpProbe.uproject` 中 `AmaraToonNiagaraAuthoring` 当前保持 disabled；安装合规 toolchain 后再启用并运行 S11 probe。

边界：S11 只证明 wrapper 源码和验证合同已经就位，并证明当前机器缺少 UE 5.8 可接受的 C++ toolchain；它不证明 plugin 已编译、Python class 已暴露、`NiagaraSystem` 内已有 emitter handle、可见 toon FX、Sim Cache、多帧、Baker、Sequencer 绑定、Data Channel payload、rollback manifest 或 MRQ 输出。

## S12-S33 后续本地 gate 摘要

S12-S33 继续沿用 editor-environment `-ExecutePythonScript`、受控 commandlet、command-line MRQ 或 Unreal 外 project-owned source/adherence/layer/flipbook/render-budget manifest generator 路径，所有输出都写入 `toon/*.latest.json` 并由 [validate_toon_package.py](validate_toon_package.py) 校验。

| Gate | 报告 | 当前 evidence | 已证明 | 未证明 |
| --- | --- | --- | --- | --- |
| S12 MRG/MRQ manifest surface | [ue_mrg_manifest_probe.latest.json](ue_mrg_manifest_probe.latest.json) | `mrg_callback_surface_detected` | `MoviePipelineQueue` 与 MRG callback 候选 surface 可见；`LS_EpisodePreview` 与 3 个 shot 可绑定 render manifest 合同 | MRG graph asset、callback 执行、MRQ 出图/hash |
| S13 2D FX layer | [ue_image_plate_2d_fx.latest.json](ue_image_plate_2d_fx.latest.json) | `project_owned_2d_layer_sequence_bound` | project-owned debug material、preview actor、`LS_Shot_010_Dash` 绑定 | Odyssey/Image Plate parity、MRQ 输出、最终合成质量 |
| S16 MRQ preview request | [ue_mrq_preview_render_hash.latest.json](ue_mrq_preview_render_hash.latest.json) | `mrq_render_requested_no_completion` | MRQ job/config/request/callback gate 已达；PNG output setting 已配置 | PNG/hash 输出；当前仍是 no-output blocker |
| S17 MRQ command-line output/hash | [ue_mrq_commandline_preview_hash.latest.json](ue_mrq_commandline_preview_hash.latest.json) | `mrq_commandline_preview_render_hashes` / `nonblack_render_frame` | command-line `MoviePipelinePythonHostExecutor` 路径可输出 1 张非黑 PNG，SHA-256 为 `10c5db30edf82601ef68176995728eed0a70d6091c2aa850b696155e9343e7c1`，`non_black_pixels=11040`、`unique_color_count=35`，runtime diagnostics 记录 S16 proxy/camera 可见且 camera `pitch=-90` | 最终美术质量、project-owned Niagara 可见、beauty/debug 分层 |
| S18A classic CG/cache ingest | [ue_fbx_cache_sequence_ingest.latest.json](ue_fbx_cache_sequence_ingest.latest.json) | `proxy_cache_sequence_bound` | project-owned proxy cache SHA-256、`LV_FbxCacheIngestProbe`、character/camera proxy actor、`LS_Shot_010_Dash` possessable bindings、source-hash/rollback manifest | 真实 FBX/Alembic 导入、真实骨骼动画、transform key curves、ShotGrid 集成、MRQ 输出 |
| S18 NDC toon impact bridge | [ue_ndc_toon_impact_bridge.latest.json](ue_ndc_toon_impact_bridge.latest.json) | `ndc_listener_asset_written` | Niagara Data Channel Python surface、`/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact` listener asset、20 个 `ndc_toon_impact_v1` payload、`LS_Shot_020_Impact` binding manifest | runtime Data Channel write/receipt、可见 Niagara listener、MRQ impact frame、最终质量 |
| S19 two-card 2D FX library | [ue_two_card_fx_library.latest.json](ue_two_card_fx_library.latest.json) | `two_card_nonblack_render_frame` | `LV_TwoCardFXLibraryProbe`、`LS_S19_TwoCardFXLibraryProbe`、focus burst/sword slash 两张 project-owned debug card、command-line MRQ PNG/hash；SHA-256 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`，`non_black_pixels=78575`、`unique_color_count=607`、`cyan_focus=57104`、`magenta_slash=21471` | 最终 toon 合成质量、Odyssey/Image Plate parity、project-owned Niagara 可见、Data Channel payload |
| S20 texture-source 2D FX | [ue_texture_source_2d_fx.latest.json](ue_texture_source_2d_fx.latest.json) | `project_owned_texture_source_png_hashes` | Unreal 外生成两张 project-owned procedural PNG source：focus burst SHA-256 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`，sword slash SHA-256 `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b` | UE Texture2D import、flipbook playback、MRQ output、runtime Data Channel receipt、最终质量 |
| S21 texture/material adherence | [ue_texture_material_adherence.latest.json](ue_texture_material_adherence.latest.json) | `project_owned_texture_material_adherence_manifest` | Unreal 外把 S20 两张 source PNG/hash 映射到 planned Texture2D/material targets，记录 2 个 planned material binding entries，并验证 `transparent_source_pixel_count=458688` 与 source metadata 一致 | UE Texture2D import、material instance binding、Sequencer placement、MRQ output、flipbook playback、最终质量 |
| S22 texture/material import | [ue_texture_material_import.latest.json](ue_texture_material_import.latest.json) | `ue_texture2d_material_binding_assets` | UE 内导入/加载 `TX_FocusBurst_Source`、`TX_SwordSlashArc_Source` 两个 Texture2D，创建 `M_MangaFocusBurst2D_Texture` / `MI_MangaFocusBurst2D_Texture` 与 `M_SwordSlashArc2D_Texture` / `MI_SwordSlashArc2D_Texture`，并绑定 `FXTexture` 参数 | Sequencer placement、MRQ output、flipbook playback、visible Niagara、最终质量 |
| S23 texture-card MRQ | [ue_texture_card_mrq.latest.json](ue_texture_card_mrq.latest.json) | `texture_card_nonblack_render_frame` | UE 内创建/加载 `LV_TextureCardMRQProbe` 与 `LS_S23_TextureCardMRQProbe`，把 S22 两个 material instance 应用到两张 texture-backed card，并通过 command-line MRQ 输出 1 张 PNG/hash；SHA-256 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`，`non_black_pixels=28348`、`unique_color_count=10039`、可见 `cyan_focus` 与 `magenta_slash` | 最终 toon 合成质量、beauty/debug 分层、flipbook playback、visible Niagara、runtime Data Channel receipt |
| S24 texture-card layer split | [ue_texture_card_layer_split.latest.json](ue_texture_card_layer_split.latest.json) | `beauty_debug_proxy_split_manifest` | Unreal 外把 S23 texture-backed MRQ frame 登记为 `beauty_proxy`，把 S19 debug-card MRQ frame 登记为 `debug_proxy`，两层均覆盖 focus burst / sword slash 两个 primitive 和可见 color regions；hashes 为 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`、`d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda` | true UE render layers、AOV output、production compositing quality、flipbook playback、visible Niagara、runtime Data Channel receipt |
| S25 flipbook tile policy | [ue_flipbook_tile_policy.latest.json](ue_flipbook_tile_policy.latest.json) | `flipbook_tile_policy_manifest` | Unreal 外把 S20 source PNG/hash、S23 texture-card MRQ 和 S24 proxy split evidence 映射成 planned flipbook tile policy；两张 source texture 均为 `4x4` tiles、`128x128` tile size、`12` fps，planned frame count 分别为 `8` 与 `6`；`generated_atlas_count=0`、`playback_verified=false`、`new_frames_rendered=0` | generated atlas texture、Flipbook Baker output、UE material playback、MRQ output、runtime Data Channel receipt、visible Niagara、最终质量 |
| S26 flipbook atlas source | [ue_flipbook_atlas_source.latest.json](ue_flipbook_atlas_source.latest.json) | `flipbook_atlas_source_png_hashes` | Unreal 外按 S25 tile policy 生成两张 project-owned atlas PNG/hash：focus atlas SHA-256 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe`，sword slash atlas SHA-256 `c557f9ad3a7bc761de6135078c12e3579c50cec4d511be7c7c814bc9fd908b7b`；`generated_atlas_count=2`、`ue_imported=false`、`playback_verified=false`、`baker_output=false`、`mrq_frames_rendered=0` | UE Texture2D import、Flipbook Baker output、UE material playback、MRQ output、runtime Data Channel receipt、visible Niagara、最终质量 |
| S27 flipbook atlas material import | [ue_flipbook_atlas_material_import.latest.json](ue_flipbook_atlas_material_import.latest.json) | `ue_flipbook_atlas_texture_material_binding_assets` | UE 5.8 内导入/加载两张 S26 atlas PNG 为 Texture2D，并创建/加载两套 flipbook material instance；绑定 `FlipbookTexture`、`FlipbookColumns`、`FlipbookRows`、`FlipbookFrameCount`、`FlipbookFPS`；`texture_imports_created=2`、`materials_bound_in_ue=2`、`atlas_parameter_binding_count=2`、`playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0` | flipbook playback、MRQ output、runtime Data Channel receipt、visible Niagara、true render layers、AOV output、production compositing quality、最终质量 |
| S28 flipbook atlas card MRQ | [ue_flipbook_atlas_card_mrq.latest.json](ue_flipbook_atlas_card_mrq.latest.json) | `flipbook_atlas_card_nonblack_render_frame` | UE 5.8 内把 S27 两套 atlas material instance 应用到静态 2D cards，并通过 command-line `MoviePipelinePythonHostExecutor` 输出 1 张 `640x360` PNG/hash；SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`，`non_black_pixels=24541`、`unique_color_count=9740`，可见 `cyan_focus` 与 `magenta_slash`；`playback_verified=false`、`frame_index_driven=false` | flipbook playback、frame-index animation、runtime Data Channel receipt、visible Niagara、true render layers、AOV output、production compositing quality、最终质量 |
| S29 flipbook atlas frame-index material | [ue_flipbook_atlas_frame_index_material.latest.json](ue_flipbook_atlas_frame_index_material.latest.json) | `ue_flipbook_atlas_frame_index_material_graph_bound` | UE 5.8 内创建/加载两套 `*_FrameIndex` parent material 与 material instance；material graph 记录 `FrameIndexAtlasUV` custom UV node、`FrameIndex` scalar、TextureCoordinate、TextureSampleParameter2D，并绑定 `FlipbookTexture` 与 atlas layout scalar；`frame_index_material_count=2`、`frame_index_graph_bound_count=2`、`frame_index_parameter_binding_count=2`、`playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0` | flipbook playback、rendered frame-index animation、MRQ output、runtime Data Channel receipt、visible Niagara、true render layers、AOV output、production compositing quality、最终质量 |
| S30 flipbook atlas frame-index state MRQ | [ue_flipbook_atlas_frame_index_state_mrq.latest.json](ue_flipbook_atlas_frame_index_state_mrq.latest.json) | `flipbook_atlas_frame_index_state_delta_mrq_frames` | UE 5.8 内把 S29 两套 frame-index material instance 应用到 2D cards，并通过 command-line `MoviePipelinePythonHostExecutor` 输出两个离散 `FrameIndex` 状态；SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`unique_output_hash_count=2`、`frame_index_state_delta_verified=true`、`sequencer_animation_verified=false` | continuous Sequencer-driven animation、runtime Data Channel receipt、visible Niagara、true render layers、AOV output、production compositing quality、最终质量 |
| S31 flipbook atlas runtime playback MRQ | [ue_flipbook_atlas_runtime_playback_mrq.latest.json](ue_flipbook_atlas_runtime_playback_mrq.latest.json) | `flipbook_atlas_runtime_frame_index_playback_mrq_frames` | UE 5.8 内把 runtime time-driven atlas material instances 应用到 2D cards，并通过单个 command-line `MoviePipelinePythonHostExecutor` MRQ job 输出两个 runtime playback frame；SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`frame_index_values=[0,1]`、`runtime_playback_verified=true`、`single_mrq_job_verified=true`、`sequencer_animation_verified=false` | Sequencer-driven material parameter animation、runtime Data Channel receipt、visible Niagara、true render layers、AOV output、production compositing quality、最终质量 |
| S32 flipbook atlas Sequencer parameter MRQ | [ue_flipbook_atlas_sequencer_parameter_mrq.latest.json](ue_flipbook_atlas_sequencer_parameter_mrq.latest.json) | `flipbook_atlas_sequencer_parameter_mrq_frames` | UE 5.8 内把 S29 两套 frame-index material instance 应用到 2D cards，在 `LS_S32_FlipbookAtlasSequencerParameterMRQProbe` 中创建 2 条 Sequencer material parameter tracks，并为 `FrameIndex` 写入 0/1 keyframes；单个 command-line `MoviePipelinePythonHostExecutor` MRQ job 输出两个 Sequencer-driven frame；SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`frame_index_values=[0,1]`、`sequencer_animation_verified=true`、`material_parameter_keyframes_verified=true`、`single_mrq_job_verified=true` | runtime Data Channel receipt、visible Niagara、true render layers、AOV output、production compositing quality、最终质量 |
| S33 flipbook atlas render budget manifest | [ue_flipbook_atlas_render_budget.latest.json](ue_flipbook_atlas_render_budget.latest.json) | `flipbook_atlas_render_budget_manifest` | Unreal 外汇总 S31/S32 existing MRQ playback reports 的 render budget 与 output records；`source_gate_count=2`、`frames_rendered=4`、`mrq_job_count=2`、`output_hash_count=4`、`unique_output_hash_count=2`、`output_total_bytes=421734`、`elapsed_seconds=1.03`、`average_seconds_per_frame=0.258`、`max_seconds_per_frame=0.271`、`new_frames_rendered=0` | 新渲染、runtime Data Channel receipt、visible Niagara、true render layers、AOV output、production compositing quality、最终质量 |

S18A 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_fbx_cache_sequence_ingest.py' `
  -unattended -nop4 -nosplash
```

结果：

- `UnrealEditor-Cmd.exe` 退出码为 0。
- [ue_fbx_cache_sequence_ingest.latest.json](ue_fbx_cache_sequence_ingest.latest.json) 已写出并通过 [ue_fbx_cache_sequence_ingest.schema.json](ue_fbx_cache_sequence_ingest.schema.json)。
- source fixture [fixtures/fbx_cache_sequence_ingest.sample.json](fixtures/fbx_cache_sequence_ingest.sample.json) 的 SHA-256 为 `53ceedb199309c397f8257906919f8f6c3fabc41c340f6e18ebb13425da10ae5`。
- 已创建 `/Game/Amara/Toon/Preview/LV_FbxCacheIngestProbe`。
- 已生成 `HeroA_DCCProxy_S18A` 和 `CineCam_Dash_010_S18A`，并把二者绑定到 `/Game/Amara/Toon/Sequencer/LS_Shot_010_Dash`。
- [../outputs/toon/ingest/S18A_fbx_cache_sequence_ingest_manifest.json](../outputs/toon/ingest/S18A_fbx_cache_sequence_ingest_manifest.json) 已写出 source hash 与 rollback entries。
- 本机 Python surface 中 `MovieSceneSection.get_channels=false`，所以 transform key curves 没有 materialize；当前只证明 section/range 与 binding。

S18 NDC 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_ndc_toon_impact_bridge.py' `
  -unattended -nop4 -nosplash -NoSound -stdout -FullStdOutLogOutput
```

- [ue_ndc_toon_impact_bridge.latest.json](ue_ndc_toon_impact_bridge.latest.json) 已写出并通过 [ue_ndc_toon_impact_bridge.schema.json](ue_ndc_toon_impact_bridge.schema.json)。
- 本机 UE Python surface 可见 `NiagaraDataChannelAsset`、`NiagaraDataChannel`、`NiagaraDataChannelHandler`、`NiagaraDataChannelLibrary`、`NiagaraDataChannelWriter` 与 `NiagaraDataChannelAssetFactoryNew`。
- 已创建或加载 `/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact`，asset class 为 `NiagaraDataChannelAsset`。
- 已基于 [fixtures/ndc_toon_impact_v1.json](fixtures/ndc_toon_impact_v1.json) 生成 20 个 hit payload，frame range 为 `96-102`，并写出 [../outputs/toon/ndc/S18_ndc_toon_impact_binding_manifest.json](../outputs/toon/ndc/S18_ndc_toon_impact_binding_manifest.json)。
- 当前仍未驱动 runtime Data Channel write，也没有 listener receipt counter 或 MRQ impact-frame 输出。

S19 已执行两步命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_two_card_fx_library.py' `
  -unattended -nop4 -nosplash

& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_TwoCardFXLibraryProbe' `
  '-game' `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S19TwoCard' `
  '-LevelSequence=/Game/Amara/Toon/Sequencer/LS_S19_TwoCardFXLibraryProbe.LS_S19_TwoCardFXLibraryProbe' `
  '-AmaraToonMap=/Game/Amara/Toon/Preview/LV_TwoCardFXLibraryProbe' `
  '-windowed' '-resx=640' '-resy=360' '-unattended' '-nop4' '-nosplash'
```

结果：

- [ue_two_card_fx_library.latest.json](ue_two_card_fx_library.latest.json) 已写出并通过 [ue_two_card_fx_library.schema.json](ue_two_card_fx_library.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_TwoCardFXLibraryProbe`，重建 `/Game/Amara/Toon/Sequencer/LS_S19_TwoCardFXLibraryProbe`。
- 已创建两张 project-owned debug material/card：`M_MangaFocusBurst2D_Debug` / `focus_burst_card`、`M_SwordSlashCard2D_Debug` / `sword_slash_card`。
- `sword_slash_card` 的配置曾请求 `op_impact_slash_arc`，setup report 已记录通过 primitive fallback 解析到实际 OperationPlan ID `op_slash_arc`。
- [../outputs/toon/mrq/s19/s19_LS_S19_TwoCardFXLibraryProbe_0000.png](../outputs/toon/mrq/s19/s19_LS_S19_TwoCardFXLibraryProbe_0000.png) 已输出，SHA-256 为 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`。
- decoded pixel analysis 为 `non_black_pixels=78575`、`unique_color_count=607`、`cyan_focus=57104`、`magenta_slash=21471`，因此 evidence level 升级为 `two_card_nonblack_render_frame`。
- 调试中发现空 `MovieScene3DTransformTrack` 会覆盖两张 card 的关卡 transform；S19 setup 改为每次重建 sequence asset，并只保留 possessable binding 与 camera cut。

S20 已执行命令：

```powershell
python toon/scripts/toon_generate_texture_source_2d_fx.py
```

- [ue_texture_source_2d_fx.latest.json](ue_texture_source_2d_fx.latest.json) 已写出并通过 [ue_texture_source_2d_fx.schema.json](ue_texture_source_2d_fx.schema.json)。
- 已生成 [../outputs/toon/textures/s20/tx_focus_burst_source_v1.png](../outputs/toon/textures/s20/tx_focus_burst_source_v1.png)，SHA-256 为 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`，`non_transparent_pixels=44867`。
- 已生成 [../outputs/toon/textures/s20/tx_sword_slash_arc_source_v1.png](../outputs/toon/textures/s20/tx_sword_slash_arc_source_v1.png)，SHA-256 为 `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b`，`non_transparent_pixels=20733`。
- 当前仍未导入 UE Texture2D，没有 flipbook playback、MRQ output、runtime Data Channel receipt 或最终 toon quality。

S21 已执行命令：

```powershell
python toon/scripts/toon_probe_texture_material_adherence.py
```

- [ue_texture_material_adherence.latest.json](ue_texture_material_adherence.latest.json) 已写出并通过 [ue_texture_material_adherence.schema.json](ue_texture_material_adherence.schema.json)。
- 该 manifest 复用 S20 两张 source PNG/hash，生成 `matbind_fx_manga_focus_burst_v1` 与 `matbind_fx_sword_slash_arc_v1` 两个 planned material binding entries。
- 当前仍未执行 UE Texture2D import、material instance binding、Sequencer placement、MRQ output、flipbook playback 或最终 toon quality 验证。

S22 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_texture_material_import.py' `
  -unattended -nop4 -nosplash
```

- [ue_texture_material_import.latest.json](ue_texture_material_import.latest.json) 已写出并通过 [ue_texture_material_import.schema.json](ue_texture_material_import.schema.json)。
- 已导入/加载 `/Game/Amara/Toon/Textures/FX/TX_FocusBurst_Source` 与 `/Game/Amara/Toon/Textures/FX/TX_SwordSlashArc_Source`，asset class 均为 `Texture2D`。
- 已创建 `M_MangaFocusBurst2D_Texture`、`MI_MangaFocusBurst2D_Texture`、`M_SwordSlashArc2D_Texture`、`MI_SwordSlashArc2D_Texture`，并通过 `MaterialEditingLibrary.set_material_instance_texture_parameter_value` 绑定 `FXTexture`。
- 当前仍未把 material instance 放入 S19/S13 card 或 Image Plate，未执行 MRQ output、flipbook playback、visible Niagara 或最终 toon quality 验证。

S23 已执行两步命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_texture_card_mrq.py' `
  -unattended -nop4 -nosplash -NoSound -stdout -FullStdOutLogOutput

& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_TextureCardMRQProbe' `
  '-game' `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S23TextureCard' `
  '-LevelSequence=/Game/Amara/Toon/Sequencer/LS_S23_TextureCardMRQProbe.LS_S23_TextureCardMRQProbe' `
  '-AmaraToonMap=/Game/Amara/Toon/Preview/LV_TextureCardMRQProbe' `
  '-windowed' '-resx=640' '-resy=360' '-unattended' '-nop4' '-nosplash'
```

- [ue_texture_card_mrq.latest.json](ue_texture_card_mrq.latest.json) 已写出并通过 [ue_texture_card_mrq.schema.json](ue_texture_card_mrq.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_TextureCardMRQProbe` 与 `/Game/Amara/Toon/Sequencer/LS_S23_TextureCardMRQProbe`，并创建 camera cut 与 2 个 card sequence binding。
- 已把 `/Game/Amara/Toon/Materials/FX2D/MI_MangaFocusBurst2D_Texture` 与 `/Game/Amara/Toon/Materials/FX2D/MI_SwordSlashArc2D_Texture` 应用到两张 texture-backed card；S23 card 的 `source_sha256` 与 S22 source hash 列表一致。
- [../outputs/toon/mrq/s23/s23_LS_S23_TextureCardMRQProbe_0000.png](../outputs/toon/mrq/s23/s23_LS_S23_TextureCardMRQProbe_0000.png) 已输出，SHA-256 为 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`。
- decoded pixel analysis 为 `non_black_pixels=28348`、`unique_color_count=10039`，可见 color regions 为 `cyan_focus` 与 `magenta_slash`，因此 evidence level 升级为 `texture_card_nonblack_render_frame`。
- [../outputs/toon/mrq/s23/s23_texture_card_render_manifest.json](../outputs/toon/mrq/s23/s23_texture_card_render_manifest.json) 已记录 S23 render budget：`frames_rendered=1`、`seconds_per_frame=0.48`、`output_total_bytes=125725`。
- 当前仍未证明最终 toon 合成质量、beauty/debug render-layer split、flipbook playback、visible project-owned Niagara、runtime Data Channel receipt 或 final-frame production readiness。

S24 已执行命令：

```powershell
python toon/scripts/toon_probe_texture_card_layer_split.py
```

- [ue_texture_card_layer_split.latest.json](ue_texture_card_layer_split.latest.json) 已写出并通过 [ue_texture_card_layer_split.schema.json](ue_texture_card_layer_split.schema.json)。
- `beauty_proxy` 复用 S23 texture-backed MRQ PNG/hash：`4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`。
- `debug_proxy` 复用 S19 debug-card MRQ PNG/hash：`d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`。
- `new_frames_rendered=0`，所以 S24 只证明 beauty/debug proxy split manifest，不证明 true UE render layers、AOV output、production compositing quality、flipbook playback、visible project-owned Niagara、runtime Data Channel receipt 或 final toon quality。

S25 已执行命令：

```powershell
python toon/scripts/toon_probe_flipbook_tile_policy.py
```

- [ue_flipbook_tile_policy.latest.json](ue_flipbook_tile_policy.latest.json) 已写出并通过 [ue_flipbook_tile_policy.schema.json](ue_flipbook_tile_policy.schema.json)。
- `fx_manga_focus_burst_v1` policy 复用 S20 `tx_focus_burst_source_v1` PNG/hash `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`，planned tile grid 为 `4x4`、tile size 为 `128x128`、planned frame count 为 `8`、planned fps 为 `12`。
- `fx_sword_slash_arc_v1` policy 复用 S20 `tx_sword_slash_arc_source_v1` PNG/hash `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b`，planned tile grid 为 `4x4`、tile size 为 `128x128`、planned frame count 为 `6`、planned fps 为 `12`。
- `generated_atlas_count=0`、`playback_verified=false`、`new_frames_rendered=0`，所以 S25 只证明 planned flipbook tile policy manifest，不证明 generated atlas、Flipbook Baker output、UE material playback、MRQ output、visible project-owned Niagara、runtime Data Channel receipt 或 final toon quality。

S26 已执行命令：

```powershell
python toon/scripts/toon_generate_flipbook_atlas_source.py
```

- [ue_flipbook_atlas_source.latest.json](ue_flipbook_atlas_source.latest.json) 已写出并通过 [ue_flipbook_atlas_source.schema.json](ue_flipbook_atlas_source.schema.json)。
- 已生成 [../outputs/toon/textures/s26/fba_tx_focus_burst_source_v1_source_v1.png](../outputs/toon/textures/s26/fba_tx_focus_burst_source_v1_source_v1.png)，SHA-256 为 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe`，`non_transparent_pixels=21007`。
- 已生成 [../outputs/toon/textures/s26/fba_tx_sword_slash_arc_source_v1_source_v1.png](../outputs/toon/textures/s26/fba_tx_sword_slash_arc_source_v1_source_v1.png)，SHA-256 为 `c557f9ad3a7bc761de6135078c12e3579c50cec4d511be7c7c814bc9fd908b7b`，`non_transparent_pixels=7560`。
- 两张 atlas 均按 S25 `4x4` tile grid、`128x128` tile size、`12` fps policy 生成；focus planned frame count 为 `8`，sword slash planned frame count 为 `6`。
- `ue_imported=false`、`playback_verified=false`、`baker_output=false`、`mrq_frames_rendered=0`，所以 S26 只证明 generated atlas source PNG/hash，不证明 UE Texture2D import、Flipbook Baker output、UE material playback、MRQ output、visible project-owned Niagara、runtime Data Channel receipt 或 final toon quality。

S27 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_flipbook_atlas_material_import.py' `
  -unattended -nop4 -nosplash
```

- [ue_flipbook_atlas_material_import.latest.json](ue_flipbook_atlas_material_import.latest.json) 已写出并通过 [ue_flipbook_atlas_material_import.schema.json](ue_flipbook_atlas_material_import.schema.json)。
- 已导入/加载 `/Game/Amara/Toon/Textures/FX/Flipbooks/TX_FocusBurst_Atlas` 与 `/Game/Amara/Toon/Textures/FX/Flipbooks/TX_SwordSlashArc_Atlas`。
- 已创建/加载 `/Game/Amara/Toon/Materials/FX2D/MI_MangaFocusBurst2D_Flipbook` 与 `/Game/Amara/Toon/Materials/FX2D/MI_SwordSlashArc2D_Flipbook`，并绑定 `FlipbookTexture` 与四个 atlas scalar 参数。
- `playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`，所以 S27 只证明 UE atlas Texture2D import/material parameter binding，不证明 flipbook playback、MRQ output、visible project-owned Niagara、runtime Data Channel receipt、true render layers/AOV 或 final toon quality。

S28 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_flipbook_atlas_card_mrq.py' `
  -unattended -nop4 -nosplash -NoSound -stdout -FullStdOutLogOutput

& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_FlipbookAtlasCardMRQProbe' `
  '-game' `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S28AtlasCard' `
  '-LevelSequence=/Game/Amara/Toon/Sequencer/LS_S28_FlipbookAtlasCardMRQProbe.LS_S28_FlipbookAtlasCardMRQProbe' `
  '-AmaraToonMap=/Game/Amara/Toon/Preview/LV_FlipbookAtlasCardMRQProbe' `
  '-windowed' '-resx=640' '-resy=360' '-unattended' '-nop4' '-nosplash' '-stdout' '-FullStdOutLogOutput'
```

- [ue_flipbook_atlas_card_mrq.latest.json](ue_flipbook_atlas_card_mrq.latest.json) 已写出并通过 [ue_flipbook_atlas_card_mrq.schema.json](ue_flipbook_atlas_card_mrq.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_FlipbookAtlasCardMRQProbe` 与 `/Game/Amara/Toon/Sequencer/LS_S28_FlipbookAtlasCardMRQProbe`。
- 已把 `/Game/Amara/Toon/Materials/FX2D/MI_MangaFocusBurst2D_Flipbook` 与 `/Game/Amara/Toon/Materials/FX2D/MI_SwordSlashArc2D_Flipbook` 应用到两张静态 2D cards，并由 `AmaraToonS28FlipbookAtlasCardMRQExecutor` 输出 [../outputs/toon/mrq/s28/s28_LS_S28_FlipbookAtlasCardMRQProbe_0000.png](../outputs/toon/mrq/s28/s28_LS_S28_FlipbookAtlasCardMRQProbe_0000.png)。
- SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`；pixel analysis 为 `640x360`、`non_black_pixels=24541`、`unique_color_count=9740`，可见 `cyan_focus` 与 `magenta_slash`；`playback_verified=false`、`frame_index_driven=false`，所以 S28 只证明静态 atlas-backed 2D card MRQ PNG/hash，不证明 flipbook playback、frame-index animation、visible project-owned Niagara、runtime Data Channel receipt、true render layers/AOV 或 final toon quality。

S29 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_flipbook_atlas_frame_index_material.py' `
  -unattended -nop4 -nosplash
```

- [ue_flipbook_atlas_frame_index_material.latest.json](ue_flipbook_atlas_frame_index_material.latest.json) 已写出并通过 [ue_flipbook_atlas_frame_index_material.schema.json](ue_flipbook_atlas_frame_index_material.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Materials/FX2D/M_MangaFocusBurst2D_FrameIndex`、`MI_MangaFocusBurst2D_FrameIndex`、`M_SwordSlashArc2D_FrameIndex` 与 `MI_SwordSlashArc2D_FrameIndex`。
- 两套 material graph 均记录 `MaterialExpressionTextureSampleParameter2D`、`MaterialExpressionScalarParameter.FrameIndex`、`MaterialExpressionTextureCoordinate` 与 `MaterialExpressionCustom.FrameIndexAtlasUV`；material instance 绑定 `FlipbookTexture`、`FrameIndex`、`FlipbookColumns`、`FlipbookRows`、`FlipbookFrameCount` 与 `FlipbookFPS`。
- `highest_evidence_level=ue_flipbook_atlas_frame_index_material_graph_bound`、`frame_index_material_count=2`、`frame_index_graph_bound_count=2`、`frame_index_parameter_binding_count=2`；`playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`，所以 S29 只证明 frame-index atlas material graph/parameter setup，不证明 flipbook playback、rendered frame-index animation、visible project-owned Niagara、runtime Data Channel receipt、true render layers/AOV 或 final toon quality。

S30 已执行两步命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_flipbook_atlas_frame_index_state_mrq.py' `
  -unattended -nop4 -nosplash

& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_FlipbookAtlasFrameIndexMRQProbe' `
  '-game' `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S30FrameIndexState' `
  '-LevelSequence=/Game/Amara/Toon/Sequencer/LS_S30_FlipbookAtlasFrameIndexMRQProbe.LS_S30_FlipbookAtlasFrameIndexMRQProbe' `
  '-AmaraToonMap=/Game/Amara/Toon/Preview/LV_FlipbookAtlasFrameIndexMRQProbe' `
  '-windowed' '-resx=640' '-resy=360' '-unattended' '-nop4' '-nosplash' '-stdout' '-FullStdOutLogOutput'
```

- [ue_flipbook_atlas_frame_index_state_mrq.latest.json](ue_flipbook_atlas_frame_index_state_mrq.latest.json) 已写出并通过 [ue_flipbook_atlas_frame_index_state_mrq.schema.json](ue_flipbook_atlas_frame_index_state_mrq.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_FlipbookAtlasFrameIndexMRQProbe` 与 `/Game/Amara/Toon/Sequencer/LS_S30_FlipbookAtlasFrameIndexMRQProbe`。
- `AmaraToonS30FrameIndexStateMRQExecutor` 在 `-game` command-line MRQ 中避开 editor-only `EditorAssetLibrary` / `MaterialEditingLibrary` 路径，改用 runtime dynamic material instance 对两张 card 设置离散 `FrameIndex` 状态。
- 已输出 [../outputs/toon/mrq/s30/s30_LS_S30_FlipbookAtlasFrameIndexMRQProbe_frame_index_state_000_0000.png](../outputs/toon/mrq/s30/s30_LS_S30_FlipbookAtlasFrameIndexMRQProbe_frame_index_state_000_0000.png) 与 [../outputs/toon/mrq/s30/s30_LS_S30_FlipbookAtlasFrameIndexMRQProbe_frame_index_state_001_0001.png](../outputs/toon/mrq/s30/s30_LS_S30_FlipbookAtlasFrameIndexMRQProbe_frame_index_state_001_0001.png)。
- SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`；pixel analysis 均为 `640x360` decoded nonblack frame，且均可见 `cyan_focus` 与 `magenta_slash`。
- `frame_index_state_delta_verified=true`、`playback_verified=true` 只限定为离散 FrameIndex state-delta MRQ evidence；`sequencer_animation_verified=false`、`render_layer_aov_output=false`，所以 S30 不证明 continuous Sequencer-driven animation、visible project-owned Niagara、runtime Data Channel receipt、true render layers/AOV 或 final toon quality。

S31 已执行两步命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_flipbook_atlas_runtime_playback_mrq.py' `
  -unattended -nop4 -nosplash

& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_FlipbookAtlasRuntimePlaybackMRQProbe' `
  '-game' `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S31RuntimePlayback' `
  '-LevelSequence=/Game/Amara/Toon/Sequencer/LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe.LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe' `
  '-AmaraToonMap=/Game/Amara/Toon/Preview/LV_FlipbookAtlasRuntimePlaybackMRQProbe' `
  '-windowed' '-resx=640' '-resy=360' '-unattended' '-nop4' '-nosplash' '-stdout' '-FullStdOutLogOutput'
```

- [ue_flipbook_atlas_runtime_playback_mrq.latest.json](ue_flipbook_atlas_runtime_playback_mrq.latest.json) 已写出并通过 [ue_flipbook_atlas_runtime_playback_mrq.schema.json](ue_flipbook_atlas_runtime_playback_mrq.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_FlipbookAtlasRuntimePlaybackMRQProbe` 与 `/Game/Amara/Toon/Sequencer/LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe`。
- `AmaraToonS31RuntimePlaybackMRQExecutor` 在 `-game` command-line MRQ 中使用单个 job 输出 runtime time-driven atlas playback frames；setup material graph 使用 `MaterialExpressionTime` 与 `MaterialExpressionCustom.RuntimeFrameIndexAtlasUV`，不创建 Sequencer material parameter tracks。
- 已输出 [../outputs/toon/mrq/s31/s31_LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe_0000.png](../outputs/toon/mrq/s31/s31_LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe_0000.png) 与 [../outputs/toon/mrq/s31/s31_LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe_0001.png](../outputs/toon/mrq/s31/s31_LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe_0001.png)。
- SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；pixel analysis 均为 `640x360` decoded nonblack frame，且均可见 `cyan_focus` 与 `magenta_slash`。
- `runtime_playback_verified=true`、`single_mrq_job_verified=true`、`frame_index_values=[0,1]` 只限定为 runtime material time-node atlas playback MRQ evidence；`sequencer_animation_verified=false`、`render_layer_aov_output=false`，所以 S31 不证明 Sequencer-driven material parameter animation、visible project-owned Niagara、runtime Data Channel receipt、true render layers/AOV 或 final toon quality。

S32 已执行两步命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_flipbook_atlas_sequencer_parameter_mrq.py' `
  -unattended -nop4 -nosplash

& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_FlipbookAtlasSequencerParameterMRQProbe' `
  '-game' `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S32SequencerParameter' `
  '-LevelSequence=/Game/Amara/Toon/Sequencer/LS_S32_FlipbookAtlasSequencerParameterMRQProbe.LS_S32_FlipbookAtlasSequencerParameterMRQProbe' `
  '-AmaraToonMap=/Game/Amara/Toon/Preview/LV_FlipbookAtlasSequencerParameterMRQProbe' `
  '-windowed' '-resx=640' '-resy=360' '-unattended' '-nop4' '-nosplash' '-stdout' '-FullStdOutLogOutput'
```

- [ue_flipbook_atlas_sequencer_parameter_mrq.latest.json](ue_flipbook_atlas_sequencer_parameter_mrq.latest.json) 已写出并通过 [ue_flipbook_atlas_sequencer_parameter_mrq.schema.json](ue_flipbook_atlas_sequencer_parameter_mrq.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_FlipbookAtlasSequencerParameterMRQProbe` 与 `/Game/Amara/Toon/Sequencer/LS_S32_FlipbookAtlasSequencerParameterMRQProbe`。
- `toon_probe_flipbook_atlas_sequencer_parameter_mrq.py` 在 Sequencer 中为两张 card 创建 material parameter tracks，并把 `FrameIndex` 在 frame 0/1 keyed 为 0/1。
- `AmaraToonS32SequencerParameterMRQExecutor` 在 `-game` command-line MRQ 中使用单个 job 输出 Sequencer material parameter playback frames。
- 已输出 [../outputs/toon/mrq/s32/s32_LS_S32_FlipbookAtlasSequencerParameterMRQProbe_0000.png](../outputs/toon/mrq/s32/s32_LS_S32_FlipbookAtlasSequencerParameterMRQProbe_0000.png) 与 [../outputs/toon/mrq/s32/s32_LS_S32_FlipbookAtlasSequencerParameterMRQProbe_0001.png](../outputs/toon/mrq/s32/s32_LS_S32_FlipbookAtlasSequencerParameterMRQProbe_0001.png)。
- SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；pixel analysis 均为 `640x360` decoded nonblack frame，且均可见 `cyan_focus` 与 `magenta_slash`。
- `sequencer_animation_verified=true`、`material_parameter_keyframes_verified=true`、`single_mrq_job_verified=true`、`frame_index_values=[0,1]` 只限定为 Sequencer material parameter MRQ evidence；`runtime_data_channel_receipt=false`、`visible_niagara=false`、`render_layer_aov_output=false`，所以 S32 不证明 visible project-owned Niagara、runtime Data Channel receipt、true render layers/AOV 或 final toon quality。

S33 已执行命令：

```powershell
python toon/scripts/toon_probe_flipbook_atlas_render_budget.py
```

- [ue_flipbook_atlas_render_budget.latest.json](ue_flipbook_atlas_render_budget.latest.json) 已写出并通过 [ue_flipbook_atlas_render_budget.schema.json](ue_flipbook_atlas_render_budget.schema.json)。
- 该 manifest 在 Unreal 外读取 S31/S32 latest reports，不执行 UE 编辑、不启动 MRQ、不生成新帧；`new_frames_rendered=0`。
- `source_gate_count=2`、`frames_rendered=4`、`mrq_frames_rendered=4`、`mrq_job_count=2`、`output_hash_count=4`、`unique_output_hash_count=2`、`output_total_bytes=421734`。
- Render budget 记录 `elapsed_seconds=1.03`、`average_seconds_per_frame=0.258`、`max_seconds_per_frame=0.271`、`max_bytes_per_frame=105433.5`，advisory thresholds 为 `max_seconds_per_frame=120.0`、`max_bytes_per_frame=5000000`，当前 `within_advisory_budget=true`。
- S33 只证明 S31/S32 两个小型 playback MRQ gate 的 render-budget governance；`runtime_data_channel_receipt=false`、`visible_niagara=false`、`render_layer_aov_output=false`、`final_toon_quality_verified=false`，所以它不证明 Data Channel receipt、visible Niagara、true render layers/AOV、production compositing quality 或 final toon quality。

结论：**研究包、UE 工程载体、UE 5.8 editor、UE Python commandlet smoke、S2 Sequencer sandbox、S3 Niagara placeholder assets、S4 API surface、S5 asset-shell apply、S6 preview component/capture attempt、S7 template-source duplication/capture attempt、S8 lifecycle/capture diagnostics、S9 editor-environment/D3D12 immediate Sim Cache、S10 project-owned Niagara asset shell authoring、S12 MRG manifest surface、S13 2D FX layer binding、S16 MRQ request/no-output blocker、S17 command-line MRQ 非黑 PNG/hash、S18A proxy/cache sequence ingest、S18 NDC listener/payload binding manifest、S19 two-card 2D FX library 非黑 PNG/hash、S20 texture-source 2D FX PNG/hash、S21 source-bound texture/material adherence manifest、S22 UE Texture2D/material binding asset、S23 texture-backed 2D card MRQ 非黑 PNG/hash、S24 beauty/debug proxy split manifest、S25 flipbook tile policy manifest、S26 flipbook atlas source PNG/hash、S27 UE atlas Texture2D/material parameter binding、S28 静态 atlas-backed 2D card command-line MRQ PNG/hash、S29 frame-index atlas material graph/parameter setup、S30 离散 FrameIndex state-delta MRQ PNG/hash、S31 单个 MRQ job runtime time-driven atlas playback PNG/hash、S32 Sequencer material parameter MRQ PNG/hash、S33 S31/S32 playback render-budget manifest 都已有结构化证据；S11 wrapper 仍被本机 C++ toolchain 阻塞。下一步优先级是 true MRQ/MRG beauty/debug render-layer 或 AOV output，其次是 S18 NDC runtime write/receipt、S18A 的真实 FBX/Alembic 或 transform curve materialization。**

## 下一步环境门槛

1. 安装或指向 UE 5.8 支持的 C++ toolchain（例如 MSVC `14.50.35717` 或可用 `clang-cl`），再启用 `AmaraToonNiagaraAuthoring` 并运行 S11 wrapper probe；不要把 template-derived asset 当最终 primitive。
2. 在 editor-environment 或 Sequencer evaluation 路径下验证 multi-frame Sim Cache、cache track 绑定和 deterministic 重跑。
3. 验证 `SM_SwordSlashArc_BakerProbe` / `SM_SwordSlashArc_TemplateDerived_BakerProbe` 是否有可读 geometry/pixels；若仍为空，记录 renderer readback 或 Baker 参数边界。
4. 把 `fx_manga_focus_burst_v1`、`fx_sword_slash_arc_v1`、`ndc_toon_impact_v1`、`fx_aura_loop_v1`、`fx_magic_circle_ground_v1` 绑定到对应 shot。
5. 让 S18A 从 proxy JSON cache 升级到私有授权 FBX/Alembic 或稳定 transform curve materialization。
6. 生成 skip-render manifest，记录 sequence assets、primitive placeholders、cache/bake assets、ingest source hash、rollback entries。
7. 把 S24 proxy split / S28 static atlas-card gate / S30 discrete FrameIndex state-delta gate / S31-S33 playback 与 render-budget manifest 升级到 true MRQ/MRG beauty/debug render-layer 或 AOV output，再复用到 Data Channel impact frame 和 project-owned visible Niagara evidence。
8. 继续把输出 hash、像素统计和可见性诊断写入 render manifest。

## 不应声称的内容

- 不应声称 `toon/` 自身包含 UE `.uasset`；`.uasset` 只在 `UE58McpProbe/Content/Amara/Toon/` sandbox 下生成。
- 不应声称 3-shot spike 已渲染。
- 不应声称 runtime Data Channel write、listener receipt counter 或 impact-frame MRQ 输出已在 editor 中验证；S18 当前只证明 listener asset、payload contract 和 binding manifest。
- 不应声称 MRQ 已输出最终 toon FX 或最终合成质量；S17 只证明 command-line 非黑 debug 2D layer PNG/hash，S19 只证明 two-card debug 2D FX library PNG/hash，S20 只证明 procedural source PNG/hash，S21 只证明 source-bound planned material adherence manifest，S22 只证明 UE Texture2D import/material instance texture binding assets，S23 只证明 texture-backed 2D card command-line MRQ PNG/hash，S24 只证明 beauty/debug proxy split manifest，S25 只证明 planned flipbook tile policy manifest，S26 只证明 generated atlas source PNG/hash，S27 只证明 UE atlas Texture2D/material parameter binding，S28 只证明静态 atlas-backed 2D card command-line MRQ PNG/hash，S29 只证明 frame-index atlas material graph/parameter setup，S30 只证明两个离散 FrameIndex 状态的 MRQ PNG/hash/pixel delta，S31/S32 只证明 playback MRQ PNG/hash/frame-index estimate，S33 只证明 S31/S32 existing playback evidence 的 render-budget manifest。
- 不应声称 S18A 已导入真实 FBX/Alembic、真实骨骼动画或稳定 transform curves；当前只是 project-owned JSON proxy cache、actor binding、source hash 和 rollback manifest。
- 不应声称 commandlet/NullRHI 路径已经能产生 Sim Cache 帧；S9 的正向证据只来自 editor-environment + D3D12。
- 不应声称 S11 C++ wrapper 已编译或已在 Unreal Python 中可见；当前只证明 wrapper 源码存在，且本机 MSVC `14.43.34808` 被 UE 5.8 UBT 拒绝。
- 不应声称 project-owned toon Niagara FX、multi-frame Sim Cache、Flipbook Baker 可用 texture/static mesh、Lightweight emitter 可见 FX、SVT/VDB 导入、Substrate material、Sequencer cache 绑定或最终 MRQ 成片已完成；当前只证明 API surface、asset shells、preview world、component spawn/tick、engine template source duplication、commandlet lifecycle blocker、editor-exec 下 template-derived immediate Sim Cache 1 帧、project-owned NiagaraEmitter/NiagaraSystem asset shell 写入、S11 wrapper build blocker、S17 nonblack debug-layer MRQ hash、S19 two-card debug 2D FX MRQ hash、S23 texture-backed 2D card MRQ hash、S24 beauty/debug proxy split manifest、S25 planned flipbook tile policy manifest、S26 generated atlas source PNG/hash、S27 UE atlas Texture2D/material parameter binding、S28 静态 atlas-backed 2D card MRQ hash、S29 frame-index atlas material graph/parameter setup、S30 两个离散 FrameIndex 状态的 MRQ hash/pixel delta、S31 runtime playback MRQ hash、S32 Sequencer parameter MRQ hash，以及 S33 playback render-budget manifest。
