"""Controlled dry-run/execute driver for Amara operation plans."""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from dataclasses import asdict
from pathlib import Path
from typing import Any

from amara_local.assets.primitives import asset_primitive_execute_blockers
from amara_local.backends.types import ToolSafetyClass, classify_tool
from amara_local.config import ACTOR_PREFIX, WRITE_SCOPE
from amara_local.light_components import (
    LIGHT_COMPONENT_PROPERTY,
    LIGHT_COMPONENT_VALUE_KEYS,
)
from amara_local.manifest import RunManifest
from amara_local.mcp_client import (
    OBJECT_TOOLS_PREFIX,
    TOP_LEVEL_TOOL_NAMES,
    assert_programmatic_toolset_payload_is_strict_dict_compatible,
    canonical_tool_name,
    pcg_json_params_policy_errors,
    scene_iteration_programmatic_operation_policy_errors,
)
from amara_local.safety import assert_not_protected, assert_plan_safe, assert_write_scope
from amara_local.vp_completion import BASICSHAPES_ASSETS


DELETE_ASSET_TOOL = "toolset_registry.toolsets.core.asset.AssetTools.delete"
DELETE_ACTOR_TOOL = "toolset_registry.toolsets.core.scene.SceneTools.remove_from_scene"
PROGRAMMATIC_EXECUTE_TOOL = "ProgrammaticToolset.ProgrammaticToolset.Execute"
PROGRAMMATIC_SCENE_ITERATION_REVIEW = "programmatic_scene_iteration_review"
PCG_SPAWN_GRAPH_TOOL = "PCGToolset.PCGToolset.SpawnGraphInstance"
PCG_EXECUTE_GRAPH_TOOL = "PCGToolset.PCGToolset.ExecuteGraphInstance"
NIAGARA_CREATE_SYSTEM_TOOL = "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem"
NIAGARA_GET_SYSTEM_DATA_TOOL = "NiagaraToolsets.NiagaraToolset_System.GetSystemData"
NIAGARA_SET_SYSTEM_DATA_TOOL = "NiagaraToolsets.NiagaraToolset_System.SetSystemData"
SEQUENCER_CREATE_SEQUENCE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.create_level_sequence"
)
SEQUENCER_OPEN_SEQUENCE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.open_sequence"
)
SEQUENCER_SET_DISPLAY_RATE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_display_rate"
)
SEQUENCER_SET_PLAYBACK_RANGE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_playback_range"
)
SEQUENCER_SET_WORK_RANGE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_work_range"
)
SEQUENCER_ADD_ACTORS_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.add_actors"
)
SEQUENCER_ADD_TRACK_TO_BINDING_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.add_track_to_binding"
)
SEQUENCER_ADD_SECTION_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.add_section"
)
SEQUENCER_SET_SECTION_RANGE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_section_range"
)
SEQUENCER_SET_SECTION_ANIMATION_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_section_animation"
)
SCENE_ADD_FROM_ASSET_TOOL = (
    "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
)
SCENE_ADD_FROM_CLASS_TOOL = (
    "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class"
)
CAPTURE_EDITOR_IMAGE_TOOL = "ToolsetRegistry.EditorAppToolset.CaptureEditorImage"
OBJECT_GET_PROPERTIES_TOOL = f"{OBJECT_TOOLS_PREFIX}.get_properties"
OBJECT_SET_PROPERTIES_TOOL = f"{OBJECT_TOOLS_PREFIX}.set_properties"
LIGHTING_ENVIRONMENT_CONFIGURE_COMPONENT_PROPERTIES = {
    "configure_post_process_volume_settings": "settings",
    "configure_skylight_intensity": "lightComponent",
    "configure_exp_height_fog_density": "component",
}
LIGHTING_ENVIRONMENT_ACTOR_REF_PROPERTIES = frozenset({"settings"})
LIGHTING_ENVIRONMENT_VALUE_KEYS = {
    "configure_post_process_volume_settings": frozenset(
        {"bUnbound", "blendWeight", "settings"}
    ),
    "configure_skylight_intensity": frozenset({"intensity", "sourceType"}),
    "configure_exp_height_fog_density": frozenset(
        {"fogDensity", "fogHeightFalloff", "startDistance"}
    ),
}
POST_PROCESS_SETTINGS_VALUE_KEYS = frozenset(
    {
        "bOverride_AutoExposureMethod",
        "AutoExposureMethod",
        "bOverride_AutoExposureBias",
        "AutoExposureBias",
        "bOverride_WhiteTemp",
        "WhiteTemp",
        "bOverride_WhiteTint",
        "WhiteTint",
        "bOverride_BloomIntensity",
        "BloomIntensity",
        "bOverride_BloomThreshold",
        "BloomThreshold",
        "bOverride_SceneColorTint",
        "SceneColorTint",
    }
)
ALLOWED_SCENE_SOURCE_ASSET_PREFIXES = (
    "/Game/MWLandscapeAutoMaterial/",
    "/Game/Dark_Knight/",
)
JSON_SCHEMA_TYPES = {
    "array",
    "boolean",
    "integer",
    "null",
    "number",
    "object",
    "string",
}
UE58_TOOL_SEARCH_REQUIRED_META_TOOLS = frozenset(
    {"list_toolsets", "describe_toolset", "call_tool"}
)


def run_operation_plan(
    plan: dict[str, Any],
    output_root: str | Path,
    trace_id: str,
    execute: bool = False,
    mcp_client: Any = None,
    screenshots: list[str] | None = None,
    backend_preview: dict[str, Any] | None = None,
) -> dict[str, Any]:
    assert_plan_safe(plan)

    root = Path(output_root)
    trace_dir = root / trace_id
    trace_dir.mkdir(parents=True, exist_ok=True)
    plan_path = trace_dir / "plan.json"
    report_path = trace_dir / "report.json"
    manifest_path = trace_dir / "manifest.json"

    _write_json(plan_path, plan)

    mode = "execute" if execute else "dry_run"
    tool_calls: list[dict[str, Any]] = []
    blockers: list[str] = []
    blocker_path: Path | None = None
    approval_request: dict[str, Any] | None = None
    approval_request_path: Path | None = None
    approval_request_markdown_path: Path | None = None
    captured_screenshots: list[str] = []
    captured_new_actors: list[dict[str, str]] = []
    mcp_tool_preflight = _mcp_tool_preflight_skipped(
        plan,
        reason="dry_run does not query live MCP tools/list",
    )

    if execute:
        mcp_tool_preflight = _mcp_tool_preflight_skipped(
            plan,
            reason="execute blocked before tools/list preflight",
        )
        blockers.extend(_preflight_execute_blockers(plan, mcp_client))
        if not blockers:
            tool_calls, blockers = _load_recommended_toolsets(mcp_client)
        if not blockers:
            mcp_tool_preflight, tool_preflight_blockers = (
                _preflight_available_tools(plan, mcp_client)
            )
            blockers.extend(tool_preflight_blockers)
        if not blockers:
            (
                operation_tool_calls,
                blockers,
                captured_screenshots,
                captured_new_actors,
            ) = _execute_operations(
                plan,
                mcp_client,
                trace_dir,
            )
            tool_calls.extend(operation_tool_calls)
        if blockers:
            approval_request = _dangerous_tool_approval_request(
                plan=plan,
                trace_id=trace_id,
                blockers=blockers,
            )
            if approval_request is not None:
                approval_request_path = _write_approval_request_json(
                    trace_dir=trace_dir,
                    approval_request=approval_request,
                )
                approval_request_markdown_path = _write_approval_request_markdown(
                    trace_dir=trace_dir,
                    approval_request=approval_request,
                )
            blocker_path = _write_blocker_report(
                root=root,
                trace_id=trace_id,
                blockers=blockers,
                tool_calls=tool_calls,
                approval_request_path=approval_request_path,
            )

    rollback = _merge_captured_new_actors(
        _plan_rollback(plan),
        captured_new_actors if execute else [],
    )
    manifest = RunManifest(
        trace_id=trace_id,
        mode=mode,
        shot_id=str(plan.get("shot_id", "")),
        plan_path=str(plan_path),
        tool_calls=tool_calls,
        writes=list(plan.get("writes") or []),
        screenshots=[*(screenshots or []), *captured_screenshots],
        rollback=rollback,
        blockers=blockers,
        human_review=list(plan.get("requires_human_review") or []),
    )
    manifest.to_json(manifest_path)

    report = {
        "trace_id": trace_id,
        "status": _status(execute=execute, blockers=blockers),
        "execute": execute,
        "plan_path": str(plan_path),
        "manifest_path": str(manifest_path),
        "blocker_path": str(blocker_path) if blocker_path is not None else None,
        "planned_writes": list(plan.get("writes") or []),
        "screenshots": list(manifest.screenshots),
        "operations": list(plan.get("operations") or []),
        "tool_calls": tool_calls,
        "blockers": blockers,
        "mcp_tool_preflight": mcp_tool_preflight,
        "manifest": asdict(manifest),
    }
    if backend_preview is not None:
        report["backend_preview"] = backend_preview
    if approval_request is not None:
        report["approval_request"] = approval_request
        report["approval_request_path"] = str(approval_request_path)
        report["approval_request_markdown_path"] = str(
            approval_request_markdown_path
        )
    _write_json(report_path, report)
    return report


def build_rollback_plan(manifest: RunManifest | dict[str, Any]) -> dict[str, Any]:
    rollback = _manifest_field(manifest, "rollback", default={})
    assets = _dedupe_strings(rollback.get("assets") or [])
    actors = _dedupe_draft_actor_refs(rollback.get("new_actors") or [])
    operations = [
        *[_delete_draft_actor_operation(actor_ref) for actor_ref in actors],
        *[_delete_draft_asset_operation(path) for path in assets],
    ]
    plan = {
        "plan_type": "amara_local.rollback_plan",
        "mode": "dry_run",
        "shot_id": f"rollback:{_manifest_field(manifest, 'shot_id', default='')}",
        "writes": [
            {"path": path, "asserted_scope": True}
            for path in assets
        ],
        "operations": operations,
        "rollback": {
            "new_actors": [],
            "assets": [],
            "transform_snapshots": [],
        },
        "requires_human_review": [],
        "source_trace_id": _manifest_field(manifest, "trace_id", default=""),
    }
    assert_plan_safe(plan)
    return plan


def _preflight_execute_blockers(
    plan: dict[str, Any],
    mcp_client: Any,
) -> list[str]:
    blockers: list[str] = []
    if mcp_client is None:
        blockers.append("MCP client is required for execute")
    scene_iteration_blockers = _scene_iteration_execute_blockers(plan)
    blockers.extend(scene_iteration_blockers)
    blockers.extend(asset_primitive_execute_blockers(plan.get("asset_primitives") or []))
    blockout_blockers = _blockout_in_final_stage_blockers(plan)
    blockers.extend(blockout_blockers)
    if scene_iteration_blockers or blockout_blockers:
        return blockers
    light_component_blockers = _light_component_operation_blockers(plan)
    blockers.extend(light_component_blockers)
    if light_component_blockers:
        return blockers
    lighting_environment_blockers = _lighting_environment_operation_blockers(plan)
    blockers.extend(lighting_environment_blockers)
    if lighting_environment_blockers:
        return blockers

    for operation in plan.get("operations") or []:
        tool = operation.get("tool")
        arguments = operation.get("arguments")
        operation_name = operation.get("kind", "<unknown>")
        if not tool or not isinstance(arguments, dict):
            blockers.append(
                f"Operation '{operation_name}' has no MCP tool binding"
            )
            continue

        safety_class = classify_tool(str(tool))
        if safety_class == ToolSafetyClass.UNKNOWN:
            blockers.append(
                f"Operation '{operation_name}' uses unknown safety class for tool "
                f"'{tool}'"
            )
        elif safety_class == ToolSafetyClass.ESCAPE_HATCH:
            blockers.append(
                f"Operation '{operation_name}' uses escape_hatch tool '{tool}' "
                "and cannot execute automatically"
            )
        elif safety_class == ToolSafetyClass.DESTRUCTIVE and not (
            _is_controlled_rollback_delete(plan, operation)
        ):
            blockers.append(
                f"Operation '{operation_name}' uses destructive tool '{tool}' "
                "and cannot execute automatically"
            )
    return blockers


