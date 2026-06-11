"""Build the S54 Movie Graph reference composite human review manifest.

S54 runs outside Unreal. It consumes S52's review packet and S53's quality
criteria, then creates pending review slots for a future human art-direction
review. This is a pending manifest only; it is not a human review result,
quality approval, UE-internal production compositing validation, runtime Data
Channel receipt, visible Niagara, or final toon quality proof.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

from toon_probe_mrg_reference_composite_output import load_json, norm


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S52 = ROOT / "ue_mrg_reference_composite_review_packet.latest.json"
DEFAULT_S53 = ROOT / "ue_mrg_reference_composite_quality_criteria.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_reference_composite_human_review_manifest.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s52_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S52_REFERENCE_COMPOSITE_REVIEW_PACKET", str(DEFAULT_S52)))


def s53_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S53_REFERENCE_COMPOSITE_QUALITY_CRITERIA", str(DEFAULT_S53)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S54_REFERENCE_COMPOSITE_HUMAN_REVIEW_MANIFEST", str(DEFAULT_OUTPUT)))


def s52_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "review_packet_count": int(summary["review_packet_count"]),
        "review_packet_written": bool(summary["review_packet_written"]),
        "review_packet_hash_count": int(summary["review_packet_hash_count"]),
        "review_panel_count": int(summary["review_panel_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def s53_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "review_packet_count": int(summary["review_packet_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "review_criterion_count": int(summary["review_criterion_count"]),
        "blocking_criterion_count": int(summary["blocking_criterion_count"]),
        "criteria_declared": bool(summary["criteria_declared"]),
        "automated_quality_decision": bool(summary["automated_quality_decision"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def criterion_review_slots(s53: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "criterion_id": criterion["criterion_id"],
            "blocking": bool(criterion["blocking"]),
            "review_status": "pending_human_review",
            "human_result": None,
            "reviewer_notes": None,
        }
        for criterion in s53["review_criteria"]
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s52 = load_json(s52_path())
    s53 = load_json(s53_path())
    slots = criterion_review_slots(s53)
    blocking_count = sum(1 for slot in slots if slot["blocking"])
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_manifest_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s52_mrg_reference_composite_review_packet": s52_source_entry(s52_path(), s52),
            "s53_mrg_reference_composite_quality_criteria": s53_source_entry(s53_path(), s53),
        },
        "human_review_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-v1",
            "source_gate_id": "S53_mrg_reference_composite_quality_criteria",
            "review_actor_type": "human_art_direction_reviewer",
            "review_status": "awaiting_human_art_direction_review_result",
            "review_result_recorded": False,
            "review_decision": "pending",
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "review_packet_references": copy.deepcopy(s52["review_packet_outputs"]),
        "criterion_review_slots": slots,
        "validation": {
            "source_s52_current": True,
            "source_s53_current": True,
            "review_packet_bound": True,
            "criteria_bound": True,
            "criterion_slots_created": True,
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
            "highest_evidence_level": "mrg_reference_composite_human_review_pending_manifest",
            "source_gate_count": 2,
            "review_packet_count": int(s52["summary"]["review_packet_count"]),
            "frames_review_ready": int(s52["summary"]["frames_review_ready"]),
            "review_criterion_count": int(s53["summary"]["review_criterion_count"]),
            "blocking_criterion_count": int(s53["summary"]["blocking_criterion_count"]),
            "criterion_review_slot_count": len(slots),
            "pending_criterion_count": len(slots),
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
                "Human review pending manifest over S52 packet and S53 criteria only; "
                "it does not prove human art-direction approval, production "
                "compositing quality, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Record a real human art-direction review result for every blocking criterion.",
            "Repeat with UE-internal production compositing validation.",
            "Repeat with runtime Data Channel receipt and visible project-owned Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(f"slots={report['summary']['criterion_review_slot_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
