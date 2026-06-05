"""Refresh derived lightweight card fields from their local source files."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

from study.cards.embeddings import local_card_embedding, local_embedding_ref
from study.cards.lightweight import build_document_card, build_project_card
from study.parse.documents import extract_document_text
from study.parse.project_files import inspect_project_file
from study.store.models import TechniqueCard
from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class CardRefreshSummary:
    cards_total: int
    cards_refreshed: int
    cards_skipped: int
    cards_pruned: int = 0
    refreshed_card_ids: list[str] = field(default_factory=list)
    pruned_card_ids: list[str] = field(default_factory=list)
    skipped: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def refresh_store_cards(
    store_db: str | Path,
    *,
    project_root: str | Path | None = None,
    prune_invalid: bool = False,
) -> CardRefreshSummary:
    """Rebuild derivable fields for existing lightweight cards in-place.

    This lets the local store benefit from newer tag/template inference rules
    without re-running heavy media processing or changing stable card IDs.
    """
    store = StudyStore(store_db)
    store.initialize()
    resolved_project_root = Path(project_root).resolve() if project_root is not None else None
    refreshed_card_ids: list[str] = []
    pruned_card_ids: list[str] = []
    skipped: list[dict[str, str]] = []
    for card in store.list_cards():
        refreshed, reason = _refresh_card(card, project_root=resolved_project_root)
        if refreshed is None:
            if prune_invalid and _is_prunable_skip_reason(reason):
                store.delete_card(card.card_id)
                pruned_card_ids.append(card.card_id)
                continue
            skipped.append({"card_id": card.card_id, "reason": reason})
            continue
        store.upsert_card(refreshed, embedding=local_card_embedding(refreshed))
        refreshed_card_ids.append(card.card_id)
    return CardRefreshSummary(
        cards_total=len(refreshed_card_ids) + len(skipped) + len(pruned_card_ids),
        cards_refreshed=len(refreshed_card_ids),
        cards_skipped=len(skipped),
        cards_pruned=len(pruned_card_ids),
        refreshed_card_ids=refreshed_card_ids,
        pruned_card_ids=pruned_card_ids,
        skipped=skipped,
    )


def _refresh_card(card: TechniqueCard, *, project_root: Path | None = None) -> tuple[TechniqueCard | None, str]:
    source_path = card.source.get("path")
    source_kind = card.source.get("kind")
    if not isinstance(source_path, str) or not source_path:
        return None, "missing source path"
    path = _resolve_source_path(source_path, project_root=project_root)
    if path is None:
        return None, f"source path not found: {source_path}"
    try:
        if source_kind == "project_file":
            refreshed = build_project_card(inspect_project_file(path), content_hash=card.content_hash)
        elif source_kind in {"doc", "subtitle", "pdf"}:
            refreshed = build_document_card(extract_document_text(path), content_hash=card.content_hash)
        else:
            return None, f"unsupported source kind: {source_kind}"
    except ValueError as exc:
        return None, str(exc)
    return _preserve_stable_fields(refreshed, card), ""


def _resolve_source_path(source_path: str, *, project_root: Path | None = None) -> Path | None:
    path = Path(source_path)
    candidates = [path]
    if project_root is not None and not path.is_absolute():
        candidates.append(project_root / path)
        candidates.append(project_root / "study" / path)
    if not path.is_absolute() and path.parts and path.parts[0].lower() == "study":
        candidates.append(Path.cwd().parent / path)

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def _preserve_stable_fields(refreshed: TechniqueCard, original: TechniqueCard) -> TechniqueCard:
    return refreshed.model_copy(
        update={
            "card_id": original.card_id,
            "source": original.source,
            "content_hash": original.content_hash,
            "review_status": original.review_status,
            "embedding_ref": original.embedding_ref or local_embedding_ref(original.card_id),
        }
    )


def _is_prunable_skip_reason(reason: str) -> bool:
    return reason.startswith("document skipped:") or reason == "no lightweight document text found"
