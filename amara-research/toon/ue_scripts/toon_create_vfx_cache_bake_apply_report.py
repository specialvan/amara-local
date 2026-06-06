"""Attempt contained VFX cache/bake writes and record the result.

This commandlet script is intentionally conservative. It may create project
local asset shells under /Game/Amara/Toon/FX/CacheBake, but it does not claim
that particles were simulated, flipbooks were rendered, or MRQ output exists.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path(
    "D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json"
)
DEFAULT_OUTPUT = Path(
    "D:/workspace/ue5-niagara/amara-research/toon/ue_vfx_cache_bake_apply.latest.json"
)
TARGET_DIR = "/Game/Amara/Toon/FX/CacheBake"
SOURCE_SYSTEM_PATH = "/Game/Amara/Toon/FX/Niagara/NS_SwordSlashArc_Placeholder"
TARGET_SIM_CACHE_PATH = f"{TARGET_DIR}/NSC_SwordSlashArc_Probe"
TARGET_FLIPBOOK_MESH_PATH = f"{TARGET_DIR}/SM_SwordSlashArc_BakerProbe"
TARGET_STATELESS_TEMPLATE_PATH = f"{TARGET_DIR}/NSET_ToonProbe_Template"


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_VFX_CACHE_BAKE_APPLY_OUTPUT", str(DEFAULT_OUTPUT)))


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def asset_exists(asset_path: str) -> bool:
    return unreal.EditorAssetLibrary.does_asset_exist(asset_path)


def load_asset(asset_path: str):
    if not asset_exists(asset_path):
        return None
    return unreal.EditorAssetLibrary.load_asset(asset_path)


def object_class_name(obj) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


def class_value_name(value) -> str | None:
    if value is None:
        return None
    try:
        return value.get_name()
    except Exception:
        return str(value)


def ensure_target_dir() -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(TARGET_DIR):
        unreal.EditorAssetLibrary.make_directory(TARGET_DIR)


def split_asset_path(asset_path: str) -> tuple[str, str]:
    directory, asset_name = asset_path.rsplit("/", 1)
    return directory, asset_name


def base_attempt(
    operation_id: str,
    capability: str,
    source_asset_path: str,
    target_asset_path: str,
    api_surface_used: list[str],
) -> dict[str, Any]:
    return {
        "operation_id": operation_id,
        "capability": capability,
        "source_asset_path": source_asset_path,
        "target_asset_path": target_asset_path,
        "target_asset_exists": asset_exists(target_asset_path) if target_asset_path else False,
        "asset_class": object_class_name(load_asset(target_asset_path)) if target_asset_path else None,
        "status": "failed_with_error",
        "evidence_level": "api_call_failed",
        "api_surface_used": api_surface_used,
        "error": None,
        "notes": [],
    }


def attempt_sim_cache_asset_create() -> dict[str, Any]:
    attempt = base_attempt(
        "cache_bake_001_sim_cache_asset_shell",
        "niagara_sim_cache_asset_create",
        SOURCE_SYSTEM_PATH,
        TARGET_SIM_CACHE_PATH,
        [
            "unreal.NiagaraSimCache",
            "unreal.NiagaraSimCacheFactoryNew",
            "unreal.AssetToolsHelpers.get_asset_tools().create_asset",
        ],
    )
    attempt["notes"].append(
        "Creates or loads a NiagaraSimCache asset shell only; it does not record simulation frames."
    )
    if not class_exists("NiagaraSimCache") or not class_exists("NiagaraSimCacheFactoryNew"):
        attempt.update(
            {
                "status": "skipped_api_missing",
                "evidence_level": "precondition_missing",
                "error": "NiagaraSimCache or NiagaraSimCacheFactoryNew is not exposed to Python.",
            }
        )
        return attempt

    try:
        ensure_target_dir()
        existing = load_asset(TARGET_SIM_CACHE_PATH)
        if existing is not None:
            attempt.update(
                {
                    "target_asset_exists": True,
                    "asset_class": object_class_name(existing),
                    "status": "loaded_existing_asset",
                    "evidence_level": "write_asset_shell",
                }
            )
            return attempt

        directory, asset_name = split_asset_path(TARGET_SIM_CACHE_PATH)
        factory = unreal.NiagaraSimCacheFactoryNew()
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name,
            directory,
            unreal.NiagaraSimCache,
            factory,
        )
        if asset is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
        exists = asset_exists(TARGET_SIM_CACHE_PATH)
        attempt.update(
            {
                "target_asset_exists": exists,
                "asset_class": object_class_name(asset or load_asset(TARGET_SIM_CACHE_PATH)),
                "status": "asset_shell_created" if exists else "failed_with_error",
                "evidence_level": "write_asset_shell" if exists else "api_call_failed",
                "error": None if exists else "AssetTools.create_asset returned no saved asset.",
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(TARGET_SIM_CACHE_PATH),
                "asset_class": object_class_name(load_asset(TARGET_SIM_CACHE_PATH)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "error": error_text(exc),
            }
        )
    return attempt


def attempt_flipbook_static_mesh_capture() -> dict[str, Any]:
    attempt = base_attempt(
        "cache_bake_002_flipbook_static_mesh_capture",
        "niagara_flipbook_static_mesh_capture",
        SOURCE_SYSTEM_PATH,
        TARGET_FLIPBOOK_MESH_PATH,
        ["unreal.NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh"],
    )
    if not method_exists("NiagaraBakerFunctionLibrary", "capture_niagara_to_static_mesh"):
        attempt.update(
            {
                "status": "skipped_api_missing",
                "evidence_level": "precondition_missing",
                "error": "NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh is not exposed.",
            }
        )
        return attempt
    if not asset_exists(SOURCE_SYSTEM_PATH):
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": f"Source NiagaraSystem does not exist: {SOURCE_SYSTEM_PATH}",
            }
        )
        return attempt
    attempt.update(
        {
            "status": "skipped_runtime_capture_not_attempted",
            "evidence_level": "api_surface_only",
            "error": None,
            "notes": [
                "The baker capture API is callable, but this commandlet does not create a render world or configured NiagaraComponent.",
                "Next gate is a controlled preview map with an instantiated component and acceptance image output.",
            ],
        }
    )
    return attempt


def attempt_stateless_template_asset() -> dict[str, Any]:
    factory_name = "NiagaraStatelessEmitterTemplateFactoryNew"
    attempt = base_attempt(
        "cache_bake_003_stateless_template_asset",
        "lightweight_or_stateless_emitter_template",
        "",
        TARGET_STATELESS_TEMPLATE_PATH,
        [
            f"unreal.{factory_name}",
            "unreal.AssetToolsHelpers.get_asset_tools().create_asset",
        ],
    )
    attempt["notes"].append(
        "Tests whether the local UE build can create a stateless/lightweight Niagara template asset shell."
    )
    if not class_exists(factory_name):
        attempt.update(
            {
                "status": "skipped_api_missing",
                "evidence_level": "precondition_missing",
                "error": f"{factory_name} is not exposed to Python.",
            }
        )
        return attempt

    try:
        ensure_target_dir()
        existing = load_asset(TARGET_STATELESS_TEMPLATE_PATH)
        if existing is not None:
            attempt.update(
                {
                    "target_asset_exists": True,
                    "asset_class": object_class_name(existing),
                    "status": "loaded_existing_asset",
                    "evidence_level": "write_asset_shell",
                }
            )
            return attempt

        factory = getattr(unreal, factory_name)()
        supported_class = None
        try:
            supported_class = factory.get_editor_property("supported_class")
        except Exception:
            supported_class = getattr(unreal, "NiagaraStatelessEmitterTemplate", None)
        if supported_class is None:
            attempt.update(
                {
                    "status": "skipped_precondition_missing",
                    "evidence_level": "precondition_missing",
                    "error": "Factory did not expose a supported_class.",
                }
            )
            return attempt

        directory, asset_name = split_asset_path(TARGET_STATELESS_TEMPLATE_PATH)
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name,
            directory,
            supported_class,
            factory,
        )
        if asset is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
        exists = asset_exists(TARGET_STATELESS_TEMPLATE_PATH)
        attempt.update(
            {
                "target_asset_exists": exists,
                "asset_class": object_class_name(asset or load_asset(TARGET_STATELESS_TEMPLATE_PATH))
                or class_value_name(supported_class),
                "status": "asset_shell_created" if exists else "failed_with_error",
                "evidence_level": "write_asset_shell" if exists else "api_call_failed",
                "error": None if exists else "AssetTools.create_asset returned no saved asset.",
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(TARGET_STATELESS_TEMPLATE_PATH),
                "asset_class": object_class_name(load_asset(TARGET_STATELESS_TEMPLATE_PATH)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "error": error_text(exc),
            }
        )
    return attempt


def source_asset_report(asset_path: str, role: str) -> dict[str, Any]:
    asset = load_asset(asset_path)
    return {
        "asset_path": asset_path,
        "asset_class": object_class_name(asset),
        "exists": asset is not None,
        "role": role,
    }


def highest_evidence_level(attempts: list[dict[str, Any]]) -> str:
    priority = {
        "write_asset_shell": 3,
        "api_call_failed": 2,
        "api_surface_only": 1,
        "precondition_missing": 0,
    }
    return max(attempts, key=lambda item: priority[item["evidence_level"]])["evidence_level"]


def build_summary(attempts: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "total_attempts": len(attempts),
        "asset_shell_or_loaded_assets": sum(
            1 for attempt in attempts if attempt["status"] in {"asset_shell_created", "loaded_existing_asset"}
        ),
        "failed_attempts": sum(1 for attempt in attempts if attempt["status"] == "failed_with_error"),
        "skipped_attempts": sum(1 for attempt in attempts if attempt["status"].startswith("skipped_")),
        "highest_evidence_level": highest_evidence_level(attempts),
        "limitations": [
            "This report proves contained asset-write/API-call behavior only.",
            "It does not prove populated Sim Cache frames, flipbook textures, visual Niagara emitters, or MRQ render output.",
        ],
    }


def main() -> None:
    plan = load_plan()
    attempts = [
        attempt_sim_cache_asset_create(),
        attempt_flipbook_static_mesh_capture(),
        attempt_stateless_template_asset(),
    ]
    path = output_path()
    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "vfx_cache_bake_apply_report",
        "plan_trace_id": plan["trace_id"],
        "source_assets": [
            source_asset_report(SOURCE_SYSTEM_PATH, "placeholder_niagara_system_for_cache_bake_probe")
        ],
        "attempts": attempts,
        "summary": build_summary(attempts),
        "paths": {
            "report_output": str(path),
            "amara_toon_mount": "/Game/Amara/Toon",
            "target_content_dir": TARGET_DIR,
        },
        "remaining_gates": [
            "populate_sim_cache_with_recorded_frames",
            "instantiate_preview_map_niagara_component",
            "run_flipbook_or_texture_baker_to_output_asset",
            "bind_cache_or_baked_asset into Sequencer",
            "render_mrq_acceptance_preview_and_hash_outputs",
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon VFX cache/bake apply report wrote {path}")


main()
