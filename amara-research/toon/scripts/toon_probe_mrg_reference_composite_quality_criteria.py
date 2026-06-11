"""Build the S53 Movie Graph reference composite quality criteria evidence.

S53 runs outside Unreal. It consumes S52's review packet and writes the
criteria contract a human art-direction review must use later. This is a
criteria manifest only; it is not quality approval, UE-internal production
compositing validation, runtime Data Channel receipt, visible Niagara, or final
toon quality proof.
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
DEFAULT_S52 = ROOT / "ue_mrg_reference_composite_review_packet.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_reference_composite_quality_criteria.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s52_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S52_REFERENCE_COMPOSITE_REVIEW_PACKET", str(DEFAULT_S52)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S53_REFERENCE_COMPOSITE_QUALITY_CRITERIA", str(DEFAULT_OUTPUT)))


def s52_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "source_composite_count": int(summary["source_composite_count"]),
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


def review_criteria() -> list[dict[str, Any]]:
    return [
        {
            "criterion_id": "layer_alignment",
            "label": "Layer alignment",
            "blocking": True,
            "pass_condition": "Beauty, debug, and composite panels are spatially aligned per frame.",
        },
        {
            "criterion_id": "toon_style_adherence",
            "label": "Toon style adherence",
            "blocking": True,
            "pass_condition": "Composite supports the toon xuanhuan styleboard intent without photoreal drift.",
        },
        {
            "criterion_id": "readability",
            "label": "Action readability",
            "blocking": True,
            "pass_condition": "Focus burst and sword slash remain readable in the review packet.",
        },
        {
            "criterion_id": "artifact_control",
            "label": "Artifact control",
            "blocking": True,
            "pass_condition": "No unexpected matte edges, flicker, crop, or panel mismatch is visible.",
        },
        {
            "criterion_id": "shot_continuity",
            "label": "Shot continuity",
            "blocking": True,
            "pass_condition": "Frame-to-frame changes are intentional and do not break continuity.",
        },
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s52 = load_json(s52_path())
    criteria = review_criteria()
    blocking_count = sum(1 for criterion in criteria if criterion["blocking"])
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_reference_composite_quality_criteria_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s52_mrg_reference_composite_review_packet": s52_source_entry(s52_path(), s52),
        },
        "quality_criteria_contract": {
            "contract_version": "toon-mrg-reference-composite-quality-criteria-v1",
            "source_gate_id": "S52_mrg_reference_composite_review_packet",
            "review_status": "criteria_ready_awaiting_human_review",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "review_criteria": criteria,
        "validation": {
            "source_s52_current": True,
            "review_packet_bound": True,
            "criteria_declared": True,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_quality_criteria_manifest",
            "source_gate_count": 1,
            "review_packet_count": int(s52["summary"]["review_packet_count"]),
            "frames_review_ready": int(s52["summary"]["frames_review_ready"]),
            "review_criterion_count": len(criteria),
            "blocking_criterion_count": blocking_count,
            "criteria_declared": True,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review",
            "boundary": (
                "Quality criteria manifest over S52 review packet only; it does "
                "not prove production compositing quality, runtime Data Channel "
                "receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Perform human art-direction review against these criteria.",
            "Repeat with runtime Data Channel receipt.",
            "Repeat with visible project-owned Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(f"criteria={report['summary']['review_criterion_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
