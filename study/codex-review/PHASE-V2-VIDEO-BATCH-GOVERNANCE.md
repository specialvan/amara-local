# Phase V2 Video Batch Governance

日期：2026-06-05 ｜ 归属：Codex 实施记录 ｜ 状态：批次计划能力已实现

## Purpose

Phase V2 的第一步不是批量处理真实课程视频，而是把“单授权片段”扩展成“单门课多片段的受控计划”。`study video batch-plan` 只生成 pending job 队列和成本摘要，不转录、不采帧、不 OCR、不 VLM。

## Command

```powershell
python -m study.cli video batch-plan --manifest study\work\video_batch_manifest.json --queue-output study\outputs\video\phase_v2_jobs.json --summary-output study\outputs\video\phase_v2_batch_summary.json --max-video-minutes 15 --max-total-minutes 60 --json
```

Manifest schema:

```json
{
  "course": "Water Attack Course",
  "jobs": [
    {
      "source": "study/work/video_fixture/lesson.mp4",
      "time_range": "00:00:00-00:00:10",
      "topic": "Water Attack",
      "linked_project_card_id": "project/58_Water_Attack/d8b00992a090"
    }
  ]
}
```

Optional per-job `enabled_tiers` follows the Phase V1 `VideoTier` contract. `vlm` is rejected by default and requires CLI `--allow-vlm`.

## Outputs

- Queue JSON: list of `VideoJob` payloads, all `status=pending`.
- Summary JSON:
  - `status=planned`
  - `course`
  - `jobs_planned`
  - `total_video_minutes`
  - `max_video_minutes`
  - `max_total_minutes`
  - `vlm_calls_planned`
  - `status_counts`

## Safety Gates

- Every item must be an explicit file path.
- Every item must have a bounded `START-END` time range.
- Each segment is capped by `--max-video-minutes`.
- The whole batch is capped by `--max-total-minutes`.
- Directories and unsupported file types are rejected by existing Phase V1 job governance.
- VLM stays disabled unless `--allow-vlm` is explicit.

## Verification

Runtime fixture command:

```powershell
python -m study.cli video batch-plan --manifest study\outputs\video\phase_v2_batch_manifest.json --queue-output study\outputs\video\phase_v2_jobs.json --summary-output study\outputs\video\phase_v2_batch_summary.json --max-video-minutes 5 --max-total-minutes 1 --json
```

Observed fixture output:

```json
{
  "status": "planned",
  "course": "Water Attack Fixture Course",
  "jobs_planned": 2,
  "total_video_minutes": 0.333,
  "max_video_minutes": 5,
  "max_total_minutes": 1.0,
  "vlm_calls_planned": 0,
  "status_counts": {"pending": 2}
}
```

Focused command:

```powershell
python -m pytest study/tests/study/test_video_pipeline_cli.py::test_video_batch_plan_cli_writes_bounded_queue_and_cost_summary study/tests/study/test_video_pipeline_cli.py::test_video_batch_plan_cli_rejects_total_minutes_over_budget -q
```

Observed during implementation: `2 passed`。

Video focused regression:

```powershell
python -m pytest study/tests/study/test_video_queue.py study/tests/study/test_video_transcription.py study/tests/study/test_video_vision.py study/tests/study/test_video_timeline.py study/tests/study/test_video_cards.py study/tests/study/test_video_pipeline_cli.py study/tests/study/test_video_acceptance.py study/tests/study/test_feedback_learning.py -q
```

Observed during implementation: `22 passed`。

## Next Step

The next Phase V2 increment should consume this planned queue in bounded batches:

- process N pending jobs with an explicit cap,
- write per-job summaries,
- aggregate done/blocked/pending counts,
- render a Phase V2 batch acceptance pack for Opus.
