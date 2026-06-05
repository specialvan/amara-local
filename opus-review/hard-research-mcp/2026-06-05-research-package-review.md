# Opus Review · research/hard-research-mcp · UE5 MCP 社区横向调研

日期：2026-06-05
评审人：Opus
被评审：Codex 产出的 `research/hard-research-mcp/` 调研包（17 文件：6 篇主文 + 5 篇 backend deep dive + 3 个 schema/seed + 方法论 + source registry + 评审模板）
触发：用户质疑「当前开发在闭门造车、重复造轮子——初版 PRD 只跟 Claude 确认需求就动工，没调研 UE5 社区,305 工具/VibeUE/kvick/strayspark 等社区 MCP 全没覆盖」

---

## 0. 总评：用户的质疑成立，调研包是正确且高质量的补救

| 维度 | 评级 | 说明 |
| --- | --- | --- |
| 用户质疑是否成立 | 🟢 **成立** | 初版 V1 PRD 确实把 UE5.8 官方 MCP 当唯一后端，零社区横向调研——这是真实的范围盲区 |
| 调研覆盖度 | 🟢 优异 | 9 个社区方案 + 官方基线，分 editor-control / context-layer 两类，无明显遗漏 |
| 证据诚实度 | 🟢 罕见的高 | E0–E5 五级证据分级，全部 backend 诚实标注「未安装、未本地 probe、E1 公开 claim」，不吹成实测 |
| 可执行性 | 🟢 强 | R0–R3 路线图 + backend_inventory schema + claim register，不是清谈，是可落地的接入框架 |
| 防自欺机制 | 🟢 优异 | 「禁止误写规则」「count drift 不许抹平」「license-locked 不进 DoD」——主动给自己设防 |
| 核心缺陷 | 🟡 有限 | 全部 E1（公开宣称），零 E3+（本地实测）；这是**诚实的现状**不是缺陷，但意味着结论暂不能进 DoD |

**一句话**：这不是又一摞漂亮文档。它是一份有方法论、有证据分级、有诚实边界、有可执行接入框架的真调研——而且直接证明了「我们之前确实输入面太窄」。**建议采纳其核心结论，按它修订 PRD。**

---

## 1. 先回答用户：我们之前是不是闭门造车？

**是，部分是。这是我（Opus）规划时的疏漏，我认。**

初版 `v1/PRD-v1.md` 的 FR-6/C6 写死「UE5.8 官方 MCP 客户端」，把官方 MCP 当成唯一执行后端。当时的依据是项目已有 `research/docs/ue5-ai-mcp/` 的官方 MCP 验证（296 工具），但**没有做社区横向**——VibeUE、Monolith、StraySpark、UE-MCP 这些成熟方案一个没进视野。

**但要澄清一点**：之前不是「完全没调研」。项目早期的 `research/docs/ue5-ai-mcp/github-niagara-particle-flow-research.md` 已经扫过 tumourlove/monolith、RonildoBraga/unreal-mcp、chongdashu 等——只是当时定位为「Niagara 参考」，没把它们当**执行后端候选**来系统评估。这次 `hard-research-mcp` 补的正是这个缺口：**从「后端选型」角度重新横扫社区。**

关于用户提的「305 个工具」：调研包 §3 诚实回应了——**没找到「305」这个固定数的可复验来源**，并列出所有可核验的真实数字（官方 296、StraySpark 359、UE-MCP 513+ actions、Monolith 29 tools/~1389 actions、VibeUE 10 tools/1049 methods）。这个处理是对的：不附和一个查无实据的数字，而是用实测 inventory 取代「工具数」做设计依据。

---

## 2. 调研发现的真正价值（不是「更多工具」）

调研最有价值的不是发现了一堆能抄的工具，而是**揭示了三个我们 PRD 里缺失的成熟模式**：

### 2.1 工具洪泛 → 命名空间分发 / 服务层（最重要）
- 我们的 PRD 默认「加载官方 toolset 暴露 296 个长名工具给 agent」。
- 社区已经解决了这个 context 污染问题：**Monolith 用 29 个 MCP tool + namespace dispatch 暴露 ~1389 actions**；**VibeUE 用 10 个 tool + discover-first + 34 个懒加载 skill packs 包住 1049 个方法**。
- 对我们的直接启发：技法知识库（study 的 TechniqueCard）正好可以做成 VibeUE 式的 **lazy-loaded skill packs**——「墨迹攻击/推镜/国漫 FX」按需加载，而不是一次性灌给 agent。**这把 study 和 amara_local 的关系从「数据消费」升级成「skill 分发」。**

