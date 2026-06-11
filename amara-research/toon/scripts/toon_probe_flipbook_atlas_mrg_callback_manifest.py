"""Build the S35 MRQ callback manifest over S34 flipbook atlas layer outputs.

S35 does not execute Unreal or render new frames. It combines the S12
Movie Graph callback surface discovery with the S34 UE/MRQ beauty/debug layer
outputs and records the S34 Python executor callback results as a manifest that
can later be replaced by a true Movie Render Graph script callback.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S12 = ROOT / "ue_mrg_manifest_probe.latest.json"
DEFAULT_S34 = ROOT / "ue_flipbook_atlas_layer_aov_mrq.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_flipbook_atlas_mrg_callback_manifest.latest.json"
DEFAULT_MANIFEST = ROOT.parent / "outputs" / "toon" / "mrq" / "s35" / "s35_mrg_callback_manifest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s12_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_MRG_MANIFEST_REPORT", str(DEFAULT_S12)))


def s34_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_LAYER_AOV_MRQ_REPORT", str(DEFAULT_S34)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_MRG_CALLBACK_MANIFEST_OUTPUT", str(DEFAULT_OUTPUT)))


def manifest_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S35_MRG_CALLBACK_MANIFEST", str(DEFAULT_MANIFEST)))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def s12_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s12_path().is_file(),
        "path": norm(s12_path()),
        "evidence_level": summary["highest_evidence_level"],
        "mrg_callback_surface_detected": bool(summary["mrg_callback_surface_detected"]),
        "movie_pipeline_queue_detected": bool(summary["movie_pipeline_queue_detected"]),
        "render_job_created": bool(summary["render_job_created"]),
        "frames_rendered": int(summary["frames_rendered"]),
    }


def s34_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s34_path().is_file(),
        "path": norm(s34_path()),
        "evidence_level": summary["highest_evidence_level"],
        "layer_count": int(summary["layer_count"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "mrq_frames_rendered": int(summary["mrq_frames_rendered"]),
        "mrq_job_count": int(summary["mrq_job_count"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "unique_output_hash_count": int(summary["unique_output_hash_count"]),
        "output_total_bytes": int(summary["output_total_bytes"]),
        "true_mrq_layer_output": bool(summary["true_mrq_layer_output"]),
        "render_layer_aov_output": bool(summary["render_layer_aov_output"]),
        "mrg_aov_output": bool(summary["mrg_aov_output"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "render_budget": report["render_budget"],
    }


def visible_regions(output: dict[str, Any]) -> list[str]:
    return list(output.get("pixel_analysis", {}).get("visible_color_regions", []))


def callback_records(s34: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for layer in s34.get("layers", []):
        files = layer.get("output_files", [])
        records.append(
            {
                "event_type": "layer_job_finished",
                "callback_source": "MoviePipelinePythonHostExecutor.on_movie_pipeline_finished",
                "layer_role": layer["layer_role"],
                "aov_role": layer["layer_role"],
                "sequence": layer["sequence"],
                "frame_count": len(files),
                "output_hashes": [item["sha256"] for item in files],
                "output_paths": [item["path"] for item in files],
                "source_report_key": "s34_flipbook_atlas_layer_aov_mrq",
            }
        )
    return sorted(records, key=lambda item: 0 if item["layer_role"] == "beauty" else 1)


def output_records(s34: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for layer in s34.get("layers", []):
        for item in layer.get("output_files", []):
            records.append(
                {
                    "source_report_key": "s34_flipbook_atlas_layer_aov_mrq",
                    "layer_role": item["layer_role"],
                    "aov_role": item["layer_role"],
                    "path": item["path"],
                    "sha256": item["sha256"],
                    "size_bytes": int(item["size_bytes"]),
                    "frame_number": int(item["frame_number"]),
                    "visible_color_regions": visible_regions(item),
                }
            )
    return records


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s12 = load_json(s12_path())
    s34 = load_json(s34_path())
    records = output_records(s34)
    callbacks = callback_records(s34)
    total_bytes = sum(item["size_bytes"] for item in records)
    unique_hash_count = len({item["sha256"] for item in records})
    manifest = manifest_path()
    source_reports = {
        "s12_mrg_manifest_probe": s12_source_entry(s12),
        "s34_flipbook_atlas_layer_aov_mrq": s34_source_entry(s34),
    }
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "flipbook_atlas_mrg_callback_manifest_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": source_reports,
        "callback_manifest": {
            "contract_version": "toon-mrg-aov-callback-manifest-v1",
            "requested_surface": "MovieGraphScriptBase",
            "implementation_surface": "MoviePipelinePythonHostExecutor_fallback",
            "mrg_callback_surface_detected": True,
            "movie_graph_callback_executed": False,
            "mrq_executor_callback_manifest": True,
            "layer_count": 2,
            "frame_count": len(records),
            "aov_roles": ["beauty", "debug"],
            "manifest_path": norm(manifest),
        },
        "callback_records": callbacks,
        "output_records": records,
        "summary": {
            "highest_evidence_level": "mrq_executor_callback_manifest_over_mrq_layers",
            "source_gate_count": len(source_reports),
            "callback_record_count": len(callbacks),
            "layer_count": 2,
            "frames_rendered": int(source_reports["s34_flipbook_atlas_layer_aov_mrq"]["frames_rendered"]),
            "mrq_frames_rendered": int(source_reports["s34_flipbook_atlas_layer_aov_mrq"]["mrq_frames_rendered"]),
            "mrq_job_count": int(source_reports["s34_flipbook_atlas_layer_aov_mrq"]["mrq_job_count"]),
            "output_hash_count": len(records),
            "unique_output_hash_count": unique_hash_count,
            "output_total_bytes": total_bytes,
            "new_frames_rendered": 0,
            "mrg_callback_surface_detected": True,
            "mrq_executor_callback_manifest": True,
            "movie_graph_callback_executed": False,
            "render_layer_aov_output": True,
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "MRQ executor callback manifest over S34 UE/MRQ layer outputs only; "
                "it does not prove Movie Render Graph callback execution, MRG AOV "
                "output, runtime Data Channel receipt, visible Niagara, production "
                "compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Execute a true Movie Render Graph script callback or graph preset for the same layer records.",
            "Repeat the callback manifest with runtime Data Channel impact-frame evidence.",
            "Repeat the callback manifest with project-owned visible Niagara after S11/S15 unblock.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = manifest_path()
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    print(f"wrote {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
