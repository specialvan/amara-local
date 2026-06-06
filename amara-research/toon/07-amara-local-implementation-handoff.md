# `amara_local` Toon/VFX 落地实现交接

本文件把 `toon/` 研究结论转成可进入 `amara_local` 的实现输入。目标不是立刻复制大厂产线，而是在本地 UE5 工程中建立一个可 dry-run、可 live apply、可 MRQ 验收、可回滚的 toon shot/VFX 最小生产闭环。

## 范围

### Phase T0：只做本地可验收闭环

必须实现：

1. 登记 `AssetPrimitive`。
2. 校验 asset source/license。
3. 生成或更新 `LevelSequence`。
4. 套用 toon postprocess / outline / MRQ preset。
5. 按 frame/socket/world point 绑定 Niagara FX。
6. 输出 preview render manifest。
7. 支持 rollback manifest。

明确不做：

- 不做引擎 fork custom shading model。
- 不复制无 license GitHub shader。
- 不把 Fab/Marketplace 商业 asset 放入公开仓库。
- 不承诺完整剧集资产管理平台。
- 不复刻某部国漫的受版权保护视觉设计。

## 能力映射

| Capability | 输入 | UE 执行面 | 输出 | 验收 |
| --- | --- | --- | --- | --- |
| `asset_primitive_register` | `asset_primitive.schema.json` | JSON/DataAsset registry | registered primitive id | schema validation pass |
| `toon_license_gate` | primitive source block | manifest validator | pass/fail report | 无 source/license 时 fail |
| `sequencer_shot_build` | shot id、frame range、camera spec | LevelSequence / Python Sequencer API | sequence asset path | sequence exists + frame range matches |
| `toon_npr_material_apply` | actor/material slot/style preset | Material Instance / DataAsset preset | material diff | preview render contains assigned style id |
| `toon_outline_apply` | actor/stencil/outline policy | CustomDepth/Stencil/PostProcess | outline report | stencil ranges do not collide |
| `niagara_project_system_author` | emitter asset、system asset、primitive id、allowed module preset | C++/Editor Utility wrapper around Niagara editor APIs | populated project-owned NiagaraSystem report | emitter handle count and source/target paths recorded |
| `niagara_fx_attach` | primitive id、target、timeline、params | Niagara System + Sequencer Event Track | FX spawn manifest | FX appears at expected frame/socket |
| `niagara_data_channel_bridge` | hit/footstep payload schema | Niagara Data Channel listener system | NDC report | repeated events aggregate through listener |
| `niagara_sim_cache_build` | primitive id、sequence、frame range、seed policy | Niagara Sim Cache | cache report | cache path、seed、frame range、source system recorded |
| `niagara_flipbook_bake` | source Niagara system、bake recipe、material preset | Niagara Flipbook Baker / texture asset | bake report | texture/material path and bake recipe recorded |
| `lightweight_emitter_apply` | simple FX preset、count、bounds、style palette | Niagara Lightweight Emitters | lightweight emitter report | only whitelisted simple FX use this route |
| `volume_fx_import` | VDB/SVT registry id、material preset、preview level | Sparse Volume Texture / Heterogeneous Volume | volume import report | source/license/hash and material parameters recorded |
| `anim_event_fx_bridge` | animation event/notify/socket marker | Sequencer / Animation asset event mapping | timing report | event frame, actor id, socket id, primitive id recorded |
| `mrq_toon_render` | LevelSequence + MRQ preset | Movie Render Queue / command-line MRQ | output images + render manifest | output exists, frame count/hash recorded |

## 建议目录

```text
amara-local/
  docs/toon/
    PRD-toon-vfx-local-reproduction.md
  src/amara_local/toon/
    __init__.py
    asset_primitive.py
    capability_map.py
    license_gate.py
    operation_plan.py
    manifest.py
  src/amara_local/integrations/ue5/
    toon_bridge.py
    sequencer_ops.py
    niagara_ops.py
    mrq_ops.py
  src/amara_local/tests/
    test_toon_asset_primitive.py
    test_toon_license_gate.py
    test_toon_operation_plan.py
    test_toon_manifest.py
```

## 数据模型

### `AssetPrimitive`

`AssetPrimitive` 是复利资产的最小单位。它不是 UE asset 本体，而是 `amara_local` 可以审计和调用的 registry record。

必填字段：

- `primitive_id`：稳定 ID，例如 `fx_sword_slash_arc_v1`。
- `kind`：`niagara_fx`、`toon_material`、`outline_policy`、`postprocess_preset`、`mrq_preset`、`sequencer_template`。
- `ue_asset_path`：UE 内容路径。
- `source.license_class`：`project_owned`、`epic_content`、`fab_standard`、`marketplace_commercial`、`open_source_permissive`、`technique_only`。
- `inputs`：可被 `OperationPlan` 设置的参数。
- `acceptance.preview_level` 和 `acceptance.mrq_preset`。

