# Phase V1 Video Knowledge Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build one bounded video segment loop that turns authorized narration/OCR evidence into a Study `TechniqueCard`, makes it searchable by amara_local, and records feedback for knowledge compounding.

**Architecture:** Keep工程文件 as the high-confidence path and treat video as bounded evidence. Phase V1 accepts one explicit file plus one explicit time range, reuses字幕/OCR when available, aligns evidence into a timeline, writes a mid/low confidence card, and proves retrieval plus feedback without touching real source directories.

**Tech Stack:** Python, Pydantic, SQLite Study store, local fixture media, optional local ffmpeg/tesseract only when explicitly enabled, pytest, `python -m study.cli`.

---

日期：2026-06-05 ｜ 归属：Codex 执行计划 ｜ 方案：B. 工程优先 + 视频选择性补证

## 运行边界

- 运行位置：仓库根目录 `D:\workspace\ue5-niagara`。
- 只使用授权文件或本地 fixture；不对 `E:\` / `G:\` 做写入。
- 默认不启用外部 API、外部 VLM、全量视频转录。
- 运行输出只放 `amara-study/study/work/`、`amara-study/study/outputs/`、`amara-study/study/store/`。
- Codex 计划和状态文档只放 `study/codex-review/`；Opus 评审文档保持独立。

## 文件结构

- `amara-study/study/video/models.py`：Phase V1 视频作业、时间范围、旁白、OCR、时间线模型。
- `amara-study/study/video/queue.py`：显式授权作业构建、时长限制、目录拒绝、deferred 指纹。
- `amara-study/study/video/transcription.py`：复用字幕/转录文本；未授权 Whisper 写 blocker。
- `amara-study/study/vision/sampler.py`：本地 ffmpeg 关键帧采样命令和采样清单。
- `amara-study/study/vision/ocr.py`：复用 OCR JSON；可选本地 tesseract OCR。
- `amara-study/study/align/timeline.py`：旁白、OCR、VLM 备注按时间戳对齐。
- `amara-study/study/cards/video.py`：从视频证据构建 `TechniqueCard`。
- `amara-study/study/video/pipeline.py`：单片段闭环编排和 VSG1-VSG7 状态摘要。
- `amara-study/study/store/retrieval.py`：检索纳入 `screen_ocr`、`vlm_notes`、反馈分。
- `amara-study/study/quality/video_acceptance.py`：渲染 Video Phase V1 验收包。
- `amara-study/study/cli.py`：暴露 `study video plan/process/acceptance-pack`。
- `amara-study/study/tests/study/test_video_*.py`、`amara-study/study/tests/study/test_feedback_learning.py`：Phase V1 验收测试。

## Task 1: VSG1 视频作业治理

**Files:**
- Create/modify: `amara-study/study/video/models.py`
- Create/modify: `amara-study/study/video/queue.py`
- Test: `amara-study/study/tests/study/test_video_queue.py`
- CLI coverage: `amara-study/study/tests/study/test_video_pipeline_cli.py`

- [ ] **Step 1: 验证时间范围解析和硬限制**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_queue.py::test_parse_time_range_accepts_bounded_segment -q
```

Expected: `1 passed`。

- [ ] **Step 2: 验证目录源和超长片段被拒绝**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_queue.py::test_build_video_job_rejects_directories_and_overlong_ranges -q
```

Expected: `1 passed`，目录源不能进入视频重任务，超过 `--max-video-minutes` 的片段报错。

- [ ] **Step 3: 验证 deferred 指纹和 pending job 落盘**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_queue.py::test_write_video_job_records_deferred_media_fingerprint amara-study/study/tests/study/test_video_pipeline_cli.py::test_video_plan_cli_writes_pending_job_without_processing -q
```

Expected: `2 passed`，输出 job 为 `pending`，媒体指纹是 deferred 形态，不触发全量哈希或处理。

Commit scope:

```powershell
git add amara-study/study/video/__init__.py amara-study/study/video/models.py amara-study/study/video/queue.py amara-study/study/tests/study/test_video_queue.py
git commit -m "feat: 添加视频 Phase V1 作业治理"
```

Implemented commit: `5150aeb feat: 添加视频 Phase V1 作业治理`。

## Task 2: VSG2 字幕/旁白证据收集

**Files:**
- Create/modify: `amara-study/study/video/transcription.py`
- Test: `amara-study/study/tests/study/test_video_transcription.py`

- [ ] **Step 1: 验证显式字幕复用**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_transcription.py::test_collect_narration_reuses_explicit_subtitle_file -q
```

Expected: `1 passed`，`.srt` 产出带时间戳的 `narration_chunks`。

- [ ] **Step 2: 验证未授权 Whisper 写 blocker**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_transcription.py::test_collect_narration_writes_blocker_when_whisper_requested_without_authorization -q
```

