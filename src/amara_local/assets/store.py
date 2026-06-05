"""SQLite store for local Amara asset catalog records and embeddings."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

from amara_local.assets.catalog import _record_key
from amara_local.assets.embedder_local import (
    LocalAssetEmbedder,
    cosine_similarity,
    tokenize,
)


def index_asset_catalog(
    records: Iterable[dict[str, Any]],
    *,
    store_db: str | Path,
    embedding_provider: str = "local",
) -> dict[str, Any]:
    """Persist catalog records and local embeddings into SQLite."""
    embedder = _embedder_for_provider(embedding_provider)
    path = Path(store_db)
    path.parent.mkdir(parents=True, exist_ok=True)
    record_count = 0
    with sqlite3.connect(path) as connection:
        _ensure_schema(connection)
        for record in records:
            if not isinstance(record, dict) or not record.get("asset_path"):
                continue
            vector, source_text = embedder.embed_record(record)
            record_json = json.dumps(record, ensure_ascii=False, sort_keys=True)
            connection.execute(
                """
                INSERT INTO asset_records(asset_path, record_key, record_json)
                VALUES (?, ?, ?)
                ON CONFLICT(asset_path) DO UPDATE SET
                  record_key = excluded.record_key,
                  record_json = excluded.record_json
                """,
                (str(record["asset_path"]), _record_key(record), record_json),
            )
            connection.execute(
                """
                INSERT INTO asset_embeddings(
                  asset_path, provider, dimension, vector_json, source_text
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(asset_path, provider) DO UPDATE SET
                  dimension = excluded.dimension,
                  vector_json = excluded.vector_json,
                  source_text = excluded.source_text
                """,
                (
                    str(record["asset_path"]),
                    embedder.provider,
                    embedder.dimension,
                    json.dumps(vector),
                    source_text,
                ),
            )
            record_count += 1
    return {
        "status": "indexed",
        "store_db": str(path),
        "embedding_provider": embedder.provider,
        "record_count": record_count,
    }


def query_asset_store(
    query: str,
    *,
    store_db: str | Path,
    limit: int = 10,
    embedding_provider: str = "local",
) -> list[dict[str, Any]]:
    """Return catalog records ranked by local embedding similarity."""
    path = Path(store_db)
    if not path.exists() or limit <= 0:
        return []

    embedder = _embedder_for_provider(embedding_provider)
    query_vector = embedder.embed_text(query)
    query_tokens = tokenize(query)
    scored: list[tuple[float, dict[str, Any]]] = []
    with sqlite3.connect(path) as connection:
        _ensure_schema(connection)
        rows = connection.execute(
            """
            SELECT r.record_json, e.vector_json, e.source_text
            FROM asset_records r
            JOIN asset_embeddings e ON e.asset_path = r.asset_path
            WHERE e.provider = ?
            """,
            (embedder.provider,),
        ).fetchall()

    for record_json, vector_json, source_text in rows:
        vector = json.loads(vector_json)
        score = cosine_similarity(query_vector, vector)
        if score <= 0:
            continue
        record = json.loads(record_json)
        scored.append(
            (
                score,
                _result_record(
                    record,
                    score=score,
                    provider=embedder.provider,
                    matched_tokens=_matched_tokens(query_tokens, source_text),
                ),
            )
        )

    scored.sort(key=lambda item: (-item[0], str(item[1].get("asset_path", ""))))
    return [record for _, record in scored[:limit]]


def _ensure_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_records (
          asset_path TEXT PRIMARY KEY,
          record_key TEXT NOT NULL,
          record_json TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_embeddings (
          asset_path TEXT NOT NULL,
          provider TEXT NOT NULL,
          dimension INTEGER NOT NULL,
          vector_json TEXT NOT NULL,
          source_text TEXT NOT NULL,
          PRIMARY KEY(asset_path, provider),
          FOREIGN KEY(asset_path) REFERENCES asset_records(asset_path)
        )
        """
    )


def _embedder_for_provider(provider: str) -> LocalAssetEmbedder:
    if provider != "local":
        raise ValueError("embedding_provider must be local")
    return LocalAssetEmbedder()


def _result_record(
    record: dict[str, Any],
    *,
    score: float,
    provider: str,
    matched_tokens: list[str],
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "asset_path": record["asset_path"],
    }
    for key in ("type", "thumbnail_path", "bounds"):
        if key in record:
            result[key] = record[key]
    result["score_breakdown"] = {
        "embedding": round(score, 6),
        "provider": provider,
    }
    result["reason"] = _reason(provider, matched_tokens)
    result["embedding_ref"] = f"sqlite://assets/{PurePosixPath(record['asset_path']).name}"
    return result


def _matched_tokens(query_tokens: list[str], source_text: str) -> list[str]:
    source_tokens = set(tokenize(source_text))
    return [token for token in query_tokens if token in source_tokens]


def _reason(provider: str, matched_tokens: list[str]) -> str:
    if matched_tokens:
        return f"{provider} embedding matched {', '.join(matched_tokens)}"
    return f"{provider} embedding similarity"
