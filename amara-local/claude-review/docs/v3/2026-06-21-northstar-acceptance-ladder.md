# 北极星与验收阶梯 — 一人+codex+UE5.8 MCP 现实能到什么水平

- 日期:2026-06-21
- 作者:Claude (Opus) 代理
- 目的:回答"市面成熟方案 UE5.8 能到什么水平 / 接入 MCP 应达什么标准 / codex 分步推进的验收标准是什么"
- 证据基:`amara-research/toon/16-mature-ue5-animation-casebook.md`(Grade A 案例)、`toon/17-2026-market-pipeline-addendum.md`(S17-S76 spike 实证)、`02-amara-fit-gap.md`

---

## 0. 先消除迷茫:把"水平"拆成三层

| 层 | 是什么 | UE5.8 + MCP 能做到吗 | 谁来决定质量 |
| --- | --- | --- | --- |
| **编排层** | 自动建场景/Sequence、批量镜头、渲染管线、资产库、回滚、证据 | **能,且这是 amara_local + codex 的主战场** | 工程(codex 可持续推进) |
| **内容层** | 真实 mesh/角色、NPR 材质、灯光环境、可见 FX | **能驱动,但要先有资产/材质/技法素材** | 资产+技法(需采购/自建) |
| **定稿层** | 番剧级最终帧、角色表演系统、整季资产 | **不能靠 MCP 抄近路** | 大团队的美术/灯光/角色产线 |

**核心认知:MCP 的价值在"编排层",不是"定稿层"。** 你迷茫,是因为把"工作室团队的定稿质量"当成了 MCP 应该给的东西——它给不了,任何后端都给不了。MCP 能给的是**让一个人把短镜头工厂自动化、可审计、可复利**。

---

## 1. 市面成熟方案 UE5.8 到底到什么水平(证据校准)

| 案例 | 证据级 | 证明了什么 | 但**不**证明 |
| --- | --- | --- | --- |
| Gundam: Requiem for Vengeance | A | UE5 做完整 6 集 ×30min 番剧(机甲/战场) | 不证明 toon/cel、不证明低成本、不证明一人 |
| Secret Level (Blur) | A | 15min 播出级,引擎出最终帧,**~50 人,70 shots/周** | 一人无法复刻整体质量 |
| War Is Over! (Weta) | A | 11min 风格化短片获奖,214 shots/222 assets | 不证明低成本/一人 |
| **BellyFant** | A/B | 4 人小团队,**一人 8-10 shots/天** | 不证明复杂角色/hero Niagara 同速 |
| **Silly Crocodile** | A/B | **一人**写故事+配音+UE 动画,**几天一集** | 不证明复杂动作/番剧质量 |
| Daughter of the Inner Stars | A/B | 小团队 50min,MetaHuman+mocap+轻 AI 风格化 | AI pass 不进确定性回归 |

**结论:**
- UE5.8 做番剧级动漫**已被反复证明可行**(Gundam/Secret Level/War Is Over),但那是**大团队 + 强资产 + 角色表演系统**的结果。
- **一人路线真实存在且有公开证据**(BellyFant、Silly Crocodile),但它的形态是**短镜头、简单角色、高吞吐、实时 review**,不是大厂最终帧。
- UE5.8 的 MCP 是**新且实验性**的(2026-05 才出),适配层仍在成熟——这意味着 codex 要持续维护 adapter,不要指望官方面一次到位。

---

## 2. 你现在的真实位置(amara-research 实证)

amara-research 的 S0-S76 spike 已经把**编排层的管道**打通到相当深:
- ✅ command-line MRQ 能输出**非黑 PNG + SHA-256 hash**(S17)
- ✅ 2D FX 双卡(focus burst + sword slash)同帧可见(S19)
- ✅ Movie Graph graph-bound 执行 + callback receipt + beauty/debug 分层输出(S45-S49)
- ✅ production compositing 语义 + 参考合成 + review packet + 质量准则(S50-S57)
- ⛔ **project-owned 可见 Niagara 仍被 MSVC toolchain 卡死**(S11/S44/S58/S76:需 MSVC `14.50.35717` 或 `clang-cl`,本机缺)
- ⛔ **完整 human art-direction review 结果 / production compositing validation 仍 pending**

**翻译成人话:做镜头工厂的"水管"已经接好了;但"出好看的画面"还差三件事——真实资产/材质、修 C++ 工具链让 Niagara 可见、人工美术终审。**

---

## 3. 北极星(现实可达的目标)

> **一人 + codex + UE5.8 MCP = "可审计的国漫短镜头工厂"。**
> 稳定产出"有真实资产、有 toon 上色描边、有灯光环境、有可见 FX、有终帧渲染证据"的**短镜头**,每一步可审计、可复利、可回滚。
> **对标 BellyFant / Silly Crocodile 的一人吞吐,不对标 War Is Over / Secret Level 的大团队最终帧。**

