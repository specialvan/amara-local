"""Build the S66 production compositing validation result intake package.

S66 runs outside Unreal. It consumes S65's production validation request
package and writes a blank Markdown intake form a future production
compositing validator can complete. This is an intake template only; it is not
a production compositing validation result, quality approval, runtime Data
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
DEFAULT_S65 = ROOT / "ue_mrg_ue_internal_composite_production_validation_request_package.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s66"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s65_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S65_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_REQUEST_PACKAGE", str(DEFAULT_S65)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S66_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_RESULT_INTAKE_PACKAGE", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S66_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_RESULT_INTAKE_ROOT", str(DEFAULT_OUTPUT_ROOT)))


def s65_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "source_output_hash_count": int(summary["source_output_hash_count"]),
        "validation_request_package_count": int(summary["validation_request_package_count"]),
        "validation_request_package_written": bool(summary["validation_request_package_written"]),
        "requested_validation_slot_count": int(summary["requested_validation_slot_count"]),
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "production_compositing_validation_recorded": bool(summary["production_compositing_validation_recorded"]),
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


def verify_request_package(package: dict[str, Any]) -> Path:
    package_path = resolve_path(str(package["path"]))
    expected_sha256 = str(package["sha256"])
    actual_sha256 = sha256_for(package_path)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            f"S66 source request package hash mismatch for {package['path']}: "
            f"{actual_sha256} != {expected_sha256}"
        )
    return package_path


def result_intake_rows(slots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "slot_id": str(slot["slot_id"]),
            "blocking": bool(slot["blocking"]),
            "validation_status": "pending_production_compositing_validation",
            "allowed_results": ["pass", "revise", "fail"],
            "validator_result": None,
            "validator_notes": None,
            "validator_initials": None,
        }
        for slot in slots
    ]


def intake_text(
    plan: dict[str, Any],
    request_package: dict[str, Any],
    rows: list[dict[str, Any]],
) -> str:
    lines = [
        "# S66 UE-Internal Composite Production Validation Result Intake",
        "",
        f"Plan trace: {plan['trace_id']}",
        f"Styleboard: {plan['styleboard_id']}",
        "",
        "Source gate",
        "- S65: production validation request package hash verified.",
        "",
        "Source request package",
        f"- Path: {request_package['path']}",
        f"- SHA-256: {request_package['sha256']}",
        "",
        "Validator",
        "- Name:",
        "- Role:",
        "- Date:",
        "- Signature or initials:",
        "",
        "Overall decision",
        "- Decision: pending",
        "- Allowed values: pass, revise, fail",
        "- Notes:",
        "",
        "Validation result rows",
    ]
    for row in rows:
        lines.extend(
            [
                f"- {row['slot_id']}: pending",
                f"  - Blocking: {str(bool(row['blocking'])).lower()}",
                "  - Selected result:",
                "  - Validator notes:",
                "  - Validator initials:",
            ]
        )
    lines.extend(
        [
            "",
            "This is a blank intake template.",
            "No production compositing validation result is recorded in this intake package.",
            "No production quality approval is recorded in this intake package.",
            "No runtime Data Channel receipt, visible Niagara, or final toon quality is claimed.",
            "A later gate must validate a completed and signed intake artifact before any production validation result is recorded.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_result_intake(
    destination: Path,
    plan: dict[str, Any],
    request_package: dict[str, Any],
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(intake_text(plan, request_package, rows), encoding="utf-8")
    data = destination.read_bytes()
    return {
        "path": norm(destination),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "package_role": "production_compositing_validation_result_intake_markdown",
        "source_request_package_path": request_package["path"],
        "source_request_package_sha256": request_package["sha256"],
        "validation_slot_ids": [str(row["slot_id"]) for row in rows],
        "intake_status": "ready_to_record_production_compositing_validation_result",
        "completed_result_artifact": False,
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s65 = load_json(s65_path())
    request_package = s65["validation_request_package_outputs"][0]
    verify_request_package(request_package)
    slots = copy.deepcopy(s65["requested_validation_slots"])
    rows = result_intake_rows(slots)
    intake_package = write_result_intake(
        output_root() / "s66_ue_internal_composite_production_validation_result_intake.md",
        plan,
        request_package,
        rows,
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_result_intake_package_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s65_mrg_ue_internal_composite_production_validation_request_package": s65_source_entry(s65_path(), s65),
        },
        "production_validation_result_intake_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-result-intake-v1",
            "source_gate_id": "S65_mrg_ue_internal_composite_production_validation_request_package",
            "intake_status": "ready_to_record_production_compositing_validation_result",
            "validation_actor_type": "production_compositing_validator",
            "result_artifact_status": "blank_template_only",
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "validation_decision": "pending",
        },
        "result_intake_outputs": [intake_package],
        "result_intake_validation_rows": rows,
        "validation": {
            "source_s65_current": True,
            "source_request_package_hash_verified": True,
            "result_intake_template_written": True,
            "result_intake_template_hash_verified": True,
            "validation_rows_exported": True,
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
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_result_intake_package",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s65["summary"]["source_gate_count"]),
            "source_output_hash_count": int(s65["summary"]["source_output_hash_count"]),
            "validation_request_package_count": int(s65["summary"]["validation_request_package_count"]),
            "validation_request_package_written": bool(s65["summary"]["validation_request_package_written"]),
            "requested_validation_slot_count": len(rows),
            "result_intake_row_count": len(rows),
            "result_intake_package_count": 1,
            "result_intake_package_written": True,
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": int(s65["summary"]["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s65["summary"]["output_hash_count"]),
            "primary_blocker": "awaiting_completed_production_compositing_validation_result",
            "boundary": (
                "S66 UE-internal composite production validation result intake package "
                "over S65 request package only; it is a blank template and does not "
                "prove production compositing validation, production quality approval, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a production compositing validator complete and sign the S66 intake template.",
            "Validate the completed production compositing validation result in a later evidence gate.",
            "Repeat with completed human art-direction review result, runtime Data Channel receipt, and visible Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    for output in report["result_intake_outputs"]:
        print(f"wrote {output['path']} {output['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
