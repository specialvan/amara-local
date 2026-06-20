"""ShotSpec to dry-run operation plan conversion."""

from __future__ import annotations

import json
import re
from typing import Any

from amara_local.assets.registry import resolve as resolve_asset_entry
from amara_local.assets.registry import operation_asset_metadata
from amara_local.config import ACTOR_PREFIX, WRITE_SCOPE
from amara_local.mcp_client import OBJECT_TOOLS_PREFIX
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
SCENE_ADD_FROM_ASSET_TOOL = (
    "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
)
SCENE_ADD_FROM_CLASS_TOOL = (
    "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class"
)
CAPTURE_VIEWPORT_TOOL = "ToolsetRegistry.EditorAppToolset.CaptureViewport"
CLEAR_EDITOR_SELECTION_TOOL = "ToolsetRegistry.EditorAppToolset.SelectActors"
PROGRAMMATIC_EXECUTE_TOOL = f"{PROGRAMMATIC_TOOLSET_PREFIX}.Execute"
PROGRAMMATIC_SCENE_ITERATION_REVIEW = "programmatic_scene_iteration_review"
PCG_SPAWN_GRAPH_TOOL = f"{PCG_TOOLSET_PREFIX}.SpawnGraphInstance"
PCG_EXECUTE_GRAPH_TOOL = f"{PCG_TOOLSET_PREFIX}.ExecuteGraphInstance"
OBJECT_GET_PROPERTIES_TOOL = f"{OBJECT_TOOLS_PREFIX}.get_properties"
OBJECT_SET_PROPERTIES_TOOL = f"{OBJECT_TOOLS_PREFIX}.set_properties"
CAMERA_ACTOR_CLASS = "/Script/Engine.CameraActor"
KEY_LIGHT_ACTOR_CLASS = "/Script/Engine.PointLight"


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
            *(
                _simple_vp_scene_actor_operations(
                    shot_id=shot_id,
                    write_scope=write_scope,
                    niagara_path=niagara_path,
                    planned_placements=_planned_placements(
                        placements,
                        placement_positions,
                    ),
                    anchor=_anchor_location(shot_spec),
                    use_real_assets=str(
                        shot_spec.get("asset_mode") or "blockout"
                    ).strip().lower()
                    == "real",
                )
                if include_standard_chain
                else []
            ),
            *(
                [_clear_editor_selection_operation()]
                if include_standard_chain
                else []
            ),
            *(
                _simple_vp_screenshot_operations(anchor=_anchor_location(shot_spec))
                if include_standard_chain
                else [_capture_editor_screenshot_operation(anchor=_anchor_location(shot_spec))]
            ),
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


REAL_CASTLE_ENTRY = "real.scene.white_castle"
REAL_HERO_ENTRY = "real.hero.garret_celshade"


