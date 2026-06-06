# 成熟 UE5 动画产线 Casebook 与本地 VFX 落地判定

日期：2026-06-06

本文件继续深挖“市面成熟 UE5 动漫/动画生产线”，重点不是罗列案例，而是把每个案例拆成可验证的生产段、可复用方法、不可误写边界，以及 `amara_local` 下一步可以本地复现的 VFX gate。结论先行：**能直接复利的是 shot factory、2D/3D hybrid FX layer、MRQ/MRG render manifest、Data Channel impact、cache/flipbook policy；不能直接复利的是大厂资产、整季级角色表演系统、完整引擎级 final-frame 质量。**

## 证据等级更新

| 案例 | 公开证据强度 | 实际证明的生产段 | 对本项目最有价值的模式 | 不应误写成 |
| --- | --- | --- | --- | --- |
| `Gundam: Requiem for Vengeance` | A | UE5 制作的 6 集、每集约 30 分钟全球发行 anime series；SAFEHOUSE co-production | “最终剧集级 UE5 可行”的强证据，尤其适合机甲、战场、爆炸、烟尘、镜头运动的参考拆解 | 不证明 toon/cel-shading；不证明低成本；不证明资产/工程可获得 |
| `Secret Level: Unreal Tournament` / Blur | A | 15 分钟 broadcast episode；layout、animation、lighting、rendering in engine；约 50 人团队 | 大量 shot throughput、MetaHuman/custom rig 合并、实时 review、最终帧从 engine 出 | 不适合一人复刻整体质量；不能把 70 shots/week 直接套到小团队 |
| `War Is Over!` / Weta FX + ElectroLeague | A | UE5 完成高质量 11 分钟 stylized short，214 shots、222 assets；拿下 Best Animated Short | Blueprint metadata、Movie/Environment/Scenario/Shot 分层、painterly lighting/shading、并行 shot 工作 | 不证明低成本或一人可完成；不等于所有 stylized post 都可自动化 |
| `Max & the Midknights` | A/B | UE5 风格化连续剧集，整季共享 CG world、虚拟摄影、模块化城镇和手工质感 VFX | 整季资产复用、手工质感 FX 的 library 化、world-first shot factory | 不等于 anime cel-shading；不提供可复制资产 |
| `KPop Demon Hunters` | A/B | UE 用于 mature layout/previs：Maya rig、USD round trip、Control Rig、多角色、crowd proxy、体积/灯光预览 | 预演/布局层的强证据；render authority 必须标注为 preview/layout | 不证明最终帧由 UE 渲染 |
| A-COM Animation Sample | A | 官方样本覆盖 master edit、rigging、animation、lighting、VFX、rendering；FX 混合 Niagara 与 Image Plate/2D FX | 最适合私有拆解 shot hierarchy、2D/3D FX layer、render preset、manifest callback | 样本资产不是 project-owned，不可公开复制 |
| `Spice Frontier` | A/B | UE 中做 80s-cartoon 2D look，并把动画资产复用到 UEFN/Fortnite island | 2D look 在 3D engine 中可持续迭代；资产跨媒体复利 | 不证明国漫动作 VFX；不证明 final quality 等于大厂剧集 |
| `BellyFant` | A/B | 4 人小团队 UE5 网络短内容；公开提到一人可 8-10 shots/day | 小团队/一人镜头工厂的真实参考：简单角色、短镜头、实时 review | 不证明复杂角色、动作国漫、Niagara hero FX 可同速完成 |
| `Daughter of the Inner Stars` | A/B | 小团队 50 分钟体验；MetaHuman + UE + performance capture + 轻量 AI stylization | stylized digital human 的可行流程：MetaHuman 定制、mocap cleanup in-engine、轻 post stylization | AI pass 不应进入 deterministic render regression，除非模型/seed/版本可锁定 |

## 对本地 VFX 复现的判定

### P0 可以继续本地落地

1. **2D/3D hybrid FX layer**

   A-COM、Spice Frontier、Yuki 7 都指向同一个事实：动漫感不是全部靠 Niagara，很多关键效果来自 2D planes、image plates、flipbooks、paintover-style cards 和后期层。S13 已经证明 `fx_manga_focus_burst_v1` 可以落成 project-owned debug 2D layer 并绑定 shot；S16 已把它接到 MRQ request gate 但 PIE executor no-output；S17 已通过 command-line executor 输出非黑 PNG/hash；S19 已把 focus burst 与 sword slash 两张 project-owned debug 2D card 同帧输出为非黑 PNG/hash。

   本地下一步：把 S17/S19 的 debug-layer nonblack gate 扩展为 project-owned texture/flipbook、`beauty.png` + `debug_layer.png` + `manifest.json`，并接 Data Channel impact。

2. **MRG/MRQ render manifest**

   Secret Level、War Is Over、Armored Saurus 都说明成熟产线绕不开 render 层管理、批渲染、依赖追踪和 shot metadata。`amara_local` 的优势不是“更会渲染”，而是把 render authority、source/license、cache、output hash 写进 manifest。

   本地下一步：S17 已从 `-ExecutePythonScript` async PIE executor 改成 command-line `MoviePipelinePythonHostExecutor`，并产出 1 张 nonblack PNG、SHA-256 hash、像素统计和 visibility diagnostics；S19 已复用该执行路径产出 two-card debug 2D FX PNG/hash。新的退出条件是 render budget、debug/beauty 分层、project-owned texture/flipbook，以及复用到 Data Channel 或 visible authored Niagara。

