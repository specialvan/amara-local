# 成熟 UE 动漫 VFX 方案本地落地优先级

日期：2026-06-06

本文继续深挖“市面成熟 UE 动漫/风格化动画生产线里，哪些 VFX 方案可以转成本地工程复现”。它不重复厂商清单，而是把公开产线模式、官方 UE 能力、私有样本/采购边界和本机 S0-S19 证据合并成一个落地优先级。

## 结论先行

1. **下一步不是继续找更多特效包，而是先完成可审计镜头工厂。** S12 已证明本地 UE 5.8 暴露 `MoviePipelineQueue` 与 Movie Graph callback 相关 Python surface，且现有 `LS_EpisodePreview`/3-shot plan 能绑定 render manifest 合同；S13 已证明 project-owned 2D proxy layer 可以绑定到 `LS_Shot_010_Dash`；S16 已证明 MRQ job/request/callback 可达但 `-ExecutePythonScript` + `MoviePipelinePIEExecutor` 会 no-output；S17 已通过 command-line `MoviePipelinePythonHostExecutor` 产出非黑 PNG/hash；S19 已把同一路径复用到 focus burst + sword slash 两张 debug 2D card。因此 P0 已从“让 MRQ 出文件”推进为“render budget、beauty/debug 分层、project-owned texture/flipbook 与 Data Channel，同时保留最终质量边界”。
2. **成熟样本给出的强信号是 hybrid layer stack。** A-COM 把 Sequencer master edit、Niagara particle simulation、Image Plate/2D FX 和 render 组织放在同一个样本工程里；这比“纯 Niagara 复刻所有手绘 FX”更接近动漫镜头现实。
3. **project-owned visible Niagara 仍是最大工程缺口。** S9 只证明 template-derived Niagara 在 editor/D3D12 下可获得 1 帧 immediate Sim Cache；S10/S11 说明 project-owned Niagara authoring 已到 asset shell 与 C++ wrapper source，但 wrapper 被本机 MSVC toolchain 阻塞。未解除 S11 前，不应声称本地已有可见 project-owned toon FX。
4. **一人复利的最高 ROI 是四件事：MRG manifest、2D FX layer、Sim Cache/Flipbook、Data Channels。** 它们分别解决验收证据、动漫手绘层、重 FX 可重复性、高频事件聚合，且都能用 schema/manifest 管住 license 与 rollback。
5. **A-COM、Niagara Examples、Game Animation Sample 都应先私有导入/拆解，不进入公开资产。** 它们能提供工程拓扑、命名、timing 和系统组织参考；project-owned 产物应该是参数 schema、preview map、manifest、重写后的 primitive，而不是第三方 `.uasset` 本体。

## 市面模式到本地 gate 的压缩映射

| 市面成熟模式 | 代表证据 | 本地可复现 gate | 当前证据 | 下一步 |
| --- | --- | --- | --- | --- |
| 完整样本工程的 master edit | A-COM Animation Sample | `episode_master_edit_sandbox`、`mrg_render_manifest_callback` | S2 已创建 `LS_EpisodePreview` 与 3 个 shot；S12 已证明 MRG/MRQ manifest surface；S16 已记录 PIE executor no-output；S17/S19 已通过 command-line executor 输出非黑 PNG/hash | 扩展到 render budget、debug/beauty 分层和 MRG callback asset |
| 2D + Niagara 混合 FX | A-COM、Odyssey、Niagara Examples | `image_plate_2d_fx_layer`、`hybrid_2d_niagara_fx_stack` | S13 已创建 project-owned debug material + UE basic plane proxy，并绑定 `fx_manga_focus_burst_v1` 到 `shot_010` 的 `18-42` 帧；S19 已把 `fx_manga_focus_burst_v1` 与 `fx_sword_slash_arc_v1` 两张 card 一起输出非黑 MRQ PNG/hash | 替换为 project-owned texture/flipbook、beauty/debug split，再接 Data Channel impact |
| 重 FX 可重复回放 | Niagara Sim Cache 文档、本机 S9 | `niagara_sim_cache_build` | S9 editor/D3D12 对 template-derived asset 得到 `max_cache_frame_count=1` | project-owned visible Niagara 之后做 multi-frame deterministic cache |
| 非 hero 烟火降本 | Flipbook Baker、Niagara Fluids | `niagara_flipbook_bake` | 本机 API/capture 请求已到 Baker static mesh capture gate，但还未证明可用 texture/mesh 内容 | 先对 authored simple emitter 做 bake，记录 tile/fps/source hash |
| 大量小特效 | Lightweight Emitters | `lightweight_emitter_apply` | 本机已能创建 stateless/lightweight asset shell | 写入简单 sparks/embers/speed-line renderer，验证 100-count preview 成本 |
| 高频命中/脚步事件 | Niagara Examples Pack + Data Channels | `niagara_data_channel_bridge` | S18 已创建/加载 `NDC_ToonImpact` listener asset，生成 20 个 `ndc_toon_impact_v1` payload，并写出 `LS_Shot_020_Impact` binding manifest；runtime write/receipt 未实测 | 驱动 runtime payload writes，记录 listener receipt counter，再复用 S17/S19 MRQ hash gate |
| 动作 timing 输入 | Game Animation Sample 或 clean-room action clip | `anim_event_fx_bridge` | 当前 plan 用手写 frame timing，没有动作/notify 来源 | 私有导入或自建 1 段挥砍动作，输出 socket/notify-to-FX manifest |
| 高质量体积烟云 | SVT/VDB、Houdini Project GROT | `volume_fx_import` | 本机 API surface 可见，但没有资产/渲染成本证据 | 仅在 MRQ manifest 与 cache gate 稳定后做 Phase 2 spike |