def _blockout_in_final_stage_blockers(plan: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    for operation in plan.get("operations") or []:
        if not isinstance(operation, dict):
            continue
        kind = operation.get("kind")
        if not isinstance(kind, str) or not kind.startswith(
            ("add_stage_", "add_hero_", "add_ink_shard_", "add_ink_impact_"),
        ):
            continue
        arguments = operation.get("arguments")
        asset_path = arguments.get("asset_path") if isinstance(arguments, dict) else None
        if asset_path not in BASICSHAPES_ASSETS:
            continue
        # Explicit blockout metadata is the only way to pass through. A
        # `reserved` registry entry is neither blockout nor a wired real
        # asset, so a reserved BasicShapes reference in final-stage is
        # still a misuse and must be blocked (T1 review MAJOR M1 + M2).
        if operation.get("asset_source") == "blockout" or operation.get("is_blockout") is True:
            continue
        blockers.append(
            f"Operation '{kind}' uses final-stage BasicShapes asset '{asset_path}' "
            "without explicit blockout metadata"
        )
    return blockers


def _scene_iteration_execute_blockers(plan: dict[str, Any]) -> list[str]:
    if "scene_iteration" not in plan:
        return []
    scene_iteration = plan.get("scene_iteration")
    if not isinstance(scene_iteration, dict):
        return ["scene_iteration field must be a dict"]
    raw_operations = plan.get("operations")
    if "operations" in plan and not isinstance(raw_operations, list):
        return ["scene_iteration operations field must be a list"]
    operations = raw_operations or []
    operation_kinds = {
        str(operation.get("kind"))
        for operation in operations
        if isinstance(operation, dict) and operation.get("kind")
    }
    blockers: list[str] = []
    if "programmatic_batch" not in scene_iteration and "pcg" not in scene_iteration:
        blockers.append("scene_iteration must include programmatic_batch or pcg")
    if (
        "include_standard_chain" in scene_iteration
        and not isinstance(scene_iteration.get("include_standard_chain"), bool)
    ):
        blockers.append("scene_iteration.include_standard_chain must be a bool")
    programmatic_batch = scene_iteration.get("programmatic_batch")
    if "programmatic_batch" in scene_iteration and not isinstance(
        programmatic_batch,
        dict,
    ):
        blockers.append("scene_iteration.programmatic_batch must be a dict")
    elif isinstance(programmatic_batch, dict):
        blockers.extend(
            _scene_iteration_programmatic_execute_blockers(
                plan,
                scene_iteration,
                programmatic_batch,
                operation_kinds,
            )
        )
    pcg = scene_iteration.get("pcg")
    if "pcg" in scene_iteration and not isinstance(pcg, dict):
        blockers.append("scene_iteration.pcg must be a dict")
        return blockers
    if not isinstance(pcg, dict):
        return blockers

    if "spawn_pcg_graph_instance" not in operation_kinds:
        blockers.append(
            "scene_iteration.pcg requires spawn_pcg_graph_instance operation"
        )
    elif _operation_kind_count(operations, "spawn_pcg_graph_instance") != 1:
        blockers.append(
            "scene_iteration.pcg requires exactly one "
            "spawn_pcg_graph_instance operation"
        )
    if "execute_pcg_graph_instance" not in operation_kinds:
        blockers.append(
            "scene_iteration.pcg requires execute_pcg_graph_instance operation"
        )
    elif _operation_kind_count(operations, "execute_pcg_graph_instance") != 1:
        blockers.append(
            "scene_iteration.pcg requires exactly one "
            "execute_pcg_graph_instance operation"
        )
    pcg = scene_iteration["pcg"]
    blockers.extend(_scene_iteration_pcg_metadata_execute_blockers(pcg))
    expected_volume_ref = _scene_iteration_pcg_volume_ref(pcg)
    if "rollback" in plan and not isinstance(plan.get("rollback"), dict):
        blockers.append("scene_iteration rollback field must be a dict")
    elif (
        isinstance(plan.get("rollback"), dict)
        and "new_actors" in plan["rollback"]
        and not isinstance(plan["rollback"].get("new_actors"), list)
    ):
        blockers.append("scene_iteration.pcg rollback.new_actors must be a list")
    elif expected_volume_ref is not None and not _rollback_includes_actor_ref(
        plan,
        expected_volume_ref,
    ):
        blockers.append(
            "scene_iteration.pcg rollback.new_actors must include "
            "scene_iteration.pcg.volume_ref"
        )
    spawn_operation = _operation_by_kind(plan, "spawn_pcg_graph_instance")
    if spawn_operation is not None:
        if spawn_operation.get("tool") != PCG_SPAWN_GRAPH_TOOL:
            blockers.append(
                "scene_iteration.pcg spawn operation tool must be "
                "PCGToolset.PCGToolset.SpawnGraphInstance"
            )
        if spawn_operation.get("write_path") != WRITE_SCOPE:
            blockers.append(
                "scene_iteration.pcg spawn_pcg_graph_instance write_path must be "
                f"{WRITE_SCOPE}"
            )
        spawn_arguments = spawn_operation.get("arguments")
        if not isinstance(spawn_arguments, dict):
            blockers.append("scene_iteration.pcg spawn operation arguments must be a dict")
        else:
            if spawn_arguments.get("graph") != pcg.get("graph"):
                blockers.append(
                    "scene_iteration.pcg spawn operation graph must match "
                    "scene_iteration.pcg.graph"
                )
            if spawn_arguments.get("name") != pcg.get("name"):
                blockers.append(
                    "scene_iteration.pcg spawn operation name must match "
                    "scene_iteration.pcg.name"
                )
            if spawn_arguments.get("transform") != pcg.get("transform"):
                blockers.append(
                    "scene_iteration.pcg spawn operation transform must match "
                    "scene_iteration.pcg.transform"
                )
            if (
                isinstance(pcg.get("json_params"), str)
                and spawn_arguments.get("jsonParams") != pcg.get("json_params")
            ):
                blockers.append(
                    "scene_iteration.pcg spawn operation jsonParams must match "
                    "scene_iteration.pcg.json_params"
                )
    execute_operation = _operation_by_kind(plan, "execute_pcg_graph_instance")
    if execute_operation is not None:
        if execute_operation.get("tool") != PCG_EXECUTE_GRAPH_TOOL:
            blockers.append(
                "scene_iteration.pcg execute operation tool must be "
                "PCGToolset.PCGToolset.ExecuteGraphInstance"
            )
        if execute_operation.get("write_path") != WRITE_SCOPE:
            blockers.append(
                "scene_iteration.pcg execute_pcg_graph_instance write_path must be "
                f"{WRITE_SCOPE}"
            )
        execute_arguments = execute_operation.get("arguments")
        if not isinstance(execute_arguments, dict):
            blockers.append(
                "scene_iteration.pcg execute operation arguments must be a dict"
            )
        else:
            if "pCGVolume" not in execute_arguments:
                blockers.append(
                    "scene_iteration.pcg execute operation requires pCGVolume"
                )
            elif (
                expected_volume_ref is not None
                and execute_arguments.get("pCGVolume") != expected_volume_ref
            ):
                blockers.append(
                    "scene_iteration.pcg execute operation pCGVolume must match "
                    "scene_iteration.pcg.volume_ref"
                )
    return blockers


def _scene_iteration_pcg_metadata_execute_blockers(pcg: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if not _pcg_graph_ref_uses_package_asset_name(pcg.get("graph")):
        blockers.append("scene_iteration pcg graph ref must use Package.AssetName")
    pcg_name = pcg.get("name")
    if not isinstance(pcg_name, str) or not pcg_name.strip():
        blockers.append("scene_iteration.pcg.name must be a non-empty string")
    elif not pcg_name.startswith(ACTOR_PREFIX):
        blockers.append(f"scene_iteration.pcg.name must start with {ACTOR_PREFIX}")
    transform = pcg.get("transform")
    if not isinstance(transform, dict):
        blockers.append("scene_iteration.pcg.transform must be a dict")
    else:
        for key in ("location", "rotation", "scale"):
            if not _is_number_triplet(transform.get(key)):
                blockers.append(
                    f"scene_iteration.pcg.transform.{key} must contain exactly "
                    "3 numbers"
                )
    if "json_params" in pcg:
        blockers.extend(
            pcg_json_params_policy_errors(
                pcg.get("json_params"),
                "scene_iteration.pcg.json_params",
            )
        )
    if "volume_ref" not in pcg:
        blockers.append("scene_iteration.pcg.volume_ref is required")
        return blockers
    volume_ref = pcg.get("volume_ref")
    if not isinstance(volume_ref, dict):
        blockers.append("scene_iteration.pcg.volume_ref must be a dict")
        return blockers
    ref_path = volume_ref.get("refPath")
    if not isinstance(ref_path, str) or not ref_path.strip():
        blockers.append("scene_iteration.pcg.volume_ref.refPath must be a string")
        return blockers
    actor_name = _actor_name_from_ref_path(ref_path)
    if not actor_name.startswith(ACTOR_PREFIX):
        blockers.append(
            f"scene_iteration.pcg.volume_ref actor must start with {ACTOR_PREFIX}"
        )
    elif isinstance(pcg_name, str) and pcg_name.strip() and actor_name != pcg_name:
        blockers.append("scene_iteration.pcg.volume_ref actor must match pcg.name")
    return blockers


def _scene_iteration_programmatic_execute_blockers(
    plan: dict[str, Any],
    scene_iteration: dict[str, Any],
    programmatic_batch: dict[str, Any],
    operation_kinds: set[str],
) -> list[str]:
    blockers: list[str] = []
    batch_operations = programmatic_batch.get("operations")
    if not isinstance(batch_operations, list) or not batch_operations:
        blockers.append(
            "scene_iteration.programmatic_batch.operations must be a non-empty list"
        )
    else:
        blockers.extend(
            scene_iteration_programmatic_operation_policy_errors(batch_operations)
        )
    if "batch_scene_iteration_programmatic" not in operation_kinds:
        blockers.append(
            "scene_iteration.programmatic_batch requires "
            "batch_scene_iteration_programmatic operation"
        )
        return blockers
    if (
        _operation_kind_count(
            plan.get("operations") or [],
            "batch_scene_iteration_programmatic",
        )
        != 1
    ):
        blockers.append(
            "scene_iteration.programmatic_batch requires exactly one "
            "batch_scene_iteration_programmatic operation"
        )

    programmatic_operation = _operation_by_kind(
        plan,
        "batch_scene_iteration_programmatic",
    )
    if programmatic_operation is None:
        return blockers
    if programmatic_operation.get("tool") != PROGRAMMATIC_EXECUTE_TOOL:
        blockers.append(
            "scene_iteration.programmatic_batch operation tool must be "
            "ProgrammaticToolset.ProgrammaticToolset.Execute"
        )
    if programmatic_operation.get("requires_review") is not True:
        blockers.append("scene_iteration.programmatic_batch operation must require review")
    if programmatic_operation.get("write_path") != WRITE_SCOPE:
        blockers.append(
            "scene_iteration.programmatic_batch operation write_path must be "
            f"{WRITE_SCOPE}"
        )
    arguments = programmatic_operation.get("arguments")
    if not isinstance(arguments, dict):
        blockers.append(
            "scene_iteration.programmatic_batch operation arguments must be a dict"
        )
        return blockers
    try:
        assert_programmatic_toolset_payload_is_strict_dict_compatible(
            PROGRAMMATIC_EXECUTE_TOOL,
            arguments,
        )
    except ValueError as error:
        blockers.append(str(error))
    if arguments.get("operations") != programmatic_batch.get("operations"):
        blockers.append(
            "scene_iteration.programmatic_batch operation operations must match "
            "scene_iteration.programmatic_batch.operations"
        )
    context = arguments.get("context")
    if not isinstance(context, dict):
        blockers.append(
            "scene_iteration.programmatic_batch operation context must be a dict"
        )
        return blockers
    if context.get("write_scope") != WRITE_SCOPE:
        blockers.append(
            "scene_iteration.programmatic_batch operation context.write_scope must be "
            f"{WRITE_SCOPE}"
        )
    expected_mode = scene_iteration.get("mode") or "scene_iteration"
    if context.get("mode") != expected_mode:
        blockers.append(
            "scene_iteration.programmatic_batch operation context.mode must match "
            "scene_iteration.mode"
        )
    expected_shot_id = plan.get("shot_id")
    if isinstance(expected_shot_id, str) and context.get("shot_id") != expected_shot_id:
        blockers.append(
            "scene_iteration.programmatic_batch operation context.shot_id must match "
            "plan shot_id"
        )
    return blockers


def _light_component_operation_blockers(plan: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    for operation in plan.get("operations") or []:
        if not isinstance(operation, dict):
            continue
        kind = str(operation.get("kind") or "<unknown>")
        if _is_light_component_resolve_operation(operation):
            if operation.get("tool") != OBJECT_GET_PROPERTIES_TOOL:
                blockers.append(
                    f"{kind} must use {OBJECT_GET_PROPERTIES_TOOL}"
                )
            actor_label = _light_component_actor_label(operation)
            if not _is_draft_actor_label(actor_label):
                blockers.append(
                    f"{kind} requires an {ACTOR_PREFIX} actor label"
                )
            if _light_component_property_names(operation) != [
                LIGHT_COMPONENT_PROPERTY
            ]:
                blockers.append(
                    f"{kind} may only resolve {LIGHT_COMPONENT_PROPERTY}"
                )
        elif _is_light_component_configure_operation(operation):
            if operation.get("tool") != OBJECT_SET_PROPERTIES_TOOL:
                blockers.append(
                    f"{kind} must use {OBJECT_SET_PROPERTIES_TOOL}"
                )
            actor_label = _light_component_actor_label(operation)
            if not _is_draft_actor_label(actor_label):
                blockers.append(
                    f"{kind} requires an {ACTOR_PREFIX} actor label"
                )
            if _light_component_property_name(operation) != LIGHT_COMPONENT_PROPERTY:
                blockers.append(
                    f"{kind} may only configure {LIGHT_COMPONENT_PROPERTY}"
                )
            blockers.extend(
                _light_component_value_blockers(
                    _light_component_values(operation),
                    operation_kind=kind,
                )
            )
    return blockers


def _lighting_environment_operation_blockers(plan: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    for operation in plan.get("operations") or []:
        if not isinstance(operation, dict):
            continue
        if not _is_lighting_environment_configure_operation(operation):
            continue
        kind = str(operation.get("kind") or "<unknown>")
        if operation.get("tool") != OBJECT_SET_PROPERTIES_TOOL:
            blockers.append(f"{kind} must use {OBJECT_SET_PROPERTIES_TOOL}")
        actor_label = _light_component_actor_label(operation)
        if not _is_draft_actor_label(actor_label):
            blockers.append(f"{kind} requires an {ACTOR_PREFIX} actor label")
        component_property = _light_component_property_name(operation)
        expected_property = _lighting_environment_component_property(operation)
        if component_property != expected_property:
            blockers.append(f"{kind} may only configure {expected_property}")
        blockers.extend(
            _lighting_environment_value_blockers(
                _light_component_values(operation),
                operation_kind=kind,
            )
        )
    return blockers


def _is_light_component_resolve_operation(operation: dict[str, Any]) -> bool:
    kind = operation.get("kind")
    return (
        isinstance(kind, str)
        and kind.startswith("resolve_")
        and "_light_" in kind
        and kind.endswith("_component")
    )


def _is_light_component_configure_operation(operation: dict[str, Any]) -> bool:
    kind = operation.get("kind")
    return (
        isinstance(kind, str)
        and kind.startswith("configure_")
        and "_light_" in kind
        and "_component_" in kind
    )


def _is_lighting_environment_configure_operation(operation: dict[str, Any]) -> bool:
    kind = operation.get("kind")
    return (
        isinstance(kind, str)
        and kind in LIGHTING_ENVIRONMENT_CONFIGURE_COMPONENT_PROPERTIES
    )


def _is_sequence_actor_binding_operation(operation: dict[str, Any]) -> bool:
    return operation.get("kind") == "bind_dark_knight_to_sequence"


def _is_sequence_animation_track_operation(operation: dict[str, Any]) -> bool:
    return operation.get("kind") == "add_dark_knight_animation_track"


def _is_sequence_animation_section_operation(operation: dict[str, Any]) -> bool:
    return operation.get("kind") == "add_dark_knight_animation_section"


def _is_sequence_animation_section_configure_operation(
    operation: dict[str, Any],
) -> bool:
    return operation.get("kind") in {
        "set_dark_knight_animation_section_range",
        "set_dark_knight_animation_clip",
    }


def _lighting_environment_component_property(operation: dict[str, Any]) -> str:
    kind = operation.get("kind")
    if not isinstance(kind, str):
        return ""
    return LIGHTING_ENVIRONMENT_CONFIGURE_COMPONENT_PROPERTIES.get(kind, "")


def _lighting_environment_configure_uses_actor_ref(
    operation: dict[str, Any],
) -> bool:
    return (
        _lighting_environment_component_property(operation)
        in LIGHTING_ENVIRONMENT_ACTOR_REF_PROPERTIES
    )


def _light_component_actor_label(operation: dict[str, Any]) -> str:
    arguments = operation.get("arguments")
    instance = arguments.get("instance") if isinstance(arguments, dict) else None
    if not isinstance(instance, dict):
        return ""
    for key in ("actorLabel", "componentFromActorLabel"):
        value = instance.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _light_component_property_names(operation: dict[str, Any]) -> list[str]:
    arguments = operation.get("arguments")
    properties = arguments.get("properties") if isinstance(arguments, dict) else None
    if not isinstance(properties, list):
        return []
    return [value for value in properties if isinstance(value, str) and value]


def _light_component_property_name(operation: dict[str, Any]) -> str:
    arguments = operation.get("arguments")
    instance = arguments.get("instance") if isinstance(arguments, dict) else None
    if not isinstance(instance, dict):
        return ""
    value = instance.get("componentProperty")
    return value.strip() if isinstance(value, str) else ""


def _light_component_values(operation: dict[str, Any]) -> Any:
    arguments = operation.get("arguments")
    raw_values = arguments.get("values") if isinstance(arguments, dict) else None
    if isinstance(raw_values, str):
        try:
            parsed = json.loads(raw_values)
        except json.JSONDecodeError:
            return raw_values
        return parsed
    return raw_values


def _light_component_values_json(operation: dict[str, Any]) -> Any:
    arguments = operation.get("arguments")
    raw_values = arguments.get("values") if isinstance(arguments, dict) else None
    if isinstance(raw_values, str):
        return raw_values
    values = _light_component_values(operation)
    if isinstance(values, dict):
        return json.dumps(
            values,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    return raw_values


def _light_component_value_blockers(
    values: Any,
    *,
    operation_kind: str,
) -> list[str]:
    if not isinstance(values, dict) or not values:
        if isinstance(values, str):
            return [f"{operation_kind} values must be a JSON object string"]
        return [f"{operation_kind} values must be a non-empty dict"]

    blockers: list[str] = []
    for key, value in values.items():
        if key not in LIGHT_COMPONENT_VALUE_KEYS:
            blockers.append(
                f"{operation_kind} has unsupported light component property: {key}"
            )
            continue
        if key == "lightColor":
            blockers.extend(_light_color_value_blockers(value, operation_kind))
        elif not _is_non_bool_number(value):
            blockers.append(f"{operation_kind} {key} must be numeric")
        elif float(value) < 0.0:
            blockers.append(f"{operation_kind} {key} must be non-negative")
    return blockers


def _light_color_value_blockers(value: Any, operation_kind: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{operation_kind} lightColor must be a dict"]
    blockers: list[str] = []
    for channel in ("r", "g", "b", "a"):
        channel_value = value.get(channel)
        if not _is_non_bool_number(channel_value):
            blockers.append(f"{operation_kind} lightColor.{channel} must be numeric")
        elif not 0.0 <= float(channel_value) <= 1.0:
            blockers.append(
                f"{operation_kind} lightColor.{channel} must be between 0 and 1"
            )
    extra_channels = sorted(set(value) - {"r", "g", "b", "a"})
    for channel in extra_channels:
        blockers.append(
            f"{operation_kind} lightColor has unsupported channel: {channel}"
        )
    return blockers


def _lighting_environment_value_blockers(
    values: Any,
    *,
    operation_kind: str,
) -> list[str]:
    if not isinstance(values, dict) or not values:
        if isinstance(values, str):
            return [f"{operation_kind} values must be a JSON object string"]
        return [f"{operation_kind} values must be a non-empty dict"]

    if operation_kind == "configure_post_process_volume_settings":
        return _post_process_volume_value_blockers(
            values,
            operation_kind=operation_kind,
        )

    allowed_keys = LIGHTING_ENVIRONMENT_VALUE_KEYS.get(operation_kind, frozenset())
    blockers: list[str] = []
    for key, value in values.items():
        if key not in allowed_keys:
            blockers.append(
                f"{operation_kind} has unsupported lighting environment "
                f"property: {key}"
            )
            continue
        if key in {"whiteTint", "sceneColorTint"}:
            blockers.extend(
                _rgba_value_blockers(
                    value,
                    operation_kind=operation_kind,
                    property_name=key,
                )
            )
        elif key == "sourceType":
            if not isinstance(value, str) or not value.strip():
                blockers.append(f"{operation_kind} {key} must be a string")
        elif not _is_non_bool_number(value):
            blockers.append(f"{operation_kind} {key} must be numeric")
    return blockers


def _post_process_volume_value_blockers(
    values: dict[str, Any],
    *,
    operation_kind: str,
) -> list[str]:
    blockers: list[str] = []
    for key, value in values.items():
        if key not in LIGHTING_ENVIRONMENT_VALUE_KEYS[operation_kind]:
            blockers.append(
                f"{operation_kind} has unsupported lighting environment "
                f"property: {key}"
            )
            continue
        if key == "bUnbound":
            if not isinstance(value, bool):
                blockers.append(f"{operation_kind} {key} must be boolean")
        elif key == "blendWeight":
            if not _is_non_bool_number(value):
                blockers.append(f"{operation_kind} {key} must be numeric")
        elif key == "settings":
            blockers.extend(
                _post_process_settings_value_blockers(
                    value,
                    operation_kind=operation_kind,
                )
            )
    return blockers


def _post_process_settings_value_blockers(
    values: Any,
    *,
    operation_kind: str,
) -> list[str]:
    if not isinstance(values, dict) or not values:
        return [f"{operation_kind} settings must be a non-empty dict"]
    blockers: list[str] = []
    for key, value in values.items():
        if key not in POST_PROCESS_SETTINGS_VALUE_KEYS:
            blockers.append(
                f"{operation_kind} settings has unsupported property: {key}"
            )
            continue
        if key.startswith("bOverride_"):
            if not isinstance(value, bool):
                blockers.append(f"{operation_kind} settings.{key} must be boolean")
        elif key in {"WhiteTint", "SceneColorTint"}:
            blockers.extend(
                _rgba_value_blockers(
                    value,
                    operation_kind=operation_kind,
                    property_name=f"settings.{key}",
                )
            )
        elif not _is_non_bool_number(value):
            blockers.append(f"{operation_kind} settings.{key} must be numeric")
    return blockers


def _rgba_value_blockers(
    value: Any,
    *,
    operation_kind: str,
    property_name: str,
) -> list[str]:
    if not isinstance(value, dict):
        return [f"{operation_kind} {property_name} must be a dict"]
    blockers: list[str] = []
    for channel in ("r", "g", "b", "a"):
        channel_value = value.get(channel)
        if not _is_non_bool_number(channel_value):
            blockers.append(
                f"{operation_kind} {property_name}.{channel} must be numeric"
            )
        elif not 0.0 <= float(channel_value) <= 1.0:
            blockers.append(
                f"{operation_kind} {property_name}.{channel} must be between 0 and 1"
            )
    for channel in sorted(set(value) - {"r", "g", "b", "a"}):
        blockers.append(
            f"{operation_kind} {property_name} has unsupported channel: {channel}"
        )
    return blockers


def _is_non_bool_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _rollback_includes_actor_ref(
    plan: dict[str, Any],
    actor_ref: Any,
) -> bool:
    actor_ref_path = _actor_ref_path(actor_ref)
    if not actor_ref_path:
        return False
    rollback = plan.get("rollback")
    if not isinstance(rollback, dict):
        return False
    for value in rollback.get("new_actors") or []:
        if _actor_ref_path(value) == actor_ref_path:
            return True
    return False


def _plan_rollback(plan: dict[str, Any]) -> dict[str, Any]:
    rollback = plan.get("rollback")
    return dict(rollback) if isinstance(rollback, dict) else {}


def _operation_by_kind(
    plan: dict[str, Any],
    kind: str,
) -> dict[str, Any] | None:
    for operation in plan.get("operations") or []:
        if isinstance(operation, dict) and operation.get("kind") == kind:
            return operation
    return None


def _operation_kind_count(operations: Any, kind: str) -> int:
    if not isinstance(operations, list):
        return 0
    return sum(
        1
        for operation in operations
        if isinstance(operation, dict) and operation.get("kind") == kind
    )


def _scene_iteration_pcg_volume_ref(pcg: dict[str, Any]) -> Any:
    return pcg.get("volume_ref")


def _pcg_graph_ref_uses_package_asset_name(graph_ref: Any) -> bool:
    ref_path = graph_ref.get("refPath") if isinstance(graph_ref, dict) else None
    if not isinstance(ref_path, str) or not ref_path.strip():
        return False
    asset_name = ref_path.rstrip("/").rsplit("/", 1)[-1]
    return "." in asset_name


def _actor_name_from_ref_path(ref_path: str) -> str:
    actor_name = ref_path
    for separator in ("/", ":", "."):
        actor_name = actor_name.rsplit(separator, 1)[-1]
    return actor_name


def _delete_draft_asset_operation(path: str) -> dict[str, Any]:
    return {
        "kind": "delete_draft_asset",
        "tool": DELETE_ASSET_TOOL,
        "arguments": {"path": path},
        "write_path": path,
    }


def _delete_draft_actor_operation(actor_ref: Any) -> dict[str, Any]:
    actor_identity = _draft_actor_identity(actor_ref)
    return {
        "kind": "delete_draft_actor",
        "tool": DELETE_ACTOR_TOOL,
        "arguments": {"actor": {"refPath": actor_identity["refPath"]}},
        "actor_ref": actor_identity["refPath"],
        **(
            {"actor_label": actor_identity["label"]}
            if actor_identity.get("label")
            else {}
        ),
    }


def _is_controlled_rollback_delete(
    plan: dict[str, Any],
    operation: dict[str, Any],
) -> bool:
    if plan.get("plan_type") != "amara_local.rollback_plan":
        return False

    if operation.get("kind") == "delete_draft_asset":
        write_path = operation.get("write_path")
        if not isinstance(write_path, str):
            return False
        try:
            assert_not_protected(write_path)
            assert_write_scope(write_path)
        except ValueError:
            return False
        return True

    if operation.get("kind") == "delete_draft_actor":
        actor_ref = _actor_ref_path(operation.get("actor_ref"))
        actor_label = _actor_label(operation)
        return bool(
            actor_ref
            and (
                _is_draft_actor_ref(actor_ref)
                or _is_draft_actor_label(actor_label)
            )
        )

    return False


def _dangerous_tool_approval_request(
    *,
    plan: dict[str, Any],
    trace_id: str,
    blockers: list[str],
) -> dict[str, Any] | None:
    blocked_operations = _dangerous_blocked_operations(plan)
    if not blocked_operations:
        return None

    plan_hash = _stable_hash(plan)
    signable_payload = {
        "trace_id": trace_id,
        "shot_id": str(plan.get("shot_id", "")),
        "plan_hash": plan_hash,
        "blocked_operations": blocked_operations,
        "blockers": blockers,
    }
    signable_payload_hash = _stable_hash(signable_payload)
    request_suffix = signable_payload_hash.removeprefix("sha256:")[:12]
    return {
        "request_type": "amara_local.dangerous_tool_approval_request",
        "request_id": f"dangerous-tool:{trace_id}:{request_suffix}",
        "trace_id": trace_id,
        "shot_id": str(plan.get("shot_id", "")),
        "status": "pending_human_review",
        "execution_policy": "automatic_execute_blocked",
        "plan_hash": plan_hash,
        "blocked_operations": blocked_operations,
        "blockers": list(blockers),
        "required_review": _dangerous_required_reviews(plan),
        "signature": {
            "status": "unsigned",
            "required_reviewer": "human_reviewer",
            "signable_payload_hash": signable_payload_hash,
        },
    }


def _dangerous_required_reviews(plan: dict[str, Any]) -> list[str]:
    reviews = list(plan.get("requires_human_review") or [])
    scene_iteration = plan.get("scene_iteration")
    if (
        isinstance(scene_iteration, dict)
        and isinstance(scene_iteration.get("programmatic_batch"), dict)
    ):
        reviews.append(PROGRAMMATIC_SCENE_ITERATION_REVIEW)
    reviews.append("dangerous_tool_approval")
    return _dedupe_strings(reviews)


def _dangerous_blocked_operations(plan: dict[str, Any]) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []
    for index, operation in enumerate(plan.get("operations") or []):
        if not isinstance(operation, dict) or not operation.get("tool"):
            continue
        safety_class = classify_tool(str(operation["tool"]))
        if safety_class == ToolSafetyClass.ESCAPE_HATCH:
            operations.append(
                _approval_operation(index, operation, safety_class)
            )
        elif safety_class == ToolSafetyClass.DESTRUCTIVE and not (
            _is_controlled_rollback_delete(plan, operation)
        ):
            operations.append(
                _approval_operation(index, operation, safety_class)
            )
    return operations


def _approval_operation(
    index: int,
    operation: dict[str, Any],
    safety_class: ToolSafetyClass,
) -> dict[str, Any]:
    approval_operation = {
        "index": index,
        "kind": str(operation.get("kind", "<unknown>")),
        "tool": str(operation["tool"]),
        "safety_class": safety_class.value,
        "arguments_hash": _stable_hash(operation.get("arguments") or {}),
        "operation_hash": _stable_hash(operation),
    }
    for key in ("write_path", "actor_ref"):
        if operation.get(key):
            approval_operation[key] = str(operation[key])
    return approval_operation


def _stable_hash(payload: Any) -> str:
    normalized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def _manifest_field(
    manifest: RunManifest | dict[str, Any],
    key: str,
    *,
    default: Any,
) -> Any:
    if isinstance(manifest, dict):
        return manifest.get(key, default)
    return getattr(manifest, key, default)


def _dedupe_draft_actor_refs(values: list[Any]) -> list[Any]:
    result: list[Any] = []
    seen: set[str] = set()
    for value in values:
        identity = _draft_actor_identity(value)
        text = identity["refPath"]
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(value if isinstance(value, dict) else text)
    return result


def _actor_ref_path(value: Any) -> str:
    if isinstance(value, dict):
        ref_path = value.get("refPath")
        return ref_path if isinstance(ref_path, str) else ""
    return str(value)


def _actor_label(value: Any) -> str:
    if isinstance(value, dict):
        for key in ("label", "actor_label", "name", "actor_name"):
            label = value.get(key)
            if isinstance(label, str):
                return label
        return ""
    return ""


def _draft_actor_identity(value: Any) -> dict[str, str]:
    ref_path = _actor_ref_path(value)
    label = _actor_label(value)
    if not ref_path:
        raise ValueError("Rollback actor must include a refPath")
    if not (_is_draft_actor_ref(ref_path) or _is_draft_actor_label(label)):
        raise ValueError(f"Rollback actor must start with {ACTOR_PREFIX}: {ref_path}")
    return {
        "refPath": ref_path,
        **({"label": label} if label else {}),
    }


def _is_draft_actor_ref(actor_ref: str) -> bool:
    actor_name = actor_ref
    for separator in ("/", ":", "."):
        actor_name = actor_name.rsplit(separator, 1)[-1]
    return actor_name.startswith(ACTOR_PREFIX)


def _is_draft_actor_label(label: str) -> bool:
    return isinstance(label, str) and label.startswith(ACTOR_PREFIX)


def _dedupe_strings(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value)
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _merge_captured_new_actors(
    rollback: dict[str, Any],
    captured_new_actors: list[dict[str, str]],
) -> dict[str, Any]:
    merged = dict(rollback)
    existing = list(merged.get("new_actors") or [])
    if captured_new_actors:
        existing.extend(captured_new_actors)
    merged["new_actors"] = _dedupe_actor_records(existing)
    return merged


def _dedupe_actor_records(values: list[Any]) -> list[Any]:
    records: list[Any] = []
    seen: set[str] = set()
    for value in values:
        ref_path = _actor_ref_path(value)
        if not ref_path or ref_path in seen:
            continue
        seen.add(ref_path)
        records.append(value)
    return records


def _load_recommended_toolsets(
    mcp_client: Any,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not hasattr(mcp_client, "load_recommended_toolsets"):
        return [
            {
                "tool": "load_toolset",
                "args": {"toolset_name": "<recommended>"},
                "result": None,
                "error": "MCP client cannot load recommended toolsets",
            }
        ], ["load_toolset failed: MCP client cannot load recommended toolsets"]

    try:
        results = mcp_client.load_recommended_toolsets()
    except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
        error = str(exc)
        return [
            {
                "tool": "load_toolset",
                "args": {"toolset_name": "<recommended>"},
                "result": None,
                "error": error,
            }
        ], [f"load_toolset failed: {error}"]

    return [
        {
            "tool": "load_toolset",
            "args": {"toolset_name": str(item.get("toolset", "<recommended>"))},
            "result": item.get("result", item),
            "error": None,
        }
        for item in results
        if isinstance(item, dict)
    ], []


def _preflight_available_tools(
    plan: dict[str, Any],
    mcp_client: Any,
) -> tuple[dict[str, Any], list[str]]:
    required_tools = _required_operation_tools(plan)
    if not hasattr(mcp_client, "list_tools"):
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=[],
                missing_tools=[],
                schema_checked_tool_count=0,
                schema_unchecked_tools=required_tools,
                schema_errors=[],
                schema_fingerprints=[],
                error=None,
                reason="MCP client must expose tools/list for execute preflight",
            ),
            ["MCP client does not expose tools/list during execute preflight"],
        )

    try:
        tools = mcp_client.list_tools()
    except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
        error = str(exc)
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=[],
                missing_tools=required_tools,
                schema_checked_tool_count=0,
                schema_unchecked_tools=[],
                schema_errors=[],
                schema_fingerprints=[],
                error=error,
                reason="tools/list failed during execute preflight",
            ),
            [f"tools/list failed during execute preflight: {error}"],
        )

    native_tool_records = _tool_records_by_name(tools)
    duplicate_tool_errors: list[str] = []
    if _is_ue58_tool_search_mode(native_tool_records):
        try:
            tool_records, available_tool_names = _tool_search_tool_records_by_name(
                required_tools=required_tools,
                mcp_client=mcp_client,
            )
        except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
            error = str(exc)
            return (
                _mcp_tool_preflight_result(
                    status="blocked",
                    checked=True,
                    required_tools=required_tools,
                    available_tools=sorted(native_tool_records),
                    missing_tools=required_tools,
                    schema_checked_tool_count=0,
                    schema_unchecked_tools=[],
                    schema_errors=[],
                    schema_fingerprints=[],
                    error=error,
                    reason="tool-search describe_toolset failed during execute preflight",
                ),
                [f"describe_toolset failed during execute preflight: {error}"],
            )
    else:
        tool_records = _required_tool_records_by_name(
            required_tools=required_tools,
            available_tool_records=native_tool_records,
        )
        available_tool_names = set(native_tool_records)
        duplicate_tool_errors = _duplicate_required_tool_errors(
            tools=tools,
            required_tools=required_tools,
        )

    schema_fingerprints = _required_tool_schema_fingerprints(
        required_tools,
        tool_records,
    )
    if not available_tool_names:
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=[],
                missing_tools=required_tools,
                schema_checked_tool_count=0,
                schema_unchecked_tools=[],
                schema_errors=[],
                schema_fingerprints=[],
                error=None,
                reason="tools/list returned no callable MCP tools",
            ),
            ["tools/list returned no callable MCP tools during execute preflight"],
        )

    missing_tools = [
        tool
        for tool in required_tools
        if tool not in tool_records
    ]
    if missing_tools:
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=sorted(available_tool_names),
                missing_tools=missing_tools,
                schema_checked_tool_count=0,
                schema_unchecked_tools=[],
                schema_errors=[],
                schema_fingerprints=schema_fingerprints,
                error=None,
                reason="required operation tools are missing",
            ),
            [
                "MCP execute preflight missing required tools: "
                + ", ".join(missing_tools)
            ],
        )

    schema_preflight = _operation_argument_schema_preflight(plan, tool_records)
    schema_errors = [
        *duplicate_tool_errors,
        *list(schema_preflight["schema_errors"]),
    ]
    if schema_errors:
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=sorted(available_tool_names),
                missing_tools=[],
                schema_checked_tool_count=schema_preflight[
                    "schema_checked_tool_count"
                ],
                schema_unchecked_tools=schema_preflight["schema_unchecked_tools"],
                schema_errors=schema_errors,
                schema_fingerprints=schema_fingerprints,
                error=None,
                reason="required operation tool argument schemas do not match",
            ),
            [
                "MCP execute preflight found argument/schema mismatches: "
                + "; ".join(schema_errors)
            ],
        )
    return (
        _mcp_tool_preflight_result(
            status="passed",
            checked=True,
            required_tools=required_tools,
            available_tools=sorted(available_tool_names),
            missing_tools=[],
            schema_checked_tool_count=schema_preflight["schema_checked_tool_count"],
            schema_unchecked_tools=schema_preflight["schema_unchecked_tools"],
            schema_errors=[],
            schema_fingerprints=schema_fingerprints,
            error=None,
            reason="all required operation tools are callable",
        ),
        [],
    )


