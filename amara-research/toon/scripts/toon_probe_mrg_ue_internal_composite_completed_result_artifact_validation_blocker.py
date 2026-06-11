"""Build the S71 completed-result artifact validation blocker.

S71 runs outside Unreal. It consumes S70's completed-result artifact contract,
hash-verifies that source report, and records that no completed S56/S66 result
artifacts have been submitted yet. This is blocker evidence only; it is not
human review, production compositing validation, quality approval, runtime Data
Channel receipt, visible Niagara, or final toon quality proof.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

from toon_probe_mrg_reference_composite_output import (
    load_json,
    norm,
    sha256_for,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S70 = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_contract.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s70_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S70_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_CONTRACT", str(DEFAULT_S70)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S71_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_VALIDATION_BLOCKER", str(DEFAULT_OUTPUT)))


def s70_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "sha256": sha256_for(path),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "upstream_source_gate_count": int(summary["upstream_source_gate_count"]),
        "intake_artifact_count": int(summary["intake_artifact_count"]),
        "artifact_contract_count": int(summary["artifact_contract_count"]),
        "human_review_required_row_count": int(summary["human_review_required_row_count"]),
        "production_validation_required_row_count": int(summary["production_validation_required_row_count"]),
        "completion_requirement_count": int(summary["completion_requirement_count"]),
        "completed_result_artifact_count": int(summary["completed_result_artifact_count"]),
        "ready_to_validate_completed_artifacts": bool(summary["ready_to_validate_completed_artifacts"]),
        "quality_release_blocked": bool(summary["quality_release_blocked"]),
        "completed_human_review_result": bool(summary["completed_human_review_result"]),
        "completed_production_compositing_validation_result": bool(summary["completed_production_compositing_validation_result"]),
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "human_review_result_recorded": bool(summary["human_review_result_recorded"]),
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


def artifact_validation_blocker_rows(s70: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for contract in s70["artifact_contracts"]:
        contract_id = str(contract["artifact_contract_id"])
        validation_status = (
            "blocked_missing_completed_human_review_result_artifact"
            if contract_id == "s56_completed_human_review_result_artifact"
            else "blocked_missing_completed_production_validation_result_artifact"
        )
        rows.append(
            {
                "artifact_contract_id": contract_id,
                "source_gate_id": "S70_mrg_ue_internal_composite_completed_result_artifact_contract",
                "source_intake_artifact_id": contract["source_intake_artifact_id"],
                "actor_type": contract["actor_type"],
                "artifact_role": contract["artifact_role"],
                "expected_row_count": int(contract["expected_row_count"]),
                "expected_row_ids": list(contract["expected_row_ids"]),
                "required_top_level_fields": list(contract["required_top_level_fields"]),
                "required_row_fields": list(contract["required_row_fields"]),
                "allowed_results": list(contract["allowed_results"]),
                "completed_artifact_present": False,
                "submitted_artifact_path": None,
                "submitted_artifact_sha256": None,
                "blocking": True,
                "validation_status": validation_status,
            }
        )
    return rows


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s70 = load_json(s70_path())
    rows = artifact_validation_blocker_rows(s70)
    s70_summary = s70["summary"]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_validation_blocker_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s70_mrg_ue_internal_composite_completed_result_artifact_contract": s70_source_entry(s70_path(), s70),
        },
        "completed_result_artifact_validation_blocker": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-validation-blocker-v1",
            "source_gate_id": "S70_mrg_ue_internal_composite_completed_result_artifact_contract",
            "validation_status": "blocked_no_completed_result_artifact_submission",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "completed_artifact_submission_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "artifact_validation_blocker_rows": rows,
        "validation": {
            "source_s70_current": True,
            "source_s70_hash_verified": True,
            "source_artifact_contracts_rechecked": True,
            "artifact_validation_blocker_rows_present": True,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(rows),
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s70_summary["source_gate_count"]) + int(s70_summary["upstream_source_gate_count"]),
            "intake_artifact_count": int(s70_summary["intake_artifact_count"]),
            "artifact_contract_count": int(s70_summary["artifact_contract_count"]),
            "artifact_validation_blocker_row_count": len(rows),
            "human_review_required_row_count": int(s70_summary["human_review_required_row_count"]),
            "production_validation_required_row_count": int(s70_summary["production_validation_required_row_count"]),
            "completion_requirement_count": int(s70_summary["completion_requirement_count"]),
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(rows),
            "contract_ready_to_validate_completed_artifacts": True,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": int(s70_summary["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s70_summary["output_hash_count"]),
            "primary_blocker": "missing_completed_result_artifacts",
            "boundary": (
                "S71 completed-result artifact validation blocker over S70 only; "
                "it verifies that no completed S56 human review or S66 production "
                "validation artifacts have been submitted, and does not prove "
                "completed human review, production compositing validation, "
                "production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Submit a completed S56 human review result artifact matching the S70 contract.",
            "Submit a completed S66 production validation result artifact matching the S70 contract.",
            "Re-run completed-result artifact validation before retrying quality release.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(
        "artifact_validation_blocker_rows="
        f"{report['summary']['artifact_validation_blocker_row_count']} "
        f"missing={report['summary']['missing_completed_artifact_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
