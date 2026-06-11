# 本地 UE 实测环境探针

日期：2026-06-08

S68 更新：`ue_mrg_ue_internal_composite_quality_release_blocker.latest.json` 已把 S57 blank human-review result blocker 与 S67 blank production-validation result blocker 合并为 `mrg_ue_internal_composite_quality_release_blocker`。当前 `quality_release_blocker_count=2`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`validation_decision=pending`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明 quality release 仍被缺失的 completed human review result 与 completed production compositing validation result 阻塞，不证明质量通过。

S69 更新：`ue_mrg_ue_internal_composite_dual_result_completion_handoff.latest.json` 已把 S56/S66 两个 blank intake artifact 与 S68 release blocker 绑定成 manual completion handoff。当前 `intake_artifact_count=2`、`completion_requirement_count=9`、`manual_completion_handoff_recorded=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明本地 handoff/哈希校验已落地，不证明人工结果或质量通过。

S72 更新：`ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.latest.json` 已把 S71 blocker 转成当前 completed-artifact submission preflight。当前 `expected_submission_file_count=2`、`existing_submission_file_count=0`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`missing_completed_artifact_count=2`、`completed_artifacts_available_for_validation=false`、`completed_result_artifact_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明未来提交路径已登记且当前仍缺文件。

S74 更新：`ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.latest.json` 已把 S73 content contract 转成当前 content-validation blocker。当前 `content_validation_blocker_row_count=2`、`content_validation_attempted_count=0`、`existing_submission_file_count=0`、`content_validated_artifact_count=0`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`completed_artifact_content_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明未来 S56/S66 completed artifacts 仍缺失导致内容验证不能运行，不能写成已完成审查或 production validation。

S75 更新：`ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition.latest.json` 已把 S74 content-validation blocker 转成当前 retry-precondition blocker。当前 `content_validation_retry_precondition_row_count=2`、`content_validation_retry_allowed_count=0`、`content_validation_retry_blocked_count=2`、`content_validation_retry_attempted_count=0`、`content_validation_attempted_count=0`、`existing_submission_file_count=0`、`content_validated_artifact_count=0`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`content_validation_retry_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明未来 S56/S66 completed artifacts 仍缺失导致内容验证重试前置条件不满足，不能写成已完成审查或 production validation。

S76 更新：`ue_ndc_runtime_cpp_helper_build_retry_precondition.latest.json` 已把 S58 no-retry toolchain inventory 转成当前 BuildPlugin retry-precondition blocker。当前 `build_retry_precondition_row_count=2`、`build_retry_allowed_count=0`、`build_retry_blocked_count=2`、`build_retry_attempted_count=0`、`build_retry_allowed=false`、`build_retry_blocked=true`、`build_retry_attempted=false`、`build_attempted=false`、`helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明当前缺少 supported MSVC `14.50.35717` 或 `clang-cl` 导致 S44 BuildPlugin retry 前置条件不满足，不能写成已重跑 BuildPlugin、helper 已编译、runtime Data Channel receipt 或 final toon quality。

S73 更新：`ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.latest.json` 已把 S72 missing-path preflight 转成 completed-artifact Markdown content contract。当前 `content_contract_count=2`、`required_markdown_artifact_count=2`、`total_required_field_count=14`、`existing_submission_file_count=0`、`content_validated_artifact_count=0`、`completed_result_artifact_count=0`、`completed_artifact_content_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明未来 S56/S66 completed artifacts 的内容形状已登记，不能写成已完成审查或 production validation。

S71 更新：`ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.latest.json` 已把 S70 contract 转成当前 completed-artifact validation blocker。当前 `artifact_validation_blocker_row_count=2`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`missing_completed_artifact_count=2`、`completed_artifacts_available_for_validation=false`、`completed_result_artifact_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明当前没有可验证的 completed result artifact。

S70 更新：`ue_mrg_ue_internal_composite_completed_result_artifact_contract.latest.json` 已把 S69 handoff 转成未来 completed artifacts 的验收合同。当前 `artifact_contract_count=2`、`completed_result_artifact_count=0`、`ready_to_validate_completed_artifacts=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这只证明未来提交格式和源 intake hash 约束已明确。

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

## S12-S41 后续本地 gate 摘要

