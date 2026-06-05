# HANDOFF · 本地 Amara 平替（amara_local / V1）

> 这是给**后续 Opus 会话**的自动交接。读完本文即可接手，无需人工交接。
> 最后更新：2026-06-05 ｜ 维护：每轮结束时更新「当前状态」与「下一步」两节。

---

## 1. TL;DR（你接手的是什么）

用户在做 Amara（01C 的 UE AI 插件）的**本地平替**，目标是把动漫影视制作的多团队流程压成「一人 + AI」生产线、降本到 Codex token 级。本工程是平替插件本体 `src/amara_local/`，定位：**叠加在 UE5.8 官方 MCP 之上、由「技法知识库 + 资产智能」驱动的、面向影视的受控「镜头作用域装配」AI 代理**。

配套的知识供给侧是独立工程 `study/`（见 `study/HANDOFF.md`）。

## 2. 当前状态（事实，勿夸大）

| 项 | 状态 |
| --- | --- |
| 评审与战略文档（01–06） | ✅ 完成 |
| V1 PRD + 任务清单（v1/） | ✅ 完成，四项决策已锁定 |
| **代码 `src/amara_local/`** | 🟡 已有最小只读消费端：`knowledge.retrieve`、`assets.catalog`；完整 V1 编排/UE 写入闭环未完成 |
| Codex 开发 | 🟡 `study/` 知识供给侧已跑多轮；amara_local V1 主线仍需按 backlog 从治理骨架补齐 |
| Opus 验收 | ✅ 2026-06-05 首轮评审完成，报告 → `opus-review/amara_local/2026-06-05-codex-work-review.md` |

**一句话**：规划完成，知识供给侧和 amara_local 最小只读联调已建立；完整 V1 插件闭环仍未完成。下一步是保留现有只读端，按 `v1/TASK-BACKLOG-v1.md` 从治理骨架、manifest、安全边界、UE 执行闭环补齐。新 Opus 接手先读 `opus-review/` 当前评审结论。

## 3. 文件地图

```
UE-AMARA/opus-research/
├── README.md                       # 包索引 + 给 Codex 最短路径
├── 01-amara-baseline-and-scope.md  # Amara 能力基线 / 平替能不能做什么
├── 02-opus-review.md               # 核心评审:四大硬伤 + 治理 + 8 问
├── 03-codex-dev-spec.md            # 早期 Phase A-E 规格(已被 v1/ 收口取代)
├── 04-amara-deep-dive-and-ue-ai-mechanism.md  # Amara 机制 + 5.7/5.8 澄清(一手证据)
├── 05-vision-knowledge-base-and-roadmap.md     # 生产力定位 + 技法知识库
├── 06-film-vs-world-and-skill-mountain.md      # 影视≠世界 + 技能山两半(范围收窄)
├── HANDOFF.md                      # 本文
└── v1/
    ├── PRD-v1.md                   # ★ V1 单一事实源(范围/FR/NFR/schema/8闸门)
    └── TASK-BACKLOG-v1.md          # ★ Codex 执行清单 T01-T27 + 自驱动 runbook
```
复用基建（不重写）：`research/docs/ue5-ai-mcp/{toolset-field-guide,mcp-operations,opus-production-feasibility-review}.md`。

## 4. 已锁定决策（勿重新讨论）

1. 平替 = **MCP 编排层**，不另起 Remote Execution 平行栈（复用 UE5.8 官方 MCP 296 工具）。
2. 范围 = **shot-scoped assembly（镜头作用域装配）**，不造可交互世界；做影视镜头不做开放世界（见 06）。
3. 集成 = 独立子包 `src/amara_local/`，与 `ue5_mangju_pipeline` 并存。
4. 编排 LLM = Codex 自身可调用的模型。
5. 种子技法/模板 = 墨迹攻击冲击 Niagara（T19）。
6. UE 环境 = UE5.8 PoC 副本长开，端口 8586。
7. embedding = 本地优先（bge-m3 + 本地 CLIP），云端默认关。

## 5. 不可逾越的红线（验收一票否决）

- 写路径只准 `/Game/AI_Drafts/`；关卡 actor 前缀 `AI_Draft_`。
- 默认 dry-run，须显式 `--execute`。
- 每轮 manifest + ≥1 截图，否则视为未完成。
- 保护清单（默认含 `MetaHumanSample_Sequence`）禁止覆盖。
- 本地 embedding 模式资产不出本机。
- 禁止：生成式 mesh、视口编辑、ControlRig 动画、机器人/数千关节、自由 Blueprint graph、PCG（均 V1 OUT）。

## 6. Codex 该做什么

按 `v1/TASK-BACKLOG-v1.md`：Epic E0→E8 / T01→T27，TDD（≥80% 覆盖）、治理内建、不扩范围、反黑箱（遇阻写 `outputs/blockers/<task>.md` 并停，不伪造成功）。无 MCP 时先做离线逻辑层（E0/E2 mock、E4 知识库、E5 求解器）。

注意：仓库里已有 `src/amara_local/knowledge/retrieve.py` 与 `src/amara_local/assets/catalog.py`，它们是 `study/` 侧产物的只读消费端。启动 V1 主线时应复用它们，不要按旧 backlog 误判为完全空目录后覆盖。

## 7. Opus 进来该做什么

- **先读根入口**：`OPUS_REVIEW_HANDOFF.md` 给出本轮暂停点、阅读顺序和评审口径。
- **若 V1 闭环未动**：确认用户是否要让 Codex 继续补 V1 治理骨架；没有则只评审当前规划、只读消费端和 `study/` 验收包，不要判完整 V1 通过。
- **若 Codex 跑过**：读 `outputs/V1-acceptance-pack.md`（T27 产物），按 **PRD §8 八闸门 G1–G8** 逐条验收：
  - G1 边界(写路径/保护清单静态测试) · G2 证据(dry-run+execute report+manifest+截图) · G3 检索(形容词查询命中) · G4 知识库(计划含溯源) · G5 端到端(NL→草稿镜头,原资产零误改) · G6 质量(≥80%覆盖+安全清单) · G7 可复现(同seed) · G8 韧性(故障出blocker非假成功)。
  - **无截图/无 manifest 一律判未完成**。验收报告落 `claude-review/`（按全局 CLAUDE.md 规则 2）。

## 8. 跨工程关系

- `study/`（知识引擎）是生产者，产出 `study/store/`；本工程 `knowledge/` 是**只读消费者**（V1 FR-3）。store 未就绪时用小 fixture 开发，两工程可并行通宵跑。
- 资产包（小行星等）由 study 编目后进本工程资产目录（V1 FR-1 共享格式）。

## 9. 未决 / 下一步

- [ ] 复核 `src/amara_local` 现有只读端，按 v1 backlog 补 V1 治理骨架与 UE 执行闭环。
- [ ] （可选）用户要求时生成仓库根 `KICKOFF.md` 双工程启动指令。
- [ ] Opus 先按 `OPUS_REVIEW_HANDOFF.md` 接入评审；Codex 首轮 V1 闭环跑完后再验收 G1–G8。

## 10. 记忆与背景

项目记忆（`.claude/projects/.../memory/`）：`amara-local-replacement`、`user-profile`、`ue58-mcp-governance`、`study-knowledge-engine`。一手背景在 02/04/06 三篇。
