"""Read-only retrieval client for Study TechniqueCard stores."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from study.store.retrieval import query_cards

logger = logging.getLogger(__name__)


def retrieve_techniques(
    query: str,
    *,
    store_db: str | Path,
    limit: int = 5,
    include_payload: bool = True,
) -> list[dict[str, Any]]:
    """Return Study technique cards for amara_local planning code."""
    try:
        results = list(query_cards(store_db, query, limit=limit))
    except Exception as exc:
        logger.warning("Study technique retrieval failed: %s", exc)
        return []

    return [
        result.to_dict(include_payload=include_payload)
        for result in results
    ]
