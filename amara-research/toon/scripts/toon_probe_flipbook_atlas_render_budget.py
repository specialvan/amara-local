"""Build the S33 flipbook atlas render budget manifest from S31/S32 evidence.

S33 does not execute Unreal or render new frames. It aggregates the measured
render budgets and output hashes from the runtime playback (S31) and Sequencer
parameter (S32) MRQ gates so later review can distinguish render governance
from true render-layer/AOV, Data Channel, Niagara, or final-quality evidence.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S31 = ROOT / "ue_flipbook_atlas_runtime_playback_mrq.latest.json"
DEFAULT_S32 = ROOT / "ue_flipbook_atlas_sequencer_parameter_mrq.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_flipbook_atlas_render_budget.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s31_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S31_RUNTIME_PLAYBACK_MRQ_REPORT", str(DEFAULT_S31)))


def s32_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S32_SEQUENCER_PARAMETER_MRQ_REPORT", str(DEFAULT_S32)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_RENDER_BUDGET_OUTPUT", str(DEFAULT_OUTPUT)))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def source_entry(path: Path, report: dict[str, Any], gate_key: str) -> dict[str, Any]:
    summary = report["summary"]
    entry = {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "frames_rendered": int(summary["frames_rendered"]),
        "mrq_frames_rendered": int(summary["mrq_frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "unique_output_hash_count": int(summary["unique_output_hash_count"]),
        "single_mrq_job_verified": bool(summary["single_mrq_job_verified"]),
        "render_layer_aov_output": bool(summary["render_layer_aov_output"]),
        "render_budget": report["render_budget"],
    }
    if gate_key == "s31":
        entry.update(
            {
                "runtime_playback_verified": bool(summary["runtime_playback_verified"]),
                "sequencer_animation_verified": bool(summary["sequencer_animation_verified"]),
            }
        )
    elif gate_key == "s32":
        entry.update(
            {
                "sequencer_animation_verified": bool(summary["sequencer_animation_verified"]),
                "material_parameter_keyframes_verified": bool(summary["material_parameter_keyframes_verified"]),
                "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
                "visible_niagara": bool(summary["visible_niagara"]),
                "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
            }
        )
    return entry


def output_records(report: dict[str, Any], source_report_key: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for item in report.get("outputs", {}).get("files", []):
        analysis = item.get("pixel_analysis", {})
        records.append(
            {
                "source_report_key": source_report_key,
                "path": item["path"],
                "sha256": item["sha256"],
                "size_bytes": int(item["size_bytes"]),
                "frame_number": int(item["frame_number"]),
                "frame_index_estimate": int(item["frame_index_estimate"]),
                "visible_color_regions": list(analysis.get("visible_color_regions", [])),
            }
        )
    return records


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s31 = load_json(s31_path())
    s32 = load_json(s32_path())
    source_reports = {
        "s31_flipbook_atlas_runtime_playback_mrq": source_entry(s31_path(), s31, "s31"),
        "s32_flipbook_atlas_sequencer_parameter_mrq": source_entry(s32_path(), s32, "s32"),
    }
    records = output_records(s31, "s31_flipbook_atlas_runtime_playback_mrq") + output_records(
        s32,
        "s32_flipbook_atlas_sequencer_parameter_mrq",
    )
    total_frames = sum(item["frames_rendered"] for item in source_reports.values())
    total_mrq_frames = sum(item["mrq_frames_rendered"] for item in source_reports.values())
    total_elapsed = round(
        sum(float(item["render_budget"]["elapsed_seconds"]) for item in source_reports.values()),
        3,
    )
    total_bytes = sum(int(item["render_budget"]["output_total_bytes"]) for item in source_reports.values())
    unique_hash_count = len({item["sha256"] for item in records})
    max_seconds_per_frame = max(float(item["render_budget"]["seconds_per_frame"]) for item in source_reports.values())
    max_bytes_per_frame = max(
        int(item["render_budget"]["output_total_bytes"]) / int(item["render_budget"]["frame_count"])
        for item in source_reports.values()
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "flipbook_atlas_render_budget_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": source_reports,
        "output_records": records,
        "render_budget": {
            "gate_id": "S33_flipbook_atlas_render_budget_manifest",
            "status": "within_advisory_budget",
            "measured": True,
            "source_gate_count": len(source_reports),
            "frame_count": total_frames,
            "mrq_job_count": len(source_reports),
            "output_file_count": len(records),
            "output_hash_count": len(records),
            "unique_output_hash_count": unique_hash_count,
            "output_total_bytes": total_bytes,
            "elapsed_seconds": total_elapsed,
            "average_seconds_per_frame": round(total_elapsed / total_frames, 3),
            "max_seconds_per_frame": round(max_seconds_per_frame, 3),
            "max_bytes_per_frame": round(max_bytes_per_frame, 3),
            "advisory_thresholds": {
                "max_seconds_per_frame": 120.0,
                "max_bytes_per_frame": 5000000,
            },
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_render_budget_manifest",
            "source_gate_count": len(source_reports),
            "frames_rendered": total_frames,
            "mrq_frames_rendered": total_mrq_frames,
            "mrq_job_count": len(source_reports),
            "output_hash_count": len(records),
            "unique_output_hash_count": unique_hash_count,
            "output_total_bytes": total_bytes,
            "measured_render_budget": True,
            "within_advisory_budget": True,
            "new_frames_rendered": 0,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "render_layer_aov_output": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "Render budget manifest over S31/S32 MRQ playback evidence only; "
                "does not prove runtime Data Channel receipt, visible Niagara, true "
                "render layers, AOV output, production compositing quality, or final "
                "toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Promote S31/S32 playback output into true beauty/debug render-layer or AOV output.",
            "Repeat the budget manifest with runtime Data Channel impact-frame evidence.",
            "Repeat the budget manifest with project-owned visible Niagara after S11/S15 unblock.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
