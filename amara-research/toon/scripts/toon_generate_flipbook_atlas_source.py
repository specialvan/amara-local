"""Generate S26 project-owned flipbook atlas PNG/hash evidence.

This script runs outside Unreal. It writes source atlas PNG files from the S20
project-owned procedural recipes and the S25 tile policy, but it does not import
Texture2D assets, run Flipbook Baker, verify material playback, or render MRQ.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from toon_generate_texture_source_2d_fx import (
    RGBA,
    encode_png_rgba,
    focus_burst_pixel,
    image_metadata,
    slash_arc_pixel,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S20 = ROOT / "ue_texture_source_2d_fx.latest.json"
DEFAULT_S25 = ROOT / "ue_flipbook_tile_policy.latest.json"
DEFAULT_OUTPUT_ROOT = ROOT.parent / "outputs" / "toon" / "textures" / "s26"
DEFAULT_REPORT = ROOT / "ue_flipbook_atlas_source.latest.json"

PIXEL_FUNCTIONS = {
    "fx_manga_focus_burst_v1": focus_burst_pixel,
    "fx_sword_slash_arc_v1": slash_arc_pixel,
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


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


def s25_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "policy_count": int(summary["policy_count"]),
        "source_hash_count": int(summary["source_hash_count"]),
        "generated_atlas_count": int(summary["generated_atlas_count"]),
        "playback_verified": bool(summary["playback_verified"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
    }


def transform_tile_coordinate(
    primitive_id: str,
    x: int,
    y: int,
    width: int,
    height: int,
    frame_index: int,
    frame_count: int,
) -> tuple[int, int]:
    progress = frame_index / max(1, frame_count)
    cx = (width - 1) * 0.5
    cy = (height - 1) * 0.5
    dx = x - cx
    dy = y - cy
    if primitive_id == "fx_manga_focus_burst_v1":
        angle = progress * math.tau * 0.18
        scale = 0.92 + 0.12 * math.sin(progress * math.tau)
        sx = (dx * math.cos(angle) - dy * math.sin(angle)) / scale
        sy = (dx * math.sin(angle) + dy * math.cos(angle)) / scale
        return (
            max(0, min(width - 1, int(round(cx + sx)))),
            max(0, min(height - 1, int(round(cy + sy)))),
        )
    offset = int(round((progress - 0.5) * width * 0.34))
    lift = int(round(math.sin(progress * math.tau) * height * 0.05))
    return (
        max(0, min(width - 1, x - offset)),
        max(0, min(height - 1, y + lift)),
    )


def frame_pixel(
    primitive_id: str,
    x: int,
    y: int,
    width: int,
    height: int,
    frame_index: int,
    frame_count: int,
) -> RGBA:
    pixel_fn = PIXEL_FUNCTIONS[primitive_id]
    sample_x, sample_y = transform_tile_coordinate(
        primitive_id,
        x,
        y,
        width,
        height,
        frame_index,
        frame_count,
    )
    red, green, blue, alpha = pixel_fn(sample_x, sample_y, width, height)
    if alpha == 0:
        return (red, green, blue, alpha)
    pulse = 0.84 + 0.16 * math.sin((frame_index + 1) * math.tau / max(1, frame_count))
    return (red, green, blue, max(0, min(255, int(round(alpha * pulse)))))


def atlas_pixels(policy: dict[str, Any]) -> tuple[int, int, list[RGBA]]:
    grid = policy["tile_grid"]
    tile_size = policy["tile_size"]
    columns = int(grid["columns"])
    rows = int(grid["rows"])
    tile_width = int(tile_size["width"])
    tile_height = int(tile_size["height"])
    width = columns * tile_width
    height = rows * tile_height
    primitive_id = policy["primitive_id"]
    frame_count = int(policy["planned_frame_count"])
    pixels: list[RGBA] = [(0, 0, 0, 0)] * (width * height)
    for frame_index in range(frame_count):
        tile_column = frame_index % columns
        tile_row = frame_index // columns
        x_offset = tile_column * tile_width
        y_offset = tile_row * tile_height
        for y in range(tile_height):
            for x in range(tile_width):
                atlas_x = x_offset + x
                atlas_y = y_offset + y
                pixels[atlas_y * width + atlas_x] = frame_pixel(
                    primitive_id,
                    x,
                    y,
                    tile_width,
                    tile_height,
                    frame_index,
                    frame_count,
                )
    return width, height, pixels


def write_atlas(output_root: Path, policy: dict[str, Any]) -> dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    source_texture_id = policy["source_texture_id"]
    atlas_id = f"fba_{source_texture_id}_source_v1"
    path = output_root / f"{atlas_id}.png"
    width, height, pixels = atlas_pixels(policy)
    path.write_bytes(encode_png_rgba(width, height, pixels))
    return {
        "atlas_id": atlas_id,
        "texture_id": atlas_id,
        "primitive_id": policy["primitive_id"],
        "source_texture_id": source_texture_id,
        "path": norm(path),
        "written": True,
        "size_bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "image_metadata": image_metadata(width, height, pixels),
    }


def atlas_entry(
    policy: dict[str, Any],
    source_output: dict[str, Any],
    output_file: dict[str, Any],
) -> dict[str, Any]:
    return {
        "atlas_id": output_file["atlas_id"],
        "primitive_id": policy["primitive_id"],
        "source_texture_id": policy["source_texture_id"],
        "policy_id": policy["policy_id"],
        "source_sha256": source_output["sha256"],
        "policy_source_sha256": policy["source_sha256"],
        "tile_grid": policy["tile_grid"],
        "tile_size": policy["tile_size"],
        "planned_frame_count": policy["planned_frame_count"],
        "planned_fps": policy["planned_fps"],
        "generated_from_policy": True,
        "source_policy": "project_owned_s20_source_derived",
        "ue_imported": False,
        "playback_verified": False,
        "baker_output": False,
        "mrq_output": False,
        "output_file": output_file,
        "boundary": (
            "Atlas PNG/hash evidence only; no UE import, no material playback, "
            "no Baker output, no MRQ output, and no final quality."
        ),
    }


def build_report(
    plan_path: Path,
    s20_path: Path,
    s25_path: Path,
    output_root: Path,
) -> dict[str, Any]:
    plan = load_json(plan_path)
    s20 = load_json(s20_path)
    s25 = load_json(s25_path)
    source_by_texture = {
        item["texture_id"]: item for item in s20["outputs"]["files"]
    }
    atlases = []
    output_files = []
    for policy in s25["policies"]:
        source_output = source_by_texture[policy["source_texture_id"]]
        output_file = write_atlas(output_root, policy)
        output_files.append(output_file)
        atlases.append(atlas_entry(policy, source_output, output_file))

    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "flipbook_atlas_source_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s20_texture_source_2d_fx": s20_source_entry(s20_path, s20),
            "s25_flipbook_tile_policy": s25_source_entry(s25_path, s25),
        },
        "generator": {
            "script": "toon/scripts/toon_generate_flipbook_atlas_source.py",
            "runtime": "python_stdlib",
            "external_dependencies": [],
            "source_policy": "project_owned_s20_source_derived",
            "asset_policy": (
                "The script writes clean-room procedural flipbook atlas PNGs "
                "from the current S20 source recipes and S25 tile policy only; "
                "no UE assets, Flipbook Baker output, material playback, or MRQ "
                "frames are produced."
            ),
        },
        "atlases": atlases,
        "outputs": {
            "output_root": norm(output_root),
            "files": output_files,
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_source_png_hashes",
            "atlas_count": len(atlases),
            "source_policy_count": len(atlases),
            "output_hash_count": len(output_files),
            "generated_atlas_count": len(atlases),
            "playback_verified": False,
            "ue_imported": False,
            "baker_output": False,
            "mrq_frames_rendered": 0,
            "new_frames_rendered": 0,
            "boundary": (
                "Generated flipbook atlas source PNG/hash evidence only; does not "
                "prove UE import, material playback, Flipbook Baker output, MRQ "
                "output, runtime Data Channel receipt, visible Niagara, true render "
                "layers, AOV output, production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Import generated atlas textures into UE.",
            "Bind atlas playback parameters to material instances.",
            "Render MRQ evidence for atlas playback.",
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--s20-report", type=Path, default=DEFAULT_S20)
    parser.add_argument("--s25-report", type=Path, default=DEFAULT_S25)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_report(args.plan, args.s20_report, args.s25_report, args.output_root)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {args.report}")
    for output in report["outputs"]["files"]:
        print(f"Wrote {output['path']} {output['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