def _mcp_tool_preflight_skipped(
    plan: dict[str, Any],
    *,
    reason: str,
) -> dict[str, Any]:
    return _mcp_tool_preflight_result(
        status="skipped",
        checked=False,
        required_tools=_required_operation_tools(plan),
        available_tools=[],
        missing_tools=[],
        schema_checked_tool_count=0,
        schema_unchecked_tools=_required_operation_tools(plan),
        schema_errors=[],
        schema_fingerprints=[],
        error=None,
        reason=reason,
    )


def _mcp_tool_preflight_result(
    *,
    status: str,
    checked: bool,
    required_tools: list[str],
    available_tools: list[str],
    missing_tools: list[str],
    schema_checked_tool_count: int,
    schema_unchecked_tools: list[str],
    schema_errors: list[str],
    schema_fingerprints: list[dict[str, Any]],
    error: str | None,
    reason: str,
) -> dict[str, Any]:
    return {
        "status": status,
        "checked": checked,
        "reason": reason,
        "required_tools": list(required_tools),
        "available_tool_count": len(available_tools),
        "available_tools": list(available_tools),
        "missing_tools": list(missing_tools),
        "schema_checked_tool_count": schema_checked_tool_count,
        "schema_unchecked_tools": list(schema_unchecked_tools),
        "schema_errors": list(schema_errors),
        "schema_fingerprints": list(schema_fingerprints),
        "error": error,
    }


