# Codex + UE5.8 影视生产可行性方案（Opus 评审提交版）

日期：2026-06-03
版本：v2 深度梳理版
适用范围：UE5.8 MetaHumans PoC 副本、Niagara 粒子流动效、Sequencer 草稿镜头、资产智能层、MCP 受控执行链路。

## 一句话结论

Codex + UE5.8 MCP 具备进入影视生产试点的条件，但前提是把目标从“AI 自然语言一键生成城市、蓝图、镜头”改成“AI 在受控边界内完成可审计、可复盘、可人工接手精修的重复生产任务”。

当前不应承诺：

- AI 自动理解模型长什么样。
- AI 自由生成可用城市或复杂 PCG 场景。
- AI 自由编写 production Blueprint graph。
- AI 一次生成最终可交付影视镜头。

当前可以承诺并验证：

- Codex 生成结构化镜头计划、VFX 参数表和 UE 操作 manifest。
- UE 写操作限定在 `/Game/AI_Drafts/`。
- 先 dry-run，再显式 execute。
- 每次操作输出资产路径、工具调用、截图、失败点和人工 review 项。
- Niagara/Sequencer 先走模板和参数化，不走自由图表生成。
- 资产选择依赖资产智能层，而不是让 MCP 自己“看懂模型”。

因此，这条路线不是玩具的关键不在模型能力，而在生产控制层：资产智能、模板、执行审计、截图验证、回滚和人工批准点。

## 当前证据

### 本地 UE5.8/MCP 状态

- UE5.8 安装目录：`G:\SteamLibrary\UE_5.8`
- PoC 项目副本：`D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`
- 原始项目保护：`D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject` 不直接修改
- MCP endpoint：`http://127.0.0.1:8586/mcp`
- MCP protocol：`2025-11-25`
- 当前关卡：`/Game/Levels/MetaHumanSample`
- Phase 0 盘点：51 actors、727 assets
- 已验证 toolset：Asset、Scene、Actor、EditorApp、SlateInspector、Sequencer、Niagara System、Niagara Component

### 本地交付物

- GitHub/Niagara 调研：`amara-research/docs/ue5-ai-mcp/github-niagara-particle-flow-research.md`
- Phase 0 只读盘点脚本：`amara-research/scripts/Invoke-Ue58McpPhase0Inventory.ps1`
- Phase 0 盘点报告：`amara-research/docs/ue5-ai-mcp/reports/metahumans-phase0.json`
- UE tool schema 摘要：`amara-research/docs/ue5-ai-mcp/reports/phase1-tool-schema-snippets.json`
- Phase 1 设计：`docs/superpowers/specs/2026-06-03-ue58-virtual-production-phase1-design.md`
- Phase 1 实施计划：`docs/superpowers/plans/2026-06-03-ue58-virtual-production-phase1-implementation-plan.md`

### 已修正问题

- `AssetTools.find_assets` 的 `name` 是子串过滤，不是 glob。盘点脚本已从 `name="*"` 改为 `name=""`，避免资产数量被误判为 0。
- 已添加回归测试：`tests/integration/test_ue58_phase0_inventory_script.py`
- 本地 git 已初始化，研究基线和 Phase 1 设计已提交。

### 尚未完成的关键证据

Phase 1 还没有完成到“工业可行”的证据闭环。下一步必须产生：

- `phase1-draft.latest.json` manifest。
- `/Game/AI_Drafts/` 安全写入证据。
- Sequencer/Niagara 草稿资产存在性证据，或明确的 MCP blocker。
- 至少一张 editor viewport 或 Sequencer 截图。

没有截图和 manifest，不能宣称 Phase 1 成功。

## 生产可行性的定义

本项目的“生产可行”不是指 AI 自动完成最终画面，而是指它能进入真实影视项目的辅助生产链，并满足以下硬条件：

| 维度 | 可行标准 | 当前状态 |
| --- | --- | --- |
| 可控范围 | 所有 AI 写入只在 `/Game/AI_Drafts/`，不改原始 sample 和 production asset | 设计完成，执行待验证 |
| 可审计 | 每次操作有 plan、tool call、参数、结果、截图、manifest | 设计完成，driver 待实现 |
| 可复盘 | 同一输入、模板、seed 能复现或解释差异 | Phase 1 待验证 |
| 可回滚 | 删除 draft folder 或回滚提交即可恢复 | 设计完成 |
| 可人工接手 | 输出资产和报告能让美术/TD 继续精修 | 需用 Phase 1 截图验证 |
| 失败可定位 | 失败能定位到具体工具、资产、参数，不是黑箱 | 部分具备 |
| 人工成本下降 | 人做审美和选择，AI 做重复检索、命名、摆放、报告 | 待 3 镜头试点评估 |

