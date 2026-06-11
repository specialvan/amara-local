"""Map UE 5.8 Niagara Data Channel source routes after S41.

This S42 probe runs outside Unreal. It scans installed UE 5.8 Niagara source
files for the raw-channel writer path that can be wrapped by a controlled
C++/Blueprint helper after S41 failed to acquire a Python-visible runtime
handler. It does not compile code, write payloads, read Data Channels, or render
frames.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
TOON_ROOT = ROOT / "toon"

DEFAULT_ENGINE_ROOT = Path(os.environ.get("AMARA_UE58_ENGINE_ROOT", "G:/SteamLibrary/UE_5.8/Engine"))
DEFAULT_OUTPUT = TOON_ROOT / "ue_ndc_runtime_source_route_map.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s42/s42_ndc_runtime_source_route_map.json"

DEFAULT_S18 = TOON_ROOT / "ue_ndc_toon_impact_bridge.latest.json"
DEFAULT_S37 = TOON_ROOT / "ue_ndc_runtime_write_receipt_probe.latest.json"
DEFAULT_S38 = TOON_ROOT / "ue_ndc_runtime_context_diagnostics.latest.json"
DEFAULT_S39 = TOON_ROOT / "ue_ndc_runtime_layout_reference_probe.latest.json"
DEFAULT_S40 = TOON_ROOT / "ue_ndc_runtime_asset_internals_probe.latest.json"
DEFAULT_S41 = TOON_ROOT / "ue_ndc_runtime_handler_context_probe.latest.json"

CHANNEL_ASSET_PATH = "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact"
CHANNEL_NAME = "NDC_ToonImpact"

SOURCE_SPECS = [
    {
        "route_id": "niagara_function_library_header",
        "relative_path": "Plugins/FX/Niagara/Source/Niagara/Public/NiagaraDataChannelFunctionLibrary.h",
        "symbols": [
            "WriteToNiagaraDataChannel",
            "WriteToNiagaraDataChannel_WithContext",
            "CreateDataChannelWriter",
            "CreateDataChannelWriter_WithContext",
        ],
        "evidence_kind": "public_signature",
    },
    {
        "route_id": "niagara_function_library_cpp",
        "relative_path": "Plugins/FX/Niagara/Source/Niagara/Private/NiagaraDataChannelFunctionLibrary.cpp",
        "symbols": [
            "FindDataChannelHandler",
            "Channel->Get()",
            "CreateDataChannelWriter",
            "CreateDataChannelWriter_WithContext",
        ],
        "evidence_kind": "implementation",
    },
    {
        "route_id": "pcg_niagara_interop_writer_sample",
        "relative_path": (
            "Plugins/Experimental/PCGInterops/PCGNiagaraInterop/Source/"
            "PCGNiagaraInterop/Private/Elements/PCGWriteToNiagaraDataChannel.cpp"
        ),
        "symbols": ["DataChannelAsset->Get", "CreateDataChannelWriter"],
        "evidence_kind": "engine_sample",
    },
    {
        "route_id": "water_advanced_writer_sample",
        "relative_path": "Plugins/Experimental/WaterAdvanced/Source/WaterAdvanced/Private/ShallowWaterSubsystem.cpp",
        "symbols": ["FNiagaraDataChannelSearchParameters", "WriteToNiagaraDataChannel"],
        "evidence_kind": "engine_sample",
    },
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def sha256_for(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def symbol_line_numbers(text: str, symbols: list[str]) -> list[int]:
    line_numbers: list[int] = []
    for index, line in enumerate(text.splitlines(), start=1):
        if any(symbol in line for symbol in symbols):
            line_numbers.append(index)
    return line_numbers


def found_symbols(text: str, symbols: list[str]) -> list[str]:
    return [symbol for symbol in symbols if symbol in text]


def source_file_entry(engine_root: Path, spec: dict[str, Any]) -> dict[str, Any]:
    path = engine_root / spec["relative_path"]
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    symbols = found_symbols(text, list(spec["symbols"]))
    lines = symbol_line_numbers(text, list(spec["symbols"]))
    return {
        "route_id": spec["route_id"],
        "path": norm(path),
        "relative_path": spec["relative_path"],
        "exists": path.is_file(),
        "sha256": sha256_for(path),
        "line_numbers": lines,
        "symbols": symbols,
        "match_count": len(lines),
        "evidence_kind": spec["evidence_kind"],
    }


def has_symbols(entry: dict[str, Any], required: list[str]) -> bool:
    symbols = set(entry.get("symbols", []))
    return entry.get("exists") is True and all(symbol in symbols for symbol in required)


def entry_by_id(entries: list[dict[str, Any]], route_id: str) -> dict[str, Any]:
    return next((entry for entry in entries if entry.get("route_id") == route_id), {})


def s18_source_entry(report: dict[str, Any], path: Path) -> dict[str, Any]:
    summary = report["summary"]
    target = report["target"]
    contract = report["payload_contract"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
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


def summary_source_entry(
    report: dict[str, Any],
    path: Path,
    keys: list[str],
) -> dict[str, Any]:
    summary = report["summary"]
    entry: dict[str, Any] = {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
    }
    for key in keys:
        entry[key] = summary[key]
    return entry


def route_candidates() -> list[dict[str, Any]]:
    return [
        {
            "route_id": "bp_asset_write_function",
            "route_type": "blueprint_function_library_asset",
            "status": "already_tested_python_returned_no_writer",
            "callable_name": "UNiagaraDataChannelLibrary::WriteToNiagaraDataChannel",
            "source_file_key": "niagara_function_library_header",
            "uses_asset_channel": True,
            "uses_raw_data_channel": False,
            "requires_world_context": True,
            "requires_compiled_cpp": False,
            "recommended_next": False,
            "rationale": "S37 already exercised the Python-exposed asset writer path and got no writer.",
        },
        {
            "route_id": "cpp_raw_channel_create_writer",
            "route_type": "cpp_helper_raw_data_channel",
            "status": "candidate",
            "callable_name": "UNiagaraDataChannelLibrary::CreateDataChannelWriter",
            "source_file_key": "niagara_function_library_cpp",
            "sample_source_key": "pcg_niagara_interop_writer_sample",
            "uses_asset_channel": False,
            "uses_raw_data_channel": True,
            "asset_get_required": True,
            "requires_world_context": True,
            "requires_compiled_cpp": True,
            "recommended_next": True,
            "rationale": "PCG Niagara interop shows DataChannelAsset->Get followed by CreateDataChannelWriter.",
        },
        {
            "route_id": "cpp_raw_channel_context_writer",
            "route_type": "cpp_helper_raw_data_channel_context",
            "status": "candidate",
            "callable_name": "UNiagaraDataChannelLibrary::CreateDataChannelWriter_WithContext",
            "source_file_key": "niagara_function_library_cpp",
            "uses_asset_channel": False,
            "uses_raw_data_channel": True,
            "asset_get_required": True,
            "requires_world_context": True,
            "requires_compiled_cpp": True,
            "recommended_next": False,
            "rationale": "Use after raw channel access and a usable access context are available.",
        },
        {
            "route_id": "cpp_find_handler_route",
            "route_type": "cpp_helper_handler_lookup",
            "status": "candidate",
            "callable_name": "UNiagaraDataChannelLibrary::FindDataChannelHandler",
            "source_file_key": "niagara_function_library_cpp",
            "uses_asset_channel": False,
            "uses_raw_data_channel": True,
            "asset_get_required": True,
            "requires_world_context": True,
            "requires_compiled_cpp": True,
            "recommended_next": False,
            "rationale": "Diagnostic fallback if raw writer creation still returns no writer.",
        },
    ]


def build_report() -> dict[str, Any]:
    engine_root = Path(os.environ.get("AMARA_UE58_ENGINE_ROOT", str(DEFAULT_ENGINE_ROOT)))
    s18_path = Path(os.environ.get("AMARA_TOON_NDC_IMPACT_BRIDGE_REPORT", str(DEFAULT_S18)))
    s37_path = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_WRITE_RECEIPT_REPORT", str(DEFAULT_S37)))
    s38_path = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_CONTEXT_DIAGNOSTICS_REPORT", str(DEFAULT_S38)))
    s39_path = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_LAYOUT_REFERENCE_REPORT", str(DEFAULT_S39)))
    s40_path = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_ASSET_INTERNALS_REPORT", str(DEFAULT_S40)))
    s41_path = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_HANDLER_CONTEXT_REPORT", str(DEFAULT_S41)))

    s18 = load_json(s18_path)
    s37 = load_json(s37_path)
    s38 = load_json(s38_path)
    s39 = load_json(s39_path)
    s40 = load_json(s40_path)
    s41 = load_json(s41_path)

    s37_keys = [
        "payload_count",
        "expected_event_count",
        "channel_asset_exists",
        "runtime_payload_write_attempted",
        "runtime_writer_created",
        "runtime_payload_write_succeeded",
        "runtime_read_attempted",
        "runtime_data_channel_read_count",
        "runtime_data_channel_receipt",
        "frames_rendered",
        "impact_frame_rendered",
        "primary_blocker",
    ]
    s38_keys = [
        "payload_count",
        "expected_event_count",
        "method_diagnostic_count",
        "struct_diagnostic_count",
        "asset_property_probe_count",
        "layout_signal_count",
        "runtime_payload_write_attempted",
        "runtime_writer_created",
        "runtime_payload_write_succeeded",
        "runtime_data_channel_receipt",
        "frames_rendered",
        "impact_frame_rendered",
        "primary_diagnostic",
    ]
    s39_keys = [
        "payload_count",
        "expected_event_count",
        "reference_attempt_count",
        "search_parameter_attempt_count",
        "asset_property_read_count",
        "layout_reference_configured",
        "writer_creation_attempted",
        "writer_count_requested",
        "runtime_writer_created",
        "runtime_payload_write_attempted",
        "runtime_payload_write_succeeded",
        "runtime_data_channel_receipt",
        "frames_rendered",
        "impact_frame_rendered",
        "primary_diagnostic",
    ]
    s40_keys = [
        "payload_count",
        "expected_event_count",
        "unreal_symbol_count",
        "class_probe_count",
        "asset_property_probe_count",
        "asset_member_probe_count",
        "asset_registry_tag_count",
        "handler_surface_detected",
        "data_channel_internal_object_detected",
        "runtime_payload_write_attempted",
        "runtime_payload_write_succeeded",
        "runtime_data_channel_receipt",
        "frames_rendered",
        "impact_frame_rendered",
        "primary_diagnostic",
    ]
    s41_keys = [
        "payload_count",
        "expected_event_count",
        "world_context_attempt_count",
        "handler_acquisition_attempt_count",
        "handler_method_attempt_count",
        "handler_surface_detected",
        "handler_acquired",
        "zero_count_writer_attempted",
        "runtime_writer_created",
        "runtime_payload_write_attempted",
        "runtime_payload_write_succeeded",
        "runtime_data_channel_receipt",
        "frames_rendered",
        "impact_frame_rendered",
        "primary_diagnostic",
    ]

    source_entries = [source_file_entry(engine_root, spec) for spec in SOURCE_SPECS]
    header_entry = entry_by_id(source_entries, "niagara_function_library_header")
    cpp_entry = entry_by_id(source_entries, "niagara_function_library_cpp")
    pcg_entry = entry_by_id(source_entries, "pcg_niagara_interop_writer_sample")
    water_entry = entry_by_id(source_entries, "water_advanced_writer_sample")

    raw_writer = has_symbols(cpp_entry, ["CreateDataChannelWriter"])
    raw_context_writer = has_symbols(cpp_entry, ["CreateDataChannelWriter_WithContext"])
    asset_get = has_symbols(cpp_entry, ["Channel->Get()"]) or has_symbols(pcg_entry, ["DataChannelAsset->Get"])
    pcg_sample = has_symbols(pcg_entry, ["DataChannelAsset->Get", "CreateDataChannelWriter"])
    water_sample = has_symbols(water_entry, ["FNiagaraDataChannelSearchParameters", "WriteToNiagaraDataChannel"])
    bp_delegates = has_symbols(cpp_entry, ["Channel->Get()", "CreateDataChannelWriter"]) and has_symbols(
        header_entry,
        ["WriteToNiagaraDataChannel"],
    )

    s18_source = s18_source_entry(s18, s18_path)
    payload_count = int(s18_source["payload_count"])
    expected_event_count = int(s18_source["expected_event_count"])
    candidate_routes = route_candidates()

    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "engine_version": s41.get("engine_version", s40.get("engine_version", "unknown")),
        "mode": "ndc_runtime_source_route_map",
        "plan_trace_id": s18["plan_trace_id"],
        "styleboard_id": s18["styleboard_id"],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18_source,
            "s37_ndc_runtime_write_receipt_probe": summary_source_entry(s37, s37_path, s37_keys),
            "s38_ndc_runtime_context_diagnostics": summary_source_entry(s38, s38_path, s38_keys),
            "s39_ndc_runtime_layout_reference_probe": summary_source_entry(s39, s39_path, s39_keys),
            "s40_ndc_runtime_asset_internals_probe": summary_source_entry(s40, s40_path, s40_keys),
            "s41_ndc_runtime_handler_context_probe": summary_source_entry(s41, s41_path, s41_keys),
        },
        "target": {
            "primitive_id": s18_source["primitive_id"],
            "operation_id": s18_source["operation_id"],
            "shot_id": s18_source["shot_id"],
            "target_sequence": s18_source["target_sequence"],
            "channel_name": CHANNEL_NAME,
            "channel_asset_path": CHANNEL_ASSET_PATH,
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
        },
        "source_route_map": {
            "contract_version": "toon-ndc-runtime-source-route-map-v1",
            "implementation_surface": "ue58_niagara_source_route_scan",
            "engine_root": norm(engine_root),
            "engine_source_available": engine_root.is_dir(),
            "required_source_files": source_entries,
            "route_candidates": candidate_routes,
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "raw_channel_create_writer_detected": raw_writer,
            "raw_channel_context_writer_detected": raw_context_writer,
            "asset_get_route_detected": asset_get,
            "pcg_sample_detected": pcg_sample,
            "water_sample_detected": water_sample,
            "bp_asset_route_delegates_to_raw_writer": bp_delegates,
            "python_lower_level_route_exposed": False,
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": (
                "ndc_runtime_source_route_map_cpp_helper_candidate"
                if raw_writer and asset_get and pcg_sample
                else "ndc_runtime_source_route_map_source_unavailable"
            ),
            "source_gate_count": 6,
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
            "required_source_file_count": len(source_entries),
            "route_candidate_count": len(candidate_routes),
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "raw_channel_create_writer_detected": raw_writer,
            "asset_get_route_detected": asset_get,
            "pcg_sample_detected": pcg_sample,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S42 found a UE 5.8 source-backed C++ raw-channel writer route "
                "through DataChannelAsset->Get and CreateDataChannelWriter."
            ),
            "boundary": (
                "NDC runtime source-route map only; source/header evidence does "
                "not prove compiled helper availability, writer allocation, "
                "payload write success, runtime Data Channel receipt, impact "
                "frame render, visible Niagara, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Implement a controlled C++ or Blueprint helper that loads NDC_ToonImpact and calls DataChannelAsset->Get.",
            "Call CreateDataChannelWriter with a valid world context before attempting payload writes.",
            "Only claim receipt after positive reader count or payload validation.",
        ],
    }


def write_report(report: dict[str, Any]) -> None:
    output = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_SOURCE_ROUTE_MAP_OUTPUT", str(DEFAULT_OUTPUT)))
    run_copy = Path(os.environ.get("AMARA_TOON_S42_NDC_RUNTIME_SOURCE_ROUTE_MAP_REPORT", str(DEFAULT_RUN_COPY)))
    output.parent.mkdir(parents=True, exist_ok=True)
    run_copy.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    output.write_text(text + "\n", encoding="utf-8")
    run_copy.write_text(text + "\n", encoding="utf-8")
    print(f"Wrote {output}")
    print(f"Wrote {run_copy}")


def main() -> int:
    write_report(build_report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
