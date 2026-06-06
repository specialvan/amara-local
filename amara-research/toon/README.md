# UE5 动漫生产线与本地复现研究包

日期：2026-06-06

本包面向 `amara_local` / UE5 Niagara Manga Motion Pipeline 的下一步产品输入：判断市面上哪些 UE5 动漫生产方式是真正在产线里跑过的，哪些 NPR/VFX 工具链可以被一人本地复现并长期复利，哪些只能作为中长期候选。

## 结论先行

1. **国内“真用 UE5 跑动画生产”的强证据集中在番剧/长剧集项目，而不是所有头部厂商。** 目前公开证据较强的是原力/万维猫《遮天》、神漫《沧元图》、玄机《斗罗大陆2绝世唐门》等。《仙逆》有 UE5 媒体线索但需要更强主创/官方证据。米哈游、艺画《三体》、追光、B站国创需要拆开看：它们有 UE5 游戏、UE5 预演/专利、实时渲染或发行平台线索，但不等于公开证明“某部动画最终帧全流程 UE5”。
2. **最适合 `amara_local` 复现的不是整条大厂产线，而是“受控镜头工厂”：角色/场景导入、Sequencer 镜头、NPR 材质/描边、Niagara 动漫 FX、MRQ 输出、manifest/rollback。** 这条链条和现有 Phase-1 pipeline 贴合，且可以逐步积累资产。
3. **NPR 生产级方案分三层：商业插件快速成片、开源项目用于逆向学习、引擎 fork 用于性能上限。** 一人可复利的优先级应是后处理 toon + 材质函数库 + 自动描边 + MRQ preset；不要第一阶段就做自定义 shading model 引擎 fork。
4. **Niagara 动漫 FX 的复利点在“模块脚本 + 统一参数 + flipbook/VDB/Houdini 输入”，不是买更多特效包。** 现成模板可以 fork/port，但必须沉淀成 project-local Niagara modules 和 DataAsset preset。
5. **资产复利现实路径是从 20 个高频 shot primitives 做起。** 例如冲刺拖尾、刀光、能量环、爆气、地裂、烟尘、速度线、漫画集中线、命中特效、环境风场。每个 primitive 绑定参数 schema、预览关卡、MRQ 验收图和 `OperationPlan` 映射。
6. **下一轮深挖应把成熟 layout/previs 工业化和 VFX 可重复性纳入路线。** `KPop Demon Hunters` 证明 UE 可在成熟链路中承担 USD 往返、crowd proxy、体积/灯光预览；UE5.7 的 Sim Cache、Lightweight Emitters、Flipbook Baker、Substrate、SVT/VDB 决定哪些 VFX 能稳定进入本地 MRQ 回归。本机 S9 进一步证明 `-ExecutePythonScript` editor-environment + D3D12 可让 template-derived Niagara immediate Sim Cache 得到 1 帧；S10 证明 Python 可写 project-owned `NiagaraEmitter`/`NiagaraSystem` asset shell，但当前未暴露 `add_emitter_handle`/`FVersionedNiagaraEmitter`，因此还不是可见 toon FX、project-owned populated system 或 MRQ 成片。
7. **S11 已补 C++ wrapper 源码，但本机验证被工具链阻塞。** `UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring` 暴露了受控 `AddEmitterToSystemJson` wrapper 方案；本机 UBT 在编译前拒绝 MSVC `14.43.34808`，要求非 banned toolchain（如 MSVC `14.50.35717` 或可用 `clang-cl`），所以 S11 目前是 `wrapper_build_blocked`，不是 populated system 证据。
8. **下一轮市场到本地落地的重点转向 A-COM / Odyssey / MRG。** A-COM Animation Sample 提供完整 UE 动画样本工程的 shot/master edit/2D+Niagara FX 分层参考；Odyssey 可作为 2D 分镜和手绘 FX 私有 benchmark；Movie Render Graph callback 应成为 render manifest 的 R0 gate。
9. **本轮新增的落地排序是：MRG manifest -> 2D FX layer -> MRQ executor gate -> Data Channel impact -> project-owned visible Niagara -> Sim Cache/Flipbook。** S13 已把 `fx_manga_focus_burst_v1` 落成 project-owned 2D proxy material + preview actor + `LS_Shot_010_Dash` sequence binding；S16 已证明 `-ExecutePythonScript` + `MoviePipelinePIEExecutor` 会在 editor 退出时停在 no-output；S17 改用 command-line `MoviePipelinePythonHostExecutor` 后已经输出 1 张非黑 PNG，SHA-256 为 `10c5db30edf82601ef68176995728eed0a70d6091c2aa850b696155e9343e7c1`，像素分析为 `non_black_pixels=11040`、`unique_color_count=35`；S18 NDC 已创建/加载 `NDC_ToonImpact` listener asset，生成 `ndc_toon_impact_v1` 的 20 个 payload，并写出绑定到 `LS_Shot_020_Impact` 的 manifest；S19 已复用同一路径把 `fx_manga_focus_burst_v1` 与 `fx_sword_slash_arc_v1` 两张 project-owned debug 2D card 渲染成 1 张 PNG/hash，SHA-256 为 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`，像素分析为 `non_black_pixels=78575`、`unique_color_count=607`、`cyan_focus=57104`、`magenta_slash=21471`。因此当前可以写成 MRQ command-line 输出/hash、debug 2D card library 可见证据、NDC listener asset + payload manifest 证据，仍不能写成 runtime Data Channel write/receipt、最终 toon 质量或 project-owned visible Niagara 证据。
   S20 已在 `ue_texture_source_2d_fx.latest.json` 生成两张 project-owned procedural PNG source/hash：focus burst SHA-256 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`，sword slash SHA-256 `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b`；这仍只是 source PNG/hash 证据，不是 UE Texture2D import、flipbook playback、MRQ output 或最终 toon quality。