S12-S41 继续沿用 editor-environment `-ExecutePythonScript`、受控 commandlet、command-line MRQ、Unreal 内 runtime call-surface/diagnostics/layout-reference/asset-internals/handler-context probe 或 Unreal 外 project-owned source/adherence/layer/flipbook/render-budget/callback/impact-frame reuse manifest generator 路径，所有输出都写入 `toon/*.latest.json` 并由 [validate_toon_package.py](validate_toon_package.py) 校验。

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
| S34 flipbook atlas layer/AOV MRQ | [ue_flipbook_atlas_layer_aov_mrq.latest.json](ue_flipbook_atlas_layer_aov_mrq.latest.json) | `flipbook_atlas_true_mrq_layer_outputs` | UE 5.8 内创建 beauty/debug 两套 layer maps 与 sequences，通过两个 command-line `MoviePipelinePythonHostExecutor` MRQ jobs 输出 4 张 fresh `640x360` PNG/hash；beauty hashes 为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`、`0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，debug hash 为 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`；`layer_count=2`、`frames_rendered=4`、`mrq_job_count=2`、`new_frames_rendered=4`、`render_layer_aov_output=true` | MRG AOV callback output、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量 |
| S35 flipbook atlas MRG callback manifest | [ue_flipbook_atlas_mrg_callback_manifest.latest.json](ue_flipbook_atlas_mrg_callback_manifest.latest.json) | `mrq_executor_callback_manifest_over_mrq_layers` | Unreal 外读取 S12 callback surface discovery 与 S34 layer outputs，生成 MRQ executor callback manifest；`callback_record_count=2`、`frames_rendered=4`、`mrq_job_count=2`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=418665`、`new_frames_rendered=0`、`mrq_executor_callback_manifest=true`、`movie_graph_callback_executed=false`、`render_layer_aov_output=true`、`mrg_aov_output=false` | true Movie Render Graph callback execution、MRG AOV output、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量 |
| S36 NDC impact-frame reuse manifest | [ue_ndc_impact_frame_reuse_manifest.latest.json](ue_ndc_impact_frame_reuse_manifest.latest.json) | `ndc_impact_frame_reuse_manifest_over_mrq_layers` | Unreal 外读取 S18 `NDC_ToonImpact` payload/binding evidence 与 S35/S34 MRQ layer output hashes，生成 20 个 payload-to-frame assignments；`source_gate_count=2`、`payload_count=20`、`assigned_payload_count=20`、`frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=418665`、`new_frames_rendered=0`、`runtime_payload_write=false`、`runtime_data_channel_receipt=false`、`impact_frame_rendered=false` | runtime Data Channel writes、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、true Movie Render Graph callback execution、MRG AOV output、production compositing quality、最终质量 |
| S37 NDC runtime write/read receipt probe | [ue_ndc_runtime_write_receipt_probe.latest.json](ue_ndc_runtime_write_receipt_probe.latest.json) | `ndc_runtime_write_read_surface_blocked` | UE 5.8 内读取 S18/S36 evidence，确认 NDC runtime Python surface 可见：`NiagaraDataChannelSearchParameters=true`、`NDCAccessContextInst=true`、`write_to_niagara_data_channel=true`、`read_from_niagara_data_channel=true`、`get_data_channel_element_count=true`、writer/reader variable methods 可见；实际 write attempt 中 `write_to_niagara_data_channel` 返回 `None`，read count 为 `0`；`payload_count=20`、`runtime_payload_write_attempted=true`、`runtime_writer_created=false`、`runtime_payload_write_succeeded=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false` | runtime Data Channel receipt、payload write success、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S38 NDC runtime context diagnostics | [ue_ndc_runtime_context_diagnostics.latest.json](ue_ndc_runtime_context_diagnostics.latest.json) | `ndc_runtime_context_diagnostics_no_receipt` | UE 5.8 内读取 S18/S37 evidence，记录 NDC runtime method docstrings、`NiagaraDataChannelSearchParameters` / `NDCAccessContextInst` / `NiagaraDataChannelReference` struct probes 与 `NDC_ToonImpact` asset property probes；`method_diagnostic_count=6`、`struct_diagnostic_count=3`、`asset_property_probe_count=12`、`layout_signal_count=0`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false` | runtime Data Channel receipt、payload write success、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S39 NDC runtime layout/reference probe | [ue_ndc_runtime_layout_reference_probe.latest.json](ue_ndc_runtime_layout_reference_probe.latest.json) | `ndc_runtime_layout_reference_configured_no_writer` | UE 5.8 内读取 S18/S37/S38 evidence，设置 `NiagaraDataChannelReference.data_channel`、`custom_access_context`、`access_context` 与 `NiagaraDataChannelSearchParameters.location` / `override_location`；`layout_reference_configured=true`、`writer_creation_attempted=true`、`writer_count_requested=0`、`runtime_writer_created=false`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false`；primary blocker 仍为 writer 返回 `None` | payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S40 NDC runtime asset-internals probe | [ue_ndc_runtime_asset_internals_probe.latest.json](ue_ndc_runtime_asset_internals_probe.latest.json) | `ndc_runtime_asset_internals_handler_surface_detected` | UE 5.8 内读取 S18/S37/S38/S39 evidence，扫描 9 个 NDC symbols、8 个 class probes、20 个 asset property probes、20 个 asset member probes 与 8 个 registry tags；`NiagaraDataChannelHandler` class surface 可见且 exposes reader/writer methods，但 class abstract，`NDC_ToonImpact.data_channel` 仍为 null；`handler_surface_detected=true`、`data_channel_internal_object_detected=false`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false` | writer allocation、payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S41 NDC runtime handler/context probe | [ue_ndc_runtime_handler_context_probe.latest.json](ue_ndc_runtime_handler_context_probe.latest.json) | `ndc_runtime_handler_context_no_handler_acquired` | UE 5.8 内读取 S18/S37/S38/S39/S40 evidence，测试 world/subsystem/asset handler acquisition surfaces；`world_context_attempt_count=2`、`handler_acquisition_attempt_count=18`、`handler_acquired=false`、`zero_count_writer_attempted=false`、`runtime_writer_created=false`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false` | writer allocation、payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S42 NDC runtime source-route map | [ue_ndc_runtime_source_route_map.latest.json](ue_ndc_runtime_source_route_map.latest.json) | `ndc_runtime_source_route_map_cpp_helper_candidate` | Unreal 外读取 S18/S37/S38/S39/S40/S41 evidence，并扫描本机 UE 5.8 Niagara source；`recommended_route_id=cpp_raw_channel_create_writer`、`required_source_file_count=4`、`route_candidate_count=4`、`raw_channel_create_writer_detected=true`、`asset_get_route_detected=true`、`pcg_sample_detected=true`、`runtime_payload_write_attempted=false`、`runtime_writer_created=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0` | compiled helper availability、writer allocation、payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S43 NDC runtime C++ helper source | [ue_ndc_runtime_cpp_helper_source.latest.json](ue_ndc_runtime_cpp_helper_source.latest.json) | `ndc_runtime_cpp_helper_source_authored_toolchain_blocked` | Unreal 外读取 S42 source-route map 与 S11 wrapper build blocker，并扫描 `AmaraToonNiagaraAuthoring` source；`helper_function_name=ProbeNdcRawChannelWriterRouteJson`、`required_symbol_count=14`、`required_symbols_detected=true`、`raw_asset_get_call_detected=true`、`create_writer_call_detected=true`、`positive_count_guard_detected=true`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_writer_created=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0` | compiled helper availability、Python exposure、writer allocation、payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S44 NDC runtime C++ helper BuildPlugin gate | [ue_ndc_runtime_cpp_helper_build.latest.json](ue_ndc_runtime_cpp_helper_build.latest.json) | `ndc_runtime_cpp_helper_buildplugin_toolchain_blocked` | Unreal 外直接执行 `RunUAT BuildPlugin` 构建 `AmaraToonNiagaraAuthoring`；`build_attempted=true`、`build_succeeded=false`、`build_exit_code=6`、`ubt_invoked=true`、`toolchain_blocker_detected=true`、`banned_msvc_range_detected=true`、`helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_writer_created=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0` | helper compilation reached、compiled helper availability、Python exposure、writer allocation、payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S58 NDC runtime C++ toolchain inventory gate | [ue_ndc_runtime_cpp_toolchain_inventory.latest.json](ue_ndc_runtime_cpp_toolchain_inventory.latest.json) | `ndc_runtime_cpp_toolchain_inventory_toolchain_blocked` | Unreal 外读取 S44 BuildPlugin blocker 并盘点本机 MSVC/`clang-cl`；`installed_msvc_version_count=2`、`banned_msvc_version_count=1`、`supported_msvc_version_found=false`、`required_toolchain_hint=14.50.35717`、`clang_cl_found=false`、`build_attempted=false`、`helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0` | BuildPlugin retry、helper compilation reached、compiled helper availability、Python exposure、writer allocation、payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S76 NDC runtime C++ helper BuildPlugin retry-precondition gate | [ue_ndc_runtime_cpp_helper_build_retry_precondition.latest.json](ue_ndc_runtime_cpp_helper_build_retry_precondition.latest.json) | `ndc_runtime_cpp_helper_build_retry_precondition_toolchain_blocked` | Unreal 外读取并 hash-verify S58，再盘点本机 MSVC/`clang-cl`；`build_retry_precondition_row_count=2`、`build_retry_allowed_count=0`、`build_retry_blocked_count=2`、`build_retry_attempted_count=0`、`build_retry_allowed=false`、`build_attempted=false`、`helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0` | BuildPlugin retry、helper compilation reached、compiled helper availability、Python exposure、writer allocation、payload write success、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、MRG AOV output、production compositing quality、最终质量 |
| S45 Movie Graph callback execution readiness | [ue_mrg_callback_execution_probe.latest.json](ue_mrg_callback_execution_probe.latest.json) | `mrg_execute_script_node_graph_bound_no_render` | UE 5.8 内创建 `/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe` Movie Graph config asset，创建并绑定 `MovieGraphExecuteScriptNode` 到 `AmaraToonS45MovieGraphCallback` Python callback class，并把 graph preset 绑定到 queue job；`graph_config_asset_created=true`、`execute_script_node_created=true`、`python_callback_class_registered=true`、`execute_script_node_script_bound=true`、`graph_preset_bound_to_queue_job=true`、`queue_job_created=true`、`render_requested=false`、`movie_graph_callback_executed=false`、`callback_record_count=0`、`frames_rendered=0` | Movie Graph render execution、callback receipt records、MRG AOV output、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量 |
| S46 Movie Graph callback/output probe | [ue_mrg_queue_execution_probe.latest.json](ue_mrg_queue_execution_probe.latest.json) | `mrg_queue_callback_receipt_output_hashes` | UE 5.8 `-game` command-line `MoviePipelinePythonHostExecutor` 注册 `AmaraToonS46MovieGraphQueueExecutor`，加载 S45 graph preset，使用 `MovieGraphPipeline` + `MovieGraphInitConfig` 初始化 graph-backed job，覆盖 Movie Graph output directory，并输出 callback receipt + PNG/hash；`pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`graph_output_directory_overridden=true`、`job_created=true`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=2`、`output_hash_count=2`、`unique_output_hash_count=1`、`mrg_aov_output=true` | multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量 |

| S47 Movie Graph beauty/debug output probe | [ue_mrg_beauty_debug_output_probe.latest.json](ue_mrg_beauty_debug_output_probe.latest.json) | `mrg_beauty_debug_callback_receipt_output_hashes` | UE 5.8 `-game` command-line `MoviePipelinePythonHostExecutor` 注册 `AmaraToonS47MovieGraphBeautyDebugExecutor`，复用 S45 graph preset 与 S34 beauty/debug layer jobs，路由 callback receipt 到 S47 path，并输出 4 个 PNG/hash；`pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`layer_count=2`、`callback_record_count=8`、`frames_rendered=4`、`new_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`governed_beauty_debug_output=true`、`mrg_aov_output=true` | single-graph multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量 |
| S48 Movie Graph single-graph multi-layer topology probe | [ue_mrg_single_graph_multilayer_aov_probe.latest.json](ue_mrg_single_graph_multilayer_aov_probe.latest.json) | `mrg_single_graph_multilayer_topology_bound_no_render` | UE 5.8 commandlet 创建 `/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe`，在一个 graph config 内配置 beauty/debug output/input branches、2 个 render-layer nodes、2 个 deferred render nodes、PNG output、`AmaraToonS45MovieGraphCallback` Execute Script binding，并绑定到 1 个 queue job；`single_graph_config=true`、`job_count=1`、`output_branch_count=2`、`render_layer_node_count=2`、`beauty_branch_count=1`、`debug_branch_count=1`、`graph_preset_bound_to_queue_job=true`、`render_requested=false`、`callback_record_count=0`、`frames_rendered=0`、`output_hash_count=0`、`single_graph_multilayer_aov_output=false` | render execution、callback receipt、output hashes、production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量 |
| S49 Movie Graph single-graph execution/output probe | [ue_mrg_single_graph_multilayer_execution_probe.latest.json](ue_mrg_single_graph_multilayer_execution_probe.latest.json) | `mrg_single_graph_multilayer_callback_receipt_output_hashes` | UE 5.8 `-game` command-line `MoviePipelinePythonHostExecutor` 注册 `AmaraToonS49SingleGraphMultilayerExecutor`，执行 S48 single graph，写出 `AmaraToonS45MovieGraphCallback` receipt，并输出 4 个 role-labelled beauty/debug PNG/hash；`single_graph_config=true`、`job_count=1`、`jobs_created=1`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=4`、`new_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=1`、`beauty_layer_output_hash_count=2`、`debug_layer_output_hash_count=2`、`single_graph_multilayer_aov_output=true`、`mrg_aov_output=true`、`multi_layer_production_aov_compositing=false` | production AOV compositing semantics、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量；四张 S49 PNG hash 相同，不能当作 production compositing validation |
| S50 Movie Graph production compositing semantics probe | [ue_mrg_production_compositing_semantics.latest.json](ue_mrg_production_compositing_semantics.latest.json) | `mrg_production_compositing_semantics_manifest` | Unreal 外读取 S49 branch/callback/output-hash evidence，声明 `toon-mrg-production-compositing-semantics-v1` contract、`source_gate_id=S49_mrg_single_graph_multilayer_execution_probe`、`strategy_id=s50_beauty_debug_reference_composite_v1`、beauty/debug layer order、blend intent 与 isolation criteria；`layer_semantics_count=2`、`layer_isolation_contract=true`、`composite_strategy_declared=true`、`production_aov_compositing_semantics=true`、`multi_layer_production_aov_compositing=false`、`composite_output_rendered=false`、`composite_image_written=false`、`quality_reviewed=false`、`frames_rendered=4`、`new_frames_rendered=0`、`output_hash_count=4` | rendered composite output、runtime Data Channel receipt、visible Niagara、production compositing quality、最终质量；它是 semantics manifest，不是 composite render |
| S51 Movie Graph reference composite output probe | [ue_mrg_reference_composite_output.latest.json](ue_mrg_reference_composite_output.latest.json) | `mrg_reference_composite_output_png_hashes` | Unreal 外读取 S50 semantics 与 S49 beauty/debug PNG source，写出 2 张 reference composite PNG/hash；`composite_output_count=2`、`composite_output_rendered=true`、`composite_image_written=true`、`output_hash_count=2`、`unique_output_hash_count=2`、`source_layer_count=2`、`source_frames_consumed=4`、`frames_rendered=2`、`new_frames_rendered=2`、`quality_reviewed=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false` | UE-internal production compositing quality、runtime Data Channel receipt、visible Niagara、最终质量；它是 outside-Unreal reference artifact，不是 production quality review |
| S52 Movie Graph reference composite review packet probe | [ue_mrg_reference_composite_review_packet.latest.json](ue_mrg_reference_composite_review_packet.latest.json) | `mrg_reference_composite_review_packet_png_hashes` | Unreal 外读取 S51 reference composite outputs，写出 side-by-side contact sheet PNG/hash；`source_composite_count=2`、`review_packet_count=1`、`review_packet_written=true`、`review_packet_hash_count=1`、`review_panel_count=6`、`frames_review_ready=2`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false` | human art-direction review result、production compositing quality、runtime Data Channel receipt、visible Niagara、最终质量；它是 review packet packaging，不是 quality approval |
| S53 Movie Graph reference composite quality criteria probe | [ue_mrg_reference_composite_quality_criteria.latest.json](ue_mrg_reference_composite_quality_criteria.latest.json) | `mrg_reference_composite_quality_criteria_manifest` | Unreal 外读取 S52 review packet，声明 `toon-mrg-reference-composite-quality-criteria-v1` contract 与 5 个 blocking criteria；`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`criteria_declared=true`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`primary_blocker=awaiting_human_art_direction_review` | human art-direction review result、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara、最终质量；它是 criteria manifest，不是 review result |
| S54 Movie Graph reference composite human review manifest probe | [ue_mrg_reference_composite_human_review_manifest.latest.json](ue_mrg_reference_composite_human_review_manifest.latest.json) | `mrg_reference_composite_human_review_pending_manifest` | Unreal 外读取 S52 review packet 与 S53 criteria，创建 `toon-mrg-reference-composite-human-review-v1` pending manifest 与 5 个 `pending_human_review` criterion slots；`source_gate_count=2`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`criterion_review_slot_count=5`、`pending_criterion_count=5`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false` | human art-direction review result、human approval、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara、最终质量；它是 pending slot manifest，不是 review result |
| S55 Movie Graph reference composite human review request package probe | [ue_mrg_reference_composite_human_review_request_package.latest.json](ue_mrg_reference_composite_human_review_request_package.latest.json) | `mrg_reference_composite_human_review_request_package` | Unreal 外读取 S52 review packet、S53 criteria 与 S54 pending slots，验证 S52 packet hash，并写出 [S55 Markdown request](../outputs/toon/mrq/s55/s55_reference_composite_human_review_request.md)；`source_gate_count=3`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`requested_criterion_slot_count=5`、`review_request_package_count=1`、`review_request_package_written=true`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false` | human art-direction review result、human approval、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara、最终质量；它是 request package，不是 review result |
| S56 Movie Graph reference composite human review result intake package probe | [ue_mrg_reference_composite_human_review_result_intake_package.latest.json](ue_mrg_reference_composite_human_review_result_intake_package.latest.json) | `mrg_reference_composite_human_review_result_intake_package` | Unreal 外读取 S55 request package，验证 request Markdown hash，并写出 [S56 Markdown result intake](../outputs/toon/mrq/s56/s56_reference_composite_human_review_result_intake.md)；`source_gate_count=1`、`upstream_source_gate_count=3`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`requested_criterion_slot_count=5`、`result_intake_row_count=5`、`result_intake_package_count=1`、`result_intake_package_written=true`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false` | human art-direction review result、human approval、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara、最终质量；它是 blank result intake template，不是 completed review result |
| S57 Movie Graph reference composite human review result validation blocker probe | [ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json](ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json) | `mrg_reference_composite_human_review_result_validation_blocker` | Unreal 外读取 S56 blank result-intake package，验证 intake Markdown hash，并记录 5 个 blocking rows 仍为 `blocked_blank_result`；`source_gate_count=1`、`upstream_source_gate_count=1`、`inherited_source_gate_count=3`、`result_intake_row_count=5`、`completed_result_row_count=0`、`blocking_incomplete_row_count=5`、`result_validation_blocker_recorded=true`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false` | human art-direction review result、human approval、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara、最终质量；它是 validation blocker，不是 completed review result |
| S59 Movie Graph UE-internal compositing validation blocker probe | [ue_mrg_ue_internal_compositing_validation_blocker.latest.json](ue_mrg_ue_internal_compositing_validation_blocker.latest.json) | `mrg_ue_internal_compositing_validation_blocker` | Unreal 外读取 S50/S51/S57，记录 UE-internal production compositing validation 仍被 `missing_ue_internal_composite_output`、`outside_unreal_reference_only`、`blank_human_review_result` 阻塞；`source_gate_count=3`、`source_composite_count=2`、`review_blocker_count=5`、`blocker_count=3`、`ue_internal_composite_output_available=false`、`outside_unreal_reference_composite_only=true`、`ue_internal_compositing_validation_passed=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`frames_rendered=0`、`new_frames_rendered=0` | human review result、UE-internal composite validation passed、production compositing quality、runtime Data Channel receipt、visible Niagara、最终质量；它是 blocker，不是 UE-internal composite output 或 completed review result |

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

S34 已执行两步命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_flipbook_atlas_layer_aov_mrq.py' `
  -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput

& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe' `
  '-game' `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S34LayerAOV' `
  '-windowed' '-resx=640' '-resy=360' '-unattended' '-nop4' '-nosplash' '-stdout' '-FullStdOutLogOutput'
```

- [ue_flipbook_atlas_layer_aov_mrq.latest.json](ue_flipbook_atlas_layer_aov_mrq.latest.json) 已写出并通过 [ue_flipbook_atlas_layer_aov_mrq.schema.json](ue_flipbook_atlas_layer_aov_mrq.schema.json)。
- 已创建/加载 `/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe`、`/Game/Amara/Toon/Preview/LV_FlipbookAtlasDebugLayerMRQProbe`、`/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe` 与 `/Game/Amara/Toon/Sequencer/LS_S34_DebugLayerMRQProbe`。
- `AmaraToonS34LayerAOVMRQExecutor` 在 `-game` command-line MRQ 中顺序执行 2 个 jobs，分别输出 beauty layer 和 debug layer PNG/hash。
- 已输出 4 张 fresh layer frames：beauty hashes 为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；debug hash 为 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`，两张 debug frames hash 相同。
- `layer_count=2`、`frames_rendered=4`、`mrq_frames_rendered=4`、`mrq_job_count=2`、`unique_output_hash_count=3`、`output_total_bytes=418665`、`new_frames_rendered=4`；`true_mrq_layer_output=true`、`render_layer_aov_output=true` 只限定为 UE/MRQ layer sequence output evidence。
- `mrg_aov_output=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`，所以 S34 不证明 MRG AOV callback output、Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。
S35 已执行命令：

