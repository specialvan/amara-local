"""Non-invasive handoff requests for Study knowledge ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable


NEXT_STEP = (
    "Run the Study ingest producer with these sources, then query the resulting "
    "store from amara_local."
)


def build_ingest_request(
    *,
    sources: Iterable[str | Path],
    store_db: str | Path,
    output_path: str | Path,
    trace_id: str = "",
    embedding_provider: str = "local",
) -> dict[str, Any]:
    """Describe a Study ingest request without mutating Study or its store."""
    if embedding_provider not in {"local", "openai"}:
        raise ValueError("embedding_provider must be local or openai")

    source_records = [_source_record(source) for source in sources]
    blockers = [
        f"source not found: {record['path']}"
        for record in source_records
        if not record["exists"]
    ]
    if not source_records:
        blockers.append("at least one source is required")

    return {
        "request_type": "amara_local.kb_ingest_handoff",
        "trace_id": trace_id,
        "status": "blocked" if blockers else "ready",
        "embedding_provider": embedding_provider,
        "store_db": str(Path(store_db)),
        "output_path": str(Path(output_path)),
        "sources": source_records,
        "blockers": blockers,
        "next_step": NEXT_STEP,
    }


def _source_record(source: str | Path) -> dict[str, Any]:
    path = Path(source)
    return {
        "path": str(path),
        "exists": path.exists(),
        "extension": path.suffix.lower(),
    }
