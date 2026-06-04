"""Reuse existing subtitle files without running transcription."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SubtitleCue:
    start: str
    end: str
    text: str

    def to_narration(self) -> dict[str, str]:
        return {"t": self.start, "end": self.end, "text": self.text}


def parse_subtitle_file(path: str | Path) -> list[SubtitleCue]:
    subtitle_path = Path(path)
    text = subtitle_path.read_text(encoding="utf-8-sig", errors="replace")
    return parse_subtitle_text(text, suffix=subtitle_path.suffix.lower())


def parse_subtitle_text(text: str, *, suffix: str = ".srt") -> list[SubtitleCue]:
    if suffix in {".srt", ".vtt"}:
        return _parse_srt_or_vtt(text)
    if suffix in {".ass", ".ssa"}:
        return _parse_ass(text)
    return []


def _parse_srt_or_vtt(text: str) -> list[SubtitleCue]:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", normalized.strip())
    cues: list[SubtitleCue] = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines or lines[0].upper().startswith("WEBVTT"):
            continue
        timing_index = next((index for index, line in enumerate(lines) if "-->" in line), -1)
        if timing_index < 0:
            continue
        start, end = _parse_timing_line(lines[timing_index])
        cue_text = _clean_text(" ".join(lines[timing_index + 1 :]))
        if start and end and cue_text:
            cues.append(SubtitleCue(start=start, end=end, text=cue_text))
    return cues


def _parse_ass(text: str) -> list[SubtitleCue]:
    cues: list[SubtitleCue] = []
    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").splitlines():
        line = raw_line.strip()
        if not line.startswith("Dialogue:"):
            continue
        fields = line.removeprefix("Dialogue:").strip().split(",", 9)
        if len(fields) < 10:
            continue
        start = _normalize_time(fields[1])
        end = _normalize_time(fields[2])
        cue_text = _clean_text(fields[9].replace(r"\N", " "))
        if start and end and cue_text:
            cues.append(SubtitleCue(start=start, end=end, text=cue_text))
    return cues


def _parse_timing_line(line: str) -> tuple[str, str]:
    left, right = line.split("-->", 1)
    start = _normalize_time(left.strip())
    end = _normalize_time(right.strip().split()[0])
    return start, end


def _normalize_time(value: str) -> str:
    cleaned = value.strip().replace(",", ".")
    parts = cleaned.split(":")
    if len(parts) == 2:
        parts = ["00", *parts]
    if len(parts) != 3:
        return ""
    hours, minutes, seconds = parts
    if "." in seconds:
        whole_seconds, milliseconds = seconds.split(".", 1)
    else:
        whole_seconds, milliseconds = seconds, "000"
    milliseconds = (milliseconds + "000")[:3]
    return f"{int(hours):02d}:{int(minutes):02d}:{int(whole_seconds):02d}.{milliseconds}"


def _clean_text(text: str) -> str:
    without_tags = re.sub(r"<[^>]+>", "", text)
    without_ass_overrides = re.sub(r"\{[^}]*\}", "", without_tags)
    return re.sub(r"\s+", " ", without_ass_overrides).strip()