### 2.2 生产安全包络（StraySpark）
- StraySpark 公开的 **Read/Scene/Destructive scope gates + dry-run preview + source-control aware + structured errors** 正是我们 manifest/rollback 的上位概念。
- 调研的处理很克制：**不接入（license-locked），但把这些安全概念转成我们的验收项**（02-fit-gap §3 的 5 级 safety class：read_only/scene_write/asset_write/destructive/escape_hatch）。这是「借鉴理念不依赖产品」的正确姿势。

### 2.3 上下文层 ≠ 执行后端（关键架构区分）
- unreal-api-mcp（UE API 防幻觉）和 gdep（项目结构分析）**不控制编辑器**，调研明确把它们划为「context layer」，**禁止它们进 execute 路径**，只产 ContextEvidence 供规划/review。
- 这个区分我们 PRD 里完全没有，但很重要——否则 agent 会把「查 API 文档」和「写 UE 资产」混成一类后端。

---

## 3. 证据质量抽查（我做了独立验证）

调研声称的 GitHub 元数据，我用代理独立核对了两个样本：

| 仓库 | 调研 source-registry 记录 | 我实测（2026-06-05） | 一致？ |
| --- | --- | --- | --- |
| tumourlove/monolith | 147 stars, MIT, push 2026-06-02 | 147 stars, MIT, 2026-06-02 | ✅ 完全一致 |
| kevinpbuckley/VibeUE | 221 stars, MIT | 221 stars, MIT | ✅ 完全一致 |

**结论**：Codex 是真去抓了 GitHub API，不是编数字。source-registry 的 47 行外部来源表 + GitHub 快照表可信。这是判断「真调研 vs 幻觉文档」的关键证据——**通过**。

---

## 4. 诚实度评估（这是本包最强的部分）

调研主动给自己设了多重防自欺机制，难得：

1. **E0–E5 证据分级**（方法论 §1）：明确规定「进 PRD 闸门必须 E4，默认能力候选必须 E5」，而**当前所有 backend 只有 E1**——等于自己声明「这些结论还不能进 DoD」。
2. **禁止误写规则**（方法论 §3）：6 条红线，包括「不把 README 宣称写成已验证」「不把 tool count 当质量指标」「不把 UE5.7 插件推定兼容 UE5.8」。
3. **count drift 保留**：VibeUE 三处来源数字打架（30/1030 vs 31/1049 vs 30/1020），调研**不抹平**，专门立 CLM-0009 记录差异，要求实测。
4. **license 硬门槛**：UE-MCP 是 BUSL-1.1 商业 license、unreal-api-mcp 是 PolyForm 非商业、StraySpark 文档 license-locked——全部诚实标注，且规定「license 不允许当前用途即 stop」。
5. **调研边界自曝**（source-registry §调研边界）：「本轮没有安装任何插件到本机 UE 副本」「StraySpark 详细 API locked」「305 工具查无实据」「gdep 的 GitHub API 返回 403」。

**这种主动暴露不确定性的写法，比 study 那边的轻量证据还要严谨。**

---

## 5. 缺陷与风险（有限，但要讲清）

| # | 问题 | 严重度 | 说明 |
| --- | --- | --- | --- |
| 1 | 全部 E1，零 E3+ | 🟡 中 | 所有 backend 结论都是「公开宣称」，没有一个做过本地 probe。**这不是错（诚实标注了），但意味着现在不能据此改 DoD，只能改「调研闸门」**。R0 必须真跑起来。 |
| 2 | 又是一个纯文档工程 | 🟡 中 | 17 个文件全是 md/json，零代码。调研本身合理，但**要警惕变成第三个「只写文档不落地」的工程**——R0 的 backend_inventory probe 必须实际执行，否则这包就停在「读了一堆 README」。 |
| 3 | 时机问题 | 🟢 低 | Codex 在 amara_local 主线还没补完安全底座时,又开了这个调研工程。方向对,但**优先级要排清楚**：调研是「修正方向」,不能变成「再次绕开 amara_local 编排主线」的借口。 |
| 4 | 多后端抽象的复杂度风险 | 🟡 中 | 02-fit-gap 提的 `UEBackend` 抽象（initialize/inventory/classify/compile/call）是对的，但**V1 不该立刻上多后端**。应按 03-roadmap：先把现有 MCPClient 包成 `official_ue58.py` 单后端 adapter，验证抽象不破坏现有测试，再谈第二后端。 |

