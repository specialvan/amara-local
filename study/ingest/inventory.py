"""Lightweight source inventory and classification."""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

InventoryKind = Literal[
    "video",
    "project_zip",
    "asset",
    "subtitle",
    "pdf",
    "audio",
    "doc",
    "project_file",
    "unknown",
]

PROJECT_ARCHIVE_EXTS = {".zip", ".7z", ".rar"}
PROJECT_FILE_EXTS = {
    ".hip",
    ".hiplc",
    ".hipnc",
    ".uproject",
    ".usd",
    ".usda",
    ".usdc",
    ".hda",
    ".liquigen",
}
ASSET_EXTS = {".tif", ".tiff", ".png", ".jpg", ".jpeg", ".obj", ".fbx", ".json", ".exr", ".hdr"}
SUBTITLE_EXTS = {".srt", ".vtt", ".ass", ".ssa"}
DOC_EXTS = {".txt", ".md", ".markdown", ".html", ".htm", ".csv", ".tsv"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", ".m4v"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}


@dataclass(frozen=True)
class InventoryRecord:
    path: str
    size: int
    ext: str
    content_hash: str
    kind: InventoryKind


def scan_inventory(
    source_dirs: list[str | Path] | tuple[str | Path, ...],
    *,
    hash_heavy_media: bool = False,
    defer_large_bytes: int | None = None,
) -> list[InventoryRecord]:
    records: list[InventoryRecord] = []
    for source_dir in source_dirs:
        root = Path(source_dir)
        if not root.exists():
            continue
        for path in sorted(item for item in root.rglob("*") if item.is_file()):
            kind = classify_path(path)
            records.append(
                InventoryRecord(
                    path=str(path),
                    size=path.stat().st_size,
                    ext=path.suffix.lower(),
                    content_hash=_content_fingerprint(
                        path,
                        kind,
                        hash_heavy_media=hash_heavy_media,
                        defer_large_bytes=defer_large_bytes,
                    ),
                    kind=kind,
                )
            )
    return records


def classify_path(path: str | Path) -> InventoryKind:
    suffix = Path(path).suffix.lower()
    if suffix in PROJECT_ARCHIVE_EXTS:
        return "project_zip"
    if suffix in PROJECT_FILE_EXTS:
        return "project_file"
    if suffix in SUBTITLE_EXTS:
        return "subtitle"
    if suffix == ".pdf":
        return "pdf"
    if suffix in DOC_EXTS:
        return "doc"
    if suffix in ASSET_EXTS:
        return "asset"
    if suffix in VIDEO_EXTS:
        return "video"
    if suffix in AUDIO_EXTS:
        return "audio"
    return "unknown"


def summarize_inventory(records: list[InventoryRecord]) -> dict[str, object]:
    hashes = Counter(record.content_hash for record in records)
    by_kind = Counter(record.kind for record in records)
    duplicate_file_count = sum(count - 1 for count in hashes.values() if count > 1)
    return {
        "total_files": len(records),
        "duplicates": duplicate_file_count,
        "by_kind": dict(sorted(by_kind.items())),
    }


def sha256_file(path: str | Path, *, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def _content_fingerprint(
    path: Path,
    kind: InventoryKind,
    *,
    hash_heavy_media: bool,
    defer_large_bytes: int | None,
) -> str:
    stat = path.stat()
    if defer_large_bytes is not None and stat.st_size > defer_large_bytes:
        return f"deferred:large:{stat.st_size}:{int(stat.st_mtime_ns)}:{path.name}"
    if kind in {"video", "audio"} and not hash_heavy_media:
        return f"deferred:{kind}:{stat.st_size}:{int(stat.st_mtime_ns)}:{path.name}"
    return sha256_file(path)
