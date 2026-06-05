# 本地 Amara 平替 · V1 Codex 开发任务清单（Backlog）

版本：V1.0-draft ｜ 日期：2026-06-05 ｜ 配套：[PRD-v1.md](PRD-v1.md)
执行者：Codex（自驱动 /goal 通宵开发）｜ 验收：Opus（按 PRD §8 闸门）

---

## 0. Codex 自驱动运行手册（先读，再开工）

**工作方式**：按下方 Epic/Task 顺序逐个突破。每个 Task 是一个**自包含、可验收**的单元，含「目标 / 产物 / 验收 / 依赖 / DoD」。

**铁律（违反即回滚该 Task）**：
1. **TDD**：先写测试（RED）→ 实现（GREEN）→ 重构。每 Task 完成时 `pytest` 全绿、覆盖率 ≥80%。
2. **治理红线**：UE 写入仅 `/Game/AI_Drafts/`；默认 dry-run；每轮 manifest+截图；保护清单不可覆盖；本地 embedding 默认。
3. **本地优先**：不引入云端依赖到默认路径；密钥走 env，不硬编码。
4. **不扩范围**：严格按 PRD §2，OUT 项一律不做（生成式 mesh / 视口编辑 / ControlRig / 机器人 / 自由蓝图）。
5. **反黑箱**：遇阻塞 → 写 `outputs/blockers/<task>.md`（含具体 tool/参数/error）并停在该 Task，**不要**伪造成功、不要无脑重试至「能跑」、不要跳过测试。
6. **可独立验证**：每 Task 的 DoD 必须能用一条命令或一个测试验证；commit 时附中文 message（type: 描述）。

**每 Task 完成动作**：跑该 Task 的验收命令 → 全绿 → `git commit` → 勾选本清单复选框 → 进入下一 Task。

**遇到需要人决策的（PRD §10 四问）**：写进 blocker report，选合理默认值继续（独立子包 / 墨迹攻击种子 / 端口 8586），并在 report 标注「待用户确认」，不阻塞开发。

**MCP 连接**：按 `amara-research/docs/ue5-ai-mcp/mcp-operations.md`，端口 8586；无法连时 Task 标 blocked，继续做不依赖 MCP 的 Task（多数纯逻辑/测试可离线用 mock/fixture 完成）。

---

## Epic E0 · 工程骨架与治理底座

- [ ] **T01 项目脚手架**
  - 目标：建 `amara-local/src/amara_local/` 包 + `tests/` + `pyproject` 依赖（pytest、coverage、sqlite-vec/chromadb、sentence-transformers、faster-whisper、numpy）。
  - 产物：包结构、`__init__.py`、CI 友好的 `pytest` 可跑空测试。
  - 验收：`python -m pytest` 通过（0 失败）；`pip install -e .[dev]` 成功。
  - DoD：骨架存在、依赖锁定、空测试绿。

- [ ] **T02 config 与红线常量**
  - 目标：`config.py`：`EMBEDDING_PROVIDER=local`、`MCP_URL=http://127.0.0.1:8586/mcp`、`WRITE_SCOPE=/Game/AI_Drafts/`、`ACTOR_PREFIX=AI_Draft_`、`PROTECTED_ASSETS=[...]`、`DRY_RUN_DEFAULT=True`、`SEED`。
  - 验收：单测断言默认值；改 provider 为 openai 时需显式 env，否则报错引导。
  - DoD：配置可读、默认安全。
  - 依赖：T01。

- [ ] **T03 静态安全断言库 + 测试**
  - 目标：`safety.py`：`assert_write_scope(path)`、`assert_not_protected(path)`、`assert_plan_safe(plan)`。
  - 验收：给非 `/Game/AI_Drafts/` 路径或保护资产即 raise；测试覆盖正/负例。
  - DoD：任何后续 plan 必经此校验（PRD G1 的基础）。
  - 依赖：T02。

- [ ] **T04 RunManifest + 日志**
  - 目标：`manifest.py`：构造/写 `outputs/<trace_id>/manifest.json`（schema 见 PRD §7.3）；结构化日志带 trace_id。
  - 验收：写一次 dummy run 生成合法 manifest；schema 回归 fixture。
  - DoD：manifest 可写可读可校验。
  - 依赖：T02。

---

## Epic E1 · MCP 客户端

- [ ] **T05 MCP handshake 封装**
  - 目标：`mcp_client.py`：initialize → notifications/initialized → 保存 session；超时/端口检查。
  - 验收：对运行中的 8586 握手返回 session；无服务时抛可解释错误（含 mock 测试）。
  - DoD：稳定握手或可解释失败。
  - 依赖：T02。

- [ ] **T06 load_toolset（SSE-by-id）+ 只读盘点**
  - 目标：按 JSON-RPC id 解析 SSE；封装 `find_assets`/`get_current_level`/`find_actors`/`GetSelectedActors`/`CaptureAssetImage`/`CaptureEditorImage`。
  - 验收：加载推荐 toolset；只读盘点返回结构化结果（在线真测 + 离线 mock）。
  - DoD：读能力可用且被 mock 覆盖。
  - 依赖：T05。

