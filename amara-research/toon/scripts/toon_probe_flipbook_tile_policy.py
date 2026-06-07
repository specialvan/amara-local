"""Build the S25 planned flipbook tile policy manifest from prior evidence.

S25 does not execute Unreal, generate atlas textures, or verify playback. It
uses the S20 project-owned source PNG/hash records plus S23/S24 render/proxy
evidence to define a governed flipbook tile policy for the next true playback
gate.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S20 = ROOT / "ue_texture_source_2d_fx.latest.json"
DEFAULT_S23 = ROOT / "ue_texture_card_mrq.latest.json"
DEFAULT_S24 = ROOT / "ue_texture_card_layer_split.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_flipbook_tile_policy.latest.json"

FRAME_COUNTS = {
    "fx_manga_focus_burst_v1": 8,
    "fx_sword_slash_arc_v1": 6,
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s20_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TEXTURE_SOURCE_REPORT", str(DEFAULT_S20)))


def s23_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TEXTURE_CARD_MRQ_REPORT", str(DEFAULT_S23)))


def s24_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TEXTURE_CARD_LAYER_SPLIT_REPORT", str(DEFAULT_S24)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_TILE_POLICY_OUTPUT", str(DEFAULT_OUTPUT)))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def s20_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    outputs = report["outputs"]["files"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "texture_count": int(summary["texture_count"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "source_sha256_values": [item["sha256"] for item in outputs],
    }


def render_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "frames_rendered": int(summary["frames_rendered"]),
        "output_hash_count": int(summary["output_hash_count"]),
    }


def s24_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "layer_count": int(summary["layer_count"]),
    }


def tile_policy_for(output: dict[str, Any]) -> dict[str, Any]:
    metadata = output["image_metadata"]
    primitive_id = output["primitive_id"]
    columns = 4
    rows = 4
    width = int(metadata["width"])
    height = int(metadata["height"])
    texture_id = output["texture_id"]
    return {
        "policy_id": f"fbp_{texture_id}_planned_v1",
        "primitive_id": primitive_id,
        "source_texture_id": texture_id,
        "source_sha256": output["sha256"],
        "source_dimensions": {
            "width": width,
            "height": height,
        },
        "tile_grid": {
            "columns": columns,
            "rows": rows,
        },
        "tile_size": {
            "width": width // columns,
            "height": height // rows,
        },
        "planned_frame_count": FRAME_COUNTS[primitive_id],
        "planned_fps": 12,
        "playback_policy": "planned_not_verified",
        "generated_atlas": False,
        "atlas_asset_path": (
            "/Game/Amara/Toon/Textures/FX/Flipbooks/"
            f"{texture_id}_Atlas_Planned"
        ),
        "material_parameter_target": "FlipbookTexture",
        "boundary": (
            "Flipbook tile policy only; no atlas generated, no UE import, "
            "no playback evidence, and no rendered frame."
        ),
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s20 = load_json(s20_path())
    s23 = load_json(s23_path())
    s24 = load_json(s24_path())
    source_outputs = list(s20["outputs"]["files"])
    policies = [tile_policy_for(output) for output in source_outputs]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "flipbook_tile_policy_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s20_texture_source_2d_fx": s20_source_entry(s20_path(), s20),
            "s23_texture_card_mrq": render_source_entry(s23_path(), s23),
            "s24_texture_card_layer_split": s24_source_entry(s24_path(), s24),
        },
        "policies": policies,
        "summary": {
            "highest_evidence_level": "flipbook_tile_policy_manifest",
            "policy_count": len(policies),
            "source_texture_count": len({policy["source_texture_id"] for policy in policies}),
            "source_hash_count": len({policy["source_sha256"] for policy in policies}),
            "planned_total_frame_count": sum(policy["planned_frame_count"] for policy in policies),
            "generated_atlas_count": 0,
            "playback_verified": False,
            "new_frames_rendered": 0,
            "boundary": (
                "Flipbook tile policy manifest only; does not prove generated atlas "
                "texture, Flipbook Baker output, UE material playback, MRQ output, "
                "runtime Data Channel receipt, visible Niagara, true render layers, "
                "AOV output, production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Generate project-owned flipbook atlas textures from the planned tile policy.",
            "Import atlas textures into UE and bind material playback parameters.",
            "Render MRQ evidence with flipbook playback and update the S24 proxy split.",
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