10. **新增 casebook 把“成熟产线证据”和“一人可复现 VFX”拆开。** Gundam RFV、Secret Level、War Is Over 证明 UE5 可以支撑剧集/短片/广播级 pipeline，但本地最该复利的是 hybrid 2D FX layer、render manifest、Data Channel impact、shot cache/flipbook policy，而不是追大厂 final-frame 资产规模。
11. **2026 市场补证进一步确认“classic CG/cache ingest + Sequencer + UE VFX/render”是成熟路线。** OddBot、Malanca、M2、Silly Crocodile 和 Odyssey 的新增证据把下一步收敛到 S18A DCC/cache ingest、S18B 私有 2D FX 工具报告、S18 NDC impact bridge、S19 two-card 2D FX library，而不是扩张 hero Niagara 美术包。S18A 已在本机用 project-owned JSON proxy cache 跑通 source hash、character/camera proxy spawn、`LS_Shot_010_Dash` 绑定和 rollback manifest；S18 NDC 已跑通 listener asset + 20 payload binding manifest；S19 已跑通 two-card debug 2D FX library 的 command-line MRQ 非黑 PNG/hash。这些证据仍不是真实 FBX/Alembic 导入、runtime Data Channel receipt、最终 2D 合成质量或 project-owned Niagara 成片证据。

## 包内文件

