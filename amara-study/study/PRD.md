# 持续学习知识引擎（Study）· 开发需求 PRD

版本：V1.0-draft ｜ 日期：2026-06-05 ｜ 作者：Opus
工程定位：本地 Amara 平替（`amara-local/src/amara_local/`）的**知识供给侧**。本工程把用户几百 GB 的教学/工程/资产资料，转化为可检索、可执行、可复利的知识，喂给 amara_local 让插件越用越强。
读者：Codex（执行）、用户（决策/验收）。
配套执行清单：[TASK-BACKLOG.md](TASK-BACKLOG.md)。

---

## 1. 一句话目标

把「几百 GB 散落的视频/工程/资产」变成「**结构化技法卡 + 可执行模板 + 已编目资产 + 可检索知识库**」，并支持**持续学习**（新资料投入即增量吸收），让 amara_local 的生产力随知识累积而**复利增长**。

---

## 2. 现状盘点（实测，2026-06-05）

| 来源 | 实测内容 | 处理优先级 |
| --- | --- | --- |
| `E:\panbaidu\Houdini more特效第五期`（与 `houdini教程\` 下重复一份） | 444 mp4，按 sop/pop/pyro/rbd/flip/爆炸/破碎/流体 分类 | 视频：转录+OCR |
| `E:\panbaidu\月神三彩世界` | 136 avi + 16 mp4 + 18 zip，按攻击动效分类（闪电链/彼岸花/飞剑/山崩/普攻/无人机） | **高**：攻击动效，对齐国漫；含工程 zip |
| `E:\panbaidu\RedefineFX LiquiGen工程` | 7 zip（水攻击/水门/喷泉/管道/气泡/重力/船） | **最高**：纯工程文件=可执行知识 |
| `E:\panbaidu\韩国方舟第九期` | 54 mp4 + 14 zip 工程 + **原声字幕** + 配音 + 2 pdf | 高：有现成字幕，省转录 |
| `G:\LiquiGen实时流体&UE5` | 69 mp4 + UE 工程（umap/材质/ini）+ RedefineFX 工程 + 配音 | 高：视频+工程+材质 |
| `E:\panbaidu\小行星资产` | 70 tif + obj + fbx + json | **直接进 amara_local 资产目录** |

关键事实：**资料不全是视频**——含大量工程文件（zip 内 .hip/.uproject/.usd）、资产包、现成字幕、PDF、独立配音轨。这决定了处理策略不是「无脑转录几百 G 视频」。

---

## 3. 核心设计：分层多模态抽取（解决「转录拿不到 UE 操作」）

用户的核心担忧：字幕转录只能拿到**旁白**，拿不到视频里**真正的 UE/Houdini 操作**（节点、参数、菜单路径）。本工程用四条互补通道解决，按「价值/成本比」分层：

### Tier A — 工程文件解析（最高价值，先做）
- 工程文件（.hip / .uproject / .usd）**本身就是结构化操作知识**，无需从视频逆向。
- `.hip`：用 hython/hou 导出节点图、参数、依赖；无 Houdini 时退化为最佳努力的二进制/文本提取并标 blocker。
- `.uproject`：headless UE / asset registry 导出 Niagara/材质/蓝图结构、资产清单；无 UE 时标 blocker。
- 产出：高置信度技法卡（`executable_confidence=high`），可直接蒸馏成 amara_local 模板。

### Tier B — 音频转录（中价值，复用现成字幕）
- 有 `原声字幕/配音` 的课优先用现成字幕；否则 `ffmpeg` 抽音轨 → `faster-whisper`（GPU，多语种）转写带时间戳。
- 产出：旁白 chunk（讲了什么、为什么、参数意图）。

### Tier C — 帧采样 + OCR（中价值，补操作文本）
- Houdini/UE 界面**文字密集**：节点名、参数标签/数值、菜单项大多是**可 OCR 的屏幕文字**。
- `ffmpeg` 场景变化检测采样关键帧 → PaddleOCR/Tesseract（中英）抽节点名+参数值。
- 产出：屏幕操作的文本近似（哪些节点、参数设了多少）。

### Tier D — VLM 选择性描述（高成本，落高价值段）
- 落对 A–C 标记的「关键技法段」用视觉模型描述节点图布局/连线/状态；默认本地 VLM，外部 API 需显式开启。
- 产出：操作的语义近似（低置信度，需人工/Codex curation 成模板）。

### 多模态时间对齐
- 把旁白(B) + OCR(C) + VLM(D) 按时间戳对齐成「技法步骤时间线」：t=12:40 旁白说 X，屏幕显示节点[A,B]，参数 Strength=200。
- 这就是视频教程能产出的**最接近操作步骤**的工件。

> **诚实边界（知识 ≠ 执行）**：视频通道（B/C/D）产出的是**近似技法卡**，不是可直接执行的图；工程通道（A）才是高置信度可执行知识。技法卡 → 可执行模板这一步，由 Codex/人工 curation 完成（与 [05](../../amara-local/docs/opus-research/05-vision-knowledge-base-and-roadmap.md) 同一边界）。

---

## 4. 复利机制（为什么越用越强）

```
新资料投入
   │
   ▼
