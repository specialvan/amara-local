# 下一轮 UE5 动漫产线与 VFX 本地复现深挖

日期：2026-06-06

本文件是在 Opus 第一轮基础上的增量深挖。目标不是重复“哪些项目用了 UE5”，而是继续追问两件事：

1. 成熟产线到底把 UE 放在什么位置，哪些模式能被 `amara_local` 降维复现。
2. 2025-2026 年 UE5 VFX/NPR 能力里，哪些已经足够进入本地工程 spike，哪些只能放到 Phase 2。

## 新增结论

1. **成熟 UE 动画产线不只有 final render。** `KPop Demon Hunters` 的公开案例显示 UE 在成熟电影/动画链路里可承担 layout/previs、USD 往返、实时体积预览、crowd proxy、灯光曲线传递等任务；即使最终帧不由 UE 渲染，也能显著提升镜头决策速度。
2. **UE5 风格化剧集的可复现核心是 world-first + camera coverage + style constraints。** `Max & the Midknights` 比单个 toon shader 更有价值：先搭完整 CG world，再用 UE 虚拟摄影和整季工程上下文做镜头，而不是每个镜头孤立搭景。
3. **本地 VFX 复现的下一批工程能力应补 Sim Cache、Lightweight Emitters、Flipbook Baker。** 这三项比“再买一个 VFX 包”更能降低回归成本：重 FX 可缓存、简单 FX 可低开销批量铺、非 hero 烟火可 bake 成 flipbook。
4. **SVT/VDB 与 Houdini Pyro 是高质量烟雾/云雾方向，但不应进 Phase T0 DoD。** 它们适合做 `phase2_spike`：导入一段 loopable VDB/Sparse Volume，写清 cache、版本、MRQ 成本，再决定是否产品化。
5. **Substrate 值得作为 toon 材质中期路线，但不是第一刀。** UE5.7 把 Substrate 标为 production-ready 后，它可作为 layered toon material 的研究入口；Phase T0 仍以材质函数、postprocess、stencil outline 为主。
6. **project-owned Niagara 的下一步不是继续盲写 Python graph，而是补 editor-side authoring wrapper。** 本机 S10 已证明 Python 能写入 `NiagaraEmitter`/`NiagaraSystem` asset shell，但 `FVersionedNiagaraEmitter`、`NiagaraEditorUtilities`、`NiagaraSystem.add_emitter_handle/get_num_emitters` 没有暴露；因此 R0 资产复利要先补受控 C++/Editor Utility bridge。
7. **S11 已把 wrapper 源码落到 UE sandbox，但验证被 C++ toolchain 阻塞。** `AmaraToonNiagaraAuthoring` 已提供 `AddEmitterToSystemJson` 设计，用于调用 `FNiagaraEditorUtilities::AddEmitterToSystem`；本机只有 MSVC `14.43.34808`，属于 UE 5.8 UBT banned toolchain，因此下一步不是继续写 Niagara graph，而是先安装/切换合规编译器后重跑 S11。

## 新增成熟产线案例

| 案例 | UE 所在流程段 | 可降维复现能力 | 不应误写 |
| --- | --- | --- | --- |
| `KPop Demon Hunters` / Sony Pictures Imageworks | layout/previs、Maya rig 导入、USD 往返、Control Rig 多角色、Blueprint 换装、Foliage crowd、实时 volumetric fog、UE 灯光曲线导出到 Katana | `ue_layout_preview_bridge`、`usd_layout_manifest`、`crowd_proxy_layer`、`volumetric_previs_layer`、`lighting_curve_export_stub` | 不写成 UE final-frame 渲染案例 |
| `Max & the Midknights` / Nickelodeon | UE5 风格化连续剧；world-first；虚拟摄影；整季同一 UE project；模块化城镇、群体角色和手工质感 VFX | `world_first_preview_map`、`camera_coverage_generator`、`season_context_manifest`、`handcrafted_vfx_styleboard` | 不写成 anime cel-shading 标杆 |
| Game Animation Sample Project | Motion Matching、Pose Search、Chooser、Traversal/locomotion 样例 | `action_motion_base_private`、`anim_event_to_fx_attach`、`socket_marker_policy` | 不当作 VFX 包；只做动作 timing 和 attach 基线 |

## 对现有 `toon` 路线的修正

### 1. 把 “final render” 与 “layout/previs industrialization” 分开

国内案例仍优先看《遮天》《沧元图》《斗罗大陆2》这类 UE5 动画剧集证据。但成熟产线还有另一条同样现实的路径：UE 先承担镜头决策、预演、体积/灯光近似和 crowd proxy，最终再回到 Katana/离线渲染。

