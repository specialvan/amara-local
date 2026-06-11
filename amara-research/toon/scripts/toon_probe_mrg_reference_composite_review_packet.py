"""Build the S52 Movie Graph reference composite review packet evidence.

S52 runs outside Unreal. It consumes S51 reference composite outputs and writes
a review contact sheet that binds beauty, debug, and composite panels per frame.
This is review-packet evidence only; it is not art-direction approval,
production compositing quality, runtime Data Channel receipt, visible Niagara,
or final toon quality proof.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from toon_probe_mrg_reference_composite_output import (
    image_metadata,
    load_json,
    norm,
    resolve_path,
    sha256_for,
)


ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S51 = ROOT / "ue_mrg_reference_composite_output.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_reference_composite_review_packet.latest.json"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s52"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s51_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S51_REFERENCE_COMPOSITE_OUTPUT", str(DEFAULT_S51)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S52_REFERENCE_COMPOSITE_REVIEW_PACKET", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S52_REFERENCE_COMPOSITE_REVIEW_ROOT", str(DEFAULT_OUTPUT_ROOT)))


def verify_image(path_text: str, expected_sha256: str) -> Path:
    path = resolve_path(path_text)
    actual_sha256 = sha256_for(path)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            f"S52 source hash mismatch for {path_text}: "
            f"{actual_sha256} != {expected_sha256}"
        )
    return path


def s51_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "composite_output_count": int(summary["composite_output_count"]),
        "composite_output_rendered": bool(summary["composite_output_rendered"]),
        "composite_image_written": bool(summary["composite_image_written"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "unique_output_hash_count": int(summary["unique_output_hash_count"]),
        "source_layer_count": int(summary["source_layer_count"]),
        "source_frames_consumed": int(summary["source_frames_consumed"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def verified_s51_outputs(s51: dict[str, Any]) -> list[dict[str, Any]]:
    outputs = sorted(
        s51.get("composite_outputs", []),
        key=lambda item: int(item.get("frame_number", 0)),
    )
    if not outputs:
        raise ValueError("S52 requires S51 composite outputs")
    for output in outputs:
        verify_image(output["path"], output["sha256"])
        verify_image(output["source_beauty_path"], output["source_beauty_sha256"])
        verify_image(output["source_debug_path"], output["source_debug_sha256"])
    return outputs


def make_thumb(path_text: str, size: tuple[int, int]) -> Image.Image:
    image = Image.open(resolve_path(path_text)).convert("RGBA")
    thumb = image.copy()
    thumb.thumbnail(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", size, (8, 10, 16, 255))
    offset = ((size[0] - thumb.width) // 2, (size[1] - thumb.height) // 2)
    canvas.alpha_composite(thumb, offset)
    return canvas


def draw_label(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str) -> None:
    x, y = xy
    draw.rectangle((x, y, x + 210, y + 24), fill=(0, 0, 0, 168))
    draw.text((x + 8, y + 6), text, fill=(255, 255, 255, 235))


def build_contact_sheet(outputs: list[dict[str, Any]]) -> Image.Image:
    thumb_size = (320, 180)
    gap = 18
    label_height = 30
    margin = 22
    columns = ["beauty", "debug", "composite"]
    width = margin * 2 + len(columns) * thumb_size[0] + (len(columns) - 1) * gap
    height = margin * 2 + len(outputs) * (thumb_size[1] + label_height) + (len(outputs) - 1) * gap
    sheet = Image.new("RGBA", (width, height), (12, 14, 20, 255))
    draw = ImageDraw.Draw(sheet, "RGBA")
    draw.text((margin, 6), "S52 reference composite review packet", fill=(230, 235, 245, 255))

    for row, output in enumerate(outputs):
        y = margin + row * (thumb_size[1] + label_height + gap)
        paths = [
            output["source_beauty_path"],
            output["source_debug_path"],
            output["path"],
        ]
        for column, (role, path_text) in enumerate(zip(columns, paths)):
            x = margin + column * (thumb_size[0] + gap)
            sheet.alpha_composite(make_thumb(path_text, thumb_size), (x, y + label_height))
            draw.rectangle((x, y + label_height, x + thumb_size[0] - 1, y + label_height + thumb_size[1] - 1), outline=(72, 92, 128, 255))
            draw_label(draw, (x, y), f"F{int(output['frame_number']):04d} {role}")
    return sheet


def write_review_packet(destination: Path, outputs: list[dict[str, Any]]) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    sheet = build_contact_sheet(outputs)
    metadata = image_metadata(sheet)
    sheet.save(destination, format="PNG")
    data = destination.read_bytes()
    return {
        "path": norm(destination),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "image_metadata": metadata,
        "packet_role": "source_composite_contact_sheet",
        "frame_numbers": [int(output["frame_number"]) for output in outputs],
        "panel_count": len(outputs) * 3,
        "source_composite_paths": [output["path"] for output in outputs],
        "source_composite_sha256_values": [output["sha256"] for output in outputs],
        "source_layers": ["beauty", "debug", "composite"],
        "review_status": "awaiting_human_art_direction_review",
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s51 = load_json(s51_path())
    outputs = verified_s51_outputs(s51)
    packet = write_review_packet(
        output_root() / "s52_reference_composite_review_sheet.png",
        outputs,
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_reference_composite_review_packet_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s51_mrg_reference_composite_output": s51_source_entry(s51_path(), s51),
        },
        "review_contract": {
            "contract_version": "toon-mrg-reference-composite-review-packet-v1",
            "source_gate_id": "S51_mrg_reference_composite_output",
            "packet_type": "side_by_side_source_composite_contact_sheet",
            "review_status": "awaiting_human_art_direction_review",
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "review_packet_outputs": [packet],
        "validation": {
            "source_s51_current": True,
            "source_composite_hashes_verified": True,
            "review_packet_written": True,
            "review_packet_hashes_verified": True,
            "frame_panels_bound": True,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_review_packet_png_hashes",
            "source_gate_count": 1,
            "source_composite_count": len(outputs),
            "review_packet_count": 1,
            "review_packet_written": True,
            "review_packet_hash_count": 1,
            "review_panel_count": packet["panel_count"],
            "frames_review_ready": len(packet["frame_numbers"]),
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review",
            "boundary": (
                "Review packet PNG/hash validation over S51 reference composite "
                "outputs only; it does not prove production compositing quality, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Perform human art-direction production compositing quality review.",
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
    for output in report["review_packet_outputs"]:
        print(f"wrote {output['path']} {output['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
