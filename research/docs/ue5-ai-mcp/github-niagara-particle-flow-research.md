# GitHub Niagara 粒子流动效研究报告

更新时间：2026-06-03

## 目标

为当前 UE5.8 虚拟制片 PoC 汇总 GitHub 上可参考的 Niagara 粒子流、AI 辅助 UE 编辑器、以及自然语言 VFX 方案。重点不是直接复用外部项目，而是提炼可落地到当前 MCP 工作流的方案边界。

当前项目约束：

- 不依赖 PCG 生成城市或复杂场景。
- 不把蓝图图表自动编写作为主要路径。
- 不假设 MCP 能识别模型语义、风格、比例、构图好坏。
- 所有 AI 写入资产限制在 `/Game/AI_Drafts/`。
- 优先做可验证的 Sequencer + Niagara 草稿镜头，再做复杂扩展。

## 结论摘要

没有发现明确的“Codex 已完成 UE5 Niagara 粒子流动效设计”的成熟仓库。现有可参考项目大致分为三类：

1. AI/UE 控制层：说明外部 agent 通过 MCP、命令计划或编辑器工具控制 UE 是可行方向。
2. AI/Niagara 生成层：说明自然语言到 Niagara 参数或系统结构可以做，但目前更适合作为参数建议器，不宜直接相信它自动生成稳定资产。
3. Niagara 粒子流参考层：SPH、Boids、Morphing、Smoke Portal、Vector Field 等项目可作为视觉与技术参考。

对当前 PoC 的推荐路径是：不先接外部插件，不先做 PCG/蓝图自动化；使用 UE5.8 自带 MCP toolset 创建一个 5 秒草稿镜头，先在 `/Game/AI_Drafts/` 做 camera push-in + 漫画冲击粒子流，再用截图和资产存在性验证闭环。

## AI/UE 控制层参考

