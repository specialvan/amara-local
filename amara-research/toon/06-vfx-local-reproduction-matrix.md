# VFX 本地工程落地复现矩阵

本文件把“哪些 VFX 方案可以完成本地工程落地复现”拆成工程级选型。判断标准不是效果是否酷，而是能否在一人 UE5 工程里形成可重复资产：有参数、有预览、有 MRQ 验收、有 license/source，有 `OperationPlan` 映射。

## 分级标准

| 等级 | 定义 | 使用策略 |
| --- | --- | --- |
| R0 安全自建 | UE 内建能力或项目自制资产，license 边界清晰 | 直接进入 `amara_local` DoD |
| R1 官方样例改造 | Epic/Fab 官方样例，可用于学习、适配或项目内使用 | 做内部 template，不把样例素材当原创资产发布 |
| R2 商业私有 | Fab/Marketplace 商业 asset | 采购后只放私有库，抽象参数和验收方法可进仓库 |
| R3 Technique-only | 公开教程/无 license GitHub/视频拆解 | 学思路，不复制源码、材质图、贴图或 Niagara graph |
| R4 暂缓 | 引擎 fork、复杂 Houdini 解算、电影级毛发布料平台 | 单独 spike，不进入当前闭环 |

## 可落地方案矩阵

| 方案 | 等级 | 直接来源/证据 | 本地复现路径 | 最小验收 |
| --- | --- | --- | --- | --- |
| Niagara Examples Pack 官方样例库 | R1 | Epic 2026-01-28 发布 UE5.7 Niagara Examples Pack，50+ systems，含 explosions、impacts、trails、sparks、fire/smoke、buff/debuff、Animation Notify footsteps、Data Channels、Effect Types、scalability | 下载到私有 UE 工程；拆 6 类 primitive：impact、trail、smoke、lightning、buff、dissolve；重写材质风格和命名空间 | `LV_NiagaraExamplesFork` 批量渲染 6 张 preview；manifest 记录原始 asset path 与派生 asset path |
| Niagara Data Channels 命中/脚步聚合 | R0/R1 | Epic 文档说明 Data Channels 用 payload 让 Niagara Systems 与 game code/Blueprint 通信；官方 Examples Pack impact/footstep 使用 NDC 减少大量 system spawn | 建 `NDC_ToonImpact`、`NDC_ToonFootstep`；Sequencer 或 Blueprint 写入 hit point、normal、surface、style id | 20 次命中只生成 1 个 listener system；MRQ 输出无漏触发 |
| Niagara Sim Cache | R0 | Epic 文档说明 Sequencer 可缓存 Niagara Simulation Cache，并处理 Determinism、Random Seed Offset、MRQ temporal samples 插值/外推 | 对 hero slash、impact、aura、smoke preview 先生成 cache；manifest 记录 cache asset、seed、frame range、source system | 同一 OperationPlan 重跑两次，cached FX 帧数与输出 hash 稳定 |
| Niagara Lightweight Emitters | R0/R1 | UE5.7 文档/发布说明把 stateless lightweight emitters 作为低开销 Niagara 路线 | 用于 embers、sparks、dust motes、背景速度线等简单高数量 FX；hero FX 仍用普通 Niagara | 100 个简单 emitter 在 preview map 中可批量存在，且脚本能导出数量/参数报告 |
| Niagara Flipbook Baker | R0/R1 | Epic 文档说明可把 Niagara/Fluids sim bake 成 flipbook texture 后用 Sprite/SubUV 播放 | 把非 hero 烟尘、云雾、火焰从 live sim 降级成 flipbook primitive；保留 bake recipe | 同一 smoke primitive 有 live-sim 与 flipbook 两档，manifest 记录 bake 参数和 texture path |
| 剑气/刀光 slash 系统 | R0/R2 | Fab `Stylized Sword Slash` 有 UE5 + Niagara Systems、mesh、texture、material；`Niagara Stylized VFX Pack` 含 sword slashes/trails/hit effects | Phase 1 先自建 ribbon/mesh arc；商业包只用作美术 benchmark；参数统一为 width、arc_angle、duration、color、hit_spawn | 同一 slash primitive 可绑定左右手武器 socket，各渲染 1 个 48 帧 shot |
| 冲刺拖尾/残影 | R0 | UE Niagara skeletal/static mesh emission、ribbon、sprite renderer；Examples Pack 有 trails/buffs 可参考 | 自建 `NS_DashAfterimage`：采样角色 root/socket，生成 ribbon 和 3-5 帧 afterimage card；可选 post blur | 角色从 A 到 B 冲刺，拖尾随速度变化，停止后 12 帧内消散 |
| 命中冲击 flash + shockwave | R0/R1 | Examples Pack impacts/explosions；NDC impacts 教程；国漫动作镜头高频需求 | 自建 `NS_ToonImpact`：burst sprites、ring mesh、decal crack、screen flash 参数；可接 camera shake | 3 种 hit class：light/heavy/ultimate；每种输出同构 preview |
| 爆气/aura loop | R0/R2 | Fab `Aura Stylized VFX` 是商业 benchmark；Niagara GPU sprites、mesh distance fields、curl noise 可自建 | `NS_AuraLoop` + `NS_AuraBurst`，支持 root attach、height mask、palette、intensity curve | 角色静止 3 秒 aura 不闪烁；burst 可在 24 帧内完成主峰 |
| 法阵/符文环 | R0 | UE mesh/sprite material、decal、UV panner；商业 magic packs 可 benchmark | 自建符文 flipbook/环形 mesh；Niagara 控制 ring stack、rotation、emissive、dissolve | 地面和空中两种 bind mode；可通过 style id 换色 |
| 烟尘/云雾 flipbook | R0/R1/R2 | UE Niagara Fluids、Examples Pack fire/smoke/mist cards；Houdini/VDB 可中后期接入 | Phase 1 用 flipbook sprite；Phase 2 接 Niagara Fluids low/final 档；Phase 3 接 Houdini/VDB/SVT | 落地烟尘 30 帧内渲染；low/final quality 输出尺寸一致 |
| VDB / Sparse Volume Texture 体积烟 | R4 -> R2 | UE SVT/Heterogeneous Volume 文档、SideFX Project GROT Houdini->UE workflow | 先不进 DoD；建 spike：Houdini/EmberGen export -> VDB/SVT -> UE volume material -> MRQ | 单个 looping smoke volume 可在 preview level 播放并输出 EXR/PNG，并记录 voxel/hash/material 参数 |
| 漫画集中线/速度线 | R0 | Niagara ribbon/sprite + camera-space planes；postprocess streak 可自建 | 自建 `NS_MangaFocusBurst` 与 `NS_SpeedLinesCamera`，绑定 camera/focus point | 支持白底/彩色/暗化 3 套 style；不会遮挡角色脸部中心 |
| 水墨粒子大招 | R0/R3 | 《沧元图》公开评价/访谈线索强调水墨国风与视效表演；技术上用贴图、flipbook、mesh particles、Niagara noise 可复现 | 不复制项目视觉；自建 ink flipbook、erosion material、radial burst、ribbon smear | 一个 72 帧 ultimate shot：墨迹扩散、刀光、冲击环、余烬 |

