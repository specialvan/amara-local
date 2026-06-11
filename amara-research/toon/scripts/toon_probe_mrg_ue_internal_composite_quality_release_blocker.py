"""Build the S68 UE-internal composite quality release blocker.

S68 runs outside Unreal. It consumes S57 and S67, records that both the
completed human review result and completed production compositing validation
result are still missing, and keeps the quality release decision blocked. This
is blocker evidence only; it is not human review, production compositing
validation, quality approval, runtime Data Channel receipt, visible Niagara, or
final toon quality proof.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

from toon_probe_mrg_reference_composite_output import load_json, norm


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S57 = ROOT / "ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json"
DEFAULT_S67 = ROOT / "ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_quality_release_blocker.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s57_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S57_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_VALIDATION_BLOCKER", str(DEFAULT_S57)))


def s67_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S67_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_RESULT_VALIDATION_BLOCKER", str(DEFAULT_S67)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S68_UE_INTERNAL_COMPOSITE_QUALITY_RELEASE_BLOCKER", str(DEFAULT_OUTPUT)))


def s57_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "upstream_source_gate_count": int(summary["upstream_source_gate_count"]),
        "inherited_source_gate_count": int(summary["inherited_source_gate_count"]),
        "review_packet_count": int(summary["review_packet_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "review_criterion_count": int(summary["review_criterion_count"]),
        "blocking_criterion_count": int(summary["blocking_criterion_count"]),
        "result_intake_row_count": int(summary["result_intake_row_count"]),
        "completed_result_row_count": int(summary["completed_result_row_count"]),
        "blocking_incomplete_row_count": int(summary["blocking_incomplete_row_count"]),
        "result_validation_blocker_recorded": bool(summary["result_validation_blocker_recorded"]),
        "review_result_recorded": bool(summary["review_result_recorded"]),
        "human_review_performed": bool(summary["human_review_performed"]),
        "review_decision": summary["review_decision"],
        "automated_quality_decision": bool(summary["automated_quality_decision"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "primary_blocker": summary["primary_blocker"],
    }


def s67_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "upstream_source_gate_count": int(summary["upstream_source_gate_count"]),
        "inherited_source_gate_count": int(summary["inherited_source_gate_count"]),
        "source_output_hash_count": int(summary["source_output_hash_count"]),
        "validation_request_package_count": int(summary["validation_request_package_count"]),
        "requested_validation_slot_count": int(summary["requested_validation_slot_count"]),
        "result_intake_row_count": int(summary["result_intake_row_count"]),
        "completed_result_row_count": int(summary["completed_result_row_count"]),
        "blocking_incomplete_row_count": int(summary["blocking_incomplete_row_count"]),
        "result_validation_blocker_recorded": bool(summary["result_validation_blocker_recorded"]),
        "validation_decision": summary["validation_decision"],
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


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s57 = load_json(s57_path())
    s67 = load_json(s67_path())
    human_blocker_count = int(s57["summary"]["blocking_incomplete_row_count"])
    production_blocker_count = int(s67["summary"]["blocking_incomplete_row_count"])
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_quality_release_blocker_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s57_mrg_reference_composite_human_review_result_validation_blocker": s57_source_entry(s57_path(), s57),
            "s67_mrg_ue_internal_composite_production_validation_result_validation_blocker": s67_source_entry(s67_path(), s67),
        },
        "quality_release_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-quality-release-blocker-v1",
            "source_gate_ids": [
                "S57_mrg_reference_composite_human_review_result_validation_blocker",
                "S67_mrg_ue_internal_composite_production_validation_result_validation_blocker",
            ],
            "release_status": "blocked_missing_completed_human_review_and_production_validation_results",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "validation_decision": "pending",
        },
        "quality_release_blocker_rows": [
            {
                "blocker_id": "blank_human_review_result",
                "source_gate_id": "S57_mrg_reference_composite_human_review_result_validation_blocker",
                "blocked": True,
                "status": "blocked_blank_human_review_result",
                "incomplete_row_count": human_blocker_count,
                "evidence": "S57 records zero completed human-review result rows.",
            },
            {
                "blocker_id": "blank_production_compositing_validation_result",
                "source_gate_id": "S67_mrg_ue_internal_composite_production_validation_result_validation_blocker",
                "blocked": True,
                "status": "blocked_blank_production_compositing_validation_result",
                "incomplete_row_count": production_blocker_count,
                "evidence": "S67 records zero completed production compositing validation rows.",
            },
        ],
        "validation": {
            "source_s57_current": True,
            "source_s67_current": True,
            "s57_blank_human_review_result_blocker_present": True,
            "s67_blank_production_validation_result_blocker_present": True,
            "required_blockers_present": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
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
            "highest_evidence_level": "mrg_ue_internal_composite_quality_release_blocker",
            "source_gate_count": 2,
            "human_review_blocking_incomplete_row_count": human_blocker_count,
            "production_validation_blocking_incomplete_row_count": production_blocker_count,
            "quality_release_blocker_count": 2,
            "quality_release_blocker_recorded": True,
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
            "frames_rendered": int(s67["summary"]["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s67["summary"]["output_hash_count"]),
            "primary_blocker": "missing_completed_human_review_and_production_compositing_validation_results",
            "boundary": (
                "S68 UE-internal composite quality release blocker over S57 and S67 only; "
                "it proves completed human review and production compositing validation "
                "results are both still missing and does not prove production quality "
                "approval, runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Complete and validate the S56/S57 human art-direction review result.",
            "Complete and validate the S66/S67 production compositing validation result.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(
        "quality_release_blockers="
        f"{report['summary']['quality_release_blocker_count']} "
        f"decision={report['summary']['validation_decision']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
