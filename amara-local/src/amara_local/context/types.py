"""Shared ContextEvidence helpers for V2 context-layer sources."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


SCHEMA_VERSION = "1.0"


def build_context_evidence(
    *,
    source_id: str,
    query: str,
    purpose: str,
    license_info: dict[str, str],
    payload: dict[str, Any] | None = None,
    blockers: list[str] | None = None,
    endpoint: str = "",
    captured_at: str | None = None,
) -> dict[str, Any]:
    """Return context evidence that is explicitly outside execute planning."""
    payload = payload or {}
    blockers = list(blockers or [])
    status = "blocked" if blockers else "available"
    if status == "available" and not payload:
        raise ValueError("payload is required for available context evidence")

    return {
        "evidence_type": "amara_local.context_evidence",
        "schema_version": SCHEMA_VERSION,
        "source_id": source_id,
        "status": status,
        "captured_at": captured_at or _now(),
        "query": query,
        "purpose": purpose,
        "endpoint": endpoint,
        "operation_plan_dependency": False,
        "execute_path": False,
        "blockers": blockers,
        "payload": payload,
        "license": license_info,
    }


def blocked_context_evidence(
    *,
    source_id: str,
    query: str,
    purpose: str,
    license_info: dict[str, str],
    blocker: str,
    endpoint: str = "",
    captured_at: str | None = None,
) -> dict[str, Any]:
    return build_context_evidence(
        source_id=source_id,
        query=query,
        purpose=purpose,
        license_info=license_info,
        payload={},
        blockers=[blocker],
        endpoint=endpoint,
        captured_at=captured_at,
    )


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()
