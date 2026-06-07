# 成熟 UE 动漫 VFX 方案本地落地优先级

日期：2026-06-06

本文继续深挖“市面成熟 UE 动漫/风格化动画生产线里，哪些 VFX 方案可以转成本地工程复现”。它不重复厂商清单，而是把公开产线模式、官方 UE 能力、私有样本/采购边界和本机 S0-S32 证据合并成一个落地优先级。

## 结论先行

1. **下一步不是继续找更多特效包，而是先完成可审计镜头工厂。** S12 已证明本地 UE 5.8 暴露 `MoviePipelineQueue` 与 Movie Graph callback 相关 Python surface，且现有 `LS_EpisodePreview`/3-shot plan 能绑定 render manifest 合同；S13 已证明 project-owned 2D proxy layer 可以绑定到 `LS_Shot_010_Dash`；S16 已证明 MRQ job/request/callback 可达但 `-ExecutePythonScript` + `MoviePipelinePIEExecutor` 会 no-output；S17 已通过 command-line `MoviePipelinePythonHostExecutor` 产出非黑 PNG/hash；S19 已把同一路径复用到 focus burst + sword slash 两张 debug 2D card；S23 已把 S22 texture-backed material instances 应用到两张 card 并输出非黑 PNG/hash；S24 已把 S23/S19 output hashes 登记成 beauty/debug proxy split manifest；S25 已把 S20/S23/S24 evidence 登记成 planned flipbook tile policy manifest；S26 已按 S25 policy 生成 project-owned atlas source PNG/hash，focus atlas SHA-256 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe`；S27 已在 UE 内导入/加载两张 atlas Texture2D 并绑定 flipbook material instance 参数；S28 已把两套 atlas material instance 放入静态 2D cards 并输出非黑 MRQ PNG/hash；S29 已创建/加载两套 frame-index atlas material graph/instance 并绑定 `FrameIndex` 与 atlas 参数；S30 已输出两个离散 `FrameIndex` 状态 MRQ PNG/hash，首个 SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`，第二个 SHA-256 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`；S31 已在单个 command-line MRQ job 中输出 runtime time-driven atlas playback frames，SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，并记录 `frame_index_values=[0,1]`；S32 已在 Sequencer material parameter tracks 中 key `FrameIndex` 0/1，并由单个 command-line MRQ job 输出两张非黑 PNG/hash；S33 已把 S31/S32 playback evidence 汇总成 `new_frames_rendered=0` 的 render-budget manifest。因此 P0 已从“让 MRQ 出文件”推进为“true beauty/debug render-layer 或 AOV 输出、Data Channel runtime receipt，同时保留最终质量边界”。
2. **成熟样本给出的强信号是 hybrid layer stack。** A-COM 把 Sequencer master edit、Niagara particle simulation、Image Plate/2D FX 和 render 组织放在同一个样本工程里；这比“纯 Niagara 复刻所有手绘 FX”更接近动漫镜头现实。
3. **project-owned visible Niagara 仍是最大工程缺口。** S9 只证明 template-derived Niagara 在 editor/D3D12 下可获得 1 帧 immediate Sim Cache；S10/S11 说明 project-owned Niagara authoring 已到 asset shell 与 C++ wrapper source，但 wrapper 被本机 MSVC toolchain 阻塞。未解除 S11 前，不应声称本地已有可见 project-owned toon FX。
4. **一人复利的最高 ROI 是四件事：MRG manifest、2D FX layer、Sim Cache/Flipbook、Data Channels。** 它们分别解决验收证据、动漫手绘层、重 FX 可重复性、高频事件聚合，且都能用 schema/manifest 管住 license 与 rollback。
5. **A-COM、Niagara Examples、Game Animation Sample 都应先私有导入/拆解，不进入公开资产。** 它们能提供工程拓扑、命名、timing 和系统组织参考；project-owned 产物应该是参数 schema、preview map、manifest、重写后的 primitive，而不是第三方 `.uasset` 本体。

## 市面模式到本地 gate 的压缩映射

| 市面成熟模式 | 代表证据 | 本地可复现 gate | 当前证据 | 下一步 |
| --- | --- | --- | --- | --- |
| 完整样本工程的 master edit | A-COM Animation Sample | `episode_master_edit_sandbox`、`mrg_render_manifest_callback` | S2 已创建 `LS_EpisodePreview` 与 3 个 shot；S12 已证明 MRG/MRQ manifest surface；S16 已记录 PIE executor no-output；S17/S19/S23 已通过 command-line executor 输出非黑 PNG/hash；S24 已登记 beauty/debug proxy split manifest；S33 已登记 S31/S32 playback render-budget manifest | 扩展到 true debug/beauty render-layer 或 AOV 输出和 MRG callback asset |
| 2D + Niagara 混合 FX | A-COM、Odyssey、Niagara Examples | `image_plate_2d_fx_layer`、`hybrid_2d_niagara_fx_stack` | S13 已创建 project-owned debug material + UE basic plane proxy，并绑定 `fx_manga_focus_burst_v1` 到 `shot_010` 的 `18-42` 帧；S19 已把 `fx_manga_focus_burst_v1` 与 `fx_sword_slash_arc_v1` 两张 debug card 一起输出非黑 MRQ PNG/hash；S20-S33 已把 project-owned source PNG/hash、UE Texture2D/material binding、texture-backed card MRQ、proxy split、planned flipbook tile policy、generated atlas source PNG/hash、UE atlas material binding、静态 atlas-card MRQ、frame-index material graph setup、离散 FrameIndex state-delta MRQ、runtime time-driven atlas playback MRQ、Sequencer material parameter MRQ 和 playback render-budget manifest 串起来 | 继续做 true beauty/debug render-layer 或 AOV output，再接 Data Channel impact |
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
| 1 | MRG/MRQ render manifest callback | A | 高 | 低 | 中：S12 已证明 surface，S16 已证明 request/callback no-output，S17/S19/S23 已证明 command-line nonblack PNG/hash，S24 已证明 proxy split manifest，S25 已证明 planned flipbook tile policy manifest，S26 已证明 generated atlas source PNG/hash，S27 已证明 UE atlas material binding，S28 已证明静态 atlas-card MRQ hash，S29 已证明 frame-index material graph setup，S30 已证明离散 FrameIndex state-delta MRQ hash，S31 已证明单个 MRQ job runtime time-driven atlas playback hash，S32 已证明 Sequencer material parameter MRQ hash，S33 已证明 S31/S32 playback render-budget manifest | `implement_now_extend_manifest` |
| 2 | Image Plate / 2D FX layer | A/B | 高 | 低到中 | 低：S13 已证明 debug proxy layer + sequence binding，S19/S23 已证明 2D card 可见 MRQ/hash，S24 已登记 beauty/debug proxy split，S25 已登记 flipbook tile policy，S26 已登记 atlas source hashes，S27 已登记 atlas material bindings，S28 已登记静态 atlas-card MRQ hash，S29 已登记 frame-index material graph setup，S30 已登记离散 FrameIndex state-delta MRQ hash，S31 已登记 runtime playback MRQ hash，S32 已登记 Sequencer parameter MRQ hash，S33 已登记 playback render-budget manifest | `implement_now_next_render` |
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

- S23 已完成 texture-backed material instance 版；S24 已把 S23/S19 output hashes 登记成 beauty/debug proxy split；S25 已把 S20/S23/S24 evidence 登记成 planned flipbook tile policy；S26 已把 S25 policy 生成 project-owned atlas source PNG/hash；S27 已把 atlas source 导入 UE Texture2D 并绑定 flipbook material instance 参数；S28 已把 atlas material instances 应用到静态 2D cards 并输出非黑 MRQ PNG/hash；S29 已补 frame-index atlas material graph/parameter setup；S30 已补两个离散 `FrameIndex` state-delta MRQ PNG/hash；S31 已补单个 MRQ job runtime time-driven atlas playback PNG/hash；S32 已补 Sequencer material parameter MRQ PNG/hash；S33 已补 S31/S32 playback render-budget manifest。
- 升级到 true beauty/debug render-layer 或 AOV output，并在 manifest 记录 render time、frame count、hash、visible color/alpha regions。
- 把 S31/S32/S33 playback 与 budget evidence 复用到 S24-style split 或 true render-layer/AOV，再接 Data Channel impact frame。
- 把同样的 gate 迁移到 Data Channel impact listener 或 authored visible Niagara 后再声称 VFX 系统可见。

### S23 `texture_card_mrq`

目标：证明 S22 的 UE Texture2D/material instance binding 能落回两张 2D card，并复用 S17/S19 的 command-line MRQ/hash gate。

当前状态：已通过 texture-backed two-card nonblack visibility gate。`ue_texture_card_mrq.latest.json` 记录 `texture_card_nonblack_render_frame`，输出 1 张 `640x360` PNG，SHA-256 为 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`。Decoded pixel analysis 显示 `non_black_pixels=28348`、`unique_color_count=10039`，并记录可见 `cyan_focus` 与 `magenta_slash` regions。Setup 记录 `LV_TextureCardMRQProbe`、`LS_S23_TextureCardMRQProbe`、两张 texture-backed card、两个 S22 material instance path，以及 `S23_texture_card_render_budget_manifest`。