## 落地优先级评分

评分只服务 `amara_local` 下一步工程，不评价美术上限。

| Rank | 方案 | 证据强度 | 一人可落地 | License 风险 | 本机未知数 | 决策 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | MRG/MRQ render manifest callback | A | 高 | 低 | 中：S12 已证明 surface，S16 已证明 request/callback no-output，S17 已证明 command-line nonblack PNG/hash | `implement_now_extend_manifest` |
| 2 | Image Plate / 2D FX layer | A/B | 高 | 低到中 | 低：S13 已证明 debug proxy layer + sequence binding | `implement_now_next_render` |
| 3 | Niagara Data Channel impact listener | A | 高 | 低 | 中：S18 listener asset/report 已有，runtime write/receipt 未实测 | `implement_now_extend_runtime_receipt` |
| 4 | Sim Cache for authored Niagara | A | 中 | 低 | 中高：project-owned visible system 未完成 | `blocked_by_S11_then_implement` |
| 5 | Flipbook Baker for smoke/fire/mist | A | 中 | 低 | 中：Baker 请求可达，输出内容未验 | `implement_after_visible_fx` |
| 6 | Lightweight Emitters | A | 中 | 低 | 中：asset shell 已有，renderer 未写入 | `implement_after_S13` |
| 7 | A-COM private dissection | A | 中 | 中 | 低：是私有导入/拆解任务 | `adopt_private` |
| 8 | Niagara Examples Pack private baseline | A | 中 | 中 | 低：官方样例，但内容需隔离 | `adopt_private` |
| 9 | Game Animation Sample timing base | A | 中 | 中 | 中：需要动作资产隔离 | `adopt_private_or_clean_room` |
| 10 | SVT/VDB/Houdini volume FX | A/B | 低到中 | 中高 | 高：成本/材质/MRQ 未验 | `phase2_spike` |
| 11 | Substrate toon material | A | 中 | 低 | 中：不影响 VFX 闭环 | `phase2_spike` |
| 12 | Commercial stylized VFX packs | B | 高 | 中高 | 中：质量/参数可抽象性未知 | `benchmark_only` |

## 推荐的 S13-S17 切片

### S13 `image_plate_2d_fx_probe`

目标：证明动漫常见的平面爆闪、集中线、刀光 smear 可以作为 project-owned 2D layer 进入同一 shot manifest。

当前状态：已通过。`ue_image_plate_2d_fx.latest.json` 记录 `project_owned_2d_layer_sequence_bound`，但 `frames_rendered=0`，因此不能升级为 MRQ 成片或最终合成质量证据。

最小验收：

- 在 `/Game/Amara/Toon/Preview/` 创建或加载一个 2D FX preview level。
- 使用 project-owned texture/material/plane 或 Image Plate 代理，不依赖 Odyssey。
- 将 `fx_manga_focus_burst_v1` 或 `fx_sword_slash_arc_v1` 的一个 layer 绑定到 `shot_010` 或 `shot_020`。
- 输出 `ue_image_plate_2d_fx.latest.json`：sequence、frame range、camera binding、layer asset path、source/license、debug output policy。

### S14 `acom_private_dissection_report`