def _tool_records_by_name(tools: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(tools, list):
        return {}

    records: dict[str, dict[str, Any]] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = tool.get("name")
        if isinstance(name, str) and name.strip():
            records[name] = tool
    return records


def _is_ue58_tool_search_mode(tool_records: dict[str, dict[str, Any]]) -> bool:
    tool_names = set(tool_records)
    return (
        bool(tool_names)
        and UE58_TOOL_SEARCH_REQUIRED_META_TOOLS.issubset(tool_names)
        and tool_names.issubset(TOP_LEVEL_TOOL_NAMES)
    )


def _required_tool_records_by_name(
    *,
    required_tools: list[str],
    available_tool_records: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for required_tool in required_tools:
        for candidate in _tool_lookup_candidates(required_tool):
            record = available_tool_records.get(candidate)
            if isinstance(record, dict):
                records[required_tool] = record
                break
    return records


def _tool_search_tool_records_by_name(
    *,
    required_tools: list[str],
    mcp_client: Any,
) -> tuple[dict[str, dict[str, Any]], set[str]]:
    if not hasattr(mcp_client, "describe_toolset"):
        raise RuntimeError(
            "MCP client must expose describe_toolset for UE5.8 tool-search "
            "execute preflight"
        )

    described_tool_records: dict[str, dict[str, Any]] = {}
    for toolset_name in _required_canonical_toolset_names(required_tools):
        description = mcp_client.describe_toolset(toolset_name)
        described_tool_records.update(
            _toolset_description_tool_records(
                description=description,
                toolset_name=toolset_name,
            )
        )

    return (
        _required_tool_records_by_name(
            required_tools=required_tools,
            available_tool_records=described_tool_records,
        ),
        set(described_tool_records),
    )


def _required_canonical_toolset_names(required_tools: list[str]) -> list[str]:
    toolset_names: set[str] = set()
    for tool in required_tools:
        canonical_name = canonical_tool_name(tool)
        toolset_name = _toolset_name_from_tool_name(canonical_name)
        if toolset_name:
            toolset_names.add(toolset_name)
    return sorted(toolset_names)


def _toolset_description_tool_records(
    *,
    description: Any,
    toolset_name: str,
) -> dict[str, dict[str, Any]]:
    if not isinstance(description, dict):
        return {}
    tools = description.get("tools")
    if not isinstance(tools, list):
        return {}

    records: dict[str, dict[str, Any]] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = _described_tool_name(tool, toolset_name=toolset_name)
        if name is None:
            continue
        if tool.get("name") == name:
            records[name] = tool
        else:
            tool_record = dict(tool)
            tool_record["name"] = name
            records[name] = tool_record
    return records


def _described_tool_name(
    tool: dict[str, Any],
    *,
    toolset_name: str,
) -> str | None:
    raw_name = tool.get("name") or tool.get("tool_name") or tool.get("toolName")
    if not isinstance(raw_name, str) or not raw_name.strip():
        return None
    name = raw_name.strip()
    toolset_leaf = toolset_name.rsplit(".", 1)[-1]
    leaf_prefix = f"{toolset_leaf}."
    if name.startswith(leaf_prefix):
        return f"{toolset_name}.{name[len(leaf_prefix):]}"
    if "." in name:
        return name
    return f"{toolset_name}.{name}"


def _tool_lookup_candidates(tool_name: str) -> list[str]:
    candidates = [tool_name]
    canonical_name = canonical_tool_name(tool_name)
    if canonical_name not in candidates:
        candidates.append(canonical_name)
    short_name = _short_tool_name(canonical_name)
    if short_name and short_name not in candidates:
        candidates.append(short_name)
    return candidates


def _short_tool_name(tool_name: str) -> str:
    toolset_name = _toolset_name_from_tool_name(tool_name)
    if not toolset_name:
        return tool_name
    prefix = f"{toolset_name}."
    if tool_name.startswith(prefix):
        return tool_name[len(prefix):]
    return tool_name


def _toolset_name_from_tool_name(tool_name: str) -> str:
    parts = tool_name.split(".")
    for index in range(len(parts) - 1, 0, -1):
        toolset_name = ".".join(parts[:index])
        if _looks_like_toolset_name(toolset_name):
            return toolset_name
    return ""


def _looks_like_toolset_name(value: str) -> bool:
    return (
        value.endswith("Toolset")
        or value.endswith("Tools")
        or ".toolsets." in value
        or "Toolset." in value
        or "Toolsets." in value
        or "Toolset_" in value
    )


def _duplicate_required_tool_errors(
    *,
    tools: Any,
    required_tools: list[str],
) -> list[str]:
    if not isinstance(tools, list):
        return []

    required_tool_names = set(required_tools)
    counts: dict[str, int] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = tool.get("name")
        if isinstance(name, str) and name.strip() and name in required_tool_names:
            counts[name] = counts.get(name, 0) + 1

    return [
        f"{name} appears {count} times in tools/list"
        for name, count in sorted(counts.items())
        if count > 1
    ]


def _operation_argument_schema_preflight(
    plan: dict[str, Any],
    tool_records: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    checked_tools: set[str] = set()
    unchecked_tools: set[str] = set()
    errors: list[str] = []

    for operation in plan.get("operations") or []:
        if not isinstance(operation, dict):
            continue
        for tool, schema_arguments in _operation_schema_tool_arguments(operation):
            schema = tool_records.get(tool, {}).get("inputSchema")
            if not isinstance(schema, dict):
                unchecked_tools.add(tool)
                errors.append(f"{tool} inputSchema must be a JSON object")
                continue
            checked_tools.add(tool)
            if "object" not in _schema_types(schema.get("type")):
                errors.append(f"{tool} inputSchema top-level type must include object")
                continue
            shape_errors = _input_schema_shape_errors(tool=tool, schema=schema)
            if shape_errors:
                errors.extend(shape_errors)
                continue
            contract_errors = _tool_specific_schema_contract_errors(
                tool=tool,
                schema=schema,
                arguments=schema_arguments,
            )
            if contract_errors:
                errors.extend(contract_errors)
                continue
            errors.extend(
                _schema_value_errors(
                    tool=tool,
                    value=schema_arguments,
                    schema=schema,
                    path="arguments",
                )
            )
            errors.extend(
                _tool_specific_argument_contract_errors(
                    tool=tool,
                    arguments=schema_arguments,
                )
            )

    return {
        "schema_checked_tool_count": len(checked_tools),
        "schema_unchecked_tools": sorted(unchecked_tools),
        "schema_errors": errors,
    }


def _operation_schema_tool_arguments(
    operation: dict[str, Any],
) -> list[tuple[str, Any]]:
    tool = operation.get("tool")
    if not isinstance(tool, str):
        return []
    calls: list[tuple[str, Any]] = []
    if (
        _is_lighting_environment_configure_operation(operation)
        and not _lighting_environment_configure_uses_actor_ref(operation)
    ):
        calls.append(
            (
                OBJECT_GET_PROPERTIES_TOOL,
                {
                    "instance": {
                        "refPath": (
                            "/Temp/AmaraSchemaPreview.AmaraSchemaPreview:"
                            "PersistentLevel.AI_Draft_PendingLightingEnvironment"
                        )
                    },
                    "properties": [
                        _lighting_environment_component_property(operation)
                    ],
                },
            )
        )
    calls.append((tool, _operation_schema_arguments(operation)))
    return calls


def _operation_schema_arguments(operation: dict[str, Any]) -> Any:
    if _is_light_component_resolve_operation(operation):
        return _runtime_light_component_get_properties_arguments(
            operation,
            actor_ref={
                "refPath": (
                    "/Temp/AmaraSchemaPreview.AmaraSchemaPreview:"
                    "PersistentLevel.AI_Draft_PendingLight"
                )
            },
        )
    if _is_light_component_configure_operation(operation):
        return _runtime_light_component_set_properties_arguments(
            operation,
            component_ref={
                "refPath": (
                    "/Temp/AmaraSchemaPreview.AmaraSchemaPreview:"
                    "PersistentLevel.AI_Draft_PendingLight.LightComponent0"
                )
            },
        )
    if _is_lighting_environment_configure_operation(operation):
        return _runtime_light_component_set_properties_arguments(
            operation,
            component_ref={
                "refPath": (
                    "/Temp/AmaraSchemaPreview.AmaraSchemaPreview:"
                    "PersistentLevel.AI_Draft_PendingLightingEnvironment"
                )
            },
        )
    return operation.get("arguments")


def _input_schema_shape_errors(
    *,
    tool: str,
    schema: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    errors.extend(
        _schema_shape_errors(
            tool=tool,
            schema=schema,
            path="inputSchema",
        )
    )
    return errors


def _schema_shape_errors(
    *,
    tool: str,
    schema: dict[str, Any],
    path: str,
) -> list[str]:
    errors: list[str] = []
    errors.extend(
        _schema_type_shape_errors(
            tool=tool,
            schema=schema,
            path=path,
        )
    )

    if "required" in schema:
        required = schema["required"]
        if (
            not isinstance(required, list)
            or any(not isinstance(key, str) or not key for key in required)
        ):
            errors.append(f"{tool} inputSchema required must be a list of strings")

    if "properties" in schema:
        properties = schema["properties"]
        if not isinstance(properties, dict):
            errors.append(f"{tool} {path} properties must be a JSON object")
        else:
            for key, subschema in properties.items():
                if not isinstance(key, str) or not key:
                    errors.append(
                        f"{tool} {path} properties keys must be non-empty strings"
                    )
                    continue
                if not isinstance(subschema, dict):
                    errors.append(
                        f"{tool} {path} properties.{key} must be a JSON object"
                    )
                    continue
                errors.extend(
                    _schema_shape_errors(
                        tool=tool,
                        schema=subschema,
                        path=f"{path} properties.{key}",
                    )
                )

    if "additionalProperties" in schema:
        additional_properties = schema["additionalProperties"]
        if not isinstance(additional_properties, (bool, dict)):
            errors.append(
                f"{tool} {path} additionalProperties must be a boolean or JSON object"
            )
        elif isinstance(additional_properties, dict):
            errors.extend(
                _schema_shape_errors(
                    tool=tool,
                    schema=additional_properties,
                    path=f"{path} additionalProperties",
                )
            )

    if "items" in schema:
        item_schema = schema["items"]
        if not isinstance(item_schema, dict):
            errors.append(f"{tool} {path}.items must be a JSON object")
        else:
            errors.extend(
                _schema_shape_errors(
                    tool=tool,
                    schema=item_schema,
                    path=f"{path}.items",
                )
            )

    return errors


def _tool_specific_schema_contract_errors(
    *,
    tool: str,
    schema: dict[str, Any],
    arguments: Any,
) -> list[str]:
    required_keys_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: ("graph", "name", "transform"),
        PCG_EXECUTE_GRAPH_TOOL: ("pCGVolume",),
        NIAGARA_CREATE_SYSTEM_TOOL: (
            "assetName",
            "assetPath",
            "templateSystem",
        ),
        NIAGARA_SET_SYSTEM_DATA_TOOL: ("system", "systemData"),
        SEQUENCER_CREATE_SEQUENCE_TOOL: ("package_path", "asset_name"),
        SEQUENCER_OPEN_SEQUENCE_TOOL: ("sequence",),
        SEQUENCER_SET_DISPLAY_RATE_TOOL: (
            "sequence",
            "numerator",
        ),
        SEQUENCER_SET_PLAYBACK_RANGE_TOOL: (
            "sequence",
            "start_frame",
            "end_frame",
        ),
        SEQUENCER_SET_WORK_RANGE_TOOL: (
            "sequence",
            "start_seconds",
            "end_seconds",
        ),
        OBJECT_GET_PROPERTIES_TOOL: ("instance", "properties"),
        OBJECT_SET_PROPERTIES_TOOL: ("instance", "values"),
    }
    nested_required_keys_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: {
            "graph": ("refPath",),
            "transform": ("location", "rotation", "scale"),
        },
        PCG_EXECUTE_GRAPH_TOOL: {
            "pCGVolume": ("refPath",),
        },
        NIAGARA_CREATE_SYSTEM_TOOL: {
            "templateSystem": ("refPath",),
        },
        NIAGARA_SET_SYSTEM_DATA_TOOL: {
            "system": ("refPath",),
        },
        SEQUENCER_OPEN_SEQUENCE_TOOL: {
            "sequence": ("refPath",),
        },
        SEQUENCER_SET_DISPLAY_RATE_TOOL: {
            "sequence": ("refPath",),
        },
        SEQUENCER_SET_PLAYBACK_RANGE_TOOL: {
            "sequence": ("refPath",),
        },
        SEQUENCER_SET_WORK_RANGE_TOOL: {
            "sequence": ("refPath",),
        },
        OBJECT_GET_PROPERTIES_TOOL: {
            "instance": ("refPath",),
        },
        OBJECT_SET_PROPERTIES_TOOL: {
            "instance": ("refPath",),
        },
    }
    nested_child_types_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: {
            ("graph", "refPath"): "string",
            ("transform", "location"): "array",
            ("transform", "rotation"): "array",
            ("transform", "scale"): "array",
        },
        PCG_EXECUTE_GRAPH_TOOL: {
            ("pCGVolume", "refPath"): "string",
        },
        NIAGARA_CREATE_SYSTEM_TOOL: {
            ("templateSystem", "refPath"): "string",
        },
        NIAGARA_SET_SYSTEM_DATA_TOOL: {
            ("system", "refPath"): "string",
        },
        SEQUENCER_OPEN_SEQUENCE_TOOL: {
            ("sequence", "refPath"): "string",
        },
        SEQUENCER_SET_DISPLAY_RATE_TOOL: {
            ("sequence", "refPath"): "string",
        },
        SEQUENCER_SET_PLAYBACK_RANGE_TOOL: {
            ("sequence", "refPath"): "string",
        },
        SEQUENCER_SET_WORK_RANGE_TOOL: {
            ("sequence", "refPath"): "string",
        },
        OBJECT_GET_PROPERTIES_TOOL: {
            ("instance", "refPath"): "string",
        },
        OBJECT_SET_PROPERTIES_TOOL: {
            ("instance", "refPath"): "string",
        },
    }
    nested_array_item_types_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: {
            ("transform", "location"): "number",
            ("transform", "rotation"): "number",
            ("transform", "scale"): "number",
        },
    }
    required_keys = required_keys_by_tool.get(tool)
    if required_keys is None:
        return []

    required = schema.get("required")
    properties = schema.get("properties")
    errors: list[str] = []
    for key in required_keys:
        if not isinstance(required, list) or key not in required:
            errors.append(f"{tool} inputSchema must require key '{key}'")
        if not isinstance(properties, dict) or key not in properties:
            errors.append(f"{tool} inputSchema must define property '{key}'")
    if not isinstance(properties, dict):
        return errors

    nested_required_keys = nested_required_keys_by_tool.get(tool, {})
    for parent_key, child_keys in nested_required_keys.items():
        parent_schema = properties.get(parent_key)
        if not isinstance(parent_schema, dict):
            continue
        parent_required = parent_schema.get("required")
        parent_properties = parent_schema.get("properties")
        for child_key in child_keys:
            if (
                not isinstance(parent_required, list)
                or child_key not in parent_required
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}' "
                    f"must require key '{child_key}'"
                )
            if (
                not isinstance(parent_properties, dict)
                or child_key not in parent_properties
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}' "
                    f"must define property '{child_key}'"
                )
            child_schema = (
                parent_properties.get(child_key)
                if isinstance(parent_properties, dict)
                else None
            )
            if not isinstance(child_schema, dict):
                continue
            expected_type = nested_child_types_by_tool.get(tool, {}).get(
                (parent_key, child_key)
            )
            if expected_type and expected_type not in _schema_types(
                child_schema.get("type")
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}.{child_key}' "
                    f"type must include {expected_type}"
                )
            expected_item_type = nested_array_item_types_by_tool.get(tool, {}).get(
                (parent_key, child_key)
            )
            item_schema = child_schema.get("items")
            if expected_item_type and (
                not isinstance(item_schema, dict)
                or expected_item_type not in _schema_types(item_schema.get("type"))
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}.{child_key}' "
                    f"items type must include {expected_item_type}"
                )
    if (
        tool == PCG_SPAWN_GRAPH_TOOL
        and isinstance(arguments, dict)
        and "jsonParams" in arguments
    ):
        json_params_schema = properties.get("jsonParams")
        if not isinstance(json_params_schema, dict):
            errors.append(f"{tool} inputSchema must define property 'jsonParams'")
        elif "string" not in _schema_types(json_params_schema.get("type")):
            errors.append(
                f"{tool} inputSchema property 'jsonParams' type must include string"
            )
    for key, expected_types in _tool_specific_required_scalar_types(tool).items():
        key_schema = properties.get(key)
        if not isinstance(key_schema, dict):
            continue
        if set(expected_types).isdisjoint(_schema_types(key_schema.get("type"))):
            expected_label = " or ".join(expected_types)
            errors.append(
                f"{tool} inputSchema property '{key}' type must include "
                f"{expected_label}"
            )
    if tool == NIAGARA_SET_SYSTEM_DATA_TOOL:
        system_data_schema = properties.get("systemData")
        if isinstance(system_data_schema, dict):
            system_data_required = system_data_schema.get("required")
            system_data_properties = system_data_schema.get("properties")
            property_values_schema = (
                system_data_properties.get("propertyValues")
                if isinstance(system_data_properties, dict)
                else None
            )
            if (
                not isinstance(system_data_required, list)
                or "propertyValues" not in system_data_required
            ):
                errors.append(
                    f"{tool} inputSchema property 'systemData' must require "
                    "key 'propertyValues'"
                )
            if not isinstance(property_values_schema, dict):
                errors.append(
                    f"{tool} inputSchema property 'systemData' must define "
                    "property 'propertyValues'"
                )
            elif "string" not in _schema_types(property_values_schema.get("type")):
                errors.append(
                    f"{tool} inputSchema property "
                    "'systemData.propertyValues' type must include string"
                )
    if tool == OBJECT_GET_PROPERTIES_TOOL:
        properties_schema = properties.get("properties")
        if not isinstance(properties_schema, dict):
            errors.append(f"{tool} inputSchema must define property 'properties'")
        elif "array" not in _schema_types(properties_schema.get("type")):
            errors.append(
                f"{tool} inputSchema property 'properties' type must include array"
            )
        else:
            item_schema = properties_schema.get("items")
            if not isinstance(item_schema, dict) or "string" not in _schema_types(
                item_schema.get("type")
            ):
                errors.append(
                    f"{tool} inputSchema property 'properties' items type must "
                    "include string"
                )
    if tool == OBJECT_SET_PROPERTIES_TOOL:
        values_schema = properties.get("values")
        if not isinstance(values_schema, dict):
            errors.append(f"{tool} inputSchema must define property 'values'")
        elif "string" not in _schema_types(values_schema.get("type")):
            errors.append(
                f"{tool} inputSchema property 'values' type must include string"
            )
    return errors


