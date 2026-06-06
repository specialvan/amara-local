# 跑在产线上的插件 / Skill 候选

本文件把 NPR shader、auto-outline、Niagara 动漫 FX、Sequencer/MRQ 流程拆成可进入 `amara_local` 的 skill/plugin 单元。核心原则：每个 skill 必须能 dry-run、能声明输入输出、能登记 license/source、能生成可检查 manifest。

## Skill 候选总表

| Skill | 目的 | UE5 实现面 | 一人逆向/复利 | 验收产物 |
| --- | --- | --- | --- | --- |
| `toon_npr_material_apply` | 给角色/道具套 toon 材质模板 | Material Instance、Material Function、DataAsset preset | 高 | 角色材质参数 diff、preview render |
| `toon_outline_apply` | 自动设置描边策略 | CustomDepth/Stencil、inverted hull component、postprocess material | 高 | outline map、stencil report、preview render |
| `toon_postprocess_apply` | 套风格化后期和 LUT | Post Process Volume、MRQ preset、OCIO/LUT | 高 | MRQ preset JSON/asset、样张 |
| `niagara_fx_attach` | 把 FX 绑定到角色 socket/世界点/镜头事件 | Niagara System、User Parameter、Sequencer track | 高 | LevelSequence event track、FX spawn manifest |
| `niagara_fx_batch_preview` | 批量预览特效库 | Preview map、camera rail、MRQ | 高 | 每个 FX 的 turntable/shot PNG |
| `niagara_data_channel_bridge` | 聚合命中/脚步/碎片等高频事件 | Niagara Data Channel、Blueprint/Python bridge、Sequencer event | 高 | NDC payload schema、listener system、性能/触发报告 |
| `niagara_sim_cache_build` | 缓存重 FX，保证 MRQ/Sequencer 重跑稳定 | Niagara Sim Cache、Sequencer、MRQ | 高 | cache asset path、frame range、seed/hash report |
| `niagara_flipbook_bake` | 把非 hero 烟火/云雾烘成 flipbook 资产 | Niagara Flipbook Baker、SubUV material、MRQ | 高 | flipbook texture、bake recipe、source system report |
| `lightweight_emitter_apply` | 批量铺低成本简单小 FX | Niagara Lightweight Emitters、style preset | 高 | emitter count、bounds、style params report |
| `sequencer_shot_build` | 从 storyboard/action plan 生成镜头 | LevelSequence、CineCameraActor、Control Rig hooks | 中 | `.uasset` sequence、shot manifest |
| `mrq_toon_render` | 输出可审片的预览/最终帧 | Movie Render Queue、Python executor | 高 | render job manifest、输出路径、hash |
| `houdini_niagara_import` | 把 Houdini 点缓存/VDB 风格输入转为 Niagara | Houdini Niagara data interface、CSV/HBJSON/cache | 中 | imported cache asset、Niagara parameter map |
| `volume_fx_import` | 导入 SVT/VDB 体积烟雾或云雾 spike | Sparse Volume Texture、Heterogeneous Volume、Material Instance | 低到中 | volume asset path、voxel/hash/material report |
| `anim_event_fx_bridge` | 用动作事件/notify/socket marker 驱动 FX timing | Animation Sequence、Gameplay/Anim Notify、Sequencer | 中 | event-to-FX timing manifest |
| `asset_license_gate` | 阻止未登记来源资产进入 live apply | manifest validation、source registry | 高 | fail/pass report |

## 产线插件/能力分类

### 1. UE 内建能力：优先产品化

- **Sequencer**：镜头、相机、事件、Control Rig、Niagara spawn 都应在这里统一调度。
- **Movie Render Queue (MRQ)**：用于 preview/final 输出，和 `amara_local` 的 render control 能力天然贴合。
- **Niagara**：动漫 FX 的核心执行层，所有高频特效必须沉淀为 Niagara System + Module Script + User Parameter。
- **Niagara Data Channels**：命中、脚步、弹道、碎片这类高频事件不应该每次都 spawn 独立系统；用 Data Channel payload 驱动共享 listener system，更适合动作镜头回归和性能控制。
- **CustomDepth/Stencil/PostProcess**：NPR 和描边的第一阶段主路径。
- **Groom/Chaos Cloth**：作为角色质量提升层，先接 sim cache，不先做自动解算平台。

这些能力的好处是 license 清晰、自动化接口稳定、和 UE Python/C++/Blueprint 均可桥接。

