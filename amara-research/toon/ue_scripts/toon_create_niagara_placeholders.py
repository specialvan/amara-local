"""Create placeholder NiagaraSystem assets for the R0 toon primitive set.

These assets are intentionally placeholders: they prove project-local UE asset
paths and source registration, but they do not yet contain authored emitters,
materials, timing, or renderable visual behavior.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_niagara_primitives.latest.json")
NIAGARA_DIR = "/Game/Amara/Toon/FX/Niagara"

PRIMITIVE_ASSET_NAMES = {
    "fx_manga_focus_burst_v1": "NS_MangaFocusBurst_Placeholder",
    "fx_sword_slash_arc_v1": "NS_SwordSlashArc_Placeholder",
    "ndc_toon_impact_v1": "NS_ToonImpactListener_Placeholder",
    "fx_aura_loop_v1": "NS_AuraLoop_Placeholder",
    "fx_magic_circle_ground_v1": "NS_MagicCircleGround_Placeholder",
}


def load_plan() -> dict:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_UE_NIAGARA_OUTPUT", str(DEFAULT_OUTPUT)))


def plan_primitive_ids(plan: dict) -> list[str]:
    ids: list[str] = []
    for operation in plan["operations"]:
        primitive_id = operation.get("primitive_id")
        if primitive_id and primitive_id not in ids:
            ids.append(primitive_id)
    return ids


def create_or_load_niagara_system(primitive_id: str) -> dict:
    asset_name = PRIMITIVE_ASSET_NAMES[primitive_id]
    asset_path = f"{NIAGARA_DIR}/{asset_name}"
    state = "loaded"
    asset = None
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
    else:
        factory = unreal.NiagaraSystemFactoryNew()
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name,
            NIAGARA_DIR,
            unreal.NiagaraSystem,
            factory,
        )
        state = "created" if asset is not None else "failed"
    if asset is not None:
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    return {
        "primitive_id": primitive_id,
        "ue_asset_path": asset_path,
        "asset_class": "NiagaraSystem",
        "exists": unreal.EditorAssetLibrary.does_asset_exist(asset_path),
        "created_or_loaded": state,
        "visual_authoring_status": "placeholder_only",
    }


def main() -> None:
    plan = load_plan()
    if not unreal.EditorAssetLibrary.does_directory_exist(NIAGARA_DIR):
        unreal.EditorAssetLibrary.make_directory(NIAGARA_DIR)

    primitive_assets = []
    for primitive_id in plan_primitive_ids(plan):
        if primitive_id not in PRIMITIVE_ASSET_NAMES:
            primitive_assets.append(
                {
                    "primitive_id": primitive_id,
                    "ue_asset_path": f"{NIAGARA_DIR}/UNKNOWN_{primitive_id}",
                    "asset_class": "NiagaraSystem",
                    "exists": False,
                    "created_or_loaded": "failed",
                    "visual_authoring_status": "placeholder_only",
                }
            )
            continue
        primitive_assets.append(create_or_load_niagara_system(primitive_id))

    status = "placeholder_assets_created" if all(asset["exists"] for asset in primitive_assets) else "partial"
    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "inside_unreal": True,
        "mode": "create_niagara_primitive_placeholders",
        "plan_trace_id": plan["trace_id"],
        "primitive_assets": primitive_assets,
        "status": status,
        "remaining_gates": [
            "author_niagara_emitters_and_materials",
            "bind_primitives_to_sequences",
            "verify_timeline_presence",
            "render_mrq_preview",
            "write_render_manifest_hashes",
        ],
    }

    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon Niagara placeholder report wrote {path}")


main()
