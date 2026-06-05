# 本地 Amara 平替 · V1 产品需求文档（PRD）

版本：V1.0-draft
日期：2026-06-05
作者：Opus
读者：Codex（执行）、用户（决策/验收）
状态：待用户确认范围 → 下发 Codex 自驱动开发 → Opus 验收

> 本 PRD 是 [opus-research 01–06](../README.md) 全部结论的收口与单一事实源。若与早期文档冲突，以本 PRD 为准。配套执行清单见 [TASK-BACKLOG-v1.md](TASK-BACKLOG-v1.md)。

---

## 1. 产品定位（一句话）

**一个叠加在 UE5.8 官方 MCP 之上、由「技法知识库 + 资产智能层」驱动的、面向动漫影视的受控「镜头作用域装配」AI 代理**——用自然语言 + 你的工艺，把单镜头的资产检索/装配/特效/相机以可审计、可回滚的方式低成本批量产出。

非目标：复刻 Amara 的云端产成式世界模型；造可驾驶可交互世界；机器人级物理。详见 [06](../06-film-vs-world-and-skill-mountain.md)。

---

## 2. V1 范围（必须严格遵守）

### 2.1 IN（V1 交付）

| 编号 | 能力 | 对应文档 |
| --- | --- | --- |
| C1 | 资产智能目录（扫描 + 缩略图 + 本地混合 embedding + 标签/质量标记） | 03 Phase A |
| C2 | 混合语义检索（人工标签>视觉embedding>文本embedding，带缩略图+理由，编辑器内定位/选中） | 03 Phase B |
| C3 | 技法知识库 RAG（教程→本地转写→切块打标签→本地 embed→可检索，编排时被引用且可溯源） | 05 §2 |
| C4 | 镜头作用域编排（NL→约束式布局意图→本地求解器→操作计划 JSON） | 03 Phase C + 06 |
| C5 | 受控执行（dry-run/execute、`/Game/AI_Drafts/` 断言、保护清单、manifest、截图、回滚） | 02 硬伤4 + 治理 Layer4 |
| C6 | MCP 客户端封装（handshake / load_toolset / SSE-by-id / 只读盘点 / 写工具调用） | mcp-operations.md |
| C7 | 最小 UI 壳（CLI 必做；Editor Utility Widget 可选）+ 端到端 M-loop | 03 §A1 |
| C8 | 最小模板种子（从 1 个技法蒸馏出 1–2 个参数化 Niagara/材质/镜头模板） | 05 §2.2 |

### 2.2 OUT（V1 不做，推迟 V2+）

- 产成式新网格（外接 text/image-to-3D，如 Meshy/Tripo/Rodin）—— V2 可选。
- 视觉视口编辑 Phase D —— V2（V1 只做截图证据，不做截图驱动编辑）。
- ControlRig 角色动画 Phase E —— V2/拉伸。
- 机器人模拟 / 数千关节物理 —— 不在路线主线。
- 自由 Blueprint graph 产成 —— 永久禁止。
- PCG 城市 / 大尺度世界 —— 不在 V1。
- 云端 embedding 默认关闭（仅用户显式开启）。

### 2.3 范围红线（一票否决）

1. 任何 UE 写入路径必须以 `/Game/AI_Drafts/` 开头；关卡 actor 前缀 `AI_Draft_`。
2. 所有写操作默认 dry-run，须显式 `--execute`。
3. 每次运行产出 manifest + 至少一张截图，否则视为未完成。
4. 保护清单内资产禁止覆盖（默认含 `MetaHumanSample_Sequence`）。
5. `embedding_provider` 默认 `local`，本地模式下资产/知识不出本机。

---

## 3. 用户与场景

- 主用户：艺术总监 / 一人工作室（见 [[user-profile]]），有大量 UE 教学工艺，目标商业动漫低成本量产。
- 核心场景（V1 必须跑通）：
  > 用户输入「用我的墨迹攻击技法，在当前角色侧后方做一条 5 秒漫画冲击草稿镜头」→ agent 检索资产 + 检索该技法 + 产成约束布局 + dry-run → execute 到 `/Game/AI_Drafts/` → 输出 sequence/Niagara 草稿 + manifest + 截图 → 用户审一眼接受/否决。

---

## 4. 功能需求（FR）与验收

> 每条 FR 含验收标准（AC）。AC 是 Opus 验收与 Codex 自检的依据。

