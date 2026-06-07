"""Local deterministic embedding helpers for early lightweight Study cards."""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any

from study.store.models import TechniqueCard

LOCAL_HASH_EMBEDDING_DIMENSIONS = 64
LOCAL_HASH_EMBEDDING_PREFIX = "vec://study/local-hash/"
LOCAL_HASH_ASSET_TEXT_LIMIT = 64
LOCAL_HASH_ASSET_DETAIL_TEXT_LIMIT = 64
LOCAL_HASH_PROJECT_VALUE_LIMIT = 160
LOCAL_HASH_CHANNEL_ENTRY_LIMIT = 120
LOCAL_HASH_VALUE_CHAR_LIMIT = 240


def local_embedding_ref(card_id: str) -> str:
    return f"{LOCAL_HASH_EMBEDDING_PREFIX}{card_id}"


def is_local_hash_embedding_ref(embedding_ref: str) -> bool:
    return embedding_ref.startswith(LOCAL_HASH_EMBEDDING_PREFIX)


def local_card_embedding(card: TechniqueCard, *, dimensions: int = LOCAL_HASH_EMBEDDING_DIMENSIONS) -> list[float]:
    """Return a small deterministic local vector from card text fields.

    This is a lightweight local-first placeholder for later bge-m3 style
    embeddings; it keeps the store contract usable without external calls.
    """
    return local_text_embedding(_card_text(card), dimensions=dimensions)


def local_text_embedding(text: str, *, dimensions: int = LOCAL_HASH_EMBEDDING_DIMENSIONS) -> list[float]:
    vector = [0.0] * dimensions
    for token in _tokens(text):
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, byteorder="big", signed=False)
        index = value % dimensions
        sign = -1.0 if value & 1 else 1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [round(value / norm, 6) for value in vector]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return sum(left_value * right_value for left_value, right_value in zip(left, right, strict=True))


def _card_text(card: TechniqueCard) -> str:
    parts: list[str] = [
        card.title,
        *_source_values(card.source),
        *card.tools,
        *card.technique_tags,
        *card.maps_to_templates,
        *_channel_text(card.narration),
        *_channel_text(card.screen_ocr),
        *_channel_text(card.vlm_notes),
        *_bounded_values(card.project_graph, limit=LOCAL_HASH_PROJECT_VALUE_LIMIT),
        *card.assets[:LOCAL_HASH_ASSET_TEXT_LIMIT],
        *_asset_detail_text(card.asset_details),
    ]
    return "\n".join(part for part in parts if part)


def _source_values(source: dict[str, Any]) -> list[str]:
    return [
        _trim_text(value)
        for key in ("kind", "path")
        if (value := source.get(key)) is not None
    ]


def _channel_text(entries: list[dict[str, Any]]) -> list[str]:
    values: list[str] = []
    for entry in entries[:LOCAL_HASH_CHANNEL_ENTRY_LIMIT]:
        for key in ("text", "label", "value", "note"):
            value = entry.get(key)
            if value is not None:
                values.append(_trim_text(value))
    return values


def _asset_detail_text(details: list[dict[str, Any]]) -> list[str]:
    values: list[str] = []
    for detail in details[:LOCAL_HASH_ASSET_DETAIL_TEXT_LIMIT]:
        for key in ("reference", "source", "inferred_type", "file", "section", "key"):
            value = detail.get(key)
            if value is not None:
                values.append(_trim_text(value))
    return values


def _bounded_values(value: Any, *, limit: int) -> list[str]:
    values: list[str] = []

    def visit(item: Any) -> None:
        if len(values) >= limit:
            return
        if isinstance(item, dict):
            for key in sorted(item):
                visit(item[key])
                if len(values) >= limit:
                    return
            return
        if isinstance(item, list):
            for child in item:
                visit(child)
                if len(values) >= limit:
                    return
            return
        if item is None:
            return
        values.append(_trim_text(item))

    visit(value)
    return values


def _trim_text(value: Any) -> str:
    text = str(value).strip()
    if len(text) <= LOCAL_HASH_VALUE_CHAR_LIMIT:
        return text
    return text[:LOCAL_HASH_VALUE_CHAR_LIMIT]


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in re.findall(r"[\w\u4e00-\u9fff]+", text) if token.strip()]
