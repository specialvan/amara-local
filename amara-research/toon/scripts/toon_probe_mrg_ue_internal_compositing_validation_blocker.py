"""Build the S59 UE-internal production compositing validation blocker.

S59 runs outside Unreal. It consumes S50 compositing semantics, S51 reference
composite PNG/hash evidence, and S57 blank human-review result blocker
evidence. It records why the current chain still cannot be promoted to
UE-internal production compositing validation or production quality approval.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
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
DEFAULT_S50 = ROOT / "ue_mrg_production_compositing_semantics.latest.json"
DEFAULT_S51 = ROOT / "ue_mrg_reference_composite_output.latest.json"
DEFAULT_S57 = ROOT / "ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_compositing_validation_blocker.latest.json"
DEFAULT_MIRROR_OUTPUT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s59" / "s59_ue_internal_compositing_validation_blocker.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s50_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S50_COMPOSITING_SEMANTICS_REPORT", str(DEFAULT_S50)))


def s51_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S51_REFERENCE_COMPOSITE_OUTPUT", str(DEFAULT_S51)))


def s57_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S57_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_VALIDATION_BLOCKER", str(DEFAULT_S57)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S59_UE_INTERNAL_COMPOSITING_VALIDATION_BLOCKER", str(DEFAULT_OUTPUT)))


def mirror_output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S59_UE_INTERNAL_COMPOSITING_VALIDATION_BLOCKER_MIRROR", str(DEFAULT_MIRROR_OUTPUT)))


def s50_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "layer_semantics_count": int(summary["layer_semantics_count"]),
        "production_aov_compositing_semantics": bool(summary["production_aov_compositing_semantics"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "composite_output_rendered": bool(summary["composite_output_rendered"]),
        "composite_image_written": bool(summary["composite_image_written"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def s51_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "composite_output_count": int(summary["composite_output_count"]),
        "composite_output_rendered": bool(summary["composite_output_rendered"]),
        "composite_image_written": bool(summary["composite_image_written"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "unique_output_hash_count": int(summary["unique_output_hash_count"]),
        "source_layer_count": int(summary["source_layer_count"]),
        "source_frames_consumed": int(summary["source_frames_consumed"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def s57_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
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
        "result_intake_row_count": int(summary["result_intake_row_count"]),
        "completed_result_row_count": int(summary["completed_result_row_count"]),
        "blocking_incomplete_row_count": int(summary["blocking_incomplete_row_count"]),
        "result_validation_blocker_recorded": bool(summary["result_validation_blocker_recorded"]),
        "review_result_recorded": bool(summary["review_result_recorded"]),
        "human_review_performed": bool(summary["human_review_performed"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def verify_s51_outputs(report: dict[str, Any]) -> None:
    for output in report.get("composite_outputs", []):
        path = resolve_path(str(output["path"]))
        actual_hash = sha256_for(path)
        if actual_hash != str(output["sha256"]):
            raise ValueError(
                f"S59 source composite hash mismatch for {output['path']}: "
                f"{actual_hash} != {output['sha256']}"
            )


def blocker_rows() -> list[dict[str, Any]]:
    return [
        {
            "blocker_id": "missing_ue_internal_composite_output",
            "source_gate_id": "S51_mrg_reference_composite_output",
            "status": "blocked_missing_ue_internal_output",
            "blocked": True,
            "evidence": "S51 composite outputs were generated outside Unreal only.",
        },
        {
            "blocker_id": "outside_unreal_reference_only",
            "source_gate_id": "S51_mrg_reference_composite_output",
            "status": "blocked_reference_composite_only",
            "blocked": True,
            "evidence": "S51 is a deterministic reference composite and is not UE-internal production compositing.",
        },
        {
            "blocker_id": "blank_human_review_result",
            "source_gate_id": "S57_mrg_reference_composite_human_review_result_validation_blocker",
            "status": "blocked_blank_human_review_result",
            "blocked": True,
            "evidence": "S57 records zero completed human-review result rows.",
        },
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s50 = load_json(s50_path())
    s51 = load_json(s51_path())
    s57 = load_json(s57_path())
    verify_s51_outputs(s51)
    rows = blocker_rows()
    s51_summary = s51["summary"]
    s57_summary = s57["summary"]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_compositing_validation_blocker_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s50_mrg_production_compositing_semantics": s50_source_entry(s50_path(), s50),
            "s51_mrg_reference_composite_output": s51_source_entry(s51_path(), s51),
            "s57_mrg_reference_composite_human_review_result_validation_blocker": s57_source_entry(s57_path(), s57),
        },
        "ue_internal_compositing_validation_contract": {
            "contract_version": "toon-mrg-ue-internal-compositing-validation-blocker-v1",
            "source_gate_ids": [
                "S50_mrg_production_compositing_semantics",
                "S51_mrg_reference_composite_output",
                "S57_mrg_reference_composite_human_review_result_validation_blocker",
            ],
            "required_validation_surface": "ue_internal_movie_render_graph_composite_output",
            "observed_composite_surface": "outside_unreal_reference_composite",
            "validation_status": "blocked_missing_ue_internal_composite_and_human_review_result",
            "requires_ue_internal_render": True,
            "requires_completed_human_review_result": True,
            "ue_internal_composite_output_available": False,
            "outside_unreal_reference_only": True,
            "production_compositing_quality_validated": False,
        },
        "blocker_rows": rows,
        "validation": {
            "source_s50_current": True,
            "source_s51_current": True,
            "source_s57_current": True,
            "s51_composite_hashes_verified": True,
            "s51_outside_unreal_reference_only": True,
            "s57_blank_human_review_result_blocker_present": True,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_compositing_validation_blocker",
            "source_gate_count": 3,
            "source_composite_count": int(s51_summary["composite_output_count"]),
            "review_blocker_count": int(s57_summary["blocking_incomplete_row_count"]),
            "blocker_count": len(rows),
            "ue_internal_composite_output_available": False,
            "outside_unreal_reference_composite_only": True,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "primary_blocker": "missing_ue_internal_composite_output",
            "boundary": (
                "UE-internal production compositing validation blocker over S50/S51/S57; "
                "S51 remains an outside-Unreal reference composite and S57 remains a blank "
                "human review result blocker, so this does not prove human review result, "
                "production compositing quality, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Render a UE-internal Movie Render Graph composite output that consumes the beauty/debug layers in Unreal.",
            "Validate UE-internal composite output hashes against the S50/S51 strategy.",
            "Record a completed human art-direction review result before production quality approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mirror = mirror_output_path()
    mirror.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, mirror)
    print(f"wrote {path}")
    print(f"wrote {mirror}")
    print(
        "blockers="
        f"{report['summary']['blocker_count']} "
        f"ue_internal={report['summary']['ue_internal_compositing_validation_passed']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