对 `amara_local` 的含义：

- `sequencer_shot_build` 不应只服务 MRQ final，也应能输出 layout review manifest。
- `ToonReproductionManifest` 需要标记 `render_authority`: `ue_preview`、`ue_final_candidate`、`external_final`。
- `AssetPrimitive` 可以登记 preview-only proxy，例如 crowd card、fog proxy、lighting curve，而不要求它们都进入 final frame。

### 2. world-first 镜头沙盒比单镜头 demo 更接近产线

`Max & the Midknights` 的关键不是“UE5 很强”，而是先建可拍摄世界。对本地复现来说，`LV_ToonPreview` 不应只是一个空场景加地面；它应逐步变成固定的 episode sandbox：

- 固定世界比例、地面、遮挡、标准灯光、3 个镜头区。
- 角色、武器、FX attach socket、camera rails 都在同一 preview world 中验证。
- MRQ 输出支持 single-shot 与 3-shot cutdown 两档。

这会直接提高资产复用率，因为每个 primitive 都在同一个世界尺度和相机规范下验收。

### 3. VFX 本地复现新增 R0/R1 能力

| 能力 | 推荐等级 | 用法 | 最小验收 |
| --- | --- | --- | --- |
| Niagara Sim Cache | R0 | 重 FX 和需要 MRQ temporal samples 的系统先 cache；manifest 记录 cache path、frame range、seed、插值策略 | 同一 OperationPlan 重跑两次，cached FX frame count 与 hash 稳定 |
| Lightweight Emitters | R0/R1 | 简单 sparks、embers、speed streaks、dust motes 用 stateless emitter 批量铺 | 100 个简单 emitter preview 不造成明显 Sequencer 编辑卡顿 |
| Niagara Flipbook Baker | R0/R1 | 把非 hero Niagara Fluids / 3D gas smoke bake 成 flipbook，再用 Sprite/SubUV 回放 | 同一烟尘 primitive 同时有 live-sim 与 flipbook 两档，并在 manifest 中记录 bake 参数 |
| Game Animation Sample attach baseline | R1 | 私有导入动作样例或重建 motion timing，用 anim notify/socket marker 驱动 VFX attach | slash、impact、aura 能跟随一段标准 locomotion/action clip |
| Substrate toon material spike | R2 | 研究 layered toon material、衣料/金属/皮肤混合，不替代 Phase T0 postprocess | 1 个角色材质能在 Substrate 与 Material Function 路线间对比输出 |

### 4. Phase 2 高质量体积路线

| 方案 | 价值 | 风险 | 采用决策 |
| --- | --- | --- | --- |
| Sparse Volume Texture / VDB | 高质量烟、云、法术体积；适合玄幻大招和环境氛围 | 文件体积、采样成本、MRQ 时间、材质调参复杂 | `phase2_spike` |
| SideFX Project GROT 式 Houdini pyro -> UE | 可生成 loopable smoke/VDB，适合资产复利 | Houdini 工程与 license 隔离、DCC 版本、导出参数管理 | `phase2_spike` |
| Niagara Fluids live sim | 迭代快，适合 hero FX lookdev | final 重跑不稳定和性能成本 | 先 cache 或 bake 后进入 MRQ |

最低 spike 应只做一个镜头：

```json
{
  "primitive_id": "fx_loopable_vdb_smoke_column_v1",
  "source": "project_owned_houdini_export",
  "inputs": {
    "vdb_path": "source-controlled hash or private asset registry id",
    "duration_frames": 96,
    "density_scale": 0.8,
    "wind_vector": [0.2, 0.0, 0.1]
  },
  "acceptance": {
    "preview_level": "/Game/Amara/Toon/Preview/LV_VolumeFXPreview",
    "render_modes": ["ue_preview", "mrq_preview"],
    "must_record": ["asset_hash", "voxel_resolution", "material_instance", "frame_range"]
  }
}
```

## 新增候选优先级

| 优先级 | 候选 | 决策 | 原因 |
| --- | --- | --- | --- |
| P0 | Niagara Sim Cache | `implement_now` | 解决重 FX 在 Sequencer/MRQ 中的可重复性问题 |
| P0 | Niagara Flipbook Baker | `implement_now` | 让烟火/云雾从 expensive live sim 降级成可复用 texture asset |
| P1 | Lightweight Emitters | `implement_now` | 对 speed line、sparks、embers、环境粒子这类高频小 FX 很合适 |
| P1 | Game Animation Sample 私有动作基线 | `adopt_private` | 给动作 VFX timing/socket/notify 提供稳定输入 |
| P2 | Substrate toon material spike | `phase2_spike` | 可探索更高质量 toon material，但不应打断现有 Phase T0 |
| P2 | SVT/VDB + Houdini pyro | `phase2_spike` | 质量高但成本高，必须等 MRQ/cache/manifest 基线稳定 |

