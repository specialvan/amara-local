"""Create a template-derived Niagara source and attempt cache/bake capture.

This S7 report is intentionally separate from the S6 placeholder capture
report. S6 preserves the empty-system boundary; S7 tests whether a local
project copy of an engine Niagara template can produce stronger cache evidence.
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
    "D:/workspace/ue5-niagara/amara-research/toon/ue_niagara_template_source.latest.json"
)

ENGINE_TEMPLATE_CANDIDATES = [
    "/Niagara/DefaultAssets/Templates/Systems/SimpleExplosion",
    "/Niagara/DefaultAssets/Templates/Systems/RadialBurst",
    "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst",
    "/Niagara/DefaultAssets/Templates/Systems/FountainLightweight",
    "/Niagara/DefaultAssets/Templates/Systems/MinimalLightweight",
]

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_VFXTemplateSourceProbe"
NIAGARA_DIR = "/Game/Amara/Toon/FX/Niagara"
TARGET_DIR = "/Game/Amara/Toon/FX/CacheBake"
DERIVED_SYSTEM_PATH = f"{NIAGARA_DIR}/NS_SwordSlashArc_TemplateDerived"
TARGET_SIM_CACHE_PATH = f"{TARGET_DIR}/NSC_SwordSlashArc_TemplateDerived"
TARGET_BAKER_MESH_PATH = f"{TARGET_DIR}/SM_SwordSlashArc_TemplateDerived_BakerProbe"
ACTOR_LABEL = "Amara_Toon_S7_TemplateSourceProbe"


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NIAGARA_TEMPLATE_SOURCE_OUTPUT", str(DEFAULT_OUTPUT)))


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def asset_exists(asset_path: str) -> bool:
    if not asset_path:
        return False
    if bool(unreal.EditorAssetLibrary.does_asset_exist(asset_path)):
        return True
    return try_load_asset(asset_path) is not None


def asset_path_variants(asset_path: str) -> list[str]:
    if not asset_path:
        return []
    variants = [asset_path]
    leaf = asset_path.rsplit("/", 1)[-1]
    if "." not in leaf:
        variants.append(f"{asset_path}.{leaf}")
    return variants


def try_load_asset(asset_path: str):
    for candidate in asset_path_variants(asset_path):
        try:
            if bool(unreal.EditorAssetLibrary.does_asset_exist(candidate)):
                asset = unreal.EditorAssetLibrary.load_asset(candidate)
                if asset is not None:
                    return asset
        except Exception:
            pass
        try:
            if hasattr(unreal, "load_asset"):
                asset = unreal.load_asset(candidate)
                if asset is not None:
                    return asset
        except Exception:
            pass
    return None


def load_asset(asset_path: str):
    if not asset_path:
        return None
    return try_load_asset(asset_path)


def object_class_name(obj) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


def object_path(obj) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_path_name()
    except Exception:
        return None


def ensure_directory(directory: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(directory):
        unreal.EditorAssetLibrary.make_directory(directory)


def base_attempt(
    operation_id: str,
    capability: str,
    source_asset_path: str,
    target_asset_path: str,
    api_surface_used: list[str],
) -> dict[str, Any]:
    target = load_asset(target_asset_path) if target_asset_path else None
    return {
        "operation_id": operation_id,
        "capability": capability,
        "source_asset_path": source_asset_path,
        "target_asset_path": target_asset_path,
        "target_asset_exists": asset_exists(target_asset_path) if target_asset_path else False,
        "asset_class": object_class_name(target),
        "status": "failed_with_error",
        "evidence_level": "api_call_failed",
        "api_surface_used": api_surface_used,
        "actor_label": None,
        "component_path": None,
        "frame_count_before": None,
        "frame_count_after": None,
        "cache_valid": None,
        "error": None,
        "notes": [],
    }


def source_asset_report(asset_path: str, role: str) -> dict[str, Any]:
    asset = load_asset(asset_path)
    return {
        "asset_path": asset_path,
        "asset_class": object_class_name(asset),
        "exists": asset is not None,
        "role": role,
    }


def frame_count(cache) -> int | None:
    if cache is None or not hasattr(cache, "get_num_frames"):
        return None
    try:
        return int(cache.get_num_frames())
    except Exception:
        return None


def cache_valid(cache) -> bool | None:
    if cache is None or not hasattr(cache, "is_cache_valid"):
        return None
    try:
        return bool(cache.is_cache_valid())
    except Exception:
        return None


def compile_system_if_possible(system) -> list[str]:
    used: list[str] = []
    if system is None:
        return used
    try:
        if hasattr(system, "request_compile"):
            system.request_compile(False)
            used.append("NiagaraSystem.request_compile")
        if hasattr(system, "wait_for_compilation_complete"):
            system.wait_for_compilation_complete()
            used.append("NiagaraSystem.wait_for_compilation_complete")
    except Exception as exc:
        unreal.log_warning(f"S7 Niagara compile wait skipped: {error_text(exc)}")
    return used


def load_first_template() -> tuple[dict[str, Any], Any, str | None]:
    attempt = base_attempt(
        "template_source_001_load",
        "engine_template_source_load",
        "",
        "",
        [
            "unreal.EditorAssetLibrary.does_asset_exist",
            "unreal.EditorAssetLibrary.load_asset",
        ],
    )
    for candidate in ENGINE_TEMPLATE_CANDIDATES:
        try:
            asset = load_asset(candidate)
        except Exception:
            asset = None
        if asset is None:
            continue
        attempt.update(
            {
                "source_asset_path": candidate,
                "target_asset_path": candidate,
                "target_asset_exists": True,
                "asset_class": object_class_name(asset),
                "status": "loaded",
                "evidence_level": "engine_template_loaded",
                "error": None,
                "notes": ["Engine/plugin Niagara template loaded as a private local source baseline."],
            }
        )
        return attempt, asset, candidate
    attempt.update(
        {
            "status": "skipped_precondition_missing",
            "evidence_level": "precondition_missing",
            "error": "No engine Niagara template candidate could be loaded.",
            "notes": [", ".join(ENGINE_TEMPLATE_CANDIDATES)],
        }
    )
    return attempt, None, None


def duplicate_template_to_project(template_asset, template_path: str | None) -> tuple[dict[str, Any], Any]:
    attempt = base_attempt(
        "template_source_002_duplicate",
        "project_template_system_duplicate",
        template_path or "",
        DERIVED_SYSTEM_PATH,
        [
            "unreal.EditorAssetLibrary.duplicate_asset",
            "unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset",
            "unreal.EditorAssetLibrary.save_loaded_asset",
        ],
    )
    if template_asset is None or template_path is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": "Engine Niagara template was not loaded.",
            }
        )
        return attempt, None
    try:
        ensure_directory(NIAGARA_DIR)
        if asset_exists(DERIVED_SYSTEM_PATH):
            derived = load_asset(DERIVED_SYSTEM_PATH)
            status = "loaded_existing"
        else:
            derived = None
            if hasattr(unreal.EditorAssetLibrary, "duplicate_asset"):
                derived = unreal.EditorAssetLibrary.duplicate_asset(template_path, DERIVED_SYSTEM_PATH)
            if derived is None and hasattr(unreal.AssetToolsHelpers.get_asset_tools(), "duplicate_asset"):
                directory, asset_name = DERIVED_SYSTEM_PATH.rsplit("/", 1)
                derived = unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(
                    asset_name,
                    directory,
                    template_asset,
                )
            status = "duplicated_to_project" if derived is not None else "failed_with_error"
        used = compile_system_if_possible(derived)
        if derived is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(derived, only_if_is_dirty=False)
        attempt.update(
            {
                "target_asset_exists": asset_exists(DERIVED_SYSTEM_PATH),
                "asset_class": object_class_name(load_asset(DERIVED_SYSTEM_PATH)),
                "status": status,
                "evidence_level": "project_niagara_system" if asset_exists(DERIVED_SYSTEM_PATH) else "api_call_failed",
                "api_surface_used": attempt["api_surface_used"] + used,
                "error": None if asset_exists(DERIVED_SYSTEM_PATH) else "Could not duplicate template into project.",
                "notes": [
                    "This asset is template-derived Epic engine content for local evidence only, not a project-owned final FX primitive."
                ],
            }
        )
        return attempt, load_asset(DERIVED_SYSTEM_PATH)
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(DERIVED_SYSTEM_PATH),
                "asset_class": object_class_name(load_asset(DERIVED_SYSTEM_PATH)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "error": error_text(exc),
            }
        )
        return attempt, load_asset(DERIVED_SYSTEM_PATH)


def ensure_preview_world() -> tuple[dict[str, Any], dict[str, Any]]:
    attempt = base_attempt(
        "template_source_003_world",
        "preview_world_create_or_load",
        "",
        PREVIEW_WORLD_PATH,
        [
            "unreal.EditorAssetLibrary.make_directory",
            "unreal.EditorLevelLibrary.new_level",
            "unreal.EditorLevelLibrary.load_level",
            "unreal.EditorLevelLibrary.save_current_level",
        ],
    )
    world = {
        "asset_path": PREVIEW_WORLD_PATH,
        "exists": asset_exists(PREVIEW_WORLD_PATH),
        "status": "failed",
        "actor_count_after_setup": 0,
        "error": None,
    }
    try:
        ensure_directory(PREVIEW_DIR)
        if asset_exists(PREVIEW_WORLD_PATH):
            loaded = unreal.EditorLevelLibrary.load_level(PREVIEW_WORLD_PATH)
            status = "loaded_existing" if loaded else "failed_with_error"
        else:
            created = unreal.EditorLevelLibrary.new_level(PREVIEW_WORLD_PATH)
            if created:
                unreal.EditorLevelLibrary.save_current_level()
            status = "created" if created and asset_exists(PREVIEW_WORLD_PATH) else "failed_with_error"
        actors = unreal.EditorLevelLibrary.get_all_level_actors()
        world.update(
            {
                "exists": asset_exists(PREVIEW_WORLD_PATH),
                "status": status,
                "actor_count_after_setup": len(actors),
                "error": None if status in {"created", "loaded_existing"} else "Could not create/load preview world.",
            }
        )
        attempt.update(
            {
                "target_asset_exists": world["exists"],
                "asset_class": object_class_name(load_asset(PREVIEW_WORLD_PATH)),
                "status": status if status in {"created", "loaded_existing"} else "failed_with_error",
                "evidence_level": "preview_world_asset" if world["exists"] else "api_call_failed",
                "error": world["error"],
            }
        )
    except Exception as exc:
        message = error_text(exc)
        world.update({"exists": asset_exists(PREVIEW_WORLD_PATH), "status": "failed", "error": message})
        attempt.update(
            {
                "target_asset_exists": world["exists"],
                "asset_class": object_class_name(load_asset(PREVIEW_WORLD_PATH)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "error": message,
            }
        )
    return world, attempt


def destroy_existing_probe_actor() -> None:
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            if actor.get_actor_label() == ACTOR_LABEL:
                unreal.EditorLevelLibrary.destroy_actor(actor)
        except Exception:
            continue


def set_component_asset(component, system) -> list[str]:
    used: list[str] = []
    if hasattr(component, "set_asset"):
        component.set_asset(system)
        used.append("NiagaraComponent.set_asset")
    else:
        component.set_editor_property("asset", system)
        used.append("NiagaraComponent.set_editor_property('asset')")
    return used


def activate_and_advance(component) -> tuple[str, list[str], str | None]:
    used: list[str] = []
    try:
        if hasattr(component, "activate"):
            component.activate(True)
            used.append("NiagaraComponent.activate")
        if hasattr(component, "advance_simulation"):
            component.advance_simulation(24, 1.0 / 24.0)
            used.append("NiagaraComponent.advance_simulation")
            return "advanced_simulation", used, None
        if hasattr(component, "advance_simulation_by_time"):
            component.advance_simulation_by_time(1.0, 24.0)
            used.append("NiagaraComponent.advance_simulation_by_time")
            return "advanced_simulation", used, None
        return "spawned_component", used, "No advance_simulation method was callable."
    except Exception as exc:
        return "spawned_component", used, error_text(exc)


def spawn_niagara_component(world_ok: bool, system) -> tuple[dict[str, Any], Any, Any]:
    attempt = base_attempt(
        "template_source_004_spawn_tick",
        "template_component_spawn_and_tick",
        DERIVED_SYSTEM_PATH,
        PREVIEW_WORLD_PATH,
        [
            "unreal.EditorLevelLibrary.spawn_actor_from_class",
            "unreal.NiagaraActor",
            "unreal.NiagaraComponent.set_asset",
            "unreal.NiagaraComponent.advance_simulation",
        ],
    )
    if not world_ok:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": "Preview world was not created or loaded.",
            }
        )
        return attempt, None, None
    if system is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": f"Derived NiagaraSystem does not exist: {DERIVED_SYSTEM_PATH}",
            }
        )
        return attempt, None, None
    if not class_exists("NiagaraActor"):
        attempt.update(
            {
                "status": "skipped_api_missing",
                "evidence_level": "precondition_missing",
                "error": "unreal.NiagaraActor is not exposed.",
            }
        )
        return attempt, None, None

    actor = None
    component = None
    try:
        destroy_existing_probe_actor()
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.NiagaraActor,
            unreal.Vector(0.0, 0.0, 128.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        if actor is None:
            raise RuntimeError("EditorLevelLibrary.spawn_actor_from_class returned None.")
        actor.set_actor_label(ACTOR_LABEL)
        if hasattr(actor, "get_niagara_component"):
            component = actor.get_niagara_component()
        if component is None and hasattr(actor, "get_component_by_class"):
            component = actor.get_component_by_class(unreal.NiagaraComponent)
        if component is None:
            raise RuntimeError("Could not resolve NiagaraComponent from NiagaraActor.")
        used = set_component_asset(component, system)
        tick_status, tick_used, tick_error = activate_and_advance(component)
        used.extend(tick_used)
        unreal.EditorLevelLibrary.save_current_level()
        attempt.update(
            {
                "target_asset_exists": asset_exists(PREVIEW_WORLD_PATH),
                "asset_class": object_class_name(actor),
                "status": tick_status,
                "evidence_level": "simulation_advanced" if tick_status == "advanced_simulation" else "project_niagara_system",
                "api_surface_used": attempt["api_surface_used"] + used,
                "actor_label": ACTOR_LABEL,
                "component_path": object_path(component),
                "error": tick_error,
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(PREVIEW_WORLD_PATH),
                "asset_class": object_class_name(actor),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "actor_label": ACTOR_LABEL if actor is not None else None,
                "component_path": object_path(component),
                "error": error_text(exc),
            }
        )
    return attempt, actor, component


def create_or_load_sim_cache() -> Any:
    ensure_directory(TARGET_DIR)
    cache = load_asset(TARGET_SIM_CACHE_PATH)
    if cache is not None:
        return cache
    if not class_exists("NiagaraSimCacheFactoryNew"):
        return None
    directory, asset_name = TARGET_SIM_CACHE_PATH.rsplit("/", 1)
    cache = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        directory,
        unreal.NiagaraSimCache,
        unreal.NiagaraSimCacheFactoryNew(),
    )
    if cache is not None:
        unreal.EditorAssetLibrary.save_loaded_asset(cache, only_if_is_dirty=False)
    return cache


def parse_capture_result(result) -> tuple[bool, Any]:
    if isinstance(result, tuple):
        success = bool(result[0]) if result else False
        out_cache = result[1] if len(result) > 1 else None
        return success, out_cache
    return bool(result), None


def attempt_sim_cache_capture(component) -> dict[str, Any]:
    attempt = base_attempt(
        "template_source_005_sim_cache",
        "template_sim_cache_populate_attempt",
        DERIVED_SYSTEM_PATH,
        TARGET_SIM_CACHE_PATH,
        [
            "unreal.NiagaraSimCacheFactoryNew",
            "unreal.NiagaraSimCacheFunctionLibrary.capture_niagara_sim_cache_immediate",
            "unreal.NiagaraSimCacheCreateParameters",
            "NiagaraComponent.advance_simulation",
        ],
    )
    cache = create_or_load_sim_cache()
    attempt["target_asset_exists"] = asset_exists(TARGET_SIM_CACHE_PATH)
    attempt["asset_class"] = object_class_name(cache)
    attempt["frame_count_before"] = frame_count(cache)
    attempt["cache_valid"] = cache_valid(cache)
    if component is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": "NiagaraComponent was not spawned.",
            }
        )
        return attempt
    if cache is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": f"Target NiagaraSimCache asset does not exist: {TARGET_SIM_CACHE_PATH}",
            }
        )
        return attempt
    if not method_exists("NiagaraSimCacheFunctionLibrary", "capture_niagara_sim_cache_immediate"):
        attempt.update(
            {
                "status": "skipped_api_missing",
                "evidence_level": "precondition_missing",
                "error": "capture_niagara_sim_cache_immediate is not exposed.",
            }
        )
        return attempt
    try:
        params = unreal.NiagaraSimCacheCreateParameters()
        result = unreal.NiagaraSimCacheFunctionLibrary.capture_niagara_sim_cache_immediate(
            cache,
            params,
            component,
            True,
            1.0 / 24.0,
        )
        success, out_cache = parse_capture_result(result)
        final_cache = out_cache or cache
        if final_cache is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(final_cache, only_if_is_dirty=False)
        after = frame_count(final_cache)
        valid = cache_valid(final_cache)
        captured = success and (after or 0) > 0
        attempt.update(
            {
                "target_asset_exists": asset_exists(TARGET_SIM_CACHE_PATH),
                "asset_class": object_class_name(final_cache),
                "status": "captured_frames" if captured else "capture_returned_false",
                "evidence_level": "populated_cache_frames" if captured else "cache_capture_attempted",
                "actor_label": ACTOR_LABEL,
                "component_path": object_path(component),
                "frame_count_after": after,
                "cache_valid": valid,
                "error": None if captured else "capture_niagara_sim_cache_immediate returned false or no captured frames.",
                "notes": [
                    "This tests a template-derived NiagaraSystem, not final project-owned toon FX authoring."
                ],
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(TARGET_SIM_CACHE_PATH),
                "asset_class": object_class_name(load_asset(TARGET_SIM_CACHE_PATH)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "actor_label": ACTOR_LABEL,
                "component_path": object_path(component),
                "frame_count_after": frame_count(load_asset(TARGET_SIM_CACHE_PATH)),
                "cache_valid": cache_valid(load_asset(TARGET_SIM_CACHE_PATH)),
                "error": error_text(exc),
            }
        )
    return attempt


def ensure_static_mesh_output() -> Any:
    ensure_directory(TARGET_DIR)
    existing = load_asset(TARGET_BAKER_MESH_PATH)
    if existing is not None:
        return existing
    if not class_exists("NiagaraBakerStaticMeshFactoryNew"):
        return None
    directory, asset_name = TARGET_BAKER_MESH_PATH.rsplit("/", 1)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        directory,
        unreal.StaticMesh,
        unreal.NiagaraBakerStaticMeshFactoryNew(),
    )
    if asset is not None:
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    return asset


def attempt_flipbook_static_mesh_capture(component) -> dict[str, Any]:
    attempt = base_attempt(
        "template_source_006_baker_static_mesh",
        "template_baker_static_mesh_capture_attempt",
        DERIVED_SYSTEM_PATH,
        TARGET_BAKER_MESH_PATH,
        [
            "unreal.NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh",
            "unreal.NiagaraBakerStaticMeshFactoryNew",
            "unreal.StaticMesh",
        ],
    )
    if component is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": "NiagaraComponent was not spawned.",
            }
        )
        return attempt
    if not method_exists("NiagaraBakerFunctionLibrary", "capture_niagara_to_static_mesh"):
        attempt.update(
            {
                "status": "skipped_api_missing",
                "evidence_level": "precondition_missing",
                "error": "capture_niagara_to_static_mesh is not exposed.",
            }
        )
        return attempt
    try:
        static_mesh = ensure_static_mesh_output()
        if static_mesh is None:
            attempt.update(
                {
                    "status": "skipped_precondition_missing",
                    "evidence_level": "precondition_missing",
                    "error": "Could not create or load StaticMesh output asset.",
                }
            )
            return attempt
        try:
            unreal.NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh(component, static_mesh)
        except TypeError:
            readback_params = getattr(unreal, "NiagaraRendererReadbackParameters")()
            unreal.NiagaraBakerFunctionLibrary.capture_niagara_to_static_mesh(
                component,
                static_mesh,
                readback_params,
            )
        unreal.EditorAssetLibrary.save_loaded_asset(static_mesh, only_if_is_dirty=False)
        attempt.update(
            {
                "target_asset_exists": asset_exists(TARGET_BAKER_MESH_PATH),
                "asset_class": object_class_name(load_asset(TARGET_BAKER_MESH_PATH)),
                "status": "capture_requested",
                "evidence_level": "cache_capture_attempted",
                "actor_label": ACTOR_LABEL,
                "component_path": object_path(component),
                "notes": [
                    "Baker readback is queued; NullRHI or sprite-only systems can still leave the StaticMesh without useful geometry."
                ],
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(TARGET_BAKER_MESH_PATH),
                "asset_class": object_class_name(load_asset(TARGET_BAKER_MESH_PATH)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "actor_label": ACTOR_LABEL,
                "component_path": object_path(component),
                "error": error_text(exc),
            }
        )
    return attempt


def highest_evidence_level(attempts: list[dict[str, Any]]) -> str:
    priority = {
        "populated_cache_frames": 8,
        "cache_capture_attempted": 7,
        "simulation_advanced": 6,
        "preview_world_asset": 5,
        "project_niagara_system": 4,
        "engine_template_loaded": 3,
        "api_call_failed": 1,
        "precondition_missing": 0,
    }
    return max(attempts, key=lambda item: priority[item["evidence_level"]])["evidence_level"]


def build_summary(attempts: list[dict[str, Any]]) -> dict[str, Any]:
    component_spawned = any(
        attempt["capability"] == "template_component_spawn_and_tick"
        and attempt["status"] in {"spawned_component", "advanced_simulation"}
        for attempt in attempts
    )
    cache_attempt = next(
        (attempt for attempt in attempts if attempt["capability"] == "template_sim_cache_populate_attempt"),
        None,
    )
    return {
        "total_attempts": len(attempts),
        "derived_asset_exists": asset_exists(DERIVED_SYSTEM_PATH),
        "component_spawned": component_spawned,
        "cache_frame_count": cache_attempt["frame_count_after"] if cache_attempt else None,
        "failed_attempts": sum(1 for attempt in attempts if attempt["status"] == "failed_with_error"),
        "skipped_attempts": sum(1 for attempt in attempts if attempt["status"].startswith("skipped_")),
        "highest_evidence_level": highest_evidence_level(attempts),
        "limitations": [
            "This report tests a local copy of Epic engine/plugin Niagara template content.",
            "It does not prove project-owned toon FX authoring, final art quality, Sequencer binding, or MRQ render output.",
        ],
    }


def main() -> None:
    plan = load_plan()
    load_attempt, template_asset, template_path = load_first_template()
    duplicate_attempt, derived_system = duplicate_template_to_project(template_asset, template_path)
    world, world_attempt = ensure_preview_world()
    spawn_attempt, _actor, component = spawn_niagara_component(world["exists"], derived_system)
    sim_cache_attempt = attempt_sim_cache_capture(component)
    baker_attempt = attempt_flipbook_static_mesh_capture(component)
    attempts = [load_attempt, duplicate_attempt, world_attempt, spawn_attempt, sim_cache_attempt, baker_attempt]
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
        "mode": "niagara_template_source_report",
        "plan_trace_id": plan["trace_id"],
        "template_source": {
            "candidate_asset_paths": ENGINE_TEMPLATE_CANDIDATES,
            "selected_asset_path": template_path,
            "selected_asset_class": object_class_name(template_asset),
            "selected_asset_exists": template_asset is not None,
            "derived_asset_path": DERIVED_SYSTEM_PATH,
            "derived_asset_class": object_class_name(load_asset(DERIVED_SYSTEM_PATH)),
            "derived_asset_exists": asset_exists(DERIVED_SYSTEM_PATH),
            "status": (
                "duplicated_to_project"
                if duplicate_attempt["status"] == "duplicated_to_project"
                else "loaded_existing"
                if duplicate_attempt["status"] == "loaded_existing"
                else "loaded"
                if template_asset is not None
                else "failed"
            ),
            "license_boundary": "Epic engine/plugin template content is allowed only as local evidence/reference here; re-author project-owned toon FX before treating it as an Amara primitive.",
            "error": duplicate_attempt["error"] or load_attempt["error"],
        },
        "source_assets": [
            source_asset_report(template_path or "", "engine_or_plugin_template_source"),
            source_asset_report(DERIVED_SYSTEM_PATH, "project_local_template_derived_niagara_system"),
            source_asset_report(TARGET_SIM_CACHE_PATH, "target_template_derived_sim_cache_asset"),
        ],
        "attempts": attempts,
        "summary": build_summary(attempts),
        "paths": {
            "report_output": str(path),
            "amara_toon_mount": "/Game/Amara/Toon",
            "preview_world": PREVIEW_WORLD_PATH,
            "target_content_dir": TARGET_DIR,
        },
        "remaining_gates": [
            "replace_template_source_with_project_owned_toon_emitter_graph",
            "verify_positive_sim_cache_frames_or_record_template_capture_blocker",
            "verify_baker_static_mesh_or_texture_contains readable geometry/pixels",
            "bind template-derived source or cache into Sequencer as a controlled reference",
            "render_mrq_acceptance_preview_and_hash_outputs",
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon Niagara template source report wrote {path}")


main()
