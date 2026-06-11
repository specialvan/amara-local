"""Build the S70 completed-result artifact contract.

S70 runs outside Unreal. It consumes S69's manual completion handoff and turns
the two blank intake artifacts into strict future completed-artifact contracts.
This is contract evidence only; it does not submit, validate, or record a
completed human review result, production compositing validation result,
quality approval, runtime Data Channel receipt, visible Niagara, or final toon
quality proof.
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
    resolve_path,
    sha256_for,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S69 = ROOT / "ue_mrg_ue_internal_composite_dual_result_completion_handoff.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_completed_result_artifact_contract.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s69_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S69_UE_INTERNAL_COMPOSITE_DUAL_RESULT_COMPLETION_HANDOFF", str(DEFAULT_S69)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S70_UE_INTERNAL_COMPOSITE_COMPLETED_RESULT_ARTIFACT_CONTRACT", str(DEFAULT_OUTPUT)))


def s69_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "intake_artifact_count": int(summary["intake_artifact_count"]),
        "human_review_required_row_count": int(summary["human_review_required_row_count"]),
        "production_validation_required_row_count": int(summary["production_validation_required_row_count"]),
        "completion_requirement_count": int(summary["completion_requirement_count"]),
        "manual_completion_handoff_recorded": bool(summary["manual_completion_handoff_recorded"]),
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


def verified_source_intake_fields(artifact: dict[str, Any]) -> dict[str, Any]:
    path = resolve_path(str(artifact["path"]))
    if sha256_for(path) != artifact["sha256"]:
        raise ValueError(f"S70 source intake hash mismatch for {artifact['path']}")
    if path.stat().st_size != int(artifact["size_bytes"]):
        raise ValueError(f"S70 source intake size mismatch for {artifact['path']}")
    return {
        "source_intake_path": artifact["path"],
        "source_intake_sha256": artifact["sha256"],
        "source_intake_size_bytes": int(artifact["size_bytes"]),
    }


def artifact_contracts(s69: dict[str, Any]) -> list[dict[str, Any]]:
    artifacts = {artifact["artifact_id"]: artifact for artifact in s69["intake_artifacts"]}
    human_rows = [
        row
        for row in s69["completion_requirement_rows"]
        if row["requirement_type"] == "human_review_result_row"
    ]
    production_rows = [
        row
        for row in s69["completion_requirement_rows"]
        if row["requirement_type"] == "production_compositing_validation_result_row"
    ]
    return [
        {
            "artifact_contract_id": "s56_completed_human_review_result_artifact",
            "source_gate_id": "S69_mrg_ue_internal_composite_dual_result_completion_handoff",
            "source_intake_artifact_id": "s56_human_review_result_intake",
            "actor_type": "human_art_direction_reviewer",
            "artifact_role": "completed_human_review_result_artifact",
            **verified_source_intake_fields(artifacts["s56_human_review_result_intake"]),
            "expected_row_count": len(human_rows),
            "expected_row_ids": [str(row["source_row_id"]) for row in human_rows],
            "required_top_level_fields": [
                "reviewer_name",
                "reviewer_role",
                "review_date",
                "reviewer_signature",
                "overall_decision",
            ],
            "required_row_fields": [
                "source_row_id",
                "selected_result",
                "reviewer_notes",
                "reviewer_initials",
            ],
            "allowed_results": ["pass", "revise", "fail"],
            "completed_artifact_present": False,
            "validation_status": "awaiting_completed_human_review_result_artifact",
        },
        {
            "artifact_contract_id": "s66_completed_production_validation_result_artifact",
            "source_gate_id": "S69_mrg_ue_internal_composite_dual_result_completion_handoff",
            "source_intake_artifact_id": "s66_production_compositing_validation_result_intake",
            "actor_type": "production_compositing_validator",
            "artifact_role": "completed_production_compositing_validation_result_artifact",
            **verified_source_intake_fields(artifacts["s66_production_compositing_validation_result_intake"]),
            "expected_row_count": len(production_rows),
            "expected_row_ids": [str(row["source_row_id"]) for row in production_rows],
            "required_top_level_fields": [
                "validator_name",
                "validator_role",
                "validation_date",
                "validator_signature",
                "overall_decision",
            ],
            "required_row_fields": [
                "source_row_id",
                "validator_result",
                "validator_notes",
                "validator_initials",
            ],
            "allowed_results": ["pass", "revise", "fail"],
            "completed_artifact_present": False,
            "validation_status": "awaiting_completed_production_validation_result_artifact",
        },
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s69 = load_json(s69_path())
    contracts = artifact_contracts(s69)
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_contract_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s69_mrg_ue_internal_composite_dual_result_completion_handoff": s69_source_entry(s69_path(), s69),
        },
        "completed_result_artifact_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-contract-v1",
            "source_gate_id": "S69_mrg_ue_internal_composite_dual_result_completion_handoff",
            "contract_status": "ready_to_validate_future_completed_result_artifacts",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "artifact_contracts": contracts,
        "validation": {
            "source_s69_current": True,
            "source_intake_artifact_hashes_verified": True,
            "artifact_contracts_present": True,
            "ready_to_validate_completed_artifacts": True,
            "completed_result_artifact_count": 0,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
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
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_contract",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s69["summary"]["source_gate_count"]),
            "intake_artifact_count": int(s69["summary"]["intake_artifact_count"]),
            "artifact_contract_count": len(contracts),
            "human_review_required_row_count": int(s69["summary"]["human_review_required_row_count"]),
            "production_validation_required_row_count": int(s69["summary"]["production_validation_required_row_count"]),
            "completion_requirement_count": int(s69["summary"]["completion_requirement_count"]),
            "completed_result_artifact_count": 0,
            "ready_to_validate_completed_artifacts": True,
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
            "frames_rendered": int(s69["summary"]["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s69["summary"]["output_hash_count"]),
            "primary_blocker": "awaiting_completed_result_artifact_submission",
            "boundary": (
                "S70 completed-result artifact contract over S69 only; it defines "
                "the expected completed human review and production validation "
                "artifact shapes but does not prove completed human review, "
                "production compositing validation, production quality approval, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Submit a completed S56 human review result artifact matching the S70 contract.",
            "Submit a completed S66 production validation result artifact matching the S70 contract.",
            "Validate both completed artifacts before retrying quality release.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(
        "artifact_contracts="
        f"{report['summary']['artifact_contract_count']} "
        f"completed={report['summary']['completed_result_artifact_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