不要把"番剧定稿质量"设为近期目标——那是 L5(见下),受资产/工具链/人工美术多重门槛限制。

---

## 4. 验收阶梯(codex 一级一级爬,每级有可量化 DoD)

| 级 | 名称 | 能力 | 验收标准(DoD) | 状态 |
| --- | --- | --- | --- | --- |
| **L0** | 可执行编排骨架 | 灰盒子+裸点光+编辑器截图,安全门禁 | V1 G1-G8 pass;executed/operations/blockers/screenshot 可复现 | ✅ 已达 |
| **L1** | 可看镜头 | 真实 mesh + NPR toon 上色描边 + 完整灯光环境 | GV1-GV3 通过 + 视觉 rubric ≥ 3/5;hero 非灰材质、有描边、有明暗层次 | 🎯 下一步(PRD T1-T3,P0) |
| **L2** | 终帧证据 | MRQ/MovieGraph 终帧 PNG/EXR + preset/分辨率/hash | GV4:≥1 镜头有可审计终帧 manifest,编辑器截图降级为草稿 | PRD T4(P1) |
| **L3** | 可见 FX | 2D/3D hybrid FX(墨迹/刀光 card/flipbook)同帧可见 + Data Channel impact | GV5:non-black FX layer + hash;复用 S17/S19 已通路线 | PRD T5(P1) |
| **L4** | 镜头工厂吞吐 | 一条 ShotSpec → 批量多镜头 build + 批量 MRQ + 资产库复用 + 渲染预算 manifest | N 镜头一次跑通,人均吞吐可量化(对标 BellyFant 8-10 shots/天的自动化版) | P2 |
| **L5** | 风格定稿(远期) | project-owned 可见 Niagara hero FX + 人工 art-direction 终审 + production compositing validation | visible_niagara=true + completed_human_review=true + final_toon_quality_verified=true | ⛔ 受阻(MSVC toolchain + 需人工美术终审),**不作近期 DoD** |

**爬法说明:**
- **L0→L1 是最大的一跃**(从"灰盒子"到"可看"),也是 ROI 最高的一步。先把 PRD 的 T1-T3 跑完。
- L2、L3 让镜头从"可看"变成"可交付的终帧 + 有特效"。
- L4 才是"一人工厂"的真正价值:吞吐。把单镜头能力复用成批量。
- **L5 现在不该碰**:它卡在 MSVC 工具链(需先装 UE5.8 支持的 MSVC `14.50.35717` 或 clang-cl)和人工美术终审,这俩都不是 codex 能自动推进的。强行追只会重复停在 asset shell。

---

## 5. 给 codex 的持续推进节律

1. **每级一个闭环**:RED 测试 → 实现 → **副本工程 live 验证** → 视觉 rubric 打分 → 中文 commit。不复现即不通过(trust-but-verify)。
2. **质量证据升级**:L2 起,把"质量=编辑器截图"换成"质量=MRQ 终帧 + rubric 评分",存档对比每一版。
3. **资产/材质是人(你)的输入**:codex 能搭管道、能绑材质、能配灯光,但**真实 mesh、toon 材质、技法素材需要你采购/自建**放进 `/Game/AI_Drafts/`(受 Fab/EULA 约束,不进可分发包)。这是 L1 能否达成的前置。
4. **L5 的解锁条件单独立项**:先解决 MSVC 工具链(一次性环境任务),再谈 project-owned Niagara 与人工终审。

---

## 6. 一句话回答你的迷茫

> **UE5.8 做番剧级国漫,大团队已经证明可行;但你一个人+codex+MCP 的现实北极星是"可审计的短镜头工厂"(对标 BellyFant/Silly Crocodile),不是大厂最终帧。**
> **codex 的验收阶梯就是 L0→L4:先把灰盒子变可看(L1),再加终帧(L2)、加特效(L3)、上吞吐(L4)。L5 番剧定稿受工具链和人工美术限制,远期再说。**
> **现在最该做的一步只有一个:把 PRD 的 T1-T3 跑完,完成 L0→L1。**

关联:`2026-06-21-prd-vp-visual-quality.md`(本阶梯的工程落地)、`2026-06-21-vp-completion-definition.md`(不依赖外部对标的 7 阶段"完成"硬标准)、`2026-06-21-codex-task-T1-completion-gate-and-asset-registry.md`(codex 第一个子任务)、[[vp-visual-quality-decision]]、[[amara-local-replacement]]。

> 补充(2026-06-21):用户反馈"没有可对标的标准,只要 codex 完成虚拟制片"。因此"完成"采用**内在标准**——见 `2026-06-21-vp-completion-definition.md` 的 7 阶段二元判定(占位/真实),`vp_complete = 7 格全绿`,不需要跟任何外部作品对标。
