"""Build the S65 production compositing validation request package.

S65 runs outside Unreal. It consumes S63 UE-internal composite output hashes
and the S64 production-validation blocker, then writes a Markdown request a
future production compositing validator can complete. This is a request package
only; it records no validation result, production approval, runtime Data
Channel receipt, visible Niagara, or final toon quality proof.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from toon_probe_mrg_reference_composite_output import (
    load_json,
    norm,
    resolve_path,
    sha256_for,
)


ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S63 = ROOT / "ue_mrg_ue_internal_composite_execution.latest.json"
DEFAULT_S64 = ROOT / "ue_mrg_ue_internal_composite_production_validation_blocker.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_production_validation_request_package.latest.json"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s65"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s63_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S63_UE_INTERNAL_COMPOSITE_EXECUTION", str(DEFAULT_S63)))


def s64_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S64_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_BLOCKER", str(DEFAULT_S64)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S65_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_REQUEST_PACKAGE", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S65_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_REQUEST_ROOT", str(DEFAULT_OUTPUT_ROOT)))


def s63_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "target_composite_graph_asset_exists": bool(summary["target_composite_graph_asset_exists"]),
        "render_requested": bool(summary["render_requested"]),
        "executor_finished": bool(summary["executor_finished"]),
        "executor_success": bool(summary["executor_success"]),
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "ue_internal_compositing_validation_passed": bool(summary["ue_internal_compositing_validation_passed"]),
        "production_compositing_quality_validated": bool(summary["production_compositing_quality_validated"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
    }


def s64_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "source_output_hash_count": int(summary["source_output_hash_count"]),
        "review_blocker_count": int(summary["review_blocker_count"]),
        "blocker_count": int(summary["blocker_count"]),
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "ue_internal_compositing_validation_passed": bool(summary["ue_internal_compositing_validation_passed"]),
        "production_compositing_quality_validated": bool(summary["production_compositing_quality_validated"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "primary_blocker": summary["primary_blocker"],
    }


def verified_s64_outputs(report: dict[str, Any]) -> list[dict[str, Any]]:
    verified = []
    for item in report.get("source_output_files", []):
        path = resolve_path(str(item["path"]))
        actual_hash = sha256_for(path)
        if actual_hash != str(item["sha256"]):
            raise ValueError(
                f"S65 source output hash mismatch for {item['path']}: "
                f"{actual_hash} != {item['sha256']}"
            )
        if int(item["size_bytes"]) != path.stat().st_size:
            raise ValueError(f"S65 source output size mismatch for {item['path']}")
        verified.append(
            {
                "path": norm(path),
                "size_bytes": int(item["size_bytes"]),
                "sha256": str(item["sha256"]),
                "frame_number": int(item.get("frame_number", len(verified))),
                "render_authority": str(item.get("render_authority", "movie_graph_pipeline_s60_ue_internal_composite")),
            }
        )
    return verified


def requested_validation_slots() -> list[dict[str, Any]]:
    return [
        {
            "slot_id": "output_hash_inspection",
            "blocking": True,
            "validation_status": "pending_production_compositing_validation",
            "validator_result": None,
            "validator_notes": None,
        },
        {
            "slot_id": "layer_composite_integrity",
            "blocking": True,
            "validation_status": "pending_production_compositing_validation",
            "validator_result": None,
            "validator_notes": None,
        },
        {
            "slot_id": "artifact_readability_review",
            "blocking": True,
            "validation_status": "pending_production_compositing_validation",
            "validator_result": None,
            "validator_notes": None,
        },
        {
            "slot_id": "frame_continuity_review",
            "blocking": True,
            "validation_status": "pending_production_compositing_validation",
            "validator_result": None,
            "validator_notes": None,
        },
    ]


def request_package_text(
    plan: dict[str, Any],
    source_outputs: list[dict[str, Any]],
    slots: list[dict[str, Any]],
) -> str:
    lines = [
        "# S65 UE-Internal Composite Production Validation Request",
        "",
        f"Plan trace: {plan['trace_id']}",
        f"Styleboard: {plan['styleboard_id']}",
        "",
        "Source gates",
        "- S63_mrg_ue_internal_composite_execution: UE-internal composite output hashes.",
        "- S64_mrg_ue_internal_composite_production_validation_blocker: validation still blocked.",
        "",
        "Source output hashes",
    ]
    for item in source_outputs:
        lines.append(
            f"- Frame {item['frame_number']}: {item['path']} sha256={item['sha256']}"
        )
    lines.extend(["", "Requested production compositing validation criteria"])
    for slot in slots:
        lines.append(f"- {slot['slot_id']}: pending")
    lines.extend(
        [
            "",
            "Requested decision fields",
            "- production_compositing_validation_recorded: pending external result",
            "- production_compositing_quality_validated: pending external result",
            "- validator_notes: pending external result",
            "",
            "No production compositing validation result is recorded.",
            "No production quality approval, runtime Data Channel receipt, visible Niagara, or final toon quality is claimed.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_request_package(
    destination: Path,
    plan: dict[str, Any],
    source_outputs: list[dict[str, Any]],
    slots: list[dict[str, Any]],
) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(request_package_text(plan, source_outputs, slots), encoding="utf-8")
    data = destination.read_bytes()
    return {
        "path": norm(destination),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "package_role": "production_compositing_validation_request_markdown",
        "source_output_hash_count": len(source_outputs),
        "review_status": "ready_for_production_compositing_validation",
        "decision_status": "pending",
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s63 = load_json(s63_path())
    s64 = load_json(s64_path())
    source_outputs = verified_s64_outputs(s64)
    slots = requested_validation_slots()
    request_package = write_request_package(
        output_root() / "s65_ue_internal_composite_production_validation_request.md",
        plan,
        source_outputs,
        slots,
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_request_package_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s63_mrg_ue_internal_composite_execution": s63_source_entry(s63_path(), s63),
            "s64_mrg_ue_internal_composite_production_validation_blocker": s64_source_entry(s64_path(), s64),
        },
        "production_validation_request_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-request-v1",
            "source_gate_ids": [
                "S64_mrg_ue_internal_composite_production_validation_blocker",
                "S63_mrg_ue_internal_composite_execution",
            ],
            "request_status": "ready_for_production_compositing_validation",
            "validation_actor_type": "production_compositing_validator",
            "observed_composite_surface": "ue_internal_movie_graph_composite_output_hashes",
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "source_output_files": copy.deepcopy(source_outputs),
        "validation_request_package_outputs": [request_package],
        "requested_validation_slots": slots,
        "validation": {
            "source_s64_current": True,
            "source_s63_current": True,
            "s63_output_hashes_verified": True,
            "request_package_written": True,
            "request_package_hash_verified": True,
            "validation_slots_exported": True,
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_request_package",
            "source_gate_count": 2,
            "source_output_hash_count": len(source_outputs),
            "validation_request_package_count": 1,
            "validation_request_package_written": True,
            "requested_validation_slot_count": len(slots),
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": len(source_outputs),
            "new_frames_rendered": 0,
            "output_hash_count": len(source_outputs),
            "primary_blocker": "awaiting_production_compositing_validation_result",
            "boundary": (
                "S65 UE-internal composite production validation request package over S63 output "
                "hashes and the S64 blocker only; it asks a production compositing validator "
                "to inspect the UE-internal composite output and does not prove production "
                "compositing validation, production quality approval, runtime Data Channel "
                "receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a production compositing validator complete the S65 requested validation slots.",
            "Record a real human art-direction review result for the S56/S57 criterion rows.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    for output in report["validation_request_package_outputs"]:
        print(f"wrote {output['path']} {output['sha256']}")
    print(
        "s65_request_packages="
        f"{report['summary']['validation_request_package_count']} "
        f"outputs={report['summary']['source_output_hash_count']} "
        f"quality={report['summary']['production_compositing_quality_validated']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
