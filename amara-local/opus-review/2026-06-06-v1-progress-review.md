# Opus 评审 · amara_local V1 · 阶段进度梳理与验收复核

日期：2026-06-06
评审人：Opus
被评审：Codex `src/amara_local/` V1 实现（含三工程拆分后 + UE 内置 Niagara 模板种子修复后）
规格依据：`docs/opus-research/v1/PRD-v1.md` §2 范围 / §4 FR-AC / §8 八闸门 G1–G8
前序报告：`opus-review/2026-06-05-codex-work-review.md`（首轮·骨架）、`opus-review/2026-06-05-v1-acceptance.md`（首版验收·5/2/1）

---

## 0. 一句话结论

**V1 仍不能签署。** 八闸门维持 **5 通过 / 2 部分 / 1 未通过**，唯一硬阻塞 **G5（UE live 端到端 execute + 真实截图）未闭合**。代码主线已全量铺开、质量高（repo 根目录 **117 passed / 94% 覆盖**，Opus 实跑确认），MCP 与真实 UE5.8（8586）握手已打通，但**从未真跑过一次 `--execute` 写入**——现有 live 产物只是一次 `dry_run`。

> 与 2026-06-05 验收裁决一致：差距 =「从 mock/dry-run 走到真机 execute」这一步 + 两个证据文件。

---

## 1. V1 范围交付盘点（PRD §2 IN：C1–C8 / FR-1–FR-8）

| 编号 | 能力 | 代码模块 | 实现度 | 备注 |
| --- | --- | --- | --- | --- |
| C1 / FR-1 | 资产智能目录 | `assets/catalog.py` `embedder_local.py` `store.py` | 🟢 闭环 | local-hash embedding（非真实 bge/CLIP），SQLite 落库，内容哈希增量 |
| C2 / FR-2 | 混合语义检索 | `retrieval/hybrid_rank.py` | 🟢 闭环 | 三路加权（manual>visual>text）+ 推荐理由 |
| C3 / FR-3 | 技法知识库 RAG | `knowledge/retrieve.py` `refs.py` `ingest.py` | 🟢 闭环 | 只读消费 amara-study store；technique refs 溯源字段 |
| C4 / FR-4 | 镜头作用域编排 | `orchestrate/solver.py` `planner.py` | 🟢 闭环 | 约束式布局意图→确定性 seeded 求解器→OperationPlan JSON |
| C5 / FR-5 | 受控执行与证据 | `driver.py` `manifest.py` `safety.py` | 🟡 代码闭环·证据缺 | plan→dry-run→execute→manifest→rollback 全实现；**缺真实 execute 证据** |
| C6 / FR-6 | MCP 客户端封装 | `mcp_client.py` `backends/official_ue58.py` | 🟢 闭环·已真连 | 真实 8586 握手 + 357 工具 + toolset 加载（read_only_probe.json 为证） |
| C7 / FR-7 | 最小 UI 壳 + 端到端 | `cli.py` | 🟡 CLI 全·E2E 缺 | 9 组命令齐全；**端到端核心场景未真机跑通** |
| C8 / FR-8 | 模板种子 | `templates/ink_impact.py` `push_in.py` | 🟢 闭环 | 墨迹冲击 Niagara + push-in 镜头，参数化；已改用 UE 内置模板种子（commit 0013bcd） |

**结论**：8 项能力中 6 项代码+证据闭环，C5/C7 卡在「真机 execute 证据」这一处共同缺口。**OUT 范围（产成式网格/视口编辑/ControlRig/世界仿真/自由 Blueprint）均未越界**，范围红线守住。

---

## 2. 八闸门验收复核（PRD §8 DoD）

