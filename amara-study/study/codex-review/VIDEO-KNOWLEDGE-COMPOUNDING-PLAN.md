# 视频知识复利方案 · Opus 评审版

日期：2026-06-05 ｜ 状态：方案确认，未启动视频重任务 ｜ 方案：B. 工程优先 + 视频选择性补证

## 1. 结论

几百 GB 视频不应被当成“全量转文字”的任务处理。推荐路径是：继续以工程文件、文档、资产为高置信知识主线，把视频作为技法卡的选择性补证材料。工程解析产 `executable_confidence=high`；视频转录、OCR、VLM 只在高价值片段上补旁白、屏幕文本和视觉语义，产 `mid/low` 置信技法卡，不伪装成可执行 UE/Houdini 图。

本方案的目标不是一次性吃完所有视频，而是先跑通“一门攻击动效课/一个短片段 -> 多模态时间线 -> 技法卡 -> amara_local 可检索 -> 使用反馈回写”的最小复利闭环，再按证据和成本扩展。

## 2. 背景与边界

当前 `study/` 轻量路径已经由 Opus 评审：工程/文档/资产/检索/增量/质量路径通过或部分通过；SG3 转录、SG4 OCR、SG5 完整多模态卡按用户指令暂缓。这个方案只定义后续视频重任务如何安全启动和验收，不在方案阶段执行任何转录、OCR、VLM 或全量媒体哈希。

红线保持不变：