如果上述条件不满足，即使画面看起来能跑，也只能算 demo，不能算生产方案。

## 三个核心问题的解决方式

### 1. PCG 无法用：不是靠提示词解决，而是降级为 recipe 系统

真实状态：未被 AI 解决。

PCG 本身在 UE 中是成熟方向，官方文档把 PCG 定位为用于创建程序化内容和工具的框架，并支持从资产工具到世界级内容的构建。但这不等于 Codex 能直接生成可用城市。PCG 的工业价值来自人类 TD 定义规则、输入资产、属性、约束和调试视图，而不是来自自然语言自由发挥。

当前风险：

- AI 不知道哪些 mesh 是楼、窗、路、灯牌、室内道具。
- AI 不理解资产风格、比例、年代、叙事功能。
- AI 没有 layout grammar 时，只能做坐标摆放。
- AI 无法可靠判断遮挡、穿插、尺度错误、构图失败。
- 没有 seed、manifest 和截图时，PCG 结果不可复现。

生产解法：

- 不让 Codex 直接“生成城市”。
- 建立 `PCGRecipe` 数据结构，由 TD 编写规则和约束。
- Codex 只负责选择 recipe、填写参数、生成变体、输出 manifest。
- PCG 只先用于 background dressing、道具变化、远景层次，不承担主镜头构图。
- 每个 recipe 必须有 seed、输入资产集合、空间约束、镜头约束、截图、失败判据。

最小 schema：

```json
{
  "recipe_id": "street_background_v001",
  "allowed_assets": ["building.modern", "prop.sign", "street.light"],
  "seed": 42117,
  "camera_safe_zone": {"min_screen_percent": 0.0, "max_screen_percent": 0.35},
  "forbidden_zones": ["hero_character", "camera_path"],
  "validation": ["no_intersection", "bounds_in_frame", "density_limit"],
  "output_scope": "/Game/AI_Drafts/PCG/"
}
```

Opus 需要评审的问题：

- PCG recipe 是否足以覆盖影视背景层需求？
- 何时才允许从 background dressing 升级到 midground layout？
- 是否需要独立 TD 维护 recipe 库，而不是让 Codex 生成规则？

### 2. 蓝图编写经常出问题：自由 graph 自动化必须降级

真实状态：未被 AI 解决。

UE Blueprint 是节点图表、类型系统、组件、变量、Construction Script、Event Graph 和编译状态的组合。官方文档也把 Blueprints 描述为基于节点接口的视觉脚本系统，而不是文本脚本。让 LLM 自由改 production graph，风险比收益高。

当前风险：

- graph 错误不容易用文本 diff 审查。
- 节点、pin、隐式上下文、依赖资产和编译状态都会影响结果。
- 自动修复容易引入连锁错误。
- 影视项目中的 Blueprint 往往是 production asset，误改成本高。

生产解法：

允许三类蓝图工作：

| 类型 | 是否允许 | 说明 |
| --- | --- | --- |
| 只读审计 | 允许 | 列出变量、组件、依赖、编译状态、可编辑参数 |
| 模板实例化 | 允许 | 复制已验证 Blueprint template，只改 exposed variables |
| JSON plan + commandlet | 条件允许 | 仅限少量已白名单节点，执行后必须 compile/report |
| 自由 graph 生成 | 禁止 | 不进入 Phase 1/2 生产试点 |

推荐路径：

- 影视镜头优先用 Sequencer、Niagara、Level actor、DataAsset、Material Instance 参数。
- Blueprint 作为“封装好的工具模板”，不是 AI 自由创作对象。
- 如果必须改 graph，需要 C++ commandlet 或 Editor Utility 做强类型约束。

验收标准：

- 每次蓝图写操作必须有 dry-run、compile result、rollback path。
- 不修改非 AI draft 蓝图。
- 失败必须定位到具体变量、节点或编译错误。
- 不允许“再试一次直到能跑”的黑箱修复方式。

### 3. MCP 不识别模型是什么样：必须建设资产智能层

