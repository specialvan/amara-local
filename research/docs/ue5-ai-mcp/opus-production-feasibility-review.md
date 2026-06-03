# Codex + UE5.8 虚拟制片生产可行性方案（Opus 评审版）

日期：2026-06-03

## 评审结论

Codex 辅助 UE5.8 做影视项目有生产化潜力，但不能按“自然语言直接生成复杂 UE 场景/蓝图/城市/镜头”的方式推进。那条路会变成玩具：视觉判断弱、资产语义缺失、蓝图图表不稳定、PCG 结果不可控、失败难以复盘。

可行的工业路线是把 Codex 定位为“受控生产助理”和“可审计 UE 操作员”：

1. 由人类美术、TD、导演定义镜头意图、资产库、模板、质量标准。
2. Codex 只在结构化计划、资产检索、参数化生成、批量操作、验证报告中发挥作用。
3. UE 写操作必须经过 dry-run、权限边界、资产路径约束、日志、截图、回滚点和人工审核。
4. PCG、蓝图、模型识别都不能靠提示词解决，必须分别建设生产控制层。

因此，当前项目不应继续证明“AI 能不能随便造一个场景”，而应证明“AI 能不能在生产约束下稳定完成一个可复盘的镜头任务”。这就是从玩具转向工业可行性的关键。

## 当前已验证事实

本地 UE5.8/MCP 状态：

- UE5.8 安装目录：`G:\SteamLibrary\UE_5.8`
- PoC 项目副本：`D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`
- 原始项目保护：`D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject` 不直接修改
- MCP endpoint：`http://127.0.0.1:8586/mcp`
- MCP protocol：`2025-11-25`
- 当前关卡：`/Game/Levels/MetaHumanSample`
- Phase 0 盘点：51 actors、727 assets
- 已验证 toolset：Asset、Scene、Actor、EditorApp、SlateInspector、Sequencer、Niagara System、Niagara Component

本地交付物：

- Phase 0 只读盘点脚本：`research/scripts/Invoke-Ue58McpPhase0Inventory.ps1`
- Phase 0 报告：`research/docs/ue5-ai-mcp/reports/metahumans-phase0.json`
- Niagara/GitHub 研究：`research/docs/ue5-ai-mcp/github-niagara-particle-flow-research.md`
- Phase 1 设计：`docs/superpowers/specs/2026-06-03-ue58-virtual-production-phase1-design.md`
- UE tool schema 摘要：`research/docs/ue5-ai-mcp/reports/phase1-tool-schema-snippets.json`

已修正问题：

- `AssetTools.find_assets` 的 `name` 是子串过滤，不是 glob。盘点脚本已从 `name="*"` 改为 `name=""`，避免 MetaHumans 项目资产数量被误判为 0。
- 已添加回归测试：`tests/integration/test_ue58_phase0_inventory_script.py`

## 三个核心问题的真实状态

### 1. PCG 不可控

当前状态：未解决。

问题不是 PCG 本身不能用，而是“Codex 直接用 PCG 生成城市/场景”缺少生产控制：

- 没有资产语义注册表时，AI 不知道哪些 mesh 是楼、窗、路、招牌、室内道具。
- 没有 layout grammar 时，AI 只能按坐标摆放，不能保证街区逻辑、镜头调度、动线和美术风格。
- 没有验证器时，AI 不能判断遮挡、比例、穿插、重复、镜头可读性。
- 没有 seed/版本/差异记录时，PCG 结果不可复现，不适合镜头生产。

生产解法：

- 不让 Codex 直接生成城市。
- 建立“PCG recipe”系统：人类 TD 定义可复用规则，Codex 只选择 recipe、填写参数、生成变体。
- 每个 recipe 必须包含输入资产集合、随机 seed、空间约束、镜头约束、验证规则、预览截图。
- 对影视镜头，PCG 只做 background dressing 或 crowd/prop variation，不承担主镜头构图。

评审标准：

- 同一 recipe + seed 能复现同一结果。
- 每次生成有 JSON manifest 和截图。
- 关键镜头中主角色、主道具、主镜头构图由人工或模板锁定。

### 2. 蓝图自动编写不稳定

当前状态：未解决。

