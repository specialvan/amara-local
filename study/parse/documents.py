"""Lightweight text extraction for local document-like files."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from study.ingest.inventory import classify_path
from study.transcribe.subtitles import parse_subtitle_file


@dataclass(frozen=True)
class DocumentExtraction:
    path: Path
    kind: str
    title: str
    text: str
    segments: list[dict[str, str]] = field(default_factory=list)


def extract_document_text(path: str | Path) -> DocumentExtraction:
    document_path = Path(path)
    kind = classify_path(document_path)
    if kind not in {"doc", "subtitle"}:
        raise ValueError(f"unsupported lightweight document type: {document_path.suffix}")
    text = document_path.read_text(encoding="utf-8-sig", errors="replace")
    segments = [cue.to_narration() for cue in parse_subtitle_file(document_path)] if kind == "subtitle" else []
    return DocumentExtraction(
        path=document_path,
        kind=kind,
        title=document_path.stem if kind == "subtitle" else _extract_title(text, document_path),
        text=text,
        segments=segments,
    )


def _extract_title(text: str, path: Path) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or path.stem
        if stripped:
            return stripped[:80]
    return path.stem
