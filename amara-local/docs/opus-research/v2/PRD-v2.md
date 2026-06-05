# 本地 Amara 平替 · V2 产品需求文档（PRD）

版本：V2.0-draft
日期：2026-06-05
作者：Opus
前置：V1 PRD（`PRD-v1.md`）+ 社区调研（`amara-research/`）+ 调研评审（`amara-research/opus-review/2026-06-05-research-package-review.md`）
状态：待 V1 签署后启动；本 PRD 定义「多后端落地」范围，避免重复造轮子

> **V2 的唯一主题**：把 `amara-research/` 调研的社区 MCP 方案**真正落地**为可用后端，让 amara_local 从「官方 MCP 单后端」升级为「多后端能力模型」——**复用社区成熟实现，而非自己重写编辑器控制层**。

---

## 1. 为什么要 V2（一句话）

V1 把 UE5.8 官方 MCP 当唯一执行后端。社区已有 VibeUE（服务层+skill packs）、Monolith（namespace 分发+Niagara HLSL）、StraySpark（生产安全包络）等成熟方案。**V2 不重写这些能力，而是把它们作为可插拔后端接入**——避免 amara_local 闭门造车重复实现 UE 控制层。

---

## 2. V2 范围

### 2.1 IN（V2 交付）

| 编号 | 能力 | 依据 |
| --- | --- | --- |
| V2-C1 | **后端抽象层** `backends/`：UEBackend 接口（initialize/inventory/classify/compile/call） | 02-fit-gap §3 |
| V2-C2 | **官方后端 adapter**：把现有 `mcp_client.py` 包成 `backends/official_ue58.py`，不改 V1 行为 | 03-roadmap R1 |
| V2-C3 | **backend inventory 工具**：对每个后端产 `backend_inventory.json`（endpoint/tools/读写分类/安全/probe 结果） | backend_inventory.schema.json |
| V2-C4 | **safety class 分级**：read_only/scene_write/asset_write/destructive/escape_hatch；escape_hatch 永不自动 execute | 02-fit-gap §3 |
| V2-C5 | **VibeUE read-only spike**：副本工程实测，只读 probe（manage_asset search / read_logs / screenshot / Niagara discovery） | 03-roadmap R2 + backends/vibeue.md |
| V2-C6 | **Monolith read-only spike**：discover/guide + offline query + 端口 9316 安全预检 | 03-roadmap R2 |
| V2-C7 | **context-layer 接入**：unreal-api-mcp / gdep 作为 ContextEvidence 来源，**不进 execute 路径** | 02-fit-gap + CLM-0014 |
| V2-C8 | **skill packs 化**：把 study 技法卡做成 VibeUE 式懒加载 skill packs（技法→后端能力映射） | 调研评审 §2.1 |

### 2.2 OUT（V2 不做）

- StraySpark / UE-MCP **接入**（license 门槛：StraySpark docs-locked、UE-MCP BUSL 商业 license）——只保留 risk_only 登记 + 安全概念借鉴，不写代码依赖。
- kvick-games / chongdashu 早期桥（WIP/实验，CLM-0013 已 reject）。
- 把任何后端的 raw `execute_python_code` / console 作为自动 execute 原语。
- 多后端「自动选优」——V2 后端切换必须显式开关，不做自动路由。
- 生成式 mesh、机器人物理等（仍是产品范围外）。

### 2.3 范围红线（继承 V1 + 新增）

1. **OperationPlan 仍是唯一事实源**：后端只负责把 canonical operation 编译成自己的 tool/action 调用，不引入第二事实源。
2. 任何后端进 execute 前必须产 `backend_inventory.json`（E3 本地 probe 证据）。
3. 写路径 `/Game/AI_Drafts/`、dry-run、manifest、rollback、截图——所有后端一视同仁。
4. escape_hatch（raw Python/console/destructive）永远需要单独审批，不进自动 execute。
5. license 不允许当前用途的后端，不进代码依赖（只进风险登记）。
6. 社区插件一律在**副本工程**实测，绝不在真实项目装。
7. context MCP 失败 → review flag / blocker，不静默 fallback。

---

## 3. 架构（V2 目标）

