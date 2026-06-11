"""ShotSpec to dry-run operation plan conversion."""

from __future__ import annotations

import re
from typing import Any

from amara_local.config import ACTOR_PREFIX, WRITE_SCOPE
from amara_local.mcp_client import PCG_TOOLSET_PREFIX, PROGRAMMATIC_TOOLSET_PREFIX
from amara_local.mcp_client import assert_pcg_json_params_is_policy_safe
from amara_local.mcp_client import assert_pcg_graph_ref_uses_package_asset_name
from amara_local.mcp_client import (
    assert_programmatic_toolset_payload_is_strict_dict_compatible,
    scene_iteration_programmatic_operation_policy_errors,
)
from amara_local.safety import assert_plan_safe
from amara_local.safety import assert_write_scope
from amara_local.templates import bind_template_operations


CREATE_FOLDER_TOOL = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
CAPTURE_EDITOR_IMAGE_TOOL = "ToolsetRegistry.EditorAppToolset.CaptureEditorImage"
PROGRAMMATIC_EXECUTE_TOOL = f"{PROGRAMMATIC_TOOLSET_PREFIX}.Execute"
PROGRAMMATIC_SCENE_ITERATION_REVIEW = "programmatic_scene_iteration_review"
PCG_SPAWN_GRAPH_TOOL = f"{PCG_TOOLSET_PREFIX}.SpawnGraphInstance"
PCG_EXECUTE_GRAPH_TOOL = f"{PCG_TOOLSET_PREFIX}.ExecuteGraphInstance"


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
    scene_iteration = _scene_iteration(shot_spec)
    include_standard_chain = _include_standard_chain(scene_iteration)
    writes = (
        [
            {"path": sequence_path, "asserted_scope": True},
            {"path": niagara_path, "asserted_scope": True},
            {"path": report_path, "asserted_scope": True},
        ]
        if include_standard_chain
        else [{"path": write_scope, "asserted_scope": True}]
    )
    rollback_assets = (
        [sequence_path, niagara_path, report_path]
        if include_standard_chain
        else []
    )
    rollback_new_actors = (
        _scene_iteration_rollback_new_actors(scene_iteration)
        if scene_iteration
        else []
    )

    plan = {
        "plan_type": "amara_local.operation_plan",
        "mode": "dry_run",
        "shot_id": shot_id,
        "duration_seconds": shot_spec.get("duration_seconds"),
        "host_level": shot_spec.get("host_level"),
        "read_refs": _read_refs(shot_spec),
        "writes": writes,
        "placements": _planned_placements(placements, placement_positions),
        "technique_refs": _operation_plan_technique_refs(
            shot_spec,
            skill_packs,
        ),
        "skill_packs": skill_packs,
        "asset_primitives": list(shot_spec.get("asset_primitives") or []),
        "context_refs": list(shot_spec.get("context_refs") or []),
        "operations": [
            *(
                _scene_iteration_operations(
                    scene_iteration,
                    shot_id=shot_id,
                    write_scope=write_scope,
                )
                if scene_iteration
                else _folder_setup_operations(write_scope)
            ),
            *(
                bind_template_operations(
                    fx=shot_spec.get("fx") or {},
                    camera=shot_spec.get("camera") or {},
                    niagara_path=niagara_path,
                    sequence_path=sequence_path,
                    duration_seconds=shot_spec.get("duration_seconds"),
                )
                if include_standard_chain
                else []
            ),
            _capture_editor_screenshot_operation(),
        ],
        "rollback": {
            "new_actors": rollback_new_actors,
            "assets": rollback_assets,
            "transform_snapshots": [],
        },
        "requires_human_review": _operation_plan_human_review(
            shot_spec.get("requires_human_review") or [],
            scene_iteration,
        ),
    }
    if scene_iteration:
        plan["scene_iteration"] = scene_iteration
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


