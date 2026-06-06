# 本地 UE5 Toon/VFX 复现 Spike 计划

本文件把研究包转成第一轮可执行实测。目标是在本地 UE5 工程中证明：不采购商业资产也能跑通一个 3-shot 动漫动作 VFX 闭环，并且能用 manifest 追踪 source/license、参数、MRQ 输出和 rollback。

## Spike 目标

在 `/Game/Amara/Toon/` 下生成一个 `LS_EpisodePreview`，包含 3 个 shots：

| Shot | 目标 | 必须出现的能力 |
| --- | --- | --- |
| `shot_010_dash` | 冲刺和漫画速度/集中线 | `fx_manga_focus_burst_v1`、camera-space bind、toon postprocess |
| `shot_020_impact` | 刀光命中 | `fx_sword_slash_arc_v1`、`ndc_toon_impact_v1`、Data Channel payload |
| `shot_030_aura` | 爆气和法阵 | `fx_aura_loop_v1`、`fx_magic_circle_ground_v1`、prewarm、ground bind |

## 输入合同

- OperationPlan schema：[toon_operation_plan.schema.json](toon_operation_plan.schema.json)
- OperationPlan fixture：[fixtures/operation_plan.three_shot_vfx.sample.json](fixtures/operation_plan.three_shot_vfx.sample.json)
- StyleBoard schema：[toon_styleboard.schema.json](toon_styleboard.schema.json)
- StyleBoard fixture：[fixtures/toon_styleboard_xuanhuan_v1.json](fixtures/toon_styleboard_xuanhuan_v1.json)
- AssetPrimitive schema：[asset_primitive.schema.json](asset_primitive.schema.json)
- Slash primitive fixture：[fixtures/fx_sword_slash_arc_v1.json](fixtures/fx_sword_slash_arc_v1.json)
- Manifest schema：[toon_reproduction_manifest.schema.json](toon_reproduction_manifest.schema.json)

## 实测阶段

### S0：空工程检查

要求：

- UE 工程存在。
- `/Game/Amara/Toon/` 可写。
- MRQ 插件、Niagara、Sequencer 可用。
- 若导入 Niagara Examples Pack，必须放在 `/Game/External/Epic/NiagaraExamplesPack/`。

验收：

- dry-run manifest 中 `ue_path_allowed`、`mrq_preset_known`、`source_registered` 全部 pass。

### S1：Schema 与 source/license gate

执行：

```bash
python -m amara_local.cli toon-validate-primitive --primitive toon/fixtures/fx_sword_slash_arc_v1.json
python -m amara_local.cli toon-validate-styleboard --styleboard toon/fixtures/toon_styleboard_xuanhuan_v1.json
python -m amara_local.cli toon-validate-plan --plan toon/fixtures/operation_plan.three_shot_vfx.sample.json
```

验收：

- fixture 均通过 schema。
- OperationPlan 的 `styleboard_id` 与 styleboard fixture 一致。
- 把 `source.license_class` 改成 `technique_only` 且 `live_apply_allowed=true` 时必须 fail。

### S2：生成 Sequencer 上下文

执行：

```bash
python -m amara_local.cli toon-apply-ue5 --plan toon/fixtures/operation_plan.three_shot_vfx.sample.json --dry-run
python -m amara_local.cli toon-apply-ue5 --plan toon/fixtures/operation_plan.three_shot_vfx.sample.json --live --skip-render
```

验收：

- `LS_EpisodePreview` 存在。
- `LS_Shot_010_Dash`、`LS_Shot_020_Impact`、`LS_Shot_030_Aura` 存在。
- 每个 shot 的 frame range 与 plan 一致。
- dry-run 和 live manifest 均有 rollback entries。

当前实测状态（2026-06-06）：

- `toon/ue_scripts/toon_create_sequence_sandbox.py` 已通过 `UnrealEditor-Cmd.exe -run=pythonscript` 执行。
- `UE58McpProbe` 中已存在 `/Game/Amara/Toon/Sequencer/LS_EpisodePreview` 和 3 个 shot sequences。
- [ue_sandbox_apply.latest.json](ue_sandbox_apply.latest.json) 记录 4 个 sequence assets 均存在，3 个 episode shot sections 均创建成功。
- 本步骤仍缺 `toon-apply-ue5 --dry-run` 风格 rollback manifest；当前 report 是 UE commandlet apply evidence，不是完整 rollback manifest。

### S3：绑定 VFX primitives

执行：

- `fx_manga_focus_burst_v1` 绑定 camera-space。
- `fx_sword_slash_arc_v1` 绑定 `HeroA.weapon_tip_r`。
- `ndc_toon_impact_v1` 接收 20 次 hit payload。
- `fx_aura_loop_v1` 绑定 `HeroA` root，带 12 帧 prewarm。
- `fx_magic_circle_ground_v1` 绑定 ground world point。

