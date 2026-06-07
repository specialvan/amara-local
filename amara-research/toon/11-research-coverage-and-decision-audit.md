# 研究覆盖与落地决策审计

日期：2026-06-06

本文件把原始目标拆成可审计条目：哪些已经有证据、哪些已经能转成本地工程实测、哪些仍只是候选或待采购/待实测。它不是完成声明；它是防止把“研究包完备”误写成“UE 本地工程已经跑通”。

## 原始需求覆盖矩阵

| 用户要求 | 当前证据/产物 | 覆盖状态 | 仍缺什么 |
| --- | --- | --- | --- |
| 1. 国内哪些厂商真用 UE5 跑动漫生产，用在哪一段 | [01-cn-ue5-anime-production-lines.md](01-cn-ue5-anime-production-lines.md)、[source-registry.md](source-registry.md)、[claim-register.seed.json](claim-register.seed.json) | **研究覆盖充分，工程证据未实测** | 还需要拿到更多主创技术分享或项目结构截图；尤其《仙逆》《三体》不能升级为强 claim |
| 2. 生产级 NPR/卡通渲染工具链，插件/开源/license | [02-production-npr-toolchain.md](02-production-npr-toolchain.md)、[09-procurement-and-fork-scorecard.md](09-procurement-and-fork-scorecard.md)、[vfx_candidate_registry.seed.json](vfx_candidate_registry.seed.json) | **可形成采购与自研决策** | 具体 Fab 资产仍需订单页/下载后 license 核验；无 SPDX GitHub repo 不能复制 |
| 3. 跑在产线上的插件/skill，哪些可一人逆向/复利 | [03-pipeline-plugins-skills.md](03-pipeline-plugins-skills.md)、[07-amara-local-implementation-handoff.md](07-amara-local-implementation-handoff.md)、[13-next-wave-pipeline-vfx-deep-dive.md](13-next-wave-pipeline-vfx-deep-dive.md)、[17-2026-market-pipeline-addendum.md](17-2026-market-pipeline-addendum.md) | **已拆成 capability 与 CLI 候选，并新增 classic CG/cache ingest、Odyssey 私有 2D FX 工具报告、render budget report** | 还没在 `amara_local` 中实现命令和 UE bridge |
| 4. 动效炫技角度，高质量国漫动作 VFX 的 Niagara 技法与模板 | [04-niagara-anime-fx-playbook.md](04-niagara-anime-fx-playbook.md)、[06-vfx-local-reproduction-matrix.md](06-vfx-local-reproduction-matrix.md)、[10-local-reproduction-spike-plan.md](10-local-reproduction-spike-plan.md)、[13-next-wave-pipeline-vfx-deep-dive.md](13-next-wave-pipeline-vfx-deep-dive.md)、[17-2026-market-pipeline-addendum.md](17-2026-market-pipeline-addendum.md) | **已转成 R0/R1/R2/R3/R4、3-shot spike、Sim Cache/Flipbook/SVT/VDB、hybrid 2D FX 与 DCC/cache ingest 路线；本地 UE 已推进到 S13/S17/S19/S23/S24/S25/S26/S27/S28/S29/S30/S31/S32/S33 gate，S17 已输出 command-line nonblack PNG/hash，S19 已输出 two-card debug 2D FX nonblack PNG/hash，S20/S21 已补 source PNG/hash 与 planned material adherence 证据，S22 已补 UE Texture2D/material instance binding 证据，S23 已补 texture-backed two-card MRQ PNG/hash 证据，S24 已补 beauty/debug proxy split manifest，S25 已补 planned flipbook tile policy manifest，S26 已补 outside-Unreal atlas source PNG/hash evidence，S27 已补 UE atlas Texture2D/material parameter binding evidence，S28 已补静态 atlas-backed 2D card MRQ PNG/hash evidence，S29 已补 frame-index atlas material graph/parameter setup evidence，S30 已补两个离散 FrameIndex state-delta MRQ PNG/hash evidence，S31 已补单个 MRQ job runtime time-driven atlas playback PNG/hash evidence，S32 已补 Sequencer material parameter `FrameIndex` keyframe MRQ PNG/hash evidence，S33 已补 S31/S32 playback render-budget manifest evidence** | 还没验证 Data Channel runtime receipt、验证 project-owned populated NiagaraSystem、Sim Cache 输出、true UE beauty/debug render-layer/AOV output 或 final toon quality |
| 5. 资产复利的现实路径 | [05-asset-compounding-roadmap.md](05-asset-compounding-roadmap.md)、[asset_primitive.schema.json](asset_primitive.schema.json)、[toon_operation_plan.schema.json](toon_operation_plan.schema.json)、[toon_styleboard.schema.json](toon_styleboard.schema.json)、[toon_reproduction_manifest.schema.json](toon_reproduction_manifest.schema.json)、[12-local-environment-probe.md](12-local-environment-probe.md)、[17-2026-market-pipeline-addendum.md](17-2026-market-pipeline-addendum.md) | **已形成数据合同、验收路径和新增 S18A/S18B/S18C/S19 gates；UE sandbox 中已有 sequence、placeholder、cache/bake shell、2D layer binding、S17 nonblack render hash、S18A proxy/cache sequence binding、S19 two-card render hash、S20 source PNG/hash、S21 planned material adherence、S22 Texture2D/material binding asset、S23 texture-card render hash、S24 proxy split manifest、S25 flipbook tile policy manifest、S26 atlas source PNG/hash、S27 atlas material binding、S28 static atlas-card MRQ hash、S29 frame-index material setup、S30 discrete FrameIndex state-delta MRQ hash、S31 runtime playback MRQ hash、S32 Sequencer parameter MRQ hash、S33 playback render-budget manifest 和 S16 MRQ no-output blocker 证据** | 需要在真实 UE 工程中补真实 FBX/Alembic ingest 或 transform curve materialization、Data Channel runtime receipt、emitter-to-system wrapper、可见 project-owned Niagara、true beauty/debug render-layer、manifest 和 rollback |

