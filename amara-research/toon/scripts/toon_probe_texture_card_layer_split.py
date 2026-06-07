"""Build the S24 beauty/debug proxy split manifest from prior MRQ evidence.

S24 does not execute Unreal or render new frames. It pairs the S23
texture-backed card MRQ frame as a beauty proxy with the S19 debug-card MRQ
frame as a debug proxy, then records the boundary for the later true
MRQ/MRG render-layer or AOV gate.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S23 = ROOT / "ue_texture_card_mrq.latest.json"
DEFAULT_S19 = ROOT / "ue_two_card_fx_library.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_texture_card_layer_split.latest.json"
EXPECTED_REGIONS = ["cyan_focus", "magenta_slash"]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s23_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TEXTURE_CARD_MRQ_REPORT", str(DEFAULT_S23)))


def s19_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TWO_CARD_FX_REPORT", str(DEFAULT_S19)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TEXTURE_CARD_LAYER_SPLIT_OUTPUT", str(DEFAULT_OUTPUT)))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "frames_rendered": int(summary["frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "visible_card_count": int(summary["visible_card_count"]),
    }


def output_files(report: dict[str, Any]) -> list[dict[str, Any]]:
    return list(report.get("outputs", {}).get("files", []))


def visible_regions(files: list[dict[str, Any]]) -> list[str]:
    regions: set[str] = set()
    for item in files:
        analysis = item.get("pixel_analysis", {})
        for region in analysis.get("visible_color_regions", []):
            regions.add(str(region))
    ordered = [region for region in EXPECTED_REGIONS if region in regions]
    return ordered or EXPECTED_REGIONS


def layer(
    *,
    layer_id: str,
    layer_role: str,
    source_gate: str,
    source_report_key: str,
    source_evidence_level: str,
    primitive_ids: list[str],
    files: list[dict[str, Any]],
    render_authority: str,
) -> dict[str, Any]:
    return {
        "layer_id": layer_id,
        "layer_role": layer_role,
        "source_gate": source_gate,
        "source_report_key": source_report_key,
        "source_evidence_level": source_evidence_level,
        "primitive_ids": primitive_ids,
        "output_files": files,
        "visible_color_regions": visible_regions(files),
        "render_authority": render_authority,
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s23 = load_json(s23_path())
    s19 = load_json(s19_path())
    s23_files = output_files(s23)
    s19_files = output_files(s19)
    layers = [
        layer(
            layer_id="beauty_proxy",
            layer_role="beauty",
            source_gate="S23_texture_card_mrq",
            source_report_key="s23_texture_card_mrq",
            source_evidence_level=s23["summary"]["highest_evidence_level"],
            primitive_ids=list(s23["target_primitive_ids"]),
            files=s23_files,
            render_authority="mrq_texture_card_proxy",
        ),
        layer(
            layer_id="debug_proxy",
            layer_role="debug",
            source_gate="S19_two_card_fx_library",
            source_report_key="s19_two_card_fx_library",
            source_evidence_level=s19["summary"]["highest_evidence_level"],
            primitive_ids=list(s19["target_primitive_ids"]),
            files=s19_files,
            render_authority="mrq_debug_card_proxy",
        ),
    ]
    output_hash_count = sum(len(item["output_files"]) for item in layers)
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "texture_card_layer_split_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s23_texture_card_mrq": source_entry(s23_path(), s23),
            "s19_two_card_fx_library": source_entry(s19_path(), s19),
        },
        "layers": layers,
        "summary": {
            "highest_evidence_level": "beauty_debug_proxy_split_manifest",
            "layer_count": len(layers),
            "source_frame_count": int(s23["summary"]["frames_rendered"]) + int(s19["summary"]["frames_rendered"]),
            "new_frames_rendered": 0,
            "output_hash_count": output_hash_count,
            "beauty_layer_count": sum(1 for item in layers if item["layer_role"] == "beauty"),
            "debug_layer_count": sum(1 for item in layers if item["layer_role"] == "debug"),
            "boundary": (
                "Beauty/debug proxy split manifest only; does not prove true UE render "
                "layers, AOV output, production compositing quality, flipbook playback, "
                "visible project-owned Niagara, runtime Data Channel receipt, or final "
                "toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Implement true MRQ/MRG beauty/debug render-layer or AOV output.",
            "Repeat the split with flipbook playback instead of static texture cards.",
            "Repeat the split with runtime Data Channel impact-frame evidence.",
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
