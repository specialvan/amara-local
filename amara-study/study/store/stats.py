"""Store-level observability summaries for Study KB consumers."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable

from study.store.models import TechniqueCard
from study.store.sqlite_store import StudyStore


def summarize_store(store_db: str | Path) -> dict[str, object]:
    """Summarize persisted TechniqueCards and compounding signals."""
    store = StudyStore(store_db)
    cards = store.list_cards()
    feedback = _feedback_summary(store, cards)
    asset_details = _asset_details(cards)
    script_reference_details = _script_reference_details(cards)
    embedding_refs_total = sum(1 for card in cards if card.embedding_ref)
    cards_with_persisted_embeddings = [card for card in cards if store.get_embedding(card.card_id) is not None]
    persisted_embeddings_total = len(cards_with_persisted_embeddings)
    return {
        "cards_total": len(cards),
        "by_source_kind": _source_kind_counts(cards),
        "by_executable_confidence": _count(card.executable_confidence for card in cards),
        "by_review_status": _count(card.review_status for card in cards),
        "by_tool": _count(tool for card in cards for tool in card.tools),
        "by_template": _count(template for card in cards for template in card.maps_to_templates),
        "asset_details_total": len(asset_details),
        "cards_with_asset_details": sum(1 for card in cards if card.asset_details),
        "by_asset_detail_source": _count(_detail_value(detail, "source") for detail in asset_details),
        "by_asset_detail_content_source": _count(
            _detail_value(detail, "content_source")
            for detail in asset_details
            if _detail_value(detail, "source") == "content"
        ),
        "by_asset_detail_plugin_name": _count(
            _detail_value(detail, "plugin_name")
            for detail in asset_details
            if _detail_value(detail, "source") == "content"
            and _detail_value(detail, "content_source") == "plugin"
        ),
        "by_asset_detail_inferred_type": _count(_detail_value(detail, "inferred_type") for detail in asset_details),
        "script_reference_details_total": len(script_reference_details),
        "cards_with_script_reference_details": sum(1 for card in cards if card.script_reference_details),
        "by_script_reference_source": _count(
            _detail_value(detail, "source") for detail in script_reference_details
        ),
        "by_script_reference_module": _count(
            _detail_value(detail, "module") for detail in script_reference_details
        ),
        "by_script_reference_domain": _count(
            _detail_value(detail, "domain") for detail in script_reference_details
        ),
        "embedding_refs_total": embedding_refs_total,
        "persisted_embeddings_total": persisted_embeddings_total,
        "by_embedding_ref_provider": _count(
            _embedding_ref_provider(card.embedding_ref) for card in cards if card.embedding_ref
        ),
        "by_persisted_embedding_ref_provider": _count(
            _embedding_ref_provider(card.embedding_ref)
            for card in cards_with_persisted_embeddings
            if card.embedding_ref
        ),
        "cards_missing_embedding_ref": len(cards) - embedding_refs_total,
        "cards_missing_persisted_embedding": len(cards) - persisted_embeddings_total,
        "feedback": feedback,
    }


def _source_kind_counts(cards: list[TechniqueCard]) -> dict[str, int]:
    return _count(str(card.source.get("kind") or "unknown") for card in cards)


def _asset_details(cards: list[TechniqueCard]) -> list[dict[str, object]]:
    return [
        detail
        for card in cards
        for detail in card.asset_details
        if isinstance(detail, dict)
    ]


def _script_reference_details(cards: list[TechniqueCard]) -> list[dict[str, object]]:
    return [
        detail
        for card in cards
        for detail in card.script_reference_details
        if isinstance(detail, dict)
    ]


def _detail_value(detail: dict[str, object], key: str) -> str:
    value = detail.get(key)
    if isinstance(value, str) and value:
        return value
    return "unknown"


def _embedding_ref_provider(embedding_ref: str) -> str:
    if "://" not in embedding_ref:
        return "unknown"
    scheme, rest = embedding_ref.split("://", 1)
    parts = [part for part in rest.split("/") if part]
    if scheme == "vec" and parts[:1] == ["study"] and len(parts) >= 2:
        return parts[1]
    if parts:
        return parts[0]
    return scheme or "unknown"


def _feedback_summary(store: StudyStore, cards: list[TechniqueCard]) -> dict[str, int]:
    cards_with_feedback = 0
    uses = 0
    review_passes = 0
    review_failures = 0
    for card in cards:
        summary = store.get_feedback_summary(card.card_id)
        card_uses = int(summary["uses"])
        card_passes = int(summary["review_passes"])
        card_failures = int(summary["review_failures"])
        if card_uses or card_passes or card_failures:
            cards_with_feedback += 1
        uses += card_uses
        review_passes += card_passes
        review_failures += card_failures
    return {
        "cards_with_feedback": cards_with_feedback,
        "uses": uses,
        "review_passes": review_passes,
        "review_failures": review_failures,
    }


def _count(values: Iterable[object]) -> dict[str, int]:
    counter = Counter(str(value) for value in values)
    return {key: counter[key] for key in sorted(counter)}