后续验收：

- 增加 beauty/debug render-layer separation，避免把 debug visibility gate 写成 final compositing。
- S25 已把静态 texture source 扩展为 flipbook tile policy，并记录 tile、fps 与 source hash；S26 已补 generated atlas source PNG/hash；S27 已补 UE atlas Texture2D import/material parameter binding；S28 已补静态 atlas-card MRQ PNG/hash；S29 已补 frame-index atlas material graph/parameter setup；S30 已补两个离散 `FrameIndex` state-delta MRQ PNG/hash；S31 已补 runtime time-driven atlas playback MRQ PNG/hash；S32 已补 Sequencer material parameter MRQ PNG/hash；S33 已补 S31/S32 playback render-budget manifest；下一步再补 true render-layer/AOV 和 Data Channel impact-frame 复用。
- 复用该 gate 到 Data Channel impact-frame 或 authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S24 `texture_card_layer_split`

目标：在真正 MRQ/MRG render-layer 或 AOV 输出前，先把 S23 texture-backed frame 和 S19 debug-card frame 登记成可审计 beauty/debug proxy split manifest。

当前状态：已通过 outside-Unreal proxy split gate。`ue_texture_card_layer_split.latest.json` 记录 `beauty_debug_proxy_split_manifest`，`beauty_proxy` 复用 S23 PNG/hash `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`，`debug_proxy` 复用 S19 PNG/hash `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`，并明确 `new_frames_rendered=0`。