Expected: `1 passed`，没有字幕时不伪造转录，不启动外部或重型任务，写 blocker。

Commit scope:

```powershell
git add amara-study/study/video/transcription.py amara-study/study/tests/study/test_video_transcription.py
git commit -m "feat: 添加视频旁白证据收集"
```

Implemented commit: `554b6a8 feat: 添加视频旁白证据收集`。

## Task 3: VSG3 关键帧采样与 OCR 证据

**Files:**
- Create/modify: `amara-study/study/vision/sampler.py`
- Create/modify: `amara-study/study/vision/ocr.py`
- Test: `amara-study/study/tests/study/test_video_vision.py`

- [ ] **Step 1: 验证 ffmpeg 采样命令有边界**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_vision.py::test_build_ffmpeg_sample_command_is_bounded -q
```

Expected: `1 passed`，命令包含显式起止窗口、fps 和最大帧数控制。

- [ ] **Step 2: 验证采样清单不声称连续逐帧处理**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_vision.py::test_write_sample_manifest_records_no_continuous_frame_claim -q
```

Expected: `1 passed`，manifest 只记录关键帧采样证据。

- [ ] **Step 3: 验证 OCR JSON 复用与节点/参数归一化**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_vision.py::test_load_ocr_json_normalizes_nodes_and_params -q
```

Expected: `1 passed`，例如 `Curl Noise Strength 200` 可抽出节点/参数证据。

- [ ] **Step 4: 验证本地 runner 可替换**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_vision.py::test_sample_frames_with_ffmpeg_uses_runner_and_discovers_frames amara-study/study/tests/study/test_video_vision.py::test_ocr_frame_with_tesseract_uses_local_runner -q
```

Expected: `2 passed`，CI 不依赖真实 ffmpeg/tesseract，真实运行仍需显式 flags。

Commit scope:

```powershell
git add amara-study/study/vision/sampler.py amara-study/study/vision/ocr.py amara-study/study/tests/study/test_video_vision.py
git commit -m "feat: 添加视频关键帧采样与 OCR 证据"
```

Implemented commit: `d640873 feat: 添加视频关键帧采样与 OCR 证据`。

## Task 4: VSG4 多模态时间线对齐

**Files:**
- Create/modify: `amara-study/study/align/timeline.py`
- Test: `amara-study/study/tests/study/test_video_timeline.py`

- [ ] **Step 1: 验证旁白和 OCR 的重叠窗口合并**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_timeline.py::test_align_video_timeline_merges_overlapping_narration_and_ocr -q
```

Expected: `1 passed`，时间线包含 narration、screen_ocr、evidence_refs，置信为 `mid`。

- [ ] **Step 2: 验证旁白单证据保持 low**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_timeline.py::test_align_video_timeline_marks_narration_only_as_low_confidence -q
```

Expected: `1 passed`，没有 OCR/VLM 交叉证据时不升级置信度。

Commit scope:

```powershell
git add amara-study/study/align/timeline.py amara-study/study/tests/study/test_video_timeline.py
git commit -m "feat: 添加视频多模态时间线对齐"
```

Implemented commit: `10082ac feat: 添加视频多模态时间线对齐`。

## Task 5: VSG5 视频证据技法卡

**Files:**
- Create/modify: `amara-study/study/cards/video.py`
- Test: `amara-study/study/tests/study/test_video_cards.py`

- [ ] **Step 1: 验证旁白 + OCR 构建 mid 置信卡**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_cards.py::test_build_video_card_uses_mid_confidence_when_narration_and_ocr_exist -q
```

Expected: `1 passed`，卡片包含 `narration`、`screen_ocr`、`project_graph.timeline`，`executable_confidence=mid`。

- [ ] **Step 2: 验证旁白单证据保持 low**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_cards.py::test_build_video_card_keeps_narration_only_low_confidence -q
```

Expected: `1 passed`，视频旁白不能伪装为 high 置信可执行卡。

Commit scope:

```powershell
git add amara-study/study/cards/video.py amara-study/study/tests/study/test_video_cards.py
git commit -m "feat: 添加视频证据技法卡构建"
```

Implemented commit: `2b2d9df feat: 添加视频证据技法卡构建`。

## Task 6: Phase V1 CLI 闭环与检索

**Files:**
- Modify: `amara-study/study/cli.py`
- Create/modify: `amara-study/study/video/pipeline.py`
- Modify: `amara-study/study/store/retrieval.py`
- Test: `amara-study/study/tests/study/test_video_pipeline_cli.py`

