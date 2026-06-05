"""Deterministic local embedding helpers for asset catalog fixtures."""

from __future__ import annotations

import math
import re
from hashlib import blake2b
from typing import Any


EMBEDDING_DIMENSION = 64


class LocalAssetEmbedder:
    """Small local-only embedder used until project ML models are wired in."""

    provider = "local"

    def __init__(self, dimension: int = EMBEDDING_DIMENSION):
        if dimension <= 0:
            raise ValueError("dimension must be positive")
        self.dimension = dimension

    def embed_text(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for token in tokenize(text):
            index = _token_index(token, self.dimension)
            vector[index] += 1.0
        return _normalize(vector)

    def embed_record(self, record: dict[str, Any]) -> tuple[list[float], str]:
        text = record_embedding_text(record)
        return self.embed_text(text), text


def record_embedding_text(record: dict[str, Any]) -> str:
    fields: list[str] = []
    for key in (
        "asset_path",
        "type",
        "tags",
        "vision_tags",
        "material_tags",
        "quality_flags",
        "thumbnail_path",
    ):
        fields.extend(_text_values(record.get(key)))
    source = record.get("source")
    if isinstance(source, dict):
        fields.extend(_text_values(source.get("path")))
    return " ".join(fields)


def tokenize(text: str) -> list[str]:
    return [
        token.lower()
        for token in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", text)
        if token.strip()
    ]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("vectors must have the same dimension")
    return sum(a * b for a, b in zip(left, right, strict=True))


def _text_values(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list | tuple | set):
        return [str(item) for item in value if item is not None]
    return [str(value)]


def _token_index(token: str, dimension: int) -> int:
    digest = blake2b(token.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big") % dimension


def _normalize(vector: list[float]) -> list[float]:
    length = math.sqrt(sum(value * value for value in vector))
    if length == 0:
        return vector
    return [value / length for value in vector]