问题不是“AI 不会写蓝图”，而是 UE 蓝图图表是复杂编辑状态，不适合让 LLM 直接自由操作：

- 节点位置、pin 类型、隐式上下文、编译状态、依赖资产都会影响结果。
- 蓝图 graph 错误通常不是文本 diff 能直接看懂。
- 自动修复容易引入连锁错误。
- 影视项目里许多蓝图资产是 production asset，误改代价高。

生产解法：

- 禁止 Codex 自由改 production Blueprint graph。
- 允许三类受控蓝图工作：
  1. 只读审计：列出节点、变量、组件、编译状态、依赖。
  2. 模板实例化：复制已验证 Blueprint template，并只改 exposed variables。
  3. JSON plan + commandlet：对有限节点类型执行可审计操作，执行后必须编译、截图、报告。
- 对影视镜头优先用 Sequencer、Niagara、Level actor、DataAsset、Material Instance 参数，而不是临时改蓝图逻辑。

评审标准：

- Blueprint 写操作必须有 plan、dry-run、compile result、undo/rollback path。
- 失败时能定位到具体节点或变量，不允许“再试一次”式修复。
- 不修改非 AI draft 蓝图，除非人工批准。

### 3. MCP 不识别模型是什么、长什么样

当前状态：未解决。

MCP 能读资产名、路径、类型、bounds、transform、依赖、截图；它不能可靠理解模型视觉语义。比如一个 mesh 是“现代高楼”“破旧招牌”“适合赛博朋克街角”，不能只靠路径判断。

生产解法：

建立资产智能层，而不是要求 MCP 自己看懂资产：

- Asset Registry：路径、类型、尺寸、bounds、LOD、材质、collision、skeleton、tag。
- Human Tags：美术/TD 给关键资产打语义标签，如 `building.modern`, `street.prop`, `hero.safe`, `scale.human`.
- Thumbnail/Turntable：自动生成缩略图和多角度截图。
- Vision Embedding：用视觉模型对截图做检索辅助，但结果只作为候选，不作为最终真相。
- Shot Context：镜头需要的资产类别、风格、尺度、可见性、遮挡约束。

Codex 只能基于这个资产智能层做候选推荐和批量放置。最终构图仍由截图、导演/美术审核、镜头规则验证闭环。

评审标准：

- Codex 推荐资产必须能解释：为什么选它、依据哪些标签/截图/尺寸。
- 没有标签和缩略图的资产不能用于自动主镜头摆放。
- 每次摆放要输出 transform、bounds、可见性和截图。

## 生产可行架构

### Layer 1：资产智能层

职责：让 AI 有可靠的资产上下文。

组成：

- UE Asset Inventory：通过 MCP/Editor scripting 扫描资产路径、类型、依赖、bounds。
- Visual Capture：生成资产 thumbnail、turntable、viewport screenshot。
- Semantic Tag Store：人工标签 + 自动候选标签。
- Asset Quality Flags：可用于 hero shot、background only、broken、needs review、do not use。
- Search API：按语义、类型、尺寸、风格、镜头用途查资产。

产出：

```json
{
  "asset_path": "/Game/City/Props/SM_NeonSign_A",
  "type": "StaticMesh",
  "tags": ["prop.sign", "style.neon", "era.modern", "background"],
  "bounds_cm": {"x": 240, "y": 40, "z": 120},
  "approved_use": ["background", "midground"],
  "visual_refs": ["reports/assets/SM_NeonSign_A_front.png"],
  "risk": "safe"
}
```

### Layer 2：镜头意图与操作计划层

职责：把自然语言变成可审计操作，而不是直接写 UE。

输入：

- 镜头目标：时长、角色、构图、镜头运动、风格。
- 可用资产集合。
- 生产约束：路径、不可修改资产、渲染预算。

输出：

```json
{
  "shot_id": "SHOT_AI_MANGA_IMPACT_001",
  "duration_seconds": 5,
  "operations": [
    {
      "type": "create_sequence",
      "path": "/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s"
    },
    {
      "type": "place_fx",
      "asset": "/Game/AI_Drafts/Niagara/NS_AI_MangaImpact",
      "location": {"x": 120, "y": -80, "z": 160},
      "reason": "side-rear energy burst behind Ada"
    }
  ],
  "requires_human_review": ["composition", "fx_readability"]
}
```

