"""Inventory the local C++ toolchain after the S44 NDC helper build blocker.

This probe deliberately does not invoke RunUAT or compile the helper. It records
whether the machine still has only a UE 5.8-banned MSVC toolchain before another
BuildPlugin attempt is justified.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any

from toon_probe_ndc_runtime_cpp_helper_build import norm, toolchain_scan


ROOT = Path(__file__).resolve().parents[2]
TOON_ROOT = ROOT / "toon"

DEFAULT_OUTPUT = TOON_ROOT / "ue_ndc_runtime_cpp_toolchain_inventory.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s58/s58_ndc_runtime_cpp_toolchain_inventory.json"
DEFAULT_S44 = TOON_ROOT / "ue_ndc_runtime_cpp_helper_build.latest.json"

REQUIRED_TOOLCHAIN_HINT = "14.50.35717"
BANNED_Msvc_RANGE_TEXT = "14.40.0-14.43.99999"
BANNED_MIN = (14, 40, 0)
BANNED_MAX = (14, 43, 99999)
MIN_SUPPORTED = (14, 38, 33130)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def version_tuple(path_text: str) -> tuple[int, int, int] | None:
    match = re.search(r"(\d+)\.(\d+)\.(\d+)$", path_text)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def is_banned_msvc(path_text: str) -> bool:
    version = version_tuple(path_text)
    return version is not None and BANNED_MIN <= version <= BANNED_MAX


def is_supported_msvc(path_text: str) -> bool:
    version = version_tuple(path_text)
    return version is not None and version >= MIN_SUPPORTED and not is_banned_msvc(path_text)


def s44_build_entry(report: dict[str, Any], path: Path) -> dict[str, Any]:
    summary = report["summary"]
    build_gate = report["build_gate"]
    scan = build_gate["toolchain_scan"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "build_attempted": summary["build_attempted"],
        "build_succeeded": summary["build_succeeded"],
        "build_exit_code": summary["build_exit_code"],
        "ubt_invoked": summary["ubt_invoked"],
        "toolchain_blocker_detected": summary["toolchain_blocker_detected"],
        "banned_msvc_range_detected": summary["banned_msvc_range_detected"],
        "required_toolchain_hint": build_gate["required_toolchain_hint"],
        "installed_msvc_versions": scan["installed_msvc_versions"],
        "clang_cl_found": scan["clang_cl_found"],
        "helper_compile_reached": summary["helper_compile_reached"],
        "compiled_helper_available": summary["compiled_helper_available"],
        "python_function_available": summary["python_function_available"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def build_report() -> dict[str, Any]:
    s44_path = Path(
        os.environ.get(
            "AMARA_TOON_NDC_RUNTIME_CPP_HELPER_BUILD_REPORT",
            str(DEFAULT_S44),
        )
    )
    s44 = load_json(s44_path)
    scan = toolchain_scan()
    installed_versions = scan["installed_msvc_versions"]
    banned_versions = [path for path in installed_versions if is_banned_msvc(path)]
    supported_versions = [path for path in installed_versions if is_supported_msvc(path)]
    supported_found = bool(supported_versions)
    clang_found = bool(scan["clang_cl_found"])
    toolchain_blocker = not supported_found and not clang_found

    payload_count = int(s44["summary"]["payload_count"])
    expected_event_count = int(s44["summary"]["expected_event_count"])
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "engine_version": s44.get("engine_version", "unknown"),
        "mode": "ndc_runtime_cpp_toolchain_inventory",
        "plan_trace_id": s44["plan_trace_id"],
        "styleboard_id": s44["styleboard_id"],
        "source_reports": {
            "s44_ndc_runtime_cpp_helper_build": s44_build_entry(s44, s44_path),
        },
        "target": {
            **s44["target"],
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
        },
        "toolchain_inventory": {
            "contract_version": "toon-ndc-runtime-cpp-toolchain-inventory-v1",
            "implementation_surface": "local_toolchain_inventory_no_build",
            "source_build_gate": "ue_ndc_runtime_cpp_helper_build.latest.json",
            "vswhere_paths": scan["vswhere_paths"],
            "installed_msvc_versions": installed_versions,
            "installed_msvc_version_count": len(installed_versions),
            "banned_msvc_versions": banned_versions,
            "banned_msvc_version_count": len(banned_versions),
            "banned_msvc_range": BANNED_Msvc_RANGE_TEXT,
            "banned_msvc_range_detected": bool(banned_versions),
            "supported_msvc_versions": supported_versions,
            "supported_msvc_version_found": supported_found,
            "required_toolchain_hint": REQUIRED_TOOLCHAIN_HINT,
            "clang_cl_found": clang_found,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "primary_blocker": (
                "Local inventory still lacks a UE 5.8-supported C++ toolchain "
                f"such as MSVC {REQUIRED_TOOLCHAIN_HINT}; do not retry S44 yet."
                if toolchain_blocker
                else None
            ),
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_cpp_toolchain_inventory_toolchain_blocked",
            "source_gate_count": 1,
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
            "installed_msvc_version_count": len(installed_versions),
            "banned_msvc_version_count": len(banned_versions),
            "supported_msvc_version_found": supported_found,
            "required_toolchain_hint": REQUIRED_TOOLCHAIN_HINT,
            "clang_cl_found": clang_found,
            "toolchain_blocker_detected": toolchain_blocker,
            "banned_msvc_range_detected": bool(banned_versions),
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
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
                "S58 inventories the local C++ toolchain after S44 and still "
                f"requires MSVC {REQUIRED_TOOLCHAIN_HINT} or another UE 5.8-supported "
                "non-banned C++ toolchain before helper compilation can be retried."
            ),
            "boundary": (
                "NDC runtime C++ toolchain inventory only; no BuildPlugin retry "
                "was attempted and this does not prove helper compilation, "
                "compiled helper availability, Python exposure, writer allocation, "
                "payload write success, runtime Data Channel receipt, impact frame "
                "render, visible Niagara, MRG AOV output, production compositing "
                "quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            f"Install or point UE 5.8 at MSVC {REQUIRED_TOOLCHAIN_HINT} or another non-banned C++ toolchain.",
            "Re-run the S44 RunUAT BuildPlugin gate only after a supported toolchain is inventoried.",
            "After helper compilation, expose ProbeNdcRawChannelWriterRouteJson and run positive Count writer/receipt gates.",
        ],
    }


def write_report(report: dict[str, Any]) -> None:
    output = Path(
        os.environ.get(
            "AMARA_TOON_NDC_RUNTIME_CPP_TOOLCHAIN_INVENTORY_OUTPUT",
            str(DEFAULT_OUTPUT),
        )
    )
    run_copy = Path(
        os.environ.get(
            "AMARA_TOON_S58_NDC_RUNTIME_CPP_TOOLCHAIN_INVENTORY_REPORT",
            str(DEFAULT_RUN_COPY),
        )
    )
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