## 最小 UE 工程资产清单

```text
/Game/Amara/Toon/FX/
  Data/
    DA_FXPrimitive_sword_slash_arc
    DA_FXPrimitive_impact_flash
    DA_FXPrimitive_aura_loop
    DA_FXPrimitive_magic_circle
    DA_FXPrimitive_manga_focus_burst
  Niagara/
    NS_SwordSlashArc
    NS_ImpactFlash
    NS_AuraLoop
    NS_AuraBurst
    NS_MagicCircleGround
    NS_MangaFocusBurst
    NDC_ToonImpact
  Materials/
    M_FX_ToonAdditive
    M_FX_ErosionFlipbook
    M_FX_RingShockwave
  Textures/
    T_Flipbook_Smoke_001
    T_Flipbook_Ink_001
    T_RuneRing_001
  Preview/
    LV_FXPrimitivePreview
    LS_FXPrimitiveTurntable
```

## `OperationPlan` 到 VFX 的最小字段

```json
{
  "op": "niagara_fx_attach",
  "primitive_id": "fx_sword_slash_arc_v1",
  "target": {
    "actor": "HeroA",
    "socket": "weapon_tip_r",
    "bind_mode": "socket"
  },
  "timeline": {
    "sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_010",
    "start_frame": 84,
    "duration_frames": 18,
    "prewarm_frames": 0
  },
  "params": {
    "palette": "cyan_gold",
    "arc_angle": 130,
    "width": 36,
    "emissive": 8,
    "spawn_hit": true
  },
  "render_policy": {
    "quality": "preview",
    "mrq_preset": "/Game/Amara/Toon/Render/MRQ_ToonPreview"
  }
}
```

## 一人复现优先队列

1. **官方 Niagara Examples Pack fork**：最快补齐可运行样例和最佳实践。
2. **自建 5 个 R0 primitives**：`impact_flash`、`sword_slash_arc`、`aura_loop`、`magic_circle_ground`、`manga_focus_burst`。
3. **Sim Cache + Flipbook Baker**：先把重 FX 和烟火云雾做成可重复、可降级的资产。
4. **Data Channels 聚合命中**：解决动作镜头里大量命中/脚步/碎片的性能和可审计问题。
5. **Lightweight Emitters**：补 embers、sparks、dust motes、背景速度线等低成本大量小 FX。
6. **商业包 benchmark**：只采购 1 个 toon shader 和 1 个 stylized Niagara pack，抽参数，不复制到公开仓库。
7. **Houdini/VDB spike**：只在前六步稳定后做，用于烟尘、云雾、能量流。

本地 S10 已把自建 Niagara 的工程边界收窄：Python 能创建 project-owned `NiagaraEmitter`/`NiagaraSystem` asset shell，但不能直接验证 emitter handle 已加入 system。所以上述 R0 自建路径的第一步应补 `niagara_project_system_author` wrapper，再进入可见 FX graph、cache/bake 和 MRQ gate。

## 暂缓项

- 引擎 fork custom shading model。
- 自动生成电影级毛发/布料 sim。
- 直接复刻某部国漫的特效视觉。
- 无 license repo 的代码级导入。
- 没有 preview map 和 MRQ 验收的“素材堆积”。
