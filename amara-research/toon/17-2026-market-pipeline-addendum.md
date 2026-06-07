# 2026 市场产线补充与 VFX 本地落地修正

日期：2026-06-07

本文件继续深挖成熟 UE/UE5 动漫、儿童动画、风格化短片和传统 CG 混合管线。它补充 [16-mature-ue5-animation-casebook.md](16-mature-ue5-animation-casebook.md)，重点判断新增市场证据是否改变 `amara_local` 的本地工程落地顺序。

结论：新增证据没有推翻 S17 优先级，反而把它压得更硬。成熟市场不是先做更多 hero Niagara，而是先打通 **经典 DCC/cache 输入 -> 自动建关卡/Sequence -> UE set dressing/lighting/VFX -> MRQ/MRG 输出证据**。S17 已经证明 command-line MRQ 可以输出非黑 PNG/hash，S19 已经证明同一路径可渲染 focus burst + sword slash 两张 debug 2D card，S20/S21 已把 project-owned source PNG/hash 与 planned material adherence manifest 接起来，S22 已把 source PNG 落到 UE Texture2D/material instance binding 资产，S23 已把 texture-backed 2D card 放回 MRQ gate 并输出非黑 PNG/hash，S24 已把 S23/S19 output hashes 登记成 beauty/debug proxy split manifest，S25 已把 S20/S23/S24 evidence 登记成 planned flipbook tile policy manifest，S26 已生成 project-owned atlas source PNG/hash，focus atlas SHA-256 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe`，S27 已把两张 atlas 导入/加载为 UE Texture2D 并绑定 flipbook material instance 参数，S28 已把 atlas material instances 应用到静态 2D cards 并输出非黑 MRQ PNG/hash，S29 已把 atlas material 升级到 frame-index graph/parameter setup，S30 已把两个离散 `FrameIndex` 状态通过 command-line MRQ 输出为两张非黑 PNG/hash，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`，S31 已把 runtime time-driven atlas playback 放进单个 command-line MRQ job 并输出两张非黑 PNG/hash，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，S32 已把 Sequencer material parameter tracks 的 `FrameIndex` 0/1 keyframes 放进单个 command-line MRQ job 并输出同样两张非黑 PNG/hash，S33 已把 S31/S32 playback evidence 汇总成 `source_gate_count=2`、`frames_rendered=4`、`new_frames_rendered=0` 的 render-budget manifest。因此第一阻塞点从“首帧是否可见/预算是否有治理记录”变成“能否把 texture-backed/atlas-bound gate 升级到 true MRQ/MRG render-layer 或 AOV output 和 Data Channel impact frame”。对一人复现来说，最高 ROI 仍是 2D/3D hybrid FX、render manifest、Data Channel payload、cache/flipbook policy。

## 新增案例矩阵