```
ShotSpec
  → local solver (V1 已有)
  → canonical OperationPlan (V1 已有，唯一事实源)
  → BackendRouter (V2 新增，显式选后端)
      ├─ backends/official_ue58.py   (V2-C2，默认，包现有 mcp_client)
      ├─ backends/vibeue.py          (V2-C5，read-only spike)
      └─ backends/monolith.py        (V2-C6，read-only spike)
  → BackendAdapter.compile(operation) → backend tool/action calls
  → manifest/report/blocker (V1 已有)

ContextLayer (V2-C7，旁路，不进 execute)
  ├─ unreal-api-mcp  → ContextEvidence(API 签名/deprecation)
  └─ gdep            → ContextEvidence(项目结构/影响面)
      → 供 planner/review 引用，失败即 blocker
```

```
amara-local/src/amara_local/backends/
├── __init__.py
├── types.py            # UEBackend / BackendSession / BackendInventory / ToolSafetyClass / BackendCall
├── router.py           # 显式后端选择
├── official_ue58.py    # V2-C2：包 mcp_client
├── probe.py            # V2-C3：inventory + read-only probe
├── vibeue.py           # V2-C5
└── monolith.py         # V2-C6
amara-local/src/amara_local/context/
├── __init__.py
├── types.py            # ContextEvidence
├── unreal_api_mcp.py   # V2-C7
└── gdep.py             # V2-C7
```

---

## 4. 功能需求与验收

### FR-V2-1 后端抽象（V2-C1/C2）
- 定义 `UEBackend` 协议（5 方法）。把 `mcp_client.py` 包成 `official_ue58.py`，**V1 scoped 测试不回退**。
- **AC**：现有 `shot plan`/`shot apply` 经 router→official backend 行为与 V1 一致；测试全绿。

### FR-V2-2 backend inventory（V2-C3）
- `backend inventory` 对后端产 `outputs/mcp-backends/<id>/inventory.json`：endpoint/transport/port/UE version/tool count/action count/categories/读写分类/auth/CORS/network binding/能否 screenshot/logs/dry-run/rollback/能否落 manifest。
- **AC（SG=E3）**：official_ue58 产出真实 inventory（UE 已在跑，不需新插件）；schema 符合 `backend_inventory.schema.json`。

### FR-V2-3 safety class（V2-C4）
- `classify_tool(tool_or_action)` → read_only/scene_write/asset_write/destructive/escape_hatch。
- execute 只允许 read_only + 受控 scene_write + 受控 asset_write；destructive/escape_hatch 标红需审批。
- **AC**：每个后端的每个被调用 tool 都有 safety class；escape_hatch 永不进自动 execute（测试断言）。

### FR-V2-4 VibeUE read-only spike（V2-C5）
- 副本工程装 VibeUE，连 `127.0.0.1:8088`，只跑：`manage_asset(search)`、`read_logs`、screenshot、Niagara 只读 discovery。**禁**：raw Python 写、asset delete/move、project settings。
- **AC（E3）**：产 `outputs/mcp-backends/vibeue/inventory.json` + 至少一个读操作落 manifest；API key/联网行为记录清楚；count drift 实测值记录。
- **stop**：API key 联网说不清发送内容 → 停。

### FR-V2-5 Monolith read-only spike（V2-C6）
- 副本工程，先做端口 9316 网络预检（是否监听非 loopback），再 `monolith_discover`/`monolith_guide`/offline query/Niagara discovery。
- **AC（E3）**：namespace action list 可压成 capability map；解决 README(1389)/About(1387) action count 差异；端口安全结论明确。
- **stop**：端口监听非 loopback 且无法收紧 → 停。

### FR-V2-6 context layer（V2-C7）
- `context/unreal_api_mcp.py`（UE API 防幻觉）+ `context/gdep.py`（项目结构）产 ContextEvidence，供 planner 引用。**不进 execute 路径。**
- **AC**：context MCP 输出独立于 OperationPlan；失败转 blocker 不静默；license（PolyForm 非商业/Apache）核对记录。

### FR-V2-7 skill packs（V2-C8）
- study 技法卡 → VibeUE 式懒加载 skill pack（技法 tag → 后端能力 + 模板候选）。规划时按需加载，不一次性灌 agent。
- **AC**：墨迹攻击/推镜等技法可作为 skill pack 被 planner 懒加载引用，溯源到 study card。