def _folder_setup_operations(write_scope: str) -> list[dict[str, Any]]:
    return [
        _ensure_folder_operation(f"{write_scope}Sequences/"),
        _ensure_folder_operation(f"{write_scope}Niagara/"),
        _ensure_folder_operation(f"{write_scope}Reports/"),
    ]


def _ensure_folder_operation(path: str) -> dict[str, Any]:
    return {
        "kind": "ensure_folder",
        "tool": CREATE_FOLDER_TOOL,
        "arguments": {"path": path},
        "write_path": path,
    }


def _scene_iteration(shot_spec: dict[str, Any]) -> dict[str, Any]:
    value = shot_spec.get("scene_iteration")
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("scene_iteration must be a dict")
    if value and "programmatic_batch" not in value and "pcg" not in value:
        raise ValueError(
            "scene_iteration must include programmatic_batch or pcg"
        )
    return dict(value)


def _include_standard_chain(scene_iteration: dict[str, Any]) -> bool:
    if not scene_iteration:
        return True
    value = scene_iteration.get("include_standard_chain")
    if value is None:
        return True
    if not isinstance(value, bool):
        raise ValueError("scene_iteration.include_standard_chain must be a bool")
    return value


def _operation_plan_human_review(
    values: list[Any],
    scene_iteration: dict[str, Any],
) -> list[str]:
    reviews: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value)
        if not text or text in seen:
            continue
        seen.add(text)
        reviews.append(text)
    if (
        isinstance(scene_iteration, dict)
        and isinstance(scene_iteration.get("programmatic_batch"), dict)
        and PROGRAMMATIC_SCENE_ITERATION_REVIEW not in seen
    ):
        reviews.append(PROGRAMMATIC_SCENE_ITERATION_REVIEW)
    return reviews


def _scene_iteration_operations(
    scene_iteration: dict[str, Any],
    *,
    shot_id: str,
    write_scope: str,
) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []

    programmatic_batch = scene_iteration.get("programmatic_batch")
    if programmatic_batch is not None:
        operations.append(
            _programmatic_scene_iteration_operation(
                programmatic_batch,
                scene_iteration=scene_iteration,
                shot_id=shot_id,
                write_scope=write_scope,
            )
        )

    pcg = scene_iteration.get("pcg")
    if pcg is not None:
        operations.extend(_pcg_scene_iteration_operations(pcg, write_scope))

    return operations


def _scene_iteration_rollback_new_actors(
    scene_iteration: dict[str, Any],
) -> list[dict[str, str]]:
    pcg = scene_iteration.get("pcg")
    if not isinstance(pcg, dict):
        return []
    volume_ref = pcg.get("volume_ref")
    if volume_ref is None:
        return []
    actor_ref = _pcg_volume_actor_ref(pcg, volume_ref)
    return [{"refPath": actor_ref}]


def _programmatic_scene_iteration_operation(
    programmatic_batch: Any,
    *,
    scene_iteration: dict[str, Any],
    shot_id: str,
    write_scope: str,
) -> dict[str, Any]:
    if not isinstance(programmatic_batch, dict):
        raise ValueError("scene_iteration.programmatic_batch must be a dict")
    operations = programmatic_batch.get("operations")
    if not isinstance(operations, list) or not operations:
        raise ValueError(
            "scene_iteration.programmatic_batch.operations must be a non-empty list"
        )
    operation_errors = scene_iteration_programmatic_operation_policy_errors(operations)
    if operation_errors:
        raise ValueError(operation_errors[0])

    arguments = {
        "operations": operations,
        "context": {
            "shot_id": shot_id,
            "write_scope": write_scope,
            "mode": scene_iteration.get("mode") or "scene_iteration",
        },
    }
    _assert_game_paths_under_write_scope(arguments)
    assert_programmatic_toolset_payload_is_strict_dict_compatible(
        PROGRAMMATIC_EXECUTE_TOOL,
        arguments,
    )
    return {
        "kind": "batch_scene_iteration_programmatic",
        "tool": PROGRAMMATIC_EXECUTE_TOOL,
        "arguments": arguments,
        "write_path": write_scope,
        "requires_review": True,
    }


