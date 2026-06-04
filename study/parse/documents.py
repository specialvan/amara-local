"""Lightweight text extraction for local document-like files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from study.ingest.inventory import classify_path


@dataclass(frozen=True)
class DocumentExtraction:
    path: Path
    kind: str
    title: str
    text: str


def extract_document_text(path: str | Path) -> DocumentExtraction:
    document_path = Path(path)
    kind = classify_path(document_path)
    if kind not in {"doc", "subtitle"}:
        raise ValueError(f"unsupported lightweight document type: {document_path.suffix}")
    text = document_path.read_text(encoding="utf-8-sig", errors="replace")
    return DocumentExtraction(
        path=document_path,
        kind=kind,
        title=_extract_title(text, document_path),
        text=text,
    )


def _extract_title(text: str, path: Path) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or path.stem
        if stripped:
            return stripped[:80]
    return path.stem