- [01-cn-ue5-anime-production-lines.md](01-cn-ue5-anime-production-lines.md)：国内厂商/项目证据矩阵，标注用在 previz、layout、final、cinematics 还是仅候选。
- [02-production-npr-toolchain.md](02-production-npr-toolchain.md)：Genshin 式 cel shading、描边、毛发布料、风格化后期的可落地工具链和 license 风险。
- [03-pipeline-plugins-skills.md](03-pipeline-plugins-skills.md)：可沉淀成 `amara_local` skill/plugin 的 Sequencer、MRQ、NPR shader、auto-outline、Niagara FX 工作单元。
- [04-niagara-anime-fx-playbook.md](04-niagara-anime-fx-playbook.md)：高质量国漫动作 VFX 的 Niagara 技法、可 fork/port 的模板类型和本地复利方式。
- [05-asset-compounding-roadmap.md](05-asset-compounding-roadmap.md)：资产复利的现实路线、阶段目标、验收门槛和不该做的事。
- [06-vfx-local-reproduction-matrix.md](06-vfx-local-reproduction-matrix.md)：把 VFX 方案按 R0-R4 分级，明确哪些能直接本地复现、哪些只能私有采购或 technique study。
- [07-amara-local-implementation-handoff.md](07-amara-local-implementation-handoff.md)：把研究结论转成 `amara_local` 可实现的 capability、schema、dry-run gate 和最低 DoD。
- [08-global-ue-animation-pipeline-patterns.md](08-global-ue-animation-pipeline-patterns.md)：全球成熟 UE 实时动画案例模式，提炼 Sequencer 上下文、Niagara 复利、批渲染、style guide 和 DCC round trip。
- [09-procurement-and-fork-scorecard.md](09-procurement-and-fork-scorecard.md)：NPR/VFX 资产采购、私有 fork、benchmark、technique-only 的评分和采用规则。
- [10-local-reproduction-spike-plan.md](10-local-reproduction-spike-plan.md)：3-shot 本地 UE5 Toon/VFX 复现 spike，覆盖 slash、impact、aura、Data Channel、MRQ 和 rollback。
- [11-research-coverage-and-decision-audit.md](11-research-coverage-and-decision-audit.md)：把原始 5 项需求映射到证据、文件、落地决策和剩余实测缺口。
- [12-local-environment-probe.md](12-local-environment-probe.md)：记录本机 UE 工程/编辑器探针结果，明确 S0-S11 本地 UE gate、commandlet/NullRHI 边界、editor-exec/D3D12 正向证据、project-owned Niagara authoring blocker 和 C++ wrapper build blocker。
- [13-next-wave-pipeline-vfx-deep-dive.md](13-next-wave-pipeline-vfx-deep-dive.md)：补充 `KPop Demon Hunters`、`Max & the Midknights`、Game Animation Sample、Sim Cache、Lightweight Emitters、Flipbook Baker、Substrate、SVT/VDB 对下一步本地复现的影响。
- [14-market-to-local-reproduction-decision-map.md](14-market-to-local-reproduction-decision-map.md)：把 A-COM Animation Sample、Praxinos Odyssey、Movie Render Graph callback、Image Plate/2D FX layer 映射为本地可复现 gate 和私有导入策略。
- [15-production-vfx-landing-priority-stack.md](15-production-vfx-landing-priority-stack.md)：把成熟 UE 动漫/VFX 产线模式压缩成 S13-S17 本地落地优先级，明确哪些先做、哪些等 S11/S15、哪些只做私有 benchmark 或 Phase 2 spike。
- [16-mature-ue5-animation-casebook.md](16-mature-ue5-animation-casebook.md)：补充 Gundam RFV、Secret Level、War Is Over、Spice Frontier、BellyFant、Daughter 等成熟 UE5 动画/风格化 production case，把最终帧、layout/previs、hybrid 2D、small-team throughput 和本地 S17-S20 gates 分开判定。
- [17-2026-market-pipeline-addendum.md](17-2026-market-pipeline-addendum.md)：补充 OddBot、Malanca、M2、Silly Crocodile、Odyssey 免费 Fab 插件等 2026 市场证据，并把它们压成 S17/S18A/S18B/S18C/S19 本地 gates。
- [validate_toon_package.py](validate_toon_package.py)：本研究包的重复验证脚本，检查 schema、fixture、source IDs、coverage 和 placeholder。
- [test_validate_toon_package.py](test_validate_toon_package.py)：验证 `validate_toon_package.py` 的 hash/local-link gates，覆盖输出文件 hash、叙述文档 hash、未登记 SHA-256 和本地 Markdown 链接。
- [vfx_candidate_registry.schema.json](vfx_candidate_registry.schema.json)：VFX/NPR 候选采购和复现登记的 JSON Schema。
- [vfx_candidate_registry.seed.json](vfx_candidate_registry.seed.json)：可查询的 R0-R4 候选清单，绑定 source IDs、score、adoption decision 和候选 primitives。
- [toon_styleboard.schema.json](toon_styleboard.schema.json)：NPR/VFX styleboard 数据合同，约束 lighting/material/outline/animation/VFX/render。
- [asset_primitive.schema.json](asset_primitive.schema.json)：复利资产登记的 JSON Schema。
- [toon_operation_plan.schema.json](toon_operation_plan.schema.json)：3-shot/episode VFX OperationPlan 的 JSON Schema。
- [toon_reproduction_manifest.schema.json](toon_reproduction_manifest.schema.json)：dry-run/live apply/render preview manifest 的 JSON Schema。
- [toon_vfx_reproducibility_manifest.schema.json](toon_vfx_reproducibility_manifest.schema.json)：Sim Cache、Flipbook Baker、Lightweight Emitters、SVT/VDB、animation event bridge 的 VFX 可重复性 manifest Schema。
- [local_ue_environment.schema.json](local_ue_environment.schema.json)、[local_ue_environment.latest.json](local_ue_environment.latest.json)：本地 UE/editor/project/plugin 探针报告和 schema。
- [ue_smoke_probe.schema.json](ue_smoke_probe.schema.json)、[ue_smoke_probe.latest.json](ue_smoke_probe.latest.json)：UE 内部 Python smoke probe 输出和 schema。
- [ue_sandbox_apply.schema.json](ue_sandbox_apply.schema.json)、[ue_sandbox_apply.latest.json](ue_sandbox_apply.latest.json)：UE `/Game/Amara/Toon/` Sequencer sandbox apply 输出和 schema。
- [ue_niagara_primitives.schema.json](ue_niagara_primitives.schema.json)、[ue_niagara_primitives.latest.json](ue_niagara_primitives.latest.json)：UE R0 Niagara primitive placeholder 输出和 schema。
- [ue_vfx_repro_api.schema.json](ue_vfx_repro_api.schema.json)、[ue_vfx_repro_api.latest.json](ue_vfx_repro_api.latest.json)：本地 UE 5.8 VFX 可重复性 API surface probe，覆盖 Sim Cache、Niagara Baker、Stateless/Lightweight、SparseVolume/HeterogeneousVolume、Substrate、Sequencer event bridge。
- [ue_vfx_cache_bake_apply.schema.json](ue_vfx_cache_bake_apply.schema.json)、[ue_vfx_cache_bake_apply.latest.json](ue_vfx_cache_bake_apply.latest.json)：本地 UE 5.8 cache/bake apply report，记录 `NiagaraSimCache` 与 `NiagaraStatelessEmitterTemplate` asset shell 写入，以及 Flipbook Baker 的下一步 runtime capture gate。
- [ue_vfx_preview_capture.schema.json](ue_vfx_preview_capture.schema.json)、[ue_vfx_preview_capture.latest.json](ue_vfx_preview_capture.latest.json)：本地 UE 5.8 preview capture report，记录 preview level、NiagaraActor/Component、Sim Cache immediate capture attempt、Baker static mesh capture request。
- [ue_niagara_template_source.schema.json](ue_niagara_template_source.schema.json)、[ue_niagara_template_source.latest.json](ue_niagara_template_source.latest.json)：本地 UE 5.8 template-source report，记录 Epic Niagara template 加载、复制到 `/Game/Amara/Toon/`、spawn/tick、Sim Cache/Baker capture attempt。
- [ue_niagara_capture_diagnostics.schema.json](ue_niagara_capture_diagnostics.schema.json)、[ue_niagara_capture_diagnostics.latest.json](ue_niagara_capture_diagnostics.latest.json)：本地 UE 5.8 commandlet capture-diagnostics report，记录 Niagara component lifecycle state、forced solo/tick behavior、默认/Debug Sim Cache immediate capture 和 multi-frame capture Python exposure；另有探索输出 [ue_niagara_capture_diagnostics.non_nullrhi.latest.json](ue_niagara_capture_diagnostics.non_nullrhi.latest.json)，省略 `-nullrhi` 后日志仍显示 Null RHI。
- [ue_niagara_editor_exec_capture.schema.json](ue_niagara_editor_exec_capture.schema.json)、[ue_niagara_editor_exec_capture.latest.json](ue_niagara_editor_exec_capture.latest.json)、[ue_niagara_capture_diagnostics.editor_exec.latest.json](ue_niagara_capture_diagnostics.editor_exec.latest.json)：本地 UE 5.8 S9 editor-environment capture report，记录 `-ExecutePythonScript`、D3D12 RHI、`QUIT_EDITOR`、component active/tick-enabled 和 immediate Sim Cache `max_cache_frame_count=1`。
- [ue_niagara_project_owned_authoring.schema.json](ue_niagara_project_owned_authoring.schema.json)、[ue_niagara_project_owned_authoring.latest.json](ue_niagara_project_owned_authoring.latest.json)：本地 UE 5.8 S10 project-owned Niagara authoring probe，记录 `/Game/Amara/Toon/FX/NiagaraAuthoring` 下 `NiagaraEmitter`/`NiagaraSystem` asset shell 写入，以及 Python 未暴露 `FVersionedNiagaraEmitter`、`NiagaraEditorUtilities`、`NiagaraSystem.add_emitter_handle/get_num_emitters` 的 blocker。
- [ue_niagara_project_system_wrapper.schema.json](ue_niagara_project_system_wrapper.schema.json)、[ue_niagara_project_system_wrapper.latest.json](ue_niagara_project_system_wrapper.latest.json)：S11 project-owned Niagara system wrapper probe；当前 latest 记录 `AmaraToonNiagaraAuthoring` C++ plugin 源码已落地，但 UBT 因本机 MSVC `14.43.34808` 属于 UE 5.8 banned toolchain 而阻塞编译。
- [ue_mrg_manifest_probe.schema.json](ue_mrg_manifest_probe.schema.json)、[ue_mrg_manifest_probe.latest.json](ue_mrg_manifest_probe.latest.json)：S12 MRG/MRQ manifest probe，记录 `MoviePipelineQueue` 与 Movie Graph callback surface 可见，并把 `LS_EpisodePreview` / 3-shot plan 绑定成 render-manifest 合同；不代表已经 MRQ 出图。
- [ue_image_plate_2d_fx.schema.json](ue_image_plate_2d_fx.schema.json)、[ue_image_plate_2d_fx.latest.json](ue_image_plate_2d_fx.latest.json)：S13 project-owned 2D FX layer probe，创建 `/Game/Amara/Toon/Materials/FX2D/M_MangaFocusBurst2D_Debug`、`LV_ImagePlate2DFXProbe` preview actor，并把 layer 绑定到 `LS_Shot_010_Dash` 的 `18-42` 帧；不代表 MRQ 输出或最终合成质量。
- [ue_mrq_preview_render_hash.schema.json](ue_mrq_preview_render_hash.schema.json)、[ue_mrq_preview_render_hash.latest.json](ue_mrq_preview_render_hash.latest.json)：S16 MRQ preview render/hash probe，创建/加载 `LS_S16_ImagePlate2D_RenderProbe`、配置 PNG output 与 one-frame playback range，并请求 `MoviePipelinePIEExecutor`；当前 latest 是 `mrq_render_requested_no_completion`，没有输出 PNG/hash。
- [ue_mrq_commandline_preview_hash.schema.json](ue_mrq_commandline_preview_hash.schema.json)、[ue_mrq_commandline_preview_hash.latest.json](ue_mrq_commandline_preview_hash.latest.json)：S17 command-line MRQ preview hash probe，使用 project Python executor 通过 `MoviePipelinePythonHostExecutor` 输出 1 张非黑 PNG 和 SHA-256 `10c5db30edf82601ef68176995728eed0a70d6091c2aa850b696155e9343e7c1`；像素分析为 `nonblack_render_frame`、`non_black_pixels=11040`、`unique_color_count=35`，证明 S13 debug 2D layer 可见，但不代表最终 toon 合成质量或 project-owned Niagara 可见。
- [ue_fbx_cache_sequence_ingest.schema.json](ue_fbx_cache_sequence_ingest.schema.json)、[ue_fbx_cache_sequence_ingest.latest.json](ue_fbx_cache_sequence_ingest.latest.json)：S18A classic CG/cache ingest probe，哈希 project-owned proxy cache，创建 `LV_FbxCacheIngestProbe`、`HeroA_DCCProxy_S18A`、`CineCam_Dash_010_S18A`，绑定到 `LS_Shot_010_Dash`，并写出 source-hash/rollback manifest；不代表真实 FBX/Alembic 导入、transform key 曲线或 MRQ 输出。
- [ue_ndc_toon_impact_bridge.schema.json](ue_ndc_toon_impact_bridge.schema.json)、[ue_ndc_toon_impact_bridge.latest.json](ue_ndc_toon_impact_bridge.latest.json)：S18 NDC toon impact bridge probe，检测本地 Niagara Data Channel Python surface，创建/加载 `/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact`，生成 `ndc_toon_impact_v1` 的 20 个 hit payload，并写出 [../outputs/toon/ndc/S18_ndc_toon_impact_binding_manifest.json](../outputs/toon/ndc/S18_ndc_toon_impact_binding_manifest.json)；不代表 runtime Data Channel writes、listener receipt、可见 Niagara listener、MRQ 输出或最终质量。
- [ue_two_card_fx_library.schema.json](ue_two_card_fx_library.schema.json)、[ue_two_card_fx_library.latest.json](ue_two_card_fx_library.latest.json)：S19 two-card 2D FX library probe，创建 `LV_TwoCardFXLibraryProbe`、`LS_S19_TwoCardFXLibraryProbe`、两张 project-owned debug materials/cards，并通过 `AmaraToonS19TwoCardMRQExecutor` 输出 PNG/hash；latest evidence 为 `two_card_nonblack_render_frame`，SHA-256 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`，可见 `cyan_focus` 与 `magenta_slash` 两个 color regions；不代表最终 toon 合成质量、Odyssey parity 或 project-owned Niagara 可见。
- [ue_texture_source_2d_fx.schema.json](ue_texture_source_2d_fx.schema.json)、[ue_texture_source_2d_fx.latest.json](ue_texture_source_2d_fx.latest.json)：S20 texture-source 2D FX probe，在 Unreal 外用 project-owned procedural generator 生成 focus burst 与 sword slash 两张 PNG source，SHA-256 分别为 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`、`d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b`；不代表 UE Texture2D import、flipbook playback、MRQ output、runtime Data Channel receipt 或最终 toon quality。
- [probe_local_ue_environment.py](probe_local_ue_environment.py)：重复生成本地 UE 环境探针报告的脚本。
- [ue_scripts/toon_smoke_probe.py](ue_scripts/toon_smoke_probe.py)：可由 `UnrealEditor-Cmd` 执行的 UE 内部 smoke probe，不创建资产，只检查 Sequencer/MRQ/Niagara Python surface。
- [ue_scripts/toon_create_sequence_sandbox.py](ue_scripts/toon_create_sequence_sandbox.py)：可由 `UnrealEditor-Cmd` 执行的 S2 sandbox apply 脚本，创建 episode/shot LevelSequence 并写回 apply report。
- [ue_scripts/toon_create_niagara_placeholders.py](ue_scripts/toon_create_niagara_placeholders.py)：可由 `UnrealEditor-Cmd` 执行的 S3 placeholder 脚本，为 5 个 R0 primitive 创建 project-local NiagaraSystem 占位资产。
- [ue_scripts/toon_probe_vfx_repro_api.py](ue_scripts/toon_probe_vfx_repro_api.py)：可由 `UnrealEditor-Cmd` 执行的 read-only API probe，用于确认 cache/bake/lightweight/volume/Substrate/animation event bridge 是否在本地 UE Python surface 中可见。
- [ue_scripts/toon_create_vfx_cache_bake_apply_report.py](ue_scripts/toon_create_vfx_cache_bake_apply_report.py)：可由 `UnrealEditor-Cmd` 执行的受控写入脚本，尝试 cache/bake/lightweight 相关 asset shell 或 structured skip/failure report。
- [ue_scripts/toon_create_vfx_preview_capture_report.py](ue_scripts/toon_create_vfx_preview_capture_report.py)：可由 `UnrealEditor-Cmd` 执行的 preview capture 脚本，创建/加载预览关卡、实例化 Niagara 组件、尝试 Sim Cache/Baker capture 并写回结构化报告。
- [ue_scripts/toon_create_niagara_template_source_report.py](ue_scripts/toon_create_niagara_template_source_report.py)：可由 `UnrealEditor-Cmd` 执行的 template-source 脚本，加载 engine/plugin Niagara template，复制到 project-local sandbox，并验证 capture gate。
- [ue_scripts/toon_create_niagara_capture_diagnostics_report.py](ue_scripts/toon_create_niagara_capture_diagnostics_report.py)：可由 `UnrealEditor-Cmd` 执行的 capture-diagnostics 脚本，定位 template-derived Sim Cache 0 帧的 lifecycle/API 边界。
- [ue_scripts/toon_probe_project_owned_niagara_authoring.py](ue_scripts/toon_probe_project_owned_niagara_authoring.py)：可由 `UnrealEditor-Cmd -ExecutePythonScript` 执行的 S10 authoring probe，验证 project-owned emitter/system asset shell 和 emitter-to-system Python API 暴露边界。
- [ue_scripts/toon_probe_project_system_wrapper.py](ue_scripts/toon_probe_project_system_wrapper.py)：S11 wrapper probe；在 `AmaraToonNiagaraAuthoring` 编译并启用后，可由 `UnrealEditor-Cmd -ExecutePythonScript` 验证 `FNiagaraEditorUtilities::AddEmitterToSystem` 是否把 project-owned emitter 加入 project-owned system。
- [ue_scripts/toon_probe_mrg_manifest.py](ue_scripts/toon_probe_mrg_manifest.py)：S12 MRG/MRQ manifest probe 脚本，只验证 render-manifest surface，不执行渲染。
- [ue_scripts/toon_probe_image_plate_2d_fx.py](ue_scripts/toon_probe_image_plate_2d_fx.py)：S13 2D FX layer probe 脚本，创建 project-owned debug material、preview level/proxy actor 和 shot sequence binding。
- [ue_scripts/toon_probe_mrq_preview_render_hash.py](ue_scripts/toon_probe_mrq_preview_render_hash.py)：S16 MRQ preview render/hash probe 脚本；当前用于记录 job/config/request/callback 与 no-output blocker。S17 的 command-line executor 已在 `UE58McpProbe/Content/Python/AmaraToonMRQCommandlineExecutor.py` 落地，并通过 camera pitch 修正把输出升级为 nonblack render frame。
- [ue_scripts/toon_probe_fbx_cache_sequence_ingest.py](ue_scripts/toon_probe_fbx_cache_sequence_ingest.py)：S18A classic CG/cache ingest probe 脚本，读取 [fixtures/fbx_cache_sequence_ingest.sample.json](fixtures/fbx_cache_sequence_ingest.sample.json)，在 UE 中创建 proxy world/actors、绑定 Sequence，并写 source hash 与 rollback manifest。
- [ue_scripts/toon_probe_ndc_toon_impact_bridge.py](ue_scripts/toon_probe_ndc_toon_impact_bridge.py)：S18 NDC toon impact bridge 脚本，读取 [fixtures/ndc_toon_impact_v1.json](fixtures/ndc_toon_impact_v1.json) 与 OperationPlan，在 UE 中创建/加载 listener asset，生成 20 个 hit payload，并写 payload binding manifest。
- [ue_scripts/toon_probe_two_card_fx_library.py](ue_scripts/toon_probe_two_card_fx_library.py)：S19 two-card 2D FX library setup 脚本，创建 project-owned focus burst/sword slash debug card、重建干净 render sequence，并由 `UE58McpProbe/Content/Python/AmaraToonS19TwoCardMRQExecutor.py` 做 command-line MRQ 输出/hash/pixel gate。
- [scripts/toon_generate_texture_source_2d_fx.py](scripts/toon_generate_texture_source_2d_fx.py)：S20 texture-source 2D FX generator，使用 Python stdlib 生成 project-owned procedural PNG source/hash report，不执行 UE 编辑。
- [fixtures/fx_sword_slash_arc_v1.json](fixtures/fx_sword_slash_arc_v1.json)：首个自建 FX primitive 样例。
- [fixtures/fx_manga_focus_burst_v1.json](fixtures/fx_manga_focus_burst_v1.json)、[fixtures/ndc_toon_impact_v1.json](fixtures/ndc_toon_impact_v1.json)、[fixtures/fx_aura_loop_v1.json](fixtures/fx_aura_loop_v1.json)、[fixtures/fx_magic_circle_ground_v1.json](fixtures/fx_magic_circle_ground_v1.json)：补齐 3-shot spike 的首批 R0 primitive 合同样例。
- [fixtures/operation_plan.three_shot_vfx.sample.json](fixtures/operation_plan.three_shot_vfx.sample.json)：3-shot VFX spike OperationPlan 样例。
- [fixtures/fbx_cache_sequence_ingest.sample.json](fixtures/fbx_cache_sequence_ingest.sample.json)：project-owned classic CG proxy cache fixture，用于 S18A 验证 DCC/cache 到 Sequencer 的治理合同。
- [fixtures/toon_styleboard_xuanhuan_v1.json](fixtures/toon_styleboard_xuanhuan_v1.json)：第一轮玄幻动作 styleboard 样例。
- [fixtures/toon_reproduction_manifest.sample.json](fixtures/toon_reproduction_manifest.sample.json)：dry-run manifest 样例。
- [fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json](fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json)：cache/bake VFX 可重复性 manifest 样例，覆盖 Sim Cache、Flipbook Baker、Lightweight Emitters、Phase 2 volume spike 和 anim event bridge。
- [source-registry.md](source-registry.md)：来源、证据等级、关键事实和使用边界。
- [claim-register.seed.json](claim-register.seed.json)：本轮核心 claim 的机器可读登记，供后续 Opus/PRD 逐条复核。
- [OPUS_REVIEW_HANDOFF.md](OPUS_REVIEW_HANDOFF.md)：本 `toon/` 包提交 Opus 评审时的读序、验证命令和重点边界。
- [reviews/opus/2026-06-06-toon-review-closure.md](reviews/opus/2026-06-06-toon-review-closure.md)：Opus 打回后的复评闭环清单，集中列出必修项、validator 增强、提交证据和复验命令。

