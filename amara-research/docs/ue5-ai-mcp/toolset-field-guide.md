# UE5.8 AI 影视 Toolset Field Guide

本指南基于当前运行中的 UE5.8 MCP `describe_toolset` 输出整理。它的用途是帮助后续 agent 在进入 MetaHumans/Sequencer/Niagara PoC 前，快速判断该调用哪个 toolset、哪些调用只读、哪些调用会写资产或改场景。

## 0. 推荐加载顺序

新 MCP session 先加载这些 toolset：

1. `toolset_registry.toolsets.core.asset.AssetTools`
2. `toolset_registry.toolsets.core.scene.SceneTools`
3. `toolset_registry.toolsets.core.actor.ActorTools`
4. `ToolsetRegistry.EditorAppToolset`
5. `animation_toolset.toolsets.sequencer.SequencerTools`
6. `animation_toolset.toolsets.keyframing.SequencerKeyframingTools`
7. `animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools`
8. `NiagaraToolsets.NiagaraToolset_System`
9. `NiagaraToolsets.NiagaraToolset_Component`
10. `SlateInspectorToolset.SlateInspectorToolset`

先读项目和场景，再创建资产。不要一上来写 Sequencer 或 Niagara。

## 1. 只读盘点工具

### AssetTools

用途：找资产、查依赖、加载资产、确认能否编辑。

高价值工具：

- `find_assets`：按 folder/class/name 搜资产。Phase 0 首选。
- `load_asset`：把资产路径转为 UObject 引用，供其他 toolset 使用。
- `get_dependencies` / `get_referencers`：确认样例资产依赖，避免误删或覆盖。
- `exists`：创建草稿资产前确认路径是否已存在。
- `is_dirty` / `can_edit_asset`：保存前检查状态。

写操作：

- `create_folder`
- `duplicate`
- `move`
- `delete`
- `save_assets`
- `write_file`

安全约束：写操作只允许 `/Game/AI_Drafts/` 或项目本地安全目录。

### SceneTools

用途：读当前 level、查 actor、把资产或 class 放进场景。

高价值工具：

- `get_current_level`
- `find_actors`
- `get_folders`
- `get_actors_in_folder`
- `trace_world`

写操作：

- `load_level`
- `add_to_scene_from_asset`
- `add_to_scene_from_class`
- `remove_from_scene`
- `set_actor_folder`
- `rename_folder`
- `delete_folder`

安全约束：Phase 0 不调用写操作。进入 PoC 时给新增 actor 加统一前缀，例如 `AI_Draft_`。

### ActorTools

用途：读写 actor transform、component、tag、label。

高价值工具：

- `get_actor_transform`
- `set_actor_transform`
- `get_components`
- `add_component`
- `get_actor_bounds`
- `add_tag`
- `set_label`

安全约束：对既有 MetaHuman actor 先只读 transform/bounds/component。新增 tag 可以用 `AI_Draft` 标记，但移动/改 transform 前要确认它是不是草稿 actor。

### EditorAppToolset

用途：编辑器视口、选择、内容浏览器、截图和资产编辑器。

高价值工具：

- `GetCameraTransform`
- `SetCameraTransform`
- `FocusOnActors`
- `GetVisibleActors`
- `GetSelectedActors`
- `GetSelectedAssets`
- `OpenEditorForAsset`
- `CaptureEditorImage`
- `CaptureAssetImage`

安全约束：`SetCameraTransform` 只影响编辑器视口，不等于 Sequencer camera key。用于观察和截图，不要误认为已经写入镜头。

## 2. Sequencer 工具

### SequencerTools

用途：Level Sequence 生命周期、绑定、轨道、section、playback range、camera、folder、selection、锁定。

已验证工具数：140。

高价值方向：

- 创建或打开 sequence。
- 设置 display rate、tick resolution、playback range。
- 添加 actor/camera binding。
- 添加 tracks 和 sections。
- 管理 bindings、tags、folders。
- `set_section_animation`：给 skeletal animation section 指定 AnimSequence。
- `fix_actor_references`、`remove_invalid_bindings`：清理绑定问题。
- `set_sequence_locked`：防止误编辑。

调用策略：

1. 先用 `AssetTools.exists` 检查 `/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s`。
2. 创建或复制 sequence。
3. 设置 5 秒范围。
4. 绑定 camera/MetaHuman/FX actor。
5. 再进入 keyframing。

风险：Sequencer 工具很多，名字相似。调用前优先 `describe_toolset` 查输入 schema，尤其是需要 `LevelSequence`、`MovieSceneBindingProxy`、`MovieSceneSection` 引用的工具。

### SequencerKeyframingTools

用途：channel key、curve editor、默认值、关键帧读写。

已验证工具数：22。

高价值工具：

- `get_channel_names`
- `add_key_float`
- `add_key_bool`
- `add_key_integer`
- `add_key_string`
- `get_keys`
- `remove_key_at_frame`
- `set_default_value`
- `bake_channel_keys`
- `open_curve_editor`

调用策略：

1. 从 Sequencer section 拿 channel names。
2. 对 camera transform 常见 channel：`Location.X/Y/Z`、`Rotation.X/Y/Z`。
3. 先用 `get_keys` 看原有 key。
4. 对草稿 section 写 key。

