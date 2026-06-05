"""Phase V2 bounded video batch planning."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from study.video.models import VideoJob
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
    )


def _write_job_queue(jobs: list[VideoJob], output_path: str | Path) -> None:
    _write_json([job.model_dump(mode="json") for job in jobs], output_path)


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


def _write_json(payload: object, output_path: str | Path) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
