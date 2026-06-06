"""ContextEvidence adapter for unreal-api-mcp API reference output."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from amara_local.context.types import blocked_context_evidence, build_context_evidence


SOURCE_ID = "unreal_api_mcp"
PURPOSE = "UE API signatures and deprecation checks"
LICENSE = {
    "name": "PolyForm Noncommercial",
    "commercial_use": "not_allowed_without_license_review",
    "notes": "Context-only reference source; never enters automatic execute.",
}

ContextProbe = Callable[[str], dict[str, Any]]


def build_unreal_api_context_evidence(
    *,
    query: str,
    payload: dict[str, Any],
    endpoint: str = "",
    captured_at: str | None = None,
) -> dict[str, Any]:
    return build_context_evidence(
        source_id=SOURCE_ID,
        query=query,
        purpose=PURPOSE,
        license_info=LICENSE,
        payload=payload,
        endpoint=endpoint,
        captured_at=captured_at,
    )


def collect_unreal_api_context_evidence(
    *,
    query: str,
    probe: ContextProbe,
    endpoint: str = "",
    captured_at: str | None = None,
) -> dict[str, Any]:
    try:
        payload = probe(query)
    except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
        return blocked_unreal_api_context_evidence(
            query=query,
            endpoint=endpoint,
            captured_at=captured_at,
            blocker=f"{SOURCE_ID} context probe failed: {exc}",
        )
    if not payload:
        return blocked_unreal_api_context_evidence(
            query=query,
            endpoint=endpoint,
            captured_at=captured_at,
            blocker=f"{SOURCE_ID} context probe returned no payload",
        )
    return build_unreal_api_context_evidence(
        query=query,
        payload=payload,
        endpoint=endpoint,
        captured_at=captured_at,
    )


def blocked_unreal_api_context_evidence(
    *,
    query: str,
    blocker: str,
    endpoint: str = "",
    captured_at: str | None = None,
) -> dict[str, Any]:
    return blocked_context_evidence(
        source_id=SOURCE_ID,
        query=query,
        purpose=PURPOSE,
        license_info=LICENSE,
        blocker=blocker,
        endpoint=endpoint,
        captured_at=captured_at,
    )
