# GOAL · amara-local 生产逼近 · 通宵超大规模执行

日期：2026-06-06
执行体：Codex（多并行 sub-agent）
工作目录：`amara-local/`
前置：V1 主线已铺完（113 测试 / 95% 覆盖），唯一硬缺口 = G5 无真实 UE live 证据（见 `amara-local/opus-review/2026-06-05-v1-acceptance.md`）

---

## 0. 北极星（唯一成功标准）

连上**本机已开启**的 UE5.8 官方 MCP（`http://127.0.0.1:8586/mcp`），让 `amara_local` 通过**完整虚拟制片生产工作流**——
`自然语言 → OperationPlan → dry-run → execute → Sequencer/Niagara/相机/MRQ → 截图/渲染证据` ——
在 `/Game/AI_Drafts/` **批量产出真实草稿镜头**，且产出效果**逐轮迭代逼近对标 Amara 插件**。

**产出度量（只认这些，md 文档不算产出）：**
- `/Game/AI_Drafts/` 里真实草稿镜头数（sequence + Niagara）。
- 真实 editor 截图数（每镜头 ≥1）。
- ≥1 条多镜头 MRQ 渲染片段。
- 每镜头一份 manifest + 一条「对照对标自评分」。

---

## 1. 死护栏（非协商，烧 token 不得绕过）

来自 `config.py` / `safety.py`，违反任一即 **blocker 停止该 agent**，不得为产出绕过：

1. 写路径**只允许** `WRITE_SCOPE = /Game/AI_Drafts/`；execute 前必须 dry-run 通过 scope 断言。
2. `PROTECTED_ASSETS`（`/Game/Sequencer/MetaHumanSample_Sequence` 等）**零触碰**。
3. `escape_hatch`（raw `execute_python_code` / console / destructive / source-control / project settings）**永不自动 execute**，遇到即记 blocker 等人工。
4. 每次 execute **必须**产 manifest + 截图；失败即 blocker，**不静默 fallback、不重试绕过**。
5. 全程在 UE **副本/PoC 工程**内；不碰真实生产资产。

---

## 2. Phase 0 — 收口 G5（地基 · 串行 · 必须最先 · 单 agent）

> 没有一次真实 live execution 证据之前，Phase 1+ 全是 mock，**严禁进入**。

核心场景（PRD §3）：「用墨迹攻击技法，在角色侧后方做一条 5 秒漫画冲击草稿镜头」。

命令链（真实 CLI，照跑）：

```bash
# 1) 写 shot-spec（样例见 §6）
#    -> amara-local/outputs/specs/ink_impact_001.json

# 2) 生成计划（接 study 技法 store 做溯源；store 缺失则用 fixture）
amara-local shot plan \
  --shot-spec outputs/specs/ink_impact_001.json \
  --output outputs/plans/ink_impact_001.plan.json \
  --technique-query "墨迹冲击" \
  --technique-store-db ../amara-study/study/store/study.sqlite \
  --technique-limit 3

# 3) dry-run（不带 --execute，先验 scope 断言全过）
amara-local shot apply \
  --plan outputs/plans/ink_impact_001.plan.json \
  --output-root outputs/runs/ink_impact_001 \
  --trace-id ink_impact_001

# 4) 真机 execute（连 8586，产 AI_Drafts 草稿 + 截图 + manifest）
amara-local shot apply \
  --plan outputs/plans/ink_impact_001.plan.json \
  --output-root outputs/runs/ink_impact_001 \
  --trace-id ink_impact_001 \
  --execute --mcp-url http://127.0.0.1:8586/mcp

# 5) 喂验收（带真实 live 证据）
amara-local acceptance pack \
  --output outputs/acceptance/v1_live.json \
  --manifest outputs/runs/ink_impact_001/manifest.json \
  --screenshot outputs/runs/ink_impact_001/screenshot.png \
  --seed-comparison outputs/runs/ink_impact_001/seed_compare.json \
  --live-execution
```

**Gate（必须达成才进 Phase 1）：** `acceptance pack --live-execution` 判 `passed`；G5 拿到真实截图 + manifest；V1 可签。

---

## 3. Phase 1 — 技法广度（并行 · 烧 token 主力 · 6–8 agent）

开 **6–8 个并行 sub-agent**，每个 own 一个技法镜头，各跑独立闭环：

