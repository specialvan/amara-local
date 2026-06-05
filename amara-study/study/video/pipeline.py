"""Phase V1 single authorized video segment pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from study.align.timeline import align_video_timeline
from study.cards.embeddings import local_card_embedding
from study.cards.video import build_video_card
from study.store.sqlite_store import StudyStore
from study.video.models import NarrationChunk, format_seconds
from study.video.queue import build_video_job
from study.video.transcription import collect_narration
from study.vision.ocr import load_ocr_json, ocr_frames_with_tesseract
from study.vision.sampler import sample_frames_with_ffmpeg


def run_phase_v1_video_job(
    *,
    source: str | Path,
    time_range: str,
    topic: str,
    transcript_path: str | Path | None,
    ocr_json_path: str | Path | None,
    store_db: str | Path,
    summary_output: str | Path,
    blockers_dir: str | Path,
    frames_dir: str | Path | None = None,
    enable_ffmpeg_sampling: bool = False,
    enable_local_ocr: bool = False,
    fps: float = 0.5,
    max_frames: int = 24,
    max_video_minutes: int = 15,
    linked_project_card_id: str = "",
) -> dict[str, object]:
    job = build_video_job(
        source,
        time_range=time_range,
        topic=topic,
        max_video_minutes=max_video_minutes,
        linked_project_card_id=linked_project_card_id,
    )
    narration_result = collect_narration(job, transcript_path=transcript_path, blockers_dir=blockers_dir)
    narration = [NarrationChunk.model_validate(item) for item in narration_result["chunks"]]
    frames: list[Path] = []
    if enable_ffmpeg_sampling:
        if frames_dir is None:
            raise ValueError("--frames-dir is required when --enable-ffmpeg-sampling is used")
        frames = sample_frames_with_ffmpeg(job, frames_dir=frames_dir, fps=fps, max_frames=max_frames)
    if ocr_json_path:
        ocr_entries = load_ocr_json(ocr_json_path)
    elif enable_local_ocr:
        ocr_entries = ocr_frames_with_tesseract(frames, start_t=format_seconds(job.time_range.start_seconds))
    else:
        ocr_entries = []
    timeline = align_video_timeline(narration, ocr_entries, vlm_notes=[])
    card = build_video_card(job, narration=narration, screen_ocr=ocr_entries, timeline=timeline)
    store = StudyStore(store_db)
    store.initialize()
    store.upsert_card(card, embedding=local_card_embedding(card))
    summary = {
        "status": "done",
        "job": job.model_dump(mode="json"),
        "card_id": card.card_id,
        "narration_chunks": len(narration),
        "ocr_entries": len(ocr_entries),
        "timeline_steps": len(timeline),
        "vsg_statuses": _vsg_statuses(narration, ocr_entries, timeline, card.card_id),
        "cost": {
            "video_minutes": round(job.time_range.duration_seconds / 60, 3),
            "frames_sampled": len(frames),
            "ocr_entries": len(ocr_entries),
            "vlm_calls": 0,
        },
        "blockers": [narration_result["blocker"]] if narration_result.get("blocker") else [],
    }
    output = Path(summary_output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def _vsg_statuses(narration: list[NarrationChunk], ocr_entries: list[object], timeline: list[object], card_id: str) -> dict[str, str]:
    return {
        "VSG1": "pass",
        "VSG2": "pass" if narration else "blocked",
        "VSG3": "pass" if ocr_entries else "blocked",
        "VSG4": "pass" if timeline else "blocked",
        "VSG5": "pass" if card_id and narration and ocr_entries and timeline else "blocked",
        "VSG6": "pending_feedback",
        "VSG7": "pending_audit",
    }