真实状态：未被 AI 解决。

MCP 可以读取资产名、路径、类型、bounds、transform、依赖、截图和 tool schema；它不能稳定理解一个 mesh 在视觉上是“现代高楼”“破旧灯箱”“赛博朋克招牌”还是“适合主镜头的 hero prop”。

生产解法：

建设资产智能层，让 Codex 基于可审查数据做选择：

- Asset Registry：资产路径、类型、尺寸、bounds、依赖、LOD、材质、collision、skeleton。
- Visual Capture：thumbnail、turntable、多视角截图。
- Human Tags：美术/TD 标签，例如 `building.modern`, `street.prop`, `hero.safe`, `background.only`。
- Quality Flags：`approved`, `needs_review`, `broken`, `do_not_use`, `background_only`。
- Vision Assist：视觉模型只做候选标签，不做最终真相。
- Shot Context：镜头需要的风格、尺度、可见性、遮挡和构图要求。

最小资产记录：

```json
{
  "asset_path": "/Game/City/Props/SM_NeonSign_A",
  "type": "StaticMesh",
  "bounds_cm": {"x": 240, "y": 40, "z": 120},
  "tags": ["prop.sign", "style.neon", "background.only"],
  "approved_use": ["background", "midground"],
  "visual_refs": [
    "reports/assets/SM_NeonSign_A_front.png",
    "reports/assets/SM_NeonSign_A_turntable_08.png"
  ],
  "risk": "safe"
}
```

资产推荐验收：

- Codex 推荐资产必须解释依据：标签、截图、bounds、用途、风险。
- 没有截图和标签的资产不能用于主镜头自动摆放。
- 自动摆放后必须输出 transform、bounds、可见性和截图。
- 人工能快速接受、拒绝或改标签。

## 生产架构

### Layer 1：资产智能层

职责：解决“AI 不知道模型是什么”的根因。

输入：

- MCP/Editor 扫描得到的资产列表。
- UE asset metadata、bounds、依赖、类型。
- 自动截图或 thumbnail。
- 人工标签和质量标记。

输出：

- 可检索 asset catalog。
- 镜头候选资产列表。
- 资产使用解释。
- do-not-use 和 background-only 限制。

通过标准：

- 首批 30-100 个关键资产可被标签化。
- 给定“现代街道背景道具”，能返回带截图和理由的候选资产。
- 人工接受率达到可评估水平，目标首轮不低于 60%。

### Layer 2：镜头意图与操作计划层

职责：把自然语言目标变成可审计操作计划。

自然语言不能直接写 UE。它必须先转成 plan：

```json
{
  "shot_id": "SHOT_AI_MANGA_IMPACT_001",
  "duration_seconds": 5,
  "host_level": "/Game/Levels/MetaHumanSample",
  "protected_assets": ["MetaHumanSample_Sequence"],
  "write_scope": "/Game/AI_Drafts/",
  "operations": [
    {
      "type": "create_sequence",
      "path": "/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s",
      "verify": ["asset_exists", "playback_range_5s"]
    },
    {
      "type": "create_niagara_from_template",
      "path": "/Game/AI_Drafts/Niagara/NS_AI_MangaImpact",
      "verify": ["asset_exists", "compile_or_blocker_reported"]
    },
    {
      "type": "capture_editor_screenshot",
      "path": "amara-research/docs/ue5-ai-mcp/reports/phase1-screenshot.png",
      "verify": ["file_exists"]
    }
  ],
  "requires_human_review": ["composition", "fx_readability"]
}
```

通过标准：

- 没有 plan 不执行写操作。
- plan 中每个操作都有目标、路径、风险、验证项。
- 计划内所有写入路径必须以 `/Game/AI_Drafts/` 开头。

### Layer 3：UE 执行层

职责：把 plan 映射为稳定的 UE 操作。

优先顺序：

1. UE5.8 MCP toolset：Asset、Scene、Actor、Sequencer、Niagara、EditorApp、SlateInspector。
2. 项目内 PowerShell/Python driver：处理 initialize、session、SSE、dry-run、execute、manifest。
3. UE Python/commandlet：处理批量、强类型和可测试操作。
4. C++ Editor Utility/plugin：处理复杂 Blueprint graph 或长期工具链。
5. 手工操作：当视觉判断或工具稳定性明显更适合人工时，明确交给人。