```powershell
python toon/scripts/toon_probe_flipbook_atlas_mrg_callback_manifest.py
```

- [ue_flipbook_atlas_mrg_callback_manifest.latest.json](ue_flipbook_atlas_mrg_callback_manifest.latest.json) 已写出并通过 [ue_flipbook_atlas_mrg_callback_manifest.schema.json](ue_flipbook_atlas_mrg_callback_manifest.schema.json)。
- S35 复用 S12 的 `mrg_callback_surface_detected=true` 与 S34 的 fresh UE/MRQ beauty/debug layer outputs；不执行 UE 编辑、不启动 MRQ、不生成新帧，`new_frames_rendered=0`。
- `callback_record_count=2`，分别映射 beauty/debug 两个 `MoviePipelinePythonHostExecutor.on_movie_pipeline_finished` layer-job records；4 个 output records 复用 S34 PNG/hash，`unique_output_hash_count=3`、`output_total_bytes=418665`。
- `mrq_executor_callback_manifest=true`、`movie_graph_callback_executed=false`、`mrg_aov_output=false`，所以 S35 只证明 MRQ executor callback manifest over S34 layers，不证明 true Movie Render Graph callback execution、MRG AOV output、Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S36 已执行命令：

```powershell
python toon/scripts/toon_probe_ndc_impact_frame_reuse_manifest.py
```

- [ue_ndc_impact_frame_reuse_manifest.latest.json](ue_ndc_impact_frame_reuse_manifest.latest.json) 已写出并通过 [ue_ndc_impact_frame_reuse_manifest.schema.json](ue_ndc_impact_frame_reuse_manifest.schema.json)。
- S36 复用 S18 的 `NDC_ToonImpact` listener/payload binding evidence 与 S35/S34 existing MRQ layer output hashes；不执行 UE 编辑、不写 runtime Data Channel payload、不启动 MRQ、不生成新帧，`new_frames_rendered=0`。
- `payload_count=20`、`expected_event_count=20`、`assigned_payload_count=20`，每个 payload 都映射到现有 beauty/debug layer output hashes；`frames_rendered=4`、`mrq_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=418665`。
- `runtime_payload_write=false`、`runtime_data_channel_receipt=false`、`impact_frame_rendered=false`、`movie_graph_callback_executed=false`、`mrg_aov_output=false`、`visible_niagara=false`、`final_toon_quality_verified=false`，所以 S36 只证明 NDC impact-frame reuse manifest over S18 payloads and S35/S34 layer outputs，不证明 runtime Data Channel writes/receipt、真实 impact-frame render、true Movie Render Graph callback execution、MRG AOV output、visible Niagara、production compositing quality 或 final toon quality。

S42 已执行命令：

```powershell
python toon/scripts/toon_probe_ndc_runtime_source_route_map.py
```

- [ue_ndc_runtime_source_route_map.latest.json](ue_ndc_runtime_source_route_map.latest.json) 已写出并通过 [ue_ndc_runtime_source_route_map.schema.json](ue_ndc_runtime_source_route_map.schema.json)。
- S42 在 Unreal 外读取 S18/S37/S38/S39/S40/S41 latest reports，并扫描本机 UE 5.8 Niagara source files；不编译 C++、不启动 Unreal、不创建 writer、不写 runtime Data Channel、不启动 MRQ、不生成新帧。
- Source route map 记录 `required_source_file_count=4`、`route_candidate_count=4`、`recommended_route_id=cpp_raw_channel_create_writer`、`raw_channel_create_writer_detected=true`、`raw_channel_context_writer_detected=true`、`asset_get_route_detected=true`、`pcg_sample_detected=true`、`water_sample_detected=true`。
- 推荐路线是受控 C++/Blueprint helper：加载 `NDC_ToonImpact`，通过 `UNiagaraDataChannelAsset::Get()` 取得 raw `UNiagaraDataChannel*`，再调用 `UNiagaraDataChannelLibrary::CreateDataChannelWriter`；PCG Niagara interop sample 提供 source-backed writer route reference。
- `runtime_payload_write_attempted=false`、`runtime_writer_created=false`、`runtime_payload_write_succeeded=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false`、`mrg_aov_output=false`、`visible_niagara=false`、`final_toon_quality_verified=false`，所以 S42 只证明 source-backed C++/Blueprint helper candidate route，不证明 compiled helper availability、writer allocation、payload write success、runtime receipt、impact-frame render、visible Niagara、MRG AOV output、production compositing quality 或 final toon quality。

S43 已执行命令：

```powershell
python toon/scripts/toon_probe_ndc_runtime_cpp_helper_source.py
```

- [ue_ndc_runtime_cpp_helper_source.latest.json](ue_ndc_runtime_cpp_helper_source.latest.json) 已写出并通过 [ue_ndc_runtime_cpp_helper_source.schema.json](ue_ndc_runtime_cpp_helper_source.schema.json)。
- S43 在 Unreal 外读取 S42 source-route map 和 S11 wrapper build blocker，并扫描 `UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring` 中的 helper source；不编译 plugin、不启用 plugin、不创建 writer、不写 runtime Data Channel、不启动 MRQ、不生成新帧。
- Helper source 记录 `helper_function_name=ProbeNdcRawChannelWriterRouteJson`、`required_symbol_count=14`、`required_symbols_detected=true`、`raw_asset_get_call_detected=true`、`create_writer_call_detected=true`、`positive_count_guard_detected=true`。
- `compiled_helper_available=false`、`python_function_available=false`、`runtime_payload_write_attempted=false`、`runtime_writer_created=false`、`runtime_payload_write_succeeded=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false`、`mrg_aov_output=false`、`visible_niagara=false`、`final_toon_quality_verified=false`，所以 S43 只证明 project plugin C++ helper source 已写入，不证明 compiled helper availability、Python exposure、writer allocation、payload write success、runtime receipt、impact-frame render、visible Niagara、MRG AOV output、production compositing quality 或 final toon quality。

S44 已执行命令：

```powershell
python toon/scripts/toon_probe_ndc_runtime_cpp_helper_build.py
```

- [ue_ndc_runtime_cpp_helper_build.latest.json](ue_ndc_runtime_cpp_helper_build.latest.json) 已写出并通过 [ue_ndc_runtime_cpp_helper_build.schema.json](ue_ndc_runtime_cpp_helper_build.schema.json)。
- S44 在 Unreal 外直接执行 `RunUAT BuildPlugin` 构建 `AmaraToonNiagaraAuthoring`，UAT 已复制 plugin 到 HostProject 并调用 UBT；当前失败发生在 helper compilation 前。
- Build gate 记录 `build_attempted=true`、`build_succeeded=false`、`build_exit_code=6`、`ubt_invoked=true`、`toolchain_blocker_detected=true`、`banned_msvc_range_detected=true`、`required_toolchain_hint=14.50.35717`。
- `helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_payload_write_attempted=false`、`runtime_writer_created=false`、`runtime_payload_write_succeeded=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false`、`mrg_aov_output=false`、`visible_niagara=false`、`final_toon_quality_verified=false`，所以 S44 只证明 direct BuildPlugin gate 与本机 toolchain blocker，不证明 compiled helper availability、Python exposure、writer allocation、payload write success、runtime receipt、impact-frame render、visible Niagara、MRG AOV output、production compositing quality 或 final toon quality。

