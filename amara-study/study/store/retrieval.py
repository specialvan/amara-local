"""Read-only local knowledge retrieval for amara_local consumers."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from study.cards.embeddings import cosine_similarity, is_local_hash_embedding_ref, local_text_embedding
from study.store.models import TechniqueCard
from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class QueryResult:
    card: TechniqueCard
    score: float
    matched_fields: list[str]
    feedback_score: float = 0.0

    def to_dict(
        self,
        *,
        include_payload: bool = False,
        asset_details_limit: int | None = None,
        asset_detail_sources: set[str] | None = None,
        asset_detail_content_sources: set[str] | None = None,
        asset_detail_plugin_names: set[str] | None = None,
        asset_detail_types: set[str] | None = None,
        payload_fields: set[str] | None = None,
    ) -> dict[str, object]:
        payload: dict[str, object] = {
            "card_id": self.card.card_id,
            "title": self.card.title,
            "score": self.score,
            "feedback_score": self.feedback_score,
            "matched_fields": self.matched_fields,
            "source": self.card.source,
            "tools": self.card.tools,
            "technique_tags": self.card.technique_tags,
            "executable_confidence": self.card.executable_confidence,
        }
        if include_payload:
            payload_values = {
                "narration": self.card.narration,
                "screen_ocr": self.card.screen_ocr,
                "vlm_notes": self.card.vlm_notes,
                "project_graph": self.card.project_graph,
                "assets": self.card.assets,
                "asset_details": self._asset_details_payload(
                    asset_details_limit,
                    asset_detail_sources=asset_detail_sources,
                    asset_detail_content_sources=asset_detail_content_sources,
                    asset_detail_plugin_names=asset_detail_plugin_names,
                    asset_detail_types=asset_detail_types,
                ),
                "script_reference_details": self.card.script_reference_details,
                "maps_to_templates": self.card.maps_to_templates,
                "review_status": self.card.review_status,
                "embedding_ref": self.card.embedding_ref,
            }
            selected = (
                payload_values
                if payload_fields is None
                else {key: value for key, value in payload_values.items() if key in payload_fields}
            )
            payload.update(selected)
            if "asset_details" in selected and asset_details_limit is not None:
                payload["asset_details_total"] = len(self.card.asset_details)
                filtered_total = len(
                    self._filtered_asset_details(
                        asset_detail_sources=asset_detail_sources,
                        asset_detail_content_sources=asset_detail_content_sources,
                        asset_detail_plugin_names=asset_detail_plugin_names,
                        asset_detail_types=asset_detail_types,
                    )
                )
                if _has_asset_detail_filters(
                    asset_detail_sources,
                    asset_detail_content_sources,
                    asset_detail_plugin_names,
                    asset_detail_types,
                ):
                    payload["asset_details_filtered_total"] = filtered_total
                payload["asset_details_truncated"] = filtered_total > asset_details_limit
            elif "asset_details" in selected and _has_asset_detail_filters(
                asset_detail_sources,
                asset_detail_content_sources,
                asset_detail_plugin_names,
                asset_detail_types,
            ):
                payload["asset_details_total"] = len(self.card.asset_details)
                payload["asset_details_filtered_total"] = len(
                    self._filtered_asset_details(
                        asset_detail_sources=asset_detail_sources,
                        asset_detail_content_sources=asset_detail_content_sources,
                        asset_detail_plugin_names=asset_detail_plugin_names,
                        asset_detail_types=asset_detail_types,
                    )
                )
                payload["asset_details_truncated"] = False
        return payload

    def _asset_details_payload(
        self,
        asset_details_limit: int | None,
        *,
        asset_detail_sources: set[str] | None = None,
        asset_detail_content_sources: set[str] | None = None,
        asset_detail_plugin_names: set[str] | None = None,
        asset_detail_types: set[str] | None = None,
    ) -> list[dict[str, object]]:
        details = self._filtered_asset_details(
            asset_detail_sources=asset_detail_sources,
            asset_detail_content_sources=asset_detail_content_sources,
            asset_detail_plugin_names=asset_detail_plugin_names,
            asset_detail_types=asset_detail_types,
        )
        if asset_details_limit is None:
            return details
        return details[:asset_details_limit]

    def _filtered_asset_details(
        self,
        *,
        asset_detail_sources: set[str] | None = None,
        asset_detail_content_sources: set[str] | None = None,
        asset_detail_plugin_names: set[str] | None = None,
        asset_detail_types: set[str] | None = None,
    ) -> list[dict[str, object]]:
        details = self.card.asset_details
        if asset_detail_sources is not None:
            details = [detail for detail in details if str(detail.get("source", "")) in asset_detail_sources]
        if asset_detail_content_sources is not None:
            details = [
                detail
                for detail in details
                if str(detail.get("content_source", "")) in asset_detail_content_sources
            ]
        if asset_detail_plugin_names is not None:
            details = [
                detail
                for detail in details
                if str(detail.get("plugin_name", "")) in asset_detail_plugin_names
            ]
        if asset_detail_types is not None:
            details = [detail for detail in details if str(detail.get("inferred_type", "")) in asset_detail_types]
        return details


def _has_asset_detail_filters(
    asset_detail_sources: set[str] | None,
    asset_detail_content_sources: set[str] | None,
    asset_detail_plugin_names: set[str] | None,
    asset_detail_types: set[str] | None,
) -> bool:
    return (
        asset_detail_sources is not None
        or asset_detail_content_sources is not None
        or asset_detail_plugin_names is not None
        or asset_detail_types is not None
    )


def query_cards(store_db: str | Path, query: str, *, limit: int = 5) -> list[QueryResult]:
    tokens = _tokens(query)
    if not tokens:
        return []
    results: list[QueryResult] = []
    store = StudyStore(store_db)
    cards = store.list_cards()
    for card in cards:
        score, matched_fields = _score_card(card, tokens)
        if score <= 0:
            continue
        feedback_score = _feedback_score(store.get_feedback_summary(card.card_id))
        results.append(QueryResult(card=card, score=score + feedback_score, matched_fields=matched_fields, feedback_score=feedback_score))
    if not results:
        results = _embedding_fallback_results(store, cards, query, tokens)
    results.sort(key=lambda item: (-item.score, item.card.title, item.card.card_id))
    return results[:limit]


def _score_card(card: TechniqueCard, tokens: list[str]) -> tuple[float, list[str]]:
    searchable_values = _searchable_card_values(card)
    combined = " ".join(searchable_values.values())
    if not all(token in combined for token in tokens):
        return 0.0, []
    return _score_searchable_values(searchable_values, tokens)


def _embedding_fallback_results(store: StudyStore, cards: list[TechniqueCard], query: str, tokens: list[str]) -> list[QueryResult]:
    query_vector = local_text_embedding(query)
    results: list[QueryResult] = []
    for card in cards:
        if not is_local_hash_embedding_ref(card.embedding_ref):
            continue
        vector = store.get_embedding(card.card_id)
        if vector is None:
            continue
        partial_score, matched_fields = _partial_score_card(card, tokens)
        if partial_score <= 0:
            continue
        similarity = max(cosine_similarity(query_vector, vector), 0.0)
        feedback_score = _feedback_score(store.get_feedback_summary(card.card_id))
        results.append(
            QueryResult(
                card=card,
                score=partial_score + similarity + feedback_score,
                matched_fields=[*matched_fields, "embedding"],
                feedback_score=feedback_score,
            )
        )
    return results


def _partial_score_card(card: TechniqueCard, tokens: list[str]) -> tuple[float, list[str]]:
    return _score_searchable_values(_searchable_card_values(card), tokens)


def _searchable_card_values(card: TechniqueCard) -> dict[str, str]:
    field_values = {
        "title": card.title,
        "tools": " ".join(card.tools),
        "technique_tags": " ".join(card.technique_tags),
        "source": json.dumps(card.source, ensure_ascii=False),
        "project_graph": json.dumps(card.project_graph, ensure_ascii=False),
        "narration": json.dumps(card.narration, ensure_ascii=False),
        "screen_ocr": json.dumps(card.screen_ocr, ensure_ascii=False),
        "vlm_notes": json.dumps(card.vlm_notes, ensure_ascii=False),
        "maps_to_templates": " ".join(card.maps_to_templates),
        "assets": " ".join(card.assets),
        "asset_details": json.dumps(card.asset_details, ensure_ascii=False),
        "script_reference_details": json.dumps(card.script_reference_details, ensure_ascii=False),
    }
    return {field: _searchable_text(value) for field, value in field_values.items()}


def _score_searchable_values(searchable_values: dict[str, str], tokens: list[str]) -> tuple[float, list[str]]:
    matched: list[str] = []
    score = 0.0
    for field, value in searchable_values.items():
        count = sum(1 for token in tokens if token in value)
        if count:
            matched.append(field)
            score += count * _field_weight(field)
    return score, matched


def _tokens(query: str) -> list[str]:
    return [token.lower() for token in re.findall(r"[\w\u4e00-\u9fff]+", query) if token.strip()]


def _searchable_text(value: str) -> str:
    lowered = value.replace("\\n", "\n").replace("\\r", "\r").replace("\\t", "\t").lower()
    compact = re.sub(r"(?<=[a-z0-9])\s+(?=[a-z0-9])", "", lowered)
    return f"{lowered} {compact}"


def _field_weight(field: str) -> float:
    return {
        "title": 4.0,
        "technique_tags": 3.0,
        "tools": 2.0,
        "project_graph": 1.5,
        "screen_ocr": 1.5,
        "vlm_notes": 1.0,
        "maps_to_templates": 2.5,
        "assets": 1.5,
        "asset_details": 1.5,
        "script_reference_details": 1.5,
        "narration": 1.0,
        "source": 0.5,
    }.get(field, 1.0)


def _feedback_score(summary: dict[str, object]) -> float:
    uses = int(summary["uses"])
    passes = int(summary["review_passes"])
    failures = int(summary["review_failures"])
    return max(uses * 0.5 + passes * 3.0 - failures * 2.0, -5.0)