## 对 `amara_local` 的新增 capability 建议

| Capability | 输入 | 输出 | Gate |
| --- | --- | --- | --- |
| `niagara_sim_cache_build` | primitive id、sequence、frame range、seed policy | cache asset path、cache hash | cache path 在允许目录；frame range 匹配 plan |
| `niagara_flipbook_bake` | source Niagara system、camera/framing、tile count、fps | flipbook texture path、material instance path | bake 参数入 manifest；禁止覆盖未登记 texture |
| `lightweight_emitter_apply` | simple FX preset、count、bounds、style palette | lightweight emitter report | 只能用于白名单模块；hero FX 禁用 |
| `volume_fx_import` | VDB/SVT registry id、material preset、preview level | volume asset report | source/license/hash 必填；默认 `phase2_spike` |
| `anim_event_fx_bridge` | animation clip/notify/socket marker、OperationPlan event | FX attach timing report | event frame、socket、actor id 必须可审计 |

机器合同已补充为：

- [toon_vfx_reproducibility_manifest.schema.json](toon_vfx_reproducibility_manifest.schema.json)：定义 cache、bake、lightweight、volume、animation event bridge 的 manifest 结构。
- [fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json](fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json)：把 `fx_sword_slash_arc_v1`、`fx_aura_loop_v1`、`fx_manga_focus_burst_v1` 映射成可审计 cache/bake/lightweight 计划，并把 VDB volume 明确降级为 Phase 2。
- [ue_vfx_repro_api.latest.json](ue_vfx_repro_api.latest.json)：本地 UE 5.8 read-only commandlet probe，确认 Sim Cache、Niagara Baker、stateless/lightweight、SparseVolume/HeterogeneousVolume、Substrate、Sequencer event bridge 的 Python-visible API surface。
- [ue_vfx_cache_bake_apply.latest.json](ue_vfx_cache_bake_apply.latest.json)：本地 UE 5.8 write/apply commandlet report，创建 `NiagaraSimCache` 与 `NiagaraStatelessEmitterTemplate` asset shell，并把 Flipbook Baker 留在需要 preview world/component 的下一 gate。
- [ue_vfx_preview_capture.latest.json](ue_vfx_preview_capture.latest.json)：本地 UE 5.8 preview capture report，创建 preview level，spawn/tick Niagara component，尝试 Sim Cache immediate capture，并请求 Baker static mesh capture；当前因 placeholder system 没有有效 simulation data，cache frame count 仍为 0。
- [ue_niagara_template_source.latest.json](ue_niagara_template_source.latest.json)：本地 UE 5.8 template-source report，加载 Epic Niagara template，复制为 `/Game/Amara/Toon/FX/Niagara/NS_SwordSlashArc_TemplateDerived`，spawn/tick 后尝试 Sim Cache 与 Baker capture；当前证明 template source gate 已到位，但 cache frame count 仍为 0。
- [ue_niagara_capture_diagnostics.latest.json](ue_niagara_capture_diagnostics.latest.json)：本地 UE 5.8 capture-diagnostics report，记录 component lifecycle、forced solo/tick behavior、默认/Debug immediate capture 和 multi-frame helper exposure；当前将 blocker 缩小到 commandlet 下 component inactive/tick disabled 与 Python multi-frame helper 不暴露。探索输出 [ue_niagara_capture_diagnostics.non_nullrhi.latest.json](ue_niagara_capture_diagnostics.non_nullrhi.latest.json) 说明省略 `-nullrhi` 仍会走 Null RHI commandlet。
- [ue_niagara_editor_exec_capture.latest.json](ue_niagara_editor_exec_capture.latest.json)：本地 UE 5.8 S9 editor-environment report，记录同一 diagnostics 脚本在 `-ExecutePythonScript` + D3D12 下让 component active/tick-enabled，并产生 `max_cache_frame_count=1` 的 immediate Sim Cache；该证据只升级 template-derived Sim Cache lifecycle，不升级到 project-owned toon FX 或 MRQ 输出。
- [ue_niagara_project_owned_authoring.latest.json](ue_niagara_project_owned_authoring.latest.json)：本地 UE 5.8 S10 authoring report，记录 `/Game/Amara/Toon/FX/NiagaraAuthoring` 下 project-owned `NiagaraEmitter`/`NiagaraSystem` asset shell 写入；当前 blocker 是 Python 未暴露 `FVersionedNiagaraEmitter`、`NiagaraEditorUtilities` 和 `NiagaraSystem.add_emitter_handle/get_num_emitters`，所以还不能证明 system 内有 emitter handle。
- [ue_niagara_project_system_wrapper.latest.json](ue_niagara_project_system_wrapper.latest.json)：S11 wrapper report，记录 `AmaraToonNiagaraAuthoring` C++ plugin 源码已落地，但本机 UE 5.8 UBT 拒绝 MSVC `14.43.34808`，因此当前 evidence level 为 `wrapper_build_blocked`，不是 populated system 证据。