S58 已执行命令：

```powershell
python toon/scripts/toon_probe_ndc_runtime_cpp_toolchain_inventory.py
```

- [ue_ndc_runtime_cpp_toolchain_inventory.latest.json](ue_ndc_runtime_cpp_toolchain_inventory.latest.json) 已写出并通过 [ue_ndc_runtime_cpp_toolchain_inventory.schema.json](ue_ndc_runtime_cpp_toolchain_inventory.schema.json)。
- S58 在 Unreal 外读取 S44 BuildPlugin blocker 并盘点本机 C++ toolchain；不运行 `RunUAT`、不编译 plugin、不启用 plugin、不创建 writer、不写 runtime Data Channel、不启动 MRQ、不生成新帧。
- Toolchain inventory 记录 `installed_msvc_version_count=2`：`D:/vs2022/VC/Tools/MSVC/14.43.34808` 与 `C:/Program Files (x86)/Microsoft Visual Studio/2019/BuildTools/VC/Tools/MSVC/14.29.30133`；其中 `banned_msvc_version_count=1`，`supported_msvc_version_found=false`，`required_toolchain_hint=14.50.35717`，`clang_cl_found=false`。
- `build_attempted=false`、`build_succeeded=false`、`helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_payload_write_attempted=false`、`runtime_writer_created=false`、`runtime_payload_write_succeeded=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`、`impact_frame_rendered=false`、`mrg_aov_output=false`、`visible_niagara=false`、`final_toon_quality_verified=false`，所以 S58 只证明 S44 后的本机 toolchain inventory 仍处于 toolchain-blocked/no-retry 状态，不证明 BuildPlugin retry、helper compilation、Python exposure、writer allocation、payload write success、runtime receipt、impact-frame render、visible Niagara、MRG AOV output、production compositing quality 或 final toon quality。

S59 已执行命令：

```powershell
python toon/scripts/toon_probe_mrg_ue_internal_compositing_validation_blocker.py
```

- [ue_mrg_ue_internal_compositing_validation_blocker.latest.json](ue_mrg_ue_internal_compositing_validation_blocker.latest.json) 已写出并通过 [ue_mrg_ue_internal_compositing_validation_blocker.schema.json](ue_mrg_ue_internal_compositing_validation_blocker.schema.json)。
- S59 在 Unreal 外读取 S50 production compositing semantics、S51 outside-Unreal reference composite output 与 S57 blank human-review result validation blocker；不启动 UE render、不生成 UE-internal composite output、不记录 human result、不做 production quality approval、不生成新帧。
- Summary 记录 `highest_evidence_level=mrg_ue_internal_compositing_validation_blocker`、`source_gate_count=3`、`source_composite_count=2`、`review_blocker_count=5`、`blocker_count=3`、`ue_internal_composite_output_available=false`、`outside_unreal_reference_composite_only=true`、`ue_internal_compositing_validation_passed=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`frames_rendered=0`、`new_frames_rendered=0`。
- 所以 S59 只证明 S63 之前 UE-internal production compositing validation 被 missing UE-internal composite output 与 blank human review result 阻塞；S63 已推进 output availability，但 S59 本身仍不证明 human review result、UE-internal composite validation passed、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S45 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_mrg_callback_execution.py' `
  -unattended -nop4 -nosplash -NoSound -stdout -FullStdOutLogOutput
```

- [ue_mrg_callback_execution_probe.latest.json](ue_mrg_callback_execution_probe.latest.json) 已写出并通过 [ue_mrg_callback_execution_probe.schema.json](ue_mrg_callback_execution_probe.schema.json)。
- S45 在 UE 5.8 内读取 S12/S35 evidence，创建 `/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe`，创建 `MovieGraphExecuteScriptNode`，注册并绑定 `AmaraToonS45MovieGraphCallback` Python callback class，同时创建 output/deferred/render-layer graph nodes 并把 graph preset 绑定到 queue job。
- Summary 记录 `highest_evidence_level=mrg_execute_script_node_graph_bound_no_render`、`graph_config_asset_created=true`、`execute_script_node_created=true`、`python_callback_class_registered=true`、`execute_script_node_script_bound=true`、`graph_preset_bound_to_queue_job=true`、`queue_job_created=true`。
- `render_requested=false`、`movie_graph_callback_executed=false`、`callback_receipt_written=false`、`callback_record_count=0`、`frames_rendered=0`、`new_frames_rendered=0`、`mrg_aov_output=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`，所以 S45 只证明 Movie Graph Execute Script node + Python callback class + queue-job graph preset binding readiness，不证明 Movie Graph render execution、callback receipt、MRG AOV output、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S46 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe' `
  -game `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S46' `
  '-LevelSequence=/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe' `
  '-AmaraToonMap=/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe' `
  '-AmaraToonOutputRoot=D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s46' `
  '-AmaraToonS45CallbackReceipt=D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s46/s46_movie_graph_callback_events.json' `
  -windowed -resx=640 -resy=360 -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
```

- [ue_mrg_queue_execution_probe.latest.json](ue_mrg_queue_execution_probe.latest.json) 已写出并通过 [ue_mrg_queue_execution_probe.schema.json](ue_mrg_queue_execution_probe.schema.json)。
- S46 在 UE 5.8 `-game` command-line 路径中注册 `AmaraToonS46MovieGraphQueueExecutor`，加载 S45 graph preset，创建 queue job，使用 `MovieGraphPipeline` + `MovieGraphInitConfig` 初始化 graph-backed job，并覆盖 `MovieGraphGlobalOutputSettingNode.OutputDirectory` 到 `outputs/toon/mrq/s46`。
- 运行日志显示 `Initializing MovieGraph Render`、`Finished initializing 1 Render Passes (with 1 total layers and 1 cameras).`、`Movie Graph Render completed.`；`outputs/toon/mrq/s46/` 已写出 `s46_mrg_queue_execution_manifest.json`、`s46_movie_graph_callback_events.json` 和两张 PNG。
- `render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=2`、`new_frames_rendered=2`、`output_hash_count=2`、`unique_output_hash_count=1`、`mrg_aov_output=true`，两张 PNG SHA-256 均为 `91cd4265e8a021ce032c98ec73a2301f771eef857201733f5907a6f96b9b5851`。所以 S46 只证明 bounded Movie Graph callback receipt 与单 render-layer/MRG AOV probe PNG/hash evidence，不证明 multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S47 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  '/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe' `
  -game `
  '-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor' `
  '-AmaraToonExecutor=S47' `
  -windowed -resx=640 -resy=360 -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
```

- [ue_mrg_beauty_debug_output_probe.latest.json](ue_mrg_beauty_debug_output_probe.latest.json) 已写出并通过 [ue_mrg_beauty_debug_output_probe.schema.json](ue_mrg_beauty_debug_output_probe.schema.json)。
- S47 在 UE 5.8 `-game` command-line 路径中注册 `AmaraToonS47MovieGraphBeautyDebugExecutor`，顺序执行 S34 beauty/debug 两个 graph-backed jobs，复用 S45 graph preset，覆盖每个 layer job 的 graph output directory，并把 `AmaraToonS45MovieGraphCallback` receipt 写到 `outputs/toon/mrq/s47/s47_movie_graph_callback_events.json`。
- `highest_evidence_level=mrg_beauty_debug_callback_receipt_output_hashes`、`layer_count=2`、`callback_record_count=8`、`frames_rendered=4`、`new_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=306593`、`governed_beauty_debug_output=true`、`mrg_aov_output=true`。PNG SHA-256 为 beauty `91cd4265e8a021ce032c98ec73a2301f771eef857201733f5907a6f96b9b5851`（frames 0/1）、debug `e082967b1b82f73719a407880bc9b93847376f09cffeac1aae5240b930a72c6f`（frame 0）和 `e4d481ea914a83153aa41d04a21bebc72b4b42eece8d6d8ce32fab806d30837a`（frame 1）。所以 S47 只证明 governed beauty/debug Movie Graph callback receipt and output-hash evidence across two layer jobs；不证明 single-graph multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S48 已执行命令：

```powershell
& 'G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject' `
  -ExecutePythonScript='D:\workspace\ue5-niagara\amara-research\toon\ue_scripts\toon_probe_mrg_single_graph_multilayer_aov.py' `
  -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
```