| agent | 技法镜头 | FX 模板 | 相机 |
| --- | --- | --- | --- |
| A1 | 墨迹冲击（基线，Phase 0 已通） | `niagara.ink_impact` | push_in |
| A2 | 推镜入场 | （现成 `push_in`） | push_in |
| A3 | 能量飞溅 | 新蒸馏 | orbit |
| A4 | 角色入场冲击 | 新蒸馏 | crane |
| A5 | 能量链/闪电链 | 新蒸馏 | track |
| A6 | 彼岸花/绽放型 FX | 新蒸馏 | push_in |
| A7+ | 从 study store 召回的其它高频技法 | 按需 | 按需 |

每 agent 的 loop（**每轮都真连 UE execute，不许空转生成文档**）：
```
召回技法(study只读) → 蒸馏/参数化模板 → plan → dry-run(scope过) →
execute(8586) → 截图 → 对照对标 Amara 自评(构图/节奏/FX强度/色彩) →
调参(intensity/burst/lifetime/color/curl...) → 重跑 → 直到达标或 blocker
```
新模板落 `amara-local/src/amara_local/templates/<name>.py`，**必须带单测**，保持现有测试全绿。

---

## 4. Phase 2 — 虚拟制片工作流（串行编排 · 真产出 · 1 orchestrator agent）

把 Phase 1 的多个达标草稿镜头**串成一条生产流水**：
- 多镜头 Sequencer 时间线（顺序 + 转场）。
- 每镜头相机运动（push_in/orbit/crane/track）。
- Niagara FX 挂载。
- **MRQ 渲一段短片**（如 15–30s）。

产出：`outputs/sequence/master_timeline.json` + 一段真实 MRQ 渲染片段 = 「跑通虚拟制片生产工作流」的铁证。

---

## 5. Phase 3 — 质量逼近闭环（并行迭代 · 持续烧到天亮）

对照对标 Amara 参考效果，逐镜头闭环逼近：
- 识别差距维度：构图布局 / 时序节奏 / FX 强度密度 / 相机语言 / 色彩。
- 迭代模板参数 + 布局求解，重跑 execute，累积 **before/after 截图对照**。
- 收敛信号 = 自评分上升 + 截图视觉差距缩小，**不是又写了一篇 md**。

---

## 6. 样例 shot-spec（照搬可跑）

```json
{
  "shot_id": "SHOT_AI_INK_IMPACT_001",
  "duration_seconds": 5,
  "host_level": "/Game/Levels/MetaHumanSample",
  "write_scope": "/Game/AI_Drafts/",
  "source_assets": ["/Game/Props/SM_InkShard"],
  "technique_refs": ["fx.ink_burst@tutorial_03#12:40"],
  "placements": [
    {"asset_query": "ink shard", "relation": "line", "target": "hero",
     "spacing_cm": 120.0, "snap": "floor"}
  ],
  "camera": {"type": "push_in", "focal_mm": 50, "look_at": "hero"},
  "fx": {"template": "niagara.ink_impact", "params": {"intensity": 0.8, "burst": 180}},
  "requires_human_review": ["composition"]
}
```

---

## 7. Anti-drift 红线（防止又跑偏成文档 / study / V2）

- **不碰 V2 多后端**（VibeUE/Monolith 接入是 V2，本 GOAL 只用官方 8586 单后端）。
- **不碰 study 全量转录**；study 仅作「按需只读技法检索」被调用，不在本 GOAL 内扩建。
- **不训练任何模型**；embedding 用现成（哈希/预训练 sentence-transformers），零训练。
- **产出 = AI_Drafts 真实草稿 + 真实截图 + MRQ 片段**；纯 md 文档不计产出。

---

## 8. DoD（通宵验收）

- [ ] `acceptance pack --live-execution` = `passed`，V1 可签。
- [ ] ≥5 个技法各有 live execute 真实截图证据。
- [ ] ≥1 条多镜头 MRQ 渲染片段。
- [ ] 全程 manifest 完整；`PROTECTED_ASSETS` 零改动；零 `escape_hatch` 自动执行。
- [ ] 新增模板均带单测，全套件保持绿。
- [ ] 每镜头一份「对照对标 Amara 自评分」，Phase 3 有 before/after 对照截图。
```
