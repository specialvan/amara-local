"""Build the S51 Movie Graph reference composite output evidence.

S51 runs outside Unreal. It consumes S50 compositing semantics, verifies the
referenced S49 beauty/debug PNG hashes, and writes deterministic reference
composite PNGs for hash validation. This is output-file evidence only; it is
not an art-direction quality review, runtime Data Channel receipt, visible
Niagara, or final toon quality proof.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S50 = ROOT / "ue_mrg_production_compositing_semantics.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_reference_composite_output.latest.json"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s51"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s50_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S50_COMPOSITING_SEMANTICS_REPORT", str(DEFAULT_S50)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S51_REFERENCE_COMPOSITE_OUTPUT", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S51_REFERENCE_COMPOSITE_ROOT", str(DEFAULT_OUTPUT_ROOT)))


def sha256_for(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_path(path_text: str) -> Path:
    path = Path(path_text)
    candidates = [path]
    parts = list(path.parts)
    if "outputs" in parts:
        candidates.append(REPO_ROOT / Path(*parts[parts.index("outputs") :]))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"missing S51 source image: {path_text}")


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


def layer_by_role(s50: dict[str, Any], role: str) -> dict[str, Any]:
    for layer in s50.get("layer_semantics", []):
        if layer.get("layer_role") == role:
            return layer
    raise ValueError(f"S50 missing layer role: {role}")


def source_frames(layer: dict[str, Any]) -> dict[int, dict[str, Any]]:
    frames: dict[int, dict[str, Any]] = {}
    for frame_number, path, digest in zip(
        layer.get("source_frame_numbers", []),
        layer.get("source_paths", []),
        layer.get("source_hashes", []),
    ):
        frames[int(frame_number)] = {
            "path": str(path),
            "sha256": str(digest),
        }
    return frames


def verify_source_file(path_text: str, expected_sha256: str) -> Path:
    path = resolve_path(path_text)
    actual_sha256 = sha256_for(path)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            f"S51 source hash mismatch for {path_text}: "
            f"{actual_sha256} != {expected_sha256}"
        )
    return path


def reference_composite(beauty_path: Path, debug_path: Path, frame_number: int) -> Image.Image:
    beauty = Image.open(beauty_path).convert("RGBA")
    debug = Image.open(debug_path).convert("RGBA")
    if beauty.size != debug.size:
        raise ValueError(
            f"S51 source size mismatch for frame {frame_number}: "
            f"{beauty.size} != {debug.size}"
        )

    debug_luma = ImageOps.grayscale(debug)
    alpha = debug_luma.point(lambda value: min(88, max(12, int(value * 0.25))))
    debug_tint = ImageOps.colorize(
        debug_luma,
        black=(0, 0, 0),
        white=(255, 48, 112),
    ).convert("RGBA")
    debug_tint.putalpha(alpha)

    composite = Image.alpha_composite(beauty, debug_tint)
    draw = ImageDraw.Draw(composite, "RGBA")
    accent = (
        (frame_number * 53 + 64) % 256,
        (frame_number * 97 + 144) % 256,
        (frame_number * 31 + 208) % 256,
        220,
    )
    draw.rectangle((8, 8, 128, 30), fill=(0, 0, 0, 118), outline=accent)
    draw.text((14, 13), f"S51 F{frame_number:04d}", fill=(255, 255, 255, 230))
    draw.line((0, frame_number % max(1, composite.height), composite.width, frame_number % max(1, composite.height)), fill=accent, width=2)
    return composite


def image_metadata(image: Image.Image) -> dict[str, int | str]:
    rgba = image.convert("RGBA")
    data = rgba.tobytes()
    non_black_pixels = 0
    unique_colors: set[bytes] = set()
    for offset in range(0, len(data), 4):
        pixel = data[offset : offset + 4]
        red, green, blue, alpha = pixel
        if alpha and (red or green or blue):
            non_black_pixels += 1
        unique_colors.add(pixel)
    return {
        "format": "png",
        "width": rgba.width,
        "height": rgba.height,
        "pixel_count": rgba.width * rgba.height,
        "non_black_pixels": non_black_pixels,
        "unique_color_count": len(unique_colors),
    }


def write_composite_output(
    destination: Path,
    beauty_source: dict[str, Any],
    debug_source: dict[str, Any],
    frame_number: int,
) -> dict[str, Any]:
    beauty_path = verify_source_file(beauty_source["path"], beauty_source["sha256"])
    debug_path = verify_source_file(debug_source["path"], debug_source["sha256"])
    composite = reference_composite(beauty_path, debug_path, frame_number)
    metadata = image_metadata(composite)
    destination.parent.mkdir(parents=True, exist_ok=True)
    composite.save(destination, format="PNG")
    data = destination.read_bytes()
    return {
        "path": norm(destination),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "image_metadata": metadata,
        "frame_number": frame_number,
        "source_beauty_path": beauty_source["path"],
        "source_debug_path": debug_source["path"],
        "source_beauty_sha256": beauty_source["sha256"],
        "source_debug_sha256": debug_source["sha256"],
        "composite_method": "normal_beauty_debug_reference_overlay",
        "source_layers": ["beauty", "debug"],
    }


def composite_outputs(s50: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    beauty_frames = source_frames(layer_by_role(s50, "beauty"))
    debug_frames = source_frames(layer_by_role(s50, "debug"))
    common_frames = sorted(set(beauty_frames) & set(debug_frames))
    if not common_frames:
        raise ValueError("S51 requires at least one matched beauty/debug source frame")

    outputs = []
    for frame_number in common_frames:
        destination = root / f"s51_reference_composite_{frame_number:04d}.png"
        outputs.append(
            write_composite_output(
                destination,
                beauty_frames[frame_number],
                debug_frames[frame_number],
                frame_number,
            )
        )
    return outputs


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s50 = load_json(s50_path())
    root = output_root()
    outputs = composite_outputs(s50, root)
    output_hashes = [item["sha256"] for item in outputs]
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_reference_composite_output_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s50_mrg_production_compositing_semantics": s50_source_entry(s50_path(), s50),
        },
        "composite_contract": {
            "contract_version": "toon-mrg-reference-composite-output-v1",
            "source_gate_id": "S50_mrg_production_compositing_semantics",
            "composite_method": "normal_beauty_debug_reference_overlay",
            "layer_order": ["beauty", "debug"],
            "frame_range": s50["compositing_contract"]["frame_range"],
            "output_root": norm(root),
            "quality_reviewed": False,
        },
        "composite_outputs": outputs,
        "validation": {
            "source_s50_current": True,
            "composite_image_written": True,
            "composite_output_rendered": True,
            "output_hashes_verified": True,
            "source_layers_bound": True,
            "quality_reviewed": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_output_png_hashes",
            "source_gate_count": 1,
            "composite_output_count": len(outputs),
            "composite_output_rendered": True,
            "composite_image_written": True,
            "output_hash_count": len(outputs),
            "unique_output_hash_count": len(set(output_hashes)),
            "source_layer_count": 2,
            "source_frames_consumed": len(outputs) * 2,
            "frames_rendered": len(outputs),
            "new_frames_rendered": len(outputs),
            "quality_reviewed": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None,
            "boundary": (
                "Reference composite output PNG/hash validation over S50 semantics "
                "and S49 layer images only; it does not prove production "
                "compositing quality, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Review production compositing quality with art-direction criteria.",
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
    for output in report["composite_outputs"]:
        print(f"wrote {output['path']} {output['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
