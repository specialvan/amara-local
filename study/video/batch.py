"""Phase V2 bounded video batch planning."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from study.video.models import VideoJob
from study.video.pipeline import run_phase_v1_video_job
from study.video.queue import build_video_job


def plan_video_batch(
    manifest_path: str | Path,
    *,
    queue_output: str | Path,
    summary_output: str | Path,
    max_video_minutes: int = 15,
    max_total_minutes: float = 60.0,
    allow_vlm: bool = False,
) -> dict[str, object]:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8-sig"))
    jobs = [
        _job_from_manifest_item(item, max_video_minutes=max_video_minutes, allow_vlm=allow_vlm)
        for item in _manifest_jobs(manifest)
    ]
    total_video_minutes = round(sum(job.time_range.duration_seconds for job in jobs) / 60, 3)
    if total_video_minutes > max_total_minutes:
        raise ValueError("batch total video minutes exceeds max_total_minutes")
    _write_job_queue(jobs, queue_output)
    summary = _summary(
        manifest,
        jobs,
        total_video_minutes=total_video_minutes,
        max_video_minutes=max_video_minutes,
        max_total_minutes=max_total_minutes,
    )
    _write_json(summary, summary_output)
    return summary


def process_video_batch(
    queue_json: str | Path,
    *,
    summary_output: str | Path,
    summaries_dir: str | Path,
    store_db: str | Path,
    blockers_dir: str | Path,
    queue_output: str | Path | None = None,
    max_jobs: int = 1,
    max_video_minutes: int = 15,
) -> dict[str, object]:
    if max_jobs < 1:
        raise ValueError("max_jobs must be >= 1")

    queue_path = Path(queue_json)
    jobs = _load_job_queue(queue_path)
    selected_indexes = [
        index for index, job in enumerate(jobs) if job.status == "pending"
    ][:max_jobs]
    job_summaries: list[dict[str, object]] = []

    for index in selected_indexes:
        job = jobs[index]
        job_summary = _process_one_job(
            job,
            summaries_dir=summaries_dir,
            store_db=store_db,
            blockers_dir=blockers_dir,
            max_video_minutes=max_video_minutes,
        )
        job_summaries.append(job_summary)
        jobs[index] = job.model_copy(
            update={
                "status": job_summary["status"],
                "blocker": job_summary.get("blocker"),
            }
        )

    updated_queue_path = Path(queue_output) if queue_output else queue_path
    _write_job_queue(jobs, updated_queue_path)
    summary = _process_summary(
        jobs,
        job_summaries=job_summaries,
        queue_json=queue_path,
        queue_output=updated_queue_path,
        max_jobs=max_jobs,
    )
    _write_json(summary, summary_output)
    return summary


def _manifest_jobs(manifest: dict[str, object]) -> list[dict[str, object]]:
    raw_jobs = manifest.get("jobs", [])
    if not isinstance(raw_jobs, list) or not raw_jobs:
        raise ValueError("video batch manifest must contain non-empty jobs list")
    return [item for item in raw_jobs if isinstance(item, dict)]


def _job_from_manifest_item(item: dict[str, object], *, max_video_minutes: int, allow_vlm: bool) -> VideoJob:
    enabled_tiers = [str(tier) for tier in item.get("enabled_tiers", [])]
    if "vlm" in enabled_tiers and not allow_vlm:
        raise ValueError("vlm tier requires --allow-vlm")
    return build_video_job(
        str(item["source"]),
        time_range=str(item["time_range"]),
        topic=str(item["topic"]),
        max_video_minutes=max_video_minutes,
        enabled_tiers=enabled_tiers if enabled_tiers else None,
        linked_project_card_id=str(item.get("linked_project_card_id", "")),
        transcript_path=str(item.get("transcript_path") or item.get("transcript") or ""),
        ocr_json_path=str(item.get("ocr_json_path") or item.get("ocr_json") or ""),
    )


def _load_job_queue(queue_path: Path) -> list[VideoJob]:
    payload = json.loads(queue_path.read_text(encoding="utf-8-sig"))
    if isinstance(payload, dict):
        payload = [payload]
    if not isinstance(payload, list):
        raise ValueError("video job queue must be a list")
    return [VideoJob.model_validate(item) for item in payload if isinstance(item, dict)]


def _write_job_queue(jobs: list[VideoJob], output_path: str | Path) -> None:
    _write_json([job.model_dump(mode="json") for job in jobs], output_path)


def _process_one_job(
    job: VideoJob,
    *,
    summaries_dir: str | Path,
    store_db: str | Path,
    blockers_dir: str | Path,
    max_video_minutes: int,
) -> dict[str, object]:
    summary_path = Path(summaries_dir) / f"{_safe_job_filename(job.job_id)}.summary.json"
    transcript_path = Path(job.transcript_path) if job.transcript_path else None
    ocr_json_path = Path(job.ocr_json_path) if job.ocr_json_path else None
    if transcript_path is None or ocr_json_path is None:
        return _blocked_job_summary(
            job,
            summary_path=summary_path,
            blockers_dir=blockers_dir,
            reason="batch processing requires explicit transcript and OCR evidence",
        )
    if not transcript_path.is_file() or not ocr_json_path.is_file():
        return _blocked_job_summary(
            job,
            summary_path=summary_path,
            blockers_dir=blockers_dir,
            reason="explicit transcript and OCR evidence paths must both exist",
        )

    summary = run_phase_v1_video_job(
        source=job.source_path,
        time_range=job.time_range.to_label(),
        topic=job.topic,
        transcript_path=transcript_path,
        ocr_json_path=ocr_json_path,
        store_db=store_db,
        summary_output=summary_path,
        blockers_dir=blockers_dir,
        max_video_minutes=max_video_minutes,
        linked_project_card_id=job.linked_project_card_id,
    )
    if _summary_has_passed_multimodal_gate(summary):
        return {
            "job_id": job.job_id,
            "status": "done",
            "summary_path": str(summary_path),
            "card_id": str(summary.get("card_id", "")),
            "cost": dict(summary.get("cost") or {}),
            "blocker": None,
            "blocker_path": None,
        }

    reason = "video job did not produce narration+OCR aligned card evidence"
    blocker_path = _write_batch_blocker(blockers_dir, job, reason=reason)
    return {
        "job_id": job.job_id,
        "status": "blocked",
        "summary_path": str(summary_path),
        "card_id": str(summary.get("card_id", "")),
        "cost": dict(summary.get("cost") or {}),
        "blocker": reason,
        "blocker_path": str(blocker_path),
    }


def _blocked_job_summary(
    job: VideoJob,
    *,
    summary_path: Path,
    blockers_dir: str | Path,
    reason: str,
) -> dict[str, object]:
    blocker_path = _write_batch_blocker(blockers_dir, job, reason=reason)
    payload = {
        "status": "blocked",
        "job": job.model_dump(mode="json"),
        "card_id": "",
        "cost": {
            "video_minutes": round(job.time_range.duration_seconds / 60, 3),
            "frames_sampled": 0,
            "ocr_entries": 0,
            "vlm_calls": 0,
        },
        "blockers": [str(blocker_path)],
    }
    _write_json(payload, summary_path)
    return {
        "job_id": job.job_id,
        "status": "blocked",
        "summary_path": str(summary_path),
        "card_id": "",
        "cost": payload["cost"],
        "blocker": reason,
        "blocker_path": str(blocker_path),
    }


def _summary_has_passed_multimodal_gate(summary: dict[str, object]) -> bool:
    statuses = summary.get("vsg_statuses")
    return isinstance(statuses, dict) and statuses.get("VSG5") == "pass"


def _summary(
    manifest: dict[str, object],
    jobs: list[VideoJob],
    *,
    total_video_minutes: float,
    max_video_minutes: int,
    max_total_minutes: float,
) -> dict[str, object]:
    status_counts = Counter(job.status for job in jobs)
    vlm_calls_planned = sum(1 for job in jobs if "vlm" in job.enabled_tiers)
    return {
        "status": "planned",
        "course": str(manifest.get("course", "")),
        "jobs_planned": len(jobs),
        "total_video_minutes": total_video_minutes,
        "max_video_minutes": max_video_minutes,
        "max_total_minutes": max_total_minutes,
        "vlm_calls_planned": vlm_calls_planned,
        "status_counts": dict(sorted(status_counts.items())),
    }


def _process_summary(
    jobs: list[VideoJob],
    *,
    job_summaries: list[dict[str, object]],
    queue_json: Path,
    queue_output: Path,
    max_jobs: int,
) -> dict[str, object]:
    status_counts = dict(sorted(Counter(job.status for job in jobs).items()))
    return {
        "status": _batch_status(status_counts),
        "jobs_total": len(jobs),
        "jobs_selected": len(job_summaries),
        "max_jobs": max_jobs,
        "queue_json": str(queue_json),
        "queue_output": str(queue_output),
        "status_counts": status_counts,
        "job_summaries": job_summaries,
        "cost": _aggregate_cost(job_summaries),
    }


def _batch_status(status_counts: dict[str, int]) -> str:
    if status_counts.get("pending"):
        return "partial" if any(
            status_counts.get(status, 0) for status in ("done", "blocked")
        ) else "pending"
    if status_counts.get("blocked") and not status_counts.get("done"):
        return "blocked"
    if status_counts.get("blocked"):
        return "partial"
    return "done"


def _aggregate_cost(job_summaries: list[dict[str, object]]) -> dict[str, object]:
    totals = {
        "video_minutes": 0.0,
        "frames_sampled": 0,
        "ocr_entries": 0,
        "vlm_calls": 0,
    }
    for item in job_summaries:
        cost = item.get("cost")
        if not isinstance(cost, dict):
            continue
        totals["video_minutes"] += float(cost.get("video_minutes", 0.0))
        totals["frames_sampled"] += int(cost.get("frames_sampled", 0))
        totals["ocr_entries"] += int(cost.get("ocr_entries", 0))
        totals["vlm_calls"] += int(cost.get("vlm_calls", 0))
    totals["video_minutes"] = round(totals["video_minutes"], 3)
    return totals


def _write_batch_blocker(
    blockers_dir: str | Path,
    job: VideoJob,
    *,
    reason: str,
) -> Path:
    blockers = Path(blockers_dir)
    blockers.mkdir(parents=True, exist_ok=True)
    blocker_path = blockers / f"{_safe_job_filename(job.job_id)}_batch.md"
    blocker_path.write_text(
        "\n".join(
            [
                f"# Blocker: {job.job_id}",
                "",
                f"- source: {job.source_path}",
                f"- kind: {job.source_kind}",
                f"- content_hash: {job.content_fingerprint}",
                "",
                "## Reason",
                "",
                reason,
                "",
            ]
        ),
        encoding="utf-8",
    )
    return blocker_path


def _safe_job_filename(job_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", job_id).strip("_") or "video_job"


def _write_json(payload: object, output_path: str | Path) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