def _tool_specific_required_scalar_types(tool: str) -> dict[str, tuple[str, ...]]:
    return {
        NIAGARA_CREATE_SYSTEM_TOOL: {
            "assetName": ("string",),
            "assetPath": ("string",),
        },
        SEQUENCER_CREATE_SEQUENCE_TOOL: {
            "package_path": ("string",),
            "asset_name": ("string",),
        },
        SEQUENCER_SET_DISPLAY_RATE_TOOL: {
            "numerator": ("integer", "number"),
            "denominator": ("integer", "number"),
        },
        SEQUENCER_SET_PLAYBACK_RANGE_TOOL: {
            "start_frame": ("integer", "number"),
            "end_frame": ("integer", "number"),
        },
        SEQUENCER_SET_WORK_RANGE_TOOL: {
            "start_seconds": ("number", "integer"),
            "end_seconds": ("number", "integer"),
        },
    }.get(tool, {})


def _tool_specific_argument_contract_errors(
    *,
    tool: str,
    arguments: Any,
) -> list[str]:
    if tool == PCG_SPAWN_GRAPH_TOOL:
        return _pcg_spawn_argument_contract_errors(tool, arguments)
    if tool == PCG_EXECUTE_GRAPH_TOOL:
        return _pcg_execute_argument_contract_errors(tool, arguments)
    if tool == NIAGARA_CREATE_SYSTEM_TOOL:
        return _niagara_create_argument_contract_errors(tool, arguments)
    if tool == NIAGARA_SET_SYSTEM_DATA_TOOL:
        return _niagara_set_data_argument_contract_errors(tool, arguments)
    if tool == SEQUENCER_CREATE_SEQUENCE_TOOL:
        return _sequencer_create_argument_contract_errors(tool, arguments)
    if tool in {
        SEQUENCER_OPEN_SEQUENCE_TOOL,
        SEQUENCER_SET_DISPLAY_RATE_TOOL,
        SEQUENCER_SET_PLAYBACK_RANGE_TOOL,
        SEQUENCER_SET_WORK_RANGE_TOOL,
    }:
        return _sequencer_sequence_argument_contract_errors(tool, arguments)
    if tool == SCENE_ADD_FROM_ASSET_TOOL:
        return _scene_add_from_asset_argument_contract_errors(tool, arguments)
    if tool == SCENE_ADD_FROM_CLASS_TOOL:
        return _scene_add_from_class_argument_contract_errors(tool, arguments)
    if tool == CAPTURE_EDITOR_IMAGE_TOOL:
        return _capture_editor_image_argument_contract_errors(tool, arguments)
    if tool == OBJECT_GET_PROPERTIES_TOOL:
        return _object_get_properties_argument_contract_errors(tool, arguments)
    if tool == OBJECT_SET_PROPERTIES_TOOL:
        return _object_set_properties_argument_contract_errors(tool, arguments)
    return []


