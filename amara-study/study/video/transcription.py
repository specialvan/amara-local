"""Narration evidence for Phase V1 video jobs."""

from __future__ import annotations

from pathlib import Path

from study.transcribe.subtitles import parse_subtitle_file
from study.video.models import NarrationChunk, VideoJob


def collect_narration(
    job: VideoJob,
    *,
    transcript_path: str | Path | None,
    blockers_dir: str | Path,
    allow_whisper: bool = False,
) -> dict[str, object]:
    if transcript_path:
        cues = parse_subtitle_file(transcript_path)
        chunks = [
            NarrationChunk(t=cue.start, end=cue.end, text=cue.text, source="subtitle").model_dump(mode="json")
            for cue in cues
        ]
        return {"status": "done", "chunks": chunks, "blocker": None}
    if "whisper" in job.enabled_tiers and not allow_whisper:
        blocker = _write_transcription_blocker(
            blockers_dir,
            job,
            reason="Whisper transcription was requested but allow_whisper is false.",
        )
        return {"status": "blocked", "chunks": [], "blocker": str(blocker)}
    if "whisper" in job.enabled_tiers and allow_whisper:
        blocker = _write_transcription_blocker(
            blockers_dir,
            job,
            reason="Whisper execution is intentionally blocked in this plan because Phase V1 accepts only explicit transcript/subtitle evidence.",
        )
        return {"status": "blocked", "chunks": [], "blocker": str(blocker)}
    return {"status": "deferred", "chunks": [], "blocker": None}


def _write_transcription_blocker(blockers_dir: str | Path, job: VideoJob, *, reason: str) -> Path:
    blockers = Path(blockers_dir)
    blockers.mkdir(parents=True, exist_ok=True)
    path = blockers / f"{job.job_id.replace('/', '_')}_transcription.md"
    path.write_text(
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
    return path