### FR-1 资产智能目录（C1）
- FR-1.1 用 `AssetTools.find_assets`（`name=""` 全量、注意子串非 glob）扫描 `/Game` 指定类目，落元数据（path/type/bounds/依赖/LOD/材质）。
- FR-1.2 用 `EditorAppToolset.CaptureAssetImage` 采集缩略图（首批 30–100 关键资产）。
- FR-1.3 本地 embedding：文本（bge-m3）+ 视觉（本地 CLIP/SigLIP），存 sqlite + 向量库（sqlite-vec/chroma）。
- FR-1.4 支持人工标签与 quality flag；支持 vision-assist 候选标签（仅候选，非真相）。
- **AC-1**：首批 ≥30 资产入库，每条有 bounds+tags+≥1 缩略图；本地模式下抓包/日志自证无资产元数据外发；增量扫描用内容哈希避免重复处理。

### FR-2 混合语义检索（C2）
- FR-2.1 query →（可选 `find_assets` 粗筛）→ 三路打分加权排序（人工标签权威 > 视觉 > 文本）。
- FR-2.2 返回 top-K，每项含缩略图、bounds、用途、**推荐理由**。
- FR-2.3 选定后在编辑器内定位/选中（`EditorAppToolset` 校验选择集）。
- **AC-2**：含形容词的几何/风格查询（如「破旧的椅子」「中世纪木质火把」）能命中视觉相近资产，证明视觉 embedding 起作用而非仅靠资产名。

### FR-3 技法知识库 RAG（C3）
> 生产者已独立为 `amara-study/` 工程（见 [amara-study/study/PRD.md](../../../../amara-study/study/PRD.md)）。amara_local 的 `knowledge/` 退化为对 `amara-study/study/store/` 的**只读检索客户端**；store 未就绪时用小 fixture 开发。下列 FR-3.x 描述消费侧最小能力。
- FR-3.1 摄取管线：视频→`faster-whisper` 本地转写（带时间戳）→切块→打标签（technique_tag/tool/source/timestamp/difficulty）。
- FR-3.2 本地 embed（多语种 bge-m3），存向量库独立 collection。
- FR-3.3 编排时检索相关技法 chunk 作为 LLM 上下文；输出计划标注引用来源（哪条教程/时间戳）。
- **AC-3**：摄入 ≥3 条用户教程；给定技法查询能召回正确 chunk；产成的操作计划里可见「依据技法 X（source/timestamp）」的溯源字段。

### FR-4 镜头作用域编排（C4）
- FR-4.1 LLM 输出**约束式布局意图**（relative：at/around/on_top_of、count、spacing、snap、forbidden_zones），**禁止直出绝对世界坐标**。
- FR-4.2 本地确定性求解器：`SceneTools.trace_world` 贴面、bounds 间距、碰撞/穿插检测、forbidden_zones 规避；支持 seed 复现。
- FR-4.3 求解结果 → 操作计划 JSON（写路径全断言 `/Game/AI_Drafts/`）。
- FR-4.4 镜头范围限定：只处理「镜头可见集合」，物理为「镜头内演出物理」（Niagara/简单约束），不做全局仿真。
- **AC-4**：给定自然语言镜头描述，产出可读操作计划；execute 后截图无明显穿插/悬空；相同 seed 可复现布局。

### FR-5 受控执行与证据（C5）
- FR-5.1 三段式：plan→dry-run→execute，默认 dry-run。
- FR-5.2 执行经 MCP 写工具（`SceneTools.add_to_scene_from_asset`、`ActorTools.set_actor_transform`、Niagara/Sequencer 工具）。
- FR-5.3 每轮写 manifest（trace_id/plan/tool calls/参数/结果/截图路径/失败点）到 `outputs/<trace_id>/`。
- FR-5.4 截图（`CaptureEditorImage`/`SlateInspector.Screenshot`）。
- FR-5.5 回滚：记录新增 actor 与原 transform 快照；提供「删 draft / 还原快照」回滚命令。
- **AC-5**：dry-run 报告列出将执行写操作；execute 报告列出实际结果；失败定位到具体 tool/参数/error；原始资产误改次数 = 0。

