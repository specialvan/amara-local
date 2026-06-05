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
    for frame in frames:
        entries.append(ocr_frame_with_tesseract(frame, t=start_t))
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