本地 probe 的直接结论：

| Surface | 本地状态 | 下一步 |
| --- | --- | --- |
| Sim Cache | `python_class_and_component_methods`；S5 已创建 `NiagaraSimCache` asset shell；S6/S7/S8 在 commandlet/NullRHI 下仍为 0 帧；S9 在 `-ExecutePythonScript` editor-environment + D3D12 下让 template-derived component active/tick-enabled，并得到 `max_cache_frame_count=1` | 下一步给 project-owned NiagaraSystem 写入可见 CPU emitter，并验证 multi-frame/Sequencer cache 与 deterministic 重跑 |
| Project-owned Niagara authoring | S10 已创建/加载 project-owned `NiagaraEmitter` 与 `NiagaraSystem` asset shell；S11 已补 `AmaraToonNiagaraAuthoring` C++ wrapper 源码，但本机 MSVC `14.43.34808` 被 UE 5.8 UBT 拒绝，当前为 `wrapper_build_blocked` | 先安装/切换合规 C++ toolchain，再启用 wrapper，把 project-owned emitter 安全加入 system，之后才进入可见 FX 与 cache gate |
| Niagara Baker / Flipbook | `python_classes_detected`；S6/S7 已请求 static mesh capture 并创建 `SM_SwordSlashArc_BakerProbe` / `SM_SwordSlashArc_TemplateDerived_BakerProbe` | 下一步验证输出 mesh/texture 是否含可用内容，必要时切换非 NullRHI 或 authored renderer |
| Stateless / Lightweight | `stateless_classes_detected`；S5 已创建 `NiagaraStatelessEmitterTemplate` asset shell | 下一步写入可见 simple-FX 模块/renderer |
| Sparse Volume / Heterogeneous Volume | `python_classes_or_plugin_detected` | 仍保持 Phase 2，但不再是“未知 API” |
| Substrate | `python_symbols_detected`，含 `MaterialExpressionSubstrateToonBSDF` | 可做材质研究 spike，不阻塞 Phase T0 |
| Sequencer event bridge | `sequencer_event_classes_detected` | 可把 anim/operation timing 转成可审计 event bridge |

## 下一步工程切片

1. 在 `toon_operation_plan.schema.json` 后续版本中新增可选字段：`cache_policy`、`bake_policy`、`render_authority`。
2. 在 `toon_reproduction_manifest.schema.json` 后续版本中新增 `cache_assets`、`baked_assets`、`preview_only_assets`。
3. 在 S9/S10/S11 基础上，先解决 UE 5.8 C++ toolchain，启用并验证 `AddEmitterToSystem` wrapper，再把 `NS_SwordSlashArc_Placeholder` 从空 placeholder 提升为 project-owned 最小可见 CPU NiagaraSystem；template-derived asset 只作为定位参考，不能作为最终 primitive。
4. 私有导入 Game Animation Sample 或重建一段许可清晰的 action clip，用来测 `anim_event_fx_bridge`。
5. 只在 MRQ preview 和 rollback manifest 跑通后，启动 `fx_loopable_vdb_smoke_column_v1`。

## 决策边界

- `KPop Demon Hunters` 只升级 layout/previs 价值，不升级 UE final-frame 结论。
- `Max & the Midknights` 可作为 UE5 风格化剧集工程参考，但不是国漫项目事实。
- Game Animation Sample 是动作输入基线，不是 VFX 成品包。
- Sim Cache、Flipbook Baker、Lightweight Emitters 是工程复现能力，应进入 R0/R1；SVT/VDB、Substrate、Houdini pyro 应分离成 Phase 2 spike。
- S10 的 project-owned asset shell 不等于 project-owned populated system；S11 的 wrapper 源码也不等于已编译/已运行 wrapper。未跑通 emitter-to-system wrapper 前，不能把 `NS_SwordSlashArc_ProjectOwnedAuthoringProbe` 当成可见 FX primitive。