机器 schema：见 [asset_primitive.schema.json](asset_primitive.schema.json)。
样例 fixture：见 [fixtures/fx_sword_slash_arc_v1.json](fixtures/fx_sword_slash_arc_v1.json)。

### `ToonReproductionManifest`

每次 dry-run 或 live apply 都输出 manifest。manifest 必须回答：

- 使用了哪些 primitive。
- 每个 primitive 的 source/license 是否可 live apply。
- 改了哪些 UE asset path。
- 生成了哪些 preview render。
- rollback 需要删除或恢复哪些 path。

机器 schema：见 [toon_reproduction_manifest.schema.json](toon_reproduction_manifest.schema.json)。
样例 fixture：见 [fixtures/toon_reproduction_manifest.sample.json](fixtures/toon_reproduction_manifest.sample.json)。

### `ToonVfxReproducibilityManifest`

`ToonVfxReproducibilityManifest` 专门记录 VFX 是否具备工程级可重复性：Niagara Sim Cache、Flipbook Baker、Lightweight Emitters、SVT/VDB volume spike、animation event bridge 都在这里登记。它不替代 live apply manifest，而是补充回答“这个 FX 下次能不能按同样参数、同样帧范围、同样 seed/cache/bake 输出”。

机器 schema：见 [toon_vfx_reproducibility_manifest.schema.json](toon_vfx_reproducibility_manifest.schema.json)。
样例 fixture：见 [fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json](fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json)。

### `ToonOperationPlan`

`ToonOperationPlan` 把 script/storyboard 的镜头意图转成可 dry-run/live apply 的 UE 操作序列。它是 `AssetPrimitive` 与 manifest 之间的执行合同。

机器 schema：见 [toon_operation_plan.schema.json](toon_operation_plan.schema.json)。
样例 fixture：见 [fixtures/operation_plan.three_shot_vfx.sample.json](fixtures/operation_plan.three_shot_vfx.sample.json)。
第一轮 spike 计划：见 [10-local-reproduction-spike-plan.md](10-local-reproduction-spike-plan.md)。

### `ToonStyleBoard`

`ToonStyleBoard` 把风格化要求变成可验证数据：光影、材质 ramp、描边 stencil、动画 hold policy、VFX emissive ceiling、MRQ debug 输出都从同一份 styleboard 读取。

机器 schema：见 [toon_styleboard.schema.json](toon_styleboard.schema.json)。
样例 fixture：见 [fixtures/toon_styleboard_xuanhuan_v1.json](fixtures/toon_styleboard_xuanhuan_v1.json)。

### `VfxCandidateRegistry`

`VfxCandidateRegistry` 是采购、私有 fork、benchmark 和 technique-only 评估的机器可读输入。它把 [09-procurement-and-fork-scorecard.md](09-procurement-and-fork-scorecard.md) 里的候选转成可查询 JSON。

机器 schema：见 [vfx_candidate_registry.schema.json](vfx_candidate_registry.schema.json)。
种子数据：见 [vfx_candidate_registry.seed.json](vfx_candidate_registry.seed.json)。

## 第一批内置 primitives

| ID | Kind | R 级别 | UE 实现 | 验收镜头 |
| --- | --- | --- | --- | --- |
| `fx_impact_flash_v1` | `niagara_fx` | R0 | burst sprites + ring mesh + screen flash param | 3 种 hit class preview |
| `fx_sword_slash_arc_v1` | `niagara_fx` | R0 | ribbon/mesh arc + dissolve material | 左右武器 socket 各 48 帧 |
| `fx_aura_loop_v1` | `niagara_fx` | R0 | GPU sprites + curl noise + root attach | 3 秒 loop 不闪烁 |
| `fx_magic_circle_ground_v1` | `niagara_fx` | R0 | ring mesh + rune texture + UV panner | 地面 bind + style id 换色 |
| `fx_manga_focus_burst_v1` | `niagara_fx` | R0 | camera-facing line cards/ribbons | 不遮挡角色脸部中心 |
| `ndc_toon_impact_v1` | `niagara_fx` | R0/R1 | Niagara Data Channel listener | 20 次命中聚合触发 |
| `pp_toon_composite_v1` | `postprocess_preset` | R0 | color step + outline composite + bloom clamp | styleboard preview |
| `mrq_toon_preview_v1` | `mrq_preset` | R0 | MRQ output/AA/burn-in config | 输出路径、帧数、hash |
| `niagara_sim_cache_policy_v1` | `niagara_fx` | R0 | Sim Cache seed/frame/cache path policy | 同一 plan 重跑帧数与输出 hash 稳定 |
| `fx_flipbook_bake_policy_v1` | `niagara_fx` | R0/R1 | Flipbook Baker recipe + generated texture/material path | 烟尘 primitive 有 live-sim 与 flipbook 两档 |
| `fx_lightweight_ember_field_v1` | `niagara_fx` | R0/R1 | Lightweight emitter field | 大量小粒子不阻塞 preview 编辑 |

