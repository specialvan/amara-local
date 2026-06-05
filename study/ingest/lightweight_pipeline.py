"""Batch lightweight learning for project archives."""

from __future__ import annotations

import json
import hashlib
from dataclasses import asdict, dataclass, field
from pathlib import Path

from study.assets.catalog_feed import catalog_asset_file, upsert_asset_catalog
from study.assets.catalog_schema import AssetCatalogItem
from study.cards.embeddings import local_card_embedding
from study.cards.lightweight import build_document_card, build_project_card
from study.ingest.inventory import classify_path, sha256_file
from study.ingest.unpack import UnpackResult, unpack_project_archive
from study.parse.documents import extract_document_text
from study.parse.project_files import inspect_project_file
from study.store.models import IngestItem, TechniqueCard
from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class ArchiveLearningSummary:
    archives_total: int
    archives_done: int
    archives_blocked: int
    cards_written: int
    assets_cataloged: int = 0
    card_ids: list[str] = field(default_factory=list)
    blocker_paths: list[str] = field(default_factory=list)
    asset_catalog_path: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def learn_project_archives(
    queue: list[IngestItem],
    *,
    work_dir: str | Path,
    store_db: str | Path,
    reports_dir: str | Path,
    blockers_dir: str | Path,
    asset_catalog_path: str | Path | None = None,
) -> ArchiveLearningSummary:
    archive_items = [item for item in queue if item.kind == "project_zip"]
    reports_path = Path(reports_dir)
    blockers_path = Path(blockers_dir)
    reports_path.mkdir(parents=True, exist_ok=True)
    blockers_path.mkdir(parents=True, exist_ok=True)

    store = StudyStore(store_db)
    store.initialize()

    archives_done = 0
    blocker_paths: list[str] = []
    card_ids: list[str] = []
    asset_items: list[AssetCatalogItem] = []
    catalog_path = Path(asset_catalog_path) if asset_catalog_path else reports_path / "asset_catalog.json"

    for item in archive_items:
        result = unpack_project_archive(item.path, work_dir)
        cards, blockers = _learn_unpacked_files(result, item=item, store=store, blockers_dir=blockers_path)
        assets = _catalog_unpacked_assets(result, item=item)
        asset_items.extend(assets)
        if result.status == "done" and (cards or assets):
            archives_done += 1
        if result.status != "done":
            blockers.append(_write_blocker(item, blockers_path, result.blocker or "archive unpack failed"))
        if result.status == "done" and not cards and not assets and not blockers:
            blockers.append(_write_blocker(item, blockers_path, "no lightweight project or document files found in archive"))
        card_ids.extend(card.card_id for card in cards)
        blocker_paths.extend(str(path) for path in blockers)
        _write_archive_report(reports_path, item, result, cards, assets, blockers)

    if asset_items:
        upsert_asset_catalog(asset_items, catalog_path)

    summary = ArchiveLearningSummary(
        archives_total=len(archive_items),
        archives_done=archives_done,
        archives_blocked=len(archive_items) - archives_done,
        cards_written=len(card_ids),
        assets_cataloged=len(asset_items),
        card_ids=card_ids,
        blocker_paths=blocker_paths,
        asset_catalog_path=str(catalog_path) if asset_items else "",
    )
    (reports_path / "summary.json").write_text(
        json.dumps(summary.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return summary


def load_queue_json(path: str | Path) -> list[IngestItem]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("queue JSON must be a list of IngestItem objects")
    return [IngestItem.model_validate(item) for item in payload]


def _learn_unpacked_files(
    result: UnpackResult,
    *,
    item: IngestItem,
    store: StudyStore,
    blockers_dir: Path,
) -> tuple[list[TechniqueCard], list[Path]]:
    cards: list[TechniqueCard] = []
    blockers: list[Path] = []
    if result.status != "done":
        return cards, blockers

    for unpacked in result.project_files:
        path = unpacked.path
        kind = classify_path(path)
        if kind == "project_file":
            inspection = inspect_project_file(path)
            if inspection.status != "done":
                blockers.append(
                    _write_blocker(
                        item,
                        blockers_dir,
                        inspection.blocker,
                        file_path=path,
                        inspection_metadata=inspection.metadata,
                    )
                )
                continue
            card = build_project_card(inspection, content_hash=sha256_file(path))
        elif kind in {"doc", "subtitle", "pdf"}:
            try:
                extraction = extract_document_text(path)
            except ValueError as exc:
                blockers.append(_write_blocker(item, blockers_dir, str(exc), file_path=path))
                continue
            card = build_document_card(extraction, content_hash=sha256_file(path))
        else:
            blockers.append(_write_blocker(item, blockers_dir, f"unsupported lightweight file kind: {kind}", file_path=path))
            continue
        store.upsert_card(card, embedding=local_card_embedding(card))
        cards.append(card)
    return cards, blockers


def _catalog_unpacked_assets(result: UnpackResult, *, item: IngestItem) -> list[AssetCatalogItem]:
    if result.status != "done":
        return []
    assets: list[AssetCatalogItem] = []
    for path in sorted(file for file in result.extract_dir.rglob("*") if file.is_file()):
        if classify_path(path) != "asset":
            continue
        assets.append(catalog_asset_file(path, source_archive=item.path))
    return assets


def _write_archive_report(
    reports_dir: Path,
    item: IngestItem,
    result: UnpackResult,
    cards: list[TechniqueCard],
    assets: list[AssetCatalogItem],
    blockers: list[Path],
) -> None:
    payload = {
        "item": item.model_dump(mode="json"),
        "source_path": str(result.source_path),
        "extract_dir": str(result.extract_dir),
        "status": result.status,
        "project_files": [
            {"relative_path": file.relative_path, "path": str(file.path), "kind": file.kind}
            for file in result.project_files
        ],
        "card_ids": [card.card_id for card in cards],
        "assets": [asset.to_shared_record() for asset in assets],
        "blockers": [str(path) for path in blockers],
    }
    report_path = reports_dir / f"{item.item_id}.archive_report.json"
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_blocker(
    item: IngestItem,
    blockers_dir: Path,
    reason: str,
    *,
    file_path: Path | None = None,
    inspection_metadata: dict[str, object] | None = None,
) -> Path:
    target = blockers_dir / f"{_blocker_name(item, file_path)}.md"
    lines = [
        f"# Blocker: {item.item_id}",
        "",
        f"- source: `{item.path}`",
        f"- kind: `{item.kind}`",
        f"- content_hash: `{item.content_hash}`",
    ]
    if file_path is not None:
        lines.append(f"- file: `{file_path}`")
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
