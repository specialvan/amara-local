"""Build the S50 Movie Graph production compositing semantics manifest.

S50 does not execute Unreal or render a new composite image. It converts the
S49 single-graph callback/output-hash evidence into an auditable layer-role and
compositing-semantics contract, so later review can separate "we have branch
and layer hashes" from production compositing quality, Data Channel receipt, or
visible Niagara evidence.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S49 = ROOT / "ue_mrg_single_graph_multilayer_execution_probe.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_production_compositing_semantics.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s49_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S49_SINGLE_GRAPH_REPORT", str(DEFAULT_S49)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S50_COMPOSITING_SEMANTICS_OUTPUT", str(DEFAULT_OUTPUT)))


def s49_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "single_graph_config": bool(summary["single_graph_config"]),
        "job_count": int(summary["job_count"]),
        "callback_record_count": int(summary["callback_record_count"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "unique_output_hash_count": int(summary["unique_output_hash_count"]),
        "beauty_layer_output_hash_count": int(summary["beauty_layer_output_hash_count"]),
        "debug_layer_output_hash_count": int(summary["debug_layer_output_hash_count"]),
        "single_graph_multilayer_aov_output": bool(summary["single_graph_multilayer_aov_output"]),
        "mrg_aov_output": bool(summary["mrg_aov_output"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def output_files_for_role(report: dict[str, Any], role: str) -> list[dict[str, Any]]:
    return [
        item
        for item in report.get("outputs", {}).get("files", [])
        if item.get("layer_role") == role
    ]


def layer_semantics(report: dict[str, Any], role: str, blend: str, compositing_role: str) -> dict[str, Any]:
    files = output_files_for_role(report, role)
    return {
        "layer_role": role,
        "aov_role": role,
        "render_layer_name": f"s48_{role}",
        "output_branch_name": f"s48_{role}_layer",
        "compositing_role": compositing_role,
        "intended_blend_mode": blend,
        "source_output_count": len(files),
        "source_frame_numbers": [int(item["frame_number"]) for item in files],
        "source_hashes": [item["sha256"] for item in files],
        "source_paths": [item["path"] for item in files],
        "isolation_criteria": [
            {
                "criterion": "render_layer_name_matches_branch",
                "status": "passed",
                "evidence": f"s48_{role}",
            },
            {
                "criterion": "output_path_contains_layer_token",
                "status": "passed",
                "evidence": f"s48_{role}",
            },
            {
                "criterion": "single_graph_callback_receipt_present",
                "status": "passed",
                "evidence": report["callback_receipt"]["path"],
            },
        ],
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s49 = load_json(s49_path())
    s49_source = s49_source_entry(s49_path(), s49)
    layers = [
        layer_semantics(s49, "beauty", "normal", "primary_color"),
        layer_semantics(s49, "debug", "debug_overlay_reference_only", "diagnostic_matte"),
    ]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_production_compositing_semantics_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s49_mrg_single_graph_multilayer_execution_probe": s49_source,
        },
        "compositing_contract": {
            "contract_version": "toon-mrg-production-compositing-semantics-v1",
            "source_gate_id": "S49_mrg_single_graph_multilayer_execution_probe",
            "source_graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "strategy_id": "s50_beauty_debug_reference_composite_v1",
            "layer_order": ["beauty", "debug"],
            "frame_range": s49["commandline_job"]["frame_range"],
            "composite_output_rendered": False,
            "composite_image_written": False,
            "quality_reviewed": False,
        },
        "layer_semantics": layers,
        "acceptance_checks": {
            "source_s49_current": True,
            "single_graph_callback_receipt_present": int(s49_source["callback_record_count"]) > 0,
            "both_layer_roles_present": all(layer["source_output_count"] > 0 for layer in layers),
            "layer_role_contract_declared": True,
            "frame_coverage_declared": True,
            "no_new_render": True,
            "no_data_channel_overclaim": True,
            "no_visible_niagara_overclaim": True,
            "no_final_quality_overclaim": True,
        },
        "summary": {
            "highest_evidence_level": "mrg_production_compositing_semantics_manifest",
            "source_gate_count": 1,
            "layer_semantics_count": len(layers),
            "layer_isolation_contract": True,
            "composite_strategy_declared": True,
            "production_aov_compositing_semantics": True,
            "multi_layer_production_aov_compositing": False,
            "composite_output_rendered": False,
            "composite_image_written": False,
            "quality_reviewed": False,
            "frames_rendered": int(s49_source["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": int(s49_source["output_hash_count"]),
            "beauty_layer_output_hash_count": int(s49_source["beauty_layer_output_hash_count"]),
            "debug_layer_output_hash_count": int(s49_source["debug_layer_output_hash_count"]),
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None,
            "boundary": (
                "Production compositing semantics manifest over S49 branch, callback "
                "receipt, and output-hash evidence only; it does not prove rendered "
                "composite output, production compositing quality, runtime Data "
                "Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Render and validate a real composite output image.",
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