目标：把 A-COM 当作私有工程拓扑样本，不复制资产。

最小验收：

- 私有路径导入 A-COM，不把 `.uasset` 提交到公开 repo。
- 输出拓扑摘要：Master Level、Master Edit、shot sequence、FX layer 命名、Niagara/Image Plate 分层、render preset。
- 把可复用 pattern 映射为 project-owned naming convention，而不是引用 A-COM asset path。

### S15 `project_owned_visible_niagara`

目标：解除 S11 后，让 project-owned NiagaraSystem 真正包含 emitter handle，并能在 editor/D3D12 下可见/可 cache。

最小验收：

- 安装或切换 UE 5.8 支持的 C++ toolchain。
- 编译并启用 `AmaraToonNiagaraAuthoring`。
- 运行 S11 wrapper probe，证据从 `wrapper_build_blocked` 升级到 `project_owned_system_with_emitter`。
- 创建最小可见 CPU emitter：sprite/ribbon/mesh 任一可见 renderer，绑定 `fx_sword_slash_arc_v1` 参数。

### S16 `mrq_preview_render_hash`

目标：把当前研究包从“manifest surface”推进到“有可复验输出帧”。

当前状态：已跑到 blocker。`ue_mrq_preview_render_hash.latest.json` 记录 `mrq_render_requested_no_completion`：render level、proxy actor、camera cut、MRQ job、PNG output setting 与 `MoviePipelinePIEExecutor` request 都已创建/请求，executor callback 也写回 report；但输出目录只有 manifest JSON，没有 PNG/hash。UE log 仍显示 MRQ 在 `[0,1000)` camera range 上初始化后遇到 `PIE Ended while Movie Pipeline was still active`，并 flush 0 image tasks。

### S17 `mrq_commandline_preview_hash`

目标：把 S16 的 no-output blocker 分离成 executor 生命周期问题与画面可见性问题。

当前状态：已通过 command-line output/hash + nonblack visibility gate。`ue_mrq_commandline_preview_hash.latest.json` 记录 `mrq_commandline_preview_render_hashes`，输出 1 张 `640x360` PNG，SHA-256 为 `10c5db30edf82601ef68176995728eed0a70d6091c2aa850b696155e9343e7c1`。Decoded pixel analysis 显示 `non_black_pixels=11040`、`unique_color_count=35`、`visual_evidence_level=nonblack_render_frame`。Runtime diagnostics 记录 map 中存在 S16 proxy/camera，且 camera rotation 已修正为 `pitch=-90`。所以 S17 证明 MRQ command-line 闭环和 S13 debug 2D FX 可见输出，不证明最终 toon 合成质量或 project-owned Niagara 可见。

后续验收：

- 增加 render budget、elapsed time、beauty/debug-layer split 和 frame-range manifest。
- 用 project-owned texture/flipbook 替代当前 debug material。
- 复用该 gate 到 `fx_sword_slash_arc_v1` 和 Data Channel impact listener 后再扩张 hero Niagara。

最小验收：

- 使用 `LS_EpisodePreview` 或单 shot LevelSequence。
- MRQ/MRG 输出至少 beauty PNG 与 manifest JSON。
- manifest 记录 `trace_id`、styleboard、shot ids、primitive ids、output path、hash、render authority。
- 若没有可见 project-owned Niagara，render 必须标记为 `ue_preview_without_visible_project_owned_fx`，避免误写。

### S19 `two_card_fx_library_probe`

目标：证明 S17 的 command-line MRQ/hash gate 可以复用到两个 project-owned 2D card primitive，而不是只服务单张 debug layer。

