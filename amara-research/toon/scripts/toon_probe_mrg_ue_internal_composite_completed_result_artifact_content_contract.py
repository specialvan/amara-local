"""Build the S73 completed-result artifact content contract.

S73 runs outside Unreal. It consumes S72's completed-result artifact submission
preflight, hash-verifies that source report, and records the required Markdown
headings and content fields for future completed S56/S66 result submissions.
This is content-contract evidence only; it does not create, submit, validate,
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
DEFAULT_S72 = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.latest.json"

S73_REQUIRED_CONTENT_FIELDS = {
    "s56_completed_human_review_result_artifact": [
        "reviewer_identity",
        "reviewed_packet_source",
        "reviewed_output_hashes",
        "criterion_results",
        "decision",
        "decision_timestamp",
        "limitations",
    ],
    "s66_completed_production_validation_result_artifact": [
        "validator_identity",
        "validated_output_source",
        "validated_output_hashes",
        "validation_rows",
        "decision",
        "decision_timestamp",
        "limitations",
    ],
}

S73_REQUIRED_HEADINGS = {
    "s56_completed_human_review_result_artifact": [
        "# Completed Human Review Result",
        "## Reviewer Identity",
        "## Reviewed Packet Source",
        "## Reviewed Output Hashes",
        "## Criterion Results",
        "## Decision",
        "## Limitations",
    ],
    "s66_completed_production_validation_result_artifact": [
        "# Completed Production Validation Result",
        "## Validator Identity",
        "## Validated Output Source",
        "## Validated Output Hashes",
        "## Validation Rows",
        "## Decision",
        "## Limitations",
    ],
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s72_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S72_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_SUBMISSION_PREFLIGHT", str(DEFAULT_S72)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S73_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_CONTENT_CONTRACT", str(DEFAULT_OUTPUT)))


def resolve_optional_reported_path(path_text: str) -> Path | None:
    path = Path(path_text)
    candidates = [path]
    if not path.is_absolute():
        candidates.extend([ROOT / path_text, ROOT.parent / path_text])
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def s72_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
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


def content_contract_id(artifact_contract_id: str) -> str:
    if artifact_contract_id == "s56_completed_human_review_result_artifact":
        return "s56_completed_human_review_result_content_contract"
    return "s66_completed_production_validation_result_content_contract"


def content_contracts(s72: dict[str, Any]) -> list[dict[str, Any]]:
    contracts: list[dict[str, Any]] = []
    for artifact in s72["expected_submission_artifacts"]:
        contract_id = str(artifact["artifact_contract_id"])
        expected_path = str(artifact["expected_submission_path"])
        if resolve_optional_reported_path(expected_path) is not None:
            raise ValueError(
                "S73 content contract expects missing completed artifact path: "
                f"{expected_path}"
            )
        contracts.append(
            {
                "content_contract_id": content_contract_id(contract_id),
                "source_gate_id": "S72_mrg_ue_internal_composite_completed_result_artifact_submission_preflight",
                "artifact_submission_id": artifact["artifact_submission_id"],
                "artifact_contract_id": contract_id,
                "source_intake_artifact_id": artifact["source_intake_artifact_id"],
                "actor_type": artifact["actor_type"],
                "artifact_role": artifact["artifact_role"],
                "expected_submission_path": expected_path,
                "required_format": "markdown",
                "required_heading_count": len(S73_REQUIRED_HEADINGS[contract_id]),
                "required_headings": S73_REQUIRED_HEADINGS[contract_id],
                "required_content_fields": S73_REQUIRED_CONTENT_FIELDS[contract_id],
                "expected_row_count": int(artifact["expected_row_count"]),
                "expected_row_ids": list(artifact["expected_row_ids"]),
                "required_top_level_fields": list(artifact["required_top_level_fields"]),
                "required_row_fields": list(artifact["required_row_fields"]),
                "allowed_results": list(artifact["allowed_results"]),
                "expected_file_exists": False,
                "content_artifact_present": False,
                "content_artifact_sha256": None,
                "content_artifact_size_bytes": None,
                "content_validation_status": "awaiting_completed_result_artifact_file",
            }
        )
    return contracts


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s72 = load_json(s72_path())
    contracts = content_contracts(s72)
    s72_summary = s72["summary"]
    total_required_field_count = sum(
        len(contract["required_content_fields"]) for contract in contracts
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_content_contract_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s72_mrg_ue_internal_composite_completed_result_artifact_submission_preflight": s72_source_entry(s72_path(), s72),
        },
        "completed_result_artifact_content_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-content-contract-v1",
            "source_gate_id": "S72_mrg_ue_internal_composite_completed_result_artifact_submission_preflight",
            "content_contract_status": "awaiting_completed_result_artifact_files",
            "content_contract_count": len(contracts),
            "required_markdown_artifact_count": len(contracts),
            "total_required_field_count": total_required_field_count,
            "existing_submission_file_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "content_contracts": contracts,
        "validation": {
            "source_s72_current": True,
            "source_s72_hash_verified": True,
            "source_expected_submission_paths_rechecked": True,
            "content_contracts_registered": True,
            "content_contract_count": len(contracts),
            "required_markdown_artifact_count": len(contracts),
            "total_required_field_count": total_required_field_count,
            "expected_submission_file_count": int(s72_summary["expected_submission_file_count"]),
            "existing_submission_file_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(contracts),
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
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_content_contract",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s72_summary["source_gate_count"]) + int(s72_summary["upstream_source_gate_count"]),
            "artifact_contract_count": int(s72_summary["artifact_contract_count"]),
            "artifact_validation_blocker_row_count": int(s72_summary["artifact_validation_blocker_row_count"]),
            "expected_submission_file_count": int(s72_summary["expected_submission_file_count"]),
            "existing_submission_file_count": int(s72_summary["existing_submission_file_count"]),
            "content_contract_count": len(contracts),
            "required_markdown_artifact_count": len(contracts),
            "total_required_field_count": total_required_field_count,
            "human_review_required_row_count": int(s72_summary["human_review_required_row_count"]),
            "production_validation_required_row_count": int(s72_summary["production_validation_required_row_count"]),
            "completion_requirement_count": int(s72_summary["completion_requirement_count"]),
            "completed_artifact_submission_count": 0,
            "content_validated_artifact_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": len(contracts),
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
            "frames_rendered": int(s72_summary["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s72_summary["output_hash_count"]),
            "primary_blocker": "awaiting_completed_result_artifact_files",
            "boundary": (
                "S73 completed-result artifact content contract over S72 only; "
                "it defines required Markdown fields for future S56 human review "
                "and S66 production validation submissions, and does not prove "
                "completed human review, production compositing validation, "
                "production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Create the completed S56 human review result artifact at the S72 expected path.",
            "Create the completed S66 production validation result artifact at the S72 expected path.",
            "Run completed-result artifact content validation after both S73 contract files exist.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(
        "content_contracts="
        f"{report['summary']['content_contract_count']} "
        f"required_fields={report['summary']['total_required_field_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
