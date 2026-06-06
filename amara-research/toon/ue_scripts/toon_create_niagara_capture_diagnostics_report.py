"""Diagnose Niagara Sim Cache capture failure boundaries.

This S8 probe keeps S6/S7 intact and focuses on lifecycle/capture-mode
evidence: component state, forced solo/manual ticking, debug create params, and
multi-frame manual-advance capture.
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
    "D:/workspace/ue5-niagara/amara-research/toon/ue_niagara_capture_diagnostics.latest.json"
)

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_VFXCaptureDiagnosticsProbe"
NIAGARA_DIR = "/Game/Amara/Toon/FX/Niagara"
TARGET_DIR = "/Game/Amara/Toon/FX/CacheBake"
SOURCE_SYSTEM_PATH = f"{NIAGARA_DIR}/NS_SwordSlashArc_TemplateDerived"
TARGET_DEFAULT_CACHE_PATH = f"{TARGET_DIR}/NSC_SwordSlashArc_DiagImmediate"
TARGET_DEBUG_CACHE_PATH = f"{TARGET_DIR}/NSC_SwordSlashArc_DiagDebug"
TARGET_MULTIFRAME_CACHE_PATH = f"{TARGET_DIR}/NSC_SwordSlashArc_DiagMultiFrame"
ACTOR_LABEL = "Amara_Toon_S8_CaptureDiagnosticsProbe"


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NIAGARA_CAPTURE_DIAGNOSTICS_OUTPUT", str(DEFAULT_OUTPUT)))


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def asset_path_variants(asset_path: str) -> list[str]:
    if not asset_path:
        return []
    variants = [asset_path]
    leaf = asset_path.rsplit("/", 1)[-1]
    if "." not in leaf:
        variants.append(f"{asset_path}.{leaf}")
    return variants


def load_asset(asset_path: str):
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


def asset_exists(asset_path: str) -> bool:
    return bool(asset_path and load_asset(asset_path) is not None)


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
        "frame_count_before": None,
        "frame_count_after": None,
        "cache_valid": None,
        "return_type": None,
        "error": None,
        "notes": [],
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


def ensure_sim_cache(asset_path: str):
    ensure_directory(TARGET_DIR)
    existing = load_asset(asset_path)
    if existing is not None:
        return existing
    if not class_exists("NiagaraSimCacheFactoryNew"):
        return None
    directory, asset_name = asset_path.rsplit("/", 1)
    cache = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        directory,
        unreal.NiagaraSimCache,
        unreal.NiagaraSimCacheFactoryNew(),
    )
    if cache is not None:
        unreal.EditorAssetLibrary.save_loaded_asset(cache, only_if_is_dirty=False)
    return cache


def ensure_preview_world() -> tuple[dict[str, Any], dict[str, Any]]:
    attempt = base_attempt(
        "capture_diag_001_world",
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
    world = {"asset_path": PREVIEW_WORLD_PATH, "exists": asset_exists(PREVIEW_WORLD_PATH), "status": "failed"}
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
        world.update({"exists": asset_exists(PREVIEW_WORLD_PATH), "status": status})
        attempt.update(
            {
                "target_asset_exists": world["exists"],
                "asset_class": object_class_name(load_asset(PREVIEW_WORLD_PATH)),
                "status": status if status in {"created", "loaded_existing"} else "failed_with_error",
                "evidence_level": "preview_world_asset" if world["exists"] else "api_call_failed",
                "error": None if world["exists"] else "Could not create/load preview world.",
            }
        )
    except Exception as exc:
        world.update({"exists": asset_exists(PREVIEW_WORLD_PATH), "status": "failed_with_error"})
        attempt.update(
            {
                "target_asset_exists": world["exists"],
                "asset_class": object_class_name(load_asset(PREVIEW_WORLD_PATH)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "error": error_text(exc),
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


def spawn_component(world_ok: bool, system) -> tuple[dict[str, Any], Any]:
    attempt = base_attempt(
        "capture_diag_002_spawn",
        "component_spawn_and_set_asset",
        SOURCE_SYSTEM_PATH,
        PREVIEW_WORLD_PATH,
        [
            "unreal.EditorLevelLibrary.spawn_actor_from_class",
            "unreal.NiagaraActor",
            "NiagaraComponent.set_asset",
        ],
    )
    if not world_ok:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": "Preview world was not loaded.",
            }
        )
        return attempt, None
    if system is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": f"Source NiagaraSystem missing: {SOURCE_SYSTEM_PATH}",
            }
        )
        return attempt, None
    try:
        destroy_existing_probe_actor()
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.NiagaraActor,
            unreal.Vector(0.0, 0.0, 128.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        actor.set_actor_label(ACTOR_LABEL)
        component = actor.get_niagara_component() if hasattr(actor, "get_niagara_component") else None
        if component is None and hasattr(actor, "get_component_by_class"):
            component = actor.get_component_by_class(unreal.NiagaraComponent)
        if component is None:
            raise RuntimeError("Could not resolve NiagaraComponent from NiagaraActor.")
        component.set_asset(system)
        attempt.update(
            {
                "status": "spawned_component",
                "evidence_level": "simulation_advanced",
                "asset_class": object_class_name(component),
                "target_asset_exists": asset_exists(PREVIEW_WORLD_PATH),
                "error": None,
            }
        )
        return attempt, component
    except Exception as exc:
        attempt.update({"status": "failed_with_error", "error": error_text(exc)})
        return attempt, None


def enum_names(enum_name: str) -> list[str]:
    if not hasattr(unreal, enum_name):
        return []
    enum_obj = getattr(unreal, enum_name)
    return sorted(name for name in dir(enum_obj) if name.isupper())


def enum_value(enum_name: str, preferred_names: list[str]):
    if not hasattr(unreal, enum_name):
        return None
    enum_obj = getattr(unreal, enum_name)
    for name in preferred_names:
        if hasattr(enum_obj, name):
            return getattr(enum_obj, name)
    return None


def safe_call(obj, method: str, *args):
    if obj is None or not hasattr(obj, method):
        return False, None, f"{method} is not exposed."
    try:
        value = getattr(obj, method)(*args)
        return True, value, None
    except Exception as exc:
        return False, None, error_text(exc)


def safe_get(obj, method: str):
    ok, value, error = safe_call(obj, method)
    if not ok:
        return {"ok": False, "value": None, "error": error}
    return {"ok": True, "value": str(value), "error": None}


def component_snapshot(component, label: str) -> dict[str, Any]:
    if component is None:
        return {"label": label, "component": None}
    return {
        "label": label,
        "component_path": object_path(component),
        "asset_path": object_path(component.get_asset()) if hasattr(component, "get_asset") else None,
        "is_active": bool(component.is_active()) if hasattr(component, "is_active") else None,
        "is_registered": bool(component.is_registered()) if hasattr(component, "is_registered") else None,
        "is_component_tick_enabled": bool(component.is_component_tick_enabled()) if hasattr(component, "is_component_tick_enabled") else None,
        "execution_state": safe_get(component, "get_execution_state"),
        "requested_execution_state": safe_get(component, "get_requested_execution_state"),
        "max_sim_time": safe_get(component, "get_max_sim_time"),
        "force_solo": safe_get(component, "get_force_solo"),
        "tick_behavior": safe_get(component, "get_tick_behavior"),
        "age_update_mode": safe_get(component, "get_age_update_mode"),
        "desired_age": safe_get(component, "get_desired_age"),
        "seek_delta": safe_get(component, "get_seek_delta"),
        "sim_cache": object_path(component.get_sim_cache()) if hasattr(component, "get_sim_cache") and component.get_sim_cache() else None,
    }


def configure_component(component, snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    attempt = base_attempt(
        "capture_diag_003_configure",
        "component_lifecycle_configure",
        SOURCE_SYSTEM_PATH,
        PREVIEW_WORLD_PATH,
        [
            "NiagaraComponent.set_force_solo",
            "NiagaraComponent.set_tick_behavior",
            "NiagaraComponent.set_age_update_mode",
            "NiagaraComponent.reinitialize_system",
            "NiagaraComponent.activate",
            "NiagaraComponent.advance_simulation",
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
    errors: list[str] = []
    try:
        snapshots.append(component_snapshot(component, "before_configure"))
        if hasattr(component, "set_editor_property"):
            for property_name, value in [("auto_activate", True), ("allow_scalability", False), ("visible", True)]:
                try:
                    component.set_editor_property(property_name, value)
                except Exception as exc:
                    errors.append(f"{property_name}: {error_text(exc)}")
        ok, _, error = safe_call(component, "set_force_solo", True)
        if not ok:
            errors.append(error or "set_force_solo failed")
        tick_value = enum_value("NiagaraTickBehavior", ["FORCE_TICK_FIRST", "FORCE_TICK_LAST", "USE_PREREQS"])
        if tick_value is not None:
            ok, _, error = safe_call(component, "set_tick_behavior", tick_value)
            if not ok:
                errors.append(error or "set_tick_behavior failed")
        age_value = enum_value("NiagaraAgeUpdateMode", ["TICK_DELTA_TIME"])
        if age_value is not None:
            ok, _, error = safe_call(component, "set_age_update_mode", age_value)
            if not ok:
                errors.append(error or "set_age_update_mode failed")
        safe_call(component, "clear_sim_cache", True)
        safe_call(component, "reinitialize_system")
        snapshots.append(component_snapshot(component, "after_reinitialize"))
        safe_call(component, "activate", True)
        snapshots.append(component_snapshot(component, "after_activate_before_advance"))
        ok, _, error = safe_call(component, "advance_simulation", 1, 1.0 / 24.0)
        if not ok:
            errors.append(error or "advance_simulation failed")
        snapshots.append(component_snapshot(component, "after_advance_one"))
        attempt.update(
            {
                "status": "configured",
                "evidence_level": "component_configured",
                "target_asset_exists": asset_exists(PREVIEW_WORLD_PATH),
                "asset_class": object_class_name(component),
                "error": "; ".join(errors) if errors else None,
                "notes": ["Lifecycle configuration is diagnostic, not a project-owned FX authoring step."],
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "target_asset_exists": asset_exists(PREVIEW_WORLD_PATH),
                "asset_class": object_class_name(component),
                "error": error_text(exc),
            }
        )
    return attempt


def state_attempt(snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    attempt = base_attempt(
        "capture_diag_004_state",
        "component_state_snapshot",
        SOURCE_SYSTEM_PATH,
        PREVIEW_WORLD_PATH,
        [
            "NiagaraComponent.is_active",
            "NiagaraComponent.get_force_solo",
            "NiagaraComponent.get_tick_behavior",
            "NiagaraComponent.get_age_update_mode",
            "NiagaraComponent.get_sim_cache",
        ],
    )
    attempt.update(
        {
            "status": "state_recorded" if snapshots else "skipped_precondition_missing",
            "evidence_level": "component_state_diagnosed" if snapshots else "precondition_missing",
            "target_asset_exists": asset_exists(PREVIEW_WORLD_PATH),
            "asset_class": "NiagaraComponent" if snapshots else None,
            "error": None if snapshots else "No component snapshots were recorded.",
            "notes": [f"state_snapshots={len(snapshots)}"],
        }
    )
    return attempt


def create_params(debug: bool):
    params = unreal.NiagaraSimCacheCreateParameters()
    if debug:
        try:
            params.set_editor_property("include_debug_data", True)
        except Exception:
            try:
                params.include_debug_data = True
            except Exception:
                pass
    return params


def parse_capture_result(result) -> tuple[bool, Any, str]:
    if isinstance(result, tuple):
        success = bool(result[0]) if result else False
        out_cache = result[1] if len(result) > 1 else None
        return success, out_cache, "tuple"
    return bool(result), None, type(result).__name__


def attempt_immediate_capture(
    operation_id: str,
    capability: str,
    component,
    cache_path: str,
    debug_params: bool,
) -> dict[str, Any]:
    attempt = base_attempt(
        operation_id,
        capability,
        SOURCE_SYSTEM_PATH,
        cache_path,
        [
            "unreal.NiagaraSimCacheFunctionLibrary.capture_niagara_sim_cache_immediate",
            "unreal.NiagaraSimCacheCreateParameters",
        ],
    )
    cache = ensure_sim_cache(cache_path)
    attempt["target_asset_exists"] = asset_exists(cache_path)
    attempt["asset_class"] = object_class_name(cache)
    attempt["frame_count_before"] = frame_count(cache)
    attempt["cache_valid"] = cache_valid(cache)
    if component is None or cache is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": "NiagaraComponent or NiagaraSimCache is missing.",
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
        safe_call(component, "activate", True)
        safe_call(component, "advance_simulation", 1, 1.0 / 24.0)
        result = unreal.NiagaraSimCacheFunctionLibrary.capture_niagara_sim_cache_immediate(
            cache,
            create_params(debug_params),
            component,
            True,
            1.0 / 24.0,
        )
        success, out_cache, return_type = parse_capture_result(result)
        final_cache = out_cache or cache
        if final_cache is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(final_cache, only_if_is_dirty=False)
        after = frame_count(final_cache)
        valid = cache_valid(final_cache)
        captured = success and (after or 0) > 0
        attempt.update(
            {
                "target_asset_exists": asset_exists(cache_path),
                "asset_class": object_class_name(final_cache),
                "status": "captured_frames" if captured else "capture_returned_false",
                "evidence_level": "populated_cache_frames" if captured else "cache_capture_attempted",
                "frame_count_after": after,
                "cache_valid": valid,
                "return_type": return_type,
                "error": None if captured else "Immediate capture returned false or no captured frames.",
                "notes": ["debug_create_parameters=True" if debug_params else "debug_create_parameters=False"],
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(cache_path),
                "asset_class": object_class_name(load_asset(cache_path)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "frame_count_after": frame_count(load_asset(cache_path)),
                "cache_valid": cache_valid(load_asset(cache_path)),
                "return_type": None,
                "error": error_text(exc),
            }
        )
    return attempt


def attempt_multiframe_capture(component, cache_path: str) -> dict[str, Any]:
    attempt = base_attempt(
        "capture_diag_007_multiframe",
        "multiframe_manual_advance_capture_attempt",
        SOURCE_SYSTEM_PATH,
        cache_path,
        [
            "unreal.NiagaraSimCacheFunctionLibrary.capture_niagara_sim_cache_multi_frame",
            "UAsyncNiagaraCaptureSimCache.activate",
        ],
    )
    cache = ensure_sim_cache(cache_path)
    attempt["target_asset_exists"] = asset_exists(cache_path)
    attempt["asset_class"] = object_class_name(cache)
    attempt["frame_count_before"] = frame_count(cache)
    attempt["cache_valid"] = cache_valid(cache)
    if component is None or cache is None:
        attempt.update(
            {
                "status": "skipped_precondition_missing",
                "evidence_level": "precondition_missing",
                "error": "NiagaraComponent or NiagaraSimCache is missing.",
            }
        )
        return attempt
    if not method_exists("NiagaraSimCacheFunctionLibrary", "capture_niagara_sim_cache_multi_frame"):
        attempt.update(
            {
                "status": "skipped_api_missing",
                "evidence_level": "precondition_missing",
                "error": "capture_niagara_sim_cache_multi_frame is not exposed.",
            }
        )
        return attempt
    try:
        safe_call(component, "clear_sim_cache", True)
        safe_call(component, "reinitialize_system")
        safe_call(component, "activate", True)
        async_action = unreal.NiagaraSimCacheFunctionLibrary.capture_niagara_sim_cache_multi_frame(
            cache,
            create_params(True),
            component,
            16,
            1,
            True,
            1.0 / 24.0,
        )
        return_type = type(async_action).__name__
        if async_action is not None and hasattr(async_action, "activate"):
            async_action.activate()
        if cache is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(cache, only_if_is_dirty=False)
        after = frame_count(cache)
        valid = cache_valid(cache)
        captured = (after or 0) > 0
        attempt.update(
            {
                "target_asset_exists": asset_exists(cache_path),
                "asset_class": object_class_name(cache),
                "status": "captured_frames" if captured else "async_capture_started",
                "evidence_level": "populated_cache_frames" if captured else "multiframe_capture_attempted",
                "frame_count_after": after,
                "cache_valid": valid,
                "return_type": return_type,
                "error": None if captured else "Multi-frame capture started but produced no frames synchronously.",
                "notes": ["manual_advance=True", "num_frames=16", "capture_rate=1"],
            }
        )
    except Exception as exc:
        attempt.update(
            {
                "target_asset_exists": asset_exists(cache_path),
                "asset_class": object_class_name(load_asset(cache_path)),
                "status": "failed_with_error",
                "evidence_level": "api_call_failed",
                "frame_count_after": frame_count(load_asset(cache_path)),
                "cache_valid": cache_valid(load_asset(cache_path)),
                "return_type": None,
                "error": error_text(exc),
            }
        )
    return attempt


def capture_methods() -> dict[str, bool]:
    return {
        name: method_exists("NiagaraSimCacheFunctionLibrary", name)
        for name in [
            "capture_niagara_sim_cache_immediate",
            "capture_niagara_sim_cache_multi_frame",
            "capture_niagara_sim_cache_until_complete",
            "capture_niagara_sim_cache",
            "create_niagara_sim_cache",
        ]
    }


def component_methods() -> dict[str, bool]:
    if not class_exists("NiagaraComponent"):
        return {}
    cls = unreal.NiagaraComponent
    return {
        name: hasattr(cls, name)
        for name in [
            "activate",
            "reinitialize_system",
            "reset_system",
            "advance_simulation",
            "advance_simulation_by_time",
            "is_registered",
            "get_execution_state",
            "get_requested_execution_state",
            "set_force_solo",
            "get_force_solo",
            "set_tick_behavior",
            "get_tick_behavior",
            "set_age_update_mode",
            "get_age_update_mode",
            "clear_sim_cache",
            "get_sim_cache",
        ]
    }


def component_properties() -> dict[str, bool]:
    if not class_exists("NiagaraComponent"):
        return {}
    cls = unreal.NiagaraComponent
    return {
        name: hasattr(cls, name)
        for name in ["auto_activate", "allow_scalability", "visible", "asset"]
    }


def highest_evidence_level(attempts: list[dict[str, Any]]) -> str:
    priority = {
        "populated_cache_frames": 9,
        "multiframe_capture_attempted": 8,
        "cache_capture_attempted": 7,
        "component_state_diagnosed": 6,
        "component_configured": 5,
        "simulation_advanced": 4,
        "preview_world_asset": 3,
        "api_call_failed": 1,
        "precondition_missing": 0,
    }
    return max(attempts, key=lambda item: priority[item["evidence_level"]])["evidence_level"]


def build_summary(attempts: list[dict[str, Any]], snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    cache_frame_counts = [
        attempt["frame_count_after"]
        for attempt in attempts
        if attempt["frame_count_after"] is not None
    ]
    last_snapshot = snapshots[-1] if snapshots else {}
    active = last_snapshot.get("is_active") if isinstance(last_snapshot, dict) else None
    max_frames = max(cache_frame_counts) if cache_frame_counts else None
    return {
        "total_attempts": len(attempts),
        "component_spawned": any(attempt["capability"] == "component_spawn_and_set_asset" and attempt["status"] == "spawned_component" for attempt in attempts),
        "component_active_after_configure": active if isinstance(active, bool) else None,
        "max_cache_frame_count": max_frames,
        "populated_cache_attempts": sum(1 for attempt in attempts if attempt["evidence_level"] == "populated_cache_frames"),
        "failed_attempts": sum(1 for attempt in attempts if attempt["status"] == "failed_with_error"),
        "skipped_attempts": sum(1 for attempt in attempts if attempt["status"].startswith("skipped_")),
        "highest_evidence_level": highest_evidence_level(attempts),
        "blocker": None if (max_frames or 0) > 0 else "component lifecycle and multi-frame manual-advance capture were attempted, but Sim Cache frame count remained 0.",
    }


def main() -> None:
    plan = load_plan()
    source_system = load_asset(SOURCE_SYSTEM_PATH)
    snapshots: list[dict[str, Any]] = []
    world, world_attempt = ensure_preview_world()
    spawn_attempt, component = spawn_component(world["exists"], source_system)
    configure_attempt = configure_component(component, snapshots)
    state_record_attempt = state_attempt(snapshots)
    immediate_default_attempt = attempt_immediate_capture(
        "capture_diag_005_immediate_default",
        "immediate_default_capture_attempt",
        component,
        TARGET_DEFAULT_CACHE_PATH,
        False,
    )
    immediate_debug_attempt = attempt_immediate_capture(
        "capture_diag_006_immediate_debug",
        "immediate_debug_capture_attempt",
        component,
        TARGET_DEBUG_CACHE_PATH,
        True,
    )
    multiframe_attempt = attempt_multiframe_capture(component, TARGET_MULTIFRAME_CACHE_PATH)
    attempts = [
        world_attempt,
        spawn_attempt,
        configure_attempt,
        state_record_attempt,
        immediate_default_attempt,
        immediate_debug_attempt,
        multiframe_attempt,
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
        "mode": "niagara_capture_diagnostics_report",
        "plan_trace_id": plan["trace_id"],
        "source_system_path": SOURCE_SYSTEM_PATH,
        "target_paths": {
            "preview_world": PREVIEW_WORLD_PATH,
            "default_sim_cache": TARGET_DEFAULT_CACHE_PATH,
            "debug_sim_cache": TARGET_DEBUG_CACHE_PATH,
            "multiframe_sim_cache": TARGET_MULTIFRAME_CACHE_PATH,
        },
        "diagnostics": {
            "component_methods": component_methods(),
            "component_properties": component_properties(),
            "capture_function_methods": capture_methods(),
            "enum_surfaces": {
                "NiagaraTickBehavior": enum_names("NiagaraTickBehavior"),
                "NiagaraAgeUpdateMode": enum_names("NiagaraAgeUpdateMode"),
            },
            "state_snapshots": snapshots,
        },
        "attempts": attempts,
        "summary": build_summary(attempts, snapshots),
        "remaining_gates": [
            "verify whether non-nullrhi interactive/editor tick produces system simulation data",
            "author project-owned CPU Niagara emitter instead of template-derived system",
            "validate positive Sim Cache frames before MRQ reproducibility claims",
            "bind captured cache or structured blocker into Sequencer/MRQ manifest",
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon Niagara capture diagnostics report wrote {path}")


main()
