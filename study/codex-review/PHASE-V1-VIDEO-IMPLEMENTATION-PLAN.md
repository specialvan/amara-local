# Phase V1 Video Knowledge Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Phase V1 single-authorized-segment loop: video job governance, subtitle/transcript ingestion, frame sampling, OCR, timeline alignment, multimodal TechniqueCard creation, amara_local retrieval, feedback, and VSG1-VSG7 evidence output.

**Architecture:** Add a narrow `study/video/` package for video job policy and orchestration, reuse existing `transcribe/subtitles.py`, `store`, `cards`, `feedback`, and add focused `vision/` and `align/` modules for sampled frame OCR and timeline alignment. Real video work is explicit and bounded by `--source`, `--time-range`, and `--max-video-minutes`; tests use small fixture files and monkeypatched runners so CI never touches the real `E:\` / `G:\` sources.

**Tech Stack:** Python 3.11, pydantic, pytest, local SQLite, existing `study` CLI, optional local `ffmpeg`, optional local `pytesseract`; external APIs and VLM remain disabled by default.

---

## File Structure

- Create `study/video/__init__.py`: package marker and public exports.
- Create `study/video/models.py`: immutable/Pydantic contracts for video jobs, time ranges, narration, OCR, timeline, and summaries.
- Create `study/video/queue.py`: source authorization, time-range parsing, max-minute enforcement, deferred media fingerprinting, and job JSON writing.
- Create `study/video/transcription.py`: load user-supplied subtitle/transcript evidence; write blocker if Whisper is requested but unavailable or unauthorized.
- Create `study/vision/sampler.py`: bounded ffmpeg command construction and sample manifest writing.
- Create `study/vision/ocr.py`: OCR fixture ingestion plus optional local pytesseract frame OCR.
- Create `study/align/timeline.py`: align narration, OCR, and optional VLM notes by timestamp.
- Create `study/cards/video.py`: build `TechniqueCard` from a Phase V1 evidence bundle.
- Create `study/video/pipeline.py`: orchestrate one authorized Phase V1 job and write `phase_v1_summary.json`.
- Create `study/quality/video_acceptance.py`: render VSG1-VSG7 evidence pack from Phase V1 summary.
- Modify `study/cli.py`: add `study video plan`, `study video process`, and `study video acceptance-pack`.
- Modify `study/quality/audit.py`: include Phase V1 evidence only when explicitly provided; do not make video evidence mandatory for lightweight SG audit.
- Add tests under `study/tests/study/`:
  - `test_video_queue.py`
  - `test_video_transcription.py`
  - `test_video_vision.py`
  - `test_video_timeline.py`
  - `test_video_cards.py`
  - `test_video_pipeline_cli.py`
  - `test_video_acceptance.py`

---

### Task 1: Video Job Governance

**Files:**
- Create: `study/video/__init__.py`
- Create: `study/video/models.py`
- Create: `study/video/queue.py`
- Test: `study/tests/study/test_video_queue.py`

- [ ] **Step 1: Write failing tests for source and time-range policy**

Create `study/tests/study/test_video_queue.py`:

```python
import json

import pytest

from study.video.queue import build_video_job, parse_time_range, write_video_job


def test_parse_time_range_accepts_bounded_segment():
    parsed = parse_time_range("00:01:00-00:03:30")

    assert parsed.start_seconds == 60.0
    assert parsed.end_seconds == 210.0
    assert parsed.duration_seconds == 150.0
    assert parsed.to_label() == "00:01:00.000-00:03:30.000"