当前 Phase 1 实施计划已经要求：

- 新增 `Invoke-Ue58McpPhase1Draft.ps1`。
- 默认 dry-run。
- `-Execute` 才能写入。
- 写路径断言 `/Game/AI_Drafts/`。
- 保护 `MetaHumanSample_Sequence`。
- 输出 `phase1-draft.latest.json`。

通过标准：

- dry-run report 能列出将执行的写操作。
- execute report 能列出实际执行结果。
- 失败时 report 记录具体 tool name、arguments、error。

### Layer 4：验证与回滚层

职责：证明结果可检查、可复盘、可回滚。

验证类型：

| 类型 | 检查内容 |
| --- | --- |
| Structural | 资产存在、路径正确、依赖可加载、sequence 范围正确、Niagara 可读 |
| Scene | actor 存在、folder/tag 正确、transform 合理、未改原资产 |
| Visual | viewport/Sequencer screenshot、低成本 preview render |
| Review | 人工确认构图、风格、可读性 |
| Regression | pytest、schema fixture、driver static safety |

回滚策略：

- 所有 AI 写入默认在 `/Game/AI_Drafts/`。
- 每轮写 manifest。
- 保存前检查 dirty assets。
- 正式资产只允许复制到 draft 后修改。
- 每个 checkpoint 可以删除 draft folder 或回滚 git 提交。

### Layer 5：人机协作层

职责：避免两个极端：

- AI 一直问人，反而不如手动。
- AI 自己乱做，留下不可控资产。

协作规则：

- AI 不问泛化开放问题，例如“你想怎么做？”
- AI 提供 A/B/C 选项，每项说明风险和验证方式。
- 人工批准点只放在高价值节点：写入资产、覆盖资产、正式渲染、进入 production asset。
- AI 负责重复劳动：盘点、检索、命名、初始参数、批量摆放、报告。
- 人负责审美判断：构图、表演、hero asset、风格一致性、最终渲染批准。

## Niagara 粒子流动效方案

GitHub 调研没有发现“Codex 已成熟完成 UE5 Niagara 粒子流设计”的可直接复用仓库。可借鉴项目分三类：

- AI/UE 控制层：MCP、命令计划、编辑器工具。
- AI/Niagara 生成层：自然语言到 VFX 参数或系统结构。
- Niagara 技术参考层：SPH、Boids、Morphing、Smoke Portal、Vector Field。

生产判断：

- 外部仓库只能作为设计参考，不作为当前 PoC 依赖。
- Phase 1 不做 SPH、复杂 compute shader、PCG 或自由 Blueprint。
- 先做可控视觉元素：速度线、墨迹 burst、curl noise 拖尾、简单烟雾层。

目标资产：

```text
/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s
/Game/AI_Drafts/Niagara/NS_AI_MangaImpact
/Game/AI_Drafts/Reports/
```

镜头目标：

- 使用 `/Game/Levels/MetaHumanSample`。
- 不覆盖 `MetaHumanSample_Sequence`。
- 参考现有 `BP_Ada_C_1`、`Cam_Mid`、`Cam_Near`、`Cam_Moving`。
- 5 秒 camera push-in。
- 在角色侧后方或画面边缘放置漫画冲击粒子流。

VFX 参数：

```json
{
  "effect": "manga_impact_flow",
  "duration_seconds": 5,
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
    "color_b": "cyan",
    "curl_noise_scale": 0.45
  }
}
```

验收：

- `AssetTools.exists` 确认草稿 sequence。
- `AssetTools.exists` 确认草稿 Niagara，或 report 记录 schema/blocker。
- `SceneTools.find_actors` 确认草稿 actor/component。
- `SequencerTools` 确认约 5 秒范围和 camera binding。
- `EditorAppToolset` 或 `SlateInspector` 输出截图。
- 人工 review 确认粒子方向、画面可读性、角色遮挡。

## 分阶段路线

### Phase 0：底座盘点（已完成）

目标：确认 UE5.8/MCP/MetaHumans PoC 可访问。

已完成：

- MCP handshake。
- 当前 level 读取。
- 51 actors、727 assets 盘点。
- tool schema 摘要。
- GitHub/Niagara 研究。
- Phase 1 设计和实施计划。

剩余：

- 无。Phase 0 可作为只读证据基线。

### Phase 1：单镜头可验证 PoC（当前优先级）

