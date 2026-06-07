"""Local deterministic embedding helpers for early lightweight Study cards."""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any

from study.store.models import TechniqueCard

LOCAL_HASH_EMBEDDING_DIMENSIONS = 64
LOCAL_HASH_EMBEDDING_PREFIX = "vec://study/local-hash/"


def local_embedding_ref(card_id: str) -> str:
    return f"{LOCAL_HASH_EMBEDDING_PREFIX}{card_id}"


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
    payload: dict[str, Any] = {
        "title": card.title,
        "source": card.source,
        "tools": card.tools,
        "technique_tags": card.technique_tags,
        "narration": card.narration,
        "screen_ocr": card.screen_ocr,
        "vlm_notes": card.vlm_notes,
        "project_graph": card.project_graph,
        "assets": card.assets,
        "asset_details": card.asset_details,
        "maps_to_templates": card.maps_to_templates,
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in re.findall(r"[\w\u4e00-\u9fff]+", text) if token.strip()]
