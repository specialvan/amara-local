"""Bounded keyframe sampling helpers for Phase V1 video evidence."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from study.video.models import VideoJob, format_seconds


def build_ffmpeg_sample_command(
    job: VideoJob,
    *,
    frames_dir: str | Path,
    fps: float = 0.5,
    max_frames: int = 24,
) -> list[str]:
    output_dir = Path(frames_dir)
    duration = job.time_range.duration_seconds
    return [
        "ffmpeg",
        "-y",
        "-ss",
        format_seconds(job.time_range.start_seconds),
        "-t",
        format_seconds(duration),
        "-i",
        job.source_path,
        "-vf",
        f"fps={fps}",
        "-frames:v",
        str(max_frames),
        str(output_dir / "frame_%04d.png"),
    ]


def write_sample_manifest(
    job: VideoJob,
    frames: list[str | Path],
    output_path: str | Path,
    *,
    fps: float,
    max_frames: int,
) -> dict[str, object]:
    payload = {
        "job_id": job.job_id,
        "source_path": job.source_path,
        "time_range": job.time_range.to_label(),
        "sampling_mode": "bounded_keyframes",
        "continuous_frames": False,
        "fps": fps,
        "max_frames": max_frames,
        "frames_sampled": len(frames),
        "frames": [str(path) for path in frames],
    }
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def sample_frames_with_ffmpeg(
    job: VideoJob,
    *,
    frames_dir: str | Path,
    fps: float = 0.5,
    max_frames: int = 24,
    runner=subprocess.run,
) -> list[Path]:
    output_dir = Path(frames_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    command = build_ffmpeg_sample_command(job, frames_dir=output_dir, fps=fps, max_frames=max_frames)
    runner(command, check=True, capture_output=True, text=True)
    return sorted(output_dir.glob("frame_*.png"))