后续验收：

- 升级到 true MRQ/MRG beauty/debug render-layer 或 AOV output。
- 用 S25 后续的 generated flipbook atlas/playback 重复该 split，而不是只复用静态 texture-card output。
- 接入 Data Channel impact-frame 后再升级动作 VFX 可见性 claim。

### S25 `flipbook_tile_policy`

目标：在生成真正 flipbook atlas 或 UE material playback 前，先把 S20 source PNG/hash 与 S23/S24 render/proxy evidence 映射成可审计 tile/fps/frame-count policy。

当前状态：已通过 outside-Unreal flipbook policy gate。`ue_flipbook_tile_policy.latest.json` 记录 `flipbook_tile_policy_manifest`，两个 primitive 均使用 `4x4` tile grid、`128x128` tile size 与 `12` fps；`fx_manga_focus_burst_v1` planned frame count 为 `8`，`fx_sword_slash_arc_v1` planned frame count 为 `6`；`generated_atlas_count=0`、`playback_verified=false`、`new_frames_rendered=0`。

后续验收：

- 生成 project-owned atlas texture，并记录 atlas hash、tile source mapping 和 rollback。
- 在 UE material instance 中绑定 atlas playback 参数，并用 MRQ 输出 PNG/hash。
- 用 generated playback frame 更新 S24-style beauty/debug split，而不是只登记 planned policy。

### S26 `flipbook_atlas_source`

目标：在 UE import/material playback 前，先把 S25 planned tile policy 变成可校验的 project-owned atlas source PNG/hash。

