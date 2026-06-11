"""Probe whether the S40 NDC handler surface is reachable through runtime context.

This S41 probe does not write payload variables, read Data Channels, or render
frames. It uses S18/S37/S38/S39/S40 evidence as inputs, then tests whether a
non-null NiagaraDataChannelHandler can be acquired from world, subsystem, asset,
or nearby runtime surfaces. A zero-count writer allocation is attempted only if
a handler object is acquired.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


ROOT = Path("D:/workspace/ue5-niagara/amara-research")
DEFAULT_S18 = ROOT / "toon/ue_ndc_toon_impact_bridge.latest.json"
DEFAULT_S37 = ROOT / "toon/ue_ndc_runtime_write_receipt_probe.latest.json"
DEFAULT_S38 = ROOT / "toon/ue_ndc_runtime_context_diagnostics.latest.json"
DEFAULT_S39 = ROOT / "toon/ue_ndc_runtime_layout_reference_probe.latest.json"
DEFAULT_S40 = ROOT / "toon/ue_ndc_runtime_asset_internals_probe.latest.json"
DEFAULT_OUTPUT = ROOT / "toon/ue_ndc_runtime_handler_context_probe.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s41/s41_ndc_runtime_handler_context_probe.json"

CHANNEL_ASSET_PATH = "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact"
CHANNEL_NAME = "NDC_ToonImpact"

HANDLER_METHOD_CANDIDATES = [
    "get_data_channel_handler",
    "get_niagara_data_channel_handler",
    "find_data_channel_handler",
    "get_world_data_channel_handler",
    "get_data_channel_manager",
    "get_data_channel",
    "get_handler",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def s18_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_BRIDGE_REPORT", str(DEFAULT_S18)))


def s37_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_WRITE_RECEIPT_REPORT", str(DEFAULT_S37)))


def s38_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_CONTEXT_DIAGNOSTICS_REPORT", str(DEFAULT_S38)))


def s39_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_LAYOUT_REFERENCE_REPORT", str(DEFAULT_S39)))


def s40_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_ASSET_INTERNALS_REPORT", str(DEFAULT_S40)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_HANDLER_CONTEXT_OUTPUT", str(DEFAULT_OUTPUT)))


def run_copy_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S41_NDC_RUNTIME_HANDLER_CONTEXT_REPORT", str(DEFAULT_RUN_COPY)))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def object_class_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return getattr(obj, "__name__", type(obj).__name__)


def object_path_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_path_name()
    except Exception:
        return None


def summarize_result(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (bool, int, float, str)):
        return value
    path = object_path_name(value)
    class_name = object_class_name(value)
    if path or class_name:
        return {"type": class_name, "path": path}
    text = repr(value)
    return text if len(text) <= 300 else text[:297] + "..."


def public_member_count(obj: Any) -> int:
    if obj is None:
        return 0
    return sum(1 for name in dir(obj) if not name.startswith("_"))


def make_call_attempt(
    attempt_id: str,
    call: str,
    status: str,
    result: Any = None,
    error: str | None = None,
) -> dict[str, Any]:
    return {
        "attempt_id": attempt_id,
        "call": call,
        "status": status,
        "result": summarize_result(result),
        "error": error,
    }


def is_handler(obj: Any) -> bool:
    class_name = object_class_name(obj) or ""
    return "NiagaraDataChannelHandler" in class_name


def is_writer(obj: Any) -> bool:
    class_name = object_class_name(obj) or ""
    return "NiagaraDataChannelWriter" in class_name


def load_asset(asset_path: str):
    leaf = asset_path.rsplit("/", 1)[-1]
    variants = [asset_path, f"{asset_path}.{leaf}"]
    for candidate in variants:
        try:
            if unreal.EditorAssetLibrary.does_asset_exist(candidate):
                asset = unreal.EditorAssetLibrary.load_asset(candidate)
                if asset is not None:
                    return asset
        except Exception:
            pass
        try:
            asset = unreal.load_asset(candidate)
            if asset is not None:
                return asset
        except Exception:
            pass
    return None


def editor_world() -> tuple[Any, list[dict[str, Any]]]:
    attempts: list[dict[str, Any]] = []
    subsystem_class = getattr(unreal, "UnrealEditorSubsystem", None)
    if subsystem_class is not None and hasattr(unreal, "get_editor_subsystem"):
        try:
            subsystem = unreal.get_editor_subsystem(subsystem_class)
            world = subsystem.get_editor_world()
            attempts.append(make_call_attempt(
                "editor_world_from_unreal_editor_subsystem",
                "UnrealEditorSubsystem.get_editor_world",
                "succeeded" if world is not None else "failed",
                world,
                None if world is not None else "returned None",
            ))
            if world is not None:
                return world, attempts
        except Exception as exc:
            attempts.append(make_call_attempt(
                "editor_world_from_unreal_editor_subsystem",
                "UnrealEditorSubsystem.get_editor_world",
                "failed",
                None,
                error_text(exc),
            ))
    level_library = getattr(unreal, "EditorLevelLibrary", None)
    if level_library is not None and hasattr(level_library, "get_editor_world"):
        try:
            world = level_library.get_editor_world()
            attempts.append(make_call_attempt(
                "editor_world_from_editor_level_library",
                "EditorLevelLibrary.get_editor_world",
                "succeeded" if world is not None else "failed",
                world,
                None if world is not None else "returned None",
            ))
            if world is not None:
                return world, attempts
        except Exception as exc:
            attempts.append(make_call_attempt(
                "editor_world_from_editor_level_library",
                "EditorLevelLibrary.get_editor_world",
                "failed",
                None,
                error_text(exc),
            ))
    return None, attempts


def game_instance_from_world(world: Any, attempts: list[dict[str, Any]]) -> Any:
    if world is None:
        attempts.append(make_call_attempt(
            "game_instance_from_world",
            "World.get_game_instance",
            "blocked",
            None,
            "world is None",
        ))
        return None
    method = getattr(world, "get_game_instance", None)
    if not callable(method):
        attempts.append(make_call_attempt(
            "game_instance_from_world",
            "World.get_game_instance",
            "skipped",
            None,
            "method is not exposed",
        ))
        return None
    try:
        game_instance = method()
        attempts.append(make_call_attempt(
            "game_instance_from_world",
            "World.get_game_instance",
            "succeeded" if game_instance is not None else "failed",
            game_instance,
            None if game_instance is not None else "returned None",
        ))
        return game_instance
    except Exception as exc:
        attempts.append(make_call_attempt(
            "game_instance_from_world",
            "World.get_game_instance",
            "failed",
            None,
            error_text(exc),
        ))
        return None


def construct_handler_attempts() -> tuple[Any, list[dict[str, Any]]]:
    attempts: list[dict[str, Any]] = []
    handler_class = getattr(unreal, "NiagaraDataChannelHandler", None)
    if handler_class is None:
        attempts.append(make_call_attempt(
            "construct_niagara_data_channel_handler",
            "unreal.NiagaraDataChannelHandler()",
            "blocked",
            None,
            "class is not exposed",
        ))
        return None, attempts
    try:
        handler = handler_class()
        attempts.append(make_call_attempt(
            "construct_niagara_data_channel_handler",
            "unreal.NiagaraDataChannelHandler()",
            "succeeded" if handler is not None else "failed",
            handler,
            None if handler is not None else "returned None",
        ))
        return handler if is_handler(handler) else None, attempts
    except Exception as exc:
        attempts.append(make_call_attempt(
            "construct_niagara_data_channel_handler",
            "unreal.NiagaraDataChannelHandler()",
            "failed",
            None,
            error_text(exc),
        ))
        return None, attempts


def subsystem_handler_attempts() -> tuple[Any, list[dict[str, Any]]]:
    attempts: list[dict[str, Any]] = []
    handler_class = getattr(unreal, "NiagaraDataChannelHandler", None)
    if handler_class is None:
        return None, [
            make_call_attempt(
                "handler_editor_subsystem",
                "unreal.get_editor_subsystem(NiagaraDataChannelHandler)",
                "blocked",
                None,
                "class is not exposed",
            )
        ]
    for function_name, attempt_id in [
        ("get_editor_subsystem", "handler_editor_subsystem"),
        ("get_engine_subsystem", "handler_engine_subsystem"),
    ]:
        function = getattr(unreal, function_name, None)
        call_name = f"unreal.{function_name}(NiagaraDataChannelHandler)"
        if not callable(function):
            attempts.append(make_call_attempt(attempt_id, call_name, "skipped", None, "function is not exposed"))
            continue
        try:
            candidate = function(handler_class)
            attempts.append(make_call_attempt(
                attempt_id,
                call_name,
                "succeeded" if candidate is not None else "failed",
                candidate,
                None if candidate is not None else "returned None",
            ))
            if is_handler(candidate):
                return candidate, attempts
        except Exception as exc:
            attempts.append(make_call_attempt(attempt_id, call_name, "failed", None, error_text(exc)))
    return None, attempts


def no_arg_handler_method_attempts(owner_label: str, owner: Any) -> tuple[Any, list[dict[str, Any]]]:
    attempts: list[dict[str, Any]] = []
    if owner is None:
        attempts.append(make_call_attempt(
            f"{owner_label}_handler_surface_blocked",
            f"{owner_label}.handler_candidate_methods",
            "blocked",
            None,
            f"{owner_label} is None",
        ))
        return None, attempts
    handler = None
    for method_name in HANDLER_METHOD_CANDIDATES:
        method = getattr(owner, method_name, None)
        call_name = f"{owner_label}.{method_name}()"
        attempt_id = f"{owner_label}_{method_name}"
        if not callable(method):
            attempts.append(make_call_attempt(attempt_id, call_name, "skipped", None, "method is not exposed"))
            continue
        try:
            candidate = method()
            attempts.append(make_call_attempt(
                attempt_id,
                call_name,
                "succeeded" if candidate is not None else "failed",
                candidate,
                None if candidate is not None else "returned None",
            ))
            if handler is None and is_handler(candidate):
                handler = candidate
        except Exception as exc:
            attempts.append(make_call_attempt(attempt_id, call_name, "failed", None, error_text(exc)))
    return handler, attempts


def writer_num(writer: Any, attempts: list[dict[str, Any]]) -> int | None:
    method = getattr(writer, "num", None)
    if not callable(method):
        return None
    try:
        count = int(method())
        attempts.append(make_call_attempt("handler_writer_num", "NiagaraDataChannelWriter.num()", "succeeded", count, None))
        return count
    except Exception as exc:
        attempts.append(make_call_attempt("handler_writer_num", "NiagaraDataChannelWriter.num()", "failed", None, error_text(exc)))
        return None


def construct_search_parameters() -> Any:
    cls = getattr(unreal, "NiagaraDataChannelSearchParameters", None)
    if cls is None:
        return None
    try:
        search_params = cls()
    except Exception:
        return None
    for prop, value in [
        ("location", unreal.Vector(0.0, 0.0, 120.0)),
        ("override_location", True),
    ]:
        try:
            search_params.set_editor_property(prop, value)
        except Exception:
            pass
    return search_params


def attempt_handler_zero_count_writer(
    handler: Any,
    world: Any,
    channel_asset: Any,
    attempts: list[dict[str, Any]],
) -> tuple[bool, bool, Any, int | None]:
    method = getattr(handler, "get_data_channel_writer", None)
    call_name = "NiagaraDataChannelHandler.get_data_channel_writer"
    if not callable(method):
        attempts.append(make_call_attempt(
            "handler_get_data_channel_writer",
            call_name,
            "blocked",
            None,
            "method is not callable",
        ))
        return False, False, None, None
    search_params = construct_search_parameters()
    arg_sets = [
        (search_params, 0, True, True, True, "Amara S41 NDC handler zero-count writer probe"),
        (world, search_params, 0, True, True, True, "Amara S41 NDC handler zero-count writer probe"),
        (channel_asset, search_params, 0, True, True, True, "Amara S41 NDC handler zero-count writer probe"),
        (0, True, True, True, "Amara S41 NDC handler zero-count writer probe"),
        (),
    ]
    for index, args in enumerate(arg_sets):
        attempt_id = f"handler_get_data_channel_writer_args_{index}"
        try:
            writer = method(*args)
            attempts.append(make_call_attempt(
                attempt_id,
                f"{call_name}(args_{index})",
                "succeeded" if writer is not None else "failed",
                writer,
                None if writer is not None else "returned None",
            ))
            if is_writer(writer):
                return True, True, writer, writer_num(writer, attempts)
        except Exception as exc:
            attempts.append(make_call_attempt(attempt_id, f"{call_name}(args_{index})", "failed", None, error_text(exc)))
    return True, False, None, None


def s18_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    target = report["target"]
    contract = report["payload_contract"]
    return {
        "exists": s18_path().is_file(),
        "path": norm(s18_path()),
        "evidence_level": summary["highest_evidence_level"],
        "primitive_id": contract["primitive_id"],
        "operation_id": target["operation_id"],
        "shot_id": target["shot_id"],
        "target_sequence": target["sequence"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "frame_range": contract["frame_range"],
        "channel_name": contract["channel_name"],
        "payloads": contract["payloads"],
        "listener_asset_exists": bool(summary["listener_asset_exists"]),
        "binding_manifest_written": bool(summary["binding_manifest_written"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "runtime_data_channel_receipt": False,
        "visible_niagara": False,
        "final_toon_quality_verified": False,
    }


def s37_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s37_path().is_file(),
        "path": norm(s37_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "channel_asset_exists": bool(summary["channel_asset_exists"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_writer_created": bool(summary["runtime_writer_created"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_read_attempted": bool(summary["runtime_read_attempted"]),
        "runtime_data_channel_read_count": summary["runtime_data_channel_read_count"],
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "primary_blocker": summary["primary_blocker"],
    }


def s38_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s38_path().is_file(),
        "path": norm(s38_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "method_diagnostic_count": int(summary["method_diagnostic_count"]),
        "struct_diagnostic_count": int(summary["struct_diagnostic_count"]),
        "asset_property_probe_count": int(summary["asset_property_probe_count"]),
        "layout_signal_count": int(summary["layout_signal_count"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_writer_created": bool(summary["runtime_writer_created"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def s39_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s39_path().is_file(),
        "path": norm(s39_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "reference_attempt_count": int(summary["reference_attempt_count"]),
        "search_parameter_attempt_count": int(summary["search_parameter_attempt_count"]),
        "asset_property_read_count": int(summary["asset_property_read_count"]),
        "layout_reference_configured": bool(summary["layout_reference_configured"]),
        "writer_creation_attempted": bool(summary["writer_creation_attempted"]),
        "writer_count_requested": summary["writer_count_requested"],
        "runtime_writer_created": bool(summary["runtime_writer_created"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def s40_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s40_path().is_file(),
        "path": norm(s40_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "unreal_symbol_count": int(summary["unreal_symbol_count"]),
        "class_probe_count": int(summary["class_probe_count"]),
        "asset_property_probe_count": int(summary["asset_property_probe_count"]),
        "asset_member_probe_count": int(summary["asset_member_probe_count"]),
        "asset_registry_tag_count": int(summary["asset_registry_tag_count"]),
        "handler_surface_detected": bool(summary["handler_surface_detected"]),
        "data_channel_internal_object_detected": bool(summary["data_channel_internal_object_detected"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def blockers_from_attempts(attempts: list[dict[str, Any]]) -> list[str]:
    blockers: list[str] = []
    for attempt in attempts:
        if attempt.get("status") in {"failed", "blocked"} and attempt.get("error"):
            blockers.append(f"{attempt['call']}: {attempt['error']}")
    return blockers


def build_report() -> dict[str, Any]:
    s18 = load_json(s18_path())
    s37 = load_json(s37_path())
    s38 = load_json(s38_path())
    s39 = load_json(s39_path())
    s40 = load_json(s40_path())
    s18_source = s18_source_entry(s18)
    s37_source = s37_source_entry(s37)
    s38_source = s38_source_entry(s38)
    s39_source = s39_source_entry(s39)
    s40_source = s40_source_entry(s40)

    channel_asset = load_asset(CHANNEL_ASSET_PATH)
    world, world_attempts = editor_world()
    game_instance = game_instance_from_world(world, world_attempts)

    handler = None
    handler_attempts: list[dict[str, Any]] = []
    constructed_handler, attempts = construct_handler_attempts()
    handler_attempts.extend(attempts)
    handler = constructed_handler
    if handler is None:
        subsystem_handler, attempts = subsystem_handler_attempts()
        handler_attempts.extend(attempts)
        handler = subsystem_handler
    for owner_label, owner in [
        ("World", world),
        ("GameInstance", game_instance),
        ("NiagaraDataChannelAsset", channel_asset),
    ]:
        if handler is not None:
            break
        candidate, attempts = no_arg_handler_method_attempts(owner_label, owner)
        handler_attempts.extend(attempts)
        handler = candidate

    handler_method_attempts: list[dict[str, Any]] = []
    zero_count_writer_attempted = False
    runtime_writer_created = False
    runtime_writer_num = None
    if handler is not None:
        (
            zero_count_writer_attempted,
            runtime_writer_created,
            _writer,
            runtime_writer_num,
        ) = attempt_handler_zero_count_writer(
            handler,
            world,
            channel_asset,
            handler_method_attempts,
        )

    handler_acquired = handler is not None
    blockers = blockers_from_attempts(handler_attempts + handler_method_attempts)
    if not handler_acquired:
        blockers.append("S41 did not acquire a non-null NiagaraDataChannelHandler from any tested context.")

    if channel_asset is None:
        evidence = "ndc_runtime_handler_context_probe_blocked"
        primary_diagnostic = "S41 could not load NDC_ToonImpact for handler/context diagnostics."
    elif runtime_writer_created:
        evidence = "ndc_runtime_handler_context_writer_created_no_payload"
        primary_diagnostic = (
            "S41 acquired a handler and allocated a zero-count writer; the next "
            "gate must prove payload write and receipt before rendering."
        )
    elif handler_acquired:
        evidence = "ndc_runtime_handler_context_handler_acquired_no_writer"
        primary_diagnostic = (
            "S41 acquired a handler but did not allocate a zero-count writer."
        )
    else:
        evidence = "ndc_runtime_handler_context_no_handler_acquired"
        primary_diagnostic = (
            "S41 tested world/library/subsystem handler acquisition surfaces "
            "but did not acquire a non-null NiagaraDataChannelHandler."
        )

    handler_context_probe = {
        "contract_version": "toon-ndc-runtime-handler-context-probe-v1",
        "implementation_surface": "unreal_python_ndc_handler_context_acquisition",
        "channel_name": CHANNEL_NAME,
        "channel_asset_path": CHANNEL_ASSET_PATH,
        "channel_asset_exists": channel_asset is not None,
        "channel_asset_class": object_class_name(channel_asset),
        "handler_surface_detected": bool(s40_source["handler_surface_detected"]),
        "world_context_attempts": world_attempts,
        "handler_acquisition_attempts": handler_attempts,
        "handler_acquired": handler_acquired,
        "handler_object_class": object_class_name(handler),
        "handler_public_member_count": public_member_count(handler),
        "handler_method_attempts": handler_method_attempts,
        "zero_count_writer_attempted": zero_count_writer_attempted,
        "writer_count_requested": 0 if zero_count_writer_attempted else None,
        "runtime_writer_created": runtime_writer_created,
        "runtime_writer_num": runtime_writer_num,
        "runtime_payload_write_attempted": False,
        "runtime_payload_write_succeeded": False,
        "runtime_read_attempted": False,
        "runtime_data_channel_read_count": None,
        "runtime_data_channel_receipt": False,
        "impact_frame_rendered": False,
        "blockers": blockers,
    }
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "ndc_runtime_handler_context_probe",
        "plan_trace_id": s18["plan_trace_id"],
        "styleboard_id": s18["styleboard_id"],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18_source,
            "s37_ndc_runtime_write_receipt_probe": s37_source,
            "s38_ndc_runtime_context_diagnostics": s38_source,
            "s39_ndc_runtime_layout_reference_probe": s39_source,
            "s40_ndc_runtime_asset_internals_probe": s40_source,
        },
        "target": {
            "primitive_id": s18_source["primitive_id"],
            "operation_id": s18_source["operation_id"],
            "shot_id": s18_source["shot_id"],
            "target_sequence": s18_source["target_sequence"],
            "channel_name": CHANNEL_NAME,
            "channel_asset_path": CHANNEL_ASSET_PATH,
            "payload_count": int(s18_source["payload_count"]),
            "expected_event_count": int(s18_source["expected_event_count"]),
        },
        "handler_context_probe": handler_context_probe,
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 5,
            "payload_count": int(s18_source["payload_count"]),
            "expected_event_count": int(s18_source["expected_event_count"]),
            "world_context_attempt_count": len(world_attempts),
            "handler_acquisition_attempt_count": len(handler_attempts),
            "handler_method_attempt_count": len(handler_method_attempts),
            "handler_surface_detected": handler_context_probe["handler_surface_detected"],
            "handler_acquired": handler_acquired,
            "zero_count_writer_attempted": zero_count_writer_attempted,
            "writer_count_requested": handler_context_probe["writer_count_requested"],
            "runtime_writer_created": runtime_writer_created,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": primary_diagnostic,
            "boundary": (
                "NDC runtime handler/context probe only; it records attempts to "
                "obtain a handler from world, library, subsystem, asset, or nearby "
                "runtime surfaces. It does not prove runtime Data Channel receipt, "
                "payload write success, impact frame render, visible Niagara, MRG "
                "AOV output, production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Find a non-legacy runtime API or valid world context that returns a handler.",
            "Attempt payload writes only after a non-null writer allocation is proven.",
            "Prove runtime Data Channel receipt with positive read-count or payload validation before rendering impact frames.",
        ],
    }


def main() -> None:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run_path = run_copy_path()
    run_path.parent.mkdir(parents=True, exist_ok=True)
    run_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S41 NDC runtime handler/context probe wrote {path}")
    unreal.log(f"Amara S41 NDC runtime handler/context probe wrote {run_path}")


main()
