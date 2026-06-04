"""Feedback learning loop for Study TechniqueCards."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class FeedbackSummary:
    card_id: str
    uses: int
    review_passes: int
    review_failures: int
    template_ids: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "card_id": self.card_id,
            "uses": self.uses,
            "review_passes": self.review_passes,
            "review_failures": self.review_failures,
            "template_ids": self.template_ids,
        }


def record_feedback(
    store_db: str | Path,
    *,
    card_id: str,
    template_id: str = "",
    used: bool = False,
    review_passed: bool | None = None,
    note: str = "",
) -> FeedbackSummary:
    store = StudyStore(store_db)
    store.initialize()
    summary = store.record_feedback(
        card_id,
        template_id=template_id,
        used=used,
        review_passed=review_passed,
        note=note,
    )
    return FeedbackSummary(
        card_id=str(summary["card_id"]),
        uses=int(summary["uses"]),
        review_passes=int(summary["review_passes"]),
        review_failures=int(summary["review_failures"]),
        template_ids=[str(item) for item in summary["template_ids"]],
    )