---

## Epic E2 · 资产智能目录（C1 / FR-1）

- [ ] **T07 scanner**
  - 目标：`catalog/scanner.py`：`find_assets(name="")` 全量扫指定类目，落 path/type/bounds/依赖/LOD/材质；内容哈希增量。
  - 验收：对 PoC 副本扫 ≥30 资产入库；重复扫命中缓存不重算。
  - DoD：元数据入库 + 增量。
  - 依赖：T06、T04。

- [ ] **T08 thumbnailer**
  - 目标：`catalog/thumbnailer.py`：`CaptureAssetImage` 采缩略图到 `outputs/catalog/`。
  - 验收：首批 ≥30 资产各 ≥1 缩略图。
  - DoD：缩略图可用。
  - 依赖：T07。

- [ ] **T09 本地 embedder + store**
  - 目标：`catalog/embedder_local.py`（bge-m3 文本 + 本地 CLIP 视觉）、`catalog/store.py`（sqlite + sqlite-vec/chroma）。
  - 验收：文本/视觉向量写入；**抓包/日志自证本地模式零外发**（AC-1）。
  - DoD：向量可存可查、无外发。
  - 依赖：T07、T08。

- [ ] **T10 tagger（人工标签 + vision-assist 候选）**
  - 目标：`catalog/tagger.py`：人工标签/quality flag 读写；vision-assist 仅产候选标签。
  - 验收：可给资产打/改标签；候选标签不自动当真相。
  - DoD：标签体系可用。
  - 依赖：T09。

---

## Epic E3 · 混合检索（C2 / FR-2）

- [ ] **T11 hybrid_rank**
  - 目标：`retrieval/hybrid_rank.py`：三路加权（人工标签 > 视觉 > 文本）排序，返回 top-K + 缩略图 + bounds + 用途 + 理由。
  - 验收：**AC-2**——「破旧的椅子」「中世纪木质火把」命中视觉相近资产（用小型 fixture 资产集做可重复测试）。
  - DoD：检索带理由、视觉信号生效。
  - 依赖：T09、T10。

- [ ] **T12 编辑器内定位/选中**
  - 目标：选定资产后经 MCP 在编辑器内定位/选中并用 `GetSelectedAssets` 校验。
  - 验收：选定项与编辑器选择集一致（在线真测）。
  - DoD：检索→选中闭环。
  - 依赖：T11、T06。

---

## Epic E4 · 技法知识库 RAG（C3 / FR-3）

- [ ] **T13 摄取与转写**
  - 目标：`knowledge/ingest.py`：视频→`faster-whisper` 本地转写（带时间戳）。
  - 验收：≥3 条用户教程产出带时间戳转写。
  - DoD：转写可用、本地。
  - 依赖：T02。

- [ ] **T14 切块打标签 + 本地 embed**
  - 目标：`knowledge/chunker.py`+`embed`：切块、打 technique_tag/tool/source/timestamp/difficulty、本地向量化、存独立 collection（schema PRD §7.2）。
  - 验收：chunk 入库且元数据完整。
  - DoD：知识库可检索。
  - 依赖：T13、T09。

- [ ] **T15 知识检索 + 溯源**
  - 目标：`knowledge/retrieve.py`：技法查询召回 chunk；供编排引用，输出 `technique_refs`（source#timestamp）。
  - 验收：**AC-3**——技法查询召回正确 chunk；可生成溯源字段。
  - DoD：知识可被引用且溯源。
  - 依赖：T14。

---

## Epic E5 · 镜头作用域编排（C4 / FR-4）

- [ ] **T16 intent_llm（约束意图，禁绝对坐标）**
  - 目标：`orchestrate/intent_llm.py`：NL + 检索的资产/技法 → 约束式布局意图 JSON（relative/count/spacing/snap/forbidden_zones）。
  - 验收：输出 schema 合法；**断言不含绝对世界坐标**（静态校验）。
  - DoD：意图结构化、无坐标直出。
  - 依赖：T11、T15。

- [ ] **T17 solver（贴面/间距/碰撞/seed）**
  - 目标：`orchestrate/solver.py`：`trace_world` 贴面 + bounds 间距 + 碰撞/穿插 + forbidden_zones + seed 复现。
  - 验收：单测——给定意图+seed 产出确定 transform；穿插检测生效；同 seed 复现。
  - DoD：求解确定、防穿插。
  - 依赖：T16、T06。

- [ ] **T18 planner（ShotSpec→操作计划）**
  - 目标：`orchestrate/planner.py`：求解结果 + 相机 + fx 模板 → 操作计划 JSON（ShotSpec schema PRD §7.1），全路径过 `safety.assert_plan_safe`。
  - 验收：计划合法且写路径全 `/Game/AI_Drafts/`；含 technique_refs。
  - DoD：计划可执行、安全、可溯源。
  - 依赖：T17、T03。