def _pcg_spawn_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors: list[str] = []
    graph = arguments.get("graph")
    graph_ref_path = graph.get("refPath") if isinstance(graph, dict) else None
    if isinstance(graph_ref_path, str) and graph_ref_path.strip():
        asset_name = graph_ref_path.rstrip("/").rsplit("/", 1)[-1]
        if "." not in asset_name:
            errors.append(f"{tool} arguments.graph.refPath must use Package.AssetName")
    name = arguments.get("name")
    if isinstance(name, str) and name.strip() and not name.startswith(ACTOR_PREFIX):
        errors.append(f"{tool} arguments.name must start with {ACTOR_PREFIX}")
    transform = arguments.get("transform")
    if isinstance(transform, dict):
        for key in ("location", "rotation", "scale"):
            if key not in transform:
                continue
            if not _is_number_triplet(transform.get(key)):
                errors.append(
                    f"{tool} arguments.transform.{key} must contain exactly "
                    "3 numbers"
                )
    if "jsonParams" in arguments:
        errors.extend(
            pcg_json_params_policy_errors(
                arguments.get("jsonParams"),
                f"{tool} arguments.jsonParams",
            )
        )
    return errors


def _pcg_execute_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors: list[str] = []
    volume = arguments.get("pCGVolume")
    ref_path = volume.get("refPath") if isinstance(volume, dict) else None
    if isinstance(ref_path, str) and ref_path.strip():
        if ref_path.startswith("/Game/") and not ref_path.startswith(
            "/Game/AI_Drafts/"
        ):
            errors.append(
                f"{tool} arguments.pCGVolume.refPath must stay under "
                "/Game/AI_Drafts/"
            )
        if not _is_draft_actor_ref(ref_path):
            errors.append(
                f"{tool} arguments.pCGVolume actor must start with "
                f"{ACTOR_PREFIX}"
            )
    return errors


def _niagara_create_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors: list[str] = []
    asset_path = arguments.get("assetPath")
    asset_name = arguments.get("assetName")
    if isinstance(asset_path, str) and isinstance(asset_name, str):
        target_path = f"{asset_path.rstrip('/')}/{asset_name}"
        if not target_path.startswith(WRITE_SCOPE):
            errors.append(
                f"{tool} arguments asset target must stay under {WRITE_SCOPE}"
            )
    template_system = arguments.get("templateSystem")
    template_ref = (
        template_system.get("refPath") if isinstance(template_system, dict) else None
    )
    if isinstance(template_ref, str) and template_ref.startswith("/Game/"):
        if not template_ref.startswith(WRITE_SCOPE):
            errors.append(
                f"{tool} arguments.templateSystem.refPath must stay under "
                f"{WRITE_SCOPE} when it references /Game assets"
            )
    return errors


def _niagara_set_data_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors: list[str] = []
    system = arguments.get("system")
    system_ref = system.get("refPath") if isinstance(system, dict) else None
    if isinstance(system_ref, str) and system_ref.strip() and not system_ref.startswith(
        WRITE_SCOPE
    ):
        errors.append(f"{tool} arguments.system.refPath must stay under {WRITE_SCOPE}")
    system_data = arguments.get("systemData")
    property_values = (
        system_data.get("propertyValues") if isinstance(system_data, dict) else None
    )
    if isinstance(property_values, str) and property_values.strip():
        try:
            parsed = json.loads(property_values)
        except json.JSONDecodeError:
            errors.append(
                f"{tool} arguments.systemData.propertyValues must be a JSON object string"
            )
        else:
            if not isinstance(parsed, dict):
                errors.append(
                    f"{tool} arguments.systemData.propertyValues must be a JSON object string"
                )
    elif isinstance(property_values, str):
        errors.append(
            f"{tool} arguments.systemData.propertyValues must be a non-empty "
            "JSON object string"
        )
    return errors


def _sequencer_create_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    package_path = arguments.get("package_path")
    asset_name = arguments.get("asset_name")
    if isinstance(package_path, str) and isinstance(asset_name, str):
        sequence_path = f"{package_path.rstrip('/')}/{asset_name}"
        if not sequence_path.startswith(WRITE_SCOPE):
            return [
                f"{tool} arguments sequence target must stay under {WRITE_SCOPE}"
            ]
    return []


def _sequencer_sequence_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors: list[str] = []
    sequence = arguments.get("sequence")
    sequence_ref = sequence.get("refPath") if isinstance(sequence, dict) else None
    if isinstance(sequence_ref, str) and sequence_ref.strip():
        if not sequence_ref.startswith(WRITE_SCOPE):
            errors.append(
                f"{tool} arguments.sequence.refPath must stay under {WRITE_SCOPE}"
            )
    if tool == SEQUENCER_SET_DISPLAY_RATE_TOOL:
        numerator = arguments.get("numerator")
        denominator = arguments.get("denominator")
        if isinstance(numerator, (int, float)) and not isinstance(numerator, bool):
            if numerator <= 0:
                errors.append(f"{tool} arguments.numerator must be positive")
        if isinstance(denominator, (int, float)) and not isinstance(denominator, bool):
            if denominator <= 0:
                errors.append(f"{tool} arguments.denominator must be positive")
    elif tool == SEQUENCER_SET_PLAYBACK_RANGE_TOOL:
        start_frame = arguments.get("start_frame")
        end_frame = arguments.get("end_frame")
        if isinstance(start_frame, (int, float)) and not isinstance(start_frame, bool):
            if start_frame < 0:
                errors.append(f"{tool} arguments.start_frame must be non-negative")
        if (
            isinstance(start_frame, (int, float))
            and not isinstance(start_frame, bool)
            and isinstance(end_frame, (int, float))
            and not isinstance(end_frame, bool)
            and end_frame <= start_frame
        ):
            errors.append(
                f"{tool} arguments.end_frame must be greater than start_frame"
            )
    elif tool == SEQUENCER_SET_WORK_RANGE_TOOL:
        start_seconds = arguments.get("start_seconds")
        end_seconds = arguments.get("end_seconds")
        if (
            isinstance(start_seconds, (int, float))
            and not isinstance(start_seconds, bool)
            and start_seconds < 0
        ):
            errors.append(f"{tool} arguments.start_seconds must be non-negative")
        if (
            isinstance(start_seconds, (int, float))
            and not isinstance(start_seconds, bool)
            and isinstance(end_seconds, (int, float))
            and not isinstance(end_seconds, bool)
            and end_seconds <= start_seconds
        ):
            errors.append(
                f"{tool} arguments.end_seconds must be greater than start_seconds"
            )
    return errors


def _scene_add_from_asset_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors = _scene_actor_name_contract_errors(tool, arguments)
    asset_path = arguments.get("asset_path")
    if isinstance(asset_path, str) and asset_path.startswith("/Game/"):
        if not _scene_source_asset_path_allowed(asset_path):
            errors.append(
                f"{tool} arguments.asset_path must stay under {WRITE_SCOPE} "
                "or an allowed source asset prefix"
            )
    return errors


def _scene_source_asset_path_allowed(asset_path: str) -> bool:
    return asset_path.startswith(WRITE_SCOPE) or any(
        asset_path.startswith(prefix)
        for prefix in ALLOWED_SCENE_SOURCE_ASSET_PREFIXES
    )


def _scene_add_from_class_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors = _scene_actor_name_contract_errors(tool, arguments)
    actor_type = arguments.get("actor_type")
    ref_path = actor_type.get("refPath") if isinstance(actor_type, dict) else None
    if isinstance(ref_path, str) and ref_path.startswith("/Game/"):
        if not ref_path.startswith(WRITE_SCOPE):
            errors.append(
                f"{tool} arguments.actor_type.refPath must stay under {WRITE_SCOPE}"
            )
    return errors


def _scene_actor_name_contract_errors(
    tool: str,
    arguments: dict[str, Any],
) -> list[str]:
    name = arguments.get("name")
    if isinstance(name, str) and name.strip() and not name.startswith(ACTOR_PREFIX):
        return [f"{tool} arguments.name must start with {ACTOR_PREFIX}"]
    return []


def _capture_editor_image_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict) or not arguments:
        return []
    return [f"{tool} arguments must be empty for acceptance screenshot capture"]


def _object_get_properties_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors = _object_instance_ref_contract_errors(tool, arguments)
    properties = arguments.get("properties")
    if isinstance(properties, list):
        for index, value in enumerate(properties):
            if not isinstance(value, str) or not value.strip():
                errors.append(
                    f"{tool} arguments.properties[{index}] must be a non-empty string"
                )
    return errors


def _object_set_properties_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors = _object_instance_ref_contract_errors(tool, arguments)
    values = arguments.get("values")
    if isinstance(values, dict) and not values:
        errors.append(f"{tool} arguments.values must be non-empty")
    elif isinstance(values, str) and not values.strip():
        errors.append(f"{tool} arguments.values must be non-empty")
    return errors


def _object_instance_ref_contract_errors(
    tool: str,
    arguments: dict[str, Any],
) -> list[str]:
    instance = arguments.get("instance")
    ref_path = instance.get("refPath") if isinstance(instance, dict) else None
    if isinstance(ref_path, str) and not ref_path.strip():
        return [f"{tool} arguments.instance.refPath must be a non-empty string"]
    return []


def _is_number_triplet(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            for item in value
        )
    )


def _schema_type_shape_errors(
    *,
    tool: str,
    schema: dict[str, Any],
    path: str,
) -> list[str]:
    if "type" not in schema:
        return []

    raw_type = schema["type"]
    errors: list[str] = []
    if not (
        (isinstance(raw_type, str) and raw_type)
        or (
            isinstance(raw_type, list)
            and all(isinstance(item, str) and item for item in raw_type)
        )
    ):
        return [
            f"{tool} {path} type must be a non-empty string or "
            "list of non-empty strings"
        ]

    for expected_type in _schema_types(raw_type):
        if expected_type not in JSON_SCHEMA_TYPES:
            errors.append(
                f"{tool} {path} type contains unsupported JSON type "
                f"'{expected_type}'"
            )
    return errors