当前状态：已通过 two-card nonblack visibility gate。`ue_two_card_fx_library.latest.json` 记录 `two_card_nonblack_render_frame`，输出 1 张 `640x360` PNG，SHA-256 为 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`。Decoded pixel analysis 显示 `non_black_pixels=78575`、`unique_color_count=607`、`cyan_focus=57104`、`magenta_slash=21471`。Setup 记录两张 project-owned debug material/card、`LS_S19_TwoCardFXLibraryProbe` camera cut 和 `op_slash_arc` primitive fallback。调试中已确认空 transform track 会覆盖 card transform，因此 S19 sequence 采用重建 asset + possessable binding + camera cut。

后续验收：

- 用 project-owned texture/flipbook 替换纯 debug emissive material。
- 输出 beauty/debug-layer split，并在 manifest 记录 render time、frame count、hash、visible color/alpha regions。
- 把同样的 gate 迁移到 Data Channel impact listener 或 authored visible Niagara 后再声称 VFX 系统可见。

## 对 `amara_local` 的实现顺序建议

| Sprint | Capability | 为什么现在做 | 退出条件 |
| --- | --- | --- | --- |
| T0 | `mrg_render_manifest_callback` | 已有 S12 surface 证据；S16 给出 PIE executor no-output blocker；S17/S19 已给出 command-line nonblack PNG/hash | 记录 render budget、frame range、hash、visibility diagnostics，并推进 MRG callback asset |
| T0 | `image_plate_2d_fx_layer` | 动漫 VFX 很多是 2D/平面层，绕开 S11 可先形成可见画面 | S13/S19 已通过；下一步是 project-owned texture/flipbook、beauty/debug split 和 render budget manifest |
| T0 | `texture_source_2d_fx` | S20 已生成 project-owned procedural PNG source/hash，focus burst SHA-256 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`、sword slash SHA-256 `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b` | 下一步导入 UE Texture2D，绑定 material instance，并复跑 S19 MRQ card gate |
| T1 | `asset_license_gate` 扩展到 render/live apply | A-COM/Fab/Epic 样例都需要私有/来源隔离 | 未登记 source 的外部 asset 不能 live apply |
| T1 | `niagara_data_channel_bridge` | 高频 impact 事件是动作国漫核心复利点 | `ndc_toon_impact_v1` 已有 listener asset/report；下一步必须有 runtime write/receipt counter |
| T1 | `project_owned_visible_niagara` | S11 阻塞解除后才能称 project-owned FX | S15 证明 emitter handle + visible renderer |
| T2 | `niagara_sim_cache_build` / `niagara_flipbook_bake` | 只有 visible/authored system 后，cache/bake 才有有效输入 | multi-frame cache 或 flipbook texture 有 hash |
| T2 | `acom_private_dissection_report` | 用成熟样本校准 shot/FX/render 组织 | 私有 topology report，不提交样本资产 |

## 不能升级的 claim

- 不能把 S12 写成“已经渲染成功”；它只证明 MRG/MRQ surface 和 manifest 合同。
- 不能把 S16 写成“已经渲染成功”；它只证明 MRQ job/config/request/callback 已到达 no-output blocker。
- 不能把 S17 写成“最终 toon FX 成片成功”；它只证明 command-line MRQ 非黑 debug-layer 输出和 hash，不证明最终美术质量或 project-owned Niagara 可见。
- 不能把 S19 写成“two-card 最终 FX library 成片成功”；它只证明两张 project-owned debug 2D card 可通过 command-line MRQ 同帧输出和 hash，不证明 texture/flipbook、最终合成质量或 Niagara 可见。
- 不能把 S9 写成“本地 project-owned Niagara 可见 FX”；它只证明 template-derived immediate Sim Cache 1 帧。
- 不能把 A-COM、Niagara Examples、Game Animation Sample 写成 project-owned 资产来源；它们只能私有导入、拆解、benchmark 或重新实现。
- 不能把 commercial Fab pack 评分写成采购许可；每个订单页/EULA 仍需单独登记。
- 不能把 VDB/SVT 放进 Phase T0 DoD；它应等 MRQ manifest、可见 FX、cache/bake 基线稳定后进入 Phase 2。

## 当前最短路径

1. **S13 已完成第一层证据**：`fx_manga_focus_burst_v1` 已有 project-owned 2D proxy material、preview actor、sequence binding。
2. **S17/S19 visibility gates 已通过，S18 NDC listener gate 与 S20 texture-source gate 已落地**：S17 已证明单张 debug-layer command-line MRQ 输出/hash，S19 已证明两张 debug 2D card 同帧输出/hash；S18 已证明 NDC listener asset + 20 payload binding manifest；S20 已生成两张 project-owned procedural PNG source/hash。下一步要把该 gate 复用到 UE Texture2D import、flipbook、beauty/debug split、Data Channel runtime write/receipt 和 render budget manifest。
3. **解决 S11 toolchain**：只有 wrapper 跑通后，才继续 project-owned Niagara graph authoring。
4. **再做 Sim Cache/Flipbook**：输入必须是可见 authored FX，否则 cache/bake 只会继续停在 asset shell 或空 capture。
5. **最后导入私有样本**：A-COM、Niagara Examples、Game Animation Sample 用于校准结构和 timing，不阻塞 R0 可审计闭环。
