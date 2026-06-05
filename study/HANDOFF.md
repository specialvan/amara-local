# HANDOFF · 持续学习知识引擎（study）

> 后续 Opus / Codex 接手本工程，**只读本文即可**。amara_local 是外部消费者，本文 §8 一句交代清楚，无需跨读 amara 文档。
> 最后更新：2026-06-05 ｜ 每轮结束时更新 §2 + §9。

---

## 1. TL;DR

把用户几百 GB 教学/工程/资产资料转成 amara_local 可检索、可执行、可复利的知识。核心设计：**资料不全是视频**——工程文件（.hip/.uproject）本身就是结构化知识，优先解析，无需逆向视频。详见 `PRD.md` §3。

---

## 2. 当前状态（事实，勿夸大）

| 项 | 状态 |
| --- | --- |
| PRD + 任务清单 | ✅ `PRD.md` + `TASK-BACKLOG.md` |
| 代码 | 🟡 S01–S03 骨架完整；轻量栈全通（inventory/queue/unpack/doc/project）；轻量工程卡入库；增量/反馈回路可用；视频 Phase V1 授权片段闭环已具备 |
| 测试 | ✅ Video focused 22 passed；审计工具核 IP 红线 |
| 视频转录/OCR/VLM | 🟡 fixture/授权片段路径已实现字幕/OCR/时间线/卡片/反馈/验收包；真实源视频重任务仍需用户显式授权 |
| Opus 验收 | ✅ 首轮 SG6/SG7/SG8/SG9 轻量通过；SG1/SG2 partial；SG3/SG4 deferred；SG5 未满足 |

**一句话**：轻量栈跑通六目录全量，工程卡 + 资产目录 + 增量 + 跨工程联调均已建立；视频 Phase V1 最小多模态闭环已在 fixture/授权片段路径跑通，真实课程扩展仍受授权和成本闸门约束。

### 关键证据摘要

- `study doctor --json`：诊断六源 + 工具链，外部 API/VLM 默认关。
- `study/outputs/lightweight/all_sources_summary.json`：六源 1,109 文件盘点，Houdini 重复目录已识别。
- `study/outputs/lightweight/all_sources_archive_reports/summary.json`：34 archive 中 22 done / 12 blocked（hython 缺），7 张卡，198 资产记录。
- `study/outputs/lightweight/redefinefx_*`：RedefineFX 7/7 zip 全处理，5 LiquiGen 卡 + 3 FBX 资产，0 blocker。
- `study/outputs/lightweight/asteroids_asset_catalog.json`：小行星 74 条共享记录。
- `study/outputs/lightweight/amara_local_*`：跨工程联调证据，knowledge/asset 查询均命中。
- `study/outputs/STUDY-acceptance-pack.md`：SG1–SG9 逐条证据，由 `study acceptance-pack` 可重复生成。
- `study/outputs/STUDY-audit.json`：质量/IP 审计 pass，21 blocker 报表完整，165 JSON evidence 无未脱敏敏感值。
- `study/outputs/blockers/`：21 份 blocker 报告，含 source/kind/content_hash/reason，不伪造卡片。
- `study/outputs/video/VIDEO-V1-acceptance-pack.md`：视频 Phase V1 fixture 验收包；`study video acceptance-pack --store-db --audit-json` 可吸收反馈和 audit 证据，VSG1–VSG7 可全部 pass。

---

## 3. 关键判断

资料有大量**工程文件**（RedefineFX 7 水攻击 zip、月神 18 攻击动效 zip、方舟 14 工程 zip）——优先解析，不逆向视频。`TechniqueCard.executable_confidence` 编码：工程=high、旁白+OCR=mid、仅视频=low。

---

## 4. 源资料（只读，不改 E:\ / G:\）

| 路径 | 内容 | 优先级 |
| --- | --- | --- |
| `E:\panbaidu\RedefineFX LiquiGen工程` | 7 工程 zip | 最高 |
| `E:\panbaidu\月神三彩世界` | 152 视频 + 18 zip（攻击动效） | 高 |
| `E:\panbaidu\韩国方舟第九期` | 54 mp4 + 工程 + 现成字幕 | 高 |
| `G:\LiquiGen实时流体&UE5` | 69 mp4 + UE 工程 | 高 |
| `E:\panbaidu\Houdini more特效第五期`（重复一份） | 444 mp4 | 中 |
| `E:\panbaidu\小行星资产` | tif/obj/fbx | 直接进 amara_local |

---

## 5. 处理分层（PRD §3）

- **Tier A** 工程解析→high 置信卡。**先做。**
- **Tier B** 转录：复用字幕 → faster-whisper。
- **Tier C** 帧采样 + OCR。
- **Tier D** 选择性 VLM（仅高价值段）。
- 多模态时间对齐→技法步骤时间线。

---

## 6. 红线

- 源只读；全本地；IP 不外发；`study/{work,store,cache,frames}/` 已 gitignore。
- 内容哈希幂等；断点续跑。
- 反黑箱：失败写 blocker，不伪造卡片。

---

## 7. Codex 开发

按 `TASK-BACKLOG.md`：Epic S0→S9 / S01→S21，TDD、本地优先、反黑箱。真实源视频转录/OCR/VLM 重任务仍需用户显式授权；Phase V1 授权片段/fixture 命令已可执行。每 Task 验收→commit(中文)→下一个。

---

## 8. 外部消费者

amara_local 只读消费本工程 `study/store/`（knowledge/retrieve.py + assets/catalog.py）。契约见 `PRD.md` §5。本工程独立运作，amara 侧是否就绪不影响本工程进度。

---

## 9. 下一步

- [ ] 用户授权真实 5–15 分钟片段后，按 Phase V1 命令跑真实视频证据闭环
- [ ] 基于 `study video batch-plan` 继续实现 Phase V2 batch process：消费 pending queue、写 per-job summary、汇总 done/blocked/pending
- [ ] 继续扩大月神/方舟/G 盘工程包覆盖（轻量 archive 批处理）

## 10. 记忆

`.claude/projects/.../memory/`：`study-knowledge-engine`、`amara-local-replacement`。