## 强结论

### 可以立刻进入本地工程实测的 R0 方案

| 方案 | 为什么可做 | 对应合同 |
| --- | --- | --- |
| PostProcess + CustomDepth/Stencil toon outline | UE 内建能力；license 边界清晰；适合第一阶段 preview 和 debug pass | `pp_toon_composite_v1`、`outline_stencil_policy_v1`、`toon_styleboard.schema.json` |
| Niagara slash / impact / aura / magic circle / manga focus primitives | 不依赖商业资产；可用 UE 内建 Niagara 自建；动作镜头复利高 | `toon_operation_plan.schema.json`、`fixtures/operation_plan.three_shot_vfx.sample.json` |
| Niagara Data Channels impact listener | 官方文档和 Examples Pack 都支持高频事件聚合模式 | `ndc_toon_impact_v1`、`10-local-reproduction-spike-plan.md` |
| Niagara Sim Cache + Flipbook Baker | 官方文档支持缓存/复用 Niagara 系统和 bake flipbook；对 MRQ 重跑和低成本烟火复利最直接 | `13-next-wave-pipeline-vfx-deep-dive.md`、`vfx_candidate_registry.seed.json` |
| Lightweight Emitters | UE5.7 文档说明 stateless lightweight emitters 可降低简单高数量 FX 成本 | `13-next-wave-pipeline-vfx-deep-dive.md`、`vfx_candidate_registry.seed.json` |
| Sequencer episode preview + MRQ preview render | 全球成熟案例反复证明 episode context 和 batch render 是关键 | `LS_EpisodePreview`、`toon_reproduction_manifest.schema.json` |
| AssetPrimitive / StyleBoard / Manifest gates | 与 `amara_local` governance-first 方向一致 | `asset_primitive.schema.json`、`toon_styleboard.schema.json`、`toon_reproduction_manifest.schema.json` |

### 应该私有导入或采购的 R1/R2 方案

| 方案 | 决策 | 边界 |
| --- | --- | --- |
| Epic Niagara Examples Pack | `adopt_private` | 放 `/Game/External/Epic/NiagaraExamplesPack/`，派生 R0 primitives；manifest 记录 Epic/Fab source |
| 一个 toon shader/postprocess 商业包 | `benchmark_only` | 只用于参数和质量对照；不把 uasset/material graph 进公开仓库 |
| 一个 stylized Niagara VFX 商业包 | `benchmark_only` | 只看 timing、layering、material 组织；核心 primitives 自建 |

