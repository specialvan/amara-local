"""Video Phase V1 job governance and bounded queue creation."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from study.ingest.inventory import classify_path
from study.video.models import VideoJob, VideoTier, VideoTimeRange, parse_timecode_seconds, path_label


def parse_time_range(value: str) -> VideoTimeRange:
    if "-" not in value:
        raise ValueError("time_range must use START-END, for example 00:01:00-00:03:30")
    left, right = value.split("-", 1)
    start_seconds = parse_timecode_seconds(left.strip())
    end_seconds = parse_timecode_seconds(right.strip())
    if end_seconds <= start_seconds:
        raise ValueError("time_range end must be greater than start")
    return VideoTimeRange(start_seconds=start_seconds, end_seconds=end_seconds)


def build_video_job(
    source_path: str | Path,
    *,
    time_range: str,
    topic: str,
    max_video_minutes: int = 15,
    enabled_tiers: list[VideoTier] | None = None,
    linked_project_card_id: str = "",
    transcript_path: str | Path = "",
    ocr_json_path: str | Path = "",
) -> VideoJob:
    source = Path(source_path)
    if not source.exists() or not source.is_file():
        raise ValueError(f"source must be a file: {source}")
    source_kind = classify_path(source)
    if source_kind not in {"video", "audio", "subtitle"}:
        raise ValueError(f"source must be video/audio/subtitle for Phase V1: {source}")
    parsed_range = parse_time_range(time_range)
    if parsed_range.duration_seconds > max_video_minutes * 60:
        raise ValueError("time_range exceeds max_video_minutes")
    fingerprint = _deferred_media_fingerprint(source, source_kind)
    job_id = _job_id(source, parsed_range.to_label(), topic)
    return VideoJob(
        job_id=job_id,
        source_path=str(source),
        source_kind=source_kind,
        content_fingerprint=fingerprint,
        topic=topic,
        time_range=parsed_range,
        enabled_tiers=enabled_tiers or ["subtitle", "frame_sample", "ocr", "align"],
        linked_project_card_id=linked_project_card_id,
        transcript_path=str(transcript_path) if transcript_path else "",
        ocr_json_path=str(ocr_json_path) if ocr_json_path else "",
    )


def write_video_job(job: VideoJob, output_path: str | Path) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(job.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8")


def load_video_job(path: str | Path) -> VideoJob:
    return VideoJob.model_validate_json(Path(path).read_text(encoding="utf-8"))


def _deferred_media_fingerprint(path: Path, source_kind: str) -> str:
    stat = path.stat()
    return f"deferred:{source_kind}:{stat.st_size}:{int(stat.st_mtime_ns)}:{path.name}"


def _job_id(path: Path, time_range_label: str, topic: str) -> str:
    raw = f"{path.resolve()}|{time_range_label}|{topic}".encode("utf-8")
    digest = hashlib.sha1(raw).hexdigest()[:12]
    safe_topic = re.sub(r"[^a-zA-Z0-9_\-]+", "_", topic.strip()).strip("_") or "video"
    return f"video/{safe_topic}/{path_label(path)}/{digest}"