| 仓库 | 作用 | 对当前项目的价值 | 风险 |
| --- | --- | --- | --- |
| [tumourlove/monolith](https://github.com/tumourlove/monolith) | UE5.7 MCP 插件，描述中包含 Blueprints、Materials、Niagara、Animation、Mesh 等 25 个 namespace、1,387 actions | 证明“AI agent -> MCP -> UE 编辑器能力”的大范围工具化方向可行，可参考 Niagara/反射/风险提示能力设计 | 不是 UE5.8 官方 MCP；功能多但引入复杂度高 |
| [RonildoBraga/unreal-mcp](https://github.com/RonildoBraga/unreal-mcp) | UE5.7 MCP server，支持 Codex/Cursor/Claude/Windsurf 自然语言驱动 UE | 可参考 Codex 接 UE 的工程组织、viewport 截图、Content Browser 操作 | Niagara 专项能力不强；需要评估和 UE5.8 官方 MCP 的重叠 |
| [SaySubr/CodexBlueprintTools](https://github.com/SaySubr/CodexBlueprintTools) | 通过 C++ commandlet 和 JSON plans 自动编辑 Blueprint graph | 其“可审计 JSON plan”理念适合我们后续生成 UE 操作计划 | 蓝图自动化本身仍然不稳定，不建议作为当前 PoC 主路径 |

判断：这些项目适合做工具链研究，不适合作为当前镜头产出的依赖。当前应继续用 UE5.8 已验证的官方 MCP toolsets。

## AI/Niagara 生成层参考

| 仓库 | 作用 | 可借鉴点 | 风险 |
| --- | --- | --- | --- |
| [andrehrferreira/AINiagara](https://github.com/andrehrferreira/AINiagara) | UE5 插件，用 Gemini API 通过自然语言生成 Niagara/Cascade 粒子系统 | 可参考“自然语言 -> VFX DSL/参数/系统结构”的表达方式；适合作为提示词到参数表的设计参考 | 不是 Codex；自动生成系统稳定性需要验证；不应直接替代人工检查 |
| [Immersalab/AINiagaraFXPlugin](https://github.com/Immersalab/AINiagaraFXPlugin) | AI 实时修改 Niagara 参数，支持自然语言和 Blueprint 集成 | 可参考“参数调优层”，例如强度、颜色、生命周期、速度、发射率 | 仍涉及 Blueprint 集成；不解决资产语义识别和构图判断 |

判断：AI/Niagara 方向适合先落成“参数建议器”和“可审计配置”，而不是让 AI 从零自由生成复杂 Niagara graph。

## Niagara 粒子流参考

| 仓库 | 技术方向 | 对漫画冲击粒子流的启发 |
| --- | --- | --- |
| [mushe/NiagaraFluid](https://github.com/mushe/NiagaraFluid) | UE5 Niagara GPU simulation stage，SPH 流体和水渲染 | 可参考粒子互相影响、液态聚散、GPU simulation stage 思路 |
| [CheapMeow/UE5-NiagaraSPH](https://github.com/CheapMeow/UE5-NiagaraSPH) | Niagara System + Neighbor Grid 3D + Screen Space Fluid Rendering | 可参考邻域网格、粒子密度、屏幕空间流体表现 |
| [Shadertech/UE5NiagaraComputeShaderIntegration](https://github.com/Shadertech/UE5NiagaraComputeShaderIntegration) | Niagara + Compute Shader，Boids 示例 | 可参考群体流动、方向一致性、避让、聚合等“粒子流”行为 |
| [MatinEsmaeili00/UE5-Niagara-ParticleMorphingSystem](https://github.com/MatinEsmaeili00/UE5-Niagara-ParticleMorphingSystem) | UE5 Niagara 实时粒子 morph | 适合漫画冲击中的“粒子聚成形状/从形状炸开” |
| [Adarsh-Mudamparambath/Niagara-SmokePortal-UE5](https://github.com/Adarsh-Mudamparambath/Niagara-SmokePortal-UE5) | Niagara Fluids 烟雾传送门 | 可参考旋涡、烟雾层次、背景冲击氛围 |
| [DevDingDangDong/MaaassParticle](https://github.com/DevDingDangDong/MaaassParticle) | 通过 Niagara 渲染大规模 crowd/粒子实体 | 可参考大规模粒子管理和状态控制，但和本 PoC 镜头目标关系较远 |
| [OlafHaag/VectorFields](https://github.com/OlafHaag/VectorFields) | 生成 Unreal/Unity 可用的 vector fields 和 flow maps | 可参考离线生成 flow map 或 vector field，驱动粒子按漫画速度线方向流动 |
| [BeLeap/Niagara_Fluid](https://github.com/BeLeap/Niagara_Fluid) | UE5 Niagara 粒子流体模拟 | 可作为 SPH/流体方向的补充参考 |

判断：当前 PoC 不需要完整 SPH 或 Compute Shader。更实用的是把这些项目拆成可控视觉元素：方向场、速度线、burst、curl noise、morph、烟雾层次。

## 对当前 UE5.8 PoC 的推荐方案

### 第一阶段：可验证草稿镜头

目标资产：

```text
/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s
/Game/AI_Drafts/Niagara/NS_AI_MangaImpact
/Game/AI_Drafts/Reports/
```

镜头设计：

- 使用当前已加载的 `/Game/Levels/MetaHumanSample`。
- 不覆盖 `MetaHumanSample_Sequence`。
- 绑定或参考现有 `BP_Ada_C_1`、`Cam_Mid`、`Cam_Near`、`Cam_Moving`。
- 5 秒 camera push-in。
- 背景或角色侧后方放置一个漫画冲击粒子流 Niagara 系统。

粒子设计：

- 粒子方向：从角色侧后方或画面边缘向中心收束。
- 形态：速度线 + 墨迹 burst + 轻微烟雾/能量拖尾。
- 参数：`Intensity`、`FlowDirection`、`BurstCount`、`Lifetime`、`ColorA`、`ColorB`、`CurlNoiseScale`。
- 初版不做复杂 SPH、PCG、蓝图图表自动化。

验证：

- `AssetTools.exists` 确认草稿资产存在。
- `SceneTools.find_actors` 确认草稿 Niagara actor 或 component 存在。
- `SequencerTools` 确认 sequence 范围约 5 秒，存在 camera binding。
- `SlateInspector` 或 `EditorAppToolset.CaptureEditorImage` 输出截图。
- 需要渲染时先做低成本 preview，不做正式 MRQ 大渲染。

### 第二阶段：参数化和提示词接口

参考 AINiagara 的思路，但不直接装插件：

```json
{
  "effect": "manga_impact_flow",
  "duration_seconds": 5,
  "composition": "half-body metahuman push-in",
  "particle_behavior": {
    "flow": "edge_to_center",
    "burst": "ink_radial",
    "motion": "curl_noise_trails"
  },
  "controls": {
    "intensity": 0.8,
    "burst_count": 180,
    "lifetime": 1.2,
    "color_a": "black",
    "color_b": "cyan"
  }
}
```

后续 Codex/MCP 只负责把这类结构化配置映射为 UE 操作，不让自然语言直接自由写复杂资产。

### 第三阶段：可选高级效果

按价值和风险排序：

1. Vector field / flow map：低风险，适合速度线和风场。
2. Morphing：中风险，适合粒子聚散成漫画符号或能量形状。
3. Boids / compute shader：高风险，适合群体流动，但当前 PoC 不需要。
4. SPH / Niagara Fluids：高风险，适合水/烟/流体，但调试成本高。

## 当前问题是否被解决

| 问题 | 当前状态 | 建议 |
| --- | --- | --- |
| PCG 不好用 | 未解决 | 本 PoC 避开 PCG，不做自动城市生成 |
| 蓝图自动编写经常出问题 | 未解决 | 不把蓝图 graph 作为主路径；只参考 JSON plan 思路 |
| AI 频繁提示人工，反而不如手动 | 部分可缓解 | AI 只做重复、可验证、结构化操作；构图和审美保留人工确认 |
| MCP 不知道模型是什么样 | 未解决 | 不依赖语义识别；只根据资产名、actor、transform、截图做弱验证 |
| 自动摆放城市/复杂场景不可靠 | 未解决 | 先做单镜头、单角色、单 Niagara 系统，避免复杂场景生成 |
| 粒子流动效是否可推进 | 可推进 | 用可控参数 + 截图验证，不追求一次到位生成复杂 VFX |

## 后续跟进清单

1. 对当前 UE5.8 MCP 读取 `NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem` 输入 schema。
2. 在 `/Game/AI_Drafts/Niagara/` 创建最小 `NS_AI_MangaImpact`。
3. 读取 system schema/topology，再逐步添加 emitter/module/renderer。
4. 创建或复用草稿 actor，把 Niagara 放在 Ada 侧后方。
5. 创建 `/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s`，只绑定草稿 camera/effect，不改原 sample sequence。
6. 截图保存到草稿报告目录。
7. 根据截图人工判断画面方向，再进入参数调优。

## 参考仓库元数据快照

| 仓库 | Stars | License | 主要语言 | 最近更新 |
| --- | ---: | --- | --- | --- |
| tumourlove/monolith | 144 | MIT | C++ | 2026-06-03 |
| RonildoBraga/unreal-mcp | 1 | MIT | C++ | 2026-06-03 |
| SaySubr/CodexBlueprintTools | 0 | 未声明 | C++ | 2026-06-02 |
| andrehrferreira/AINiagara | 5 | 未声明 | C++ | 2026-04-07 |
| Immersalab/AINiagaraFXPlugin | 3 | 未声明 | C++ | 2026-05-12 |
| mushe/NiagaraFluid | 143 | MIT | 未标明 | 2026-05-18 |
| CheapMeow/UE5-NiagaraSPH | 14 | MIT | 未标明 | 2026-04-20 |
| Shadertech/UE5NiagaraComputeShaderIntegration | 67 | MIT | C++ | 2026-04-20 |
| MatinEsmaeili00/UE5-Niagara-ParticleMorphingSystem | 1 | MIT | 未标明 | 2026-02-05 |
| Adarsh-Mudamparambath/Niagara-SmokePortal-UE5 | 0 | 未声明 | 未标明 | 2025-07-29 |
| DevDingDangDong/MaaassParticle | 35 | MIT | C++ | 2026-04-09 |
| OlafHaag/VectorFields | 155 | MIT | Python | 2026-05-22 |
| BeLeap/Niagara_Fluid | 7 | 未声明 | 未标明 | 2024-11-28 |
