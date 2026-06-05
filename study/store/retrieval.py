"""Read-only local knowledge retrieval for amara_local consumers."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from study.store.models import TechniqueCard
from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class QueryResult:
    card: TechniqueCard
    score: float
    matched_fields: list[str]
    feedback_score: float = 0.0

    def to_dict(self, *, include_payload: bool = False) -> dict[str, object]:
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
            payload.update(
                {
                    "narration": self.card.narration,
                    "screen_ocr": self.card.screen_ocr,
                    "vlm_notes": self.card.vlm_notes,
                    "project_graph": self.card.project_graph,
                    "assets": self.card.assets,
                    "maps_to_templates": self.card.maps_to_templates,
                    "review_status": self.card.review_status,
                    "embedding_ref": self.card.embedding_ref,
                }
            )
        return payload


def query_cards(store_db: str | Path, query: str, *, limit: int = 5) -> list[QueryResult]:
    tokens = _tokens(query)
    if not tokens:
        return []
    results: list[QueryResult] = []
    store = StudyStore(store_db)
    for card in store.list_cards():
        score, matched_fields = _score_card(card, tokens)
        if score <= 0:
            continue
        feedback_score = _feedback_score(store.get_feedback_summary(card.card_id))
        results.append(QueryResult(card=card, score=score + feedback_score, matched_fields=matched_fields, feedback_score=feedback_score))
    results.sort(key=lambda item: (-item.score, item.card.title, item.card.card_id))
    return results[:limit]


def _score_card(card: TechniqueCard, tokens: list[str]) -> tuple[float, list[str]]:
    field_values = {
        "title": card.title,
        "tools": " ".join(card.tools),
        "technique_tags": " ".join(card.technique_tags),
        "source": json.dumps(card.source, ensure_ascii=False),
        "project_graph": json.dumps(card.project_graph, ensure_ascii=False),
        "narration": json.dumps(card.narration, ensure_ascii=False),
        "maps_to_templates": " ".join(card.maps_to_templates),
        "assets": " ".join(card.assets),
    }
    matched: list[str] = []
    score = 0.0
    searchable_values = {field: _searchable_text(value) for field, value in field_values.items()}
    combined = " ".join(searchable_values.values())
    if not all(token in combined for token in tokens):
        return 0.0, []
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
    compact = re.sub(r"(?<=\w)\s+(?=\w)", "", lowered)
    return f"{lowered} {compact}"


def _field_weight(field: str) -> float:
    return {
        "title": 4.0,
        "technique_tags": 3.0,
        "tools": 2.0,
        "project_graph": 1.5,
        "maps_to_templates": 2.5,
        "assets": 1.5,
        "narration": 1.0,
        "source": 0.5,
    }.get(field, 1.0)


def _feedback_score(summary: dict[str, object]) -> float:
    uses = int(summary["uses"])
    passes = int(summary["review_passes"])
    failures = int(summary["review_failures"])
    return uses * 0.5 + passes * 3.0 - failures * 2.0