### FR-6 MCP 客户端（C6）
> **后端抽象注记（2026-06-05 调研后）**：V1 仍只用 UE5.8 官方 MCP 单后端。但实现时 `mcp_client.py` 应被包成「默认 backend = official_ue58_mcp」的 adapter 形态，为 V2 多后端（VibeUE/Monolith 等）预留接口。多后端 inventory/parity/escape-hatch 是 **V2 闸门 G9–G11**，不进 V1 DoD。依据：`amara-research/` + `amara-research/opus-review/2026-06-05-research-package-review.md`。
- FR-6.1 复用 `mcp-operations.md`：initialize / notifications/initialized / load_toolset（按 JSON-RPC id 取 SSE 结果）。
- FR-6.2 默认端口 8586；超时、端口/进程检查、单步执行、失败不盲目重试。
- **AC-6**：能稳定握手并加载推荐 toolset；断连/超时有可解释错误而非卡死。

### FR-7 UI 壳与端到端（C7）
- FR-7.1 CLI（必做）：`catalog build` / `retrieve` / `kb ingest` / `kb query` / `shot plan` / `shot apply`（dry-run 默认，`--execute` 写）。
- FR-7.2 Editor Utility Widget（可选）：多行输入 + 按钮 → 触发上述流程。
- **AC-7**：一条命令链跑通 §3 核心场景，产出草稿 + manifest + 截图。

### FR-8 模板种子（C8）
- FR-8.1 从 1 个技法蒸馏 1–2 个参数化模板（如墨迹冲击 Niagara + push-in 镜头），暴露 intensity/burst/lifetime/color/curl 等参数。
- FR-8.2 编排可选模板 + 填参，落 `/Game/AI_Drafts/`。
- **AC-8**：模板可被计划引用并实例化为草稿资产，参数 JSON + 截图齐全。

---

## 5. 非功能需求（NFR）

| 类别 | 要求 |
| --- | --- |
| 本地优先 | embedding/转写默认本地；`embedding_provider=local\|openai` 开关，默认 local |
| 安全 | 无硬编码密钥（env/secret）；写路径断言；保护清单；本地模式零资产外发；外部 LLM 仅文本且需显式开启 |
| 可审计 | 每轮 manifest + 截图；结构化日志带 trace_id |
| 可复现 | 求解器 seed；同输入+seed+模板可复现或解释差异 |
| 可回滚 | 删 draft folder / git 回滚 / transform 快照还原 |
| 测试 | pytest，≥80% 覆盖；plan 写路径/保护清单的静态安全断言；schema fixtures 回归 |
| 性能 | 目录/知识库增量构建，内容哈希缓存；单镜头编排在可接受时延内 |
| 韧性 | MCP 超时/端口检查；遇 blocker 写 blocker report 并停，不黑箱重试至「能跑」 |
| 可观测 | CLI 输出关键步骤；失败可定位到 tool/参数 |

---

## 6. 架构与模块

```
amara-local/src/amara_local/
├── config.py            # provider 开关、端口、AI_Drafts 作用域、保护清单、seed
├── mcp_client.py        # FR-6 复用 handshake/load_toolset/SSE-by-id
├── catalog/             # FR-1 scanner/thumbnailer/embedder_local/store/tagger
├── retrieval/           # FR-2 hybrid_rank
├── knowledge/           # FR-3 ingest(faster-whisper)/chunker/embed/retrieve
├── orchestrate/         # FR-4 intent_llm/solver/planner
├── templates/           # FR-8 种子模板 + 参数 schema
├── driver.py            # FR-5 plan→dry-run→execute→manifest→rollback
└── cli.py               # FR-7 命令入口
tests/                   # 单元/集成/静态安全断言
outputs/<trace_id>/      # manifest + 截图证据
```

**集成决策**：V1 作为**独立子包** `amara-local/src/amara_local/` 与现有 `src/ue5_mangju_pipeline` 并存，复用其 MCP/治理理念但不强耦合；后续可把镜头计划接入 mangju pipeline。（对应 [02](../02-opus-review.md) 待确认 Q8 的建议默认值，用户可推翻。）

---

## 7. 关键数据 Schema（V1 冻结）

### 7.1 ShotSpec（镜头作用域装配单元）
```json
{
  "shot_id": "SHOT_AI_INK_IMPACT_001",
  "duration_seconds": 5,
  "host_level": "/Game/Levels/MetaHumanSample",
  "protected_assets": ["MetaHumanSample_Sequence"],
  "write_scope": "/Game/AI_Drafts/",
  "visible_set_only": true,
  "anchor": "selected_actor_or_named",
  "technique_refs": ["fx.ink_burst@tutorial_03#12:40"],
  "placements": [
    {"asset_query": "墨迹道具", "relation": "around", "target": "hero",
     "count": 3, "spacing_cm": [120, 220], "snap": "floor",
     "avoid_intersect": true, "seed": 42117}
  ],
  "camera": {"type": "push_in", "focal_mm": 50, "look_at": "hero"},
  "fx": {"template": "niagara.ink_impact", "params": {"intensity": 0.8, "burst": 180}},
  "requires_human_review": ["composition", "fx_readability"]
}
```