## OperationPlan 示例

```json
{
  "operation_id": "op_shot_010_slash_fx",
  "capability": "niagara_fx_attach",
  "primitive_id": "fx_sword_slash_arc_v1",
  "target": {
    "actor": "HeroA",
    "socket": "weapon_tip_r",
    "bind_mode": "socket"
  },
  "timeline": {
    "sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_010",
    "start_frame": 84,
    "duration_frames": 18
  },
  "params": {
    "palette": "cyan_gold",
    "arc_angle": 130,
    "width": 36,
    "emissive": 8
  },
  "render_policy": {
    "mrq_preset": "/Game/Amara/Toon/Render/MRQ_ToonPreview",
    "quality": "preview"
  }
}
```

## Dry-run gates

| Gate | Fail 条件 |
| --- | --- |
| `schema_valid` | primitive 或 manifest 不符合 schema |
| `source_registered` | 缺 source URL、source type 或 license class |
| `license_live_allowed` | `license_class=technique_only` 却尝试 live apply |
| `ue_path_allowed` | asset path 不在 `/Game/Amara/Toon/` 或允许列表 |
| `stencil_range_safe` | toon outline stencil range 与角色/FX/场景策略冲突 |
| `mrq_preset_known` | MRQ preset 未登记 |
| `rollback_ready` | live apply 无 rollback entry |

## UE 自动化依据

- Sequencer Python：Epic 官方文档提供 Level Sequence 读取、打开、编辑的 Python 入口。
- MRQ command-line/Python executor：Epic 官方文档支持用 LevelSequence/config/Queue 或自定义 Python Executor 驱动 MRQ。
- Data Assets / Primary Data Assets：Epic 官方文档说明 Data Asset 可存储系统数据，Primary Data Asset 支持 PrimaryAssetId 和 AssetManager bundle。
- Asset Manager：Epic 官方文档说明 Primary/Secondary Assets、PrimaryAssetId、加载/审计/组织资产。
- Niagara Data Channels：Epic 官方文档说明通过 payload 让 Niagara 和 Blueprint/game code 通信，适合命中/脚步等高频事件。
- Niagara Sim Cache：Epic 官方文档说明可在 Sequencer 中缓存 Niagara 系统并处理 Determinism、随机种子和 MRQ temporal samples。
- Niagara Flipbook Baker：Epic 官方文档说明可把 Niagara/Fluids sim bake 成 flipbook texture，用于低成本 replay。
- Lightweight Emitters：Epic 官方文档说明 stateless emitters 可降低简单高数量 FX 的 CPU/内存/开发成本。
- Sparse Volume Textures：Epic 官方文档说明 VDB/SVT 体积数据可进入 UE 渲染路径，适合 Phase 2 体积烟雾 spike。
- Project-owned Niagara authoring：本地 S10 证明 Python 可写 `NiagaraEmitter`/`NiagaraSystem` asset shell，但未暴露 `add_emitter_handle` 与 `FVersionedNiagaraEmitter`；`amara_local` 需要 C++/Editor Utility wrapper 才能把 emitter 安全加入 system。

这些来源已登记在 [source-registry.md](source-registry.md)。

## 验收命令建议

研究包不直接运行 UE Editor。进入实现阶段后建议给 `amara_local` 增加以下命令：

```bash
python -m amara_local.cli toon-validate-primitive --primitive toon/fixtures/fx_sword_slash_arc_v1.json
python -m amara_local.cli toon-validate-styleboard --styleboard toon/fixtures/toon_styleboard_xuanhuan_v1.json
python -m amara_local.cli toon-validate-plan --plan toon/fixtures/operation_plan.three_shot_vfx.sample.json
python -m amara_local.cli toon-validate-candidates --registry toon/vfx_candidate_registry.seed.json
python -m amara_local.cli toon-plan-shot --script tests/fixtures/scripts/basic_short_script.txt --styleboard toon_style_default
python -m amara_local.cli toon-apply-ue5 --plan outputs/toon/<trace_id>.operation_plan.json --dry-run
python -m amara_local.cli toon-apply-ue5 --plan outputs/toon/<trace_id>.operation_plan.json --live --render-preview
```

最低 DoD：

1. `toon-validate-primitive` 能拒绝 missing source/license。
2. `toon-validate-styleboard` 能拒绝非法 stencil range、palette 或 MRQ preset path。
3. `toon-validate-plan` 能验证 3-shot spike operation plan，并确认 `styleboard_id` 与 styleboard fixture 一致。
4. `toon-plan-shot` 能生成包含 5 个内置 primitives 的 operation plan。
5. `toon-apply-ue5 --dry-run` 能输出 manifest 且不改 UE 工程。
6. `toon-apply-ue5 --live --render-preview` 能在测试 UE 工程里生成 LevelSequence、绑定 FX、输出 MRQ preview。
7. manifest 包含 rollback entries。
