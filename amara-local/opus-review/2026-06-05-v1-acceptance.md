# Opus 验收 · amara_local V1 · 六路 agent 产出

日期：2026-06-05
验收人：Opus
验收对象：Codex 六路并行 agent + 后续补全的 `src/amara_local/` V1 实现
验收标准：`UE-AMARA/opus-research/v1/PRD-v1.md` §8 八闸门 G1–G8

---

## 0. 验收结论

| 项 | 结果 |
| --- | --- |
| 代码规模 | 14 源模块 + 16 测试文件（远超 6-agent 那批，已全量铺开编排/执行/模板/CLI） |
| 测试 | ✅ **113 passed，覆盖率 95%**（Opus 本地实跑确认，非 Codex 自述） |
| 八闸门 | 🟡 **6 通过（含部分）/ 1 部分 / 1 未通过** |
| V1 整体 | ⚠️ **代码闭环完成，但未达「V1 可签署」——卡在 G5（UE live 端到端）** |

**一句话**：6-agent 不仅补完了安全底座，Codex 还把整条编排→执行→模板→CLI 主线全铺开了，113 测试全绿、95% 覆盖，工程质量高。但 **V1 不能签署完成**——因为 G5 要求「真连 UE 产出草稿镜头 + 真实截图」，目前全是 fixture/mock，没有一次真实 UE live 执行证据。这是诚实的缺口，acceptance.py 自己也把 G5 判为 `not_passed`。

---

## 1. 我做的独立验证（不是听 Codex 自述）

```
python -m pytest src/amara_local/tests/ -q --cov=src/amara_local --cov-report=term
→ 113 passed in 0.64s, TOTAL 95%
```

逐模块覆盖率抽查：solver 100%、safety 92%、manifest/config/catalog/retrieve 100%、driver 99%、cli 99%、mcp_client 99%、templates 87–94%。**无低覆盖死角，测试是真的。**

---

## 2. 八闸门逐条验收

| 闸门 | 判定 | 证据 / 缺口 |
| --- | --- | --- |
| **G1 边界** | 🟢 通过 | `safety.py` 实现 `assert_write_scope`/`assert_not_protected`/`validate_plan`，`test_safety.py` 覆盖正负例；写路径断言 `/Game/AI_Drafts/`、保护清单生效 |
| **G2 证据** | 🟡 部分 | `driver.py` 写 plan/report/manifest/blocker，能持久化 MCP image payload；**但截图是 fake payload，缺真实 UE editor 截图** |
| **G3 检索** | 🟢 通过 | `retrieval/hybrid_rank.py` 三路加权（manual/visual/text）+ 理由输出；`assets/store.py` SQLite embedding；`test_hybrid_rank.py` 验证。⚠️ 仍是 fixture 级 local-hash embedding，非真实 bge/CLIP |
| **G4 知识库** | 🟢 通过 | `knowledge/retrieve.py` 只读消费 study store；`refs.py` 转 technique refs；`ingest.py` 非侵入入库交接 |
| **G5 端到端** | 🔴 **未通过** | **零 connected-UE 证据**。无一次真实 NL→plan→execute→draft sequence/Niagara→screenshot。acceptance.py 自判 `not_passed`。**这是 V1 唯一硬缺口** |
| **G6 质量** | 🟢 通过 | 113 passed / 95% 覆盖，Opus 实跑确认 |
| **G7 可复现** | 🟡 部分 | `solver.py` seeded placement 确定性有测试；**缺两次 seed 的 acceptance 对比证据文件** |
| **G8 韧性** | 🟢 通过 | MCP failure / toolset load failure / unbound operation / invalid screenshot payload 都有 blocker 测试；⚠️ 缺 live UE failure injection |

**通过：G1/G3/G4/G6/G8（5）；部分：G2/G7（2）；未通过：G5（1）。**

---

## 3. 已实现内容盘点（确认非空壳）

