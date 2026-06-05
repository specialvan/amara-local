# HANDOFF · 本地 Amara 平替（amara_local / V1）

> 后续 Opus / Codex 接手本工程，**只读本文即可**。外部依赖 `study/` 的知识存储，本文 §8 一句交代清楚，无需跨读 study 文档。
> 最后更新：2026-06-05 ｜ 每轮结束时更新 §2 + §9。

---

## 1. TL;DR

本工程 `src/amara_local/` 是 Amara 的**本地平替插件**——叠加在 UE5.8 官方 MCP 之上，用自然语言 + 你的工艺把动漫影视的单镜头资产检索/装配/特效/相机低成本批量产出。定位：**受控「镜头作用域装配」AI 代理**——只造镜头里看得见的，不造可交互世界（见 06）。

外部依赖：`study/` 是知识供给侧，产出 `study/store/`；本工程 `knowledge/retrieve.py` 和 `assets/catalog.py` 只读消费。study 未就绪时用 fixture 开发。

---

## 2. 当前状态（事实，勿夸大）

| 项 | 状态 |
| --- | --- |
| PRD + 任务清单 | ✅ `v1/PRD-v1.md` + `v1/TASK-BACKLOG-v1.md`，四项决策已锁定 |
| 评审与战略（01–06） | ✅ 全部完成 |
| 代码 | 🟡 最小消费桩：`assets/catalog.py`(101L)、`knowledge/retrieve.py`(22L)；与 study 联调通过 |
| 编排/执行/模板/CLI | ❌ 未开工（Epic E1–E7） |
| 测试 | 🔴 零 |
| Opus 验收 | ✅ 2026-06-05 首轮 → `opus-review/amara_local/2026-06-05-codex-work-review.md` |

---

## 3. 文件地图

```
UE-AMARA/opus-research/
├── HANDOFF.md                      # 本文（接手唯一入口）
├── README.md                       # 全部文档索引
├── 01-amara-baseline-and-scope.md  # Amara 能力基线 / 平替边界
├── 02-opus-review.md               # 核心评审：四大硬伤 + 治理
├── 03-codex-dev-spec.md            # 早期 Phase A-E 规格(v1/ 取代)
├── 04-amara-deep-dive-and-ue-ai-mechanism.md
├── 05-vision-knowledge-base-and-roadmap.md
├── 06-film-vs-world-and-skill-mountain.md
└── v1/
    ├── PRD-v1.md                   # ★ V1 单一事实源
    ├── TASK-BACKLOG-v1.md          # ★ T01-T27 + runbook
    └── GOAL-NEXT.md                # 下一轮 /goal 精简指令

src/amara_local/                    # 代码（详见 §2 状态）
opus-review/amara_local/            # 已完成的评审报告
```

复用基建（只引用不重写）：`research/docs/ue5-ai-mcp/{toolset-field-guide,mcp-operations,opus-production-feasibility-review}.md`。

---

## 4. 已锁定决策（勿重新讨论）

1. 平替 = **MCP 编排层**，不复刻 Remote Execution 平行栈。
2. 范围 = **shot-scoped assembly**（影视镜头，非游戏世界）。
3. 集成 = 独立子包 `src/amara_local/`。
4. 编排 LLM = Codex 可调用的模型。
5. 种子模板 = 墨迹攻击冲击 Niagara。
6. UE 环境 = UE5.8 PoC 副本，端口 8586，长开。
7. embedding = 本地优先。

---

## 5. 红线（一票否决）

- 写路径 `/Game/AI_Drafts/`，actor 前缀 `AI_Draft_`。
- 默认 dry-run；`--execute` 才写。
- 每轮 manifest + ≥1 截图。
- 保护清单禁止覆盖。
- 本地模式零资产外发。
- 禁止：生成式 mesh、视口编辑、ControlRig 动画、机器人/数千关节、自由蓝图、PCG（V1 OUT）。

---

## 6. Codex 开发

按 `v1/TASK-BACKLOG-v1.md`：Epic E0→E8 / T01→T27，TDD、治理内建、不扩范围、反黑箱（遇阻写 `outputs/blockers/<task>.md` 停而不伪造）。当前最优先：补安全底座（safety→manifest→单测→mcp_client），见 `v1/GOAL-NEXT.md`。

---

## 7. Opus 验收

- **若代码未动**：读 `opus-review/amara_local/` 的最近评审报告了解现状，提示用户先让 Codex 补安全底座。
- **若 Codex 跑过**：按 `v1/PRD-v1.md` §8 八闸门 G1–G8 逐条验收，报告落 `opus-review/amara_local/`。**无截图/无 manifest 一律判未完成。**

---

## 8. 外部依赖

`study/` 工程产物 `study/store/` 被本工程只读消费。契约详见 `study/PRD.md` §5。study 未就绪时本工程用小 fixture 开发，不互相阻塞。

---

## 9. 下一步

- [ ] Codex 补 `safety.py` → `manifest.py` → 消费侧单测 → `mcp_client.py`（见 `v1/GOAL-NEXT.md`）
- [ ] 安全底座补完后攻编排/执行侧（E5–E7）
- [ ] Opus 按 G1–G8 验收首轮可签闸门

## 10. 记忆

`.claude/projects/.../memory/`：`amara-local-replacement`、`user-profile`、`ue58-mcp-governance`。
