"""Read-only retrieval client for Study TechniqueCard stores."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from study.store.retrieval import query_cards


def retrieve_techniques(
    query: str,
    *,
    store_db: str | Path,
    limit: int = 5,
    include_payload: bool = True,
) -> list[dict[str, Any]]:
    """Return Study technique cards for amara_local planning code."""
    return [
        result.to_dict(include_payload=include_payload)
        for result in query_cards(store_db, query, limit=limit)
    ]
