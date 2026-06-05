# Phase V2 Video Batch Governance

日期：2026-06-05 ｜ 归属：Codex 实施记录 ｜ 状态：批次计划能力已实现

## Purpose

Phase V2 的第一步不是批量处理真实课程视频，而是把“单授权片段”扩展成“单门课多片段的受控计划”。`study video batch-plan` 只生成 pending job 队列和成本摘要，不转录、不采帧、不 OCR、不 VLM。

2026-06-05 继续补充：`study video batch-process` 已能消费 bounded pending queue，但只处理带显式本地 transcript + OCR JSON 证据的 job；缺证据时写 blocker，不启动 Whisper/OCR/VLM，也不猜测生成卡。

## Command

```powershell
python -m study.cli video batch-plan --manifest amara-study\study\work\video_batch_manifest.json --queue-output amara-study\study\outputs\video\phase_v2_jobs.json --summary-output amara-study\study\outputs\video\phase_v2_batch_summary.json --max-video-minutes 15 --max-total-minutes 60 --json
```

Batch process command:

```powershell
python -m study.cli video batch-process --queue-json amara-study\study\outputs\video\phase_v2_jobs_with_evidence.json --queue-output amara-study\study\outputs\video\phase_v2_jobs_processed.json --summary-output amara-study\study\outputs\video\phase_v2_batch_process_summary.json --summaries-dir amara-study\study\outputs\video\phase_v2_job_summaries --store-db amara-study\study\store\video_phase_v2_fixture.sqlite --blockers-dir amara-study\study\outputs\blockers --max-jobs 2 --json
```

Batch acceptance command:

```powershell
python -m study.cli video batch-acceptance-pack --summary amara-study\study\outputs\video\phase_v2_batch_process_mixed_summary.json --queue-json amara-study\study\outputs\video\phase_v2_jobs_mixed_processed.json --output amara-study\study\outputs\video\VIDEO-V2-batch-acceptance-pack.md --store-db amara-study\study\store\video_phase_v2_mixed_fixture.sqlite --json
```

Manifest schema:

```json
{
  "course": "Water Attack Course",
  "jobs": [
    {
      "source": "amara-study/study/work/video_fixture/lesson.mp4",
      "time_range": "00:00:00-00:00:10",
      "topic": "Water Attack",
      "linked_project_card_id": "project/58_Water_Attack/d8b00992a090"
    }
  ]
}
```

Optional per-job `enabled_tiers` follows the Phase V1 `VideoTier` contract. `vlm` is rejected by default and requires CLI `--allow-vlm`. Optional `transcript`/`transcript_path` and `ocr_json`/`ocr_json_path` fields are propagated into `VideoJob` for later bounded processing.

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
- Batch process summary JSON:
  - `status=done|partial|blocked|pending`
  - `jobs_total`
  - `jobs_selected`
  - `status_counts`
  - `job_summaries[]` with per-job `summary_path`, `card_id`, `cost`, and optional `blocker_path`
  - aggregate `cost`
- Updated queue JSON with processed job `status` and `blocker`.
- Batch acceptance pack Markdown with BVSG1-BVSG7 status/evidence rows and per-job done/blocked table.

## Safety Gates

- Every item must be an explicit file path.
- Every item must have a bounded `START-END` time range.
- Each segment is capped by `--max-video-minutes`.
- The whole batch is capped by `--max-total-minutes`.
- Directories and unsupported file types are rejected by existing Phase V1 job governance.
- VLM stays disabled unless `--allow-vlm` is explicit.
- Batch processing requires explicit transcript and OCR JSON evidence per job.
- Jobs without explicit evidence are marked `blocked` and get a blocker report; heavy transcription/OCR/VLM remains opt-in outside this batch command.

## Verification

Runtime fixture command:

```powershell
python -m study.cli video batch-plan --manifest amara-study\study\outputs\video\phase_v2_batch_manifest.json --queue-output amara-study\study\outputs\video\phase_v2_jobs.json --summary-output amara-study\study\outputs\video\phase_v2_batch_summary.json --max-video-minutes 5 --max-total-minutes 1 --json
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
python -m pytest amara-study/study/tests/study/test_video_pipeline_cli.py::test_video_batch_plan_cli_writes_bounded_queue_and_cost_summary amara-study/study/tests/study/test_video_pipeline_cli.py::test_video_batch_plan_cli_rejects_total_minutes_over_budget -q
```

Observed during implementation: `2 passed`。

Runtime batch-process fixture command:

```powershell
python -m study.cli video batch-process --queue-json amara-study\study\outputs\video\phase_v2_jobs_with_evidence.json --queue-output amara-study\study\outputs\video\phase_v2_jobs_processed.json --summary-output amara-study\study\outputs\video\phase_v2_batch_process_summary.json --summaries-dir amara-study\study\outputs\video\phase_v2_job_summaries --store-db amara-study\study\store\video_phase_v2_fixture.sqlite --blockers-dir amara-study\study\outputs\blockers --max-jobs 2 --json
```

Observed fixture output: `status=done`, `jobs_selected=2`, `status_counts={"done": 2}`, aggregate `ocr_entries=2`, `vlm_calls=0`. `study kb query --store-db amara-study\study\store\video_phase_v2_fixture.sqlite --query "Strength 200" --limit 2 --json` returned both generated video cards.

Runtime mixed acceptance-pack fixture:

```powershell
python -m study.cli video batch-plan --manifest amara-study\study\outputs\video\phase_v2_batch_manifest_mixed_evidence.json --queue-output amara-study\study\outputs\video\phase_v2_jobs_mixed_evidence.json --summary-output amara-study\study\outputs\video\phase_v2_batch_summary_mixed_evidence.json --max-video-minutes 5 --max-total-minutes 1 --json
python -m study.cli video batch-process --queue-json amara-study\study\outputs\video\phase_v2_jobs_mixed_evidence.json --queue-output amara-study\study\outputs\video\phase_v2_jobs_mixed_processed.json --summary-output amara-study\study\outputs\video\phase_v2_batch_process_mixed_summary.json --summaries-dir amara-study\study\outputs\video\phase_v2_mixed_job_summaries --store-db amara-study\study\store\video_phase_v2_mixed_fixture.sqlite --blockers-dir amara-study\study\outputs\blockers --max-jobs 2 --json
python -m study.cli video batch-acceptance-pack --summary amara-study\study\outputs\video\phase_v2_batch_process_mixed_summary.json --queue-json amara-study\study\outputs\video\phase_v2_jobs_mixed_processed.json --output amara-study\study\outputs\video\VIDEO-V2-batch-acceptance-pack.md --store-db amara-study\study\store\video_phase_v2_mixed_fixture.sqlite --json
```

Observed mixed pack output: BVSG1-BVSG7 all `pass`; evidence includes `done cards found in store=1/1`, `blocked jobs with blocker files=1/1`, and `vlm_calls=0`.

Video focused regression:

```powershell
python -m pytest amara-study/study/tests/study/test_video_queue.py amara-study/study/tests/study/test_video_transcription.py amara-study/study/tests/study/test_video_vision.py amara-study/study/tests/study/test_video_timeline.py amara-study/study/tests/study/test_video_cards.py amara-study/study/tests/study/test_video_pipeline_cli.py amara-study/study/tests/study/test_video_acceptance.py amara-study/study/tests/study/test_feedback_learning.py -q
```

Observed during implementation: `25 passed`。

## Next Step

The next Phase V2 increment should apply the same governed path to explicitly authorized real-course segments:

- prepare a small user-authorized manifest with transcript/OCR evidence for real course clips.
- keep missing-evidence jobs blocked with reports, not heavy fallback processing.