- [ue_mrg_single_graph_multilayer_aov_probe.latest.json](ue_mrg_single_graph_multilayer_aov_probe.latest.json) 已写出并通过 [ue_mrg_single_graph_multilayer_aov_probe.schema.json](ue_mrg_single_graph_multilayer_aov_probe.schema.json)。
- S48 在 UE 5.8 commandlet 路径中创建 `/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe`，配置 single `MovieGraphConfig` 的 beauty/debug output branches、matching input branches、2 个 `MovieGraphRenderLayerNode`、2 个 `MovieGraphDeferredRenderPassNode`、PNG output 和 `AmaraToonS45MovieGraphCallback` Execute Script binding，并把 graph preset 绑定到 1 个 queue job。
- `highest_evidence_level=mrg_single_graph_multilayer_topology_bound_no_render`、`single_graph_config=true`、`job_count=1`、`output_branch_count=2`、`render_layer_node_count=2`、`beauty_branch_count=1`、`debug_branch_count=1`、`graph_preset_bound_to_queue_job=true`、`render_requested=false`、`callback_record_count=0`、`frames_rendered=0`、`output_hash_count=0`、`single_graph_multilayer_aov_output=false`、`multi_layer_production_aov_compositing=false`。所以 S48 只证明 single-graph multi-layer Movie Graph topology and queue-job graph preset binding；不证明 render execution、callback receipt、output hashes、production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

结论：**研究包、UE 工程载体、UE 5.8 editor、UE Python commandlet smoke、S2-S10 基础 gate、S12-S36 的 2D/texture/flipbook/MRQ layer/manifest gate、S37-S44/S58/S76 的 Data Channel/toolchain blocker gate，以及 S45-S64 的 Movie Graph graph/callback/output/semantics/reference-composite/review-packet/criteria/pending-review/request-package/result-intake/result-validation-blocker/UE-internal-composite execution/post-output production-validation blocker gate 都已有结构化证据。** S11/S43/S44/S58/S76 runtime frontier 仍被本机 C++ toolchain 阻塞；S58 已确认当前未找到 UE 5.8 支持的 MSVC `14.50.35717` 或可用 `clang-cl`，S76 已确认当前不满足 S44 BuildPlugin retry preconditions，且没有重跑 BuildPlugin。S57 review frontier 已推进到 hash-verified blank/incomplete human-review result blocker，但 `completed_result_row_count=0`、`blocking_incomplete_row_count=5`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`。S63 已把 UE-internal Movie Graph composite route 推进到 output-hash evidence；S64 又把该 output availability 转成 post-output production-validation blocker，确认 UE-internal output 已有但 human review result 与 production compositing validation 仍未完成。下一步优先级是 completed human art-direction review result 与 production compositing validation over S63/S64 output evidence，或先解决 UE 5.8 C++ toolchain 后重新 BuildPlugin/启用编译 `AmaraToonNiagaraAuthoring`，通过 `ProbeNdcRawChannelWriterRouteJson` 创建 writer 后再做 runtime write/receipt + impact-frame render，其次是 S18A 的真实 FBX/Alembic 或 transform curve materialization。**

S51/S52/S53/S54/S55/S56/S57/S63/S64/S65/S66/S67 更新：S51 已把 S50 semantics/no-composite-render 证据推进到 outside-Unreal reference composite PNG/hash，S52 已把该 output 打包成 contact sheet，S53 已声明 blocking human review criteria，S54 已把 packet/criteria 绑定成 5 个 pending review slots，S55 已把 packet/criteria/slots 导出成 hash-verified request package，S56 已把 S55 request package 导出成 blank result-intake template，S57 已把 blank/incomplete result 状态登记成 validation blocker，S63 已把 UE-internal Movie Graph composite route 推进到 output-hash evidence，S64 已把 S63 output hashes 与 S57 blank review blocker 绑定成 post-output production-validation blocker，S65 已把 S63/S64 evidence 导出成 hash-verified production-validation request package，S66 已把 S65 request package 导出成 hash-verified blank production-validation result-intake template，S67 已把 S66 blank intake 登记成 hash-verified result-validation blocker。下一步不再是“是否能写 composite image”“是否有 review packet”“是否有空 review slots”“是否有 request package”“是否有 blank intake form”“是否已阻塞 blank intake”“是否有 UE-internal composite output hashes”“是否有 validator-facing request package”“是否有 blank validation intake”或“是否已验证 blank validation intake 仍为空”，而是 human art-direction review result、actual production compositing validation result、runtime Data Channel receipt、visible project-owned Niagara 或真实 DCC/cache materialization。

S68/S69/S70/S71/S72/S73/S74/S75 更新：S68 已把 S57 与 S67 汇总成 quality-release blocker，S69 已形成 dual-result completion handoff，S70 已定义 future completed-artifact contract，S71 已证明 completed-result artifacts 仍 missing，S72 已登记 canonical missing submission paths，S73 已登记 required Markdown content contract，S74 已登记 content-validation blocker，S75 已登记 content-validation retry-precondition blocker。下一步仍不是“是否有 release blocker / handoff / contract / missing-path preflight / content contract / validation blocker / retry precondition”，而是提交并验证 completed S56/S66 artifacts，或走 Data Channel / visible Niagara / DCC cache materialization 的独立 gate。

S57 更新：S57 已把 S56 blank result-intake template 转成 machine-checkable blocker manifest，确认 `completed_result_row_count=0`、`blocking_incomplete_row_count=5`、`result_validation_blocker_recorded=true`。下一步不再是“blank intake 是否需要阻塞”，而是让 human art-direction reviewer 填完 S56 rows 后再做 completed-result validation；在此之前仍不能声明 human review result、production quality approval、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S58 更新：S58 已把 S44 BuildPlugin failure 后的本机 MSVC/`clang-cl` 状态转成 machine-checkable inventory，确认 `supported_msvc_version_found=false`、`required_toolchain_hint=14.50.35717`、`clang_cl_found=false`、`build_attempted=false`。下一步不再是立刻重跑 BuildPlugin，而是先安装或指向 UE 5.8 支持的 C++ toolchain；在此之前仍不能声明 helper compilation、Python exposure、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S76 更新：S76 已把 S58 inventory 转成 machine-checkable BuildPlugin retry-precondition blocker，确认 `build_retry_precondition_row_count=2`、`build_retry_allowed_count=0`、`build_retry_blocked_count=2`、`build_retry_attempted_count=0`、`build_retry_allowed=false`、`build_retry_blocked=true`、`build_retry_attempted=false`、`build_attempted=false`。下一步仍不是重跑 BuildPlugin，而是先安装或指向 UE 5.8 支持的 C++ toolchain；在 S76 preconditions 通过前仍不能声明 BuildPlugin retry、helper compilation、Python exposure、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S60 更新：S60 已把 S59 的 “缺 UE-internal composite output” blocker 推进到 source-ready executor route：`toon/ue_mrg_ue_internal_composite_executor_source.latest.json` hash-verifies `UE58McpProbe/Content/Python/AmaraToonS60UEInternalCompositeExecutor.py`、`init_unreal.py` registration、`-AmaraToonExecutor=s60` aliases、`MRG_S60_UEInternalCompositeProbe` target graph path and `EngineAssociation=5.8`。当前 shell 下 `UnrealEditor-Cmd` 未在 `PATH`，且 S60 records `execution_attempted=false`、`render_requested=false`、`ue_internal_composite_output_available=false`、`production_compositing_quality_validated=false`、`frames_rendered=0`、`new_frames_rendered=0`。所以 S60 只证明 future UE-internal composite executor source/readiness，不证明 UE-internal composite output、human review result、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S61 更新：S61 已把 S60 source-ready route 推进到 outside-Unreal live-execution preflight-ready state：`toon/ue_mrg_ue_internal_composite_live_preflight.latest.json` hash-verifies absolute `G:/SteamLibrary/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe`、`UE58McpProbe.uproject`、Render directory inventory、`MRG_S48_SingleGraphMultilayerAOVProbe.uasset` 和 `MRG_S60_UEInternalCompositeProbe.uasset`。当前 `highest_evidence_level=mrg_ue_internal_composite_live_preflight_ready_unexecuted`、`target_composite_graph_asset_file_exists=true`、`live_execution_preflight_passed=true`，但 `execution_attempted=false`、`render_requested=false`、`ue_internal_composite_output_available=false`、`frames_rendered=0`、`new_frames_rendered=0`。所以 S61 只证明 absolute editor candidate、source graph file 与 target composite graph file 存在；不证明 UE 已启动、UE-internal composite output、human review result、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S62 更新：S62 已在 UE 5.8 commandlet 路径中把 S61 ready preflight 推进到 target Movie Graph asset topology + queue-bound/no-render evidence：`toon/ue_mrg_ue_internal_composite_graph.latest.json` 记录 `highest_evidence_level=mrg_ue_internal_composite_graph_asset_loaded_queue_bound_no_render`、`target_composite_graph_asset_exists=true`、`target_composite_graph_asset_loaded=true`、`target_composite_graph_asset_created_or_loaded=true`、`graph_topology_ready=true`、`output_branch_count=1`、`render_layer_node_count=1`、`graph_preset_bound_to_queue_job=true`、`job_count=1`、`jobs_created=1`。S62 仍明确 `execution_attempted=false`、`render_requested=false`、`ue_internal_composite_output_available=false`、`production_compositing_quality_validated=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`frames_rendered=0`、`new_frames_rendered=0`、`output_hash_count=0`。所以 S62 只证明 `/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe` 已存在、拓扑可用并能绑定到 queue job；不证明 MovieGraphPipeline 初始化、render 请求、UE-internal composite output、human review result、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S63 更新：S63 已在 UE 5.8 `-game` command-line Python host executor 路径中执行 S60 UE-internal Movie Graph composite route，并写出 `toon/ue_mrg_ue_internal_composite_execution.latest.json`。正确命令需要把 `-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor` 作为单个 PowerShell quoted 参数传入；未加引号会被 PowerShell 拆分导致 executor class 参数失效。本次修复还强制 `AmaraToonS60UEInternalCompositeExecutor.py` 覆盖 Movie Graph output directory 到 `outputs/toon/mrq/s60`，避免 graph preset 复用旧的 `s62` output path 造成 false no-output report。

