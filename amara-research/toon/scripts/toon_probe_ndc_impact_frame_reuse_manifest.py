"""Build the S36 NDC impact-frame reuse manifest.

S36 does not execute Unreal, write Data Channel payloads at runtime, or render
new frames. It combines the S18 NDC listener/payload binding evidence with the
S35 MRQ executor callback manifest over S34 layer outputs, then records how the
20 expected impact payloads would map onto the existing beauty/debug frame
hashes for the next runtime receipt/render gate.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S18 = ROOT / "ue_ndc_toon_impact_bridge.latest.json"
DEFAULT_S35 = ROOT / "ue_flipbook_atlas_mrg_callback_manifest.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_ndc_impact_frame_reuse_manifest.latest.json"
DEFAULT_MANIFEST = ROOT.parent / "outputs" / "toon" / "ndc" / "s36" / "s36_ndc_impact_frame_reuse_manifest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s18_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_BRIDGE_REPORT", str(DEFAULT_S18)))


def s35_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_MRG_CALLBACK_MANIFEST_REPORT", str(DEFAULT_S35)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_FRAME_REUSE_MANIFEST_OUTPUT", str(DEFAULT_OUTPUT)))


def manifest_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S36_NDC_IMPACT_FRAME_REUSE_MANIFEST", str(DEFAULT_MANIFEST)))


def s18_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    target = report["target"]
    contract = report["payload_contract"]
    return {
        "exists": s18_path().is_file(),
        "path": norm(s18_path()),
        "evidence_level": summary["highest_evidence_level"],
        "primitive_id": contract["primitive_id"],
        "operation_id": target["operation_id"],
        "shot_id": target["shot_id"],
        "target_sequence": target["sequence"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "frame_range": contract["frame_range"],
        "channel_name": contract["channel_name"],
        "payloads": contract["payloads"],
        "listener_asset_exists": bool(summary["listener_asset_exists"]),
        "binding_manifest_written": bool(summary["binding_manifest_written"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "runtime_data_channel_receipt": False,
        "visible_niagara": False,
        "final_toon_quality_verified": False,
    }


def s35_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s35_path().is_file(),
        "path": norm(s35_path()),
        "evidence_level": summary["highest_evidence_level"],
        "callback_record_count": int(summary["callback_record_count"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "mrq_frames_rendered": int(summary["mrq_frames_rendered"]),
        "mrq_job_count": int(summary["mrq_job_count"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "unique_output_hash_count": int(summary["unique_output_hash_count"]),
        "output_total_bytes": int(summary["output_total_bytes"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "mrq_executor_callback_manifest": bool(summary["mrq_executor_callback_manifest"]),
        "movie_graph_callback_executed": bool(summary["movie_graph_callback_executed"]),
        "render_layer_aov_output": bool(summary["render_layer_aov_output"]),
        "mrg_aov_output": bool(summary["mrg_aov_output"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def output_records(s35: dict[str, Any]) -> list[dict[str, Any]]:
    return list(s35.get("output_records", []))


def output_lookup(records: list[dict[str, Any]]) -> dict[tuple[str, int], dict[str, Any]]:
    lookup: dict[tuple[str, int], dict[str, Any]] = {}
    for item in records:
        lookup[(item["layer_role"], int(item["frame_number"]))] = item
    return lookup


def assignment_frame(payload_frame: int, frame_range: dict[str, Any], frame_numbers: list[int]) -> int:
    if not frame_numbers:
        raise ValueError("no output frame numbers available")
    offset = int(payload_frame) - int(frame_range["start"])
    return frame_numbers[offset % len(frame_numbers)]


def payload_frame_assignments(
    s18_source: dict[str, Any],
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    lookup = output_lookup(records)
    frame_numbers = sorted({frame for role, frame in lookup if role == "beauty"})
    assignments: list[dict[str, Any]] = []
    for payload in s18_source["payloads"]:
        frame_number = assignment_frame(payload["frame"], s18_source["frame_range"], frame_numbers)
        beauty = lookup[("beauty", frame_number)]
        debug = lookup[("debug", frame_number)]
        assignments.append(
            {
                "payload_id": payload["payload_id"],
                "event_index": int(payload["event_index"]),
                "payload_frame": int(payload["frame"]),
                "source_operation_id": payload["source_operation_id"],
                "assigned_output_frame_number": frame_number,
                "assigned_output_hashes": {
                    "beauty": beauty["sha256"],
                    "debug": debug["sha256"],
                },
                "assigned_output_paths": {
                    "beauty": beauty["path"],
                    "debug": debug["path"],
                },
                "assignment_source": "s35_mrg_callback_manifest",
            }
        )
    return assignments


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s18 = load_json(s18_path())
    s35 = load_json(s35_path())
    s18_source = s18_source_entry(s18)
    s35_source = s35_source_entry(s35)
    records = output_records(s35)
    assignments = payload_frame_assignments(s18_source, records)
    total_bytes = sum(int(item["size_bytes"]) for item in records)
    unique_hash_count = len({item["sha256"] for item in records})
    manifest = manifest_path()
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "ndc_impact_frame_reuse_manifest_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "ndc_toon_impact_v1",
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18_source,
            "s35_mrg_callback_manifest": s35_source,
        },
        "impact_frame_manifest": {
            "contract_version": "toon-ndc-impact-frame-reuse-manifest-v1",
            "implementation_surface": "outside_unreal_manifest_over_existing_mrq_layers",
            "target_sequence": s18_source["target_sequence"],
            "channel_name": s18_source["channel_name"],
            "payload_count": int(s18_source["payload_count"]),
            "assigned_payload_count": len(assignments),
            "source_callback_manifest": "s35_mrg_callback_manifest",
            "runtime_payload_write": False,
            "runtime_data_channel_receipt": False,
            "impact_frame_rendered": False,
            "reused_layer_output": True,
            "manifest_path": norm(manifest),
        },
        "payload_frame_assignments": assignments,
        "output_records": records,
        "summary": {
            "highest_evidence_level": "ndc_impact_frame_reuse_manifest_over_mrq_layers",
            "source_gate_count": 2,
            "payload_count": int(s18_source["payload_count"]),
            "expected_event_count": int(s18_source["expected_event_count"]),
            "assigned_payload_count": len(assignments),
            "callback_record_count": int(s35_source["callback_record_count"]),
            "layer_count": 2,
            "frames_rendered": int(s35_source["frames_rendered"]),
            "mrq_frames_rendered": int(s35_source["mrq_frames_rendered"]),
            "mrq_job_count": int(s35_source["mrq_job_count"]),
            "output_hash_count": len(records),
            "unique_output_hash_count": unique_hash_count,
            "output_total_bytes": total_bytes,
            "new_frames_rendered": 0,
            "ndc_listener_asset_exists": True,
            "binding_manifest_written": True,
            "impact_frame_reuse_manifest": True,
            "runtime_payload_write": False,
            "runtime_data_channel_receipt": False,
            "mrq_executor_callback_manifest": True,
            "movie_graph_callback_executed": False,
            "render_layer_aov_output": True,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "impact_frame_rendered": False,
            "boundary": (
                "NDC impact-frame reuse manifest over S18 payloads and S35/S34 "
                "MRQ layer outputs only; it does not prove runtime Data Channel "
                "writes, runtime Data Channel receipt, visible Niagara, true "
                "Movie Render Graph callback execution, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Execute runtime Data Channel writes and listener receipt counters.",
            "Render a true Data Channel impact frame through MRQ/MRG.",
            "Repeat the manifest with project-owned visible Niagara after S11/S15 unblock.",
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