[分层抽取] 工程解析 / 转录 / OCR / VLM
   │
   ▼
[技法卡 + 模板候选 + 资产编目]  累积进共享知识库
   │
   ▼
amara_local 检索引用 → 生成镜头 → 使用反馈(哪些卡/模板被用、是否通过)
   │
   ▼
[反馈回写] 强化高价值技法卡/模板排序，标记低质需 curation
   └──────────────► 知识质量随产出循环提升（复利）
```

复利的三个累积量：**技法卡数量**（覆盖更多效果）、**可执行模板数量**（知识落成画面的能力）、**资产编目规模**（可装配素材）。每吸收一门课，三者同时增长。

---

## 5. 跨工程契约（与 amara_local / V1 的接口）

本工程是**生产者**，amara_local 是**消费者**，共享存储与 schema：

| 契约项 | 约定 |
| --- | --- |
| 知识存储位置 | `amara-study/study/store/`（sqlite + 向量库），amara_local 的 `knowledge/retrieve.py` 只读消费此 store |
| 技法卡 schema | §7 `TechniqueCard`，扩展 V1 PRD §7.2 `TechniqueChunk` |
| 资产编目馈送 | 资产包（小行星等）经本工程编目后，写入 amara_local 资产目录（V1 FR-1）共享格式 |
| 模板候选 | 本工程产 `maps_to_templates` 候选，amara_local `templates/` 落地为可执行模板（如 T19 墨迹冲击） |
| 解耦 | amara_local 在 store 未就绪时用小 fixture 开发；两工程可并行通宵跑 |

> 本工程**取代并扩展** V1 PRD 的 C3/FR-3：V1 的 `knowledge/` 退化为对本 store 的只读检索客户端。

---

## 6. 范围

### IN（本工程 V1）
- 盘点/分类/去重（含 Houdini 目录重复）
- Tier A 工程文件解析（.hip/.uproject/zip）
- Tier B 转录（复用字幕 + faster-whisper）
- Tier C 帧采样 + OCR
- Tier D 选择性 VLM + 多模态对齐
- 技法卡组装 + 检索 API（供 amara_local）
- 资产包编目馈送
- 持续学习（watch/增量/内容哈希去重）
- 使用反馈回写

### OUT（推迟）
- 自动把视频逆向成 100% 可执行 Houdini/UE 图（不可行，降级为技法卡+人工 curation）
- 重新分发任何第三方课程转写/素材（IP，落本地私用）
- 训练/微调自有模型（落做 RAG，不做训练）

### 红线
1. **只读源资料**：绝不修改/删除 `E:\` `G:\` 源文件；解压到独立工作区。
2. **本地优先**：转录/embedding/VLM 默认本地；外部 API 需显式开启且不外发原始视频/工程。
3. **IP 私用**：转写、卡片、解析结果仅落本地 `amara-study/study/`，不外传、不重打包分发。
4. **幂等可恢复**：内容哈希去重；中断可续；不重算已处理项。
5. **反黑箱**：无法解析/转录的项写 blocker，不伪造卡片。

---

## 7. 关键数据 Schema

### TechniqueCard
```json
{
  "card_id": "moon_lunar/19_飞剑1",
  "title": "飞剑特效 part1",
  "source": {"course": "月神三彩世界", "path": "E:/panbaidu/...", "kind": "video|project|asset|pdf"},
  "content_hash": "sha256:...",
  "tools": ["Niagara", "UE5"],
  "technique_tags": ["fx.sword_slash", "fx.energy_trail"],
  "narration": [{"t": "04:12", "text": "..."}],
  "screen_ocr": [{"t": "04:15", "nodes": ["curlnoise1"], "params": {"Strength": "200"}}],
  "vlm_notes": [{"t": "04:20", "desc": "node graph: A->B->renderer"}],
  "project_graph": {"from": "58_Water_Attack.zip", "nodes": [], "params": {}},
  "assets": ["/ingested/asteroids/SM_Asteroid_01"],
  "maps_to_templates": ["niagara.energy_slash"],
  "executable_confidence": "high|mid|low",
  "review_status": "auto|curated",
  "embedding_ref": "vec://kb/moon_lunar_19"
}
```
`executable_confidence`：工程解析得来=high；旁白+OCR=mid；落旁白/落 VLM=low。直接编码了用户的核心担忧——低置信度卡需人工/Codex curation 才能变模板。

### IngestItem（队列项）
```json
{"item_id":"...","path":"...","kind":"video|project_zip|asset|subtitle|pdf|audio",
 "content_hash":"...","tier_done":["A"],"status":"pending|done|blocked","blocker":null}