def test_build_video_job_rejects_directories_and_overlong_ranges(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video bytes")

    with pytest.raises(ValueError, match="time_range exceeds max_video_minutes"):
        build_video_job(
            source,
            time_range="00:00:00-00:20:00",
            topic="Water Attack",
            max_video_minutes=5,
        )

    with pytest.raises(ValueError, match="source must be a file"):
        build_video_job(tmp_path, time_range="00:00:00-00:01:00", topic="Water Attack")


def test_write_video_job_records_deferred_media_fingerprint(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video bytes")
    output = tmp_path / "job.json"

    job = build_video_job(
        source,
        time_range="00:00:01-00:00:11",
        topic="Water Attack",
        linked_project_card_id="project/58_Water_Attack/d8b00992a090",
        enabled_tiers=["subtitle", "frame_sample", "ocr", "align"],
    )
    write_video_job(job, output)

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["source_path"] == str(source)
    assert payload["source_kind"] == "video"
    assert payload["content_fingerprint"].startswith("deferred:video:")
    assert payload["linked_project_card_id"] == "project/58_Water_Attack/d8b00992a090"
    assert payload["enabled_tiers"] == ["subtitle", "frame_sample", "ocr", "align"]
    assert payload["status"] == "pending"
```

- [ ] **Step 2: Run the new tests and verify they fail**

Run:

```bash
python -m pytest study/tests/study/test_video_queue.py -q
```

Expected: fail with `ModuleNotFoundError: No module named 'study.video'`.

- [ ] **Step 3: Add the video job models**

Create `study/video/__init__.py`:

```python
"""Phase V1 video knowledge loop package."""
```

Create `study/video/models.py`:

```python
"""Contracts for bounded Phase V1 video knowledge jobs."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


VideoTier = Literal["subtitle", "whisper", "frame_sample", "ocr", "vlm", "align"]


class VideoTimeRange(BaseModel):
    start_seconds: float
    end_seconds: float

    @property
    def duration_seconds(self) -> float:
        return round(self.end_seconds - self.start_seconds, 3)

    def to_label(self) -> str:
        return f"{format_seconds(self.start_seconds)}-{format_seconds(self.end_seconds)}"


class VideoJob(BaseModel):
    job_id: str
    source_path: str
    source_kind: Literal["video", "audio", "subtitle"]
    content_fingerprint: str
    topic: str
    time_range: VideoTimeRange
    enabled_tiers: list[VideoTier] = Field(default_factory=list)
    linked_project_card_id: str = ""
    status: Literal["pending", "done", "blocked", "deferred"] = "pending"
    blocker: str | None = None


class NarrationChunk(BaseModel):
    t: str
    end: str = ""
    text: str
    source: Literal["subtitle", "transcript", "whisper"] = "subtitle"


class ScreenOcrEntry(BaseModel):
    t: str
    frame_ref: str
    text: str
    nodes: list[str] = Field(default_factory=list)
    params: dict[str, str] = Field(default_factory=dict)
    confidence: float = 0.0


class TimelineStep(BaseModel):
    t_start: str
    t_end: str
    narration: str = ""
    screen_ocr: dict[str, object] = Field(default_factory=dict)
    vlm_note: str = ""
    confidence: Literal["low", "mid"] = "low"
    evidence_refs: list[str] = Field(default_factory=list)


def format_seconds(seconds: float) -> str:
    total_ms = int(round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d}.{milliseconds:03d}"


def parse_timecode_seconds(value: str) -> float:
    cleaned = value.replace(",", ".")
    parts = cleaned.split(":")
    if len(parts) == 2:
        parts = ["00", *parts]
    if len(parts) != 3:
        raise ValueError(f"invalid timecode: {value}")
    hours, minutes, seconds_text = parts
    if "." in seconds_text:
        seconds, millis = seconds_text.split(".", 1)
        fraction = float(f"0.{millis}")
    else:
        seconds = seconds_text
        fraction = 0.0
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + fraction


def path_label(path: str | Path) -> str:
    return Path(path).name.replace(" ", "_")
```

- [ ] **Step 4: Add source validation and job writing**

Create `study/video/queue.py`:

```python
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
    safe_topic = re.sub(r"[^a-zA-Z0-9_\\-]+", "_", topic.strip()).strip("_") or "video"
    return f"video/{safe_topic}/{path_label(path)}/{digest}"
```

- [ ] **Step 5: Run and commit**

Run:

```bash
python -m pytest study/tests/study/test_video_queue.py -q
```

Expected: all tests pass.

Commit:

```bash
git add study/video/__init__.py study/video/models.py study/video/queue.py study/tests/study/test_video_queue.py
git commit -m "feat: 添加视频 Phase V1 作业治理"
```

---

### Task 2: Narration Evidence Collection

**Files:**
- Create: `study/video/transcription.py`
- Test: `study/tests/study/test_video_transcription.py`

- [ ] **Step 1: Write failing tests for subtitle reuse and Whisper blocker**

Create `study/tests/study/test_video_transcription.py`:

```python
import json

from study.video.queue import build_video_job
from study.video.transcription import collect_narration


def test_collect_narration_reuses_explicit_subtitle_file(tmp_path):
    video = tmp_path / "lesson.mp4"
    video.write_bytes(b"fake video")
    subtitle = tmp_path / "lesson.srt"
    subtitle.write_text(
        "1\n00:00:01,000 --> 00:00:04,000\nNiagara water attack impact.\n",
        encoding="utf-8",
    )
    job = build_video_job(video, time_range="00:00:00-00:00:10", topic="Water Attack")

    result = collect_narration(job, transcript_path=subtitle, blockers_dir=tmp_path / "blockers")

    assert result["status"] == "done"
    assert result["chunks"][0]["text"] == "Niagara water attack impact."
    assert result["chunks"][0]["source"] == "subtitle"
    assert result["blocker"] is None


def test_collect_narration_writes_blocker_when_whisper_requested_without_authorization(tmp_path):
    video = tmp_path / "lesson.mp4"
    video.write_bytes(b"fake video")
    job = build_video_job(
        video,
        time_range="00:00:00-00:00:10",
        topic="Water Attack",
        enabled_tiers=["whisper"],
    )

    result = collect_narration(job, transcript_path=None, blockers_dir=tmp_path / "blockers", allow_whisper=False)

    assert result["status"] == "blocked"
    assert result["chunks"] == []
    blocker_path = tmp_path / "blockers" / f"{job.job_id.replace('/', '_')}_transcription.md"
    assert blocker_path.exists()
    assert "- kind: video" in blocker_path.read_text(encoding="utf-8")
    assert json.loads(json.dumps(result, ensure_ascii=False)) == result
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
python -m pytest study/tests/study/test_video_transcription.py -q
```

Expected: fail with `ModuleNotFoundError: No module named 'study.video.transcription'`.

- [ ] **Step 3: Add narration collection and blocker writing**

Create `study/video/transcription.py`:

```python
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
```

- [ ] **Step 4: Run and commit**

Run:

```bash
python -m pytest study/tests/study/test_video_transcription.py -q
```

Expected: all tests pass.

Commit:

```bash
git add study/video/transcription.py study/tests/study/test_video_transcription.py
git commit -m "feat: 添加视频旁白证据收集"
```

---

### Task 3: Frame Sampling and OCR Evidence

**Files:**
- Create: `study/vision/sampler.py`
- Create: `study/vision/ocr.py`
- Test: `study/tests/study/test_video_vision.py`

- [ ] **Step 1: Write failing tests for bounded sampling and OCR JSON ingestion**

Create `study/tests/study/test_video_vision.py`:

```python
import json

from study.video.queue import build_video_job
from study.vision.ocr import load_ocr_json
from study.vision.sampler import build_ffmpeg_sample_command, write_sample_manifest


def test_build_ffmpeg_sample_command_is_bounded(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    frames_dir = tmp_path / "frames"
    job = build_video_job(source, time_range="00:01:00-00:01:10", topic="Water Attack")

    command = build_ffmpeg_sample_command(job, frames_dir=frames_dir, fps=0.5, max_frames=6)

    assert command[:4] == ["ffmpeg", "-y", "-ss", "00:01:00.000"]
    assert "-t" in command
    assert "00:00:10.000" in command
    assert str(frames_dir / "frame_%04d.png") in command


def test_write_sample_manifest_records_no_continuous_frame_claim(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    frames = [tmp_path / "frames" / "frame_0001.png", tmp_path / "frames" / "frame_0002.png"]
    for frame in frames:
        frame.parent.mkdir(parents=True, exist_ok=True)
        frame.write_bytes(b"png")
    job = build_video_job(source, time_range="00:00:00-00:00:10", topic="Water Attack")
    manifest = tmp_path / "sample_manifest.json"

    write_sample_manifest(job, frames, manifest, fps=0.5, max_frames=6)

    payload = json.loads(manifest.read_text(encoding="utf-8"))
    assert payload["sampling_mode"] == "bounded_keyframes"
    assert payload["frames_sampled"] == 2
    assert payload["continuous_frames"] is False


def test_load_ocr_json_normalizes_nodes_and_params(tmp_path):
    ocr_json = tmp_path / "ocr.json"
    ocr_json.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "t": "00:00:02.000",
                        "frame_ref": "frame://frame_0001.png",
                        "text": "Curl Noise Strength 200 Emitter Update",
                        "confidence": 0.88,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    entries = load_ocr_json(ocr_json)

    assert entries[0].text == "Curl Noise Strength 200 Emitter Update"
    assert "Curl Noise" in entries[0].nodes
    assert entries[0].params == {"Strength": "200"}


def test_sample_frames_with_ffmpeg_uses_runner_and_discovers_frames(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    frames_dir = tmp_path / "frames"
    job = build_video_job(source, time_range="00:00:00-00:00:10", topic="Water Attack")

    def fake_runner(command, check, capture_output, text):
        frames_dir.mkdir(parents=True, exist_ok=True)
        (frames_dir / "frame_0001.png").write_bytes(b"png")
        return type("Result", (), {"stdout": "", "stderr": "", "returncode": 0})()

    from study.vision.sampler import sample_frames_with_ffmpeg

    frames = sample_frames_with_ffmpeg(job, frames_dir=frames_dir, runner=fake_runner)

    assert frames == [frames_dir / "frame_0001.png"]


def test_ocr_frame_with_tesseract_uses_local_runner(tmp_path):
    frame = tmp_path / "frame_0001.png"
    frame.write_bytes(b"png")

    def fake_runner(command, check, capture_output, text, encoding):
        return type("Result", (), {"stdout": "Curl Noise Strength 200", "stderr": "", "returncode": 0})()

    from study.vision.ocr import ocr_frame_with_tesseract

    entry = ocr_frame_with_tesseract(frame, t="00:00:02.000", runner=fake_runner)

    assert entry.text == "Curl Noise Strength 200"
    assert entry.params == {"Strength": "200"}
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
python -m pytest study/tests/study/test_video_vision.py -q
```

Expected: fail because `study.vision.sampler` and `study.vision.ocr` are missing.

- [ ] **Step 3: Add bounded frame sampling helpers**

Create `study/vision/sampler.py`:

```python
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
```

- [ ] **Step 4: Add OCR JSON normalization**

Create `study/vision/ocr.py`:

```python
"""OCR evidence ingestion for Phase V1 video cards."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from study.video.models import ScreenOcrEntry


KNOWN_NODE_PHRASES = [
    "Curl Noise",
    "Emitter Update",
    "Particle Spawn",
    "Niagara System",
    "Material Instance",
    "PCG Graph",
]


def load_ocr_json(path: str | Path) -> list[ScreenOcrEntry]:
    payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    raw_entries = payload.get("entries", []) if isinstance(payload, dict) else []
    entries: list[ScreenOcrEntry] = []
    for raw in raw_entries:
        if not isinstance(raw, dict):
            continue
        text = str(raw.get("text", "")).strip()
        if not text:
            continue
        nodes = _extract_nodes(text)
        params = _extract_params(text)
        entries.append(
            ScreenOcrEntry(
                t=str(raw.get("t", "")),
                frame_ref=str(raw.get("frame_ref", "")),
                text=text,
                nodes=nodes,
                params=params,
                confidence=float(raw.get("confidence", 0.0)),
            )
        )
    return entries


def ocr_frames_with_tesseract(frames: list[str | Path], *, start_t: str = "00:00:00.000") -> list[ScreenOcrEntry]:
    entries: list[ScreenOcrEntry] = []
    for index, frame in enumerate(frames):
        entries.append(ocr_frame_with_tesseract(frame, t=start_t if index == 0 else start_t))
    return entries


def ocr_frame_with_tesseract(
    frame_path: str | Path,
    *,
    t: str,
    runner=subprocess.run,
) -> ScreenOcrEntry:
    frame = Path(frame_path)
    result = runner(
        ["tesseract", str(frame), "stdout", "-l", "eng"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    text = str(result.stdout).strip()
    return ScreenOcrEntry(
        t=t,
        frame_ref=f"frame://{frame.name}",
        text=text,
        nodes=_extract_nodes(text),
        params=_extract_params(text),
        confidence=0.0,
    )


def _extract_nodes(text: str) -> list[str]:
    lowered = text.lower()
    return [phrase for phrase in KNOWN_NODE_PHRASES if phrase.lower() in lowered]


def _extract_params(text: str) -> dict[str, str]:
    params: dict[str, str] = {}
    for match in re.finditer(r"\b(Strength|Rate|Scale|Speed|Size)\s*[:=]?\s*(-?\d+(?:\.\d+)?)\b", text, re.IGNORECASE):
        params[match.group(1).title()] = match.group(2)
    return params
```

- [ ] **Step 5: Run and commit**

Run:

```bash
python -m pytest study/tests/study/test_video_vision.py -q
```

Expected: all tests pass.

Commit:

```bash
git add study/vision/sampler.py study/vision/ocr.py study/tests/study/test_video_vision.py
git commit -m "feat: 添加视频关键帧采样与 OCR 证据"
```

---

### Task 4: Timeline Alignment

**Files:**
- Create: `study/align/timeline.py`
- Test: `study/tests/study/test_video_timeline.py`

- [ ] **Step 1: Write failing tests for narration/OCR alignment**

Create `study/tests/study/test_video_timeline.py`:

```python
from study.align.timeline import align_video_timeline
from study.video.models import NarrationChunk, ScreenOcrEntry


def test_align_video_timeline_merges_overlapping_narration_and_ocr():
    narration = [
        NarrationChunk(
            t="00:00:01.000",
            end="00:00:05.000",
            text="Use curl noise to shape the Niagara water impact.",
        )
    ]
    ocr = [
        ScreenOcrEntry(
            t="00:00:02.000",
            frame_ref="frame://frame_0001.png",
            text="Curl Noise Strength 200",
            nodes=["Curl Noise"],
            params={"Strength": "200"},
            confidence=0.9,
        )
    ]

    steps = align_video_timeline(narration, ocr, vlm_notes=[])

    assert len(steps) == 1
    assert steps[0].confidence == "mid"
    assert steps[0].screen_ocr["nodes"] == ["Curl Noise"]
    assert steps[0].screen_ocr["params"] == {"Strength": "200"}
    assert "frame://frame_0001.png" in steps[0].evidence_refs


def test_align_video_timeline_marks_narration_only_as_low_confidence():
    narration = [NarrationChunk(t="00:00:01.000", end="00:00:05.000", text="Explain impact timing.")]

    steps = align_video_timeline(narration, [], vlm_notes=[])

    assert steps[0].confidence == "low"
    assert steps[0].screen_ocr == {}
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
python -m pytest study/tests/study/test_video_timeline.py -q
```

Expected: fail because `study.align.timeline` is missing.

- [ ] **Step 3: Add alignment implementation**

Create `study/align/timeline.py`:

```python
"""Timeline alignment for narration, OCR, and optional VLM notes."""

from __future__ import annotations

from study.video.models import NarrationChunk, ScreenOcrEntry, TimelineStep, parse_timecode_seconds


def align_video_timeline(
    narration: list[NarrationChunk],
    ocr_entries: list[ScreenOcrEntry],
    *,
    vlm_notes: list[dict[str, str]],
) -> list[TimelineStep]:
    steps: list[TimelineStep] = []
    for chunk in narration:
        matching_ocr = [entry for entry in ocr_entries if _overlaps(chunk, entry)]
        nodes: list[str] = []
        params: dict[str, str] = {}
        refs: list[str] = []
        texts: list[str] = []
        for entry in matching_ocr:
            nodes.extend(node for node in entry.nodes if node not in nodes)
            params.update(entry.params)
            if entry.frame_ref:
                refs.append(entry.frame_ref)
            texts.append(entry.text)
        screen_ocr = {}
        if matching_ocr:
            screen_ocr = {"nodes": nodes, "params": params, "texts": texts}
        steps.append(
            TimelineStep(
                t_start=chunk.t,
                t_end=chunk.end or chunk.t,
                narration=chunk.text,
                screen_ocr=screen_ocr,
                vlm_note=_matching_vlm_note(chunk, vlm_notes),
                confidence="mid" if matching_ocr else "low",
                evidence_refs=refs,
            )
        )
    return steps


def _overlaps(chunk: NarrationChunk, entry: ScreenOcrEntry) -> bool:
    chunk_start = _seconds(chunk.t)
    chunk_end = _seconds(chunk.end or chunk.t)
    entry_time = _seconds(entry.t)
    return chunk_start <= entry_time <= chunk_end


def _seconds(value: str) -> float:
    return parse_timecode_seconds(value)


def _matching_vlm_note(chunk: NarrationChunk, vlm_notes: list[dict[str, str]]) -> str:
    chunk_start = _seconds(chunk.t)
    chunk_end = _seconds(chunk.end or chunk.t)
    for note in vlm_notes:
        t = note.get("t", "")
        if not t:
            continue
        note_time = _seconds(t)
        if chunk_start <= note_time <= chunk_end:
            return note.get("text", "")
    return ""
```

- [ ] **Step 4: Run and commit**

Run:

```bash
python -m pytest study/tests/study/test_video_timeline.py -q
```

Expected: all tests pass.

Commit:

```bash
git add study/align/timeline.py study/tests/study/test_video_timeline.py
git commit -m "feat: 添加视频多模态时间线对齐"
```

---

### Task 5: Video TechniqueCard Builder

**Files:**
- Create: `study/cards/video.py`
- Test: `study/tests/study/test_video_cards.py`

- [ ] **Step 1: Write failing tests for confidence and retrieval fields**

Create `study/tests/study/test_video_cards.py`:

```python
from study.cards.video import build_video_card
from study.video.models import NarrationChunk, ScreenOcrEntry, TimelineStep
from study.video.queue import build_video_job


def test_build_video_card_uses_mid_confidence_when_narration_and_ocr_exist(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    job = build_video_job(
        source,
        time_range="00:00:00-00:00:10",
        topic="Water Attack",
        linked_project_card_id="project/58_Water_Attack/d8b00992a090",
    )
    narration = [NarrationChunk(t="00:00:01.000", end="00:00:05.000", text="Niagara water attack impact.")]
    ocr = [
        ScreenOcrEntry(
            t="00:00:02.000",
            frame_ref="frame://frame_0001.png",
            text="Curl Noise Strength 200",
            nodes=["Curl Noise"],
            params={"Strength": "200"},
            confidence=0.9,
        )
    ]
    timeline = [
        TimelineStep(
            t_start="00:00:01.000",
            t_end="00:00:05.000",
            narration=narration[0].text,
            screen_ocr={"nodes": ["Curl Noise"], "params": {"Strength": "200"}},
            confidence="mid",
            evidence_refs=["frame://frame_0001.png"],
        )
    ]

    card = build_video_card(job, narration=narration, screen_ocr=ocr, timeline=timeline)

    assert card.card_id.startswith("video/Water_Attack/")
    assert card.executable_confidence == "mid"
    assert "fx.water_attack" in card.technique_tags
    assert "ue.niagara" in card.technique_tags
    assert card.maps_to_templates == ["niagara.water_attack", "niagara.fx_system"]
    assert card.project_graph["linked_project_card_id"] == "project/58_Water_Attack/d8b00992a090"
    assert card.screen_ocr[0]["nodes"] == ["Curl Noise"]


def test_build_video_card_keeps_narration_only_low_confidence(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    job = build_video_job(source, time_range="00:00:00-00:00:10", topic="Timing")
    narration = [NarrationChunk(t="00:00:01.000", end="00:00:02.000", text="Discuss timing only.")]

    card = build_video_card(job, narration=narration, screen_ocr=[], timeline=[])

    assert card.executable_confidence == "low"
    assert card.maps_to_templates == []
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
python -m pytest study/tests/study/test_video_cards.py -q
```

Expected: fail because `study.cards.video` is missing.

- [ ] **Step 3: Add card builder**

Create `study/cards/video.py`:

```python
"""Build TechniqueCards from Phase V1 video evidence."""

from __future__ import annotations

import hashlib
import re

from study.cards.embeddings import local_embedding_ref
from study.store.models import TechniqueCard
from study.video.models import NarrationChunk, ScreenOcrEntry, TimelineStep, VideoJob


def build_video_card(
    job: VideoJob,
    *,
    narration: list[NarrationChunk],
    screen_ocr: list[ScreenOcrEntry],
    timeline: list[TimelineStep],
    vlm_notes: list[dict[str, str]] | None = None,
) -> TechniqueCard:
    card_id = _card_id(job)
    evidence_text = _evidence_text(job, narration, screen_ocr, timeline)
    tags = _technique_tags(evidence_text)
    templates = _template_candidates(tags)
    has_ocr = bool(screen_ocr)
    return TechniqueCard(
        card_id=card_id,
        title=f"{job.topic} video evidence",
        source={
            "path": job.source_path,
            "kind": job.source_kind,
            "time_range": job.time_range.to_label(),
            "job_id": job.job_id,
        },
        content_hash=job.content_fingerprint,
        tools=_tools(evidence_text),
        technique_tags=tags,
        narration=[chunk.model_dump(mode="json") for chunk in narration],
        screen_ocr=[entry.model_dump(mode="json") for entry in screen_ocr],
        vlm_notes=vlm_notes or [],
        project_graph={
            "video_job_id": job.job_id,
            "linked_project_card_id": job.linked_project_card_id,
            "timeline": [step.model_dump(mode="json") for step in timeline],
        },
        maps_to_templates=templates,
        executable_confidence="mid" if narration and has_ocr else "low",
        review_status="auto",
        embedding_ref=local_embedding_ref(card_id),
    )


def _card_id(job: VideoJob) -> str:
    digest = hashlib.sha1(f"{job.job_id}|{job.content_fingerprint}".encode("utf-8")).hexdigest()[:12]
    safe_topic = re.sub(r"[^a-zA-Z0-9_\\-]+", "_", job.topic.strip()).strip("_") or "video"
    return f"video/{safe_topic}/{digest}"


def _evidence_text(
    job: VideoJob,
    narration: list[NarrationChunk],
    screen_ocr: list[ScreenOcrEntry],
    timeline: list[TimelineStep],
) -> str:
    chunks = [job.topic]
    chunks.extend(item.text for item in narration)
    chunks.extend(item.text for item in screen_ocr)
    chunks.extend(item.narration for item in timeline)
    return " ".join(chunks).lower().replace("_", " ")


def _tools(text: str) -> list[str]:
    tools: list[str] = []
    if "houdini" in text:
        tools.append("Houdini")
    if "niagara" in text:
        tools.append("Niagara")
    if "ue5" in text or "unreal" in text:
        tools.append("UE5")
    return tools


def _technique_tags(text: str) -> list[str]:
    tags: list[str] = ["video.phase_v1"]
    if "water attack" in text or ("water" in text and "impact" in text):
        tags.append("fx.water_attack")
    if "niagara" in text:
        tags.append("ue.niagara")
    if "houdini" in text:
        tags.append("doc.houdini")
    if "curl noise" in text or "curlnoise" in text:
        tags.append("fx.noise_controls")
    return _dedupe(tags)


def _template_candidates(tags: list[str]) -> list[str]:
    candidates: list[str] = []
    if "fx.water_attack" in tags:
        candidates.append("niagara.water_attack")
    if "ue.niagara" in tags:
        candidates.append("niagara.fx_system")
    if "fx.noise_controls" in tags:
        candidates.append("houdini.noise_controls")
    return _dedupe(candidates)


def _dedupe(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
```

- [ ] **Step 4: Run and commit**

Run:

```bash
python -m pytest study/tests/study/test_video_cards.py -q
```

Expected: all tests pass.

Commit:

```bash
git add study/cards/video.py study/tests/study/test_video_cards.py
git commit -m "feat: 添加视频证据技法卡构建"
```

---

### Task 6: Phase V1 Pipeline and CLI

**Files:**
- Create: `study/video/pipeline.py`
- Modify: `study/cli.py`
- Test: `study/tests/study/test_video_pipeline_cli.py`

- [ ] **Step 1: Write failing CLI tests**

Create `study/tests/study/test_video_pipeline_cli.py`:

```python
import json

from study import cli
from study.store.retrieval import query_cards


def test_video_process_cli_builds_card_and_summary_from_authorized_fixture(tmp_path, capsys):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    transcript = tmp_path / "lesson.srt"
    transcript.write_text(
        "1\n00:00:01,000 --> 00:00:04,000\nNiagara water attack impact with curl noise.\n",
        encoding="utf-8",
    )
    ocr_json = tmp_path / "ocr.json"
    ocr_json.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "t": "00:00:02.000",
                        "frame_ref": "frame://frame_0001.png",
                        "text": "Curl Noise Strength 200",
                        "confidence": 0.91,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    store_db = tmp_path / "study.sqlite"
    summary_output = tmp_path / "phase_v1_summary.json"

    exit_code = cli.main(
        [
            "video",
            "process",
            "--source",
            str(source),
            "--time-range",
            "00:00:00-00:00:10",
            "--topic",
            "Water Attack",
            "--transcript",
            str(transcript),
            "--ocr-json",
            str(ocr_json),
            "--store-db",
            str(store_db),
            "--summary-output",
            str(summary_output),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    hits = query_cards(store_db, "Niagara water attack curl noise", limit=1)
    summary = json.loads(summary_output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert payload["status"] == "done"
    assert payload["card_id"] == hits[0].card.card_id
    assert hits[0].card.executable_confidence == "mid"
    assert summary["vsg_statuses"]["VSG5"] == "pass"
    assert summary["cost"]["video_minutes"] == 0.167


def test_video_plan_cli_writes_pending_job_without_processing(tmp_path, capsys):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    output = tmp_path / "job.json"

    exit_code = cli.main(
        [
            "video",
            "plan",
            "--source",
            str(source),
            "--time-range",
            "00:00:00-00:00:10",
            "--topic",
            "Water Attack",
            "--output",
            str(output),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    job = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert payload["status"] == "pending"
    assert job["status"] == "pending"
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
python -m pytest study/tests/study/test_video_pipeline_cli.py -q
```

Expected: fail because the `video` CLI command is missing.

- [ ] **Step 3: Add pipeline orchestration**

Create `study/video/pipeline.py`:

```python
"""Phase V1 single authorized video segment pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from study.align.timeline import align_video_timeline
from study.cards.embeddings import local_card_embedding
from study.cards.video import build_video_card
from study.store.sqlite_store import StudyStore
from study.video.models import NarrationChunk
from study.video.queue import build_video_job
from study.video.transcription import collect_narration
from study.vision.ocr import load_ocr_json
from study.vision.ocr import ocr_frames_with_tesseract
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
    frames = []
    if enable_ffmpeg_sampling:
        if frames_dir is None:
            raise ValueError("--frames-dir is required when --enable-ffmpeg-sampling is used")
        frames = sample_frames_with_ffmpeg(job, frames_dir=frames_dir, fps=fps, max_frames=max_frames)
    if ocr_json_path:
        ocr_entries = load_ocr_json(ocr_json_path)
    elif enable_local_ocr:
        ocr_entries = ocr_frames_with_tesseract(frames)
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
```

- [ ] **Step 4: Add CLI subcommands**

Modify `study/cli.py`:

Add imports:

```python
from study.video.pipeline import run_phase_v1_video_job
from study.video.queue import build_video_job, write_video_job
```

Add parser block before `args = parser.parse_args(argv)`:

```python
    video_parser = subparsers.add_parser("video", help="Phase V1 bounded video knowledge commands.")
    video_subparsers = video_parser.add_subparsers(dest="video_command", required=True)
    video_plan_parser = video_subparsers.add_parser("plan", help="Write a pending authorized video job JSON.")
    video_plan_parser.add_argument("--source", required=True, help="Video/audio/subtitle file path.")
    video_plan_parser.add_argument("--time-range", required=True, help="Bounded START-END range.")
    video_plan_parser.add_argument("--topic", required=True, help="Technique topic label.")
    video_plan_parser.add_argument("--linked-project-card-id", default="", help="Optional existing project card id.")
    video_plan_parser.add_argument("--max-video-minutes", type=int, default=15, help="Maximum allowed segment length.")
    video_plan_parser.add_argument("--output", required=True, help="Output job JSON path.")
    video_plan_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    video_process_parser = video_subparsers.add_parser("process", help="Run one authorized Phase V1 video segment.")
    video_process_parser.add_argument("--source", required=True, help="Video/audio/subtitle file path.")
    video_process_parser.add_argument("--time-range", required=True, help="Bounded START-END range.")
    video_process_parser.add_argument("--topic", required=True, help="Technique topic label.")
    video_process_parser.add_argument("--transcript", default="", help="Explicit subtitle/transcript file to reuse.")
    video_process_parser.add_argument("--ocr-json", default="", help="Explicit OCR evidence JSON.")
    video_process_parser.add_argument("--frames-dir", default="", help="Frame output directory when local sampling is enabled.")
    video_process_parser.add_argument("--enable-ffmpeg-sampling", action="store_true", help="Run local ffmpeg keyframe sampling for the bounded segment.")
    video_process_parser.add_argument("--enable-local-ocr", action="store_true", help="Run local tesseract OCR on sampled frames.")
    video_process_parser.add_argument("--fps", type=float, default=0.5, help="Frame sampling fps for bounded keyframes.")
    video_process_parser.add_argument("--max-frames", type=int, default=24, help="Maximum sampled frames.")
    video_process_parser.add_argument("--linked-project-card-id", default="", help="Optional existing project card id.")
    video_process_parser.add_argument("--max-video-minutes", type=int, default=15, help="Maximum allowed segment length.")
    video_process_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    video_process_parser.add_argument("--summary-output", required=True, help="Phase V1 summary JSON output.")
    video_process_parser.add_argument("--blockers-dir", default="", help="Blockers directory. Defaults to study/outputs/blockers.")
    video_process_parser.add_argument("--json", action="store_true", help="Print JSON payload.")
```

Add command handlers before the final `return 1`:

```python
    if args.command == "video" and args.video_command == "plan":
        job = build_video_job(
            args.source,
            time_range=args.time_range,
            topic=args.topic,
            max_video_minutes=int(args.max_video_minutes),
            linked_project_card_id=args.linked_project_card_id,
        )
        write_video_job(job, args.output)
        payload = job.model_dump(mode="json")
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(job.job_id)
        return 0
    if args.command == "video" and args.video_command == "process":
        project_root = find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        summary = run_phase_v1_video_job(
            source=args.source,
            time_range=args.time_range,
            topic=args.topic,
            transcript_path=Path(args.transcript) if args.transcript else None,
            ocr_json_path=Path(args.ocr_json) if args.ocr_json else None,
            frames_dir=Path(args.frames_dir) if args.frames_dir else None,
            enable_ffmpeg_sampling=bool(args.enable_ffmpeg_sampling),
            enable_local_ocr=bool(args.enable_local_ocr),
            fps=float(args.fps),
            max_frames=int(args.max_frames),
            store_db=_store_db_path(args.store_db),
            summary_output=args.summary_output,
            blockers_dir=Path(args.blockers_dir) if args.blockers_dir else settings.outputs_dir / "blockers",
            max_video_minutes=int(args.max_video_minutes),
            linked_project_card_id=args.linked_project_card_id,
        )
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(summary["card_id"])
        return 0
```

- [ ] **Step 5: Run and commit**

Run:

```bash
python -m pytest study/tests/study/test_video_pipeline_cli.py -q
python -m pytest study/tests/study/test_video_queue.py study/tests/study/test_video_transcription.py study/tests/study/test_video_vision.py study/tests/study/test_video_timeline.py study/tests/study/test_video_cards.py -q
```

Expected: all tests pass.

Commit:

```bash
git add study/video/pipeline.py study/cli.py study/tests/study/test_video_pipeline_cli.py
git commit -m "feat: 添加视频 Phase V1 CLI 闭环"
```

---

### Task 7: VSG Acceptance Pack

**Files:**
- Create: `study/quality/video_acceptance.py`
- Modify: `study/cli.py`
- Test: `study/tests/study/test_video_acceptance.py`

- [ ] **Step 1: Write failing tests for VSG evidence rendering**

Create `study/tests/study/test_video_acceptance.py`:

```python
import json

from study import cli


def test_video_acceptance_pack_renders_vsg_statuses(tmp_path, capsys):
    summary = tmp_path / "phase_v1_summary.json"
    summary.write_text(
        json.dumps(
            {
                "status": "done",
                "card_id": "video/Water_Attack/abc123",
                "narration_chunks": 1,
                "ocr_entries": 1,
                "timeline_steps": 1,
                "vsg_statuses": {
                    "VSG1": "pass",
                    "VSG2": "pass",
                    "VSG3": "pass",
                    "VSG4": "pass",
                    "VSG5": "pass",
                    "VSG6": "pending_feedback",
                    "VSG7": "pending_audit",
                },
                "cost": {"video_minutes": 0.167, "ocr_entries": 1, "vlm_calls": 0},
                "blockers": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    output = tmp_path / "VIDEO-V1-acceptance-pack.md"

    exit_code = cli.main(
        [
            "video",
            "acceptance-pack",
            "--summary",
            str(summary),
            "--output",
            str(output),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    markdown = output.read_text(encoding="utf-8")

    assert exit_code == 0
    assert payload["output"] == str(output)
    assert payload["vsg_statuses"]["VSG5"] == "pass"
    assert "| `VSG5` | `pass` |" in markdown
    assert "video/Water_Attack/abc123" in markdown
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
python -m pytest study/tests/study/test_video_acceptance.py -q
```

Expected: fail because `video acceptance-pack` is missing.

- [ ] **Step 3: Add video acceptance renderer**

Create `study/quality/video_acceptance.py`:

```python
"""VSG1-VSG7 evidence pack for Phase V1 video loop."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VideoAcceptancePack:
    output: str
    vsg_statuses: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {"output": self.output, "vsg_statuses": self.vsg_statuses}


def build_video_acceptance_pack(summary_path: str | Path, output_path: str | Path) -> VideoAcceptancePack:
    summary = json.loads(Path(summary_path).read_text(encoding="utf-8-sig"))
    statuses = {str(key): str(value) for key, value in summary.get("vsg_statuses", {}).items()}
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(_render_markdown(summary, statuses), encoding="utf-8")
    return VideoAcceptancePack(output=str(output), vsg_statuses=statuses)


def _render_markdown(summary: dict[str, object], statuses: dict[str, str]) -> str:
    cost = summary.get("cost", {}) if isinstance(summary.get("cost"), dict) else {}
    lines = [
        "# Video Phase V1 Acceptance Pack",
        "",
        f"- status: `{summary.get('status', 'missing')}`",
        f"- card_id: `{summary.get('card_id', 'missing')}`",
        f"- narration_chunks: `{summary.get('narration_chunks', 0)}`",
        f"- ocr_entries: `{summary.get('ocr_entries', 0)}`",
        f"- timeline_steps: `{summary.get('timeline_steps', 0)}`",
        f"- video_minutes: `{cost.get('video_minutes', 0)}`",
        f"- vlm_calls: `{cost.get('vlm_calls', 0)}`",
        "",
        "| Gate | Status | Evidence |",
        "| --- | --- | --- |",
    ]
    evidence = {
        "VSG1": "bounded job summary exists",
        "VSG2": "narration_chunks > 0",
        "VSG3": "ocr_entries > 0",
        "VSG4": "timeline_steps > 0",
        "VSG5": "card_id written to Study store",
        "VSG6": "feedback command must be run after card use",
        "VSG7": "audit command must be run with local policy",
    }
    for gate in ["VSG1", "VSG2", "VSG3", "VSG4", "VSG5", "VSG6", "VSG7"]:
        lines.append(f"| `{gate}` | `{statuses.get(gate, 'missing')}` | {evidence[gate]} |")
    return "\n".join(lines) + "\n"
```

- [ ] **Step 4: Add CLI acceptance-pack subcommand**

Modify the existing `video` parser block in `study/cli.py`:

```python
    video_acceptance_parser = video_subparsers.add_parser("acceptance-pack", help="Render VSG1-VSG7 Phase V1 evidence pack.")
    video_acceptance_parser.add_argument("--summary", required=True, help="Phase V1 summary JSON.")
    video_acceptance_parser.add_argument("--output", required=True, help="Markdown output path.")
    video_acceptance_parser.add_argument("--json", action="store_true", help="Print JSON payload.")
```

Add import:

```python
from study.quality.video_acceptance import build_video_acceptance_pack
```

Add handler before final `return 1`:

```python
    if args.command == "video" and args.video_command == "acceptance-pack":
        pack = build_video_acceptance_pack(args.summary, args.output)
        payload = pack.to_dict()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(pack.output)
        return 0
```

- [ ] **Step 5: Run and commit**

Run:

```bash
python -m pytest study/tests/study/test_video_acceptance.py -q
```

Expected: all tests pass.

Commit:

```bash
git add study/quality/video_acceptance.py study/cli.py study/tests/study/test_video_acceptance.py
git commit -m "feat: 添加视频 Phase V1 验收包"
```

---

### Task 8: Feedback and Final Verification Commands

**Files:**
- Modify: no new implementation required if Tasks 1-7 passed.
- Test: reuse existing `study/tests/study/test_feedback_learning.py` plus Phase V1 CLI tests.

- [ ] **Step 1: Run focused Phase V1 test suite**

Run:

```bash
python -m pytest study/tests/study/test_video_queue.py study/tests/study/test_video_transcription.py study/tests/study/test_video_vision.py study/tests/study/test_video_timeline.py study/tests/study/test_video_cards.py study/tests/study/test_video_pipeline_cli.py study/tests/study/test_video_acceptance.py study/tests/study/test_feedback_learning.py -q
```

Expected: all tests pass.

- [ ] **Step 2: Run full Study and amara_local integration tests**

Run:

```bash
python -m pytest study/tests/study study/tests/amara_local -q
```

Expected: all tests pass. If unrelated `src/amara_local` worktree changes break this, record the failure with exact failing test names and rerun the focused `study/tests/study/test_video_*.py` suite to isolate Phase V1.

- [ ] **Step 3: Run a local fixture CLI loop**

Create a temporary fixture under `study/work/video_fixture/`:

```powershell
New-Item -ItemType Directory -Force study\work\video_fixture | Out-Null
Set-Content -Encoding UTF8 study\work\video_fixture\lesson.srt "1`n00:00:01,000 --> 00:00:04,000`nNiagara water attack impact with curl noise.`n"
Set-Content -Encoding UTF8 study\work\video_fixture\ocr.json '{"entries":[{"t":"00:00:02.000","frame_ref":"frame://frame_0001.png","text":"Curl Noise Strength 200","confidence":0.91}]}'
[System.IO.File]::WriteAllBytes("study\work\video_fixture\lesson.mp4",[byte[]](1,2,3,4))
```

Run:

```bash
study video process --source study/work/video_fixture/lesson.mp4 --time-range 00:00:00-00:00:10 --topic "Water Attack" --transcript study/work/video_fixture/lesson.srt --ocr-json study/work/video_fixture/ocr.json --store-db study/store/video_phase_v1_fixture.sqlite --summary-output study/outputs/video/phase_v1_summary.json --json
study kb query --store-db study/store/video_phase_v1_fixture.sqlite --query "Niagara water attack curl noise" --limit 1 --include-payload --json
study feedback record --store-db study/store/video_phase_v1_fixture.sqlite --card-id "<CARD_ID_FROM_PROCESS_OUTPUT>" --template-id niagara.water_attack --used --review-passed --json
study video acceptance-pack --summary study/outputs/video/phase_v1_summary.json --output study/outputs/video/VIDEO-V1-acceptance-pack.md --json
```

Expected:

- `video process` returns `status=done`.
- `kb query` returns the new `video/...` card with `executable_confidence=mid`, non-empty `narration`, non-empty `screen_ocr`, and `project_graph.timeline`.
- `feedback record` returns `uses=1` and `review_passes=1`.
- `video acceptance-pack` lists `VSG1` through `VSG5` as `pass`, `VSG6` as `pending_feedback` until the summary is refreshed with feedback, and `VSG7` as `pending_audit`.

- [ ] **Step 4: Run audit without making video evidence mandatory**

Run:

```bash
study audit --project-root . --output study/outputs/STUDY-audit.json --markdown-output study/outputs/STUDY-audit.md --json
```

Expected: no new failures caused by Phase V1. The audit may keep existing lightweight evidence warnings if the local environment lacks prior output files; do not claim full SG9 pass unless the audit output status is `pass`.

- [ ] **Step 5: Commit final verification note if needed**

If Task 8 creates or updates only ignored runtime outputs, no commit is required. If a committed documentation note is desired, add a short Codex evidence note:

```bash
git add study/codex-review/PHASE-V1-VIDEO-IMPLEMENTATION-PLAN.md
git commit -m "docs: 更新视频 Phase V1 实施计划验证命令"
```

---

## Real-Source Execution Gate

Do not run real source video commands until the user provides an explicit source file or time range. The first real run should use a 5-15 minute segment and write all outputs under `study/outputs/video/` and `study/work/video/`.

Recommended first real command shape after user authorization:

```bash
study video process --source "E:\panbaidu\月神三彩世界\<具体视频文件>.mp4" --time-range 00:00:00-00:10:00 --topic "Moon Attack Motion" --transcript "<可选字幕文件.srt>" --ocr-json "<可选本地OCR证据.json>" --store-db study/store/study.sqlite --summary-output study/outputs/video/moon_attack_phase_v1_summary.json --max-video-minutes 15 --json
```

If no transcript or OCR JSON is available, the command must either write blockers or stop at a pending evidence state. It must not invent narration, OCR, or VLM evidence.

---

## Completion Criteria

Phase V1 implementation is complete only when current evidence proves all items below:

- `study video plan` writes a pending job JSON for a single file and bounded time range.
- `study video process` processes a fixture segment without touching real source directories.
- The resulting `TechniqueCard` has `narration`, `screen_ocr`, `project_graph.timeline`, `maps_to_templates`, and `executable_confidence=mid` when narration plus OCR are present.
- `study kb query` retrieves the video card by topic, OCR node text, and template terms.
- `study feedback record` can mark the video card curated after a passing review.
- `study video acceptance-pack` renders VSG1-VSG7 status from the summary JSON.
- The focused video test suite and full Study test suite pass, or unrelated failures are isolated and documented.
- No source files under `E:\` or `G:\` are modified, and no runtime outputs are committed.
