"""Shared blocker report writer for Study ingestion paths."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from study.store.models import IngestItem


def write_ingest_blocker(
    item: IngestItem,
    blockers_dir: str | Path,
    reason: str,
    *,
    file_path: str | Path | None = None,
    inspection_metadata: dict[str, Any] | None = None,
) -> Path:
    """Write a Markdown blocker with the metadata required by quality audit."""
    blockers_path = Path(blockers_dir)
    blockers_path.mkdir(parents=True, exist_ok=True)
    file_path_obj = Path(file_path) if file_path is not None else None
    target = blockers_path / f"{_blocker_name(item, file_path_obj)}.md"
    lines = [
        f"# Blocker: {item.item_id}",
        "",
        f"- source: `{item.path}`",
        f"- kind: `{item.kind}`",
        f"- content_hash: `{item.content_hash}`",
    ]
    if file_path_obj is not None:
        lines.append(f"- file: `{file_path_obj}`")
    lines.extend(["", "## Reason", "", reason.strip() or "unspecified blocker"])
    if inspection_metadata:
        lines.extend(
            [
                "",
                "## Lightweight Inspection",
                "",
                "```json",
                json.dumps(inspection_metadata, ensure_ascii=False, indent=2),
                "```",
            ]
        )
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def _blocker_name(item: IngestItem, file_path: Path | None) -> str:
    if file_path is None:
        return item.item_id
    suffix = hashlib.sha1(str(file_path).encode("utf-8")).hexdigest()[:8]
    return f"{item.item_id}-{suffix}"
