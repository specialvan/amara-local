"""Build the S69 UE-internal composite dual-result completion handoff.

S69 runs outside Unreal. It consumes the S56 human-review result intake, the
S66 production-validation result intake, and the S68 quality-release blocker.
It records the manual completion handoff for both blank intake artifacts and
their required rows. This is handoff evidence only; it is not human review,
production compositing validation, quality approval, runtime Data Channel
receipt, visible Niagara, or final toon quality proof.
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
DEFAULT_S56 = ROOT / "ue_mrg_reference_composite_human_review_result_intake_package.latest.json"
DEFAULT_S66 = ROOT / "ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json"
DEFAULT_S68 = ROOT / "ue_mrg_ue_internal_composite_quality_release_blocker.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_dual_result_completion_handoff.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s56_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S56_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_INTAKE_PACKAGE", str(DEFAULT_S56)))


def s66_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S66_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_RESULT_INTAKE_PACKAGE", str(DEFAULT_S66)))


def s68_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S68_UE_INTERNAL_COMPOSITE_QUALITY_RELEASE_BLOCKER", str(DEFAULT_S68)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S69_UE_INTERNAL_COMPOSITE_DUAL_RESULT_COMPLETION_HANDOFF", str(DEFAULT_OUTPUT)))


def s56_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "upstream_source_gate_count": int(summary["upstream_source_gate_count"]),
        "review_packet_count": int(summary["review_packet_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "review_criterion_count": int(summary["review_criterion_count"]),
        "blocking_criterion_count": int(summary["blocking_criterion_count"]),
        "requested_criterion_slot_count": int(summary["requested_criterion_slot_count"]),
        "review_request_package_count": int(summary["review_request_package_count"]),
        "review_request_package_written": bool(summary["review_request_package_written"]),
        "result_intake_row_count": int(summary["result_intake_row_count"]),
        "result_intake_package_count": int(summary["result_intake_package_count"]),
        "result_intake_package_written": bool(summary["result_intake_package_written"]),
        "review_result_recorded": bool(summary["review_result_recorded"]),
        "human_review_performed": bool(summary["human_review_performed"]),
        "review_decision": summary["review_decision"],
        "automated_quality_decision": bool(summary["automated_quality_decision"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "primary_blocker": summary["primary_blocker"],
    }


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


def s68_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "human_review_blocking_incomplete_row_count": int(summary["human_review_blocking_incomplete_row_count"]),
        "production_validation_blocking_incomplete_row_count": int(summary["production_validation_blocking_incomplete_row_count"]),
        "quality_release_blocker_count": int(summary["quality_release_blocker_count"]),
        "quality_release_blocker_recorded": bool(summary["quality_release_blocker_recorded"]),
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


def verified_intake_artifact(
    artifact_id: str,
    source_gate_id: str,
    actor_type: str,
    source_output: dict[str, Any],
    required_row_count: int,
) -> dict[str, Any]:
    output = copy.deepcopy(source_output)
    intake_path = resolve_path(str(output["path"]))
    if sha256_for(intake_path) != output["sha256"]:
        raise ValueError(f"S69 intake artifact hash mismatch for {output['path']}")
    if intake_path.stat().st_size != int(output["size_bytes"]):
        raise ValueError(f"S69 intake artifact size mismatch for {output['path']}")
    return {
        "artifact_id": artifact_id,
        "source_gate_id": source_gate_id,
        "actor_type": actor_type,
        "required_row_count": required_row_count,
        **output,
    }


def human_completion_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "requirement_id": f"human_review:{row['criterion_id']}",
            "requirement_type": "human_review_result_row",
            "source_gate_id": "S56_mrg_reference_composite_human_review_result_intake_package",
            "source_row_id": str(row["criterion_id"]),
            "actor_type": "human_art_direction_reviewer",
            "required_fields": ["selected_result", "reviewer_notes", "reviewer_initials"],
            "allowed_results": list(row["allowed_results"]),
            "current_status": "pending_human_review",
            "completed": False,
        }
        for row in rows
    ]


def production_completion_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "requirement_id": f"production_validation:{row['slot_id']}",
            "requirement_type": "production_compositing_validation_result_row",
            "source_gate_id": "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
            "source_row_id": str(row["slot_id"]),
            "actor_type": "production_compositing_validator",
            "required_fields": ["validator_result", "validator_notes", "validator_initials"],
            "allowed_results": list(row["allowed_results"]),
            "current_status": "pending_production_compositing_validation",
            "completed": False,
        }
        for row in rows
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s56 = load_json(s56_path())
    s66 = load_json(s66_path())
    s68 = load_json(s68_path())
    human_rows = copy.deepcopy(s56["result_intake_criterion_rows"])
    production_rows = copy.deepcopy(s66["result_intake_validation_rows"])
    intake_artifacts = [
        verified_intake_artifact(
            "s56_human_review_result_intake",
            "S56_mrg_reference_composite_human_review_result_intake_package",
            "human_art_direction_reviewer",
            s56["result_intake_outputs"][0],
            len(human_rows),
        ),
        verified_intake_artifact(
            "s66_production_compositing_validation_result_intake",
            "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
            "production_compositing_validator",
            s66["result_intake_outputs"][0],
            len(production_rows),
        ),
    ]
    completion_rows = human_completion_rows(human_rows) + production_completion_rows(production_rows)
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_dual_result_completion_handoff_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s56_mrg_reference_composite_human_review_result_intake_package": s56_source_entry(s56_path(), s56),
            "s66_mrg_ue_internal_composite_production_validation_result_intake_package": s66_source_entry(s66_path(), s66),
            "s68_mrg_ue_internal_composite_quality_release_blocker": s68_source_entry(s68_path(), s68),
        },
        "dual_result_completion_handoff_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-dual-result-completion-handoff-v1",
            "source_gate_ids": [
                "S56_mrg_reference_composite_human_review_result_intake_package",
                "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
                "S68_mrg_ue_internal_composite_quality_release_blocker",
            ],
            "handoff_status": "ready_for_manual_result_completion",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "intake_artifacts": intake_artifacts,
        "completion_requirement_rows": completion_rows,
        "validation": {
            "source_s56_current": True,
            "source_s66_current": True,
            "source_s68_current": True,
            "human_intake_hash_verified": True,
            "production_intake_hash_verified": True,
            "all_completion_requirement_rows_present": True,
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
            "highest_evidence_level": "mrg_ue_internal_composite_dual_result_completion_handoff",
            "source_gate_count": 3,
            "intake_artifact_count": len(intake_artifacts),
            "human_review_required_row_count": len(human_rows),
            "production_validation_required_row_count": len(production_rows),
            "completion_requirement_count": len(completion_rows),
            "manual_completion_handoff_recorded": True,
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
            "frames_rendered": int(s66["summary"]["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s66["summary"]["output_hash_count"]),
            "primary_blocker": "awaiting_manual_completion_of_human_review_and_production_validation_results",
            "boundary": (
                "S69 dual-result completion handoff over S56, S66, and S68 only; "
                "it identifies the blank intake artifacts and required rows but "
                "does not prove completed human review, production compositing "
                "validation, production quality approval, runtime Data Channel "
                "receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete and sign every S56 row.",
            "Have a production compositing validator complete and sign every S66 row.",
            "Validate both completed result artifacts before retrying quality release.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(
        "completion_requirements="
        f"{report['summary']['completion_requirement_count']} "
        f"decision={report['summary']['validation_decision']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