- 源目录 `E:\` / `G:\` 只读，不修改、不删除、不写入。
- 默认本地处理；外部 API、外部 VLM 不启用，除非用户单独显式授权。
- 课程内容、转写、帧图、SQLite、运行输出只落在本地 `study/` 运行目录，不提交仓库。
- 失败必须写 blocker，不能为通过验收伪造高置信卡。
- 视频通道只生成近似知识；可执行模板必须由工程解析、Codex/人工 curation 或 amara_local 模板实现承接。

## 3. 推荐方案 B

### 3.1 处理原则

视频处理按“高价值、低成本、可复验”排序：

1. 先复用已有字幕或配音轨，不重复转录。
2. 先选有工程文件关联的视频，因为工程文件可验证视频里讲的操作。
3. 先选攻击动效、水攻击、Niagara/Houdini/UE 材质相关片段，因为它们最直接服务 amara_local 生成能力。
4. 先跑短片段和小样本，Opus 通过后再批量。
5. 只对高价值窗口跑 OCR/VLM，避免对几百 GB 视频做盲目全量处理。

### 3.2 推荐试点

| 试点 | 价值 | 视频用途 | 期望产物 |
| --- | --- | --- | --- |
| RedefineFX 水攻击 | 已有工程卡，可做高置信锚点 | 补旁白、OCR 参数证据 | high 工程卡 + mid 视频证据 |
| 月神攻击动效 | 对齐国漫攻击动效和 amara 模板 | 提取攻击节奏、节点/参数、视觉状态 | 攻击动效技法卡和模板候选 |
| 韩国方舟/Houdini 样本 | 验证字幕/文档/视频混合路径 | 字幕复用或短片段转录 + OCR | Houdini 技法时间线 |

## 4. 视频知识流水线

### 4.1 队列层

输入仍由 `study inventory` 和队列模块管理。视频/音频默认只分类、排优先级和记录 deferred 指纹，不进入重任务队列。只有用户授权的课程、文件或片段才进入 `video_job_queue`。

队列项需要记录：

- `source_path`：源视频路径，只读。
- `content_hash_or_deferred_fingerprint`：内容指纹，支持幂等。
- `course` / `topic` / `linked_project_card_id`：课程和工程卡关联。
- `time_range`：可为空；为空表示待采样定位，不表示全量转录。
- `enabled_tiers`：`subtitle|whisper|frame_sample|ocr|vlm|align`。
- `status`：`pending|done|blocked|deferred`。
- `blocker`：失败原因、工具、路径、时间戳。

### 4.2 Tier B：字幕复用与本地转录

优先级：

1. 独立 `.srt/.vtt/.ass/.ssa` 字幕。
2. 独立配音/音轨。
3. 用户授权的短视频片段本地 `faster-whisper` 转录。

产物是带时间戳的 `narration_chunks`。它解释“老师讲了什么、为什么这么做、参数意图是什么”，但不单独判定为可执行操作。

### 4.3 Tier C：关键帧采样与 OCR

不做逐秒全量截图。先用 scene change、UI 静止区间、音频/字幕关键词定位候选窗口，再对候选窗口采样关键帧。OCR 目标是屏幕文字：

- Houdini 节点名、参数标签、数值、面板标题。
- UE/Niagara 菜单、Emitter/System 名称、Module 名称、参数名。
- 材质、蓝图、Content Browser 路径和资产名。

产物是 `screen_ocr`，包括时间戳、文本块、置信度、可疑节点/参数抽取结果和源帧引用。若 OCR 只得到低质量文本，写入低置信证据或 blocker，不升级卡片置信度。

### 4.4 Tier D：选择性 VLM

VLM 只用于高价值窗口，不用于全量视频。触发条件：

- 该片段已有关联工程卡或模板候选。
- 字幕/OCR 出现关键技法词，如 Niagara、Houdini、VAT、water attack、impact、curl noise、PCG。
- OCR 提取到节点名但无法判断连接关系。
- Opus 或用户指定该片段需要视觉解释。

VLM 产物是 `vlm_notes`：节点布局、连接关系、界面状态、视觉效果变化的文字描述。默认本地 VLM；外部 API 默认禁止。VLM 描述只能作为低置信语义证据，不能单独生成 high 置信可执行模板。

### 4.5 时间线对齐

把 `narration_chunks`、`screen_ocr`、`vlm_notes` 按时间戳合并为 `technique_timeline`：

```json
{
  "t_start": "00:12:40",
  "t_end": "00:13:25",
  "narration": "讲解水流冲击的主体形态和噪声控制",
  "screen_ocr": {
    "nodes": ["Curl Noise", "Emitter Update"],
    "params": {"Strength": "200"}
  },
  "vlm_note": "画面显示节点链路从噪声控制进入粒子发射更新",
  "confidence": "mid",
  "evidence_refs": ["frame://...", "subtitle://..."]
}
```

这条时间线是视频能提供的最核心知识工件。

### 4.6 技法卡组装

多模态技法卡继续使用 `TechniqueCard` 契约：

- `narration`：来自字幕/转录。
- `screen_ocr`：来自关键帧 OCR。
- `vlm_notes`：来自选择性 VLM。
- `project_graph`：若有关联工程卡，引用工程解析结果。
- `maps_to_templates`：模板候选，不等于已实现模板。
- `executable_confidence`：
  - `high`：工程文件解析或已人工/模板验证。
  - `mid`：旁白 + OCR + 工程或模板候选交叉支撑。
  - `low`：只有旁白、只有 OCR、只有 VLM，或证据不完整。

## 5. 知识复利机制

每张视频增强卡进入 `amara-study/study/store/study.sqlite` 后，被 amara_local 只读检索消费。复利来自三类反馈：

1. 检索反馈：哪些 query 命中哪些卡。
2. 使用反馈：哪些卡被用于镜头/模板生成。
3. 评审反馈：哪些卡通过 review，哪些失败或需 curation。

反馈回写后影响排序和状态：

- `used + review_passed`：提升 `feedback_score`，可标 `curated`。
- `used + review_failed`：降权，写失败原因，避免重复踩坑。
- 多次命中但未使用：保留为参考知识，不提升模板优先级。
- low 置信卡被多次使用前，必须通过人工/Codex curation 才能升级模板。

## 6. Opus 验收闸门

| 闸门 | 验收标准 | 判定 |
| --- | --- | --- |
| VSG1 视频队列治理 | 视频只读、可恢复、未误触全量转录；队列记录优先级和 enabled_tiers | 必须通过 |
| VSG2 转录/字幕 | 至少 1 个授权片段或字幕文件产出带时间戳 `narration_chunks` | 必须通过 |
| VSG3 OCR | 至少 1 个授权片段完成关键帧采样 + OCR，并抽到节点名、参数名或 UE/Houdini UI 文本 | 必须通过 |
| VSG4 对齐 | 至少 1 条 `narration + OCR (+VLM)` 时间线对齐记录 | 必须通过 |
| VSG5 多模态卡 | 至少 1 张含时间线证据的技法卡入库，可被 `study kb query` 和 amara_local 检索 | 必须通过 |
| VSG6 反馈复利 | 记录一次使用反馈后，同 query 的排序或 `feedback_score` 可见变化 | 必须通过 |
| VSG7 安全/IP | audit 通过；无外发；blocker 完整；运行输出不提交；无伪造 high 卡 | 必须通过 |

原 PRD 的 SG3/SG4/SG5 可通过 VSG2/VSG3/VSG5 补齐。若没有 hython/headless UE，SG2 的工程深度解析仍只能按 blocker/轻量证据评审，不能用视频证据替代。

## 7. 阶段计划

### Phase V0：授权与样本选择

用户明确指定试点课程和片段。默认建议从 RedefineFX 水攻击或月神攻击动效中选 5-15 分钟片段。若用户只授权课程、不指定片段，则先做轻量定位，找字幕/OCR 关键词窗口，不全量转录。

### Phase V1：单片段闭环

对一个短片段执行字幕/转录、关键帧采样、OCR、可选本地 VLM、时间线对齐、技法卡入库、amara_local 查询、反馈回写。目标是让 Opus 验收 VSG1-VSG7。

### Phase V2：单门课扩展

只在 V1 通过后，扩展到一门课。策略是按章节/片段增量处理，每批生成进度报告和 blocker 汇总。仍不默认处理无关课程。

### Phase V3：批量课程治理

把高价值课程按主题批处理：攻击动效、水/流体、Niagara 材质、Houdini VAT、PCG。每类课程先处理能产生模板候选的片段，低价值长视频只保留索引和 deferred 状态。

## 8. 成本控制

必须有硬闸门：

- 每次运行需要显式输入 `--source` 和可选 `--time-range`。
- 默认 `--max-video-minutes` 限制单次处理分钟数。
- 默认 `--enable-vlm=false`。
- OCR 只处理关键帧，不处理连续帧。
- Whisper 只处理授权片段，不处理全量目录。
- 每批输出成本统计：视频分钟数、帧数、OCR 次数、VLM 次数、blocker 数。

## 9. 主要风险与处理

| 风险 | 处理 |
| --- | --- |
| 转录只得到旁白，拿不到操作 | 用 OCR/VLM 和工程卡交叉支撑；旁白不能单独升级 high |
| OCR 误读节点或参数 | 记录 OCR 置信度；低置信不升级；可用工程解析或人工校对 |
| VLM 幻觉连接关系 | VLM 只作低置信备注；不能单独生成可执行模板 |
| 几百 GB 成本失控 | 队列授权、片段限制、关键帧采样、VLM 默认关闭 |
| IP 泄露 | 本地优先，运行输出 gitignore，audit 检查，不提交课程内容 |
| 低质卡污染检索 | `executable_confidence`、`review_status`、feedback_score 和 curation 门槛共同控制 |

## 10. Opus 评审输入

评审时应读取：

1. 本方案：`amara-study/study/codex-review/VIDEO-KNOWLEDGE-COMPOUNDING-PLAN.md`
2. 当前 Study 评审：`amara-study/opus-review/SG1-SG9-REVIEW.md`
3. 当前验收包：`amara-study/study/outputs/STUDY-acceptance-pack.md`
4. 当前审计：`amara-study/study/outputs/STUDY-audit.md`

评审重点：

- 是否坚持工程 high、视频 mid/low 的诚实置信边界。
- 是否避免全量转录几百 GB。
- 是否有可复验的最小多模态闭环。
- 是否能把视频知识接入 amara_local 的检索和反馈复利。
- 是否保持源只读、本地优先、blocker 完整和 IP 私用。

## 11. 当前状态

本文件是方案确认稿。用户已确认选择方案 B。尚未启动视频转录、OCR、VLM 或任何重任务。下一步应由用户/Opus 审阅本方案；通过后再写具体实施计划，并只对授权片段执行 Phase V1。