- [ ] **Step 1: 验证 `video process` 从授权 fixture 入库**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_pipeline_cli.py::test_video_process_cli_builds_card_and_summary_from_authorized_fixture -q
```

Expected: `1 passed`，`kb query` 可命中 `Niagara water attack curl noise` 和 `Strength 200`。

- [ ] **Step 2: 验证 `screen_ocr` 进入检索字段**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_pipeline_cli.py::test_video_process_cli_builds_card_and_summary_from_authorized_fixture -q
```

Expected: `1 passed`，`Strength 200` 通过 OCR/工程图字段命中同一张视频卡。

Commit scope:

```powershell
git add amara-study/study/cli.py amara-study/study/video/pipeline.py amara-study/study/store/retrieval.py amara-study/study/tests/study/test_video_pipeline_cli.py
git commit -m "feat: 添加视频 Phase V1 CLI 闭环"
```

Implemented commit: `be90031 feat: 添加视频 Phase V1 CLI 闭环`。

## Task 7: VSG6 反馈复利

**Files:**
- Existing: `amara-study/study/feedback/learning.py`
- Existing/modify: `amara-study/study/store/sqlite_store.py`
- Existing/modify: `amara-study/study/store/retrieval.py`
- Test: `amara-study/study/tests/study/test_feedback_learning.py`

- [ ] **Step 1: 验证反馈改变排序并标记 curated**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_feedback_learning.py::test_feedback_boosts_matching_card_ranking_and_marks_curated -q
```

Expected: `1 passed`，`used + review_passed` 提升 `feedback_score` 并将卡片 `review_status` 置为 `curated`。

- [ ] **Step 2: 验证 CLI 反馈回写**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_feedback_learning.py::test_feedback_cli_records_event_and_outputs_summary -q
```

Expected: `1 passed`，`feedback record` 输出 `uses=1`、`review_passes=1`。

Commit scope:

```powershell
git add amara-study/study/feedback/learning.py amara-study/study/store/sqlite_store.py amara-study/study/store/retrieval.py amara-study/study/tests/study/test_feedback_learning.py
git commit -m "feat: 接入视频卡反馈复利"
```

Note: 当前反馈能力已由既有模块支撑，Phase V1 闭环通过 CLI 实测覆盖。

## Task 8: VSG7 验收包与安全审计

**Files:**
- Modify: `amara-study/study/cli.py`
- Create/modify: `amara-study/study/quality/video_acceptance.py`
- Test: `amara-study/study/tests/study/test_video_acceptance.py`

- [ ] **Step 1: 验证 Video V1 验收包渲染**

Run:

```powershell
python -m pytest amara-study/study/tests/study/test_video_acceptance.py::test_video_acceptance_pack_renders_vsg_statuses -q
```

Expected: `1 passed`，Markdown 包含 VSG1-VSG7 状态表和 `card_id`。

- [ ] **Step 2: 验证审计命令保持本地/IP 红线**

Run:

```powershell
python -m study.cli audit --project-root . --output amara-study\study\outputs\STUDY-audit.json --markdown-output amara-study\study\outputs\STUDY-audit.md --json
```

Expected: JSON 顶层 `status` 为 `pass`。

Commit scope:

```powershell
git add amara-study/study/cli.py amara-study/study/quality/video_acceptance.py amara-study/study/tests/study/test_video_acceptance.py
git commit -m "feat: 添加视频 Phase V1 验收包"
```

Implemented commit: `1286667 feat: 添加视频 Phase V1 验收包`。

## End-to-End Fixture 验收命令

以下命令使用仓库内 runtime fixture，不读取真实 `E:\` / `G:\` 素材。执行前在仓库根目录运行。

```powershell
New-Item -ItemType Directory -Force amara-study\study\work\video_fixture, amara-study\study\outputs\video | Out-Null
[System.IO.File]::WriteAllBytes("amara-study\study\work\video_fixture\lesson.mp4", [byte[]](1,2,3,4))
@'
1
00:00:01,000 --> 00:00:04,000
Niagara water attack impact with curl noise.
'@ | Set-Content -Encoding utf8 amara-study\study\work\video_fixture\lesson.srt
@'
{"entries":[{"t":"00:00:02.000","frame_ref":"frame://frame_0001.png","text":"Curl Noise Strength 200","confidence":0.91}]}
'@ | Set-Content -Encoding utf8 amara-study\study\work\video_fixture\ocr.json

python -m study.cli video plan --source amara-study\study\work\video_fixture\lesson.mp4 --time-range "00:00:00-00:00:10" --topic "Water Attack" --output amara-study\study\outputs\video\phase_v1_job.json --json

