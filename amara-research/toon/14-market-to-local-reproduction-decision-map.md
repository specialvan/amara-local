# 市面成熟 UE 动漫产线到本地复现决策图

日期：2026-06-06

本文是 `toon/` 包的下一轮增量，不重复列举所有厂商，而是回答一个更工程化的问题：市面上成熟 UE 动漫/风格化动画产线里的哪些做法，能被一人团队拆成可复现的本地 UE 工程能力，哪些只能作为私有样本、采购 benchmark 或 Phase 2 spike。

## 新增结论

1. **A-COM Animation Sample 是目前最值得私有导入研究的“完整 UE 动画短片样本”。** Epic/Agora 公开材料明确说它覆盖 rigging、keyframe animation、lighting、visual effects、rendering，并以 Sequencer 作为 master edit；它还把 Niagara 粒子和 Image Plate 投射的 2D FX 组合成混合层。对 `amara_local` 的价值不是复制角色资产，而是拆它的 Master Level、Master Edit、shot 组织、2D/3D FX 分层和 render preset。
2. **Praxinos Odyssey 把“2D 动画/分镜/涂绘”变成 UE 内部工具链候选。** 它不是 Niagara 替代品，但适合补动漫镜头里的手绘速度线、2D 爆闪、分镜 animatic、贴图涂绘和 shot draw-over。由于它是 Fab 插件，当前应定为 R1/R2 私有导入，不应把插件内容或 Odyssey asset 当 project-owned。
3. **MRG callback 比传统 MRQ CLI 更适合做 render manifest。** Movie Render Graph 的 Execute Script Node 支持 job/shot 前后回调；这正好能把 `OperationPlan`、styleboard、primitive id、cache path、EXR metadata、输出 hash 和 rollback entry 写成受控 manifest。它是 R0 工程能力，优先级高于继续采购 VFX 包。
4. **Niagara 正向渲染闭环的最低依赖已经很明确。** 官方 Niagara rendering 文档要求启用 `Niagara MRQ Support` 和 `Niagara SIM Caching`；本地项目已经启用 `NiagaraMRQ`，但还需要项目内可见 NiagaraSystem、Sequencer Life Cycle track、Sim Cache frame evidence、MRQ/MRG manifest 四个 gate。
5. **下一步复现顺序应从“视觉资产”调整为“镜头工厂证据”。** 先搭 `LV_ToonEpisodeSandbox` + Master Edit + MRG callback manifest，再把 2D FX、Niagara FX、Sim Cache、Flipbook Baker 插进去；否则即使导入商业特效包，也只是在堆素材。

## 成熟产线模式拆解

| 市面模式 | 代表证据 | 可本地复现部分 | 不应复制/不应声称 |
| --- | --- | --- | --- |
| 完整 UE 动画短片工程 | A-COM Animation Sample | Master Level、Master Edit、shot sequence、camera cut、lighting/render preset、FX layer layout | 不把样本角色、动画、材质当 project-owned |
| 分镜/animatic 到 UE 镜头 | A-COM Animatic Sample、Odyssey | storyboard image sequence、2D plane、draw-over、shot timing、review manifest | 不把 Odyssey 插件内容纳入公开资产 |
| 2D + Niagara 混合 FX | A-COM、Odyssey、Niagara docs | Image Plate 2D FX layer + Niagara particle layer + stencil/holdout policy | 不把 2D FX 当成 Niagara graph 问题硬解 |
| 可审计渲染产线 | MRQ/MRG docs | MRG callback、per-shot manifest、EXR metadata、render pass policy、hash output | 不声称已有 MRQ 成片，除非本地输出文件和 hash 存在 |
| 重 FX 可重复回放 | Niagara Sim Cache docs | deterministic emitter、cache asset、frame range、seed policy、temporal-sample safe playback | 不声称 commandlet/NullRHI 已能生成可用 cache；S9 只证明 editor/D3D12 1 帧 |
| 大量简单小 FX | Lightweight Emitters docs | sparks、embers、dust、background speed lines、aura speckles | 不替代 hero slash/aura/impact 的状态型 Niagara |

## 本地复现优先级调整