S63 latest 记录 `highest_evidence_level=mrg_ue_internal_composite_execution_output_hashes`、`graph_output_directory_overridden=true`、`graph_output_directory=D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s60`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`ue_internal_composite_output_available=true`、`frames_rendered=2`、`new_frames_rendered=2`、`output_hash_count=2`。输出为 `outputs/toon/mrq/s60/LS_S34_BeautyLayerMRQProbe.s62_ue_internal_composite.0000.png` 与 `outputs/toon/mrq/s60/LS_S34_BeautyLayerMRQProbe.s62_ue_internal_composite.0001.png`，两帧 SHA-256 均为 `91cd4265e8a021ce032c98ec73a2301f771eef857201733f5907a6f96b9b5851`。所以 S63 只证明 UE-internal Movie Graph composite execution/output-hash evidence；两帧 hash 相同，且没有 completed human review、production compositing validation、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S64 更新：S64 已在 Unreal 外读取 S63 output hashes 与 S57 blank human-review-result validation blocker，并写出 `toon/ue_mrg_ue_internal_composite_production_validation_blocker.latest.json`。Latest 记录 `highest_evidence_level=mrg_ue_internal_composite_production_validation_blocker`、`source_output_hash_count=2`、`review_blocker_count=5`、`blocker_count=2`、`ue_internal_composite_output_available=true`、`ue_internal_compositing_validation_passed=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`frames_rendered=2`、`new_frames_rendered=0`、`primary_blocker=blank_human_review_result`。所以 S64 只证明 Post-S63 UE-internal composite production validation is still blocked after output availability; it does not prove completed human review result, production compositing validation, production quality approval, runtime Data Channel receipt, visible Niagara, or final toon quality。

S65 更新：S65 已在 Unreal 外读取 S64 blocker 与 S63 output hashes，并写出 `toon/ue_mrg_ue_internal_composite_production_validation_request_package.latest.json` 与 `outputs/toon/mrq/s65/s65_ue_internal_composite_production_validation_request.md`。Latest 记录 `highest_evidence_level=mrg_ue_internal_composite_production_validation_request_package`、`source_output_hash_count=2`、`validation_request_package_count=1`、`requested_validation_slot_count=4`、`production_compositing_validation_recorded=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。所以 S65 只证明 validator-facing request package 已生成；it does not prove completed human review result, production compositing validation, production quality approval, runtime Data Channel receipt, visible Niagara, or final toon quality。

S66 更新：S66 已在 Unreal 外读取 S65 request package，并写出 `toon/ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json` 与 `outputs/toon/mrq/s66/s66_ue_internal_composite_production_validation_result_intake.md`。Latest 记录 `highest_evidence_level=mrg_ue_internal_composite_production_validation_result_intake_package`、`source_gate_count=1`、`upstream_source_gate_count=2`、`source_output_hash_count=2`、`validation_request_package_count=1`、`requested_validation_slot_count=4`、`result_intake_row_count=4`、`result_intake_package_count=1`、`result_intake_package_written=true`、`production_compositing_validation_recorded=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。所以 S66 只证明 blank result-intake template 已生成；it does not prove completed human review result, production compositing validation, production quality approval, runtime Data Channel receipt, visible Niagara, or final toon quality。

S67 更新：S67 已在 Unreal 外读取 S66 blank intake package，并写出 `toon/ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json`。Latest 记录 `highest_evidence_level=mrg_ue_internal_composite_production_validation_result_validation_blocker`、`source_gate_count=1`、`upstream_source_gate_count=1`、`inherited_source_gate_count=2`、`requested_validation_slot_count=4`、`result_intake_row_count=4`、`completed_result_row_count=0`、`blocking_incomplete_row_count=4`、`result_validation_blocker_recorded=true`、`validation_decision=pending`、`production_compositing_validation_recorded=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。所以 S67 只证明 S66 blank intake 仍为空或未完成；it does not prove completed human review result, production compositing validation, production quality approval, runtime Data Channel receipt, visible Niagara, or final toon quality。

## 下一步环境门槛

1. 安装或指向 UE 5.8 支持的 C++ toolchain（例如 MSVC `14.50.35717` 或可用 `clang-cl`），再重跑 S44 BuildPlugin / 启用 `AmaraToonNiagaraAuthoring` / 运行 S11 wrapper probe；不要把 template-derived asset 当最终 primitive。
2. 在 editor-environment 或 Sequencer evaluation 路径下验证 multi-frame Sim Cache、cache track 绑定和 deterministic 重跑。
3. 验证 `SM_SwordSlashArc_BakerProbe` / `SM_SwordSlashArc_TemplateDerived_BakerProbe` 是否有可读 geometry/pixels；若仍为空，记录 renderer readback 或 Baker 参数边界。
4. 把 `fx_manga_focus_burst_v1`、`fx_sword_slash_arc_v1`、`ndc_toon_impact_v1`、`fx_aura_loop_v1`、`fx_magic_circle_ground_v1` 绑定到对应 shot。
5. 让 S18A 从 proxy JSON cache 升级到私有授权 FBX/Alembic 或稳定 transform curve materialization。
6. 生成 skip-render manifest，记录 sequence assets、primitive placeholders、cache/bake assets、ingest source hash、rollback entries。
7. S50 已把 S49 的 branch/callback/output-hash evidence 推进到 production compositing semantics manifest；S51 又把 S50 推进到 outside-Unreal reference composite PNG/hash artifacts，S52 生成 review packet，S53 声明 quality criteria manifest，S54 生成 pending human-review slot manifest；S63 已补 UE-internal Movie Graph composite output hashes，S64 已登记 post-output production-validation blocker。下一步若要声明 production compositing quality，必须补 completed human art-direction review result、production compositing validation over S63/S64 output evidence，并继续保留 source gate ids。另一条路线是基于 S43 helper source/S44 BuildPlugin gate/S58 toolchain inventory/S76 retry-precondition blocker 先解决 UE 5.8 C++ toolchain、重新 BuildPlugin/启用编译 `AmaraToonNiagaraAuthoring`、暴露 `ProbeNdcRawChannelWriterRouteJson`，再通过 `UNiagaraDataChannelAsset::Get()` 取得 raw channel 并调用 `UNiagaraDataChannelLibrary::CreateDataChannelWriter`；writer 创建成功后再把 S36 reuse manifest 升级到 runtime Data Channel write/receipt + impact-frame render，并复用到 project-owned visible Niagara evidence。
8. 继续把输出 hash、像素统计和可见性诊断写入 render manifest。

## 不应声称的内容

