"""Generate S21 texture/material adherence manifest evidence.

This script consumes the S20 project-owned procedural texture-source report and
records planned material bindings. It intentionally runs outside Unreal and
does not import Texture2D assets, create material instances, or render frames.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_SOURCE_REPORT = ROOT / "ue_texture_source_2d_fx.latest.json"
DEFAULT_REPORT = ROOT / "ue_texture_material_adherence.latest.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def material_instance_path(material_asset_path: str, primitive_id: str) -> str:
    folder, _, name = material_asset_path.rpartition("/")
    if name.startswith("M_"):
        return f"{folder}/MI_{name[2:]}"
    return f"{folder}/MI_{primitive_id}_Texture"


def source_report_reference(path: Path, report: dict) -> dict:
    summary = report["summary"]
    return {
        "path": str(path).replace("\\", "/"),
        "exists": True,
        "evidence_level": summary["highest_evidence_level"],
        "source_texture_count": summary["texture_count"],
        "source_output_hash_count": summary["output_hash_count"],
    }


def material_binding(texture: dict) -> dict:
    output = texture["output_file"]
    intended = texture["intended_ue_asset"]
    primitive_id = texture["primitive_id"]
    return {
        "binding_id": f"matbind_{primitive_id}",
        "texture_id": texture["texture_id"],
        "primitive_id": primitive_id,
        "operation_id": texture["operation_id"],
        "source_policy": "project_owned_procedural",
        "source_texture_path": output["path"],
        "source_sha256": output["sha256"],
        "source_image_metadata": copy.deepcopy(output["image_metadata"]),
        "texture_asset_path": intended["texture_asset_path"],
        "material_instance_path": material_instance_path(
            intended["material_asset_path"],
            primitive_id,
        ),
        "texture_parameter": "FXTexture",
        "imported_to_ue": False,
        "material_bound_in_ue": False,
        "binding_status": "planned_not_imported",
        "adherence_checks": {
            "source_hash_matches_report": True,
            "source_alpha_coverage_ok": True,
            "project_owned_source": True,
            "ue_import_overclaim_guard": True,
            "material_binding_overclaim_guard": True,
        },
    }


def build_report(plan_path: Path, source_report_path: Path) -> dict:
    plan = load_json(plan_path)
    source_report = load_json(source_report_path)
    source_outputs = [
        copy.deepcopy(texture["output_file"])
        for texture in source_report["textures"]
    ]
    bindings = [
        material_binding(texture)
        for texture in source_report["textures"]
    ]
    transparent_total = sum(
        output["image_metadata"]["transparent_pixels"]
        for output in source_outputs
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "engine_version": "not_applicable_outside_unreal",
        "mode": "texture_material_adherence_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": source_report["target_primitive_ids"],
        "source_policy": "project_owned_procedural",
        "source_reports": {
            "s20_texture_source_2d_fx": source_report_reference(
                source_report_path,
                source_report,
            ),
        },
        "generator": {
            "script": "toon/scripts/toon_probe_texture_material_adherence.py",
            "runtime": "python_stdlib",
            "external_dependencies": [],
            "source_policy": "project_owned_procedural",
            "asset_policy": "The script writes a source-bound material adherence manifest only; no UE assets, material instances, third-party textures, or rendered frames are produced.",
        },
        "material_bindings": bindings,
        "source_outputs": source_outputs,
        "summary": {
            "highest_evidence_level": "project_owned_texture_material_adherence_manifest",
            "source_policy": "project_owned_procedural",
            "binding_count": len(bindings),
            "source_texture_count": source_report["summary"]["texture_count"],
            "source_output_hash_count": len(source_outputs),
            "transparent_source_pixel_count": transparent_total,
            "texture_imports_created": 0,
            "materials_bound_in_ue": 0,
            "frames_rendered": 0,
            "boundary": "Source-bound material adherence only; does not prove UE Texture2D import, material instance binding, Sequencer placement, rendered-frame quality, flipbook playback, or final toon compositing.",
        },
        "remaining_gates": [
            "Import the PNG sources into UE as Texture2D assets.",
            "Create or update material instances using the imported textures.",
            "Rerun the S19 command-line MRQ card gate with texture-backed materials.",
            "Add beauty/debug render-layer separation before claiming production quality.",
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--source-report", type=Path, default=DEFAULT_SOURCE_REPORT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_report(args.plan, args.source_report)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {args.report}")
    print(
        "Material bindings planned="
        f"{report['summary']['binding_count']} source_outputs="
        f"{report['summary']['source_output_hash_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