| 案例/来源 | 公开证据等级 | 证明的生产段 | 本地可复现价值 | 边界 |
| --- | --- | --- | --- | --- |
| Kids animation 2026 综述 | A/B | 多个儿童动画项目把 UE 作为单一实时渲染/迭代平台；覆盖 OddBot、Yuki 7、BellyFant、Silly Crocodile、Spice Frontier、Max | 市场方向确认：从大团队到一人团队都在用 UE 做 shot throughput 和风格迭代 | 综述不是单个项目的完整技术文档 |
| OddBot / `Playdate with Winnie the Pooh` S3 | A | 前两季传统 CG，第三季转向 UE；storyboard、animation、lighting、rendering 并行；Groom 实现软毛绒角色 look；可快速生成竖屏/社媒 companion content | 证明角色表面/Groom 和多格式镜头交付可以进入 UE production；适合后续 `groom_toon_surface_probe` | 不是国漫动作 VFX；不证明一人可复刻 Disney/OddBot 资产质量 |
| Untold Studios / `Malanca` | A | Maya 传统动画流，烘焙 rig/animation 到 FBX；UE Python 批导入 animation/camera 到 sequence；资产、动画、Niagara FX 导入后在 UE 做 layout、lighting、final-pixel render | 直接支持 `fbx_cache_sequence_ingest` gate：先把 DCC/cache 输入变成可审计 Sequence，再挂 VFX 和 render manifest | 云基础设施不是当前目标；不代表无需本地工程治理 |
| M2 Animation / Classic CG Pipeline with Python | A | Maya + ShotGrid 既有管线中引入 UE；animation 在 Maya，UE 负责 set dressing、lighting、VFX；Python 工具自动建 level/sequence/subsequence，MRQ 渲染 | 支持 `shotgrid_like_plan_to_sequence`：用 OperationPlan 模拟 ShotGrid 数据，自动构建 per-shot levels/sequences | 公开学习页不是完整源码；只能抽象工具模式 |
| Praxinos Odyssey 免费 Fab 插件 | A/B | UE5.6+ 2D drawing、storyboard、draw-over、2D animation、texture painting、2D planes in Sequencer | 把 S13 从“临时 plane proxy”升级为明确的私有 benchmark 路线：2D FX layer、paintover card、flipbook/storyboard bridge | Fab/plugin 内容不变成 project-owned；仍需 license/path 登记 |
| Silly Crocodile | A/B | 一人写故事、配音、用 UE animate；Sequencer 中编辑；几天产出一集 | 证明小团队/一人 shot factory 的吞吐路径成立，尤其适合短内容和可复用 rig | 不证明复杂动作、Niagara hero FX 或最终番剧质量 |
| Mush-Mush & the Mushables S2 | A | UE 用于 layout、lighting、shot review、final-frame rendering；渲染时间相对传统流程显著下降；Python 自动 create/conform/export assets/sequences | 支持 render budget gate：每次 MRQ 输出都要记录时长、帧数、hash、失败日志 | 这是长剧集生产经验，不提供资产或插件 |

## 对本地落地顺序的修正

### 1. S17 已通过第一可见性 gate