约束：

- 所有操作先 dry-run。
- 每个操作有目标、原因、输入、预期验证。
- 没有 plan 不允许写 UE。

### Layer 3：UE 执行层

职责：把 plan 映射到稳定 UE 操作。

优先顺序：

1. 官方 UE5.8 MCP toolset：Asset、Scene、Actor、Sequencer、Niagara、EditorApp、SlateInspector。
2. 项目内 Python/commandlet：用于批量、可测试、可回滚操作。
3. C++ editor utility/plugin：用于蓝图 graph、复杂 asset authoring、长期维护能力。
4. 手工操作：当工具不稳定或视觉判断更快时明确交给人。

禁止：

- 直接改原始 sample sequence。
- 直接改 production blueprint graph。
- 无日志保存资产。
- 无截图宣称成功。

### Layer 4：验证与回滚层

职责：证明结果真的能用。

验证类型：

- Structural：资产存在、路径正确、依赖可加载、Sequencer 范围正确、Niagara compile state 可读。
- Scene：actor 存在、folder/tag 正确、transform 合理、没有改原资产。
- Visual：viewport screenshot、Sequencer screenshot、低成本 preview render。
- Review：人类确认构图、风格、可读性。
- Regression：脚本测试、schema 兼容测试、fixture 回放。

回滚策略：

- 所有 AI 写入默认在 `/Game/AI_Drafts/`。
- 每轮操作写 manifest。
- 使用 UE 保存前检查 dirty assets。
- 对正式资产只允许复制到 draft 后修改。
- 每个 checkpoint 可删除 draft folder 回到上一状态。

### Layer 5：人机协作层

职责：避免“AI 一直问人”或“AI 自己乱做”两个极端。

AI 应做：

- 资产盘点、候选推荐、批量命名、参数初稿、镜头计划、验证报告、重复劳动。

人应做：

- 风格判断、主镜头构图、hero asset 选择、表演判断、最终保存/渲染批准。

协作规则：

- AI 不问开放问题：“你想怎么做？”
- AI 给可选项：“A/B/C，各自风险和验证方式如下。”
- 人的批准点只放在高价值节点：写资产、覆盖、正式渲染、进入 production asset。

## 对当前项目的推荐路线

### 阶段 0：稳定底座（已部分完成）

目标：证明 MCP 和 UE5.8 项目可控。

已完成：

- UE5.8 MCP handshake。
- MetaHumans PoC 副本启动。
- Phase 0 只读盘点。
- AssetTools 查询修正。
- GitHub 粒子流研究。
- Phase 1 草稿镜头设计。

剩余：

- 把 live UE write 操作封装成可重复脚本，而不是每次手写 JSON-RPC。
- 增加 report manifest 格式。

### 阶段 1：单镜头可验证 PoC

目标：不是做大场景，而是做一条可验收的 5 秒镜头。

范围：

- `/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s`
- `/Game/AI_Drafts/Niagara/NS_AI_MangaImpact`
- 一张 viewport/Sequencer 截图
- 一份操作 manifest

验收：

- 资产存在。
- 不改原始 sample sequence。
- 截图可检查。
- 失败点可定位。

### 阶段 2：资产智能层 MVP

目标：解决“AI 不知道模型是什么”的根因。

最小实现：

- 扫描 `/Game` 资产。
- 对 StaticMesh、SkeletalMesh、Blueprint、Niagara、LevelSequence 建 metadata。
- 生成或采集截图。
- 人工给 30-100 个关键资产打标签。
- Codex 只能从有标签资产中推荐主镜头候选。

验收：

- 给定“现代街道背景道具”，系统能返回带理由的候选资产。
- 每个候选有截图和 bounds。
- 人能快速接受/拒绝。

### 阶段 3：模板化生产工具

目标：解决蓝图/PCG不稳定。

范围：

- Niagara preset templates：速度线、墨迹爆发、烟雾层、能量拖尾。
- Sequencer shot templates：push-in、orbit、reveal、impact cut。
- Blueprint templates：只改 exposed variables，不改 graph。
- PCG recipes：只用人工定义规则，Codex 填参数。