def _required_tool_schema_fingerprints(
    required_tools: list[str],
    tool_records: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    fingerprints: list[dict[str, Any]] = []
    for tool in required_tools:
        schema = tool_records.get(tool, {}).get("inputSchema")
        if not isinstance(schema, dict):
            continue
        required = schema.get("required")
        properties = schema.get("properties")
        additional_properties = schema.get("additionalProperties")
        fingerprints.append(
            {
                "tool": tool,
                "input_schema_hash": _stable_hash(schema),
                "top_level_type": _schema_fingerprint_type(schema.get("type")),
                "required_keys": sorted(
                    key for key in required if isinstance(key, str)
                )
                if isinstance(required, list)
                else [],
                "property_keys": sorted(
                    key for key in properties if isinstance(key, str)
                )
                if isinstance(properties, dict)
                else [],
                "additional_properties": (
                    additional_properties
                    if isinstance(additional_properties, bool)
                    else None
                ),
            }
        )
    return fingerprints


def _schema_fingerprint_type(value: Any) -> str | list[str]:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return ""


def _schema_value_errors(
    *,
    tool: str,
    value: Any,
    schema: dict[str, Any],
    path: str,
) -> list[str]:
    errors: list[str] = []
    expected_types = _schema_types(schema.get("type"))
    if expected_types and not _value_matches_schema_types(value, expected_types):
        expected = "/".join(expected_types)
        actual = _json_type_name(value)
        return [f"{tool} {path} expected {expected}, got {actual}"]

    if isinstance(value, dict):
        required = schema.get("required")
        if isinstance(required, list):
            for key in required:
                if isinstance(key, str) and key not in value:
                    errors.append(f"{tool} {path} missing required key '{key}'")

        properties = schema.get("properties")
        properties = properties if isinstance(properties, dict) else {}
        if schema.get("additionalProperties") is False:
            for key in sorted(set(value) - set(properties)):
                errors.append(f"{tool} {path} has unsupported key '{key}'")
        elif isinstance(schema.get("additionalProperties"), dict):
            additional_properties = schema["additionalProperties"]
            for key in sorted(set(value) - set(properties)):
                errors.extend(
                    _schema_value_errors(
                        tool=tool,
                        value=value[key],
                        schema=additional_properties,
                        path=f"{path}.{key}",
                    )
                )

        for key, subschema in properties.items():
            if key not in value or not isinstance(key, str):
                continue
            if isinstance(subschema, dict):
                errors.extend(
                    _schema_value_errors(
                        tool=tool,
                        value=value[key],
                        schema=subschema,
                        path=f"{path}.{key}",
                    )
                )

    if isinstance(value, list):
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                errors.extend(
                    _schema_value_errors(
                        tool=tool,
                        value=item,
                        schema=item_schema,
                        path=f"{path}[{index}]",
                    )
                )

    return errors


def _schema_types(value: Any) -> list[str]:
    if isinstance(value, str) and value:
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str) and item]
    return []


def _value_matches_schema_types(value: Any, expected_types: list[str]) -> bool:
    return any(
        _value_matches_schema_type(value, expected)
        for expected in expected_types
    )


def _value_matches_schema_type(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
        )
    if expected_type == "null":
        return value is None
    return True


def _json_type_name(value: Any) -> str:
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if value is None:
        return "null"
    return type(value).__name__


def _required_operation_tools(plan: dict[str, Any]) -> list[str]:
    return _dedupe_strings(
        [
            tool
            for operation in plan.get("operations") or []
            if isinstance(operation, dict)
            for tool in _operation_required_tools(operation)
        ]
    )


def _operation_required_tools(operation: dict[str, Any]) -> list[str]:
    tool = operation.get("tool")
    if isinstance(tool, str) and tool.strip():
        if (
            _is_lighting_environment_configure_operation(operation)
            and not _lighting_environment_configure_uses_actor_ref(operation)
        ):
            return [OBJECT_GET_PROPERTIES_TOOL, tool]
        return [tool]
    return []


def _execute_operations(
    plan: dict[str, Any],
    mcp_client: Any,
    trace_dir: Path,
) -> tuple[list[dict[str, Any]], list[str], list[str], list[dict[str, str]]]:
    tool_calls: list[dict[str, Any]] = []
    blockers: list[str] = []
    screenshots: list[str] = []
    new_actors: list[dict[str, str]] = []
    resolved_light_components: dict[tuple[str, str], dict[str, str]] = {}
    sequence_bindings: dict[str, dict[str, Any]] = {}
    sequence_tracks: dict[str, dict[str, str]] = {}
    sequence_sections: dict[str, dict[str, str]] = {}

    for operation in plan.get("operations") or []:
        tool = operation["tool"]
        arguments = operation["arguments"]
        if _is_sequence_actor_binding_operation(operation):
            dynamic_calls, dynamic_blockers = _execute_sequence_actor_binding(
                operation=operation,
                mcp_client=mcp_client,
                new_actors=new_actors,
                sequence_bindings=sequence_bindings,
            )
            tool_calls.extend(dynamic_calls)
            blockers.extend(dynamic_blockers)
            if blockers:
                break
            continue
        if _is_sequence_animation_track_operation(operation):
            dynamic_calls, dynamic_blockers = _execute_sequence_animation_track(
                operation=operation,
                mcp_client=mcp_client,
                sequence_bindings=sequence_bindings,
                sequence_tracks=sequence_tracks,
            )
            tool_calls.extend(dynamic_calls)
            blockers.extend(dynamic_blockers)
            if blockers:
                break
            continue
        if _is_sequence_animation_section_operation(operation):
            dynamic_calls, dynamic_blockers = _execute_sequence_animation_section(
                operation=operation,
                mcp_client=mcp_client,
                sequence_tracks=sequence_tracks,
                sequence_sections=sequence_sections,
            )
            tool_calls.extend(dynamic_calls)
            blockers.extend(dynamic_blockers)
            if blockers:
                break
            continue
        if _is_sequence_animation_section_configure_operation(operation):
            dynamic_calls, dynamic_blockers = _execute_sequence_animation_section_configure(
                operation=operation,
                mcp_client=mcp_client,
                sequence_sections=sequence_sections,
            )
            tool_calls.extend(dynamic_calls)
            blockers.extend(dynamic_blockers)
            if blockers:
                break
            continue
        if _is_light_component_resolve_operation(operation):
            dynamic_calls, dynamic_blockers = _execute_light_component_resolve(
                operation=operation,
                mcp_client=mcp_client,
                new_actors=new_actors,
                resolved_light_components=resolved_light_components,
            )
            tool_calls.extend(dynamic_calls)
            blockers.extend(dynamic_blockers)
            if blockers:
                break
            continue
        if _is_light_component_configure_operation(operation):
            dynamic_calls, dynamic_blockers = _execute_light_component_configure(
                operation=operation,
                mcp_client=mcp_client,
                resolved_light_components=resolved_light_components,
            )
            tool_calls.extend(dynamic_calls)
            blockers.extend(dynamic_blockers)
            if blockers:
                break
            continue
        if _is_lighting_environment_configure_operation(operation):
            dynamic_calls, dynamic_blockers = (
                _execute_lighting_environment_configure(
                    operation=operation,
                    mcp_client=mcp_client,
                    new_actors=new_actors,
                    resolved_component_refs=resolved_light_components,
                )
            )
            tool_calls.extend(dynamic_calls)
            blockers.extend(dynamic_blockers)
            if blockers:
                break
            continue

        try:
            result = mcp_client.call_tool(tool, arguments)
        except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
            error = str(exc)
            tool_calls.append(
                {
                    "tool": tool,
                    "args": arguments,
                    "result": None,
                    "error": error,
                }
            )
            blockers.append(f"{tool} failed: {error}")
            break

        result_error = _mcp_tool_result_error_message(result)
        if result_error is not None:
            tool_calls.append(
                {
                    "tool": tool,
                    "args": arguments,
                    "result": result,
                    "error": result_error,
                }
            )
            blockers.append(f"{tool} returned MCP error: {result_error}")
            break

        screenshot_path: Path | None = None
        if operation.get("screenshot") is True:
            try:
                screenshot_path = _persist_screenshot_result(
                    result,
                    trace_dir=trace_dir,
                    index=len(screenshots) + 1,
                    name=operation.get("screenshot_name"),
                )
            except ValueError as exc:
                blockers.append(f"{tool} screenshot capture failed: {exc}")

        if operation.get("captures_actor_ref") is True:
            try:
                new_actors.append(_captured_actor_record(operation, result))
            except ValueError as exc:
                blockers.append(f"{tool} actor capture failed: {exc}")

        tool_calls.append(
            {
                "tool": tool,
                "args": arguments,
                "result": result,
                "error": None,
            }
        )

        if screenshot_path is not None:
            screenshots.append(str(screenshot_path))
        if blockers:
            break

    return tool_calls, blockers, screenshots, new_actors