### 2. 商业插件/资产：用于加速，不作为核心依赖

可采购核验的方向：

- Fab/Marketplace toon shader 和 stylized rendering system。
- Fab/Marketplace Niagara stylized/anime/magic VFX packs。
- Ornatrix 或其他 Unreal hair/fur 商业插件。

落地规则：

1. 采购资产只能进入本地私有资产库，不进入公开仓库。
2. `source-registry` 必须记录 asset URL、license、版本、可再分发边界。
3. 从商业资产里抽象出的参数 schema 和评估结论可以进入 `amara_local`，贴图、材质、Niagara graph 本体不能随意复制。

### 3. 开源/公开 GitHub：用于逆向学习

目前发现的 UE toon shader repo 多数未检测到 SPDX license。无 license repo 的正确使用方式：

- 可以阅读、运行、评估思路。
- 不把源码、材质图、shader 文件复制进项目。
- 若要采用，需要补 license 授权或换成许可清晰的实现。

可学习的模式：

- toon ramp / stepped lighting 参数组织；
- outline pass 的性能取舍；
- engine fork 自定义 shading model 的上限与维护成本；
- Niagara-Houdini 数据接口如何把点属性带入 FX。

## `amara_local` 数据模型建议

新增一个轻量 `AssetPrimitive` 记录每个复利资产：

```json
{
  "primitive_id": "fx_sword_slash_arc_v1",
  "category": "niagara_fx",
  "ue_asset_path": "/Game/Amara/FX/SwordSlash/NS_SwordSlashArc",
  "inputs": {
    "socket": "weapon_tip",
    "color": "linear_rgb",
    "duration": "seconds",
    "intensity": "float"
  },
  "preview_level": "/Game/Amara/Preview/LV_FXPreview",
  "mrq_preset": "/Game/Amara/Render/MRQ_ToonPreview",
  "source": {
    "type": "internal",
    "license": "project-owned",
    "evidence": "preview hash + manifest"
  }
}
```

新增一个 `ToonCapabilityMap`：

```json
{
  "backend": "official_ue58_mcp",
  "capabilities": {
    "toon_npr_material_apply": ["dry_run", "live_apply", "rollback"],
    "toon_outline_apply": ["dry_run", "live_apply", "rollback"],
    "niagara_fx_attach": ["dry_run", "live_apply", "preview_render"],
    "sequencer_shot_build": ["dry_run", "live_apply", "preview_render"],
    "mrq_toon_render": ["dry_run", "render_manifest"]
  }
}
```

## 一人可逆向优先级

| 优先级 | 项目 | 原因 |
| --- | --- | --- |
| P0 | MRQ preset + preview map + source/license gate | 没有验收输出和 license gate，后续资产越多风险越大 |
| P1 | Postprocess toon + stencil outline | 最快产出可见风格，技术债可控 |
| P1 | 10 个 Niagara FX primitives | 直接服务“动漫动作 VFX”目标，复利高 |
| P1 | Sim Cache + Flipbook Baker | 让重 FX 和烟火云雾具备重复渲染、低成本预览和 manifest 可追踪性 |
| P1 | Niagara Examples Pack 私有 fork + Data Channels impact bridge | 官方 UE5.7 样例已经包含 50+ systems、Effect Types、scalability、Data Channels 和 Animation Notify 示例，是最快的安全基线 |
| P1 | Lightweight Emitters | 适合 sparks、embers、dust motes、speed streaks 这类大量简单小 FX |
| P2 | Sequencer event track 自动化 | 把 script/storyboard 变成真实镜头 |
| P2 | Game Animation Sample 私有动作基线 | 给 slash/impact/aura attach timing 提供可重复动作输入 |
| P2 | Houdini Niagara point cache | 对高质量法术/烟尘/能量体提升明显 |
| P2 | Substrate toon material spike | 等 R0 材质函数/后处理稳定后再验证 layered toon material |
| P3 | Groom/cloth NPR preset | 需要角色资产规范后再做 |
| P4 | Engine custom shading model | 性能上限路径，但维护成本最高 |

## 最小闭环

一个可交付的本地 toon shot 应满足：

1. 读取 `OperationPlan`。
2. 创建或更新 `LevelSequence`。
3. 给角色套 toon material instance。
4. 启用 outline/postprocess preset。
5. 按镜头事件 attach Niagara FX。
6. 运行 MRQ preview。
7. 输出 manifest：资产路径、参数、来源、render 输出、rollback 信息。
