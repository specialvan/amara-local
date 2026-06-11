"""Probe runtime Niagara Data Channel write/read feasibility for S37.

This probe intentionally stops short of rendering. It loads the S18 NDC payload
contract and S36 impact-frame reuse manifest, inspects the Unreal Python NDC
runtime surface, attempts writer/read-count calls when prerequisites are
available, and records blockers without claiming receipt unless a read count
proves it.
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
DEFAULT_S36 = ROOT / "toon/ue_ndc_impact_frame_reuse_manifest.latest.json"
DEFAULT_OUTPUT = ROOT / "toon/ue_ndc_runtime_write_receipt_probe.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s37/s37_ndc_runtime_write_receipt_probe.json"

CHANNEL_ASSET_PATH = "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact"
CHANNEL_NAME = "NDC_ToonImpact"

CLASS_CANDIDATES = [
    "NiagaraDataChannelAsset",
    "NiagaraDataChannel",
    "NiagaraDataChannelHandler",
    "NiagaraDataChannelReader",
    "NiagaraDataChannelWriter",
]

STRUCT_CANDIDATES = [
    "NiagaraDataChannelSearchParameters",
    "NDCAccessContextInst",
    "NiagaraDataChannelReference",
]

LIBRARY_CANDIDATES = [
    "NiagaraDataChannelLibrary",
]

LIBRARY_METHOD_CANDIDATES = {
    "NiagaraDataChannelLibrary.write_to_niagara_data_channel": [
        "write_to_niagara_data_channel",
        "write_to_niagara_data_channel_legacy",
    ],
    "NiagaraDataChannelLibrary.read_from_niagara_data_channel": [
        "read_from_niagara_data_channel",
        "read_from_niagara_data_channel_legacy",
    ],
    "NiagaraDataChannelLibrary.get_data_channel_element_count": [
        "get_data_channel_element_count",
        "get_data_channel_element_count_legacy",
    ],
    "NiagaraDataChannelLibrary.get_niagara_data_channel": [
        "get_niagara_data_channel",
    ],
    "NiagaraDataChannelLibrary.write_to_niagara_data_channel_with_context": [
        "write_to_niagara_data_channel_with_context",
        "write_to_niagara_data_channel__with_context",
    ],
    "NiagaraDataChannelLibrary.read_from_niagara_data_channel_with_context": [
        "read_from_niagara_data_channel_with_context",
        "read_from_niagara_data_channel__with_context",
    ],
}

WRITER_METHOD_CANDIDATES = {
    "NiagaraDataChannelWriter.num": ["num"],
    "NiagaraDataChannelWriter.write_position": ["write_position"],
    "NiagaraDataChannelWriter.write_vector": ["write_vector"],
    "NiagaraDataChannelWriter.write_float": ["write_float"],
    "NiagaraDataChannelWriter.write_int": ["write_int"],
}

READER_METHOD_CANDIDATES = {
    "NiagaraDataChannelReader.num": ["num"],
    "NiagaraDataChannelReader.read_position": ["read_position"],
    "NiagaraDataChannelReader.read_float": ["read_float"],
    "NiagaraDataChannelReader.read_int": ["read_int"],
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def s18_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_BRIDGE_REPORT", str(DEFAULT_S18)))


def s36_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_FRAME_REUSE_MANIFEST_REPORT", str(DEFAULT_S36)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_WRITE_RECEIPT_OUTPUT", str(DEFAULT_OUTPUT)))


def run_copy_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S37_NDC_RUNTIME_WRITE_RECEIPT_REPORT", str(DEFAULT_RUN_COPY)))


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


def has_unreal_name(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(container: Any, candidates: list[str]) -> bool:
    return first_method(container, candidates) is not None


def first_method(container: Any, candidates: list[str]):
    if container is None:
        return None
    for name in candidates:
        method = getattr(container, name, None)
        if callable(method):
            return method
    return None


def candidate_methods(container: Any, terms: list[str]) -> list[str]:
    if container is None:
        return []
    names = []
    for name in dir(container):
        lowered = name.lower()
        if any(term in lowered for term in terms):
            names.append(name)
    return sorted(names)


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
            attempts.append({
                "call": "UnrealEditorSubsystem.get_editor_world",
                "status": "succeeded" if world is not None else "failed",
                "result": object_class_name(world),
                "error": None if world is not None else "returned None",
            })
            if world is not None:
                return world, attempts
        except Exception as exc:
            attempts.append({
                "call": "UnrealEditorSubsystem.get_editor_world",
                "status": "failed",
                "result": None,
                "error": error_text(exc),
            })
    level_library = getattr(unreal, "EditorLevelLibrary", None)
    if level_library is not None and hasattr(level_library, "get_editor_world"):
        try:
            world = level_library.get_editor_world()
            attempts.append({
                "call": "EditorLevelLibrary.get_editor_world",
                "status": "succeeded" if world is not None else "failed",
                "result": object_class_name(world),
                "error": None if world is not None else "returned None",
            })
            if world is not None:
                return world, attempts
        except Exception as exc:
            attempts.append({
                "call": "EditorLevelLibrary.get_editor_world",
                "status": "failed",
                "result": None,
                "error": error_text(exc),
            })
    return None, attempts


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


def s36_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s36_path().is_file(),
        "path": norm(s36_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "assigned_payload_count": int(summary["assigned_payload_count"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "impact_frame_reuse_manifest": bool(summary["impact_frame_reuse_manifest"]),
        "runtime_payload_write": bool(summary["runtime_payload_write"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "render_layer_aov_output": bool(summary["render_layer_aov_output"]),
        "mrg_aov_output": bool(summary["mrg_aov_output"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def api_surface() -> dict[str, Any]:
    library = getattr(unreal, "NiagaraDataChannelLibrary", None)
    writer = getattr(unreal, "NiagaraDataChannelWriter", None)
    reader = getattr(unreal, "NiagaraDataChannelReader", None)
    methods: dict[str, bool] = {}
    for key, candidates in LIBRARY_METHOD_CANDIDATES.items():
        methods[key] = method_exists(library, candidates)
    for key, candidates in WRITER_METHOD_CANDIDATES.items():
        methods[key] = method_exists(writer, candidates)
    for key, candidates in READER_METHOD_CANDIDATES.items():
        methods[key] = method_exists(reader, candidates)
    return {
        "classes": {name: has_unreal_name(name) for name in CLASS_CANDIDATES},
        "structs": {name: has_unreal_name(name) for name in STRUCT_CANDIDATES},
        "libraries": {name: has_unreal_name(name) for name in LIBRARY_CANDIDATES},
        "methods": methods,
        "callable_method_count": sum(1 for value in methods.values() if value),
        "discovered_library_methods": candidate_methods(library, ["data_channel", "niagara"]),
        "discovered_writer_methods": candidate_methods(writer, ["write", "num"]),
        "discovered_reader_methods": candidate_methods(reader, ["read", "num"]),
    }


def make_attempt(call: str, status: str, result: Any = None, error: str | None = None) -> dict[str, Any]:
    return {
        "call": call,
        "status": status,
        "result": result,
        "error": error,
    }


def make_search_parameters(surface: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    if surface["structs"].get("NiagaraDataChannelSearchParameters") is not True:
        return None, make_attempt(
            "unreal.NiagaraDataChannelSearchParameters()",
            "blocked",
            None,
            "NiagaraDataChannelSearchParameters is not exposed to Unreal Python.",
        )
    try:
        search_params = unreal.NiagaraDataChannelSearchParameters()
        return search_params, make_attempt(
            "unreal.NiagaraDataChannelSearchParameters()",
            "succeeded",
            object_class_name(search_params),
            None,
        )
    except Exception as exc:
        return None, make_attempt(
            "unreal.NiagaraDataChannelSearchParameters()",
            "failed",
            None,
            error_text(exc),
        )


def attempt_write(
    world: Any,
    channel_asset: Any,
    search_params: Any,
    payloads: list[dict[str, Any]],
    call_attempts: list[dict[str, Any]],
) -> tuple[Any, bool]:
    library = getattr(unreal, "NiagaraDataChannelLibrary", None)
    method = first_method(
        library,
        LIBRARY_METHOD_CANDIDATES["NiagaraDataChannelLibrary.write_to_niagara_data_channel"],
    )
    call_name = "unreal.NiagaraDataChannelLibrary.write_to_niagara_data_channel"
    if method is None:
        call_attempts.append(make_attempt(call_name, "blocked", None, "write method is not callable"))
        return None, False
    missing = []
    if world is None:
        missing.append("world")
    if channel_asset is None:
        missing.append("channel_asset")
    if search_params is None:
        missing.append("search_parameters")
    if missing:
        call_attempts.append(make_attempt(call_name, "blocked", None, f"missing prerequisites: {', '.join(missing)}"))
        return None, False
    try:
        writer = method(
            world,
            channel_asset,
            search_params,
            len(payloads),
            True,
            True,
            True,
            "Amara S37 NDC runtime write/read probe",
        )
        call_attempts.append(make_attempt(
            call_name,
            "succeeded" if writer is not None else "failed",
            object_class_name(writer),
            None if writer is not None else "returned None",
        ))
        return writer, writer is not None
    except Exception as exc:
        call_attempts.append(make_attempt(call_name, "failed", None, error_text(exc)))
        return None, False


def writer_num(writer: Any, call_attempts: list[dict[str, Any]]) -> int | None:
    method = first_method(writer, WRITER_METHOD_CANDIDATES["NiagaraDataChannelWriter.num"])
    if method is None:
        return None
    try:
        count = int(method())
        call_attempts.append(make_attempt("unreal.NiagaraDataChannelWriter.num", "succeeded", count, None))
        return count
    except Exception as exc:
        call_attempts.append(make_attempt("unreal.NiagaraDataChannelWriter.num", "failed", None, error_text(exc)))
        return None


def write_payloads(writer: Any, payloads: list[dict[str, Any]], call_attempts: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], bool]:
    if writer is None:
        return [], False
    write_position = first_method(writer, WRITER_METHOD_CANDIDATES["NiagaraDataChannelWriter.write_position"])
    write_float = first_method(writer, WRITER_METHOD_CANDIDATES["NiagaraDataChannelWriter.write_float"])
    write_int = first_method(writer, WRITER_METHOD_CANDIDATES["NiagaraDataChannelWriter.write_int"])
    records: list[dict[str, Any]] = []
    all_succeeded = True
    for payload in payloads:
        index = int(payload["event_index"])
        calls: list[str] = []
        status = "succeeded"
        error = None
        try:
            if write_position is not None:
                pos = payload["position"]
                write_position("Position", index, unreal.Vector(float(pos["x"]), float(pos["y"]), float(pos["z"])))
                calls.append("write_position:Position")
            if write_float is not None:
                write_float("Intensity", index, float(payload["intensity"]))
                calls.append("write_float:Intensity")
            if write_int is not None:
                write_int("EventIndex", index, index)
                calls.append("write_int:EventIndex")
            if not calls:
                status = "skipped"
                error = "No writer variable methods were callable."
                all_succeeded = False
        except Exception as exc:
            status = "failed"
            error = error_text(exc)
            all_succeeded = False
        records.append({
            "payload_id": payload["payload_id"],
            "event_index": index,
            "status": status,
            "write_calls": calls,
            "error": error,
        })
    if records:
        call_attempts.append(make_attempt(
            "unreal.NiagaraDataChannelWriter payload variable writes",
            "succeeded" if all_succeeded else "failed",
            {"record_count": len(records)},
            None if all_succeeded else "one or more payload writes failed or were skipped",
        ))
    return records, all_succeeded


def attempt_read_count(
    world: Any,
    channel_asset: Any,
    search_params: Any,
    call_attempts: list[dict[str, Any]],
) -> tuple[bool, int | None]:
    library = getattr(unreal, "NiagaraDataChannelLibrary", None)
    method = first_method(
        library,
        LIBRARY_METHOD_CANDIDATES["NiagaraDataChannelLibrary.get_data_channel_element_count"],
    )
    call_name = "unreal.NiagaraDataChannelLibrary.get_data_channel_element_count"
    if method is None:
        call_attempts.append(make_attempt(call_name, "blocked", None, "read count method is not callable"))
        return False, None
    missing = []
    if world is None:
        missing.append("world")
    if channel_asset is None:
        missing.append("channel_asset")
    if search_params is None:
        missing.append("search_parameters")
    if missing:
        call_attempts.append(make_attempt(call_name, "blocked", None, f"missing prerequisites: {', '.join(missing)}"))
        return True, None
    try:
        count = int(method(world, channel_asset, search_params, False))
        call_attempts.append(make_attempt(call_name, "succeeded", count, None))
        return True, count
    except Exception as exc:
        call_attempts.append(make_attempt(call_name, "failed", None, error_text(exc)))
        return True, None


def blocker_list(call_attempts: list[dict[str, Any]]) -> list[str]:
    blockers = []
    for attempt in call_attempts:
        if attempt.get("status") in {"failed", "blocked"} and attempt.get("error"):
            blockers.append(f"{attempt['call']}: {attempt['error']}")
    return blockers


def build_report() -> dict[str, Any]:
    s18 = load_json(s18_path())
    s36 = load_json(s36_path())
    s18_source = s18_source_entry(s18)
    s36_source = s36_source_entry(s36)
    payloads = list(s18_source["payloads"])
    surface = api_surface()
    call_attempts: list[dict[str, Any]] = []
    world, world_attempts = editor_world()
    call_attempts.extend(world_attempts)
    channel_asset = load_asset(CHANNEL_ASSET_PATH)
    call_attempts.append(make_attempt(
        f"load_asset({CHANNEL_ASSET_PATH})",
        "succeeded" if channel_asset is not None else "failed",
        object_class_name(channel_asset),
        None if channel_asset is not None else "channel asset did not load",
    ))
    search_params, search_attempt = make_search_parameters(surface)
    call_attempts.append(search_attempt)

    writer, writer_created = attempt_write(world, channel_asset, search_params, payloads, call_attempts)
    writer_count = writer_num(writer, call_attempts) if writer_created else None
    payload_write_records, payload_write_succeeded = write_payloads(writer, payloads, call_attempts)
    read_attempted, read_count = attempt_read_count(world, channel_asset, search_params, call_attempts)
    receipt = bool(payload_write_succeeded and isinstance(read_count, int) and read_count >= len(payloads))
    blockers = blocker_list(call_attempts)
    if receipt:
        evidence = "ndc_runtime_data_channel_receipt"
        primary_blocker = None
    elif payload_write_succeeded:
        evidence = "ndc_runtime_payload_write_without_receipt"
        primary_blocker = blockers[-1] if blockers else "Runtime write calls completed, but read count did not prove receipt."
    elif writer_created:
        evidence = "ndc_runtime_writer_created_no_receipt"
        primary_blocker = blockers[-1] if blockers else "Writer was created, but payload writes or read count did not prove receipt."
    else:
        evidence = "ndc_runtime_write_read_surface_blocked"
        primary_blocker = blockers[-1] if blockers else "Runtime NDC writer could not be created from Unreal Python."

    runtime_probe = {
        "contract_version": "toon-ndc-runtime-write-receipt-probe-v1",
        "implementation_surface": "unreal_python_runtime_ndc_library_call_surface",
        "channel_name": CHANNEL_NAME,
        "channel_asset_path": CHANNEL_ASSET_PATH,
        "channel_asset_exists": channel_asset is not None,
        "channel_asset_class": object_class_name(channel_asset),
        "payloads_selected": len(payloads),
        "search_parameters_created": search_params is not None,
        "runtime_payload_write_attempted": True,
        "runtime_writer_created": writer_created,
        "runtime_writer_num": writer_count,
        "runtime_payload_write_succeeded": payload_write_succeeded,
        "runtime_read_attempted": read_attempted,
        "runtime_data_channel_read_count": read_count,
        "runtime_data_channel_receipt": receipt,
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
        "mode": "ndc_runtime_write_receipt_probe",
        "plan_trace_id": s18["plan_trace_id"],
        "styleboard_id": s18["styleboard_id"],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18_source,
            "s36_ndc_impact_frame_reuse_manifest": s36_source,
        },
        "target": {
            "primitive_id": s18_source["primitive_id"],
            "operation_id": s18_source["operation_id"],
            "shot_id": s18_source["shot_id"],
            "target_sequence": s18_source["target_sequence"],
            "channel_name": CHANNEL_NAME,
            "channel_asset_path": CHANNEL_ASSET_PATH,
            "payload_count": len(payloads),
            "expected_event_count": int(s18_source["expected_event_count"]),
        },
        "api_surface": surface,
        "runtime_probe": runtime_probe,
        "payload_write_records": payload_write_records,
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 2,
            "payload_count": len(payloads),
            "expected_event_count": int(s18_source["expected_event_count"]),
            "channel_asset_exists": channel_asset is not None,
            "runtime_payload_write_attempted": True,
            "runtime_writer_created": writer_created,
            "runtime_payload_write_succeeded": payload_write_succeeded,
            "runtime_read_attempted": read_attempted,
            "runtime_data_channel_read_count": read_count,
            "runtime_data_channel_receipt": receipt,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "render_layer_aov_output": bool(s36_source["render_layer_aov_output"]),
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": primary_blocker,
            "boundary": (
                "NDC runtime write/read surface probe only; it records Unreal "
                "Python Data Channel method discovery and attempted writer/read "
                "calls. It does not prove runtime Data Channel receipt, impact "
                "frame render, visible Niagara, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Expose or construct a valid Niagara Data Channel access context in Python.",
            "Prove runtime Data Channel receipt with a positive read count or payload validation.",
            "Render a true Data Channel impact frame through MRQ/MRG.",
            "Promote receipt into visible project-owned Niagara only after a runtime listener is proven.",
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
    unreal.log(f"Amara S37 NDC runtime write/read receipt probe wrote {path}")
    unreal.log(f"Amara S37 NDC runtime write/read receipt probe wrote {run_path}")


main()