- 不应声称 `toon/` 自身包含 UE `.uasset`；`.uasset` 只在 `UE58McpProbe/Content/Amara/Toon/` sandbox 下生成。
- 不应声称 3-shot spike 已渲染。
- 不应声称 runtime Data Channel write、listener receipt counter 或 impact-frame MRQ 输出已在 editor 中验证；S18 当前只证明 listener asset、payload contract 和 binding manifest，S36 只证明 S18 payloads 到 S35/S34 existing MRQ layer output hashes 的 reuse manifest，S37/S38/S39/S40/S41 只证明 runtime call-surface blocker、method/context/asset-layout diagnostics、layout/reference configured-no-writer blocker、asset-internals handler-surface diagnostics 与 handler/context no-handler-acquired diagnostics，S42 只证明 source-backed raw-channel C++/Blueprint helper candidate route，S43 只证明 helper source 已写入，S44 只证明 direct BuildPlugin gate 仍被 toolchain 阻塞，S58 只证明本机 toolchain inventory 仍未满足重跑 BuildPlugin 前置条件，S76 只证明 BuildPlugin retry preconditions 仍未满足。
- 不应声称 S45 已执行 Movie Graph render、触发 Python callback、写出 callback receipt 或产生 MRG AOV output；S45 只证明 Movie Graph config asset、Execute Script node、Python callback class 与 queue-job graph preset binding readiness，且 `render_requested=false`、`movie_graph_callback_executed=false`、`callback_receipt_written=false`、`callback_record_count=0`、`frames_rendered=0`。
- 不应声称 S46 已证明 multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality；S46 只证明 bounded Movie Graph queue callback receipt 与单 render-layer/MRG AOV PNG/hash evidence，且 `pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`graph_output_directory_overridden=true`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=2`、`output_hash_count=2`、`unique_output_hash_count=1`。
- 不应声称 S47 已证明 single-graph multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality；S47 只证明 governed beauty/debug Movie Graph callback receipt 与 output-hash evidence across two layer jobs，且 `layer_count=2`、`callback_record_count=8`、`frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`。
- 不应声称 S48 已证明 render execution、callback receipt、output hashes、single-graph multi-layer AOV output、production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality；S48 只证明 single-graph multi-layer Movie Graph topology 与 queue-job graph preset binding，且 `render_requested=false`、`callback_record_count=0`、`frames_rendered=0`、`output_hash_count=0`、`single_graph_multilayer_aov_output=false`、`multi_layer_production_aov_compositing=false`。
- 不应声称 S49 已证明 production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality；S49 只证明 single-graph Movie Graph callback receipt 与 role-labelled beauty/debug output-hash evidence，且 `job_count=1`、`callback_record_count=4`、`frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=1`、`beauty_layer_output_hash_count=2`、`debug_layer_output_hash_count=2`、`single_graph_multilayer_aov_output=true`、`mrg_aov_output=true`、`multi_layer_production_aov_compositing=false`。
- 不应声称 S50 已证明 rendered composite output、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality；S50 只证明 production compositing semantics manifest，且 `production_aov_compositing_semantics=true`、`multi_layer_production_aov_compositing=false`、`composite_output_rendered=false`、`composite_image_written=false`、`quality_reviewed=false`、`new_frames_rendered=0`。
- 不应声称 S51 已证明 UE-internal production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality；S51 只证明 outside-Unreal reference composite PNG/hash artifacts，且 `composite_output_rendered=true`、`composite_image_written=true`、`output_hash_count=2`、`unique_output_hash_count=2`、`quality_reviewed=false`、`multi_layer_production_aov_compositing=false`。
- 不应声称 S52/S53/S54/S55/S56/S57 已证明 human art-direction review result、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara 或 final toon quality；S52 只证明 review packet/contact sheet packaging，S53 只证明 blocking quality criteria manifest，S54 只证明 pending human-review slot manifest，S55 只证明 human review request package，S56 只证明 blank human review result intake package，S57 只证明 blank/incomplete result-validation blocker，且 `review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`。
- 不应声称 S63/S64/S65/S66/S67 已证明 human art-direction review result、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara 或 final toon quality；S63 只证明 S60 UE-internal Movie Graph composite route 已执行并写出 2 个 output hashes，且两帧 hash 相同；S64 只证明 S63 output hashes are available while completed human review and production compositing validation remain blocked；S65 只证明 S63/S64 evidence 已打包成 production-validation request package；S66 只证明 S65 request 已打包成 blank result-intake template；S67 只证明该 blank intake 仍无法作为 completed validation result，validation result 仍未记录。
- 不应声称 S68/S69/S70/S71/S72/S73/S74/S75 已证明 human art-direction review result、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara 或 final toon quality；S68 只证明 quality release blocker，S69 只证明 dual-result completion handoff，S70 只证明 future completed-artifact contract，S71 只证明 completed-result artifacts 仍 missing，S72 只证明 canonical missing submission paths，S73 只证明 required Markdown content contract，S74 只证明 content-validation blocker，S75 只证明 content-validation retry-precondition blocker。
- 不应声称 MRQ 已输出最终 toon FX 或最终合成质量；S17 只证明 command-line 非黑 debug 2D layer PNG/hash，S19 只证明 two-card debug 2D FX library PNG/hash，S20 只证明 procedural source PNG/hash，S21 只证明 source-bound planned material adherence manifest，S22 只证明 UE Texture2D import/material instance texture binding assets，S23 只证明 texture-backed 2D card command-line MRQ PNG/hash，S24 只证明 beauty/debug proxy split manifest，S25 只证明 planned flipbook tile policy manifest，S26 只证明 generated atlas source PNG/hash，S27 只证明 UE atlas Texture2D/material parameter binding，S28 只证明静态 atlas-backed 2D card command-line MRQ PNG/hash，S29 只证明 frame-index atlas material graph/parameter setup，S30 只证明两个离散 FrameIndex 状态的 MRQ PNG/hash/pixel delta，S31/S32 只证明 playback MRQ PNG/hash/frame-index estimate，S33 只证明 S31/S32 existing playback evidence 的 render-budget manifest，S34 只证明 UE/MRQ beauty/debug layer PNG/hash evidence，S35 只证明 MRQ executor callback manifest fallback，S36 只证明 NDC impact-frame reuse manifest。
- 不应声称 S18A 已导入真实 FBX/Alembic、真实骨骼动画或稳定 transform curves；当前只是 project-owned JSON proxy cache、actor binding、source hash 和 rollback manifest。
- 不应声称 commandlet/NullRHI 路径已经能产生 Sim Cache 帧；S9 的正向证据只来自 editor-environment + D3D12。
- 不应声称 S11 C++ wrapper 已编译或已在 Unreal Python 中可见；当前只证明 wrapper 源码存在，且本机 MSVC `14.43.34808` 被 UE 5.8 UBT 拒绝；S58 进一步证明当前未找到 UE 5.8 支持的 MSVC `14.50.35717` 或可用 `clang-cl`，S76 进一步证明 S44 BuildPlugin retry preconditions 仍未满足。
- 不应声称 project-owned toon Niagara FX、multi-frame Sim Cache、Flipbook Baker 可用 texture/static mesh、Lightweight emitter 可见 FX、SVT/VDB 导入、Substrate material、Sequencer cache 绑定或最终 MRQ 成片已完成；当前只证明 API surface、asset shells、preview world、component spawn/tick、engine template source duplication、commandlet lifecycle blocker、editor-exec 下 template-derived immediate Sim Cache 1 帧、project-owned NiagaraEmitter/NiagaraSystem asset shell 写入、S11 wrapper build blocker、S17 nonblack debug-layer MRQ hash、S19 two-card debug 2D FX MRQ hash、S23 texture-backed 2D card MRQ hash、S24 beauty/debug proxy split manifest、S25 planned flipbook tile policy manifest、S26 generated atlas source PNG/hash、S27 UE atlas Texture2D/material parameter binding、S28 静态 atlas-backed 2D card MRQ hash、S29 frame-index atlas material graph/parameter setup、S30 两个离散 FrameIndex 状态的 MRQ hash/pixel delta、S31 runtime playback MRQ hash、S32 Sequencer parameter MRQ hash、S33 playback render-budget manifest、S34 UE/MRQ beauty/debug layer output evidence、S35 MRQ executor callback manifest fallback evidence、S36 NDC impact-frame reuse manifest evidence、S37 NDC runtime write/read blocker、S38 context diagnostics、S39 layout/reference configured-no-writer blocker、S40 asset-internals handler-surface diagnostics、S41 handler/context no-handler-acquired diagnostics、S42 source-route map candidate diagnostics、S43 helper source diagnostics、S44 direct BuildPlugin toolchain-blocked diagnostics、S58 no-retry toolchain inventory diagnostics，以及 S76 BuildPlugin retry-precondition blocker diagnostics。