python -m study.cli video process --source amara-study\study\work\video_fixture\lesson.mp4 --time-range "00:00:00-00:00:10" --topic "Water Attack" --transcript amara-study\study\work\video_fixture\lesson.srt --ocr-json amara-study\study\work\video_fixture\ocr.json --store-db amara-study\study\store\study.sqlite --summary-output amara-study\study\outputs\video\phase_v1_summary.json --json

python -m study.cli kb query --store-db amara-study\study\store\study.sqlite --query "Niagara water attack curl noise" --limit 1 --include-payload --json
python -m study.cli kb query --store-db amara-study\study\store\study.sqlite --query "Strength 200" --limit 1 --include-payload --json

$summary = Get-Content -Raw -Encoding utf8 amara-study\study\outputs\video\phase_v1_summary.json | ConvertFrom-Json
$cardId = $summary.card_id
python -m study.cli feedback record --store-db amara-study\study\store\study.sqlite --card-id $cardId --template-id "niagara.water_attack" --used --review-passed --json
python -m study.cli kb query --store-db amara-study\study\store\study.sqlite --query "Water Attack" --limit 1 --include-payload --json

python -m study.cli video acceptance-pack --summary amara-study\study\outputs\video\phase_v1_summary.json --output amara-study\study\outputs\video\VIDEO-V1-acceptance-pack.md --store-db amara-study\study\store\study.sqlite --audit-json amara-study\study\outputs\STUDY-audit.json --json
python -m study.cli audit --project-root . --output amara-study\study\outputs\STUDY-audit.json --markdown-output amara-study\study\outputs\STUDY-audit.md --json
```

Expected:

- `video plan` 输出 `status=pending`。
- `video process` 输出 `status=done`，`card_id` 以 `video/Water_Attack/` 开头。
- 两次 `kb query` 命中同一视频卡，其中 `Strength 200` 通过 OCR 证据命中。
- `feedback record` 输出 `uses=1`、`review_passes=1`；后续 query 可见 `feedback_score > 0` 和 `review_status=curated`。
- `video acceptance-pack` 写出 `amara-study/study/outputs/video/VIDEO-V1-acceptance-pack.md`，并在反馈/audit 证据存在时把 VSG6/VSG7 标为 `pass`。
- `audit` 输出 `status=pass`。

## Regression 验收命令

Focused Phase V1:

```powershell
python -m pytest amara-study/study/tests/study/test_video_queue.py amara-study/study/tests/study/test_video_transcription.py amara-study/study/tests/study/test_video_vision.py amara-study/study/tests/study/test_video_timeline.py amara-study/study/tests/study/test_video_cards.py amara-study/study/tests/study/test_video_pipeline_cli.py amara-study/study/tests/study/test_video_acceptance.py amara-study/study/tests/study/test_feedback_learning.py -q
```

Expected: `19 passed`。

Pre-existing lightweight baseline:

```powershell
python -m pytest amara-study/study/tests/study/test_subtitle_reuse.py amara-study/study/tests/study/test_kb_query.py amara-study/study/tests/study/test_feedback_learning.py -q
```

Expected: `11 passed`。

Full Study + amara_local slice:

```powershell
python -m pytest amara-study/study/tests/study amara-study/study/tests/amara_local -q
```

Expected: `109 passed`。

## VSG Mapping

| Gate | Task | Required evidence |
| --- | --- | --- |
| VSG1 | Task 1, Task 6 | `video plan` bounded pending job; directory and overlong ranges rejected |
| VSG2 | Task 2, Task 6 | `narration_chunks > 0` from explicit subtitle/transcript |
| VSG3 | Task 3, Task 6 | `ocr_entries > 0`, node/parameter/UI text present |
| VSG4 | Task 4, Task 6 | `timeline_steps > 0` with narration + OCR alignment |
| VSG5 | Task 5, Task 6 | `TechniqueCard` written to SQLite and retrievable by narration/OCR query |
| VSG6 | Task 7 | `feedback_score > 0`, `review_status=curated` after approved use |
| VSG7 | Task 8 | `study audit` pass; outputs remain runtime-only; no external API/VLM by default |

## Known Limits For Next Phase

- Local OCR timestamps currently attach to the segment start when OCR is generated from sampled frames; fixture OCR JSON already carries exact timestamps.
- VLM remains disabled in Phase V1; VLM notes are contract-ready but not exercised.
- Real source-video processing requires explicit user authorization for each file or bounded time range.
- Video evidence cannot upgrade cards to `high`; high confidence still requires工程解析、verified templates, or manual curation.
