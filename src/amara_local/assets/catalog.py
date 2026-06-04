"""Read-only reader for Study shared asset catalog records."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def read_asset_catalog(catalog_path: str | Path) -> list[dict[str, Any]]:
    """Load Study-produced asset catalog records without modifying them."""
    path = Path(catalog_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("asset catalog JSON must be a list")
    return [item for item in payload if isinstance(item, dict)]


def find_assets(query: str, *, catalog_path: str | Path, limit: int = 10) -> list[dict[str, Any]]:
    """Simple local text filter over asset_path, tags, type, and source path."""
    tokens = _tokens(query)
    if not tokens:
        return []
    scored: list[tuple[float, dict[str, Any]]] = []
    for record in read_asset_catalog(catalog_path):
        haystack = _asset_haystack(record)
        if not all(token in haystack for token in tokens):
            continue
        score = sum(_field_score(record, token) for token in tokens)
        scored.append((score, record))
    scored.sort(key=lambda item: (-item[0], str(item[1].get("asset_path", ""))))
    return [record for _, record in scored[:limit]]


def _tokens(query: str) -> list[str]:
    return [token.lower() for token in re.findall(r"[\w\u4e00-\u9fff]+", query) if token.strip()]


def _asset_haystack(record: dict[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False).lower()


def _field_score(record: dict[str, Any], token: str) -> float:
    score = 0.0
    if token in str(record.get("asset_path", "")).lower():
        score += 4.0
    if token in str(record.get("type", "")).lower():
        score += 2.0
    if token in " ".join(str(tag) for tag in record.get("tags", [])).lower():
        score += 3.0
    source = record.get("source", {})
    if isinstance(source, dict) and token in str(source.get("path", "")).lower():
        score += 1.0
    return score or 0.1