### 7.2 TechniqueChunk（知识库记录）
```json
{
  "chunk_id": "tutorial_03#12:40",
  "technique_tag": "fx.ink_burst",
  "tool": "Niagara",
  "source": "私有/墨迹攻击教程.mp4",
  "timestamp": "12:40-14:05",
  "text": "转写文本片段…",
  "embedding_ref": "vec://kb/tutorial_03_0012",
  "maps_to": ["template:niagara.ink_impact"],
  "difficulty": "mid"
}
```

### 7.3 RunManifest（每轮证据）
```json
{
  "trace_id": "20260605-...",
  "mode": "dry_run|execute",
  "shot_id": "SHOT_AI_INK_IMPACT_001",
  "plan_path": "outputs/<trace_id>/plan.json",
  "tool_calls": [{"tool": "...", "args": {}, "result": "...", "error": null}],
  "writes": [{"path": "/Game/AI_Drafts/...", "asserted_scope": true}],
  "screenshots": ["outputs/<trace_id>/shot.png"],
  "rollback": {"new_actors": ["AI_Draft_..."], "transform_snapshots": []},
  "blockers": [],
  "human_review": ["composition"]
}
```

资产目录记录沿用 [03 §Phase A schema](../03-codex-dev-spec.md)。

---

## 8. Opus V1 验收闸门（Definition of Done）

V1 视为完成，当且仅当全部通过：

| 闸门 | 标准 | 证据 |
| --- | --- | --- |
| G1 边界 | 静态测试：任何 plan 写路径非 `/Game/AI_Drafts/` 即 fail；保护清单命中即 fail | 测试报告 |
| G2 证据 | dry-run + execute 两份 report 存在；manifest 覆盖率 100%；≥1 张草稿镜头截图 | `outputs/<trace_id>/` |
| G3 检索 | 形容词/风格查询返回视觉相关候选 + 理由（AC-2） | 检索 demo 输出 |
| G4 知识库 | ≥3 教程入库；计划含技法溯源字段（AC-3） | KB 查询 + plan.json |
| G5 端到端 | §3 核心场景跑通：NL→草稿 sequence/Niagara→截图，原资产零误改 | 录屏/截图 + manifest |
| G6 质量 | pytest ≥80% 覆盖；安全检查清单全过；无硬编码密钥 | coverage + checklist |
| G7 可复现 | 同输入+seed 复现布局或解释差异 | 两次 run 对比 |
| G8 韧性 | 模拟 MCP 断连/写失败时产出 blocker report 而非卡死/假成功 | 故障注入测试 |

> 任一闸门不过 = V1 未完成。**无截图、无 manifest 不得宣称成功**（沿用项目反黑箱原则）。

---

## 9. 风险与缓解

| 风险 | 缓解 |
| --- | --- |
| 视觉 embedding 召回不佳 | 人工标签兜底为权威信号；缩略图多视角 |
| LLM 布局不合理 | 约束意图 + 本地求解器 + bounds/碰撞校验 + 截图 gate |
| MCP 写工具不稳定 | 模板优先、schema 先读后写、失败写 blocker report |
| Niagara schema 猜错 | 先 `GetSystemSchema/Topology` 再 `SetData`，不猜字段 |
| 转写/embedding 本地性能 | 增量 + 内容哈希缓存；首批限 3–5 教程 |
| 范围蔓延（想造世界） | 本 PRD §2.3 红线 + 06 范围判断，Codex 不得扩范围 |

---

## 10. 已确认决策（2026-06-05，开发前锁定）

| # | 决策项 | 结论 |
| --- | --- | --- |
| 1 | 集成方式 | **独立子包 `amara-local/src/amara_local/`**，与 `ue5_mangju_pipeline` 并存、复用其理念不强耦合 |
| 2 | 编排 LLM | **Codex 自身可调用的模型**出布局意图/技法引用 JSON（开发期最省事） |
| 3 | 首个种子技法/模板 | **墨迹攻击冲击 Niagara**（对齐 manga/国漫，对应 T19） |
| 4 | UE 环境 | UE5.8 PoC 副本**长开，端口 8586**；依赖 MCP 的 Task 可在线真测 |

> 以上为 V1 冻结前提，Codex 直接按此开工，无需再走 blocker 询问。