目标：不是做大场景，而是做一条可验收的 5 秒草稿镜头。

范围：

- `/Game/AI_Drafts/` folder checkpoint。
- 5 秒 Sequencer 草稿。
- 一个 Niagara manga impact flow 草稿或 blocker report。
- 一份 manifest。
- 一张截图。

硬性通过条件：

- 没有改原始 project 和 sample sequence。
- 所有写入路径在 `/Game/AI_Drafts/`。
- dry-run 和 execute report 都存在。
- 截图存在。
- 失败点可定位。

停止条件：

- 无法稳定连接 MCP。
- `/Game/AI_Drafts/` folder 写入都无法完成。
- 写入工具无法返回可解释错误。
- 无法产生任何截图或可视化证据。

### Phase 2：资产智能层 MVP

目标：解决模型识别问题。

范围：

- 扫描 `/Game` asset metadata。
- 生成或采集 30-100 个关键资产截图。
- 人工标签和 quality flags。
- Codex 基于标签推荐候选资产。

硬性通过条件：

- 每个推荐资产有截图、bounds、tags、理由。
- 人工能快速接受/拒绝。
- 候选资产人工接受率达到可评估水平，首轮目标不低于 60%。

停止条件：

- 资产截图无法自动或半自动采集。
- 标签体系无法显著改善候选质量。
- 人工修正成本高于手动找资产。

### Phase 3：模板化生产工具

目标：解决 Niagara/Sequencer/Blueprint/PCG 不稳定。

范围：

- Niagara preset templates：速度线、墨迹爆发、烟雾层、能量拖尾。
- Sequencer shot templates：push-in、orbit、reveal、impact cut。
- Blueprint templates：只改 exposed variables。
- PCG recipes：只由 TD 定义规则，Codex 填参数。

硬性通过条件：

- Codex 能从模板生成变体。
- 每个变体有参数 JSON、截图、回滚路径。
- 不需要 Codex 自由编写 Blueprint graph。

停止条件：

- 模板化后仍大量依赖人工修 UE 错误。
- Niagara 参数变体无法稳定产生可检查画面。
- Blueprint template 实例化不能稳定 compile。

### Phase 4：3 镜头生产试点

目标：证明不是玩具。

试点任务：

- 3 个镜头，每个 5-10 秒。
- 每个镜头至少包含角色、镜头运动、一个 Niagara effect、一个环境 dressing pass。
- 每个镜头有 plan、manifest、截图、preview render、人工 review notes。

通过条件：

- 80% 以上重复操作由 Codex 完成。
- 人工主要做选择和审美，不做大量重复摆放。
- 失败可复盘。
- 结果能进入人工继续精修。

停止条件：

- 人工修复时间超过手动制作。
- report 不能解释失败。
- 预览画面不能稳定复现。
- 产出只适合 demo，无法进入人工精修。

## 生产指标

建议 Opus 用以下指标评审，而不是只看单次画面是否好看：

| 指标 | Phase 1 目标 | Phase 4 目标 |
| --- | ---: | ---: |
| MCP dry-run 成功率 | 100% | 100% |
| draft-only 写入合规率 | 100% | 100% |
| manifest 覆盖率 | 100% | 100% |
| 截图/preview 证据覆盖率 | 100% | 100% |
| 重复操作自动化占比 | 不评估 | >= 80% |
| 人工资产候选接受率 | 不评估 | >= 60% |
| 失败可定位率 | >= 80% | >= 90% |
| 原始资产误改次数 | 0 | 0 |
| 正式 MRQ 未批准执行次数 | 0 | 0 |

## 风险矩阵

| 风险 | 严重度 | 概率 | 控制方案 | 是否阻塞 Phase 1 |
| --- | --- | --- | --- | --- |
| AI 误改原始资产 | 高 | 中 | `/Game/AI_Drafts/`、dry-run、保护列表、dirty asset 检查 | 是 |
| 蓝图 graph 自动化失败 | 高 | 高 | 禁止自由 graph，模板实例化和 exposed variables | 否，Phase 1 避开 |
| PCG 城市不可控 | 高 | 高 | recipe + seed + TD 规则，Phase 1 不做 PCG | 否，Phase 1 避开 |
| 模型语义识别错误 | 高 | 高 | 资产智能层、截图、标签、人工审核 | 否，Phase 1 限制范围 |
| Niagara 创建不稳定 | 中 | 中 | 模板优先，schema 读取，失败写 blocker report | 是 |
| Sequencer 写入不稳定 | 中 | 中 | 先最小 sequence，失败保留截图和 report | 是 |
| AI 频繁打断人工 | 中 | 中 | 固定批准点，A/B/C 选项 | 否 |
| 结果无法复盘 | 高 | 中 | plan、manifest、截图、测试 | 是 |
| UE 工具调用卡死 | 中 | 中 | 单步执行、超时、端口/进程检查、停止重试 | 是 |