`Malanca`、M2、Mush-Mush 的共同点是：生产线价值最终落在 sequence 和 render 输出证据上。`toon/ue_mrq_preview_render_hash.latest.json` 仍记录 S16 的 `mrq_render_requested_no_completion`，证明 PIE executor 生命周期会 no-output；但 S17 的 `toon/ue_mrq_commandline_preview_hash.latest.json` 已通过 command-line `MoviePipelinePythonHostExecutor` 输出 1 张非黑 PNG 和 SHA-256 `10c5db30edf82601ef68176995728eed0a70d6091c2aa850b696155e9343e7c1`。Pixel analysis 为 `non_black_pixels=11040`、`unique_color_count=35`、`visual_evidence_level=nonblack_render_frame`，runtime diagnostics 记录 S16 proxy/camera 均在 map 中，camera `pitch=-90`。S19 的 `toon/ue_two_card_fx_library.latest.json` 又把同一路径复用到 `fx_manga_focus_burst_v1` 与 `fx_sword_slash_arc_v1` 两张 project-owned debug 2D card，输出 SHA-256 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`，pixel analysis 为 `non_black_pixels=78575`、`unique_color_count=607`、`cyan_focus=57104`、`magenta_slash=21471`、evidence `two_card_nonblack_render_frame`。S23 的 `toon/ue_texture_card_mrq.latest.json` 进一步把 S22 texture-backed material instances 应用到两张 card，输出 SHA-256 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`，pixel analysis 为 `non_black_pixels=28348`、`unique_color_count=10039`，可见 `cyan_focus` 与 `magenta_slash`，evidence `texture_card_nonblack_render_frame`。S24 的 `toon/ue_texture_card_layer_split.latest.json` 把 S23 frame 登记为 `beauty_proxy`、S19 frame 登记为 `debug_proxy`，记录 `new_frames_rendered=0`。S25 的 `toon/ue_flipbook_tile_policy.latest.json` 把 S20 source PNG/hash 与 S23/S24 evidence 映射成 planned tile/fps/frame-count policy，记录 `generated_atlas_count=0`、`playback_verified=false`。S26 的 `toon/ue_flipbook_atlas_source.latest.json` 已按 S25 policy 生成两张 outside-Unreal atlas source PNG/hash，focus atlas SHA-256 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe`，并保持 `ue_imported=false`、`playback_verified=false`、`baker_output=false`、`mrq_frames_rendered=0`。S27 的 `toon/ue_flipbook_atlas_material_import.latest.json` 已在 UE 内导入/加载两张 atlas Texture2D 并绑定 `FlipbookTexture` 与四个 atlas scalar 参数，但仍保持 `playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`。S28 的 `toon/ue_flipbook_atlas_card_mrq.latest.json` 已把 S27 atlas material instances 应用到两张静态 2D cards，并输出 SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`，pixel analysis 为 `non_black_pixels=24541`、`unique_color_count=9740`，可见 `cyan_focus` 与 `magenta_slash`，但仍保持 `playback_verified=false`、`frame_index_driven=false`。S29 的 `toon/ue_flipbook_atlas_frame_index_material.latest.json` 已创建/加载两套 frame-index atlas material graph/instance，记录 `ue_flipbook_atlas_frame_index_material_graph_bound`、`frame_index_graph_bound_count=2`、`frame_index_parameter_binding_count=2`，但仍保持 `playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`。S30 的 `toon/ue_flipbook_atlas_frame_index_state_mrq.latest.json` 已通过 runtime dynamic material instance 在两个离散 MRQ job 前设置 `FrameIndex=0` 与 `FrameIndex=1`，输出 SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`，记录 `frames_rendered=2`、`unique_output_hash_count=2`、`frame_index_state_delta_verified=true`、`sequencer_animation_verified=false`、`render_layer_aov_output=false`。因此下一步不是继续证明“能出文件”或“已有 proxy/policy/atlas binding manifest”，而是把 command-line MRQ gate 复用到 true beauty/debug render-layer 或 AOV output 和 Data Channel impact frame。

S31 的 `toon/ue_flipbook_atlas_runtime_playback_mrq.latest.json` 已在同一路径上补上 runtime time-driven atlas playback：`MaterialExpressionTime` + `RuntimeFrameIndexAtlasUV` material graph 驱动，两张 card 在单个 command-line MRQ job 中输出 `frame_index_estimate=0` 与 `frame_index_estimate=1` 的 PNG/hash，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，记录 `runtime_playback_verified=true`、`single_mrq_job_verified=true`、`sequencer_animation_verified=false`、`render_layer_aov_output=false`。S32 的 `toon/ue_flipbook_atlas_sequencer_parameter_mrq.latest.json` 已进一步把 `FrameIndex` 放到 Sequencer material parameter tracks 显式 keyframe，记录 `sequencer_animation_verified=true`、`material_parameter_keyframes_verified=true`、`single_mrq_job_verified=true`、`frame_index_values=[0,1]`。S33 的 `toon/ue_flipbook_atlas_render_budget.latest.json` 已在 Unreal 外汇总 S31/S32：`source_gate_count=2`、`frames_rendered=4`、`mrq_job_count=2`、`output_total_bytes=421734`、`elapsed_seconds=1.03`、`average_seconds_per_frame=0.258`、`new_frames_rendered=0`。因此下一步不是继续证明“能出文件”或“已有 proxy/policy/atlas binding/budget manifest”，而是把 command-line MRQ gate 复用到 true beauty/debug render-layer 或 AOV output 和 Data Channel impact frame。

S17 后续路线：

| 路线 | 适用性 | 成功证据 |
| --- | --- | --- |
| command-line MRQ visibility gate | 已证明 executor 可出 nonblack PNG/hash，且 S19 已证明 two-card debug 2D FX 同帧可见，S23 已证明 texture-backed two-card MRQ 可见，S24 已证明 existing hashes 可登记为 beauty/debug proxy split，S25 已证明 source hashes 可登记为 planned flipbook tile policy，S26 已证明 atlas source hashes 可生成，S27 已证明 UE atlas Texture2D/material binding，S28 已证明静态 atlas-card MRQ hash，S29 已证明 frame-index material graph setup，S30 已证明离散 FrameIndex state-delta MRQ hash，S31 已证明单个 MRQ job runtime time-driven atlas playback hash，S32 已证明 Sequencer material parameter MRQ hash，S33 已证明 playback render-budget manifest，最接近无交互 CI/agent 执行 | 复用到 Data Channel impact frame 和 true beauty/debug render-layer 或 AOV output；report 写入 executor class、frame range、sha256、pixel stats、camera/material diagnostics |
| 长驻 editor session 对照 | 用来排除 `-game` runtime map/actor/camera cut 差异 | 同一 sequence 在 editor session 输出 nonblack hash，或记录差异 |
| MRG callback asset | 最贴近生产级 render manifest | job/shot callback 记录 styleboard、primitive ids、output paths、hash 和 nonblack/debug-layer stats |

没有复用 S17/S19/S23 nonblack visual evidence、S24 proxy split manifest、S25 tile policy manifest 或 S26 atlas source hashes 的新增 VFX primitive 只能是 asset/report 证据，不能升级成“本地可见复现”、“可审计分层”或“可审计 flipbook source/playback 路线”。

### 2. 新增 S18A：DCC/cache 到 Sequence 的 ingest gate

`Malanca` 和 M2 的证据把“传统 CG 管线如何接 UE”讲得比 A-COM 更直接：动画可以继续在 Maya/DCC，UE 负责 set dressing、lighting、VFX 和 render。对 `amara_local`，不需要先接 ShotGrid，应该先做一个可本地复现的最小合同：

```json
{
  "capability": "fbx_cache_sequence_ingest",
  "inputs": {
    "character_cache": "private_or_project_owned_fbx",
    "camera_cache": "private_or_project_owned_fbx",
    "shot_id": "shot_010",
    "frame_range": [1, 48]
  },
  "outputs": {
    "level_sequence": "/Game/Amara/Toon/Shots/LS_Shot_010_Dash",
    "bindings": ["camera", "character_proxy", "fx_attach_points"],
    "manifest": "outputs/toon/ingest_manifest.json"
  }
}
```

本地第一版可以不用真实角色，先用 project-owned proxy mesh 和 camera transform JSON/FBX。成功证据不是美术质量，而是 sequence binding、frame range、source hash、rollback entry。

当前状态：S18A 已用 [fixtures/fbx_cache_sequence_ingest.sample.json](fixtures/fbx_cache_sequence_ingest.sample.json) 和 [ue_scripts/toon_probe_fbx_cache_sequence_ingest.py](ue_scripts/toon_probe_fbx_cache_sequence_ingest.py) 在本机 UE 5.8 跑到 `proxy_cache_sequence_bound`。证据包括 source cache SHA-256、`LV_FbxCacheIngestProbe`、`HeroA_DCCProxy_S18A`、`CineCam_Dash_010_S18A`、两个 `LS_Shot_010_Dash` possessable bindings、transform sections、以及 [outputs/toon/ingest/S18A_fbx_cache_sequence_ingest_manifest.json](../outputs/toon/ingest/S18A_fbx_cache_sequence_ingest_manifest.json) rollback manifest。当前还不能升级为真实 DCC ingest：它没有导入 FBX/Alembic，`MovieSceneSection.get_channels` 在本机 Python surface 不可见，所以 transform key curves 没有 materialize，也没有 MRQ 输出。

### 3. 新增 S18B：Odyssey 私有 2D FX 工具报告

Odyssey 从“可关注工具”升级为“应私有安装评估”的原因有两个：它已经是 Fab 免费插件，并且官方 A-COM 样本把它用于 storyboarding、2D planes 和 hybrid animation。`amara_local` 不应把 Odyssey 作为 runtime 依赖，但应把它作为 S13/S19 的 benchmark：

| 目标 | 做法 | 不能做 |
| --- | --- | --- |
| 手绘 speed line / focus burst benchmark | 私有 UE 工程安装 Odyssey，导出 project-owned 或内部授权 2D card/flipbook | 不提交 Odyssey 示例资产 |
| storyboard image sequence -> 3D plane | 抽象成 `image_plate_2d_fx_layer_v1` 参数合同 | 不把插件 API 写进 Phase T0 DoD |
| paintover/debug layer | 对比 S13 debug material 和 Odyssey layer 的组织方式 | 不声称 S13 已等价 Odyssey |

### 4. Groom 和 cloth 仍然不进入 VFX T0

OddBot 证明 UE Groom 可以支撑软毛绒角色 production look，但这解决的是 character surface 和 close-up quality，不是动作 VFX 闭环。`Playdate` 可以把 `groom_toon_surface_probe` 提到 Phase 2 前排，但不能挤占 S17/S18。

布料也是同理：原力/玄机国内证据和 UE Cloth/Groom 文档说明它们是成熟生产子系统，但当前本地最短路径仍是镜头、2D FX、Data Channel、MRQ hash。

## 新增本地 Gates

| Gate | 目标 | 依赖 | 成功证据 | 失败证据也要记录 |
| --- | --- | --- | --- | --- |
| S17 `mrq_commandline_preview_hash` | 修复 S16 no-output，并输出 nonblack visible debug layer | S13, S16, UE-MRQ-CLI | **已达成**：1 张 nonblack PNG + sha256 + pixel stats + visibility diagnostics | final toon quality、true beauty/debug render-layer/AOV output、project-owned Niagara 可见仍未证明 |
| S18A `fbx_cache_sequence_ingest_probe` | 验证 DCC/cache 输入能变成 shot sequence | UE-PYTHON-SEQUENCER, UE-M2-PYTHON-CG-PIPELINE, UE-MALANCA-CLOUD | **已达成 proxy/cache 版**：source hash、proxy/camera actors、sequence binding、rollback manifest | 真实 FBX/Alembic 导入未测；transform key curves 未 materialize；MRQ 未输出 |
| S18B `odyssey_private_2d_fx_report` | 私有评估 Odyssey 2D FX/paintover 组织 | UE-ODYSSEY-FREE-FAB, PRAXINOS-ODYSSEY-SITE, PRAXINOS-ODYSSEY-ACOM | topology report：2D asset 类型、Sequencer 绑定、导出/渲染路径 | license/path 未登记、插件未安装、不能自动化 |
| S18C `groom_toon_surface_probe` | 角色毛发/软表面 Phase 2 预研 | UE-ODDBOT-PLAYDATE, UE-GROOM | groom asset/source、MRQ stencil/beauty behavior、render cost | Groom 不进入 outline/debug pass、MRQ 不稳定、成本过高 |
| S18 `ndc_toon_impact_bridge` | 验证高频 impact payload 能进入 project-owned NDC listener/binding contract | UE-NIAGARA-DATA-CHANNELS, UE-NIAGARA-EXAMPLES-IMPACTS, AMARA-INTERNAL-NDC-TOON-IMPACT | **已达成 listener/payload-manifest 版**：`NDC_ToonImpact` listener asset、20 个 hit payload、`LS_Shot_020_Impact` binding manifest | runtime Data Channel write/receipt 未测；visible Niagara listener 未测；MRQ impact frame 未输出 |
| S19 `two_card_fx_library_probe` | 两个 project-owned 2D card primitive 可渲染 | S17 nonblack, S13 | **已达成 debug-card 版**：`fx_manga_focus_burst_v1` 与 `fx_sword_slash_arc_v1` 同帧输出 nonblack PNG/hash，并记录 cyan/magenta color-region pixel stats | 仍未证明 texture/flipbook、最终合成质量、Odyssey parity、project-owned Niagara |
| S20 `texture_source_2d_fx_probe` / S21 `texture_material_adherence_probe` / S22 `texture_material_import_probe` / S23 `texture_card_mrq_probe` / S24 `texture_card_layer_split_probe` / S25 `flipbook_tile_policy_probe` / S26 `flipbook_atlas_source_probe` / S27 `flipbook_atlas_material_import_probe` / S28 `flipbook_atlas_card_mrq_probe` / S29 `flipbook_atlas_frame_index_material_probe` / S30 `flipbook_atlas_frame_index_state_mrq_probe` / S31 `flipbook_atlas_runtime_playback_mrq_probe` / S32 `flipbook_atlas_sequencer_parameter_mrq_probe` / S33 `flipbook_atlas_render_budget_probe` | 生成可导入 UE 的 project-owned procedural texture source，把 source/hash、alpha metadata 与 material target 绑定，在 UE 内创建 texture-backed material instance，复用 command-line MRQ card gate，登记 beauty/debug proxy split manifest，生成 planned flipbook tile policy，生成 atlas source PNG/hash，把 atlas 导入 UE material binding，输出静态 atlas-card MRQ hash，创建 frame-index material graph/instance，输出两个离散 FrameIndex state-delta MRQ hash，输出单个 MRQ job runtime time-driven atlas playback hash，输出 Sequencer material parameter `FrameIndex` keyframe MRQ hash，并汇总 playback render-budget manifest | S19, AMARA-INTERNAL-UE-TEXTURE-SOURCE-2D-FX, AMARA-INTERNAL-UE-TEXTURE-MATERIAL-ADHERENCE, AMARA-INTERNAL-UE-TEXTURE-MATERIAL-IMPORT, AMARA-INTERNAL-UE-TEXTURE-CARD-MRQ, AMARA-INTERNAL-UE-TEXTURE-CARD-LAYER-SPLIT, AMARA-INTERNAL-UE-FLIPBOOK-TILE-POLICY, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-SOURCE, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-MATERIAL-IMPORT, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-CARD-MRQ, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-FRAME-INDEX-MATERIAL, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-FRAME-INDEX-STATE-MRQ, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-RUNTIME-PLAYBACK-MRQ, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-SEQUENCER-PARAMETER-MRQ, AMARA-INTERNAL-UE-FLIPBOOK-ATLAS-RENDER-BUDGET | **已达成 source-hash + adherence + UE asset binding + texture-card MRQ + proxy split + flipbook policy + atlas source + atlas material binding + static atlas-card MRQ + frame-index material setup + discrete FrameIndex state-delta MRQ + runtime playback MRQ + Sequencer parameter MRQ + render-budget manifest 版**：focus source SHA-256 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`，sword source SHA-256 `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b`，S22 导入/加载 2 个 Texture2D 并绑定 2 个 material instance 的 `FXTexture` 参数，S23 输出 texture-backed card PNG SHA-256 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`，S24 以 `new_frames_rendered=0` 登记 S23 beauty proxy + S19 debug proxy，S25 记录 planned policy，S26 输出 atlas SHA-256 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe` 与 `c557f9ad3a7bc761de6135078c12e3579c50cec4d511be7c7c814bc9fd908b7b`，S27 导入/加载 2 个 atlas Texture2D 并绑定 2 个 material instances 的 atlas 参数，S28 输出静态 atlas-card MRQ PNG SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`，S29 记录 `frame_index_graph_bound_count=2` 与 `frame_index_parameter_binding_count=2`，S30 输出离散 FrameIndex state-delta MRQ PNG SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`，S31 输出 runtime playback MRQ PNG SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，S32 输出 Sequencer parameter MRQ PNG SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`，S33 汇总 `source_gate_count=2`、`frames_rendered=4`、`output_total_bytes=421734`、`elapsed_seconds=1.03`、`new_frames_rendered=0` | true UE render layers/AOV output 未测；runtime Data Channel receipt 未测；最终 toon 质量未测 |

## 对 `amara_local` 的新增能力建议

新增 capability 不应替换现有 `toon_*` 能力，而是补足 ingest 和 tool-benchmark 层：

| Capability | 类型 | 进入 DoD 的条件 |
| --- | --- | --- |
| `fbx_cache_sequence_ingest` | R0 implementation | project-owned 或私有授权输入，sequence binding 与 rollback manifest 可验证 |
| `classic_cg_plan_to_sequence` | R0/R1 implementation | 从 OperationPlan 生成 per-shot levels/sequences/subsequences，不依赖 ShotGrid |
| `odyssey_private_topology_report` | R1 private benchmark | 只输出 markdown/json topology，不提交插件资产 |
| `groom_toon_surface_probe` | Phase 2 spike | MRQ beauty/debug 输出稳定后再做 |
| `niagara_data_channel_bridge` | R0/R1 implementation | listener asset、payload manifest、runtime write/receipt counter 分级记录；未到 receipt 前不声称可见 impact FX |
| `render_budget_report` | R0 implementation | 每次 MRQ/MRG 都记录 render time、frame count、output hash、failure reason |

## 更新后的短期排序

1. 复用 S17/S19/S20/S21/S22/S23/S24/S25/S26/S27/S28/S29/S30/S31/S32/S33：把 nonblack visible output/hash、source PNG/hash、planned material adherence、UE material binding、texture-card MRQ、proxy split、flipbook tile policy、atlas source、atlas material binding、static atlas-card MRQ gate、frame-index material setup、discrete FrameIndex state-delta MRQ、runtime playback MRQ、Sequencer parameter MRQ 与 playback render-budget manifest 扩展到 true beauty/debug render-layer/AOV output 和 Data Channel impact frame。
2. 做 S18A 的下一层：project-owned proxy/camera cache ingest 升级到私有授权 FBX/Alembic 或 transform curve materialization。
3. 做 S18B：私有 Odyssey topology report，反哺 S13/S19 的 2D FX schema。
4. 推进 S18：从已完成的 Data Channel listener asset + payload manifest 升级到 runtime write/receipt counter，并把 S19 two-card gate 作为可见性基线。
5. 等 C++ toolchain 修复后回到 S11/S15：project-owned visible Niagara + Sim Cache/Flipbook。
6. 角色/Groom/cloth 进入 Phase 2，不写进 Phase T0 DoD。

## 不应新增的错误 claim

- 不应因为 Kids Animation 综述就声称所有儿童动画项目都是 UE5 final-frame。
- 不应把 Odyssey 免费插件写成 project-owned 或可再分发资产。
- 不应把 Silly Crocodile 的一人产能外推到复杂国漫动作战斗。
- 不应把 OddBot Groom 成功外推成 `amara_local` 已具备毛发/布料 production capability。
- 不应因为 Malanca/M2 用 Python + Sequencer 就跳过本地 render hash、license/source 和 rollback gates。
- 不应把 S23 写成 final toon quality、true beauty/debug render-layer/AOV output、flipbook playback、visible project-owned Niagara 或 runtime Data Channel receipt；它只证明 texture-backed two-card command-line MRQ PNG/hash。
- 不应把 S24 写成 true render-layer/AOV output 或 production compositing quality；它只证明 existing S23/S19 output hashes 的 beauty/debug proxy split manifest。
- 不应把 S25 写成 generated atlas、Flipbook Baker output、UE material playback、MRQ output 或 flipbook playback；它只证明 planned flipbook tile policy manifest。
- 不应把 S26 写成 UE import、Flipbook Baker output、UE material playback、MRQ output 或 flipbook playback；它只证明 outside-Unreal generated atlas source PNG/hash evidence。
- 不应把 S27 写成 flipbook playback、MRQ output 或 final toon quality；它只证明 UE atlas Texture2D import/material parameter binding evidence。
- 不应把 S28 写成 flipbook playback、frame-index animation、true render-layer/AOV output 或 final toon quality；它只证明静态 atlas-backed 2D card command-line MRQ PNG/hash evidence。
- 不应把 S29 写成 flipbook playback、rendered frame-index animation、true render-layer/AOV output 或 final toon quality；它只证明 frame-index atlas material graph/parameter setup evidence。
- 不应把 S30 写成 continuous Sequencer-driven flipbook playback、runtime Data Channel receipt、visible Niagara、true render-layer/AOV output 或 final toon quality；它只证明两个离散 `FrameIndex` 状态的 command-line MRQ PNG/hash/pixel delta。
- 不应把 S31 写成 Sequencer-driven material parameter animation、runtime Data Channel receipt、visible Niagara、true render-layer/AOV output 或 final toon quality；它只证明单个 command-line MRQ job 中 runtime material time-node atlas playback PNG/hash/frame-index estimate。
- 不应把 S32 写成 runtime Data Channel receipt、visible Niagara、true render-layer/AOV output 或 final toon quality；它只证明单个 command-line MRQ job 中 Sequencer material parameter track 驱动 `FrameIndex` 的 PNG/hash/frame-index estimate。
- 不应把 S33 写成 true render-layer/AOV output、Data Channel impact 或 final-quality render budget；它只证明 S31/S32 existing playback MRQ evidence 的 outside-Unreal render-budget manifest，且 `new_frames_rendered=0`。