| 层 | 模块 | 状态 |
| --- | --- | --- |
| 治理 | config / safety / manifest / acceptance | ✅ |
| 执行 | driver（dry-run/execute/manifest/blocker/截图/回滚/toolset 加载） | ✅ |
| MCP | mcp_client（initialize/initialized/tool call/SSE-by-id/只读盘点/截图 wrapper） | ✅ |
| 资产 | catalog / embedder_local / store / retrieval/hybrid_rank | ✅ |
| 知识 | knowledge/retrieve / refs / ingest | ✅ |
| 编排 | orchestrate/solver（count/spacing/forbidden/snap/avoid_intersect）/ planner（ShotSpec→OperationPlan） | ✅ |
| 模板 | templates/ink_impact（Niagara）/ push_in（Sequencer） | ✅ |
| CLI | acceptance pack / catalog build·index / retrieve / kb ingest·query / shot plan·apply·rollback | ✅ |

**首轮评审（说编排/执行未开工）已彻底过时**——Codex 把整条主线全实现了。

---

## 4. 关键缺口（阻挡 V1 签署）

### 缺口 1：G5 无 UE live 证据（唯一硬阻塞）
所有执行路径都用 fixture/mock 验证，从未真连 UE5.8 在 `/Game/AI_Drafts/` 实际产出草稿 sequence/Niagara + 截图。**这是 PRD 红线「无截图无 manifest 不得宣称成功」的直接体现。** 必须做一次真实 live `shot apply --execute` 并归档 manifest + editor 截图。

### 缺口 2：G3 检索是 fixture 级 embedding
`embedder_local.py` 是确定性 local-hash bridge，服务 fixture 和本地优先原则，**不是真实 bge-m3/CLIP**。形容词/风格查询的真实命中质量未验证。V1 可接受（PRD 标注本地优先），但要标注为 V1.x 待升级。

### 缺口 3：G7 缺两次 seed 对比证据文件
solver 确定性有单测，但没生成「同 seed 两次 run 输出一致」的 acceptance 证据文件。补一个 seed-comparison 产物即可闭合。

---

## 5. 验收裁决

**不签署 V1 完成**，但**确认 V1 代码闭环达成、工程质量优秀**。

可签署（5 闸门）：G1 边界、G3 检索、G4 知识库、G6 质量、G8 韧性。
部分（2 闸门）：G2 证据、G7 可复现——补证据文件即可闭合。
未通过（1 闸门）：**G5 端到端**——必须一次真实 UE live 执行。

**距离 V1 可签署的差距 = 一次真连 UE 的端到端跑通 + 两个证据文件（seed 对比、真实截图）。** 不是大工程量，是「从 mock 走到真机」这一步。

---

## 6. 给 Codex 的收尾清单（闭合 V1）

| 优先级 | 动作 | 闭合闸门 |
| --- | --- | --- |
| 🔴 | 真连 UE5.8（8586），跑一次 `shot plan` + `shot apply --execute`，在 `/Game/AI_Drafts/` 产出墨迹冲击草稿 sequence/Niagara | G5 + G2 |
| 🔴 | 归档真实 editor 截图 + manifest 到 `outputs/`，喂给 `acceptance pack --live-execution` | G5/G2 |
| 🟡 | 生成两次 seed 对比证据文件 | G7 |
| 🟡 | 生成 `outputs/V1-acceptance-pack.md`（live 版），overall_status=ready | 整体签署 |

完成这 4 项，V1 八闸门全绿，Opus 复验后签署。**在此之前，目标保持 active，不宣称 V1 完成。**

---

## 7. 给用户的话

6-agent 这轮非常成功——不只补完了我要求的安全底座，Codex 顺势把整条插件主线（编排/执行/模板/CLI）全铺开了，113 测试 95% 覆盖，是这三个工程里代码质量最高的。**唯一差的是「从 mock 走到真机」**：需要你那台长开的 UE5.8 PoC 副本配合，让 Codex 真跑一次端到端、截一张图。这一步过了，V1 就能签。
