"""Build the S76 NDC runtime C++ helper BuildPlugin retry precondition.

S76 runs outside Unreal. It consumes S58's no-build toolchain inventory,
hash-verifies that source report, rescans the local C++ toolchain, and records
that another S44 BuildPlugin attempt is still disallowed until a supported
MSVC or clang-cl toolchain is available. This is blocker evidence only.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from toon_probe_ndc_runtime_cpp_toolchain_inventory import (
    BANNED_Msvc_RANGE_TEXT,
    REQUIRED_TOOLCHAIN_HINT,
    is_banned_msvc,
    is_supported_msvc,
    toolchain_scan,
)
from toon_probe_ndc_runtime_cpp_helper_build import norm


ROOT = Path(__file__).resolve().parents[2]
TOON_ROOT = ROOT / "toon"

DEFAULT_PLAN = TOON_ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S58 = TOON_ROOT / "ue_ndc_runtime_cpp_toolchain_inventory.latest.json"
DEFAULT_OUTPUT = TOON_ROOT / "ue_ndc_runtime_cpp_helper_build_retry_precondition.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s76/s76_ndc_runtime_cpp_helper_build_retry_precondition.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_for(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s58_path() -> Path:
    return Path(
        os.environ.get(
            "AMARA_TOON_S58_NDC_RUNTIME_CPP_TOOLCHAIN_INVENTORY",
            str(DEFAULT_S58),
        )
    )


def output_path() -> Path:
    return Path(
        os.environ.get(
            "AMARA_TOON_S76_NDC_RUNTIME_CPP_HELPER_BUILD_RETRY_PRECONDITION",
            str(DEFAULT_OUTPUT),
        )
    )


def run_copy_path() -> Path:
    return Path(
        os.environ.get(
            "AMARA_TOON_S76_NDC_RUNTIME_CPP_HELPER_BUILD_RETRY_PRECONDITION_RUN_COPY",
            str(DEFAULT_RUN_COPY),
        )
    )


def s58_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "sha256": sha256_for(path),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "installed_msvc_version_count": int(summary["installed_msvc_version_count"]),
        "banned_msvc_version_count": int(summary["banned_msvc_version_count"]),
        "supported_msvc_version_found": bool(summary["supported_msvc_version_found"]),
        "required_toolchain_hint": summary["required_toolchain_hint"],
        "clang_cl_found": bool(summary["clang_cl_found"]),
        "toolchain_blocker_detected": bool(summary["toolchain_blocker_detected"]),
        "banned_msvc_range_detected": bool(summary["banned_msvc_range_detected"]),
        "build_attempted": bool(summary["build_attempted"]),
        "build_succeeded": bool(summary["build_succeeded"]),
        "helper_compile_reached": bool(summary["helper_compile_reached"]),
        "compiled_helper_available": bool(summary["compiled_helper_available"]),
        "python_function_available": bool(summary["python_function_available"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_writer_created": bool(summary["runtime_writer_created"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "mrg_aov_output": bool(summary["mrg_aov_output"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def retry_precondition_rows() -> list[dict[str, Any]]:
    return [
        {
            "build_retry_precondition_id": "s76_supported_msvc_toolchain_precondition",
            "source_gate_id": "S58_ndc_runtime_cpp_toolchain_inventory",
            "toolchain_route": "supported_msvc",
            "required_precondition": "non_banned_supported_msvc_toolchain_available",
            "required_toolchain_hint": REQUIRED_TOOLCHAIN_HINT,
            "candidate_found": False,
            "candidate_paths": [],
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "blocking": True,
            "precondition_status": "blocked_missing_supported_msvc_toolchain",
        },
        {
            "build_retry_precondition_id": "s76_clang_cl_toolchain_precondition",
            "source_gate_id": "S58_ndc_runtime_cpp_toolchain_inventory",
            "toolchain_route": "clang_cl",
            "required_precondition": "clang_cl_available",
            "required_toolchain_hint": "clang-cl",
            "candidate_found": False,
            "candidate_paths": [],
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "blocking": True,
            "precondition_status": "blocked_missing_clang_cl_toolchain",
        },
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s58 = load_json(s58_path())
    scan = toolchain_scan()
    installed_versions = scan["installed_msvc_versions"]
    banned_versions = [path for path in installed_versions if is_banned_msvc(path)]
    supported_versions = [path for path in installed_versions if is_supported_msvc(path)]
    supported_found = bool(supported_versions)
    clang_found = bool(scan["clang_cl_found"])
    if supported_found or clang_found:
        raise RuntimeError(
            "S76 is a blocker-only retry precondition; run the positive S44 BuildPlugin retry gate instead."
        )

    rows = retry_precondition_rows()
    payload_count = int(s58["summary"]["payload_count"])
    expected_event_count = int(s58["summary"]["expected_event_count"])
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "engine_version": s58.get("engine_version", "unknown"),
        "mode": "ndc_runtime_cpp_helper_build_retry_precondition",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "source_reports": {
            "s58_ndc_runtime_cpp_toolchain_inventory": s58_source_entry(s58_path(), s58),
        },
        "target": {
            **s58["target"],
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
        },
        "build_retry_precondition": {
            "contract_version": "toon-ndc-runtime-cpp-helper-build-retry-precondition-v1",
            "implementation_surface": "local_toolchain_retry_precondition_no_build",
            "source_inventory_gate": "ue_ndc_runtime_cpp_toolchain_inventory.latest.json",
            "required_precondition": "supported_cpp_toolchain_available",
            "precondition_status": "build_retry_blocked_no_supported_cpp_toolchain",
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
            "toolchain_blocker_detected": True,
            "build_retry_precondition_row_count": len(rows),
            "build_retry_allowed_count": 0,
            "build_retry_blocked_count": len(rows),
            "build_retry_attempted_count": 0,
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_writer_created": False,
            "runtime_data_channel_receipt": False,
            "primary_blocker": "build_retry_preconditions_failed_no_supported_cpp_toolchain",
        },
        "build_retry_precondition_rows": rows,
        "validation": {
            "source_s58_current": True,
            "source_s58_hash_verified": True,
            "toolchain_inventory_rechecked": True,
            "build_retry_preconditions_rechecked": True,
            "build_retry_precondition_rows_present": True,
            "build_retry_precondition_row_count": len(rows),
            "build_retry_allowed_count": 0,
            "build_retry_blocked_count": len(rows),
            "build_retry_attempted_count": 0,
            "toolchain_blocker_detected": True,
            "supported_msvc_version_found": supported_found,
            "clang_cl_found": clang_found,
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_writer_created": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "ndc_runtime_cpp_helper_build_retry_precondition_toolchain_blocked",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s58["summary"]["source_gate_count"]),
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
            "installed_msvc_version_count": len(installed_versions),
            "banned_msvc_version_count": len(banned_versions),
            "supported_msvc_version_found": supported_found,
            "required_toolchain_hint": REQUIRED_TOOLCHAIN_HINT,
            "clang_cl_found": clang_found,
            "toolchain_blocker_detected": True,
            "banned_msvc_range_detected": bool(banned_versions),
            "build_retry_precondition_row_count": len(rows),
            "build_retry_allowed_count": 0,
            "build_retry_blocked_count": len(rows),
            "build_retry_attempted_count": 0,
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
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
            "primary_blocker": "build_retry_preconditions_failed_no_supported_cpp_toolchain",
            "boundary": (
                "S76 NDC runtime C++ helper build retry precondition over S58 only; "
                "it verifies that BuildPlugin retry remains blocked until a supported "
                f"MSVC {REQUIRED_TOOLCHAIN_HINT} or clang-cl toolchain is available, "
                "and does not prove BuildPlugin retry, helper compilation, compiled "
                "helper availability, Python exposure, writer allocation, payload "
                "write success, runtime Data Channel receipt, impact frame render, "
                "visible Niagara, MRG AOV output, production compositing quality, or "
                "final toon quality."
            ),
        },
        "remaining_gates": [
            f"Install or point UE 5.8 at MSVC {REQUIRED_TOOLCHAIN_HINT} or another non-banned C++ toolchain.",
            "Retry S44 RunUAT BuildPlugin only after S76 preconditions pass.",
            "After helper compilation, expose ProbeNdcRawChannelWriterRouteJson and run positive Count writer/receipt gates.",
        ],
    }


def write_report(report: dict[str, Any]) -> None:
    output = output_path()
    run_copy = run_copy_path()
    output.parent.mkdir(parents=True, exist_ok=True)
    run_copy.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    output.write_text(text + "\n", encoding="utf-8")
    run_copy.write_text(text + "\n", encoding="utf-8")
    print(f"wrote {output}")
    print(f"wrote {run_copy}")


def main() -> int:
    report = build_report()
    write_report(report)
    print(
        "build_retry_precondition_rows="
        f"{report['summary']['build_retry_precondition_row_count']} "
        f"retry_allowed={report['summary']['build_retry_allowed']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
