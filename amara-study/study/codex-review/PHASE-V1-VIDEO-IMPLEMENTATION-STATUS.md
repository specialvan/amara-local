# Phase V1 Video Knowledge Loop Implementation Status

日期：2026-06-05 ｜ 归属：Codex 实施记录 ｜ 状态：Phase V1 fixture 闭环已实现并验证

## Scope

本记录只说明 Codex 已实施内容和自检证据。Opus 的通过/不通过判定仍以独立评审文件为准。

已实现的 Phase V1 是“一段授权视频/fixture -> 字幕旁白 -> OCR 证据 -> 时间线 -> TechniqueCard -> Study/amara_local 检索 -> feedback 回写 -> 验收包/审计”的最小闭环。真实 `E:\` / `G:\` 素材未被写入，VLM 和外部 API 默认未启用。

## Implemented Commits

| Commit | Scope | Main files |
| --- | --- | --- |
| `5150aeb` | 视频 Phase V1 作业治理 | `amara-study/study/video/models.py`, `amara-study/study/video/queue.py`, `test_video_queue.py` |
| `554b6a8` | 字幕/旁白证据收集 | `amara-study/study/video/transcription.py`, `test_video_transcription.py` |
| `d640873` | 关键帧采样与 OCR 证据 | `amara-study/study/vision/sampler.py`, `amara-study/study/vision/ocr.py`, `test_video_vision.py` |
| `10082ac` | 多模态时间线对齐 | `amara-study/study/align/timeline.py`, `test_video_timeline.py` |
| `2b2d9df` | 视频证据技法卡构建 | `amara-study/study/cards/video.py`, `test_video_cards.py` |
| `be90031` | CLI 闭环和 OCR 检索 | `amara-study/study/cli.py`, `amara-study/study/video/pipeline.py`, `amara-study/study/store/retrieval.py`, `test_video_pipeline_cli.py` |
| `1286667` | Video Phase V1 验收包 | `amara-study/study/quality/video_acceptance.py`, `test_video_acceptance.py` |

## Verified Commands

Focused baseline:

```powershell
python -m pytest amara-study/study/tests/study/test_subtitle_reuse.py amara-study/study/tests/study/test_kb_query.py amara-study/study/tests/study/test_feedback_learning.py -q
```

Observed: `11 passed`。

Focused Phase V1:

```powershell
python -m pytest amara-study/study/tests/study/test_video_queue.py amara-study/study/tests/study/test_video_transcription.py amara-study/study/tests/study/test_video_vision.py amara-study/study/tests/study/test_video_timeline.py amara-study/study/tests/study/test_video_cards.py amara-study/study/tests/study/test_video_pipeline_cli.py amara-study/study/tests/study/test_video_acceptance.py amara-study/study/tests/study/test_feedback_learning.py -q
```

Observed: `19 passed`。

Full Study + amara_local slice:

```powershell
python -m pytest amara-study/study/tests/study amara-study/study/tests/amara_local -q
```

Observed: `109 passed`。

Audit:

```powershell
python -m study.cli audit --project-root . --output amara-study\study\outputs\STUDY-audit.json --markdown-output amara-study\study\outputs\STUDY-audit.md --json
```

Observed: top-level `status=pass`。

## Fixture Evidence

Runtime fixture paths:

- `amara-study/study/work/video_fixture/lesson.mp4`
- `amara-study/study/work/video_fixture/lesson.srt`
- `amara-study/study/work/video_fixture/ocr.json`

Runtime outputs:

- `amara-study/study/outputs/video/phase_v1_summary.json`
- `amara-study/study/outputs/video/VIDEO-V1-acceptance-pack.md`

Observed fixture result:

- `card_id`: `video/Water_Attack/71373d73e089`
- `narration_chunks`: `1`
- `ocr_entries`: `1`
- `timeline_steps`: `1`
- `video_minutes`: `0.167`
- `vlm_calls`: `0`
- VSG1-VSG5 in summary: `pass`
- VSG6 completed by `feedback record --used --review-passed`
- VSG7 completed by `study audit` returning `pass`

Retrieval checks:

- Query `Niagara water attack curl noise` returned the video card.
- Query `Strength 200` returned the same video card through OCR/project evidence.
- After feedback, `feedback_score=3.5` and `review_status=curated` were visible on re-query.

## Current Acceptance Pack

`study video acceptance-pack` is generated from the summary JSON and can now take `--store-db` plus `--audit-json`. With those evidence inputs it promotes VSG6 from feedback summary (`uses > 0` and `review_passes > 0`) and VSG7 from audit JSON (`status=pass`) instead of leaving both gates pending after the separate feedback/audit commands.

## Remaining Limits

- Phase V1 proves fixture and authorized-file flow; it does not authorize batch processing of hundreds of GB of videos.
- Local ffmpeg/tesseract are optional runtime flags; tests use injected runners and do not require tool installation.
- Local OCR from sampled frames currently uses the segment start timestamp for all generated OCR entries; explicit OCR JSON supports exact timestamps.
- VLM notes are modeled but not enabled by default.
- Video evidence remains `mid` or `low`; `high` confidence must come from工程解析、verified templates, or human/Codex curation.

## Workspace Notes

This Codex documentation commit is scoped to `study/codex-review/` only. Runtime outputs, coverage files, and unrelated tracked workspace changes are not part of Codex documentation commits.
