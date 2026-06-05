"""Incremental lightweight ingestion for Study."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from study.assets.catalog_feed import catalog_asset_file, upsert_asset_catalog
from study.cards.embeddings import local_card_embedding
from study.cards.lightweight import build_document_card, build_project_card
from study.ingest.inventory import scan_inventory, sha256_file, summarize_inventory
from study.ingest.lightweight_pipeline import ArchiveLearningSummary, learn_project_archives
from study.ingest.queue import build_ingest_queue
from study.parse.documents import extract_document_text
from study.parse.project_files import inspect_project_file
from study.store.models import IngestItem, TechniqueCard
from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class IncrementalIngestSummary:
    scanned_files: int
    queue_count: int
    new_items: int
    skipped_existing: int
    cards_written: int
    assets_cataloged: int
    archives_done: int
    archives_blocked: int
    blocker_paths: list[str] = field(default_factory=list)
    state_path: str = ""
    queue_output: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def run_incremental_ingest(
    source_dirs: list[str | Path] | tuple[str | Path, ...],
    *,
    state_path: str | Path,
    work_dir: str | Path,
    store_db: str | Path,
    reports_dir: str | Path,
    blockers_dir: str | Path,
    asset_catalog_path: str | Path,
    queue_output: str | Path | None = None,
    max_bytes: int | None = None,
) -> IncrementalIngestSummary:
    state_file = Path(state_path)
    state = _load_state(state_file)
    seen_hashes = {str(item["content_hash"]) for item in state["items"]}

    records = scan_inventory(source_dirs, defer_large_bytes=max_bytes)
    full_queue = build_ingest_queue(records, max_bytes=max_bytes)
    new_queue = [item for item in full_queue if item.content_hash not in seen_hashes]
    skipped_existing = len(full_queue) - len(new_queue)

    if queue_output is not None:
        _write_json(Path(queue_output), [item.model_dump(mode="json") for item in new_queue])

    new_archive_items = [item for item in new_queue if item.kind == "project_zip"]
    archive_summary = (
        learn_project_archives(
            new_archive_items,
            work_dir=work_dir,
            store_db=store_db,
            reports_dir=reports_dir,
            blockers_dir=blockers_dir,
            asset_catalog_path=asset_catalog_path,
        )
        if new_archive_items
        else ArchiveLearningSummary(
            archives_total=0,
            archives_done=0,
            archives_blocked=0,
            cards_written=0,
        )
    )
    non_archive_cards, non_archive_assets, non_archive_blockers, non_archive_blocked_item_ids = _process_non_archive_items(
        [item for item in new_queue if item.kind != "project_zip"],
        store_db=store_db,
        asset_catalog_path=asset_catalog_path,
        blockers_dir=blockers_dir,
    )

    processed = _processed_state_items(new_queue, blocked_item_ids=non_archive_blocked_item_ids)
    if processed:
        state["items"].extend(processed)
        _write_json(state_file, state)

    return IncrementalIngestSummary(
        scanned_files=int(summarize_inventory(records)["total_files"]),
        queue_count=len(full_queue),
        new_items=len(new_queue),
        skipped_existing=skipped_existing,
        cards_written=archive_summary.cards_written + len(non_archive_cards),
        assets_cataloged=archive_summary.assets_cataloged + len(non_archive_assets),
        archives_done=archive_summary.archives_done,
        archives_blocked=archive_summary.archives_blocked,
        blocker_paths=archive_summary.blocker_paths + [str(path) for path in non_archive_blockers],
        state_path=str(state_file),
        queue_output=str(queue_output) if queue_output is not None else "",
    )


def _process_non_archive_items(
    items: list[IngestItem],
    *,
    store_db: str | Path,
    asset_catalog_path: str | Path,
    blockers_dir: str | Path,
) -> tuple[list[TechniqueCard], list[object], list[Path], set[str]]:
    cards: list[TechniqueCard] = []
    assets: list[object] = []
    blockers: list[Path] = []
    blocked_item_ids: set[str] = set()
    store = StudyStore(store_db)
    store.initialize()
    blockers_path = Path(blockers_dir)
    blockers_path.mkdir(parents=True, exist_ok=True)

    for item in items:
        path = Path(item.path)
        if item.kind in {"doc", "subtitle", "pdf"}:
            try:
                extraction = extract_document_text(path)
            except ValueError as exc:
                blockers.append(_write_blocker(item, blockers_path, str(exc)))
                blocked_item_ids.add(item.item_id)
                continue
            card = build_document_card(extraction, content_hash=item.content_hash)
            store.upsert_card(card, embedding=local_card_embedding(card))
            cards.append(card)
        elif item.kind == "project_file":
            inspection = inspect_project_file(path)
            if inspection.status != "done":
                blockers.append(_write_blocker(item, blockers_path, inspection.blocker))
                blocked_item_ids.add(item.item_id)
                continue
            card = build_project_card(inspection, content_hash=item.content_hash)
            store.upsert_card(card, embedding=local_card_embedding(card))
            cards.append(card)
        elif item.kind == "asset":
            asset = catalog_asset_file(path, source_archive="", content_hash=item.content_hash)
            upsert_asset_catalog([asset], asset_catalog_path)
            assets.append(asset)
        else:
            blockers.append(_write_blocker(item, blockers_path, f"unsupported lightweight item kind: {item.kind}"))
            blocked_item_ids.add(item.item_id)
    return cards, assets, blockers, blocked_item_ids


def _load_state(path: Path) -> dict[str, object]:
    if not path.exists():
        return {"schema_version": 1, "items": []}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ValueError("incremental state must be an object with an items list")
    return payload


def _processed_state_items(queue: list[IngestItem], *, blocked_item_ids: set[str]) -> list[dict[str, object]]:
    return [
        {
            "item_id": item.item_id,
            "path": item.path,
            "kind": item.kind,
            "content_hash": item.content_hash,
            "status": "blocked" if item.item_id in blocked_item_ids else "processed",
        }
        for item in queue
    ]


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_blocker(item: IngestItem, blockers_dir: Path, reason: str) -> Path:
    target = blockers_dir / f"{item.item_id}.md"
    target.write_text(
        "\n".join(
            [
                f"# Blocker: {item.item_id}",
                "",
                f"- source: `{item.path}`",
                f"- kind: `{item.kind}`",
                f"- content_hash: `{item.content_hash}`",
                "",
                "## Reason",
                "",
                reason.strip() or "unspecified blocker",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return target
