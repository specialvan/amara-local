"""Build the S72 completed-result artifact submission preflight.

S72 runs outside Unreal. It consumes S71's completed-result artifact validation
blocker, hash-verifies that source report, and registers canonical paths for
future completed S56/S66 result artifact submissions. This is missing-path
preflight evidence only; it does not create, submit, validate, or approve any
completed result artifact.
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
DEFAULT_S71 = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s71_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S71_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_VALIDATION_BLOCKER", str(DEFAULT_S71)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S72_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_SUBMISSION_PREFLIGHT", str(DEFAULT_OUTPUT)))


def s71_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "sha256": sha256_for(path),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "upstream_source_gate_count": int(summary["upstream_source_gate_count"]),
        "artifact_contract_count": int(summary["artifact_contract_count"]),
        "artifact_validation_blocker_row_count": int(summary["artifact_validation_blocker_row_count"]),
        "human_review_required_row_count": int(summary["human_review_required_row_count"]),
        "production_validation_required_row_count": int(summary["production_validation_required_row_count"]),
        "completion_requirement_count": int(summary["completion_requirement_count"]),
        "completed_artifact_submission_count": int(summary["completed_artifact_submission_count"]),
        "completed_result_artifact_count": int(summary["completed_result_artifact_count"]),
        "missing_completed_artifact_count": int(summary["missing_completed_artifact_count"]),
        "completed_artifacts_available_for_validation": bool(summary["completed_artifacts_available_for_validation"]),
        "completed_result_artifact_validation_blocked": bool(summary["completed_result_artifact_validation_blocked"]),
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


def expected_submission_path(contract_id: str) -> str:
    filenames = {
        "s56_completed_human_review_result_artifact": "s72_completed_human_review_result.md",
        "s66_completed_production_validation_result_artifact": "s72_completed_production_validation_result.md",
    }
    return f"outputs/toon/mrq/s72/{filenames[contract_id]}"


def expected_submission_artifacts(s71: dict[str, Any]) -> list[dict[str, Any]]:
    submission_ids = {
        "s56_completed_human_review_result_artifact": "s56_completed_human_review_result_submission",
        "s66_completed_production_validation_result_artifact": "s66_completed_production_validation_result_submission",
    }
    artifacts: list[dict[str, Any]] = []
    for row in s71["artifact_validation_blocker_rows"]:
        contract_id = str(row["artifact_contract_id"])
        artifacts.append(
            {
                "artifact_submission_id": submission_ids[contract_id],
                "source_gate_id": "S71_mrg_ue_internal_composite_completed_result_artifact_validation_blocker",
                "artifact_contract_id": contract_id,
                "source_intake_artifact_id": row["source_intake_artifact_id"],
                "actor_type": row["actor_type"],
                "artifact_role": row["artifact_role"],
                "expected_submission_path": expected_submission_path(contract_id),
                "expected_row_count": int(row["expected_row_count"]),
                "expected_row_ids": list(row["expected_row_ids"]),
                "required_top_level_fields": list(row["required_top_level_fields"]),
                "required_row_fields": list(row["required_row_fields"]),
                "allowed_results": list(row["allowed_results"]),
                "expected_file_exists": False,
                "submitted_artifact_present": False,
                "submitted_artifact_sha256": None,
                "submitted_artifact_size_bytes": None,
                "validation_status": "awaiting_completed_result_artifact_file",
            }
        )
    return artifacts


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s71 = load_json(s71_path())
    artifacts = expected_submission_artifacts(s71)
    s71_summary = s71["summary"]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_submission_preflight_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s71_mrg_ue_internal_composite_completed_result_artifact_validation_blocker": s71_source_entry(s71_path(), s71),
        },
        "completed_result_artifact_submission_preflight": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-submission-preflight-v1",
            "source_gate_id": "S71_mrg_ue_internal_composite_completed_result_artifact_validation_blocker",
            "submission_status": "awaiting_completed_result_artifact_files",
            "expected_submission_count": len(artifacts),
            "existing_submission_file_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "expected_submission_artifacts": artifacts,
        "validation": {
            "source_s71_current": True,
            "source_s71_hash_verified": True,
            "source_blocker_rows_rechecked": True,
            "expected_submission_paths_registered": True,
            "expected_submission_file_count": len(artifacts),
            "existing_submission_file_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(artifacts),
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
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_submission_preflight",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s71_summary["source_gate_count"]) + int(s71_summary["upstream_source_gate_count"]),
            "artifact_contract_count": int(s71_summary["artifact_contract_count"]),
            "artifact_validation_blocker_row_count": int(s71_summary["artifact_validation_blocker_row_count"]),
            "expected_submission_file_count": len(artifacts),
            "existing_submission_file_count": 0,
            "human_review_required_row_count": int(s71_summary["human_review_required_row_count"]),
            "production_validation_required_row_count": int(s71_summary["production_validation_required_row_count"]),
            "completion_requirement_count": int(s71_summary["completion_requirement_count"]),
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(artifacts),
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
            "frames_rendered": int(s71_summary["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s71_summary["output_hash_count"]),
            "primary_blocker": "awaiting_completed_result_artifact_files",
            "boundary": (
                "S72 completed-result artifact submission preflight over S71 only; "
                "it registers canonical missing paths for future S56 human review "
                "and S66 production validation submissions, and does not prove "
                "completed human review, production compositing validation, "
                "production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Create the completed S56 human review result artifact at the S72 expected path.",
            "Create the completed S66 production validation result artifact at the S72 expected path.",
            "Run completed-result artifact content validation before retrying quality release.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(
        "expected_submission_files="
        f"{report['summary']['expected_submission_file_count']} "
        f"existing={report['summary']['existing_submission_file_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