3. **Data Channel impact 聚合**

   动作国漫常见命中、脚步、碎石、火花、冲击波都适合 event payload 驱动。Niagara Examples 的 impact/Data Channel 模式和本地 `ndc_toon_impact_v1` fixture 已经足够形成实现 gate。

   本地下一步：先写 `NDC_ToonImpact` listener placeholder 的 UE probe，验证 payload schema、spawn policy、debug actor、sequence binding，不要求最终美术。

4. **轻量化 FX library**

   BellyFant 的小团队证据说明，真正的一人复利来自短镜头吞吐和资产固定格式，不是追大厂 hero shot。对本项目，应该把速度线、集中线、刀光 smear、命中 flash、烟尘 card、aura loop 做成 20 个 AssetPrimitive，每个有参数 schema、preview map、render hash。

   本地下一步：先扩展 `fx_manga_focus_burst_v1` 和 `fx_sword_slash_arc_v1` 的 2D card/flipbook 版本，不急着做复杂 GPU Simulation Stage。

### P1 等 S11/S16 后落地

1. **project-owned visible Niagara**

   Secret Level、War Is Over、Max 都证明高质量 UE final/pseudo-final 需要强 asset 和 shot discipline，但当前本机 S11 仍被 MSVC toolchain 阻塞。S10 的 project-owned Niagara 还只是 asset shell，不能用于 final VFX claim。

   退出条件：S11 wrapper 编译通过，`NiagaraSystem` 内确有 project-owned emitter handle，editor/D3D12 preview 中可见，并能被 S16/S17 render gate 输出。

2. **Sim Cache / Flipbook Baker**

   Sim Cache、Flipbook Baker 是重 FX 可重复性的正确路线，但它们必须有可见 authored source。当前对 template-derived asset 只有 one-frame immediate Sim Cache 证据，对 project-owned FX 没有 populated multi-frame cache。

   退出条件：project-owned visible Niagara 先通过，再记录 cache source hash、frame range、seed、user parameters、output cache path、render hash。

3. **MetaHuman/stylized character pipeline**

   Daughter 和 Secret Level 给出 MetaHuman/custom rig/mocap cleanup 的强信号，但这是角色产线，不是当前 VFX 最短路径。它可作为 `amara_local` 后续动作/表演输入层，不应挤占 S16/S17 render gate。

   退出条件：有 clean-room 或私有授权角色、动作片段、socket/notify event manifest，再让 VFX 跟随。

### P2 只做私有 benchmark 或后续 spike

1. **A-COM / Niagara Examples / Game Animation Sample 私有拆解**

   这些样本对工程拓扑和命名极有价值，但资产和 `.uasset` 不进入公开包。只抽象 pattern：目录、shot naming、FX layer naming、render preset、DataAsset/manifest 字段。

2. **Daughter 式 AI-assisted stylization**

   适合风格探索，但不适合现在纳入 deterministic regression。除非模型、版本、seed、input frame hash、post blend opacity 全部可记录，否则只做私有 visual benchmark。

3. **War Is Over / Secret Level 级 final-frame quality**

   可以参考分层和批量 shot 管理，但它们代表大团队资产/灯光/角色系统，不是 `amara_local` Phase T0/T1 的 DoD。

## 新的本地 Gate 建议

| Gate | 目标 | 依赖 | 成功证据 | 失败也要记录 |
| --- | --- | --- | --- | --- |
| S17 `mrq_commandline_preview_hash` | 修正 S16 no-output，并验证 command-line nonblack debug-layer output | S13, S16, UE-MRQ-CLI | 已有 `output_file_count > 0`、sha256、executor path、nonblack pixel stats、camera/material/map diagnostics | final toon quality、beauty/debug 分层、project-owned Niagara 仍未证明 |
| S18 `ndc_toon_impact_listener_probe` | 验证 Data Channel impact 事件可以成为动作 VFX 聚合入口 | `ndc_toon_impact_v1` fixture | listener asset/proxy、payload schema、shot frame binding、debug manifest | Python API 不暴露、listener 未实例化、无法绑定 Sequencer |
| S19 `two_card_fx_library_probe` | 把 focus burst + sword slash 变成可复利 2D card/flipbook primitive | S13, S17 | 已有 `two_card_nonblack_render_frame`、1 张 PNG、sha256、cyan/magenta color-region pixel stats、sequence/camera diagnostics | final toon quality、texture/flipbook、Odyssey parity、project-owned Niagara 仍未证明 |
| S20 `private_sample_topology_report` | 私有拆解 A-COM 或 Niagara Examples，不提交资产 | 私有样本路径 | topology markdown/json：master edit、shot naming、FX layers、render presets | license 未确认、样本缺失、路径不可访问 |

## 对路线的修正

1. **S17/S19 首帧可见性已修，下一步才做更多美术 primitive。** 现在已有 command-line nonblack debug-layer 和 two-card evidence；新增 primitive 必须复用同样的 PNG/hash、像素统计和 manifest 证据。
2. **把 hybrid 2D layer 作为动漫 VFX 主线之一。** 这比纯 Niagara hero FX 更容易一人复利，也更贴近 A-COM、Spice Frontier、Yuki 7 的公开模式。
3. **把 project-owned Niagara 降为 S11/S15 后置项。** 工具链未修前，继续堆 Niagara research 会重复停在 asset shell。
4. **把大厂案例拆成 pattern，不拆资产。** War Is Over/Secret Level/Gundam 的价值是 production topology、render governance、review cadence 和 VFX 分类，不是让本地复刻其美术上限。
5. **一人可复利的真目标是“短镜头吞吐 + 可审计资产库”。** BellyFant 证明小团队 UE5 workflow 有现实性；对 `amara_local`，这应转化为 20 个 high-frequency primitives + manifest + render hash，而不是追整季自动化。