风险：不要对原 sample sequence 的 section 写 key。必须先确认 sequence 路径在 `/Game/AI_Drafts/`。

### SequencerControlRigTools

用途：Sequencer 内 Control Rig track、control value、选择、空间、层、FBX 导入导出。

已验证工具数：72。

高价值工具：

- `get_control_rigs`
- `find_or_create_track`
- `get_controls_info`
- `get_transform`
- `set_transform`
- `select_control`
- `clear_selection`
- `frame_selection`
- `import_fbx_to_rig`
- `export_fbx_from_rig`

调用策略：

1. 先查 sequence 里是否已有 ControlRig。
2. 用 `get_controls_info` 找可控项。
3. 只对少数 control 做轻量 key，例如 head/eyes/body root。
4. 每次写之前确认当前 sequence 是草稿。

风险：MetaHuman ControlRig 复杂，PoC 阶段不要大规模改控制器。先做 camera + Niagara，再做 ControlRig 增强。

## 3. Niagara 工具

### NiagaraToolset_System

用途：Niagara System 编辑、schema/topology、emitter/module/renderer/user variable、stack issues。

已验证工具数：41。

高价值工具：

- `CreateNiagaraSystem`
- `GetSystemInfo`
- `GetSystemSchema`
- `GetSystemTopology`
- `GetUserVariables`
- `GetSystemCompileState`
- `GetStackIssues`
- `GetScriptStackTopology`
- `GetRendererSchema`
- `SetSystemData`
- `SetEmitterData`
- `SetRendererData`
- `SetModuleEnabled`
- `SetStackInputData`
- `ApplyStackIssueFix`

调用策略：

1. 创建或复制 `/Game/AI_Drafts/Niagara/NS_AI_MangaImpact`。
2. 调 `GetSystemInfo` 获取全貌。
3. 调 schema/topology 后再设置 data，不猜字段名。
4. 设置后查 compile state 和 stack issues。

风险：Niagara schema 字段多，不能凭自然语言猜属性名。必须先读 schema/topology，再写。

### NiagaraToolset_Component

用途：场景中 NiagaraComponent 的 system 和 user variable 覆盖。

已验证工具数：4。

工具：

- `SetSystem`
- `GetUserVariables`
- `GetVariable`
- `SetVariable`

调用策略：

1. 用 `SceneTools.add_to_scene_from_class` 或 Blueprint/actor 创建承载 actor。
2. 用 `ActorTools.add_component` 添加 NiagaraComponent。
3. 用 `SetSystem` 绑定 `NS_AI_MangaImpact`。
4. 用 `SetVariable` 做实例级强度、颜色、时长等控制。

风险：`SetVariable` 只能设置已暴露 user variable。先用 system/component 的 `GetUserVariables`。

## 4. SlateInspector 工具

用途：编辑器 UI 的 snapshot、screenshot、click/type/wait。

已验证工具数：14。

高价值工具：

- `Windows`
- `Snapshot`
- `Observe`
- `ListObservers`
- `WaitFor`
- `Screenshot`
- `Click`
- `Type`
- `PressKey`
- `SelectOption`
- `FillForm`

调用策略：

1. 先 `Windows` 找窗口。
2. 对目标窗口或 panel 调 `Observe`。
3. 用 `Snapshot` 读 refs。
4. 再 `Click` / `Type` / `Screenshot`。
5. 完成后 `Unobserve`。

风险：SlateInspector 适合 UI 验证和辅助操作，不适合替代资产 API。能用 Asset/Sequencer/Niagara toolset 时，优先用结构化 toolset。

## 5. Phase 0 只读调用顺序

建议后续 agent 从这个顺序开始：

1. `SceneTools.get_current_level`
2. `AssetTools.find_assets` 搜 `/Game` 下 `LevelSequence`、`SkeletalMesh`、`Blueprint`、`NiagaraSystem`
3. `SceneTools.find_actors` 查当前 actor
4. `EditorAppToolset.GetOpenAssets`
5. `EditorAppToolset.GetCameraTransform`
6. `SlateInspectorToolset.Windows`
7. `SlateInspectorToolset.Snapshot`
8. `SlateInspectorToolset.Screenshot`

已有脚本：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Invoke-Ue58McpPhase0Inventory.ps1
```

该脚本会执行前 6 类基础只读盘点，并默认跳过 Slate snapshot 以控制报告体积。需要 UI 树时加 `-IncludeSlateSnapshot`。

Phase 0 结束前不要调用：

- `save_assets`
- `delete`
- `move`
- `add_to_scene_*`
- `set_actor_transform`
- `CreateNiagaraSystem`
- Sequencer 创建/写 key

## 6. Phase 1 写操作前检查

进入写操作前必须确认：

- 当前项目是 UE5.8 PoC 副本，不是原始 MetaHumans 项目。
- 当前目标路径在 `/Game/AI_Drafts/`。
- 目标 sequence 不存在，或用户确认覆盖草稿。
- 需要加载的 toolset 已 load。
- 若使用 `load_toolset` 的手写脚本，按 JSON-RPC `id` 取 SSE 结果。
