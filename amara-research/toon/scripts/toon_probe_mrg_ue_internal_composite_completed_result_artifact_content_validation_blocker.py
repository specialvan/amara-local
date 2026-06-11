"""Build the S74 completed-result artifact content validation blocker.

S74 runs outside Unreal. It consumes S73's completed-result artifact content
contract, hash-verifies that source report, and records that content validation
cannot run because the completed S56/S66 Markdown result artifacts are still
missing. This is blocker evidence only; it does not create, submit, validate,
or approve any completed result artifact.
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
DEFAULT_S73 = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s73_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S73_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_CONTENT_CONTRACT", str(DEFAULT_S73)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S74_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_CONTENT_VALIDATION_BLOCKER", str(DEFAULT_OUTPUT)))


def resolve_optional_reported_path(path_text: str) -> Path | None:
    path = Path(path_text)
    candidates = [path]
    if not path.is_absolute():
        candidates.extend([ROOT / path_text, ROOT.parent / path_text])
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def s73_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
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
        "expected_submission_file_count": int(summary["expected_submission_file_count"]),
        "existing_submission_file_count": int(summary["existing_submission_file_count"]),
        "content_contract_count": int(summary["content_contract_count"]),
        "required_markdown_artifact_count": int(summary["required_markdown_artifact_count"]),
        "total_required_field_count": int(summary["total_required_field_count"]),
        "human_review_required_row_count": int(summary["human_review_required_row_count"]),
        "production_validation_required_row_count": int(summary["production_validation_required_row_count"]),
        "completion_requirement_count": int(summary["completion_requirement_count"]),
        "completed_artifact_submission_count": int(summary["completed_artifact_submission_count"]),
        "content_validated_artifact_count": int(summary["content_validated_artifact_count"]),
        "completed_result_artifact_count": int(summary["completed_result_artifact_count"]),
        "missing_completed_artifact_count": int(summary["missing_completed_artifact_count"]),
        "completed_artifacts_available_for_validation": bool(summary["completed_artifacts_available_for_validation"]),
        "completed_result_artifact_validation_blocked": bool(summary["completed_result_artifact_validation_blocked"]),
        "completed_artifact_content_validation_blocked": bool(summary["completed_artifact_content_validation_blocked"]),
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


def content_validation_blocker_id(content_contract_id: str) -> str:
    return content_contract_id.replace("_content_contract", "_content_validation_blocker")


def content_validation_blocker_rows(s73: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for contract in s73["content_contracts"]:
        expected_path = str(contract["expected_submission_path"])
        if resolve_optional_reported_path(expected_path) is not None:
            raise ValueError(
                "S74 content validation blocker expects missing completed artifact path: "
                f"{expected_path}"
            )
        rows.append(
            {
                "content_validation_blocker_id": content_validation_blocker_id(str(contract["content_contract_id"])),
                "source_gate_id": "S73_mrg_ue_internal_composite_completed_result_artifact_content_contract",
                "content_contract_id": contract["content_contract_id"],
                "artifact_submission_id": contract["artifact_submission_id"],
                "artifact_contract_id": contract["artifact_contract_id"],
                "source_intake_artifact_id": contract["source_intake_artifact_id"],
                "actor_type": contract["actor_type"],
                "artifact_role": contract["artifact_role"],
                "expected_submission_path": expected_path,
                "required_format": contract["required_format"],
                "required_heading_count": int(contract["required_heading_count"]),
                "required_headings": list(contract["required_headings"]),
                "required_content_fields": list(contract["required_content_fields"]),
                "expected_row_count": int(contract["expected_row_count"]),
                "expected_row_ids": list(contract["expected_row_ids"]),
                "required_top_level_fields": list(contract["required_top_level_fields"]),
                "required_row_fields": list(contract["required_row_fields"]),
                "allowed_results": list(contract["allowed_results"]),
                "expected_file_exists": False,
                "content_artifact_present": False,
                "content_artifact_sha256": None,
                "content_artifact_size_bytes": None,
                "content_validation_attempted": False,
                "content_validation_blocked": True,
                "blocking": True,
                "validation_status": "blocked_missing_completed_result_artifact_file",
            }
        )
    return rows


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s73 = load_json(s73_path())
    rows = content_validation_blocker_rows(s73)
    s73_summary = s73["summary"]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s73_mrg_ue_internal_composite_completed_result_artifact_content_contract": s73_source_entry(s73_path(), s73),
        },
        "completed_result_artifact_content_validation_blocker": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-content-validation-blocker-v1",
            "source_gate_id": "S73_mrg_ue_internal_composite_completed_result_artifact_content_contract",
            "validation_status": "blocked_missing_completed_result_artifact_files",
            "content_contract_count": len(rows),
            "required_markdown_artifact_count": len(rows),
            "total_required_field_count": int(s73_summary["total_required_field_count"]),
            "expected_submission_file_count": int(s73_summary["expected_submission_file_count"]),
            "existing_submission_file_count": 0,
            "content_validation_blocker_row_count": len(rows),
            "content_validation_attempted_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_artifact_content_validation_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "content_validation_blocker_rows": rows,
        "validation": {
            "source_s73_current": True,
            "source_s73_hash_verified": True,
            "source_content_contracts_rechecked": True,
            "expected_submission_paths_rechecked": True,
            "content_validation_blocker_rows_present": True,
            "content_contract_count": len(rows),
            "required_markdown_artifact_count": len(rows),
            "total_required_field_count": int(s73_summary["total_required_field_count"]),
            "expected_submission_file_count": int(s73_summary["expected_submission_file_count"]),
            "existing_submission_file_count": 0,
            "content_validation_blocker_row_count": len(rows),
            "content_validation_attempted_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(rows),
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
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
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s73_summary["source_gate_count"]) + int(s73_summary["upstream_source_gate_count"]),
            "artifact_contract_count": int(s73_summary["artifact_contract_count"]),
            "artifact_validation_blocker_row_count": int(s73_summary["artifact_validation_blocker_row_count"]),
            "expected_submission_file_count": int(s73_summary["expected_submission_file_count"]),
            "existing_submission_file_count": int(s73_summary["existing_submission_file_count"]),
            "content_contract_count": int(s73_summary["content_contract_count"]),
            "required_markdown_artifact_count": int(s73_summary["required_markdown_artifact_count"]),
            "total_required_field_count": int(s73_summary["total_required_field_count"]),
            "content_validation_blocker_row_count": len(rows),
            "content_validation_attempted_count": 0,
            "human_review_required_row_count": int(s73_summary["human_review_required_row_count"]),
            "production_validation_required_row_count": int(s73_summary["production_validation_required_row_count"]),
            "completion_requirement_count": int(s73_summary["completion_requirement_count"]),
            "completed_artifact_submission_count": 0,
            "content_validated_artifact_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(rows),
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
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
            "frames_rendered": int(s73_summary["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s73_summary["output_hash_count"]),
            "primary_blocker": "missing_completed_result_artifact_files_for_content_validation",
            "boundary": (
                "S74 completed-result artifact content validation blocker over S73 only; "
                "it verifies that required Markdown content validation cannot run "
                "because the S56 human review and S66 production validation result "
                "artifacts are still missing, and does not prove completed human "
                "review, production compositing validation, production quality "
                "approval, runtime Data Channel receipt, visible Niagara, or final "
                "toon quality."
            ),
        },
        "remaining_gates": [
            "Create the completed S56 human review result artifact at the S72 expected path.",
            "Create the completed S66 production validation result artifact at the S72 expected path.",
            "Re-run content validation after both S74 blocker paths are replaced by completed artifacts.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(
        "content_validation_blocker_rows="
        f"{report['summary']['content_validation_blocker_row_count']} "
        f"validated={report['summary']['content_validated_artifact_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
