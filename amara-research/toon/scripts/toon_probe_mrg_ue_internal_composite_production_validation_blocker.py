"""Build the S64 post-S63 production validation blocker.

S64 runs outside Unreal. It consumes S63 UE-internal composite output hashes
and S57 blank human-review result blocker evidence. It records that UE-internal
output now exists, but production compositing validation and production quality
approval remain blocked by missing completed human review and validation
results.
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
DEFAULT_S63 = ROOT / "ue_mrg_ue_internal_composite_execution.latest.json"
DEFAULT_S57 = ROOT / "ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_production_validation_blocker.latest.json"
DEFAULT_MIRROR_OUTPUT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s64" / "s64_ue_internal_composite_production_validation_blocker.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s63_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S63_UE_INTERNAL_COMPOSITE_EXECUTION", str(DEFAULT_S63)))


def s57_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S57_REFERENCE_COMPOSITE_HUMAN_REVIEW_RESULT_VALIDATION_BLOCKER", str(DEFAULT_S57)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S64_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_BLOCKER", str(DEFAULT_OUTPUT)))


def mirror_output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S64_UE_INTERNAL_COMPOSITE_PRODUCTION_VALIDATION_BLOCKER_MIRROR", str(DEFAULT_MIRROR_OUTPUT)))


def s63_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "target_composite_graph_asset_exists": bool(summary["target_composite_graph_asset_exists"]),
        "render_requested": bool(summary["render_requested"]),
        "executor_finished": bool(summary["executor_finished"]),
        "executor_success": bool(summary["executor_success"]),
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "ue_internal_compositing_validation_passed": bool(summary["ue_internal_compositing_validation_passed"]),
        "production_compositing_quality_validated": bool(summary["production_compositing_quality_validated"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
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
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def verified_s63_outputs(report: dict[str, Any]) -> list[dict[str, Any]]:
    verified = []
    for item in report.get("outputs", {}).get("files", []):
        path = resolve_path(str(item["path"]))
        actual_hash = sha256_for(path)
        if actual_hash != str(item["sha256"]):
            raise ValueError(
                f"S64 source S63 output hash mismatch for {item['path']}: "
                f"{actual_hash} != {item['sha256']}"
            )
        if int(item["size_bytes"]) != path.stat().st_size:
            raise ValueError(f"S64 source S63 output size mismatch for {item['path']}")
        verified.append(
            {
                "path": norm(path),
                "size_bytes": int(item["size_bytes"]),
                "sha256": str(item["sha256"]),
                "frame_number": int(item.get("frame_number", len(verified))),
                "render_authority": str(item.get("render_authority", "movie_graph_pipeline_s60_ue_internal_composite")),
            }
        )
    return verified


def blocker_rows() -> list[dict[str, Any]]:
    return [
        {
            "blocker_id": "blank_human_review_result",
            "source_gate_id": "S57_mrg_reference_composite_human_review_result_validation_blocker",
            "status": "blocked_blank_human_review_result",
            "blocked": True,
            "evidence": "S57 records zero completed human-review result rows.",
        },
        {
            "blocker_id": "production_compositing_validation_not_performed",
            "source_gate_id": "S63_mrg_ue_internal_composite_execution",
            "status": "blocked_production_compositing_validation_not_performed",
            "blocked": True,
            "evidence": "S63 output hashes are available but no production compositing validation result is recorded.",
        },
    ]


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s63 = load_json(s63_path())
    s57 = load_json(s57_path())
    output_files = verified_s63_outputs(s63)
    rows = blocker_rows()
    s57_summary = s57["summary"]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_blocker_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s63_mrg_ue_internal_composite_execution": s63_source_entry(s63_path(), s63),
            "s57_mrg_reference_composite_human_review_result_validation_blocker": s57_source_entry(s57_path(), s57),
        },
        "ue_internal_composite_production_validation_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-blocker-v1",
            "source_gate_ids": [
                "S63_mrg_ue_internal_composite_execution",
                "S57_mrg_reference_composite_human_review_result_validation_blocker",
            ],
            "observed_composite_surface": "ue_internal_movie_graph_composite_output_hashes",
            "validation_status": "blocked_pending_human_review_and_production_compositing_validation",
            "requires_completed_human_review_result": True,
            "requires_production_compositing_validation": True,
            "ue_internal_composite_output_available": True,
            "production_compositing_quality_validated": False,
        },
        "source_output_files": output_files,
        "blocker_rows": rows,
        "validation": {
            "source_s63_current": True,
            "source_s57_current": True,
            "s63_output_hashes_verified": True,
            "s57_blank_human_review_result_blocker_present": True,
            "ue_internal_composite_output_available": True,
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
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_blocker",
            "source_gate_count": 2,
            "source_output_hash_count": len(output_files),
            "review_blocker_count": int(s57_summary["blocking_incomplete_row_count"]),
            "blocker_count": len(rows),
            "ue_internal_composite_output_available": True,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": len(output_files),
            "new_frames_rendered": 0,
            "output_hash_count": len(output_files),
            "primary_blocker": "blank_human_review_result",
            "boundary": (
                "Post-S63 UE-internal composite production validation blocker over S63 output hashes "
                "and S57 blank human review result evidence; it proves UE-internal composite output "
                "is available but does not prove completed human review result, production compositing "
                "validation, production quality approval, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete every S56/S57 criterion row against the S63 output hashes.",
            "Run production compositing validation over the S63 UE-internal composite output hashes.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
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
        "s64_blockers="
        f"{report['summary']['blocker_count']} "
        f"outputs={report['summary']['source_output_hash_count']} "
        f"quality={report['summary']['production_compositing_quality_validated']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