| 闸门 | 判定 | 证据 / 缺口 |
| --- | --- | --- |
| **G1 边界** | 🟢 通过 | `safety.py` 实现 `assert_write_scope`/`assert_not_protected`/`validate_plan`；`test_safety.py` 正负例覆盖；写路径全断言 `/Game/AI_Drafts/` |
| **G2 证据** | 🟡 部分 | manifest 持久化齐全；但 live 产物 `screenshots: []` 空，**缺真实 editor 截图** |
| **G3 检索** | 🟢 通过 | 三路加权 + 理由（AC-2）；仍 fixture 级 local-hash embedding，PRD 本地优先下可接受，标注 V1.x 待升级真实 bge/CLIP |
| **G4 知识库** | 🟢 通过 | 只读消费 study store；plan 含技法溯源字段（AC-3） |
| **G5 端到端** | 🔴 **未通过** | **零真实 execute**。`outputs/amara-live-g5/live-g5-dry-20260605/` 为 `mode:dry_run`、`execute:false`、`tool_calls:[]`、`screenshots:[]`。`acceptance.py` 自判 `live_ready=False → G5 not_passed`。**V1 唯一硬阻塞** |
| **G6 质量** | 🟢 通过 | repo 根目录 **117 passed / 94% 覆盖**（Opus 实跑确认，非自述）；post-return 已收紧为 pytest/coverage + safety checklist |
| **G7 可复现** | 🟡 部分 | `solver.py` seeded 确定性有单测；**缺两次 seed 对比 acceptance 证据文件** |
| **G8 韧性** | 🟢 通过 | MCP 断连 / toolset 加载失败 / 未绑定操作 / 坏截图 payload 均有 blocker 测试；post-return 已收紧 blocker 报告，裸 `connection reset` 或缺参数上下文不再通过 |

**5 通过（G1/G3/G4/G6/G8）· 2 部分（G2/G7）· 1 未通过（G5）。**

Post-Opus return fix: V1 G4 acceptance no longer passes on a bare source-style `technique_ref`. Passing evidence must include Study skill-pack provenance in the plan and at least one provenance `card_id` matching the KB query result.
Post-Opus return fix: V1 evidence-root discovery now chooses a matching KB/plan provenance pair when several individually valid files exist, so stale KB query output cannot shadow the G4 plan evidence.

---

## 3. 本轮相对 2026-06-05 验收的增量

| 项 | 上一轮（06-05） | 本轮（06-06） |
| --- | --- | --- |
| 测试规模 | 113 passed / 95% | 117 passed / 94%（+backend inventory 4 测试） |
| MCP 真连 | 仅 mock | ✅ **真连 8586 成功**（read_only_probe.json：握手 + 357 工具 + toolset 加载） |
| 后端抽象 | 无 | ✅ `backends/official_ue58.py` 后端盘点（为 V2 多后端预留 adapter） |
| Niagara 模板种子 | 自造 | ✅ 改用 UE 内置模板种子（commit 0013bcd） |
| 三工程拆分 | 单包 | ✅ amara-local / amara-study / amara-research 拆分（commit e171b71） |
| G5 live | 无任何尝试 | 🟡 有一次 **dry_run plan**（含完整 Niagara/Sequencer 操作序列），但**未 execute、无截图** |

**判断**：本轮把「真连 UE」这一前置依赖打通了（MCP read-only 探针实测成功），并把 G5 的 execute 计划完整 dry-run 出来——**万事俱备，只差真按一次 `--execute`**。

---

## 4. 缺口清单（阻挡 V1 签署）

### 缺口 1（🔴 唯一硬阻塞）：G5 无真实 execute 证据
`outputs/amara-live-g5/` 只有 dry_run，`tool_calls:[]` 表示零真实 MCP 写回合，`screenshots:[]` 表示零截图。必须真连 UE5.8 跑一次 `shot apply --execute`，在 `/Game/AI_Drafts/` 实际产出墨迹冲击草稿 sequence/Niagara + 归档真实 editor 截图 + manifest。**直接撞 PRD 红线「无截图、无 manifest 不得宣称成功」。**

### 缺口 2（🟡）：G7 缺两次 seed 对比证据文件
solver 确定性有单测，但未生成「同 seed 两次 run 输出一致」的 acceptance 产物文件。

Post-Opus return fix: V1 acceptance now rejects bare `{"status":"passed"}` seed JSON. G7 only passes structured `amara_local.v1_seed_comparison` evidence with at least two runs, true operation-plan/placement matching flags, and identical operation-plan plus placement hashes across runs.

Post-Opus return fix: V1 G6 no longer passes on pytest and coverage text alone. It now also requires `amara_local.v1_safety_checklist` JSON with write-scope, protected-asset, dry-run-default, local-embedding, no-hardcoded-secret, and no-external-egress checks all passing.

Post-Opus return fix: V1 G2/G5 live evidence now requires blocker-free dry-run reports and blocker-free execute manifests (`blockers: []`). Evidence-root discovery prefers blocker-free execute manifests and binds screenshot evidence to the selected manifest, so blocked or stale traces cannot shadow the live proof.

