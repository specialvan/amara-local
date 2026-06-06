"""Compact references for planner-visible context evidence."""

from __future__ import annotations

from typing import Any


def context_refs_from_evidence(
    evidence_items: list[dict[str, Any]],
    *,
    evidence_paths: list[str] | None = None,
) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    seen: set[str] = set()
    paths = list(evidence_paths or [])
    for index, evidence in enumerate(evidence_items):
        if not isinstance(evidence, dict):
            continue
        ref = _context_ref(
            evidence,
            evidence_path=paths[index] if index < len(paths) else "",
        )
        key = "|".join(
            [
                ref.get("source_id", ""),
                ref.get("query", ""),
                ref.get("evidence_path", ""),
            ]
        )
        if key in seen:
            continue
        seen.add(key)
        refs.append(ref)
    return refs


def _context_ref(
    evidence: dict[str, Any],
    *,
    evidence_path: str,
) -> dict[str, Any]:
    ref = {
        "source_id": str(evidence.get("source_id") or ""),
        "status": str(evidence.get("status") or ""),
        "query": str(evidence.get("query") or ""),
        "purpose": str(evidence.get("purpose") or ""),
        "evidence_path": evidence_path,
        "endpoint": str(evidence.get("endpoint") or ""),
        "license": _license_ref(evidence.get("license")),
        "blockers": _string_list(evidence.get("blockers")),
    }
    return {key: value for key, value in ref.items() if value not in ("", {})}


def _license_ref(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    keys = ("name", "commercial_use")
    return {
        key: str(value[key])
        for key in keys
        if key in value and str(value[key])
    }


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item)]
