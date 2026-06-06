"""ShotSpec to dry-run operation plan conversion."""

from __future__ import annotations

import re
from typing import Any

from amara_local.config import WRITE_SCOPE
from amara_local.safety import assert_plan_safe
from amara_local.templates import bind_template_operations


CREATE_FOLDER_TOOL = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
CAPTURE_EDITOR_IMAGE_TOOL = "ToolsetRegistry.EditorAppToolset.CaptureEditorImage"


def build_operation_plan(
    shot_spec: dict[str, Any],
    placement_positions: list[Any],
) -> dict[str, Any]:
    if shot_spec is None:
        raise ValueError("shot_spec cannot be None")

    placements = list(shot_spec.get("placements") or [])
    if _placement_position_count(placements) != len(placement_positions):
        raise ValueError("placement_positions must match ShotSpec placements")

    _assert_no_absolute_positions(placements)

    shot_id = str(shot_spec["shot_id"])
    write_scope = _write_scope(shot_spec)
    sequence_path = f"{write_scope}Sequences/LS_{_slug(shot_id)}"
    niagara_path = f"{write_scope}Niagara/NS_{_slug(shot_id)}"
    report_path = f"{write_scope}Reports/{_slug(shot_id)}"

    skill_packs = list(shot_spec.get("skill_packs") or [])

    plan = {
        "plan_type": "amara_local.operation_plan",
        "mode": "dry_run",
        "shot_id": shot_id,
        "duration_seconds": shot_spec.get("duration_seconds"),
        "host_level": shot_spec.get("host_level"),
        "read_refs": _read_refs(shot_spec),
        "writes": [
            {"path": sequence_path, "asserted_scope": True},
            {"path": niagara_path, "asserted_scope": True},
            {"path": report_path, "asserted_scope": True},
        ],
        "placements": _planned_placements(placements, placement_positions),
        "technique_refs": _operation_plan_technique_refs(
            shot_spec,
            skill_packs,
        ),
        "skill_packs": skill_packs,
        "context_refs": list(shot_spec.get("context_refs") or []),
        "operations": [
            _ensure_folder_operation(f"{write_scope}Sequences/"),
            _ensure_folder_operation(f"{write_scope}Niagara/"),
            _ensure_folder_operation(f"{write_scope}Reports/"),
            *bind_template_operations(
                fx=shot_spec.get("fx") or {},
                camera=shot_spec.get("camera") or {},
                niagara_path=niagara_path,
                sequence_path=sequence_path,
                duration_seconds=shot_spec.get("duration_seconds"),
            ),
            _capture_editor_screenshot_operation(),
        ],
        "rollback": {
            "new_actors": [],
            "assets": [sequence_path, niagara_path, report_path],
            "transform_snapshots": [],
        },
        "requires_human_review": list(
            shot_spec.get("requires_human_review") or []
        ),
    }
    assert_plan_safe(plan)
    return plan


def _write_scope(shot_spec: dict[str, Any]) -> str:
    write_scope = str(shot_spec.get("write_scope") or WRITE_SCOPE)
    return write_scope if write_scope.endswith("/") else f"{write_scope}/"


def _slug(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    if not slug:
        raise ValueError("shot_id must contain a path-safe token")
    return slug


def _read_refs(shot_spec: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    source_assets = shot_spec.get("source_assets") or []
    for value in [shot_spec.get("host_level"), *source_assets]:
        if isinstance(value, str) and value.startswith("/Game/"):
            refs.append(value)
    return refs


def _operation_plan_technique_refs(
    shot_spec: dict[str, Any],
    skill_packs: list[Any],
) -> list[str]:
    refs: list[str] = []
    for value in shot_spec.get("technique_refs") or []:
        if isinstance(value, str) and value:
            refs.append(value)
    for pack in skill_packs:
        if not isinstance(pack, dict):
            continue
        value = pack.get("technique_ref")
        if isinstance(value, str) and value:
            refs.append(value)
    return list(dict.fromkeys(refs))


def _planned_placement(
    placement: dict[str, Any],
    position: Any,
    instance_index: int | None = None,
) -> dict[str, Any]:
    planned = {
        "asset_query": placement.get("asset_query"),
        "relation": placement.get("relation"),
        "target": placement.get("target"),
        "instance_index": instance_index,
        "location": _location(position),
    }
    return {key: value for key, value in planned.items() if value is not None}


def _planned_placements(
    placements: list[dict[str, Any]],
    placement_positions: list[Any],
) -> list[dict[str, Any]]:
    planned: list[dict[str, Any]] = []
    position_index = 0
    for placement in placements:
        count = _placement_count(placement)
        for instance_index in range(count):
            planned.append(
                _planned_placement(
                    placement,
                    placement_positions[position_index],
                    instance_index=instance_index if count > 1 else None,
                )
            )
            position_index += 1
    return planned


def _placement_position_count(placements: list[dict[str, Any]]) -> int:
    return sum(_placement_count(placement) for placement in placements)


def _placement_count(placement: dict[str, Any]) -> int:
    count = int(placement.get("count", 1))
    if count < 1:
        raise ValueError("placement count must be at least 1")
    return count


def _location(position: Any) -> dict[str, float]:
    if not isinstance(position, list | tuple) or len(position) != 3:
        raise ValueError("placement position must contain three values")
    return {
        "x": float(position[0]),
        "y": float(position[1]),
        "z": float(position[2]),
    }


def _ensure_folder_operation(path: str) -> dict[str, Any]:
    return {
        "kind": "ensure_folder",
        "tool": CREATE_FOLDER_TOOL,
        "arguments": {"path": path},
        "write_path": path,
    }


def _capture_editor_screenshot_operation() -> dict[str, Any]:
    return {
        "kind": "capture_editor_screenshot",
        "tool": CAPTURE_EDITOR_IMAGE_TOOL,
        "arguments": {},
        "screenshot": True,
    }


def _assert_no_absolute_positions(placements: list[dict[str, Any]]) -> None:
    for placement in placements:
        if "position" in placement:
            raise ValueError(
                "ShotSpec placements must not include absolute world position"
            )