def _pcg_scene_iteration_operations(
    pcg: Any,
    write_scope: str,
) -> list[dict[str, Any]]:
    if not isinstance(pcg, dict):
        raise ValueError("scene_iteration.pcg must be a dict")
    graph_ref = pcg.get("graph")
    assert_pcg_graph_ref_uses_package_asset_name(graph_ref)
    name = pcg.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("scene_iteration.pcg.name must be a string")
    if not name.startswith(ACTOR_PREFIX):
        raise ValueError(
            f"scene_iteration.pcg.name must start with {ACTOR_PREFIX}"
        )
    transform = pcg.get("transform")
    if not isinstance(transform, dict):
        raise ValueError("scene_iteration.pcg.transform must be a dict")
    _assert_pcg_transform_vectors(transform)
    json_params = pcg.get("json_params")
    if "json_params" in pcg:
        assert_pcg_json_params_is_policy_safe(
            json_params,
            "scene_iteration.pcg.json_params",
        )

    spawn_arguments = {
        "graph": graph_ref,
        "name": name,
        "transform": transform,
    }
    if isinstance(json_params, str):
        spawn_arguments["jsonParams"] = json_params

    operations = [
        {
            "kind": "spawn_pcg_graph_instance",
            "tool": PCG_SPAWN_GRAPH_TOOL,
            "arguments": spawn_arguments,
            "write_path": write_scope,
        }
    ]
    volume_ref = pcg.get("volume_ref")
    if volume_ref is None:
        raise ValueError("scene_iteration.pcg.volume_ref is required")
    _pcg_volume_actor_ref(pcg, volume_ref)
    operations.append(
        {
            "kind": "execute_pcg_graph_instance",
            "tool": PCG_EXECUTE_GRAPH_TOOL,
            "arguments": {"pCGVolume": volume_ref},
            "write_path": write_scope,
        }
    )
    return operations


def _assert_pcg_transform_vectors(transform: dict[str, Any]) -> None:
    for key in ("location", "rotation", "scale"):
        if not _is_number_triplet(transform.get(key)):
            raise ValueError(
                f"scene_iteration.pcg.transform.{key} must contain exactly "
                "3 numbers"
            )


def _is_number_triplet(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            for item in value
        )
    )


def _pcg_volume_actor_ref(pcg: dict[str, Any], volume_ref: Any) -> str:
    if not isinstance(volume_ref, dict):
        raise ValueError("scene_iteration.pcg.volume_ref must be a dict")
    _assert_game_paths_under_write_scope(volume_ref)
    ref_path = volume_ref.get("refPath")
    if not isinstance(ref_path, str) or not ref_path.strip():
        raise ValueError("scene_iteration.pcg.volume_ref.refPath must be a string")
    actor_name = _actor_name_from_ref_path(ref_path)
    if actor_name != pcg.get("name"):
        raise ValueError("scene_iteration.pcg.volume_ref actor must match pcg.name")
    if not actor_name.startswith(ACTOR_PREFIX):
        raise ValueError(
            f"scene_iteration.pcg.volume_ref actor must start with {ACTOR_PREFIX}"
        )
    return ref_path


def _actor_name_from_ref_path(ref_path: str) -> str:
    actor_name = ref_path
    for separator in ("/", ":", "."):
        actor_name = actor_name.rsplit(separator, 1)[-1]
    return actor_name


def _assert_game_paths_under_write_scope(value: Any) -> None:
    if isinstance(value, str):
        if value.startswith("/Game/"):
            assert_write_scope(value)
        return
    if isinstance(value, dict):
        for item in value.values():
            _assert_game_paths_under_write_scope(item)
        return
    if isinstance(value, list | tuple):
        for item in value:
            _assert_game_paths_under_write_scope(item)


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