Post-Opus return fix: V1 G2 dry-run evidence now requires `manifest_path` to resolve to a real dry-run manifest file with `mode=dry_run` and `blockers: []`. A report with only an embedded `manifest`, a missing manifest file, or an execute-mode linked manifest remains `not_passed`.

Post-Opus return fix: V1 G1 validates supplied plan write boundaries, and V1 G2 validates dry-run `planned_writes` with the same `/Game/AI_Drafts/` plus `asserted_scope=True` guard. Unsafe plan or dry-run write evidence remains `not_passed` even when pytest/coverage and live manifest evidence are otherwise green.

Post-Opus return fix: V1 G8 blocker reports now require blocker status, concrete failure reason, tool or operation context, and argument/parameter context. Generic failure text such as `# Blocker` plus `connection reset` remains `not_passed`.

### 缺口 3（🟡）：G3 检索为 fixture 级 embedding
`embedder_local.py` 是确定性 local-hash 桥接，非真实 bge-m3/CLIP。形容词/风格查询真实命中质量未验证。V1 可接受（PRD 标注本地优先），标注为 V1.x 待升级。

Post-Opus return fix: V1 G3 acceptance now rejects text-only retrieval demos. Passing evidence must include a visual reason, non-empty `score_breakdown.visual`, an existing thumbnail file, and positive three-axis bounds for at least one asset candidate.

### 缺口 4（🔧 工程脆弱点·三工程拆分引入）
`test_backend_inventory.py` 曾用相对路径 `amara-research/backend_inventory.schema.json` 读跨包文件：从 **repo 根**跑全绿（117 passed），从 **`amara-local/` 目录**跑则 `FileNotFoundError` 挂 1 个。拆三包后产生 cwd 耦合。

Post-Opus return fix: backend inventory schema is now vendored under `src/amara_local/backends/backend_inventory.schema.json` and loaded through `amara_local.backends.inventory_schema`, so current `amara-local` tests no longer depend on `../amara-research` dirty schema state.

---

## 5. 验收裁决

**不签署 V1 完成**，但**确认 V1 代码闭环达成、工程质量优秀、范围红线守住、MCP 真连打通**。

- 可签署（5）：G1 边界 · G3 检索 · G4 知识库 · G6 质量 · G8 韧性
- 部分（2）：G2 证据 · G7 可复现 —— 补证据文件即可闭合
- 未通过（1）：**G5 端到端** —— 必须一次真实 UE live `--execute`

**距 V1 签署 = 一次真机 execute（闭合 G5+G2）+ 两个证据文件（seed 对比闭合 G7、live acceptance pack 整体签署）。** 非大工程量，是「从 dry-run 走到真机」这一步。

---

## 6. 给 Codex 的收尾清单（闭合 V1）

| 优先级 | 动作 | 闭合闸门 |
| --- | --- | --- |
| 🔴 | 真连 UE5.8（8586）跑 `shot plan` + `shot apply --execute`，在 `/Game/AI_Drafts/` 产出墨迹冲击草稿 sequence/Niagara | G5 + G2 |
| 🔴 | 归档真实 editor 截图 + manifest 到 `outputs/`，喂 `acceptance pack --live-execution` | G5 / G2 |
| 🟡 | 生成两次 seed 对比证据文件 | G7 |
| 🟡 | 生成 live 版 `outputs/V1-acceptance-pack.md`，`overall_status=ready` | 整体签署 |
| 🔧 | 修 `test_backend_inventory` 的 cwd 耦合（锚定 `Path(__file__)`） | 质量加固 |

完成前 4 项，八闸门全绿，Opus 复验后签署。**在此之前 V1 目标保持 active，不宣称完成。**

---

## 7. 给用户的话

进度很健康：整条插件主线（目录/检索/知识库/编排/执行/模板/CLI）全铺开了，117 测试 94% 覆盖，是三个工程里代码质量最高的；这轮还把「真连 UE」这块硬骨头啃下来了（MCP 8586 握手 + 357 工具实测通）。**就差临门一脚**——需要你那台长开的 UE5.8 PoC 副本配合，让 Codex 真按一次 `shot apply --execute`、截一张图。这一步过了，V1 当场就能签。