---

## 6. 对 PRD 的修正建议（采纳调研结论）

调研自己提的 PRD 修正（README §对现有 PRD 的直接修正建议、02 §6）我**基本认可**，细化为：

1. **FR-6/C6 改写**：从「UE5.8 MCP 客户端」→「UE 控制后端抽象，默认 backend=official_ue58_mcp」。✅ 采纳。
2. **新增 backend_inventory.json 证据要求**：每个候选后端记录 endpoint/tool count/读写分类/安全控制/实测结果。✅ 采纳。
3. **新增 safety class 分级**：read_only/scene_write/asset_write/destructive/escape_hatch，escape_hatch 永不自动 execute。✅ **强烈采纳**——这比现有 PRD 的 dry-run/execute 二分更细，是真正的安全升级。
4. **context layer 与 execute backend 分离**：新增 ContextEvidence 概念，context MCP 不进 execute 路径。✅ 采纳。
5. **新增闸门 G9/G10/G11**（backend inventory / parity / escape hatch control）：✅ 采纳，但**G9–G11 是 V2 闸门**，不阻塞 V1。V1 仍只需 G1–G8 + 把 MCPClient 包成单后端 adapter。
6. **license/未实测工具不进 DoD**：✅ 采纳，写进 PRD 红线。

**关键约束**：这些修正**不能拖慢 amara_local 编排主线**。正确顺序是——先按 6-agent 指令补完 amara_local 安全底座 + 编排（让单后端 V1 能跑通），R0 backend probe 作为**并行的副线**推进，等 R0 有了真实 inventory 证据，再在 V2 引入多后端。

---

## 7. 给 Codex 的下一步（research 线）

| 优先级 | 动作 | 产物 |
| --- | --- | --- |
| 🔴 | R0 对 official_ue58_mcp 跑真实 inventory（这个不需要新插件，UE 已在跑） | `outputs/mcp-backends/official_ue58_mcp/inventory.json`（E3 证据） |
| 🟡 | 把现有 `mcp_client.py` 包成 `backends/official_ue58.py` 单后端 adapter，原测试全绿 | R1 第一步 |
| 🟡 | VibeUE/Monolith 在**副本工程**做 read-only probe（用代理可访问 GitHub，但要副本工程实测才升 E3） | backend inventory E3 |
| ⚪ | StraySpark/UE-MCP 暂缓（license 门槛），只保留 risk_only 登记 | — |

**stop condition 已写好**（03-roadmap §Stop Conditions）：插件要联网授权说不清发送内容、无法限制写路径到 AI_Drafts、无法区分读写、安装会改真实工程、license 不允许——任一触发即停。这些守住了。

---

## 8. 结论与签署

**采纳。** 这份调研：
- ✅ 证明了用户的质疑成立——我们之前后端输入面确实太窄。
- ✅ 用真实抓取的 GitHub 数据 + 公开文档系统横扫了 9 个社区方案，无明显遗漏。
- ✅ 证据分级诚实，主动暴露「全部 E1 未实测」「license 风险」「count drift」「305 查无实据」。
- ✅ 给出可执行的 R0–R3 接入框架和 backend_inventory schema，不是清谈。

**核心结论可信，建议据此修订 PRD（FR-6 后端抽象 + safety class + context/execute 分离 + G9–G11 V2 闸门）。**

**但守住两条**：
1. 调研结论目前全是 E1，**不能进 V1 DoD**，只能修订方向 + 立 V2 闸门。要进 DoD 必须 R0 跑出 E3 本地 probe。
2. 这是**修正方向的副线**，不能成为再次绕开 amara_local 编排主线的借口。主线优先级不变：先按 6-agent 补完安全底座 + 编排，让单后端 V1 跑通。

**签署**：调研质量通过，方向修正采纳，PRD 修订建议采纳（V1 改 FR-6 措辞 + 立 V2 多后端闸门，不扩 V1 DoD）。