def _simple_vp_real_assets_operations(
    *,
    shot_id: str,
    write_scope: str,
    niagara_path: str,
    planned_placements: list[dict[str, Any]],
    anchor: dict[str, float],
) -> list[dict[str, Any]]:
    """Real-asset mode: keep the full V1 chain but replace blockout proxies.

    Strategy: run the canonical blockout scene-actor operations unchanged
    (so camera, three-point lighting, sequencer, screenshots are preserved)
    then strip the 13 blockout stage_*/hero_* add operations and prepend two
    real Fab assets. Anything that does not depend on the blockout proxies
    (camera, lights, sequencer, screenshots, ink impact) is preserved.
    """
    blockout_ops = _simple_vp_scene_actor_operations(
        shot_id=shot_id,
        write_scope=write_scope,
        niagara_path=niagara_path,
        planned_placements=planned_placements,
        anchor=anchor,
        use_real_assets=False,
    )
    slug = _slug(shot_id)
    scene_label = f"{ACTOR_PREFIX}{slug}_WhiteCastle"
    hero_label = f"{ACTOR_PREFIX}{slug}_GarretCelShade"
    hero_offset = _offset_location(anchor, y=80.0, z=10.0)
    real_ops = [
        _add_asset_actor_operation(
            kind="add_white_castle_to_scene",
            name=scene_label,
            xform={
                "location": _offset_location(anchor),
                "rotation": _rotator(),
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            write_scope=write_scope,
            registry_entry_id=REAL_CASTLE_ENTRY,
        ),
        _add_asset_actor_operation(
            kind="add_garret_celshade_to_scene",
            name=hero_label,
            xform={
                "location": hero_offset,
                "rotation": _rotator(yaw=180.0),
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            write_scope=write_scope,
            registry_entry_id=REAL_HERO_ENTRY,
        ),
    ]
    strip_prefixes = (
        "add_stage_floor",
        "add_stage_riser",
        "add_stage_backdrop",
        "add_stage_header",
        "add_stage_left_wing",
        "add_stage_right_wing",
        "add_stage_left_column",
        "add_stage_right_column",
        "add_hero_plinth",
        "add_hero_body",
        "add_hero_head",
        "add_hero_left_arm",
        "add_hero_right_arm",
        "add_hero_focus_prop",
    )
    kept = [
        op
        for op in blockout_ops
        if not any(op["kind"].startswith(p) for p in strip_prefixes)
    ]
    return [*real_ops, *kept]


def _simple_vp_scene_actor_operations(
    *,
    shot_id: str,
    write_scope: str,
    niagara_path: str,
    planned_placements: list[dict[str, Any]],
    anchor: dict[str, float],
    use_real_assets: bool = False,
) -> list[dict[str, Any]]:
    if use_real_assets:
        return _simple_vp_real_assets_operations(
            shot_id=shot_id,
            write_scope=write_scope,
            niagara_path=niagara_path,
            planned_placements=planned_placements,
            anchor=anchor,
        )
    slug = _slug(shot_id)
    stage_floor_name = f"{ACTOR_PREFIX}{slug}_StageFloor"
    stage_riser_name = f"{ACTOR_PREFIX}{slug}_StageRiser"
    stage_backdrop_name = f"{ACTOR_PREFIX}{slug}_Backdrop"
    stage_header_name = f"{ACTOR_PREFIX}{slug}_StageHeader"
    stage_left_wing_name = f"{ACTOR_PREFIX}{slug}_LeftWing"
    stage_right_wing_name = f"{ACTOR_PREFIX}{slug}_RightWing"
    stage_left_column_name = f"{ACTOR_PREFIX}{slug}_LeftColumn"
    stage_right_column_name = f"{ACTOR_PREFIX}{slug}_RightColumn"
    hero_plinth_name = f"{ACTOR_PREFIX}{slug}_HeroPlinth"
    hero_body_name = f"{ACTOR_PREFIX}{slug}_HeroBody"
    hero_head_name = f"{ACTOR_PREFIX}{slug}_HeroHead"
    hero_left_arm_name = f"{ACTOR_PREFIX}{slug}_HeroLeftArm"
    hero_right_arm_name = f"{ACTOR_PREFIX}{slug}_HeroRightArm"
    hero_prop_name = f"{ACTOR_PREFIX}{slug}_HeroFocusProp"
    fx_name = f"{ACTOR_PREFIX}{slug}_InkImpact"
    fx_left_name = f"{ACTOR_PREFIX}{slug}_InkImpactLeft"
    fx_right_name = f"{ACTOR_PREFIX}{slug}_InkImpactRight"
    fx_shard_a_name = f"{ACTOR_PREFIX}{slug}_InkShardA"
    fx_shard_b_name = f"{ACTOR_PREFIX}{slug}_InkShardB"
    fx_shard_c_name = f"{ACTOR_PREFIX}{slug}_InkShardC"
    fx_shard_d_name = f"{ACTOR_PREFIX}{slug}_InkShardD"
    camera_name = f"{ACTOR_PREFIX}{slug}_Camera"
    light_name = f"{ACTOR_PREFIX}{slug}_KeyLight"
    fill_light_name = f"{ACTOR_PREFIX}{slug}_FillLight"
    rim_light_name = f"{ACTOR_PREFIX}{slug}_RimLight"
    fx_location = _first_placement_location(planned_placements, anchor)

    return [
        _add_asset_actor_operation(
            kind="add_stage_floor_to_scene",
            registry_entry_id="blockout.stage.cube",
            name=stage_floor_name,
            xform={
                "location": _offset_location(anchor, z=-8.0),
                "rotation": _rotator(),
                "scale": {"x": 7.2, "y": 5.6, "z": 0.08},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_stage_riser_to_scene",
            registry_entry_id="blockout.stage.cube",
            name=stage_riser_name,
            xform={
                "location": _offset_location(anchor, y=35.0, z=22.0),
                "rotation": _rotator(),
                "scale": {"x": 2.8, "y": 1.3, "z": 0.22},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_stage_backdrop_to_scene",
            registry_entry_id="blockout.stage.cube",
            name=stage_backdrop_name,
            xform={
                "location": _offset_location(anchor, y=300.0, z=160.0),
                "rotation": _rotator(),
                "scale": {"x": 5.6, "y": 0.10, "z": 2.2},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_stage_header_to_scene",
            registry_entry_id="blockout.stage.cube",
            name=stage_header_name,
            xform={
                "location": _offset_location(anchor, y=278.0, z=302.0),
                "rotation": _rotator(),
                "scale": {"x": 5.4, "y": 0.14, "z": 0.22},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_stage_left_wing_to_scene",
            registry_entry_id="blockout.stage.cube",
            name=stage_left_wing_name,
            xform={
                "location": _offset_location(anchor, x=-310.0, y=190.0, z=120.0),
                "rotation": _rotator(yaw=8.0),
                "scale": {"x": 0.16, "y": 2.1, "z": 2.4},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_stage_right_wing_to_scene",
            registry_entry_id="blockout.stage.cube",
            name=stage_right_wing_name,
            xform={
                "location": _offset_location(anchor, x=310.0, y=190.0, z=120.0),
                "rotation": _rotator(yaw=-8.0),
                "scale": {"x": 0.16, "y": 2.1, "z": 2.4},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_stage_left_column_to_scene",
            registry_entry_id="blockout.stage.cylinder",
            name=stage_left_column_name,
            xform={
                "location": _offset_location(anchor, x=-245.0, y=225.0, z=132.0),
                "rotation": _rotator(),
                "scale": {"x": 0.18, "y": 0.18, "z": 2.65},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_stage_right_column_to_scene",
            registry_entry_id="blockout.stage.cylinder",
            name=stage_right_column_name,
            xform={
                "location": _offset_location(anchor, x=245.0, y=225.0, z=132.0),
                "rotation": _rotator(),
                "scale": {"x": 0.18, "y": 0.18, "z": 2.65},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_hero_plinth_to_scene",
            registry_entry_id="blockout.hero.cylinder",
            name=hero_plinth_name,
            xform={
                "location": _offset_location(anchor, y=-28.0, z=8.0),
                "rotation": _rotator(),
                "scale": {"x": 1.30, "y": 0.80, "z": 0.10},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_hero_body_to_scene",
            registry_entry_id="blockout.hero.cylinder",
            name=hero_body_name,
            xform={
                "location": _offset_location(anchor, y=-18.0, z=108.0),
                "rotation": _rotator(),
                "scale": {"x": 0.48, "y": 0.34, "z": 1.28},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_hero_head_to_scene",
            registry_entry_id="blockout.hero.sphere",
            name=hero_head_name,
            xform={
                "location": _offset_location(anchor, y=-20.0, z=236.0),
                "rotation": _rotator(),
                "scale": {"x": 0.46, "y": 0.46, "z": 0.46},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_hero_left_arm_to_scene",
            registry_entry_id="blockout.hero.cube",
            name=hero_left_arm_name,
            xform={
                "location": _offset_location(anchor, x=-70.0, y=-24.0, z=150.0),
                "rotation": _rotator(roll=-8.0),
                "scale": {"x": 0.52, "y": 0.16, "z": 0.16},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_hero_right_arm_to_scene",
            registry_entry_id="blockout.hero.cube",
            name=hero_right_arm_name,
            xform={
                "location": _offset_location(anchor, x=70.0, y=-24.0, z=150.0),
                "rotation": _rotator(roll=8.0),
                "scale": {"x": 0.52, "y": 0.16, "z": 0.16},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_hero_focus_prop_to_scene",
            registry_entry_id="blockout.hero.cube",
            name=hero_prop_name,
            xform={
                "location": _offset_location(anchor, y=-96.0, z=90.0),
                "rotation": _rotator(yaw=38.0, roll=24.0),
                "scale": {"x": 0.20, "y": 0.14, "z": 0.95},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_ink_impact_to_scene",
            asset_path=niagara_path,
            name=fx_name,
            xform={
                "location": _offset_location(fx_location, y=-86.0, z=138.0),
                "rotation": _rotator(yaw=35.0),
                "scale": {"x": 1.80, "y": 1.80, "z": 1.80},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_ink_impact_left_to_scene",
            asset_path=niagara_path,
            name=fx_left_name,
            xform={
                "location": _offset_location(anchor, x=-140.0, y=-125.0, z=120.0),
                "rotation": _rotator(yaw=-30.0),
                "scale": {"x": 1.25, "y": 1.25, "z": 1.25},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_ink_impact_right_to_scene",
            asset_path=niagara_path,
            name=fx_right_name,
            xform={
                "location": _offset_location(anchor, x=140.0, y=-125.0, z=120.0),
                "rotation": _rotator(yaw=75.0),
                "scale": {"x": 1.25, "y": 1.25, "z": 1.25},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_ink_shard_a_to_scene",
            registry_entry_id="blockout.fx.cone",
            name=fx_shard_a_name,
            xform={
                "location": _offset_location(anchor, x=-70.0, y=-96.0, z=125.0),
                "rotation": _rotator(pitch=34.0, yaw=-25.0, roll=18.0),
                "scale": {"x": 0.18, "y": 0.18, "z": 0.70},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_ink_shard_b_to_scene",
            registry_entry_id="blockout.fx.cone",
            name=fx_shard_b_name,
            xform={
                "location": _offset_location(anchor, x=78.0, y=-106.0, z=155.0),
                "rotation": _rotator(pitch=-22.0, yaw=56.0, roll=-14.0),
                "scale": {"x": 0.16, "y": 0.16, "z": 0.58},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_ink_shard_c_to_scene",
            registry_entry_id="blockout.fx.cone",
            name=fx_shard_c_name,
            xform={
                "location": _offset_location(anchor, y=-155.0, z=82.0),
                "rotation": _rotator(pitch=70.0, yaw=20.0, roll=42.0),
                "scale": {"x": 0.20, "y": 0.20, "z": 0.50},
            },
            write_scope=write_scope,
        ),
        _add_asset_actor_operation(
            kind="add_ink_shard_d_to_scene",
            registry_entry_id="blockout.fx.cone",
            name=fx_shard_d_name,
            xform={
                "location": _offset_location(anchor, x=130.0, y=-55.0, z=110.0),
                "rotation": _rotator(pitch=18.0, yaw=110.0, roll=-35.0),
                "scale": {"x": 0.12, "y": 0.12, "z": 0.42},
            },
            write_scope=write_scope,
        ),
        _add_class_actor_operation(
            kind="add_push_in_camera_to_scene",
            actor_type=CAMERA_ACTOR_CLASS,
            name=camera_name,
            xform={
                "location": _offset_location(anchor, x=-940.0, y=-820.0, z=450.0),
                "rotation": _rotator(pitch=-16.0, yaw=38.0),
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            write_scope=write_scope,
        ),
        _add_class_actor_operation(
            kind="add_key_light_to_scene",
            actor_type=KEY_LIGHT_ACTOR_CLASS,
            name=light_name,
            xform={
                "location": _offset_location(anchor, x=-900.0, y=-900.0, z=720.0),
                "rotation": _rotator(pitch=-35.0, yaw=38.0),
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            write_scope=write_scope,
        ),
        *_point_light_component_operations(
            actor_label=light_name,
            kind_prefix="key_light",
            write_scope=write_scope,
            numeric_values={
                "intensity": 18000.0,
                "attenuationRadius": 850.0,
                "sourceRadius": 80.0,
            },
            color={"r": 1.0, "g": 0.86, "b": 0.68, "a": 1.0},
        ),
        _add_class_actor_operation(
            kind="add_fill_light_to_scene",
            actor_type=KEY_LIGHT_ACTOR_CLASS,
            name=fill_light_name,
            xform={
                "location": _offset_location(anchor, x=820.0, y=-920.0, z=560.0),
                "rotation": _rotator(pitch=-24.0, yaw=-30.0),
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            write_scope=write_scope,
        ),
        *_point_light_component_operations(
            actor_label=fill_light_name,
            kind_prefix="fill_light",
            write_scope=write_scope,
            numeric_values={
                "intensity": 4500.0,
                "attenuationRadius": 900.0,
                "sourceRadius": 120.0,
            },
            color={"r": 0.62, "g": 0.72, "b": 1.0, "a": 1.0},
        ),
        _add_class_actor_operation(
            kind="add_rim_light_to_scene",
            actor_type=KEY_LIGHT_ACTOR_CLASS,
            name=rim_light_name,
            xform={
                "location": _offset_location(anchor, x=900.0, y=760.0, z=760.0),
                "rotation": _rotator(pitch=-34.0, yaw=180.0),
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            write_scope=write_scope,
        ),
        *_point_light_component_operations(
            actor_label=rim_light_name,
            kind_prefix="rim_light",
            write_scope=write_scope,
            numeric_values={
                "intensity": 12000.0,
                "attenuationRadius": 700.0,
                "sourceRadius": 60.0,
            },
            color={"r": 0.72, "g": 0.95, "b": 1.0, "a": 1.0},
        ),
    ]


def _point_light_component_operations(
    *,
    actor_label: str,
    kind_prefix: str,
    write_scope: str,
    numeric_values: dict[str, float],
    color: dict[str, float],
) -> list[dict[str, Any]]:
    return [
        _resolve_light_component_operation(
            kind=f"resolve_{kind_prefix}_component",
            actor_label=actor_label,
        ),
        _configure_light_component_operation(
            kind=f"configure_{kind_prefix}_component_core",
            actor_label=actor_label,
            values=numeric_values,
            write_scope=write_scope,
        ),
        _configure_light_component_operation(
            kind=f"configure_{kind_prefix}_component_color",
            actor_label=actor_label,
            values={"lightColor": color},
            write_scope=write_scope,
        ),
    ]


def _resolve_light_component_operation(
    *,
    kind: str,
    actor_label: str,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "tool": OBJECT_GET_PROPERTIES_TOOL,
        "arguments": {
            "instance": {"actorLabel": actor_label},
            "properties": ["pointLightComponent"],
        },
    }


def _configure_light_component_operation(
    *,
    kind: str,
    actor_label: str,
    values: dict[str, Any],
    write_scope: str,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "tool": OBJECT_SET_PROPERTIES_TOOL,
        "arguments": {
            "instance": {
                "componentFromActorLabel": actor_label,
                "componentProperty": "pointLightComponent",
            },
            "values": json.dumps(
                values,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ),
        },
        "write_path": write_scope,
    }


def _add_asset_actor_operation(
    *,
    kind: str,
    name: str,
    xform: dict[str, Any],
    write_scope: str,
    asset_path: str | None = None,
    registry_entry_id: str | None = None,
) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    if registry_entry_id is not None:
        entry = resolve_asset_entry(registry_entry_id)
        resolved_asset_path = entry.asset_path
        metadata = operation_asset_metadata(entry)
    elif asset_path is not None:
        resolved_asset_path = asset_path
    else:
        raise ValueError("asset_path or registry_entry_id is required")

    operation = {
        "kind": kind,
        "tool": SCENE_ADD_FROM_ASSET_TOOL,
        "arguments": {
            "asset_path": resolved_asset_path,
            "name": name,
            "xform": xform,
            "snap_to_ground": False,
        },
        "write_path": write_scope,
        "captures_actor_ref": True,
        "actor_label": name,
    }
    operation.update(metadata)
    return operation


def _add_class_actor_operation(
    *,
    kind: str,
    actor_type: str,
    name: str,
    xform: dict[str, Any],
    write_scope: str,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "tool": SCENE_ADD_FROM_CLASS_TOOL,
        "arguments": {
            "actor_type": {"refPath": actor_type},
            "name": name,
            "xform": xform,
            "snap_to_ground": False,
        },
        "write_path": write_scope,
        "captures_actor_ref": True,
        "actor_label": name,
    }


def _anchor_location(shot_spec: dict[str, Any]) -> dict[str, float]:
    anchor = shot_spec.get("anchor")
    if isinstance(anchor, dict):
        return {
            "x": float(anchor.get("x", 0.0)),
            "y": float(anchor.get("y", 0.0)),
            "z": float(anchor.get("z", 0.0)),
        }
    if isinstance(anchor, list | tuple) and len(anchor) == 3:
        return {
            "x": float(anchor[0]),
            "y": float(anchor[1]),
            "z": float(anchor[2]),
        }
    return {"x": 0.0, "y": 0.0, "z": 0.0}


def _first_placement_location(
    planned_placements: list[dict[str, Any]],
    anchor: dict[str, float],
) -> dict[str, float]:
    for placement in planned_placements:
        location = placement.get("location")
        if isinstance(location, dict):
            return {
                "x": float(location.get("x", anchor["x"] + 120.0)),
                "y": float(location.get("y", anchor["y"])),
                "z": float(location.get("z", anchor["z"])),
            }
    return _offset_location(anchor, x=120.0)


def _offset_location(
    location: dict[str, float],
    *,
    x: float = 0.0,
    y: float = 0.0,
    z: float = 0.0,
) -> dict[str, float]:
    return {
        "x": float(location["x"]) + x,
        "y": float(location["y"]) + y,
        "z": float(location["z"]) + z,
    }


def _rotator(
    *,
    pitch: float = 0.0,
    yaw: float = 0.0,
    roll: float = 0.0,
) -> dict[str, float]:
    return {
        "pitch": float(pitch),
        "yaw": float(yaw),
        "roll": float(roll),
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


def _capture_editor_screenshot_operation(
    *,
    anchor: dict[str, float] | None = None,
    kind: str = "capture_editor_screenshot",
    screenshot_name: str | None = None,
    max_label_distance: int = 0,
    max_labels: int = 0,
) -> dict[str, Any]:
    capture_anchor = anchor or {"x": 0.0, "y": 0.0, "z": 0.0}
    operation = {
        "kind": kind,
        "tool": CAPTURE_VIEWPORT_TOOL,
        "arguments": {
            "captureTransform": {
                "location": _offset_location(
                    capture_anchor,
                    x=-380.0,
                    y=-430.0,
                    z=235.0,
                ),
                "rotation": {"pitch": -20.0, "yaw": 43.0, "roll": 0.0},
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            "annotations": {
                "gridSpacing": 0,
                "gridExtent": 0,
                "gridHeight": 0,
                "maxLabelDistance": max_label_distance,
                "classFilter": {"refPath": "/Script/Engine.Actor"},
                "maxLabels": max_labels,
            },
            "bShowUI": False,
        },
        "screenshot": True,
    }
    if screenshot_name is not None:
        operation["screenshot_name"] = screenshot_name
    return operation


def _simple_vp_screenshot_operations(
    *,
    anchor: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    return [
        _capture_editor_screenshot_operation(
            anchor=anchor,
            kind="capture_composition_clean_screenshot",
            screenshot_name="composition-clean",
        ),
        _capture_editor_screenshot_operation(
            anchor=anchor,
            kind="capture_composition_label_screenshot",
            screenshot_name="composition-labels",
            max_label_distance=2600,
            max_labels=8,
        ),
    ]


def _clear_editor_selection_operation() -> dict[str, Any]:
    return {
        "kind": "clear_editor_selection",
        "tool": CLEAR_EDITOR_SELECTION_TOOL,
        "arguments": {"actors": []},
    }


def _assert_no_absolute_positions(placements: list[dict[str, Any]]) -> None:
    for placement in placements:
        if "position" in placement:
            raise ValueError(
                "ShotSpec placements must not include absolute world position"
            )