### 只能 technique study 或暂缓的方案

| 方案 | 决策 | 原因 |
| --- | --- | --- |
| 无 SPDX license 的 GitHub UE toon shader repo | `technique_only` | 可学习结构，不可复制源码/材质/贴图 |
| Engine custom shading model fork | `defer` | UE 版本维护成本高，不适合 Phase T0 |
| Houdini/VDB/Sparse Volume 高阶体积 FX | `phase2_spike` | 等 Sequencer/Niagara/MRQ 基线稳定后再做 |
| Substrate toon material | `phase2_spike` | UE5.7 后值得研究 layered toon material，但不应打断 Phase T0 后处理/材质函数路线 |
| Ornatrix/groom 重插件 | `phase2_spike` | 角色特写质量候选，不是动作 VFX 闭环前置条件 |

## 证据等级审计

| Claim 类型 | 当前状态 | 处理方式 |
| --- | --- | --- |
| 原力《遮天》UE5 生产线 | 强证据，包含官方/披露/幕后线索 | 可作为 UE 动画生产线主要样本 |
| 玄机《斗罗大陆2》UE5 技术全流程与研发系统 | 强/中证据，PV/媒体/公开文件组合 | 可作为 face/cloth/hair/environment 子系统样本 |
| 神漫《沧元图》UE5 全流程渲染 | 中强证据，媒体/百科/搬运采访组合 | 可作为动作风格与全流程渲染候选，需主创原文升级 |
| 艺画《三体》 | 只有 Maya->UE5 preview/专利等间接证据 | 不得写成 UE5 final-frame 动画产线 |
| 米哈游/Genshin 风格 | Unity 官方纠偏 + UE5 招聘线索 | 只作为 NPR 风格参考，不作为 UE5 动画产线证据 |
| 追光 | 未找到强 UE5 动画最终产线证据 | 只作为电影级审美参考 |
| `KPop Demon Hunters` | 强 UE layout/previs 工业化证据，不是 UE final-frame 证据 | 可作为 preview-only assets、USD/layout manifest、crowd proxy、volumetric previs 的成熟样本 |

## 本地实测成功标准

只有满足以下证据，才能把“可本地工程落地复现”从研究结论升级为已验证事实：

1. `python toon/validate_toon_package.py` 通过，证明研究包 schema、fixture、source IDs 和 coverage 自洽。
2. `toon-validate-styleboard`、`toon-validate-primitive`、`toon-validate-plan`、`toon-validate-candidates` 都通过。
3. `toon-apply-ue5 --dry-run` 输出 manifest，且不修改 UE 工程。
4. `toon-apply-ue5 --live --skip-render` 生成 `LS_EpisodePreview` 和 3 个 shot sequences。
5. 5 个 R0 primitives 至少 4 个按计划 frame 出现。
6. `ndc_toon_impact_v1` 用一个 listener system 接收 20 次 hit payload。
7. 至少一个 hero FX 写出 Sim Cache manifest entry，记录 cache path、seed、frame range。
8. 至少一个非 hero 烟尘/云雾 primitive 写出 Flipbook Baker manifest entry，记录 bake recipe 和 texture path。
9. `toon-apply-ue5 --live --render-preview` 输出 beauty、outline debug、manifest。
10. manifest 记录 primitive ids、source evidence ids、styleboard id、MRQ preset、frame count、hash、rollback entries。
11. 替换角色或武器后不改 FX graph，只改 OperationPlan target/params，仍能输出 preview。

## 当前不应声称的内容

