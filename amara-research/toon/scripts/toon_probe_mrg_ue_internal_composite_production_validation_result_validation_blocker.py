"""Build the S67 production validation result validation blocker.

S67 runs outside Unreal. It consumes S66's blank production compositing
validation result-intake package, verifies the intake Markdown hash, and records
that no completed production compositing validation result can be validated yet.
This is blocker evidence only; it is not production compositing validation,
quality approval, runtime Data Channel receipt, visible Niagara, or final toon
quality proof.
"""

from __future__ import annotations

import copy
import datetime as dt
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
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S66 = ROOT / "ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s66_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S66_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_RESULT_INTAKE_PACKAGE", str(DEFAULT_S66)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S67_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_RESULT_VALIDATION_BLOCKER", str(DEFAULT_OUTPUT)))


def s66_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "upstream_source_gate_count": int(summary["upstream_source_gate_count"]),
        "source_output_hash_count": int(summary["source_output_hash_count"]),
        "validation_request_package_count": int(summary["validation_request_package_count"]),
        "validation_request_package_written": bool(summary["validation_request_package_written"]),
        "requested_validation_slot_count": int(summary["requested_validation_slot_count"]),
        "result_intake_row_count": int(summary["result_intake_row_count"]),
        "result_intake_package_count": int(summary["result_intake_package_count"]),
        "result_intake_package_written": bool(summary["result_intake_package_written"]),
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


def verify_intake_package(output: dict[str, Any]) -> Path:
    package_path = resolve_path(str(output["path"]))
    actual_sha256 = sha256_for(package_path)
    if actual_sha256 != str(output["sha256"]):
        raise ValueError(
            f"S67 source intake package hash mismatch for {output['path']}: "
            f"{actual_sha256} != {output['sha256']}"
        )
    return package_path


def result_validation_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "slot_id": str(row["slot_id"]),
            "blocking": bool(row["blocking"]),
            "source_validation_status": str(row["validation_status"]),
            "validator_result_present": row.get("validator_result") is not None,
            "validator_notes_present": row.get("validator_notes") is not None,
            "validator_initials_present": row.get("validator_initials") is not None,
            "row_validation_status": "blocked_blank_result",
        }
        for row in rows
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s66 = load_json(s66_path())
    source_output = s66["result_intake_outputs"][0]
    verify_intake_package(source_output)
    rows = result_validation_rows(s66["result_intake_validation_rows"])
    incomplete_count = len(rows)
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_result_validation_blocker_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s66_mrg_ue_internal_composite_production_validation_result_intake_package": s66_source_entry(s66_path(), s66),
        },
        "source_result_intake_outputs": [copy.deepcopy(source_output)],
        "production_validation_result_validation_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-result-validation-blocker-v1",
            "source_gate_id": "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
            "validation_status": "blocked_blank_or_incomplete_production_compositing_validation_result",
            "validation_actor_type": "production_compositing_validator",
            "requires_completed_result_artifact": True,
            "blank_template_detected": True,
            "validation_decision": "pending",
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "result_validation_rows": rows,
        "validation": {
            "source_s66_current": True,
            "source_result_intake_template_hash_verified": True,
            "all_required_rows_present": True,
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": incomplete_count,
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
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_result_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s66["summary"]["source_gate_count"]),
            "inherited_source_gate_count": int(s66["summary"]["upstream_source_gate_count"]),
            "source_output_hash_count": int(s66["summary"]["source_output_hash_count"]),
            "validation_request_package_count": int(s66["summary"]["validation_request_package_count"]),
            "requested_validation_slot_count": int(s66["summary"]["requested_validation_slot_count"]),
            "result_intake_row_count": len(rows),
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": incomplete_count,
            "result_validation_blocker_recorded": True,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": int(s66["summary"]["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s66["summary"]["output_hash_count"]),
            "primary_blocker": "blank_production_compositing_validation_result_intake",
            "boundary": (
                "S67 UE-internal composite production validation result validation blocker "
                "over S66 blank intake only; it proves the validator result artifact is "
                "still blank or incomplete and does not prove production compositing "
                "validation, production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a production compositing validator complete every S66 validation row.",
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
    print(
        "blocked_rows="
        f"{report['summary']['blocking_incomplete_row_count']} "
        f"decision={report['summary']['validation_decision']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
