"""Ingest queue construction with lightweight-first priority."""

from __future__ import annotations

import hashlib
from pathlib import Path

from study.ingest.inventory import InventoryRecord
from study.store.models import IngestItem

LIGHTWEIGHT_KINDS = {"project_zip", "project_file", "doc", "pdf", "subtitle", "asset"}
PRIORITY = {
    "project_zip": 0,
    "project_file": 1,
    "doc": 2,
    "pdf": 3,
    "subtitle": 4,
    "asset": 5,
    "video": 20,
    "audio": 21,
    "unknown": 99,
}


def build_ingest_queue(
    records: list[InventoryRecord],
    *,
    include_heavy_media: bool = False,
    max_bytes: int | None = None,
) -> list[IngestItem]:
    seen_hashes: set[str] = set()
    items: list[IngestItem] = []
    sorted_records = sorted(records, key=lambda record: (PRIORITY.get(record.kind, 99), record.path))
    for record in sorted_records:
        if record.content_hash in seen_hashes:
            continue
        seen_hashes.add(record.content_hash)
        if max_bytes is not None and record.size > max_bytes:
            continue
        if not include_heavy_media and record.kind not in LIGHTWEIGHT_KINDS:
            continue
        if record.kind == "unknown":
            continue
        items.append(
            IngestItem(
                item_id=_item_id(record),
                path=record.path,
                kind=record.kind,
                content_hash=record.content_hash,
            )
        )
    return items


def _item_id(record: InventoryRecord) -> str:
    stable = f"{record.kind}|{record.content_hash}|{Path(record.path).name}"
    return hashlib.sha1(stable.encode("utf-8")).hexdigest()[:16]