- 不应声称已经完成 UE 本地渲染。
- 不应声称商业 Fab 资产已经可再分发。
- 不应声称《三体》或米哈游过场是 UE5 final-frame 动画产线样本。
- 不应声称无 license GitHub shader 可直接使用。
- 不应声称 R0 primitives 已作为可见 authored Niagara `.uasset` 完成；当前只有 placeholder、template-derived、cache/bake shell、project-owned authoring shell，以及 S17/S19/S23 2D card MRQ/hash 证据。
- 不应声称 S23 已证明最终 toon 合成、flipbook playback、runtime Data Channel receipt 或 project-owned visible Niagara；S23 只证明 texture-backed two-card command-line MRQ PNG/hash。
- 不应声称 S24 已证明 true UE render layers、AOV output 或 production compositing quality；S24 只证明 existing S23/S19 hashes 的 beauty/debug proxy split manifest。
- 不应声称 S25 已证明 generated atlas、Flipbook Baker output、UE material playback、MRQ output 或 flipbook playback；S25 只证明 planned flipbook tile policy manifest。
- 不应声称 S26 已证明 UE import、Flipbook Baker output、UE material playback、MRQ output 或 flipbook playback；S26 只证明 outside-Unreal atlas source PNG/hash evidence。
- 不应声称 S27 已证明 flipbook playback、MRQ output、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或 final toon quality；S27 只证明 UE atlas Texture2D import/material parameter binding evidence。
- 不应声称 S28 已证明 flipbook playback、frame-index animation、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或 final toon quality；S28 只证明静态 atlas-backed 2D card command-line MRQ PNG/hash evidence。
- 不应声称 S29 已证明 flipbook playback、rendered frame-index animation、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或 final toon quality；S29 只证明 frame-index atlas material graph/parameter setup evidence。
- 不应声称 S30 已证明 continuous Sequencer-driven flipbook playback、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或 final toon quality；S30 只证明两个离散 `FrameIndex` 状态的 command-line MRQ PNG/hash/pixel delta。
- 不应声称 S31 已证明 Sequencer-driven material parameter animation、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或 final toon quality；S31 只证明单个 command-line MRQ job 中 runtime material time-node atlas playback PNG/hash/frame-index estimate。
- 不应声称 S32 已证明 runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或 final toon quality；S32 只证明单个 command-line MRQ job 中 Sequencer material parameter track 驱动 `FrameIndex` 的 PNG/hash/frame-index estimate。
- 不应声称 S33 已证明 true render layers/AOV output、Data Channel impact、visible Niagara、production compositing quality 或 final toon quality；S33 只证明 S31/S32 existing playback MRQ evidence 的 outside-Unreal render-budget manifest，且 `new_frames_rendered=0`。

## 下一步最短路径

1. 在 `amara_local` 实现 schema validators：primitive、styleboard、operation plan、candidate registry、manifest。
2. 在空 UE 测试工程中创建 `/Game/Amara/Toon/` sandbox。
3. 用 [fixtures/operation_plan.three_shot_vfx.sample.json](fixtures/operation_plan.three_shot_vfx.sample.json) 生成 dry-run manifest。
4. 补 `AddEmitterToSystem` 的 C++/Editor Utility wrapper，把 project-owned emitter 安全加入 project-owned system。
5. 手工或脚本创建 5 个最小可见 Niagara primitives。
6. 给至少一个 primitive 增加 Sim Cache 或 Flipbook Baker dry-run 记录。
7. 执行 3-shot MRQ preview，并把 nonblack 输出 hash、像素统计和可见性诊断写入 manifest。
8. S18A 已有 project-owned proxy/camera cache 到 Sequencer 的正向证据；S19 已有 two-card debug 2D FX MRQ/hash 正向证据；S20/S21/S22/S23/S24/S25/S26/S27/S28/S29/S30/S31/S32/S33 已有 source PNG/hash、planned material adherence、UE Texture2D/material binding、texture-backed card MRQ/hash、beauty/debug proxy split、planned flipbook tile policy、outside-Unreal atlas source PNG/hash、UE atlas material binding、static atlas-card MRQ hash、frame-index material graph setup、discrete FrameIndex state-delta MRQ hash、runtime playback MRQ hash、Sequencer parameter MRQ hash 与 playback render-budget manifest 正向证据；下一步补 transform curve materialization、私有授权 FBX/Alembic ingest、Data Channel runtime receipt 或 true beauty/debug render-layer/AOV output。
9. 私有安装或评估 Odyssey，输出 topology report，不提交插件或样本资产。
10. 再决定是否导入 Epic Niagara Examples Pack、Game Animation Sample 或采购一个商业 benchmark 包。