当前状态：已通过 outside-Unreal atlas source gate。[ue_flipbook_atlas_source.latest.json](ue_flipbook_atlas_source.latest.json) 记录 `flipbook_atlas_source_png_hashes`，两张 atlas 都是 `512x512`、`4x4` tiles、`128x128` tile size 与 `12` fps；focus atlas SHA-256 为 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe`，sword slash atlas SHA-256 为 `c557f9ad3a7bc761de6135078c12e3579c50cec4d511be7c7c814bc9fd908b7b`；`generated_atlas_count=2`、`ue_imported=false`、`playback_verified=false`、`baker_output=false`、`mrq_frames_rendered=0`。

后续验收：

- 将 S26 atlas PNG 导入 UE Texture2D，并记录 atlas asset path、source hash 与 rollback。
- 在 material instance 中绑定 atlas playback 参数，明确 frame count/fps/tile layout。
- 使用 command-line MRQ 输出 playback frame/hash，并用 S24-style split 或 true render layer/AOV 记录 beauty/debug。

### S27 `flipbook_atlas_material_import`

目标：把 S26 atlas source PNG/hash 升级为 UE Texture2D import 和 material parameter binding evidence，但不把它写成 playback 或 render evidence。

当前状态：已通过 UE atlas material import gate。[ue_flipbook_atlas_material_import.latest.json](ue_flipbook_atlas_material_import.latest.json) 记录 `ue_flipbook_atlas_texture_material_binding_assets`，两张 atlas 均导入/加载为 Texture2D，`texture_imports_created=2`、`materials_bound_in_ue=2`、`atlas_parameter_binding_count=2`；material instances 绑定 `FlipbookTexture`、`FlipbookColumns`、`FlipbookRows`、`FlipbookFrameCount`、`FlipbookFPS`；`playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`。

后续验收：

- 在 material graph 或 Sequencer 中驱动 frame index/time，并验证 flipbook playback。
- 使用 command-line MRQ 输出两个或更多 frame-index 状态，并用 hash 或 pixel delta 验证 playback。
- 将 playback output 接入 S24-style split 或 true render layer/AOV，而不是只登记静态 material binding。

### S28 `flipbook_atlas_card_mrq`

目标：把 S27 atlas material binding 升级为静态 atlas-backed 2D card command-line MRQ PNG/hash evidence，但不把它写成 frame-index playback、render-layer/AOV 或 final-quality evidence。

当前状态：已通过静态 atlas-card MRQ gate。[ue_flipbook_atlas_card_mrq.latest.json](ue_flipbook_atlas_card_mrq.latest.json) 记录 `flipbook_atlas_card_nonblack_render_frame`，输出 1 张 `640x360` PNG，SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`；decoded pixel analysis 显示 `non_black_pixels=24541`、`unique_color_count=9740`，并记录可见 `cyan_focus` 与 `magenta_slash`；`playback_verified=false`、`frame_index_driven=false`。

后续验收：

- 在 material graph 或 Sequencer 中驱动 frame index/time，并验证 flipbook playback。
- 将 S28 output 接入 S24-style split 或 true render-layer/AOV，而不是只登记静态 card visibility。
- 复用该 gate 到 Data Channel impact-frame 或 authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S29 `flipbook_atlas_frame_index_material`

目标：把 S27/S28 atlas evidence 升级为 UE material graph/parameter setup for `FrameIndex` atlas sampling，但不把它写成 playback、render output、render-layer/AOV 或 final-quality evidence。
当前状态：已通过 frame-index material graph setup gate。[ue_flipbook_atlas_frame_index_material.latest.json](ue_flipbook_atlas_frame_index_material.latest.json) 记录 `ue_flipbook_atlas_frame_index_material_graph_bound`，两套 `*_FrameIndex` parent material/material instance 均存在，`frame_index_material_count=2`、`frame_index_graph_bound_count=2`、`frame_index_parameter_binding_count=2`；`playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`。
后续验收：
- S30 已通过 command-line MRQ 输出两个离散 frame-index 状态；S31 已通过 runtime material time node 在单个 MRQ job 中输出 frame-index estimate `0` 与 `1` 的 playback frames；S32 已用 Sequencer material parameter tracks 显式驱动 `FrameIndex` 并验证 0/1 keyframe playback；S33 已把 S31/S32 playback evidence 汇总为 render-budget manifest。
- 用 output hash 或 pixel delta 验证 continuous frame-index sampling 真的改变画面，再声明 Sequencer/runtime-driven animation。
- 将 verified playback output 接入 S24-style split 或 true render-layer/AOV，而不是只登记 material graph setup。

### S30 `flipbook_atlas_frame_index_state_mrq`

目标：把 S29 frame-index material graph setup 升级为两个离散 `FrameIndex` 状态的 command-line MRQ PNG/hash/pixel delta evidence，但不把它写成 continuous Sequencer-driven animation、render-layer/AOV 或 final-quality evidence。

