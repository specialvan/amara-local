"""Seed template operation binding."""

from __future__ import annotations

from typing import Any

from amara_local.templates import ink_impact, push_in


def bind_template_operations(
    *,
    fx: dict[str, Any] | None,
    camera: dict[str, Any] | None,
    niagara_path: str,
    sequence_path: str,
    duration_seconds: int | float | None,
) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []

    fx_payload = fx or {}
    fx_template = fx_payload.get("template")
    if fx_template:
        if fx_template != "niagara.ink_impact":
            raise ValueError(f"Unsupported fx template: {fx_template}")
        operations.extend(
            ink_impact.build_operations(
                target_path=niagara_path,
                params=fx_payload.get("params", {}),
            )
        )

    camera_payload = camera or {}
    camera_template = camera_payload.get("type") or "push_in"
    if camera_template != "push_in":
        raise ValueError(f"Unsupported camera template: {camera_template}")
    operations.extend(
        push_in.build_operations(
            target_path=sequence_path,
            camera=camera_payload,
            duration_seconds=duration_seconds,
        )
    )

    return operations
