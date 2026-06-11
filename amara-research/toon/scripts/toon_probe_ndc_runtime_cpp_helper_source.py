"""Record the S43 NDC raw-channel helper source contract.

This probe runs outside Unreal. It verifies that the project plugin source now
contains a controlled C++ helper for the S42 raw-channel route. It does not
compile the plugin, expose the function to Python, allocate a writer, write
payloads, read a Data Channel, or render frames.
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

DEFAULT_OUTPUT = TOON_ROOT / "ue_ndc_runtime_cpp_helper_source.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s43/s43_ndc_runtime_cpp_helper_source.json"
DEFAULT_S42 = TOON_ROOT / "ue_ndc_runtime_source_route_map.latest.json"
DEFAULT_S11 = TOON_ROOT / "ue_niagara_project_system_wrapper.latest.json"

PROJECT_FILE = ROOT / "UE58McpProbe/UE58McpProbe.uproject"
PLUGIN_NAME = "AmaraToonNiagaraAuthoring"
MODULE_NAME = "AmaraToonNiagaraAuthoring"
HELPER_FUNCTION = "ProbeNdcRawChannelWriterRouteJson"

HELPER_SOURCE_SPECS = [
    {
        "source_id": "plugin_header",
        "relative_path": (
            "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/"
            "AmaraToonNiagaraAuthoring/Public/AmaraToonNiagaraAuthoringBPLibrary.h"
        ),
        "role": "public_header",
        "symbols": ["UNiagaraDataChannelAsset", HELPER_FUNCTION, "WorldContext"],
    },
    {
        "source_id": "plugin_cpp",
        "relative_path": (
            "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/"
            "AmaraToonNiagaraAuthoring/Private/AmaraToonNiagaraAuthoringBPLibrary.cpp"
        ),
        "role": "private_cpp",
        "symbols": [
            "NiagaraDataChannelAsset.h",
            "NiagaraDataChannelFunctionLibrary.h",
            "NiagaraDataChannelAccessor.h",
            "Channel->Get()",
            "UNiagaraDataChannelLibrary::CreateDataChannelWriter",
            "Count <= 0",
            "runtime_payload_write_attempted",
            "runtime_data_channel_receipt",
        ],
    },
    {
        "source_id": "plugin_build_cs",
        "relative_path": (
            "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/"
            "AmaraToonNiagaraAuthoring/AmaraToonNiagaraAuthoring.Build.cs"
        ),
        "role": "module_build_rules",
        "symbols": ["Niagara", "Json", "JsonUtilities"],
    },
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_for(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def found_symbols(text: str, symbols: list[str]) -> list[str]:
    return [symbol for symbol in symbols if symbol in text]


def symbol_line_numbers(text: str, symbols: list[str]) -> list[int]:
    lines: list[int] = []
    for index, line in enumerate(text.splitlines(), start=1):
        if any(symbol in line for symbol in symbols):
            lines.append(index)
    return lines


def helper_source_entry(spec: dict[str, Any]) -> dict[str, Any]:
    path = ROOT / spec["relative_path"]
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    symbols = found_symbols(text, list(spec["symbols"]))
    return {
        "source_id": spec["source_id"],
        "path": spec["relative_path"],
        "absolute_path": norm(path),
        "exists": path.is_file(),
        "sha256": sha256_for(path),
        "role": spec["role"],
        "symbols": symbols,
        "line_numbers": symbol_line_numbers(text, list(spec["symbols"])),
        "match_count": sum(text.count(symbol) for symbol in spec["symbols"]),
    }


def plugin_enabled_in_project(project_file: Path) -> bool:
    if not project_file.is_file():
        return False
    project = load_json(project_file)
    for plugin in project.get("Plugins", []):
        if plugin.get("Name") == PLUGIN_NAME:
            return bool(plugin.get("Enabled"))
    return False


def s42_source_entry(report: dict[str, Any], path: Path) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "recommended_route_id": summary["recommended_route_id"],
        "required_source_file_count": summary["required_source_file_count"],
        "route_candidate_count": summary["route_candidate_count"],
        "raw_channel_create_writer_detected": summary["raw_channel_create_writer_detected"],
        "asset_get_route_detected": summary["asset_get_route_detected"],
        "pcg_sample_detected": summary["pcg_sample_detected"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def s11_source_entry(report: dict[str, Any], path: Path) -> dict[str, Any]:
    summary = report["summary"]
    plugin = report["plugin"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "plugin_name": plugin["name"],
        "module_name": plugin["module_name"],
        "python_class_available": plugin["python_class_available"],
        "python_function_available": plugin["python_function_available"],
        "primary_blocker": summary["primary_blocker"],
    }


def build_report() -> dict[str, Any]:
    s42_path = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_SOURCE_ROUTE_MAP_REPORT", str(DEFAULT_S42)))
    s11_path = Path(os.environ.get("AMARA_TOON_NIAGARA_PROJECT_SYSTEM_WRAPPER_REPORT", str(DEFAULT_S11)))
    s42 = load_json(s42_path)
    s11 = load_json(s11_path)

    helper_sources = [helper_source_entry(spec) for spec in HELPER_SOURCE_SPECS]
    required_symbol_count = sum(len(spec["symbols"]) for spec in HELPER_SOURCE_SPECS)
    found_symbol_count = sum(len(entry["symbols"]) for entry in helper_sources)
    required_symbols_detected = found_symbol_count == required_symbol_count
    cpp_source = next(entry for entry in helper_sources if entry["source_id"] == "plugin_cpp")
    cpp_symbols = set(cpp_source["symbols"])
    raw_asset_get_detected = "Channel->Get()" in cpp_symbols
    create_writer_detected = "UNiagaraDataChannelLibrary::CreateDataChannelWriter" in cpp_symbols
    positive_count_guard_detected = "Count <= 0" in cpp_symbols
    json_result_contract_detected = (
        "runtime_payload_write_attempted" in cpp_symbols
        and "runtime_data_channel_receipt" in cpp_symbols
    )

    s42_source = s42_source_entry(s42, s42_path)
    s11_source = s11_source_entry(s11, s11_path)
    payload_count = int(s42_source["payload_count"])
    expected_event_count = int(s42_source["expected_event_count"])
    toolchain_blocker = s11_source["primary_blocker"]

    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "engine_version": s42.get("engine_version", "unknown"),
        "mode": "ndc_runtime_cpp_helper_source",
        "plan_trace_id": s42["plan_trace_id"],
        "styleboard_id": s42["styleboard_id"],
        "source_reports": {
            "s42_ndc_runtime_source_route_map": s42_source,
            "s11_niagara_project_system_wrapper": s11_source,
        },
        "target": {
            **s42["target"],
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
        },
        "helper_source": {
            "contract_version": "toon-ndc-runtime-cpp-helper-source-v1",
            "implementation_surface": "project_plugin_static_cpp_helper_source",
            "plugin_name": PLUGIN_NAME,
            "module_name": MODULE_NAME,
            "plugin_enabled_in_project": plugin_enabled_in_project(PROJECT_FILE),
            "helper_function_name": HELPER_FUNCTION,
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "helper_source_files": helper_sources,
            "required_symbol_count": required_symbol_count,
            "required_symbols_detected": required_symbols_detected,
            "raw_asset_get_call_detected": raw_asset_get_detected,
            "create_writer_call_detected": create_writer_detected,
            "positive_count_guard_detected": positive_count_guard_detected,
            "json_result_contract_detected": json_result_contract_detected,
            "compiled_helper_available": False,
            "python_function_available": False,
            "toolchain_blocker_inherited": True,
            "toolchain_blocker": toolchain_blocker,
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": (
                "ndc_runtime_cpp_helper_source_authored_toolchain_blocked"
                if required_symbols_detected
                else "ndc_runtime_cpp_helper_source_incomplete"
            ),
            "source_gate_count": 2,
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
            "helper_source_file_count": len(helper_sources),
            "required_symbol_count": required_symbol_count,
            "required_symbols_detected": required_symbols_detected,
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "helper_function_name": HELPER_FUNCTION,
            "raw_asset_get_call_detected": raw_asset_get_detected,
            "create_writer_call_detected": create_writer_detected,
            "positive_count_guard_detected": positive_count_guard_detected,
            "compiled_helper_available": False,
            "python_function_available": False,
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
                "S43 authored a project plugin C++ helper source contract for "
                "the S42 raw-channel route, but the local toolchain blocker still "
                "prevents compile/runtime verification."
            ),
            "boundary": (
                "NDC runtime C++ helper source only; authored source evidence does "
                "not prove compiled helper availability, Python exposure, writer "
                "allocation, payload write success, runtime Data Channel receipt, "
                "impact frame render, visible Niagara, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Install a UE 5.8-supported C++ toolchain and enable/build AmaraToonNiagaraAuthoring.",
            "Expose ProbeNdcRawChannelWriterRouteJson to Unreal Python or Blueprint.",
            "Use a positive Count runtime gate before claiming writer allocation or receipt.",
        ],
    }


def write_report(report: dict[str, Any]) -> None:
    output = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_CPP_HELPER_SOURCE_OUTPUT", str(DEFAULT_OUTPUT)))
    run_copy = Path(os.environ.get("AMARA_TOON_S43_NDC_RUNTIME_CPP_HELPER_SOURCE_REPORT", str(DEFAULT_RUN_COPY)))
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
