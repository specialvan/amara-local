"""Build the S56 Movie Graph human review result intake package.

S56 runs outside Unreal. It consumes S55's human review request package and
writes a blank Markdown intake form a future human art-direction reviewer can
complete. This is an intake template only; it is not a human review result,
quality approval, UE-internal production compositing validation, runtime Data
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
DEFAULT_S55 = ROOT / "ue_mrg_reference_composite_human_review_request_package.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_reference_composite_human_review_result_intake_package.latest.json"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s56"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s55_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S55_REFERENCE_COMPOSITE_HUMAN_REVIEW_REQUEST_PACKAGE", str(DEFAULT_S55)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S56_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_INTAKE_PACKAGE", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S56_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_INTAKE_ROOT", str(DEFAULT_OUTPUT_ROOT)))


def s55_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "review_packet_count": int(summary["review_packet_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "review_criterion_count": int(summary["review_criterion_count"]),
        "blocking_criterion_count": int(summary["blocking_criterion_count"]),
        "requested_criterion_slot_count": int(summary["requested_criterion_slot_count"]),
        "review_request_package_count": int(summary["review_request_package_count"]),
        "review_request_package_written": bool(summary["review_request_package_written"]),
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


def verify_request_package(package: dict[str, Any]) -> Path:
    package_path = resolve_path(str(package["path"]))
    expected_sha256 = str(package["sha256"])
    actual_sha256 = sha256_for(package_path)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            f"S56 source request package hash mismatch for {package['path']}: "
            f"{actual_sha256} != {expected_sha256}"
        )
    return package_path


def result_intake_rows(slots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "criterion_id": str(slot["criterion_id"]),
            "blocking": bool(slot["blocking"]),
            "review_status": "pending_human_review",
            "allowed_results": ["pass", "revise", "fail"],
            "selected_result": None,
            "reviewer_notes": None,
            "reviewer_initials": None,
        }
        for slot in slots
    ]


def intake_text(
    plan: dict[str, Any],
    request_package: dict[str, Any],
    rows: list[dict[str, Any]],
) -> str:
    lines = [
        "# S56 Human Review Result Intake",
        "",
        f"Plan trace: {plan['trace_id']}",
        f"Styleboard: {plan['styleboard_id']}",
        "",
        "Source gate",
        "- S55: human review request package hash verified.",
        "",
        "Source request package",
        f"- Path: {request_package['path']}",
        f"- SHA-256: {request_package['sha256']}",
        "",
        "Reviewer",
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
        "Criterion result rows",
    ]
    for row in rows:
        lines.extend(
            [
                f"- {row['criterion_id']}: pending",
                f"  - Blocking: {str(bool(row['blocking'])).lower()}",
                "  - Selected result:",
                "  - Reviewer notes:",
                "  - Reviewer initials:",
            ]
        )
    lines.extend(
        [
            "",
            "No human review result is recorded in this intake package.",
            "No production quality approval is recorded in this intake package.",
            "No runtime Data Channel receipt, visible Niagara, or final toon quality is claimed.",
            "A later gate must validate a completed and signed intake artifact before any review result is recorded.",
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
        "package_role": "human_review_result_intake_markdown",
        "source_request_package_path": request_package["path"],
        "source_request_package_sha256": request_package["sha256"],
        "criterion_ids": [str(row["criterion_id"]) for row in rows],
        "intake_status": "ready_to_record_human_review_result",
        "completed_result_artifact": False,
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s55 = load_json(s55_path())
    request_package = s55["request_package_outputs"][0]
    verify_request_package(request_package)
    slots = copy.deepcopy(s55["requested_criterion_slots"])
    rows = result_intake_rows(slots)
    intake_package = write_result_intake(
        output_root() / "s56_reference_composite_human_review_result_intake.md",
        plan,
        request_package,
        rows,
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_result_intake_package_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s55_mrg_reference_composite_human_review_request_package": s55_source_entry(s55_path(), s55),
        },
        "human_review_result_intake_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-result-intake-v1",
            "source_gate_id": "S55_mrg_reference_composite_human_review_request_package",
            "intake_status": "ready_to_record_human_review_result",
            "review_actor_type": "human_art_direction_reviewer",
            "result_artifact_status": "blank_template_only",
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "result_intake_outputs": [intake_package],
        "result_intake_criterion_rows": rows,
        "validation": {
            "source_s55_current": True,
            "source_request_package_hash_verified": True,
            "result_intake_template_written": True,
            "result_intake_template_hash_verified": True,
            "criterion_rows_exported": True,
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
            "highest_evidence_level": "mrg_reference_composite_human_review_result_intake_package",
            "source_gate_count": 1,
            "upstream_source_gate_count": int(s55["summary"]["source_gate_count"]),
            "review_packet_count": int(s55["summary"]["review_packet_count"]),
            "frames_review_ready": int(s55["summary"]["frames_review_ready"]),
            "review_criterion_count": int(s55["summary"]["review_criterion_count"]),
            "blocking_criterion_count": int(s55["summary"]["blocking_criterion_count"]),
            "requested_criterion_slot_count": int(s55["summary"]["requested_criterion_slot_count"]),
            "review_request_package_count": int(s55["summary"]["review_request_package_count"]),
            "review_request_package_written": bool(s55["summary"]["review_request_package_written"]),
            "result_intake_row_count": len(rows),
            "result_intake_package_count": 1,
            "result_intake_package_written": True,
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
            "primary_blocker": "awaiting_human_art_direction_review_result",
            "boundary": (
                "Human review result intake package over S55 request package "
                "only; it is a blank template and does not prove human review "
                "result, human art-direction approval, production compositing "
                "quality, runtime Data Channel receipt, visible Niagara, or "
                "final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete and sign the S56 intake template.",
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
    for output in report["result_intake_outputs"]:
        print(f"wrote {output['path']} {output['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