当前状态：已通过 discrete state-delta MRQ gate。[ue_flipbook_atlas_frame_index_state_mrq.latest.json](ue_flipbook_atlas_frame_index_state_mrq.latest.json) 记录 `flipbook_atlas_frame_index_state_delta_mrq_frames`，输出两个 `640x360` PNG，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`；`frames_rendered=2`、`unique_output_hash_count=2`、`frame_index_state_delta_verified=true`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`sequencer_animation_verified=false`、`render_layer_aov_output=false`。

后续验收：

- 将离散 executor-driven state delta 升级为 Sequencer 或 runtime parameter collection 驱动的 continuous playback。
- 把 S30/S31/S32 output 与 S33 budget manifest 接入 S24-style split 或 true render-layer/AOV，而不是只登记 state-delta/runtime/Sequencer playback MRQ。
- 复用该 gate 到 Data Channel impact-frame 或 authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S31 `flipbook_atlas_runtime_playback_mrq`

目标：把 S30 离散 state-delta MRQ 升级为单个 command-line MRQ job 中的 runtime time-driven atlas playback PNG/hash/frame-index estimate evidence，但不把它写成 Sequencer-driven material parameter animation、render-layer/AOV 或 final-quality evidence。

当前状态：已通过 runtime playback MRQ gate。[ue_flipbook_atlas_runtime_playback_mrq.latest.json](ue_flipbook_atlas_runtime_playback_mrq.latest.json) 记录 `flipbook_atlas_runtime_frame_index_playback_mrq_frames`，输出两个 `640x360` PNG，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；`frames_rendered=2`、`mrq_frames_rendered=2`、`unique_output_hash_count=2`、`runtime_playback_verified=true`、`single_mrq_job_verified=true`、`frame_index_values=[0,1]`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`sequencer_animation_verified=false`、`render_layer_aov_output=false`。

后续验收：

- S32 已把 runtime material time-node playback 升级为 Sequencer material parameter tracks 显式驱动的 `FrameIndex` animation evidence。
- 把 S31/S32 output 与 S33 budget manifest 接入 S24-style split 或 true render-layer/AOV，而不是只登记 runtime/Sequencer playback MRQ。
- 复用该 gate 到 Data Channel impact-frame 或 authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S32 `flipbook_atlas_sequencer_parameter_mrq`

目标：把 S31 runtime time-node playback 升级为 Sequencer material parameter tracks 显式驱动 `FrameIndex` 的 command-line MRQ PNG/hash/frame-index estimate evidence，但不把它写成 render-layer/AOV、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 Sequencer parameter MRQ gate。[ue_flipbook_atlas_sequencer_parameter_mrq.latest.json](ue_flipbook_atlas_sequencer_parameter_mrq.latest.json) 记录 `flipbook_atlas_sequencer_parameter_mrq_frames`，输出两个 `640x360` PNG，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；`frames_rendered=2`、`mrq_frames_rendered=2`、`unique_output_hash_count=2`、`sequencer_animation_verified=true`、`material_parameter_keyframes_verified=true`、`single_mrq_job_verified=true`、`frame_index_values=[0,1]`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`runtime_data_channel_receipt=false`、`visible_niagara=false`、`render_layer_aov_output=false`。

后续验收：

- 把 S31/S32 output 与 S33 budget manifest 接入 S24-style split 或 true render-layer/AOV，而不是只登记 playback MRQ。
- 复用该 gate 到 Data Channel impact-frame 或 authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S33 `flipbook_atlas_render_budget`

目标：把 S31 runtime playback 与 S32 Sequencer parameter MRQ 的现有 render-budget blocks、output hashes、frame counts 和 byte counts 汇总成可审计 manifest，但不把它写成新渲染、render-layer/AOV、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 outside-Unreal render-budget manifest gate。[ue_flipbook_atlas_render_budget.latest.json](ue_flipbook_atlas_render_budget.latest.json) 记录 `flipbook_atlas_render_budget_manifest`，`source_gate_count=2`、`frames_rendered=4`、`mrq_frames_rendered=4`、`mrq_job_count=2`、`output_hash_count=4`、`unique_output_hash_count=2`、`output_total_bytes=421734`、`elapsed_seconds=1.03`、`average_seconds_per_frame=0.258`、`max_seconds_per_frame=0.271`、`max_bytes_per_frame=105433.5`、`new_frames_rendered=0`。

后续验收：

- 把 S31/S32 playback output 升级到 true beauty/debug render-layer 或 AOV output，并让 S33-style budget manifest 覆盖该新 render gate。
- 接入 Data Channel impact-frame 后重复 budget manifest，验证 runtime receipt 与 impact output 的 render 成本。
- 接入 authored visible Niagara 后重复 budget manifest，避免把 2D card playback budget 外推到 Niagara 成片。

## 对 `amara_local` 的实现顺序建议

| Sprint | Capability | 为什么现在做 | 退出条件 |
| --- | --- | --- | --- |
| T0 | `mrg_render_manifest_callback` | 已有 S12 surface 证据；S16 给出 PIE executor no-output blocker；S17/S19/S23 已给出 command-line nonblack PNG/hash，S24 已给出 proxy split manifest，S25 已给出 flipbook policy manifest，S26 已给出 atlas source PNG/hash，S27 已给出 atlas material binding，S28 已给出静态 atlas-card MRQ hash，S29 已给出 frame-index material graph setup，S30 已给出离散 FrameIndex state-delta MRQ hash，S31 已给出单个 MRQ job runtime playback hash，S32 已给出 Sequencer parameter MRQ hash，S33 已给出 S31/S32 playback render-budget manifest | 记录 true render-layer/AOV、frame range、hash、visibility diagnostics，并推进 MRG callback asset |
| T0 | `image_plate_2d_fx_layer` | 动漫 VFX 很多是 2D/平面层，绕开 S11 可先形成可见画面 | S13/S19/S23/S24/S25/S26/S27/S28/S29/S30/S31/S32/S33 已通过；下一步是 true beauty/debug render-layer/AOV output 和 Data Channel impact-frame 复用 |
| T0 | `texture_source_2d_fx` / `texture_material_adherence` / `texture_material_import` / `texture_card_mrq` / `texture_card_layer_split` / `flipbook_tile_policy` / `flipbook_atlas_source` / `flipbook_atlas_material_import` / `flipbook_atlas_card_mrq` / `flipbook_atlas_frame_index_material` / `flipbook_atlas_frame_index_state_mrq` / `flipbook_atlas_runtime_playback_mrq` / `flipbook_atlas_sequencer_parameter_mrq` / `flipbook_atlas_render_budget` | S20 已生成 project-owned procedural PNG source/hash，focus burst SHA-256 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`、sword slash SHA-256 `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b`；S21 已生成 source-bound planned material adherence manifest；S22 已在 UE 内导入/加载 2 个 Texture2D 并绑定 2 个 material instance 的 `FXTexture` 参数；S23 已把两套 material instance 放入 card 并输出 texture-backed MRQ PNG/hash；S24 已把 S23/S19 output hashes 登记为 beauty/debug proxy split；S25 已把 source texture 映射成 planned flipbook tile policy；S26 已生成两张 atlas source PNG/hash；S27 已把 atlas 导入 UE Texture2D 并绑定 `FlipbookTexture` 与 scalar 参数；S28 已把 atlas material instances 放入静态 2D cards 并输出 MRQ PNG/hash；S29 已创建/加载 frame-index material graph/instance 并绑定 `FrameIndex` 与 atlas 参数；S30 已输出两个离散 FrameIndex 状态 MRQ/hash；S31 已输出单个 MRQ job runtime playback MRQ/hash；S32 已输出 Sequencer material parameter MRQ/hash；S33 已汇总 S31/S32 playback render budget | 下一步做 true beauty/debug render-layer/AOV output 和 Data Channel impact-frame 复用 |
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
- 不能把 S23 写成“texture-backed 最终 toon FX 成片成功”；它只证明 S22 Texture2D/material instance 可应用到两张 2D card 并通过 command-line MRQ 输出非黑 PNG/hash，不证明 true beauty/debug render-layer/AOV output、flipbook playback、visible Niagara、runtime Data Channel receipt 或最终合成质量。
- 不能把 S24 写成“beauty/debug render-layer 已完成”；它只证明 S23/S19 existing output hashes 的 proxy split manifest，不证明 true UE render layers、AOV output、production compositing quality、flipbook playback、visible Niagara、runtime Data Channel receipt 或 final toon quality。
- 不能把 S25 写成“flipbook playback 已完成”；它只证明 planned tile/fps/frame-count policy，不证明 generated atlas texture、Flipbook Baker output、UE material playback、MRQ output 或最终 toon 质量。
- 不能把 S26 写成“UE flipbook playback 已完成”；它只证明 generated atlas source PNG/hash，不证明 UE Texture2D import、Flipbook Baker output、UE material playback、MRQ output 或最终 toon 质量。
- 不能把 S27 写成“UE flipbook playback 已完成”；它只证明 UE atlas Texture2D import/material parameter binding，不证明 material playback、MRQ output、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S28 写成“UE flipbook playback 已完成”；它只证明静态 atlas-backed 2D card command-line MRQ PNG/hash，不证明 frame-index animation、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S29 写成“UE flipbook playback 已完成”；它只证明 frame-index atlas material graph/parameter setup，不证明 rendered frame-index animation、MRQ output、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S30 写成“continuous Sequencer-driven flipbook playback 已完成”；它只证明两个离散 `FrameIndex` 状态的 command-line MRQ PNG/hash/pixel delta，不证明 runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S31 写成“Sequencer-driven flipbook parameter animation 已完成”；它只证明单个 MRQ job 中 runtime material time-node atlas playback PNG/hash/frame-index estimate，不证明 runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S32 写成“render-layer/AOV 或 Data Channel impact 已完成”；它只证明单个 MRQ job 中 Sequencer material parameter track 驱动 `FrameIndex` 的 PNG/hash/frame-index estimate，不证明 runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S33 写成“render-layer/AOV、Data Channel impact 或最终质量预算已完成”；它只证明 S31/S32 existing playback MRQ evidence 的 outside-Unreal render-budget manifest，且 `new_frames_rendered=0`。
- 不能把 S9 写成“本地 project-owned Niagara 可见 FX”；它只证明 template-derived immediate Sim Cache 1 帧。
- 不能把 A-COM、Niagara Examples、Game Animation Sample 写成 project-owned 资产来源；它们只能私有导入、拆解、benchmark 或重新实现。
- 不能把 commercial Fab pack 评分写成采购许可；每个订单页/EULA 仍需单独登记。
- 不能把 VDB/SVT 放进 Phase T0 DoD；它应等 MRQ manifest、可见 FX、cache/bake 基线稳定后进入 Phase 2。

