"""Probe NDC reference/search context setup after the S37/S38 writer blocker.

This S39 probe does not write payload variables or render frames. It configures
the Python-exposed NiagaraDataChannelReference and NiagaraDataChannelSearchParameters
inputs, then optionally performs a zero-count writer allocation to see whether
configured context changes the S37 writer blocker.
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
DEFAULT_OUTPUT = ROOT / "toon/ue_ndc_runtime_layout_reference_probe.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s39/s39_ndc_runtime_layout_reference_probe.json"

CHANNEL_ASSET_PATH = "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact"
CHANNEL_NAME = "NDC_ToonImpact"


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


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_LAYOUT_REFERENCE_OUTPUT", str(DEFAULT_OUTPUT)))


def run_copy_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S39_NDC_RUNTIME_LAYOUT_REFERENCE_REPORT", str(DEFAULT_RUN_COPY)))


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
        return type(obj).__name__


def object_path_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_path_name()
    except Exception:
        return None


def summarize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return value
    if hasattr(value, "x") and hasattr(value, "y") and hasattr(value, "z"):
        try:
            return {"x": float(value.x), "y": float(value.y), "z": float(value.z)}
        except Exception:
            pass
    if isinstance(value, (list, tuple)):
        return {
            "type": type(value).__name__,
            "length": len(value),
            "preview": [summarize_value(item) for item in list(value)[:3]],
        }
    path = object_path_name(value)
    class_name = object_class_name(value)
    if path or class_name:
        return {"type": class_name, "path": path}
    text = repr(value)
    return text if len(text) <= 300 else text[:297] + "..."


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
                "UnrealEditorSubsystem.get_editor_world",
                "succeeded" if world is not None else "failed",
                object_class_name(world),
                None if world is not None else "returned None",
            ))
            if world is not None:
                return world, attempts
        except Exception as exc:
            attempts.append(make_call_attempt(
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
                "EditorLevelLibrary.get_editor_world",
                "succeeded" if world is not None else "failed",
                object_class_name(world),
                None if world is not None else "returned None",
            ))
            if world is not None:
                return world, attempts
        except Exception as exc:
            attempts.append(make_call_attempt(
                "EditorLevelLibrary.get_editor_world",
                "failed",
                None,
                error_text(exc),
            ))
    return None, attempts


def construct_unreal(name: str):
    cls = getattr(unreal, name, None)
    if cls is None:
        return None
    try:
        return cls()
    except Exception:
        return None


def read_property(obj: Any, name: str) -> dict[str, Any]:
    if obj is None:
        return {"property": name, "status": "missing", "value": None, "error": "object is None"}
    try:
        value = obj.get_editor_property(name)
        return {"property": name, "status": "found", "value": summarize_value(value), "error": None}
    except Exception as first_exc:
        try:
            value = getattr(obj, name)
            if callable(value):
                return {
                    "property": name,
                    "status": "missing",
                    "value": None,
                    "error": "attribute exists but is callable",
                }
            return {"property": name, "status": "found", "value": summarize_value(value), "error": None}
        except Exception:
            return {
                "property": name,
                "status": "missing",
                "value": None,
                "error": error_text(first_exc),
            }


def make_attempt(
    attempt_id: str,
    target_object: str,
    prop: str,
    operation: str,
    status: str,
    value: Any = None,
    error: str | None = None,
) -> dict[str, Any]:
    return {
        "attempt_id": attempt_id,
        "target_object": target_object,
        "property": prop,
        "operation": operation,
        "status": status,
        "value": summarize_value(value),
        "error": error,
    }


def set_property_attempt(
    obj: Any,
    attempt_id: str,
    target_object: str,
    prop: str,
    value: Any,
) -> dict[str, Any]:
    if obj is None:
        return make_attempt(
            attempt_id,
            target_object,
            prop,
            "set_editor_property",
            "blocked",
            None,
            f"{target_object} instance was not created",
        )
    try:
        obj.set_editor_property(prop, value)
        readback = read_property(obj, prop)
        return make_attempt(
            attempt_id,
            target_object,
            prop,
            "set_editor_property",
            "succeeded",
            readback.get("value"),
            None,
        )
    except Exception as exc:
        return make_attempt(
            attempt_id,
            target_object,
            prop,
            "set_editor_property",
            "failed",
            summarize_value(value),
            error_text(exc),
        )


def make_call_attempt(call: str, status: str, result: Any = None, error: str | None = None) -> dict[str, Any]:
    return {
        "call": call,
        "status": status,
        "result": result,
        "error": error,
    }


def first_method(container: Any, candidates: list[str]):
    if container is None:
        return None
    for name in candidates:
        method = getattr(container, name, None)
        if callable(method):
            return method
    return None


def writer_num(writer: Any, call_attempts: list[dict[str, Any]]) -> int | None:
    method = first_method(writer, ["num"])
    if method is None:
        return None
    try:
        count = int(method())
        call_attempts.append(make_call_attempt("unreal.NiagaraDataChannelWriter.num", "succeeded", count, None))
        return count
    except Exception as exc:
        call_attempts.append(make_call_attempt("unreal.NiagaraDataChannelWriter.num", "failed", None, error_text(exc)))
        return None


def attempt_zero_count_writer(
    world: Any,
    channel_asset: Any,
    search_params: Any,
    call_attempts: list[dict[str, Any]],
) -> tuple[bool, bool, Any]:
    library = getattr(unreal, "NiagaraDataChannelLibrary", None)
    method = first_method(library, ["write_to_niagara_data_channel"])
    call_name = "unreal.NiagaraDataChannelLibrary.write_to_niagara_data_channel"
    if method is None:
        call_attempts.append(make_call_attempt(call_name, "blocked", None, "write method is not callable"))
        return True, False, None
    missing = []
    if world is None:
        missing.append("world")
    if channel_asset is None:
        missing.append("channel_asset")
    if search_params is None:
        missing.append("search_parameters")
    if missing:
        call_attempts.append(make_call_attempt(call_name, "blocked", None, f"missing prerequisites: {', '.join(missing)}"))
        return True, False, None
    try:
        writer = method(
            world,
            channel_asset,
            search_params,
            0,
            True,
            True,
            True,
            "Amara S39 NDC runtime layout/reference zero-count writer probe",
        )
        call_attempts.append(make_call_attempt(
            call_name,
            "succeeded" if writer is not None else "failed",
            object_class_name(writer),
            None if writer is not None else "returned None",
        ))
        return True, writer is not None, writer
    except Exception as exc:
        call_attempts.append(make_call_attempt(call_name, "failed", None, error_text(exc)))
        return True, False, None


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


def blocker_list(
    reference_attempts: list[dict[str, Any]],
    search_attempts: list[dict[str, Any]],
    call_attempts: list[dict[str, Any]],
) -> list[str]:
    blockers = []
    for attempt in reference_attempts + search_attempts:
        if attempt.get("status") in {"failed", "blocked"} and attempt.get("error"):
            blockers.append(f"{attempt['target_object']}.{attempt['property']}: {attempt['error']}")
    for attempt in call_attempts:
        if attempt.get("status") in {"failed", "blocked"} and attempt.get("error"):
            blockers.append(f"{attempt['call']}: {attempt['error']}")
    return blockers


def build_report() -> dict[str, Any]:
    s18 = load_json(s18_path())
    s37 = load_json(s37_path())
    s38 = load_json(s38_path())
    s18_source = s18_source_entry(s18)
    s37_source = s37_source_entry(s37)
    s38_source = s38_source_entry(s38)

    channel_asset = load_asset(CHANNEL_ASSET_PATH)
    search_params = construct_unreal("NiagaraDataChannelSearchParameters")
    access_context = construct_unreal("NDCAccessContextInst")
    data_channel_reference = construct_unreal("NiagaraDataChannelReference")

    reference_attempts = [
        set_property_attempt(
            data_channel_reference,
            "reference_data_channel",
            "NiagaraDataChannelReference",
            "data_channel",
            channel_asset,
        ),
        set_property_attempt(
            data_channel_reference,
            "reference_custom_access_context",
            "NiagaraDataChannelReference",
            "custom_access_context",
            True,
        ),
        set_property_attempt(
            data_channel_reference,
            "reference_access_context",
            "NiagaraDataChannelReference",
            "access_context",
            access_context,
        ),
    ]
    search_attempts = [
        set_property_attempt(
            search_params,
            "search_location",
            "NiagaraDataChannelSearchParameters",
            "location",
            unreal.Vector(0.0, 0.0, 120.0),
        ),
        set_property_attempt(
            search_params,
            "search_override_location",
            "NiagaraDataChannelSearchParameters",
            "override_location",
            True,
        ),
    ]
    asset_reads = [read_property(channel_asset, "data_channel")]
    data_channel_succeeded = any(
        item["property"] == "data_channel" and item["status"] == "succeeded"
        for item in reference_attempts
    )
    search_succeeded = any(
        item["property"] in {"location", "override_location"} and item["status"] == "succeeded"
        for item in search_attempts
    )
    layout_reference_configured = bool(data_channel_succeeded and search_succeeded)

    call_attempts: list[dict[str, Any]] = []
    writer_creation_attempted = False
    writer_created = False
    writer = None
    writer_count = None
    if layout_reference_configured:
        world, world_attempts = editor_world()
        call_attempts.extend(world_attempts)
        writer_creation_attempted, writer_created, writer = attempt_zero_count_writer(
            world,
            channel_asset,
            search_params,
            call_attempts,
        )
        writer_count = writer_num(writer, call_attempts) if writer_created else None

    blockers = blocker_list(reference_attempts, search_attempts, call_attempts)
    if writer_created:
        evidence = "ndc_runtime_layout_reference_writer_created_no_payload"
        primary_diagnostic = (
            "S39 configured NDC reference/search inputs and allocated a zero-count writer, "
            "but it did not write payloads or prove receipt."
        )
    elif layout_reference_configured:
        evidence = "ndc_runtime_layout_reference_configured_no_writer"
        if not blockers:
            blockers.append("Configured NDC reference/search inputs, but zero-count writer allocation returned no writer.")
        primary_diagnostic = (
            "S39 configured NDC reference/search inputs but zero-count writer allocation still returned None."
        )
    else:
        evidence = "ndc_runtime_layout_reference_probe_blocked"
        if not blockers:
            blockers.append("NDC reference/search inputs could not be configured.")
        primary_diagnostic = (
            "S39 could not configure enough NDC reference/search inputs to retry writer allocation."
        )

    reference_probe = {
        "contract_version": "toon-ndc-runtime-layout-reference-probe-v1",
        "implementation_surface": "unreal_python_ndc_reference_context_assignment",
        "channel_name": CHANNEL_NAME,
        "channel_asset_path": CHANNEL_ASSET_PATH,
        "channel_asset_exists": channel_asset is not None,
        "channel_asset_class": object_class_name(channel_asset),
        "search_parameters_created": search_params is not None,
        "access_context_created": access_context is not None,
        "data_channel_reference_created": data_channel_reference is not None,
        "reference_attempts": reference_attempts,
        "search_parameter_attempts": search_attempts,
        "asset_property_reads": asset_reads,
        "layout_reference_configured": layout_reference_configured,
        "writer_creation_attempted": writer_creation_attempted,
        "writer_count_requested": 0 if writer_creation_attempted else None,
        "runtime_writer_created": writer_created,
        "runtime_writer_num": writer_count,
        "runtime_payload_write_attempted": False,
        "runtime_payload_write_succeeded": False,
        "runtime_read_attempted": False,
        "runtime_data_channel_read_count": None,
        "runtime_data_channel_receipt": False,
        "impact_frame_rendered": False,
        "call_attempts": call_attempts,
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
        "mode": "ndc_runtime_layout_reference_probe",
        "plan_trace_id": s18["plan_trace_id"],
        "styleboard_id": s18["styleboard_id"],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18_source,
            "s37_ndc_runtime_write_receipt_probe": s37_source,
            "s38_ndc_runtime_context_diagnostics": s38_source,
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
        "reference_probe": reference_probe,
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 3,
            "payload_count": int(s18_source["payload_count"]),
            "expected_event_count": int(s18_source["expected_event_count"]),
            "reference_attempt_count": len(reference_attempts),
            "search_parameter_attempt_count": len(search_attempts),
            "asset_property_read_count": len(asset_reads),
            "layout_reference_configured": layout_reference_configured,
            "writer_creation_attempted": writer_creation_attempted,
            "writer_count_requested": reference_probe["writer_count_requested"],
            "runtime_writer_created": writer_created,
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
                "NDC runtime layout/reference probe only; it records reference "
                "and search context assignment attempts plus optional zero-count "
                "writer allocation. It does not prove runtime Data Channel "
                "receipt, payload write success, impact frame render, visible "
                "Niagara, MRG AOV output, production compositing quality, or "
                "final toon quality."
            ),
        },
        "remaining_gates": [
            "Find why configured reference/search context does or does not allocate a writer.",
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
    unreal.log(f"Amara S39 NDC runtime layout/reference probe wrote {path}")
    unreal.log(f"Amara S39 NDC runtime layout/reference probe wrote {run_path}")


main()