```

---

## 8. 非功能需求

| 类别 | 要求 |
| --- | --- |
| 可扩展 | 队列 + 分层处理；Tier A/B 先行，C/D 选择性；几百 G 分批、可续 |
| 本地优先/安全 | 默认全本地；密钥 env；源只读；结果落本地 |
| 幂等 | 内容哈希去重（解决 Houdini 重复目录）；断点续跑 |
| 可观测 | 每项处理日志 + 进度报表；blocker 汇总 |
| 性能 | GPU 转录 faster-whisper；OCR/采样并发；VLM 限高价值段 |
| 韧性 | 单项失败不拖垮全局；超大/损坏文件跳过并标记 |
| 测试 | 解析/对齐/卡片组装单测；小样本 fixture 端到端；≥80% 覆盖（纯逻辑部分） |

---

## 9. Opus 验收闸门（DoD）

| 闸门 | 标准 |
| --- | --- |
| SG1 盘点 | 全量文件盘点+分类+去重报告（含 Houdini 重复识别）存在 |
| SG2 工程解析 | ≥1 个 RedefineFX/月神 工程 zip 解析出节点图/参数，产 high 置信度技法卡 |
| SG3 转录 | ≥1 门课转写完成（优先复用现成字幕）；带时间戳 |
| SG4 OCR | ≥1 段视频帧采样+OCR 抽到节点名/参数值 |
| SG5 多模态卡 | ≥1 张技法卡含 narration+ocr(+vlm) 时间对齐 |
| SG6 资产馈送 | 小行星资产编目并写入 amara_local 共享目录格式 |
| SG7 检索 API | amara_local 能从 amara-study/study/store 检索到技法卡（跨工程联调） |
| SG8 持续学习 | 新增一个文件能被增量吸收，不重算已处理项 |
| SG9 质量/IP | ≥80% 覆盖（逻辑层）；无外发；blocker 报表完整 |

> 无 blocker 报表、无证据不得宣称完成；不得为凑数伪造低质卡片。

---

## 10. 已确认前提（继承 V1）
- 本地优先、IP 私用、反黑箱、治理红线沿用。
- 与 amara_local 并行开发，可通宵同跑（§5 解耦）。
- 优先吸收**月神攻击动效 + RedefineFX 水攻击工程**（与 V1 种子「墨迹攻击冲击」最相关，最快形成复利闭环）。