验收：

- Codex 从模板生成变体。
- 每个变体有参数 JSON、截图、回滚路径。
- 不需要 Codex 自由编写蓝图 graph。

### 阶段 4：生产流水线试点

目标：证明不是玩具。

试点任务：

- 3 个镜头，每个 5-10 秒。
- 每个镜头至少包含角色、镜头运动、一个 Niagara effect、一个环境 dressing pass。
- 每个镜头有 plan、manifest、截图、preview render、人工 review notes。

硬性通过条件：

- 80% 以上重复操作由 Codex 完成。
- 人工主要做选择和审美，不做大量重复摆放。
- 失败可复盘，不是黑箱。
- 结果能进入人工继续精修，而不是只能当 demo。

## Opus 评审重点问题

请重点挑战以下问题：

1. 资产智能层是否足以解决“AI 不知道模型是什么”的根因？
2. PCG recipe 模式是否能覆盖用户想要的城市/场景生成，还是仍然太弱？
3. 蓝图自动化是否应完全降级为模板实例化，还是需要独立 C++ commandlet 投资？
4. 当前 UE5.8 官方 MCP toolset 是否足够支撑 Sequencer/Niagara 草稿镜头，还是需要项目自研 bridge？
5. 视觉验证只靠截图是否足够，是否需要引入多视角截图、深度/遮挡检查或视觉模型打分？
6. `/Game/AI_Drafts/` 的隔离策略是否足够保护 production assets？
7. 这条路线的第一个工业可行里程碑应该是“单镜头可验收”，还是“资产智能层 MVP”？

## 风险矩阵

| 风险 | 严重度 | 当前概率 | 生产控制 |
| --- | --- | --- | --- |
| AI 误改原始资产 | 高 | 中 | draft-only 路径、dry-run、dirty asset 检查、人工批准 |
| 蓝图 graph 自动化失败 | 高 | 高 | 禁止自由 graph 写入，使用模板和 exposed variables |
| PCG 场景不可控 | 高 | 高 | recipe + seed + 人工定义规则，不做自由城市生成 |
| 模型语义识别错误 | 高 | 高 | 资产标签、截图、bounds、人工审核 |
| Niagara 系统生成不稳定 | 中 | 中 | preset/template 优先，schema 读取后逐步写入 |
| Codex 频繁打断人工 | 中 | 中 | 固定批准点，A/B/C 选择，不问泛化开放问题 |
| 结果无法复盘 | 高 | 中 | plan、manifest、截图、报告、测试 |
| UE 工具调用卡死 | 中 | 中 | 单步写入、超时、端口/进程检查、停止重试 |

## 决策建议

建议 Opus 评审后批准以下方向：

1. 保留 Codex + UE5.8 MCP 作为生产助理方向。
2. 不批准“自然语言一键生成城市/蓝图/镜头”的目标表述。
3. 批准建设资产智能层 MVP。
4. 批准单镜头 `/Game/AI_Drafts/` PoC 继续推进。
5. 暂缓大规模 PCG、复杂 Blueprint graph 自动化、正式 MRQ 渲染。
6. 把成功标准改成“可审计、可复盘、可人工接手精修”，而不是“AI 一次性生成最终片段”。

## 下一步执行建议

短期 1-2 天：

- 完成 `/Game/AI_Drafts/` 单镜头 PoC。
- 输出 screenshot + manifest。
- 记录 MCP 写操作失败点。

短期 1 周：

- 实现资产智能层 MVP：metadata + screenshot + human tags。
- 建立 Niagara/Sequencer 模板配置。
- 固化 dry-run/execute/report 三段式流程。

中期 2-4 周：

- 做 3 镜头小试点。
- 引入人工 review 表。
- 评估 Codex 节省时间、返工率、失败类型。

继续或停止的硬条件：

- 如果单镜头 PoC 无法稳定生成截图和 manifest，停止扩展。
- 如果资产智能层无法显著提升候选资产质量，停止城市/场景自动摆放方向。
- 如果模板化后仍然大量需要人工修复 UE 错误，Codex 只保留为研究/脚本助手，不进入 production pipeline。