## 推荐落地顺序

| 阶段 | 目标 | 一人复现难度 | 对现有 pipeline 价值 |
| --- | --- | --- | --- |
| 0 | 建立 `toon` styleboard + UE5 shot sandbox + MRQ preview | 低 | 立刻验证 T3-T7 输出是否能被镜头消费 |
| 1 | 后处理 toon、自动描边、3 个角色材质模板、10 个 Niagara 动漫 FX primitive | 中 | 形成可复用资产库和 `OperationPlan` 参数映射 |
| 2 | Sequencer/MRQ 自动镜头工厂：shot import、camera rig、FX attach、render manifest | 中 | 直接补强 `amara_local` dry-run/live apply |
| 3 | Houdini/Niagara/VDB 高阶 FX、Control Rig 动作库、cloth/groom NPR | 高 | 进入高质量短片级别 |
| 4 | 自定义 shading model / 引擎 fork / 全自动剧集管理 | 很高 | 只适合证据充分后单独立项 |

## 验证命令

```bash
python toon/validate_toon_package.py
python -m pytest toon/test_validate_toon_package.py -q
python toon/probe_local_ue_environment.py --write toon/local_ue_environment.latest.json
```

该命令只验证研究包的静态合同和证据链，不代表 UE 工程已经完成可见本地成片。UE 实测仍以 [10-local-reproduction-spike-plan.md](10-local-reproduction-spike-plan.md)、[12-local-environment-probe.md](12-local-environment-probe.md) 和 [15-production-vfx-landing-priority-stack.md](15-production-vfx-landing-priority-stack.md) 的 S0-S20 为准；S11 当前是 toolchain-blocked wrapper source evidence，不是 populated NiagaraSystem evidence；S12 是 MRG/MRQ manifest surface evidence，不是 MRQ 成片 evidence；S13 是 project-owned 2D proxy layer + sequence binding evidence，不是 final Image Plate/2D compositing evidence；S16 是 MRQ job/request/callback blocker evidence，不是 PNG/hash 输出证据；S17 是 command-line MRQ 非黑 debug-layer PNG/hash evidence；S18 NDC 是 listener asset + 20 payload binding manifest evidence，不是 runtime Data Channel write/receipt 或 MRQ impact-frame evidence；S19 是 two-card debug 2D FX library 的 command-line MRQ 非黑 PNG/hash evidence；S20 是 procedural source PNG/hash evidence，不是 Texture2D import、flipbook playback 或 MRQ output；这些都不是最终 toon 合成或 project-owned Niagara 可见证据。

## 对 `amara_local` 的直接修正建议

- 把“UE 后端能力抽象”扩展成 **toon shot capability map**：`toon_npr_material`、`toon_outline`、`toon_postprocess`、`niagara_fx_attach`、`sequencer_shot_build`、`mrq_preview_render`。
- 新增 `AssetPrimitive` 概念：每个可复利资产都有 `inputs`、`UE asset path`、`preview level`、`MRQ preset`、`acceptance image`、`license/source`。
- 新增 dry-run 验证：禁止未登记 license/source 的外部 asset 被 live apply；允许 technique-only claim 进入 notes，但不允许直接复制无 license repo。
- 把大厂案例作为产线 pattern 参考，不把“厂商名字”写进 DoD。DoD 应该写可验证能力：镜头可生成、材质可套用、Niagara preset 可实例化、MRQ 可输出、manifest 可回滚。