验收：

| Primitive | 验收标准 |
| --- | --- |
| `fx_manga_focus_burst_v1` | 集中线不遮挡脸部中心，持续 24 帧 |
| `fx_sword_slash_arc_v1` | 刀光在第 84 帧开始，18 帧内消散 |
| `ndc_toon_impact_v1` | 20 次 payload 通过一个 listener system 聚合 |
| `fx_aura_loop_v1` | prewarm 后无首帧闪烁 |
| `fx_magic_circle_ground_v1` | 地面法阵半径和 ring count 受参数控制 |

当前实测状态（2026-06-06）：

- `toon/ue_scripts/toon_create_niagara_placeholders.py` 已通过 `UnrealEditor-Cmd.exe -run=pythonscript` 执行。
- `UE58McpProbe` 中已存在 5 个 project-local `NiagaraSystem` 占位资产。
- [ue_niagara_primitives.latest.json](ue_niagara_primitives.latest.json) 记录 5 个 primitive IDs 均有 UE asset path。
- 这些资产仍是 `placeholder_only`，尚未完成可见 emitter/material authoring，也尚未绑定到 Sequencer。
- S10 进一步用 [ue_niagara_project_owned_authoring.latest.json](ue_niagara_project_owned_authoring.latest.json) 证明可创建/加载 project-owned `NiagaraEmitter` 与 `NiagaraSystem` asset shell，但 `NiagaraSystem.add_emitter_handle` 和 `FVersionedNiagaraEmitter` 未暴露给 Python，因此还没有 verified populated NiagaraSystem。

### S4：MRQ 输出

在正式 MRQ 前增加一个轻量 cache/bake gate：

- 先补 `AddEmitterToSystem` 的 C++/Editor Utility wrapper，解决 S10 记录的 emitter-to-system Python blocker。
- 至少一个 hero FX 写出 `niagara_sim_cache_build` dry-run report，记录 source system、frame range、seed policy、cache path。
- 至少一个非 hero smoke/dust primitive 写出 `niagara_flipbook_bake` dry-run report，记录 source system、tile count、fps、texture/material path。
- 如果当前 UE Python surface 还不能自动创建这些资产，manifest 中必须明确 `planned_cache_or_bake=true`，不能把 live sim 当作已缓存资产。

执行：

```bash
python -m amara_local.cli toon-apply-ue5 --plan toon/fixtures/operation_plan.three_shot_vfx.sample.json --live --render-preview
```

验收输出：

```text
outputs/toon/<trace_id>/
  manifest.json
  shot_010_dash/beauty_*.png
  shot_020_impact/beauty_*.png
  shot_030_aura/beauty_*.png
  debug/outline_*.png
```

必须记录：

- frame count。
- MRQ preset path。
- output hash。
- primitive ids。
- source evidence ids。
- rollback entries。

### S5：复利验证

执行：

- 把 `HeroA` 换成 `HeroB` 或换武器 mesh。
- 不改 primitive graph，只改 OperationPlan target/params。

验收：

- slash 仍能绑定新 socket。
- aura 仍能绑定 actor root。
- styleboard/postprocess 不需要重建。
- manifest 能证明本次输出与上次只在 actor/mesh/path 上有差异。

## Pass / Fail 判定

| 项 | Pass | Fail |
| --- | --- | --- |
| Schema | plan、primitive、manifest 都通过 | 任一 JSON 无法验证 |
| StyleBoard | stencil、palette、MRQ preset 一致 | plan 与 styleboard 不一致 |
| License | 所有 live primitives 可 live apply | `technique_only` 或未登记资产进入 live |
| Sequencer | 3 shots + episode sequence 存在 | 只生成孤立 Niagara actor |
| VFX | 5 个 primitive 至少 4 个按帧出现 | 时间轴不可审或靠手动触发 |
| Data Channel | 20 次 hit 聚合到 listener | 每次 hit 都 spawn 独立系统且不可追踪 |
| Cache/Bake | 至少 1 个 Sim Cache 或 Flipbook Baker entry | 重 FX 只靠 live sim 且无 seed/cache/bake 记录 |
| MRQ | beauty + outline debug + manifest | 只有编辑器截图 |
| Rollback | 有可执行 rollback entries | live apply 不可撤销 |
| 复利 | 换角色/武器后仍可跑 | FX graph 需要逐镜头复制 |

## 推荐结论模板

```json
{
  "spike_id": "toonfx-three-shot-r0",
  "decision": "promote_to_phase_t0",
  "passed_gates": [
    "schema",
    "license",
    "sequencer",
    "vfx",
    "data_channel",
    "mrq",
    "rollback",
    "reuse"
  ],
  "next_primitives": [
    "fx_dust_land_v1",
    "fx_speed_lines_camera_v1",
    "fx_energy_orb_charge_v1"
  ]
}
```