## Opus 评审请求

请 Opus 重点挑战这些判断：

1. 是否同意把 Codex 定位为“受控 UE 操作员”，而不是“自由生成导演/TD/美术”？
2. `/Game/AI_Drafts/` + dry-run + manifest + screenshot 是否足够作为 Phase 1 安全边界？
3. PCG recipe 是否是正确降级，还是应该完全暂缓 PCG 到 Phase 3 以后？
4. Blueprint 是否应完全禁止自由 graph 自动化，只保留 template/exposed variables/commandlet？
5. 资产智能层 MVP 是否应早于 3 镜头试点？
6. 当前 Niagara 粒子流是否应先走模板参数化，而不是外接 AI/Niagara 插件？
7. “80% 重复操作由 Codex 完成”是否是合适的工业可行指标？
8. 如果 Phase 1 无法创建 Niagara asset，但能创建 sequence、截图和 blocker report，是否允许继续 Phase 2？

## 决策建议

建议批准：

- 继续 Codex + UE5.8 MCP 方向，但只作为受控生产助理。
- 批准 Phase 1 单镜头 `/Game/AI_Drafts/` PoC。
- 批准 Phase 2 资产智能层 MVP。
- 批准 Niagara/Sequencer 模板化路线。
- 批准 dry-run/execute/report 三段式控制层。

建议不批准：

- 不批准“自然语言一键生成城市/蓝图/完整镜头”的目标表述。
- 不批准 Codex 自由修改 production Blueprint graph。
- 不批准无截图、无 manifest 的成功声明。
- 不批准未人工确认的正式 MRQ 高成本渲染。
- 不批准在未建立资产智能层前做复杂城市/场景自动摆放。

## 近期执行清单

1-2 天：

- 实现 `amara-research/scripts/Invoke-Ue58McpPhase1Draft.ps1`。
- 运行静态安全测试。
- dry-run 输出 `phase1-draft.latest.json`。
- 仅在 dry-run 通过后执行 `/Game/AI_Drafts/` folder checkpoint。
- 截图并记录 blocker。

1 周：

- 创建或记录 `LS_AI_MangaImpact_5s`。
- 创建或记录 `NS_AI_MangaImpact`。
- 建立 Niagara 参数 JSON。
- 输出一张可评审截图。
- 建立最小 review 表。

2-4 周：

- 资产智能层 MVP。
- 3 个 Niagara/Sequencer 模板。
- 3 镜头试点设计。
- 评估自动化占比、人工修复时间、失败类型。

## 参考资料

本方案使用了本地实测证据和公开文档。UE5.8 MCP 能力以本地 tool schema 为准；公开资料主要用于确认 UE 子系统的生产定位。

- 本地 Niagara/GitHub 调研：`amara-research/docs/ue5-ai-mcp/github-niagara-particle-flow-research.md`
- 本地 Phase 0 盘点：`amara-research/docs/ue5-ai-mcp/reports/metahumans-phase0.json`
- 本地 UE5.8 tool schema 摘要：`amara-research/docs/ue5-ai-mcp/reports/phase1-tool-schema-snippets.json`
- Epic Niagara overview：https://dev.epicgames.com/documentation/unreal-engine/overview-of-niagara-effects-for-unreal-engine?lang=en-US
- Epic Sequencer overview：https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-sequencer-movie-tool-overview
- Epic PCG framework：https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-framework-in-unreal-engine?lang=en-US
- Epic PCG node reference：https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-framework-node-reference-in-unreal-engine
- Epic Blueprint overview：https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-blueprints-visual-scripting-in-unreal-engine
- Epic Movie Render Queue：https://dev.epicgames.com/documentation/en-us/unreal-engine/rendering-high-quality-frames-with-movie-render-queue-in-unreal-engine
- Epic Asset Registry API：https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/AssetRegistry/IAssetRegistry/ScanPathsSynchronous
