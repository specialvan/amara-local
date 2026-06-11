"""Governed reusable toon shot asset primitive contracts."""

from __future__ import annotations

from typing import Any, Iterable

from amara_local.config import WRITE_SCOPE


TOON_SHOT_CAPABILITIES = (
    "toon_npr_material",
    "toon_outline",
    "toon_postprocess",
    "niagara_fx_attach",
    "sequencer_shot_build",
    "mrq_preview_render",
)
LIVE_UE_ASSET_PATH_FIELDS = (
    "ue_asset_path",
    "preview_level",
    "mrq_preset",
)


def normalize_toon_capabilities(values: Iterable[Any]) -> list[str]:
    """Return known toon shot capability ids with order-preserving de-dupe."""

    capabilities: list[str] = []
    supported = set(TOON_SHOT_CAPABILITIES)
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("toon shot capability must be a non-empty string")
        capability = value.strip()
        if capability not in supported:
            supported_text = ", ".join(TOON_SHOT_CAPABILITIES)
            raise ValueError(
                "unsupported toon shot capability "
                f"{capability!r}; supported: {supported_text}"
            )
        if capability not in capabilities:
            capabilities.append(capability)
    return capabilities


def asset_primitive_gaps(
    primitive: dict[str, Any],
    *,
    require_live_ready: bool = False,
) -> list[str]:
    """Return governance gaps for one reusable AssetPrimitive record."""

    primitive_id = _primitive_id(primitive)
    gaps: list[str] = []
    if not primitive_id:
        gaps.append("AssetPrimitive primitive_id must be a non-empty string")
        primitive_id = "<unknown>"

    gaps.extend(_capability_gaps(primitive, primitive_id))

    if not require_live_ready:
        return gaps

    if primitive.get("claim_kind") == "technique_only":
        gaps.append(
            f"AssetPrimitive {primitive_id} is technique_only and cannot be "
            "used for live asset apply"
        )
        return gaps

    for field in (*LIVE_UE_ASSET_PATH_FIELDS, "acceptance_image"):
        if not _non_empty_string(primitive.get(field)):
            gaps.append(f"AssetPrimitive {primitive_id} live asset requires {field}")
    gaps.extend(_inputs_gaps(primitive, primitive_id))
    gaps.extend(_live_ue_asset_path_gaps(primitive, primitive_id))

    if _source_origin(primitive) == "project_owned":
        return gaps

    if not _source_reference_present(primitive.get("source")):
        gaps.append(
            f"AssetPrimitive {primitive_id} external live asset requires "
            "source.path, source.url, or source.id"
        )
    if not _license_name_present(primitive.get("license")):
        gaps.append(
            f"AssetPrimitive {primitive_id} external live asset requires license.name"
        )
    return gaps


def asset_primitive_execute_blockers(primitives: Iterable[Any]) -> list[str]:
    """Return execute blockers for plan-carried AssetPrimitive records."""

    blockers: list[str] = []
    for index, primitive in enumerate(primitives):
        if not isinstance(primitive, dict):
            blockers.append(f"AssetPrimitive[{index}] must be a JSON object")
            continue
        blockers.extend(asset_primitive_gaps(primitive, require_live_ready=True))
    return blockers


def _capability_gaps(primitive: dict[str, Any], primitive_id: str) -> list[str]:
    values = primitive.get("capabilities")
    if not isinstance(values, list) or not values:
        return [f"AssetPrimitive {primitive_id} requires at least one capability"]
    try:
        normalize_toon_capabilities(values)
    except ValueError as exc:
        return [f"AssetPrimitive {primitive_id} {exc}"]
    return []


def _inputs_gaps(primitive: dict[str, Any], primitive_id: str) -> list[str]:
    inputs = primitive.get("inputs")
    if not isinstance(inputs, dict) or not inputs:
        return [
            f"AssetPrimitive {primitive_id} live asset requires "
            "non-empty inputs object"
        ]
    if any(not isinstance(key, str) or not key.strip() for key in inputs):
        return [f"AssetPrimitive {primitive_id} inputs keys must be non-empty strings"]
    return []


def _live_ue_asset_path_gaps(
    primitive: dict[str, Any],
    primitive_id: str,
) -> list[str]:
    gaps: list[str] = []
    for field in LIVE_UE_ASSET_PATH_FIELDS:
        value = primitive.get(field)
        if not _non_empty_string(value):
            continue
        path = value.strip()
        if not path.startswith(WRITE_SCOPE):
            gaps.append(
                f"AssetPrimitive {primitive_id} {field} must be under "
                f"{WRITE_SCOPE}: {path}"
            )
    return gaps


def _primitive_id(primitive: dict[str, Any]) -> str:
    value = primitive.get("primitive_id")
    return value.strip() if isinstance(value, str) else ""


def _source_origin(primitive: dict[str, Any]) -> str:
    source = primitive.get("source")
    if not isinstance(source, dict):
        return ""
    origin = source.get("origin")
    return origin.strip() if isinstance(origin, str) else ""


def _source_reference_present(source: Any) -> bool:
    if not isinstance(source, dict):
        return False
    return any(_non_empty_string(source.get(key)) for key in ("path", "url", "id"))


def _license_name_present(license_info: Any) -> bool:
    return isinstance(license_info, dict) and _non_empty_string(
        license_info.get("name")
    )


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())