---

## Epic E6 · 模板种子（C8 / FR-8）

- [ ] **T19 墨迹冲击 Niagara 模板 + 参数 schema**
  - 目标：`templates/ink_impact.py`：参数化（intensity/burst/lifetime/color/curl）；落 `/Game/AI_Drafts/Niagara/`，先 `GetSystemSchema/Topology` 再 `SetData`。
  - 验收：模板实例化为草稿 Niagara 或写 blocker report（schema/编译态）。
  - DoD：模板可被计划引用实例化。
  - 依赖：T06、T18。

- [ ] **T20 push-in 镜头模板**
  - 目标：`templates/push_in.py`：5 秒 push-in，focal 50mm，look_at hero；用 SequencerTools 落草稿 sequence。
  - 验收：草稿 sequence 约 5 秒、相机绑定，或 blocker report。
  - DoD：镜头模板可用。
  - 依赖：T06、T18。

---

## Epic E7 · 受控执行、CLI 与端到端（C5/C6/C7）

- [ ] **T21 driver（dry-run/execute/manifest/回滚）**
  - 目标：`driver.py`：plan→dry-run（列将执行写操作）→execute（MCP 写工具）→manifest+截图→回滚（删 draft / 还原 transform 快照）。
  - 验收：**AC-5**——两份 report 存在；失败定位到 tool/参数；原资产零误改；回滚可用。
  - DoD：执行闭环 + 证据 + 回滚。
  - 依赖：T18、T19、T20、T04。

- [ ] **T22 CLI**
  - 目标：`cli.py`：`catalog build` / `retrieve` / `kb ingest` / `kb query` / `shot plan` / `shot apply`(默认 dry-run，`--execute` 写)。
  - 验收：各子命令可跑；`shot apply` 默认不写、`--execute` 才写。
  - DoD：CLI 覆盖全流程。
  - 依赖：T21。

- [ ] **T23 端到端 M-loop（核心场景）**
  - 目标：跑通 PRD §3：NL「墨迹攻击 5 秒草稿镜头」→检索+技法+布局+模板→dry-run→execute→`/Game/AI_Drafts/` 草稿 sequence/Niagara + manifest + 截图。
  - 验收：**AC-7 + G5**——产出草稿 + manifest + 截图，原资产零误改。
  - DoD：一条命令产出一个可审草稿镜头。
  - 依赖：T22。

- [ ] **T24 故障注入与韧性**
  - 目标：模拟 MCP 断连/写失败/Niagara 不可建 → 产出 blocker report 而非卡死/假成功。
  - 验收：**G8**——故障下有 blocker report、流程优雅停止。
  - DoD：韧性达标。
  - 依赖：T21。

- [ ] **T25 Editor Utility Widget 壳（可选）**
  - 目标：UE 内多行输入 + 按钮 → 触发 CLI 流程。
  - 验收：编辑器内一键触发 §3 场景。
  - DoD：可选 UI 可用（不达成不阻塞 V1 验收）。
  - 依赖：T23。

---

## Epic E8 · 验收打包

- [ ] **T26 覆盖率与安全检查**
  - 目标：`pytest --cov` ≥80%；安全清单（无硬编码密钥/写路径断言/保护清单/本地零外发）全过。
  - 验收：**G6**。
  - 依赖：全部。

- [ ] **T27 Opus 验收材料**
  - 目标：汇总 `outputs/` 证据：检索 demo、KB 查询、端到端截图+manifest、两次 seed 复现对比、故障 blocker report、coverage 报告；写 `outputs/V1-acceptance-pack.md` 对照 PRD §8 八闸门逐条贴证据。
  - 验收：八闸门 G1–G8 逐条有证据链接。
  - DoD：Opus 可凭此包一次性验收。
  - 依赖：T26。

---

## 依赖速览（关键路径）

```
E0(T01-04) → E1(T05-06) → E2(T07-10) → E3(T11-12)
                                    ↘ E4(T13-15)
E3+E4 → E5(T16-18) → E6(T19-20) → E7(T21-24) → E8(T26-27)
```

E2/E4 可在 E1 之后并行；E5 需 E3+E4 就绪。无 MCP 时优先做 E0/E2 逻辑层（mock）、E4 知识库（纯本地）、E5 求解器（纯逻辑），把依赖 MCP 的 T06/T12/T19/T20/T21/T23 留到 UE 可连时。

## 验收对照（给 Opus）

| PRD 闸门 | 对应 Task |
| --- | --- |
| G1 边界 | T03、T18 |
| G2 证据 | T04、T21、T23 |
| G3 检索 | T11 |
| G4 知识库 | T15 |
| G5 端到端 | T23 |
| G6 质量 | T26 |
| G7 可复现 | T17 |
| G8 韧性 | T24 |
