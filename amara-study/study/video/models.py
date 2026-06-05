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
    transcript_path: str = ""
    ocr_json_path: str = ""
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
