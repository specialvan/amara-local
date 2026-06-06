"""Create a preview-world Niagara component and attempt cache/bake capture.

This script is the next gate after asset-shell creation. It creates or loads a
project-local preview level, spawns a NiagaraActor with a placeholder system,
advances the component, and records Sim Cache / Baker capture outcomes. Empty
placeholder systems and NullRHI can legitimately produce structured failures.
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
    "D:/workspace/ue5-niagara/amara-research/toon/ue_vfx_preview_capture.latest.json"
)
PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_VFXCaptureProbe"
TARGET_DIR = "/Game/Amara/Toon/FX/CacheBake"
SOURCE_SYSTEM_PATH = "/Game/Amara/Toon/FX/Niagara/NS_SwordSlashArc_Placeholder"
TARGET_SIM_CACHE_PATH = f"{TARGET_DIR}/NSC_SwordSlashArc_Probe"
TARGET_BAKER_MESH_PATH = f"{TARGET_DIR}/SM_SwordSlashArc_BakerProbe"
ACTOR_LABEL = "Amara_Toon_S6_NiagaraCaptureProbe"


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_VFX_PREVIEW_CAPTURE_OUTPUT", str(DEFAULT_OUTPUT)))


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


def ensure_preview_world() -> tuple[dict[str, Any], dict[str, Any]]:
    attempt = base_attempt(
        "preview_capture_001_world",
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
            status = "loaded_existing" if loaded else "failed"
        else:
            created = unreal.EditorLevelLibrary.new_level(PREVIEW_WORLD_PATH)
            if created:
                unreal.EditorLevelLibrary.save_current_level()
            status = "created" if created and asset_exists(PREVIEW_WORLD_PATH) else "failed"
        actors = unreal.EditorLevelLibrary.get_all_level_actors()
        world.update(
            {
                "exists": asset_exists(PREVIEW_WORLD_PATH),
                "status": status,
                "actor_count_after_setup": len(actors),
                "error": None if status != "failed" else "EditorLevelLibrary could not create/load level.",
            }
        )
        attempt.update(
            {
                "target_asset_exists": world["exists"],
                "asset_class": object_class_name(load_asset(PREVIEW_WORLD_PATH)),
                "status": status,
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
            component.advance_simulation(8, 1.0 / 24.0)
            used.append("NiagaraComponent.advance_simulation")
            return "advanced_simulation", used, None
        if hasattr(component, "advance_simulation_by_time"):
            component.advance_simulation_by_time(8.0 / 24.0, 24.0)
            used.append("NiagaraComponent.advance_simulation_by_time")
            return "advanced_simulation", used, None
        return "spawned_component", used, "No advance_simulation method was callable."
    except Exception as exc:
        return "spawned_component", used, error_text(exc)


def spawn_niagara_component(world_ok: bool) -> tuple[dict[str, Any], Any, Any]:
    attempt = base_attempt(
        "preview_capture_002_spawn_tick",
        "niagara_component_spawn_and_tick",
        SOURCE_SYSTEM_PATH,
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
    system = load_asset(SOURCE_SYSTEM_PATH)
    if system is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": f"Source NiagaraSystem does not exist: {SOURCE_SYSTEM_PATH}",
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
                "evidence_level": "simulation_advanced" if tick_status == "advanced_simulation" else "component_spawned",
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


def parse_capture_result(result) -> tuple[bool, Any]:
    if isinstance(result, tuple):
        success = bool(result[0]) if result else False
        out_cache = result[1] if len(result) > 1 else None
        return success, out_cache
    return bool(result), None


def attempt_sim_cache_capture(component) -> dict[str, Any]:
    attempt = base_attempt(
        "preview_capture_003_sim_cache_immediate",
        "niagara_sim_cache_populate_attempt",
        SOURCE_SYSTEM_PATH,
        TARGET_SIM_CACHE_PATH,
        [
            "unreal.NiagaraSimCacheFunctionLibrary.capture_niagara_sim_cache_immediate",
            "unreal.NiagaraSimCacheCreateParameters",
            "NiagaraComponent.advance_simulation",
        ],
    )
    cache = load_asset(TARGET_SIM_CACHE_PATH)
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
        attempt.update(
            {
                "target_asset_exists": asset_exists(TARGET_SIM_CACHE_PATH),
                "asset_class": object_class_name(final_cache),
                "status": "captured_frames" if success and (after or 0) > 0 else "capture_returned_false",
                "evidence_level": "populated_cache_frames" if success and (after or 0) > 0 else "cache_capture_attempted",
                "actor_label": ACTOR_LABEL,
                "component_path": object_path(component),
                "frame_count_after": after,
                "cache_valid": valid,
                "error": None if success else "capture_niagara_sim_cache_immediate returned false or no captured frames.",
                "notes": [
                    "A placeholder NiagaraSystem may be empty, so a false capture result is still useful precondition evidence."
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
    factory = unreal.NiagaraBakerStaticMeshFactoryNew()
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        directory,
        unreal.StaticMesh,
        factory,
    )
    if asset is not None:
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    return asset


def attempt_flipbook_static_mesh_capture(component) -> dict[str, Any]:
    attempt = base_attempt(
        "preview_capture_004_baker_static_mesh",
        "niagara_flipbook_capture_attempt",
        SOURCE_SYSTEM_PATH,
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
                    "Baker readback is queued; NullRHI and empty placeholder systems can leave the StaticMesh with no useful geometry."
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
        "populated_cache_frames": 6,
        "cache_capture_attempted": 5,
        "simulation_advanced": 4,
        "component_spawned": 3,
        "preview_world_asset": 2,
        "api_call_failed": 1,
        "precondition_missing": 0,
    }
    return max(attempts, key=lambda item: priority[item["evidence_level"]])["evidence_level"]


def build_summary(world: dict[str, Any], attempts: list[dict[str, Any]]) -> dict[str, Any]:
    component_spawned = any(
        attempt["capability"] == "niagara_component_spawn_and_tick"
        and attempt["status"] in {"spawned_component", "advanced_simulation"}
        for attempt in attempts
    )
    cache_attempt = next(
        (attempt for attempt in attempts if attempt["capability"] == "niagara_sim_cache_populate_attempt"),
        None,
    )
    return {
        "total_attempts": len(attempts),
        "preview_world_exists": bool(world["exists"]),
        "component_spawned": component_spawned,
        "cache_frame_count": cache_attempt["frame_count_after"] if cache_attempt else None,
        "failed_attempts": sum(1 for attempt in attempts if attempt["status"] == "failed_with_error"),
        "skipped_attempts": sum(1 for attempt in attempts if attempt["status"].startswith("skipped_")),
        "highest_evidence_level": highest_evidence_level(attempts),
        "limitations": [
            "This report proves preview-world/component/capture API behavior only.",
            "It does not prove final authored Niagara visuals, usable flipbook texture output, Sequencer binding, or MRQ render output.",
        ],
    }


def main() -> None:
    plan = load_plan()
    world, world_attempt = ensure_preview_world()
    spawn_attempt, _actor, component = spawn_niagara_component(world["exists"])
    sim_cache_attempt = attempt_sim_cache_capture(component)
    baker_attempt = attempt_flipbook_static_mesh_capture(component)
    attempts = [world_attempt, spawn_attempt, sim_cache_attempt, baker_attempt]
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
        "mode": "vfx_preview_capture_report",
        "plan_trace_id": plan["trace_id"],
        "preview_world": world,
        "source_assets": [
            source_asset_report(SOURCE_SYSTEM_PATH, "placeholder_niagara_system_for_preview_capture"),
            source_asset_report(TARGET_SIM_CACHE_PATH, "target_sim_cache_asset_shell"),
        ],
        "attempts": attempts,
        "summary": build_summary(world, attempts),
        "paths": {
            "report_output": str(path),
            "amara_toon_mount": "/Game/Amara/Toon",
            "preview_world": PREVIEW_WORLD_PATH,
            "target_content_dir": TARGET_DIR,
        },
        "remaining_gates": [
            "author_visible_emitters_on_source_system",
            "rerun_sim_cache_capture_until_frame_count_positive",
            "verify_baker_static_mesh_or_texture_contains readable geometry/pixels",
            "bind preview actor/cache/bake assets into Sequencer",
            "render_mrq_acceptance_preview_and_hash_outputs",
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon VFX preview capture report wrote {path}")


main()