def _execute_sequence_actor_binding(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    new_actors: list[dict[str, str]],
    sequence_bindings: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    actor_label = _operation_actor_label(operation)
    actor_ref_path = _captured_actor_ref_for_label(new_actors, actor_label)
    if not actor_ref_path:
        return [], [
            f"{operation.get('kind', '<unknown>')} requires captured actor ref "
            f"for label {actor_label}"
        ]

    arguments = {"actors": [{"refPath": actor_ref_path}]}
    tool_call, blocker, result = _call_mcp_tool_for_dynamic_operation(
        mcp_client,
        SEQUENCER_ADD_ACTORS_TOOL,
        arguments,
    )
    if blocker is not None:
        return [tool_call], [blocker]

    binding = _extract_sequence_binding(result)
    if not binding:
        return [tool_call], [
            f"{SEQUENCER_ADD_ACTORS_TOOL} did not return a Sequencer binding "
            f"for {actor_label}"
        ]
    sequence_bindings[actor_label] = binding
    return [tool_call], []


def _execute_sequence_animation_track(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    sequence_bindings: dict[str, dict[str, Any]],
    sequence_tracks: dict[str, dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    actor_label = _operation_actor_label(operation)
    binding = sequence_bindings.get(actor_label)
    if binding is None:
        return [], [
            f"{operation.get('kind', '<unknown>')} requires sequence binding "
            f"for label {actor_label}"
        ]

    source_arguments = operation.get("arguments")
    track_type = (
        source_arguments.get("track_type")
        if isinstance(source_arguments, dict)
        else None
    )
    arguments = {"binding": binding, "track_type": track_type}
    tool_call, blocker, result = _call_mcp_tool_for_dynamic_operation(
        mcp_client,
        SEQUENCER_ADD_TRACK_TO_BINDING_TOOL,
        arguments,
    )
    if blocker is not None:
        return [tool_call], [blocker]

    track_ref_path = _extract_ref_path(result)
    if not track_ref_path:
        return [tool_call], [
            f"{SEQUENCER_ADD_TRACK_TO_BINDING_TOOL} did not return track refPath "
            f"for {actor_label}"
        ]
    sequence_tracks[actor_label] = {"refPath": track_ref_path}
    return [tool_call], []


def _execute_sequence_animation_section(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    sequence_tracks: dict[str, dict[str, str]],
    sequence_sections: dict[str, dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    actor_label = _operation_actor_label(operation)
    track_ref = sequence_tracks.get(actor_label)
    if track_ref is None:
        return [], [
            f"{operation.get('kind', '<unknown>')} requires animation track "
            f"for label {actor_label}"
        ]

    arguments = {"track": track_ref}
    tool_call, blocker, result = _call_mcp_tool_for_dynamic_operation(
        mcp_client,
        SEQUENCER_ADD_SECTION_TOOL,
        arguments,
    )
    if blocker is not None:
        return [tool_call], [blocker]

    section_ref_path = _extract_ref_path(result)
    if not section_ref_path:
        return [tool_call], [
            f"{SEQUENCER_ADD_SECTION_TOOL} did not return section refPath "
            f"for {actor_label}"
        ]
    sequence_sections[actor_label] = {"refPath": section_ref_path}
    return [tool_call], []


def _execute_sequence_animation_section_configure(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    sequence_sections: dict[str, dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    actor_label = _operation_actor_label(operation)
    section_ref = sequence_sections.get(actor_label)
    if section_ref is None:
        return [], [
            f"{operation.get('kind', '<unknown>')} requires animation section "
            f"for label {actor_label}"
        ]

    source_arguments = operation.get("arguments")
    if not isinstance(source_arguments, dict):
        return [], [
            f"{operation.get('kind', '<unknown>')} arguments must be a dict"
        ]
    arguments = dict(source_arguments)
    arguments["section"] = section_ref
    tool = str(operation.get("tool") or "")
    tool_call, blocker, _ = _call_mcp_tool_for_dynamic_operation(
        mcp_client,
        tool,
        arguments,
    )
    if blocker is not None:
        return [tool_call], [blocker]
    return [tool_call], []


def _execute_light_component_resolve(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    new_actors: list[dict[str, str]],
    resolved_light_components: dict[tuple[str, str], dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    actor_label = _light_component_actor_label(operation)
    component_property = _light_component_property_names(operation)[0]
    actor_ref_path = _captured_actor_ref_for_label(new_actors, actor_label)
    if not actor_ref_path:
        return [], [
            f"{operation.get('kind', '<unknown>')} requires captured actor ref "
            f"for label {actor_label}"
        ]

    arguments = _runtime_light_component_get_properties_arguments(
        operation,
        actor_ref={"refPath": actor_ref_path},
    )
    tool_call, blocker, result = _call_mcp_tool_for_dynamic_operation(
        mcp_client,
        OBJECT_GET_PROPERTIES_TOOL,
        arguments,
    )
    tool_calls = [tool_call]
    if blocker is not None:
        return tool_calls, [blocker]

    component_ref_path = _extract_named_property_ref_path(result, component_property)
    if not component_ref_path:
        return tool_calls, [
            f"{OBJECT_GET_PROPERTIES_TOOL} did not return "
            f"{component_property} refPath for {actor_label}"
        ]
    resolved_light_components[(actor_label, component_property)] = {
        "refPath": component_ref_path
    }
    return tool_calls, []


def _execute_light_component_configure(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    resolved_light_components: dict[tuple[str, str], dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    actor_label = _light_component_actor_label(operation)
    component_property = _light_component_property_name(operation)
    component_ref = resolved_light_components.get((actor_label, component_property))
    if component_ref is None:
        return [], [
            f"{operation.get('kind', '<unknown>')} requires resolved "
            f"{component_property} for label {actor_label}"
        ]

    arguments = _runtime_light_component_set_properties_arguments(
        operation,
        component_ref=component_ref,
    )
    tool_call, blocker, _ = _call_mcp_tool_for_dynamic_operation(
        mcp_client,
        OBJECT_SET_PROPERTIES_TOOL,
        arguments,
    )
    if blocker is not None:
        return [tool_call], [blocker]
    return [tool_call], []


def _execute_lighting_environment_configure(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    new_actors: list[dict[str, str]],
    resolved_component_refs: dict[tuple[str, str], dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    actor_label = _light_component_actor_label(operation)
    component_property = _light_component_property_name(operation)
    actor_ref_path = _captured_actor_ref_for_label(new_actors, actor_label)
    if not actor_ref_path:
        return [], [
            f"{operation.get('kind', '<unknown>')} requires captured actor ref "
            f"for label {actor_label}"
        ]

    if _lighting_environment_configure_uses_actor_ref(operation):
        return _execute_lighting_environment_set_properties(
            operation=operation,
            mcp_client=mcp_client,
            instance_ref={"refPath": actor_ref_path},
        )

    tool_calls: list[dict[str, Any]] = []
    component_ref = resolved_component_refs.get((actor_label, component_property))
    if component_ref is None:
        resolve_arguments = {
            "instance": {"refPath": actor_ref_path},
            "properties": [component_property],
        }
        tool_call, blocker, result = _call_mcp_tool_for_dynamic_operation(
            mcp_client,
            OBJECT_GET_PROPERTIES_TOOL,
            resolve_arguments,
        )
        tool_calls.append(tool_call)
        if blocker is not None:
            return tool_calls, [blocker]
        component_ref_path = _extract_named_property_ref_path(
            result,
            component_property,
        )
        if not component_ref_path:
            return tool_calls, [
                f"{OBJECT_GET_PROPERTIES_TOOL} did not return "
                f"{component_property} refPath for {actor_label}"
            ]
        component_ref = {"refPath": component_ref_path}
        resolved_component_refs[(actor_label, component_property)] = component_ref

    set_calls, blockers = _execute_lighting_environment_set_properties(
        operation=operation,
        mcp_client=mcp_client,
        instance_ref=component_ref,
    )
    return [*tool_calls, *set_calls], blockers


def _execute_lighting_environment_set_properties(
    *,
    operation: dict[str, Any],
    mcp_client: Any,
    instance_ref: dict[str, str],
) -> tuple[list[dict[str, Any]], list[str]]:
    arguments = _runtime_light_component_set_properties_arguments(
        operation,
        component_ref=instance_ref,
    )
    tool_call, blocker, _ = _call_mcp_tool_for_dynamic_operation(
        mcp_client,
        OBJECT_SET_PROPERTIES_TOOL,
        arguments,
    )
    if blocker is not None:
        return [tool_call], [blocker]
    return [tool_call], []


def _runtime_light_component_get_properties_arguments(
    operation: dict[str, Any],
    *,
    actor_ref: dict[str, str],
) -> dict[str, Any]:
    return {
        "instance": actor_ref,
        "properties": _light_component_property_names(operation),
    }


def _runtime_light_component_set_properties_arguments(
    operation: dict[str, Any],
    *,
    component_ref: dict[str, str],
) -> dict[str, Any]:
    return {
        "instance": component_ref,
        "values": _light_component_values_json(operation),
    }


def _call_mcp_tool_for_dynamic_operation(
    mcp_client: Any,
    tool: str,
    arguments: dict[str, Any],
) -> tuple[dict[str, Any], str | None, Any]:
    try:
        result = mcp_client.call_tool(tool, arguments)
    except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
        error = str(exc)
        return (
            {
                "tool": tool,
                "args": arguments,
                "result": None,
                "error": error,
            },
            f"{tool} failed: {error}",
            None,
        )

    result_error = _mcp_tool_result_error_message(result)
    if result_error is not None:
        return (
            {
                "tool": tool,
                "args": arguments,
                "result": result,
                "error": result_error,
            },
            f"{tool} returned MCP error: {result_error}",
            result,
        )
    return (
        {
            "tool": tool,
            "args": arguments,
            "result": result,
            "error": None,
        },
        None,
        result,
    )


def _captured_actor_ref_for_label(
    new_actors: list[dict[str, str]],
    actor_label: str,
) -> str:
    for actor in reversed(new_actors):
        if _actor_label(actor) == actor_label:
            return _actor_ref_path(actor)
    return ""


def _operation_actor_label(operation: dict[str, Any]) -> str:
    value = operation.get("actor_label")
    return value.strip() if isinstance(value, str) else ""


def _extract_sequence_binding(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return _extract_sequence_binding(parsed)
    if isinstance(value, list):
        for item in value:
            binding = _extract_sequence_binding(item)
            if binding:
                return binding
        return {}
    if isinstance(value, dict):
        if _is_sequence_binding(value):
            return dict(value)
        return_value = value.get("returnValue")
        binding = _extract_sequence_binding(return_value)
        if binding:
            return binding
        content = value.get("content")
        if isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    continue
                text = item.get("text")
                if not isinstance(text, str):
                    continue
                binding = _extract_sequence_binding(text)
                if binding:
                    return binding
    return {}


def _is_sequence_binding(value: dict[str, Any]) -> bool:
    binding_id = value.get("bindingId")
    sequence = value.get("sequence")
    return (
        isinstance(binding_id, str)
        and bool(binding_id.strip())
        and isinstance(sequence, dict)
        and isinstance(sequence.get("refPath"), str)
        and bool(sequence["refPath"].strip())
    )


def _extract_ref_path(value: Any) -> str:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return ""
        return _extract_ref_path(parsed)
    if isinstance(value, dict):
        ref_path = value.get("refPath")
        if isinstance(ref_path, str) and ref_path.strip():
            return ref_path
        return_value = value.get("returnValue")
        nested = _extract_ref_path(return_value)
        if nested:
            return nested
        content = value.get("content")
        if isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    continue
                text = item.get("text")
                if not isinstance(text, str):
                    continue
                nested = _extract_ref_path(text)
                if nested:
                    return nested
    return ""


def _extract_named_property_ref_path(value: Any, property_name: str) -> str:
    property_value = _extract_named_property_value(value, property_name)
    return _ref_path_from_property_value(property_value)


def _extract_named_property_value(value: Any, property_name: str) -> Any:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return None
        return _extract_named_property_value(parsed, property_name)
    if isinstance(value, dict):
        if property_name in value:
            return value[property_name]
        return_value = value.get("returnValue")
        nested = _extract_named_property_value(return_value, property_name)
        if nested:
            return nested
        content = value.get("content")
        if isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    continue
                text = item.get("text")
                if not isinstance(text, str):
                    continue
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError:
                    continue
                nested = _extract_named_property_value(parsed, property_name)
                if nested:
                    return nested
    return None


def _ref_path_from_property_value(value: Any) -> str:
    if isinstance(value, dict):
        ref_path = value.get("refPath")
        if isinstance(ref_path, str) and ref_path.strip():
            return ref_path
        return_value = value.get("returnValue")
        nested = _ref_path_from_property_value(return_value)
        if nested:
            return nested
    if isinstance(value, str) and value.strip():
        return value.strip()
    return ""


def _captured_actor_record(
    operation: dict[str, Any],
    result: Any,
) -> dict[str, str]:
    ref_path = _extract_actor_ref_path(result)
    if not ref_path:
        raise ValueError("tool result did not include an actor refPath")
    arguments = operation.get("arguments")
    label = operation.get("actor_label")
    if not isinstance(label, str) or not label.strip():
        label = arguments.get("name") if isinstance(arguments, dict) else ""
    label = label if isinstance(label, str) else ""
    if not (_is_draft_actor_ref(ref_path) or _is_draft_actor_label(label)):
        raise ValueError(
            f"created actor must have {ACTOR_PREFIX} refPath or label: {ref_path}"
        )
    return {
        "refPath": ref_path,
        **({"label": label} if label else {}),
        **(
            {"source_operation": str(operation["kind"])}
            if operation.get("kind")
            else {}
        ),
    }


def _extract_actor_ref_path(value: Any) -> str:
    if isinstance(value, dict):
        ref_path = value.get("refPath")
        if isinstance(ref_path, str) and ref_path.strip():
            return ref_path
        return_value = value.get("returnValue")
        nested = _extract_actor_ref_path(return_value)
        if nested:
            return nested
        content = value.get("content")
        if isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    continue
                text = item.get("text")
                if not isinstance(text, str):
                    continue
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError:
                    continue
                nested = _extract_actor_ref_path(parsed)
                if nested:
                    return nested
    return ""


def _mcp_tool_result_error_message(result: Any) -> str | None:
    if not isinstance(result, dict) or result.get("isError") is not True:
        return None
    content = result.get("content")
    messages: list[str] = []
    if isinstance(content, list):
        for item in content:
            if not isinstance(item, dict):
                continue
            text = item.get("text")
            if isinstance(text, str) and text.strip():
                messages.append(text.strip())
    if messages:
        return " | ".join(messages)
    return "MCP tool returned isError=true"


def _persist_screenshot_result(
    result: dict[str, Any],
    *,
    trace_dir: Path,
    index: int,
    name: Any = None,
) -> Path:
    image = _extract_image_payload(result)
    if image is None:
        raise ValueError("tool result did not include an editor image")

    try:
        image_bytes = base64.b64decode(image["data"], validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("tool result included invalid base64 image data") from exc

    screenshot_dir = trace_dir / "screenshots"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    screenshot_stem = _screenshot_stem(name, index=index)
    screenshot_path = (
        screenshot_dir / f"{screenshot_stem}.{_mime_extension(image['mimeType'])}"
    )
    screenshot_path.write_bytes(image_bytes)
    return screenshot_path


def _screenshot_stem(name: Any, *, index: int) -> str:
    if isinstance(name, str) and name.strip():
        stem = re.sub(r"[^A-Za-z0-9_.-]+", "-", name.strip()).strip(".-")
        if stem:
            return stem[:80]
    return f"shot-{index:03d}"


def _extract_image_payload(result: dict[str, Any]) -> dict[str, str] | None:
    if not isinstance(result, dict):
        return None

    if _is_image_payload(result):
        return result

    return_value = result.get("returnValue")
    if isinstance(return_value, dict):
        if _is_image_payload(return_value):
            return return_value
        image = return_value.get("image")
        if isinstance(image, dict) and _is_image_payload(image):
            return image

    content = result.get("content")
    if isinstance(content, list):
        for item in content:
            if not isinstance(item, dict) or not isinstance(item.get("text"), str):
                continue
            try:
                parsed = json.loads(item["text"])
            except json.JSONDecodeError:
                continue
            image = _extract_image_payload(parsed)
            if image is not None:
                return image

    return None


def _is_image_payload(value: dict[str, Any]) -> bool:
    return isinstance(value.get("mimeType"), str) and isinstance(
        value.get("data"), str
    )


def _mime_extension(mime_type: str) -> str:
    if mime_type == "image/png":
        return "png"
    if mime_type == "image/jpeg":
        return "jpg"
    if mime_type == "image/webp":
        return "webp"
    return "bin"


def _write_blocker_report(
    root: Path,
    trace_id: str,
    blockers: list[str],
    tool_calls: list[dict[str, Any]],
    approval_request_path: Path | None = None,
) -> Path:
    blocker_dir = root / "blockers"
    blocker_dir.mkdir(parents=True, exist_ok=True)
    blocker_path = blocker_dir / f"{trace_id}.md"
    lines = [
        f"# Amara Blocker {trace_id}",
        "",
        "## Blockers",
        *[f"- {blocker}" for blocker in blockers],
        "",
        "## Tool Calls",
        "```json",
        json.dumps(tool_calls, ensure_ascii=False, indent=2),
        "```",
        "",
    ]
    if approval_request_path is not None:
        lines.extend(
            [
                "## Approval Request",
                "",
                (
                    "A dangerous-tool approval request was generated, but "
                    "automatic execute remains blocked."
                ),
                "",
                f"- {approval_request_path}",
                "",
            ]
        )
    blocker_path.write_text("\n".join(lines), encoding="utf-8")
    return blocker_path


def _write_approval_request_json(
    *,
    trace_dir: Path,
    approval_request: dict[str, Any],
) -> Path:
    approval_path = trace_dir / "approval_request.json"
    _write_json(approval_path, approval_request)
    return approval_path


def _write_approval_request_markdown(
    *,
    trace_dir: Path,
    approval_request: dict[str, Any],
) -> Path:
    markdown_path = trace_dir / "approval_request.md"
    lines = [
        f"# Dangerous Tool Approval Request {approval_request['trace_id']}",
        "",
        "automatic execute remains blocked until a separate signed human review exists.",
        "",
        f"- Request ID: {approval_request['request_id']}",
        f"- Status: {approval_request['status']}",
        f"- Shot ID: {approval_request['shot_id']}",
        f"- Plan hash: {approval_request['plan_hash']}",
        "- Required review: " + ", ".join(approval_request["required_review"]),
        (
            "- Required reviewer: "
            f"{approval_request['signature']['required_reviewer']}"
        ),
        (
            "- Signable payload hash: "
            f"{approval_request['signature']['signable_payload_hash']}"
        ),
        "",
        "## Blocked Operations",
        "",
        "| Index | Kind | Safety | Tool | Arguments Hash |",
        "| --- | --- | --- | --- | --- |",
    ]
    for operation in approval_request["blocked_operations"]:
        lines.append(
            "| {index} | {kind} | {safety} | {tool} | {arguments_hash} |".format(
                index=operation["index"],
                kind=operation["kind"],
                safety=operation["safety_class"],
                tool=operation["tool"],
                arguments_hash=operation["arguments_hash"],
            )
        )
    lines.extend(
        [
            "",
            "## Blockers",
            "",
            *[f"- {blocker}" for blocker in approval_request["blockers"]],
            "",
        ]
    )
    markdown_path.write_text("\n".join(lines), encoding="utf-8")
    return markdown_path


def _status(execute: bool, blockers: list[str]) -> str:
    if blockers:
        return "blocked"
    return "executed" if execute else "dry_run"


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