---

## 5. V2 新增闸门（G9–G11）

| 闸门 | 标准 |
| --- | --- |
| **G9 Backend Inventory** | 每个启用后端有 inventory.json + safety classification + read-only probe（E3 证据） |
| **G10 Backend Parity** | 同一 ShotSpec 至少经 official backend dry-run 通过；社区后端只在显式开关下可用，不自动路由 |
| **G11 Escape Hatch Control** | raw Python/console/destructive 永不自动 execute（测试断言 + 审计） |

> G9–G11 是 **V2 闸门**，不追溯进 V1。V1 仍以 G1–G8 签署。

---

## 6. 落地路线（对应调研 R0–R3）

| 阶段 | 内容 | 产物 | 前置 |
| --- | --- | --- | --- |
| **R0** | official_ue58 真实 inventory（不动生产线） | `outputs/mcp-backends/official_ue58_mcp/inventory.json`（E3） | UE 在跑 |
| **R1** | 后端抽象 + official adapter | `backends/{types,router,official_ue58,probe}.py`，V1 测试全绿 | R0 |
| **R2** | VibeUE + Monolith read-only spike（副本工程） | 两个后端 inventory（E3）+ 安全结论 | R1 + 副本工程 |
| **R3** | PRD DoD 修订 + skill packs + context layer | G9–G11 闸门生效 | R2 有证据 |

**严格顺序**：R0→R1→R2→R3。没有 R0/R1 的 E3 证据，不写社区后端代码；没有 R2 实测，不进 DoD。

### 当前实现状态（2026-06-05）

- `0970227 feat(amara): 增加 official UE5.8 MCP 后端盘点` 已实现 official R0 的可重跑工具路径：`amara-local/src/amara_local/backends/official_ue58.py`、`MCPClient.list_tools()`、`amara-local backend inventory` CLI，并用 schema 测试覆盖输出结构。
- `outputs/mcp-backends/official_ue58_mcp/inventory.json` 与 `read_only_probe.json` 已在本机 UE5.8 副本/PoC 工程真连 MCP 8586 产出并通过 schema 校验：`mcp_tools=62`，`current_level=/Game/Levels/MetaHumanSample`，`actors_count=51`，`assets_count=728`。
- 上述 runtime evidence 不提交到 git；Opus 在当前机器评审时可复核或重跑。它只满足 official R0 read-only probe，不满足 V1 G5 live execute proof。
- R1 的完整 `UEBackend` 协议、router、canonical operation compile 仍未落地；现有实现不改变 V1 `shot plan` / `shot apply` 行为。
- R2 社区后端 spike 仍未启动；VibeUE / Monolith 不得在 official R0 真实 probe 和 R1 边界清楚前接入代码。

---

## 7. 证据等级要求（继承调研方法论）

- 进 V2 DoD 的后端能力必须 **E3（本地 read-only probe）以上**。
- 社区后端的「工具数/action 数」只作复杂度信号，**不作质量指标**。
- license-locked / 商业 license 后端不进代码依赖。
- 所有 spike 在副本工程，绝不动真实项目。

---

## 8. 风险

| 风险 | 缓解 |
| --- | --- |
| 多后端引入复杂度爆炸 | OperationPlan 唯一事实源；后端只编译不扩语义；V2 只接 2 个社区后端 |
| 社区插件联网/安全 | 副本工程 + 端口预检 + stop condition + 不发送项目内容 |
| license 踩雷 | StraySpark/UE-MCP 只借鉴概念不接代码 |
| 调研停在「读 README」 | R0/R1/R2 必须产 E3 inventory 证据文件，否则闸门不开 |
| 偏离主线 | V2 在 V1 签署后启动；不与 V1 收尾抢资源 |

---

## 9. 启动条件

- ✅ V1 八闸门签署（当前卡 G5 live，见 `amara-local/opus-review/2026-06-05-v1-acceptance.md`）。
- ✅ 有 UE5.8 副本工程可装社区插件做 spike。
- V1 未签署前，V2 只做 R0（official inventory，不需新插件、不抢主线）。
