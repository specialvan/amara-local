"""Generate S20 project-owned procedural PNG texture-source evidence.

This script is intentionally plain Python. It creates source PNGs and a report
that can later be consumed by a UE import/material pass, but it does not import
assets into Unreal or claim rendered frames.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import struct
import zlib
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S19 = ROOT / "ue_two_card_fx_library.latest.json"
DEFAULT_OUTPUT_ROOT = ROOT.parent / "outputs" / "toon" / "textures" / "s20"
DEFAULT_REPORT = ROOT / "ue_texture_source_2d_fx.latest.json"

WIDTH = 512
HEIGHT = 512


RGBA = tuple[int, int, int, int]
PixelFn = Callable[[int, int, int, int], RGBA]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def png_chunk(kind: bytes, data: bytes) -> bytes:
    checksum = zlib.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)


def encode_png_rgba(width: int, height: int, pixels: list[RGBA]) -> bytes:
    if len(pixels) != width * height:
        raise ValueError("pixel buffer size does not match dimensions")
    rows = []
    for y in range(height):
        start = y * width
        row = b"".join(bytes(pixel) for pixel in pixels[start : start + width])
        rows.append(b"\x00" + row)
    return b"".join(
        [
            b"\x89PNG\r\n\x1a\n",
            png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)),
            png_chunk(b"IDAT", zlib.compress(b"".join(rows), level=9)),
            png_chunk(b"IEND", b""),
        ]
    )


def clamp(value: float, low: int = 0, high: int = 255) -> int:
    return max(low, min(high, int(round(value))))


def blend(over: RGBA, under: RGBA) -> RGBA:
    alpha = over[3] / 255.0
    inverse = 1.0 - alpha
    return (
        clamp(over[0] * alpha + under[0] * inverse),
        clamp(over[1] * alpha + under[1] * inverse),
        clamp(over[2] * alpha + under[2] * inverse),
        clamp(255 * (alpha + (under[3] / 255.0) * inverse)),
    )


def focus_burst_pixel(x: int, y: int, width: int, height: int) -> RGBA:
    cx = width * 0.46
    cy = height * 0.49
    dx = x - cx
    dy = y - cy
    radius = math.hypot(dx, dy) / (width * 0.5)
    angle = math.atan2(dy, dx)
    spoke = abs(math.sin(angle * 38.0 + radius * 8.0))
    taper = max(0.0, min(1.0, (radius - 0.08) / 0.92))
    streak = max(0.0, 1.0 - spoke * 5.5) * taper
    ring = max(0.0, 1.0 - abs(radius - 0.43) * 18.0) * 0.45
    alpha = max(streak, ring)
    if alpha <= 0.03:
        return (0, 0, 0, 0)
    cyan = (10, 218, 255, clamp(255 * min(1.0, alpha * 1.35)))
    white = (245, 255, 255, clamp(180 * max(0.0, 1.0 - radius)))
    return blend(white, cyan)


def slash_arc_pixel(x: int, y: int, width: int, height: int) -> RGBA:
    nx = (x / (width - 1)) * 2.0 - 1.0
    ny = (y / (height - 1)) * 2.0 - 1.0
    angle = math.atan2(ny * 1.2, nx)
    radius = math.hypot(nx * 0.95, ny * 1.35)
    arc_center = 0.62 + 0.13 * math.sin(angle * 2.0)
    arc_distance = abs(radius - arc_center)
    angle_window = max(0.0, 1.0 - abs(angle + 0.18) / 1.55)
    core = max(0.0, 1.0 - arc_distance * 18.0) * angle_window
    feather = max(0.0, 1.0 - arc_distance * 8.0) * angle_window * 0.55
    sparks = max(0.0, 1.0 - abs(math.sin((x * 0.073) + (y * 0.041))) * 18.0)
    spark_mask = sparks * max(0.0, 1.0 - abs(radius - 0.83) * 12.0) * angle_window
    alpha = max(core, feather, spark_mask * 0.75)
    if alpha <= 0.025:
        return (0, 0, 0, 0)
    magenta = (255, 26, 154, clamp(255 * min(1.0, alpha * 1.25)))
    hot_core = (255, 245, 145, clamp(220 * core))
    return blend(hot_core, magenta)


def render_pixels(width: int, height: int, pixel_fn: PixelFn) -> list[RGBA]:
    return [pixel_fn(x, y, width, height) for y in range(height) for x in range(width)]


def image_metadata(width: int, height: int, pixels: list[RGBA]) -> dict:
    non_transparent = sum(1 for pixel in pixels if pixel[3] > 0)
    return {
        "format": "png",
        "width": width,
        "height": height,
        "pixel_count": width * height,
        "non_transparent_pixels": non_transparent,
        "transparent_pixels": width * height - non_transparent,
        "unique_color_count": len(set(pixels)),
    }


def write_texture(
    output_root: Path,
    texture_id: str,
    primitive_id: str,
    pixel_fn: PixelFn,
) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / f"{texture_id}.png"
    pixels = render_pixels(WIDTH, HEIGHT, pixel_fn)
    png_bytes = encode_png_rgba(WIDTH, HEIGHT, pixels)
    path.write_bytes(png_bytes)
    return {
        "texture_id": texture_id,
        "primitive_id": primitive_id,
        "path": str(path).replace("\\", "/"),
        "written": True,
        "size_bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "image_metadata": image_metadata(WIDTH, HEIGHT, pixels),
    }


def source_report(path: Path) -> dict:
    data = load_json(path) if path.is_file() else None
    return {
        "path": str(path).replace("\\", "/"),
        "exists": data is not None,
        "evidence_level": data.get("summary", {}).get("highest_evidence_level") if data else None,
    }


def operation_by_primitive(plan: dict, primitive_id: str) -> dict:
    for operation in plan["operations"]:
        if operation.get("primitive_id") == primitive_id:
            return operation
    raise KeyError(f"missing operation for primitive_id={primitive_id}")


def texture_entry(
    plan: dict,
    texture_id: str,
    primitive_id: str,
    role: str,
    output_file: dict,
    texture_asset_path: str,
    material_asset_path: str,
    design_inputs: dict,
) -> dict:
    operation = operation_by_primitive(plan, primitive_id)
    return {
        "texture_id": texture_id,
        "primitive_id": primitive_id,
        "operation_id": operation["operation_id"],
        "role": role,
        "source_policy": "project_owned_procedural_source",
        "dimensions": {"width": WIDTH, "height": HEIGHT},
        "design_inputs": design_inputs,
        "intended_ue_asset": {
            "texture_asset_path": texture_asset_path,
            "material_asset_path": material_asset_path,
            "imported_to_ue": False,
        },
        "output_file": output_file,
    }


def build_report(plan_path: Path, s19_path: Path, output_root: Path) -> dict:
    plan = load_json(plan_path)
    focus_output = write_texture(
        output_root,
        "tx_focus_burst_source_v1",
        "fx_manga_focus_burst_v1",
        focus_burst_pixel,
    )
    slash_output = write_texture(
        output_root,
        "tx_sword_slash_arc_source_v1",
        "fx_sword_slash_arc_v1",
        slash_arc_pixel,
    )
    textures = [
        texture_entry(
            plan,
            "tx_focus_burst_source_v1",
            "fx_manga_focus_burst_v1",
            "manga_focus_burst_source",
            focus_output,
            "/Game/Amara/Toon/Textures/FX/TX_FocusBurst_Source",
            "/Game/Amara/Toon/Materials/FX2D/M_MangaFocusBurst2D_Texture",
            {
                "palette": "white_blue",
                "radial_spokes": 38,
                "source_art_class": "camera_space_focus_lines",
            },
        ),
        texture_entry(
            plan,
            "tx_sword_slash_arc_source_v1",
            "fx_sword_slash_arc_v1",
            "sword_slash_arc_source",
            slash_output,
            "/Game/Amara/Toon/Textures/FX/TX_SwordSlashArc_Source",
            "/Game/Amara/Toon/Materials/FX2D/M_SwordSlashArc2D_Texture",
            {
                "palette": "cyan_gold",
                "arc_angle_degrees": 130,
                "source_art_class": "socket_bound_slash_arc",
            },
        ),
    ]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "engine_version": "not_applicable_outside_unreal",
        "mode": "texture_source_2d_fx_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_policy": "project_owned_procedural",
        "source_reports": {
            "s19_two_card_fx_library": source_report(s19_path),
        },
        "generator": {
            "script": "toon/scripts/toon_generate_texture_source_2d_fx.py",
            "runtime": "python_stdlib",
            "external_dependencies": [],
            "source_policy": "project_owned_procedural",
            "asset_policy": "The script writes clean-room procedural PNG source images only; no UE assets, third-party textures, or rendered frames are produced.",
        },
        "textures": textures,
        "outputs": {
            "output_root": str(output_root).replace("\\", "/"),
            "files": [focus_output, slash_output],
        },
        "summary": {
            "highest_evidence_level": "project_owned_texture_source_png_hashes",
            "texture_count": len(textures),
            "output_hash_count": 2,
            "source_policy": "project_owned_procedural",
            "frames_rendered": 0,
            "conclusion": "S20 generated two project-owned procedural PNG texture sources for the S19 focus-burst and sword-slash debug card primitives.",
            "boundary": "This is source PNG/hash evidence only. It does not prove UE Texture2D import, flipbook playback, beauty/debug split, final compositing, visible Niagara, MRQ output, runtime Data Channel receipt, or final toon quality.",
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Import the PNG sources into UE as Texture2D assets.",
            "Bind imported textures to material instances and rerun the S19 MRQ card gate.",
            "Add beauty/debug render-layer separation before claiming production quality.",
            "Define an optional flipbook atlas and tile policy after static Texture2D import is proven.",
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--s19-report", type=Path, default=DEFAULT_S19)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_report(args.plan, args.s19_report, args.output_root)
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
