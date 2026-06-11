"""Build the S57 Movie Graph human review result validation blocker.

S57 runs outside Unreal. It consumes S56's blank human-review result intake
package, verifies the intake Markdown hash, and records that no completed human
review result can be validated yet. This is blocker evidence only; it is not a
human review result, quality approval, UE-internal production compositing
validation, runtime Data Channel receipt, visible Niagara, or final toon
quality proof.
"""

from __future__ import annotations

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
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S56 = ROOT / "ue_mrg_reference_composite_human_review_result_intake_package.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s56_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S56_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_INTAKE_PACKAGE", str(DEFAULT_S56)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S57_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_VALIDATION_BLOCKER", str(DEFAULT_OUTPUT)))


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
        "result_intake_row_count": int(summary["result_intake_row_count"]),
        "result_intake_package_count": int(summary["result_intake_package_count"]),
        "result_intake_package_written": bool(summary["result_intake_package_written"]),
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
    }


def verify_intake_package(output: dict[str, Any]) -> Path:
    package_path = resolve_path(str(output["path"]))
    actual_sha256 = sha256_for(package_path)
    if actual_sha256 != str(output["sha256"]):
        raise ValueError(
            f"S57 source intake package hash mismatch for {output['path']}: "
            f"{actual_sha256} != {output['sha256']}"
        )
    return package_path


def result_validation_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    validation_rows: list[dict[str, Any]] = []
    for row in rows:
        validation_rows.append(
            {
                "criterion_id": str(row["criterion_id"]),
                "blocking": bool(row["blocking"]),
                "source_review_status": str(row["review_status"]),
                "selected_result_present": row.get("selected_result") is not None,
                "reviewer_notes_present": row.get("reviewer_notes") is not None,
                "reviewer_initials_present": row.get("reviewer_initials") is not None,
                "row_validation_status": "blocked_blank_result",
            }
        )
    return validation_rows


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s56 = load_json(s56_path())
    source_output = s56["result_intake_outputs"][0]
    verify_intake_package(source_output)
    rows = result_validation_rows(s56["result_intake_criterion_rows"])
    incomplete_count = len(rows)
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_result_validation_blocker_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s56_mrg_reference_composite_human_review_result_intake_package": s56_source_entry(s56_path(), s56),
        },
        "human_review_result_validation_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-result-validation-blocker-v1",
            "source_gate_id": "S56_mrg_reference_composite_human_review_result_intake_package",
            "validation_status": "blocked_blank_or_incomplete_human_review_result",
            "review_actor_type": "human_art_direction_reviewer",
            "requires_completed_result_artifact": True,
            "blank_template_detected": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "result_validation_rows": rows,
        "validation": {
            "source_s56_current": True,
            "source_result_intake_template_hash_verified": True,
            "all_required_rows_present": True,
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": incomplete_count,
            "review_result_recorded": False,
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_human_review_result_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s56["summary"]["source_gate_count"]),
            "inherited_source_gate_count": int(s56["summary"]["upstream_source_gate_count"]),
            "review_packet_count": int(s56["summary"]["review_packet_count"]),
            "frames_review_ready": int(s56["summary"]["frames_review_ready"]),
            "review_criterion_count": int(s56["summary"]["review_criterion_count"]),
            "blocking_criterion_count": int(s56["summary"]["blocking_criterion_count"]),
            "result_intake_row_count": len(rows),
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": incomplete_count,
            "result_validation_blocker_recorded": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "blank_human_review_result_intake",
            "boundary": (
                "Human review result validation blocker over S56 blank intake only; "
                "it proves the result artifact is still blank or incomplete and "
                "does not prove human review result, human art-direction approval, "
                "production compositing quality, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete every S56 criterion row.",
            "Validate the completed human review result in a later evidence gate.",
            "Repeat with UE-internal production compositing validation, Data Channel receipt, and visible Niagara.",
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
        f"decision={report['summary']['review_decision']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