| 优先级 | 能力 | 原因 | 最小证据 |
| --- | --- | --- | --- |
| P0 | `mrg_render_manifest_callback` | 把 MRQ/MRG 输出变成可审计证据，而不是只看文件夹里有没有图 | callback 写出 job/shot JSON，包含 sequence、frame range、primitive ids、输出路径 |
| P0 | `episode_master_edit_sandbox` | A-COM 和成熟 UE 案例都说明 master edit 比单 shot demo 更接近产线 | `/Game/Amara/Toon/Sequencer/LS_EpisodePreview` 可驱动 3 个 shot 并被 render queue 消费 |
| P0 | `niagara_lifecycle_track_apply` | Niagara render 文档要求在 Sequencer 中用 Life Cycle track 控制激活窗口 | 每个 FX system 有 start/end、prewarm、active policy 的结构化报告 |
| P1 | `image_plate_2d_fx_layer` | 动漫 FX 很多是 2D 爆闪、速度线、集中线，不必全用 Niagara | 2D FX plane 或 Image Plate 能随 camera/shot 层级管理，并进入 MRQ debug pass |
| P1 | `odyssey_private_benchmark` | Odyssey 可提升分镜和 2D FX workflow，但先私有评估 | source/license/版本/插件路径记录，输出只保留参数和截图 hash |
| P1 | `epic_acom_private_dissection` | A-COM 是完整样本，适合拆 shot 组织和 FX layer | 私有导入后写出 asset map，不提交第三方 `.uasset` |
| P2 | `hybrid_2d_niagara_fx_stack` | 把 hand-drawn 2D FX 和 Niagara 粒子统一到 primitive schema | 同一 impact primitive 同时有 2D flash layer、Niagara burst、camera shake policy |

## 对现有 R0 primitives 的修正

| Primitive | 旧理解 | 新修正 |
| --- | --- | --- |
| `fx_manga_focus_burst_v1` | Niagara camera-space lines | 改成 Niagara 或 Image Plate 二选一；优先验证 2D plane/flipbook 路线 |
| `fx_sword_slash_arc_v1` | 纯 Niagara ribbon/mesh | 允许 2D smear layer + Niagara spark layer + optional Sim Cache |
| `ndc_toon_impact_v1` | Data Channel listener | 增加 `fx_layer_stack`：2D flash、shock ring、particle debris、screen shake |
| `fx_aura_loop_v1` | Niagara aura loop | hero aura 用 Niagara；背景气场 speckles 可用 Lightweight Emitters |
| `fx_magic_circle_ground_v1` | Niagara ring stack | 允许 Odyssey/texture-painted rune sheet 作为源，UE 中只消费 project-owned texture/mesh/material |

## 一人复利路线

1. 先做一个 `LV_ToonEpisodeSandbox`，固定世界尺度、灯光、3 个 camera slots、3 个 action beats。
2. 给现有 `LS_EpisodePreview` 增加 render queue/MRG manifest 设计：每个 shot 记录输入 plan、styleboard、FX layer、cache/bake path、输出 hash。
3. 把 `fx_manga_focus_burst_v1` 改造成最小 2D FX layer gate：先用 project-owned flipbook/texture plane，不依赖 Odyssey 插件。
4. 解决 S11 toolchain 后，用 `AmaraToonNiagaraAuthoring` 把 project-owned emitter 加入 system，再做最小可见 slash/impact/aura。
5. 私有导入 A-COM Animation Sample，只抽 Master Edit、FX layer 命名、render preset、shot 文件组织，不复制资产进 repo。
6. 私有导入 Odyssey，只验证 storyboard/2D FX/draw-over 是否能补动漫镜头；通过后把它定为 benchmark 工具，不定为核心运行依赖。
7. 等 MRQ/MRG manifest 和 3-shot preview 稳定后，再考虑 Niagara Examples Pack、商业 stylized VFX pack 或 Houdini/VDB。

## 新增验收门槛

| Gate | 通过条件 |
| --- | --- |
| S12 `mrg_manifest_probe` | 不要求最终图像质量；要求 MRG/MRQ callback 能写出 job/shot manifest，包含 frame range、sequence、map、styleboard id、primitive ids、输出路径 |
| S13 `image_plate_2d_fx_probe` | 创建/加载一个 project-owned 2D FX plane 或 Image Plate 层，并能随 shot/camera 输出 debug manifest |
| S14 `acom_private_dissection_report` | 只在私有路径导入 A-COM，输出资产拓扑摘要和可复用 pattern；不提交 `.uasset` |
| S15 `project_owned_visible_niagara` | S11 toolchain 修复后，project-owned system 内有 emitter handle，且 editor/D3D12 下能看到至少 1 个可见 FX layer |

## 决策边界

- A-COM 是 R1 官方/合作样本，不是本项目原创资产来源。
- Odyssey 是插件工具链，不是 `amara_local` 的必需运行依赖；没有私有评估前，不写入 Phase T0 DoD。
- MRG callback 和 render manifest 是 R0，应优先于采购 VFX 包。
- Image Plate/2D FX layer 不降低“工程含金量”；它更贴近动漫镜头里常见的手绘/平面特效复用方式。
- S11 未解除前，不继续把 project-owned Niagara graph 当作已经可自动生成的事实。