## 当前最短路径

1. **S13 已完成第一层证据**：`fx_manga_focus_burst_v1` 已有 project-owned 2D proxy material、preview actor、sequence binding。
2. **S17/S19/S23 visibility gates 已通过，S24 proxy split gate、S25 flipbook policy gate、S26 atlas source gate、S27 atlas material import gate、S28 static atlas-card MRQ gate、S29 frame-index material setup gate、S30 discrete FrameIndex state-delta gate、S31 runtime playback MRQ gate、S32 Sequencer parameter MRQ gate 与 S33 render-budget manifest gate 已落地，S18 NDC listener gate、S20 texture-source gate、S21 material-adherence gate 与 S22 material-import gate 已落地**：S17 已证明单张 debug-layer command-line MRQ 输出/hash，S19 已证明两张 debug 2D card 同帧输出/hash；S18 已证明 NDC listener asset + 20 payload binding manifest；S20 已生成两张 project-owned procedural PNG source/hash；S21 已把 source/hash 与 planned material target/alpha metadata 绑定；S22 已在 UE 内把两张 PNG 变成 Texture2D 并绑定 material instance；S23 已把 texture-backed material instances 应用到两张 2D card 并输出非黑 MRQ PNG/hash；S24 已把 S23/S19 output hashes 登记成 beauty/debug proxy split；S25 已把 S20/S23/S24 evidence 登记成 planned flipbook tile policy；S26 已按 S25 policy 生成两张 atlas source PNG/hash；S27 已在 UE 内导入/加载 atlas Texture2D 并绑定 flipbook material 参数；S28 已把 atlas material instances 应用到静态 2D cards 并输出非黑 MRQ PNG/hash；S29 已创建/加载 frame-index atlas material graph/instance 并绑定 `FrameIndex` 与 atlas 参数；S30 已输出两个离散 FrameIndex 状态 MRQ PNG/hash；S31 已输出单个 MRQ job runtime time-driven atlas playback PNG/hash；S32 已输出 Sequencer material parameter MRQ PNG/hash；S33 已汇总 S31/S32 playback render-budget manifest。下一步要升级到 true beauty/debug render-layer/AOV output 与 Data Channel runtime write/receipt。
3. **解决 S11 toolchain**：只有 wrapper 跑通后，才继续 project-owned Niagara graph authoring。
4. **再做 Sim Cache/Flipbook**：输入必须是可见 authored FX，否则 cache/bake 只会继续停在 asset shell 或空 capture。
5. **最后导入私有样本**：A-COM、Niagara Examples、Game Animation Sample 用于校准结构和 timing，不阻塞 R0 可审计闭环。
