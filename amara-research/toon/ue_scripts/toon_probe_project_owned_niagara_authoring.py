"""Probe project-owned Niagara authoring from Unreal Python.

This is intentionally narrow. It checks whether UE Python can create a
project-owned NiagaraEmitter asset and then connect that emitter into a
project-owned NiagaraSystem. It records the exact API surface or blocker rather
than treating template-derived systems as project-owned authoring.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_niagara_project_owned_authoring.latest.json")

ASSET_DIR = "/Game/Amara/Toon/FX/NiagaraAuthoring"
EMITTER_NAME = "NE_SwordSlashArc_ProjectOwnedProbe"
SYSTEM_NAME = "NS_SwordSlashArc_ProjectOwnedAuthoringProbe"
EMITTER_PATH = f"{ASSET_DIR}/{EMITTER_NAME}"
SYSTEM_PATH = f"{ASSET_DIR}/{SYSTEM_NAME}"

TARGET_CLASSES = [
    "NiagaraEmitterFactoryNew",
    "NiagaraEmitter",
    "NiagaraSystemFactoryNew",
    "NiagaraSystem",
    "NiagaraSpriteRendererProperties",
    "NiagaraEditorUtilities",
    "NiagaraSystemViewModel",
    "VersionedNiagaraEmitter",
    "VersionedNiagaraEmitterBase",
    "NiagaraAssetBuilder",
    "NiagaraSystemAssetBuilder",
]

NAMESPACE_TERMS = [
    "EmitterFactory",
    "VersionedNiagaraEmitter",
    "NiagaraEditor",
    "AssetBuilder",
    "SpriteRenderer",
    "RendererProperties",
    "AddEmitter",
]

SYSTEM_METHODS = [
    "get_num_emitters",
    "get_emitter_handle",
    "get_emitter_handles",
    "add_emitter_handle",
    "add_emitter_handle_direct",
    "request_compile",
    "wait_for_compilation_complete",
    "is_ready_to_run",
]

EMITTER_METHODS = [
    "get_exposed_version",
    "get_latest_emitter_data",
    "is_ready_to_run",
    "set_unique_emitter_name",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NIAGARA_PROJECT_AUTHORING_OUTPUT", str(DEFAULT_OUTPUT)))


def public_names(obj: Any, limit: int = 220) -> list[str]:
    return sorted(name for name in dir(obj) if not name.startswith("_"))[:limit]


def class_info(name: str) -> dict[str, Any]:
    exists = hasattr(unreal, name)
    info: dict[str, Any] = {"exists": exists, "methods": [], "properties": []}
    if exists:
        cls = getattr(unreal, name)
        names = public_names(cls)
        info["methods"] = [
            item for item in names if callable(getattr(cls, item, None))
        ][:200]
        info["properties"] = [
            item for item in names if not callable(getattr(cls, item, None))
        ][:200]
    return info


def namespace_matches(term: str) -> list[str]:
    lower = term.lower()
    return sorted(name for name in dir(unreal) if lower in name.lower())[:120]


def method_presence(obj: Any, methods: list[str]) -> dict[str, bool]:
    return {method: hasattr(obj, method) for method in methods}


def safe_get_num_emitters(system: Any) -> int | None:
    if system is None:
        return None
    if hasattr(system, "get_num_emitters"):
        try:
            return int(system.get_num_emitters())
        except Exception:
            return None
    try:
        handles = system.get_editor_property("emitter_handles")
        return len(handles)
    except Exception:
        return None


def safe_asset_class(asset: Any) -> str | None:
    if asset is None:
        return None
    try:
        return asset.get_class().get_name()
    except Exception:
        return type(asset).__name__


def safe_editor_property_summary(obj: Any, property_name: str) -> dict[str, Any]:
    if obj is None:
        return {"available": False, "error": "object is None"}
    try:
        value = obj.get_editor_property(property_name)
    except Exception as exc:
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}
    summary: dict[str, Any] = {
        "available": True,
        "type": type(value).__name__,
    }
    try:
        summary["length"] = len(value)
    except Exception:
        summary["length"] = None
    if isinstance(value, (str, int, float, bool)) or value is None:
        summary["value"] = value
    elif isinstance(value, unreal.Name):
        summary["value"] = str(value)
    elif summary["length"] is not None:
        items: list[str] = []
        try:
            for item in list(value)[:12]:
                items.append(safe_asset_class(item) or type(item).__name__)
        except Exception:
            pass
        summary["item_classes"] = items
    else:
        summary["repr"] = str(value)[:240]
    return summary


def important_property_summaries(obj: Any, property_names: list[str]) -> dict[str, Any]:
    return {
        property_name: safe_editor_property_summary(obj, property_name)
        for property_name in property_names
    }


def ensure_directory() -> dict[str, Any]:
    if unreal.EditorAssetLibrary.does_directory_exist(ASSET_DIR):
        return {
            "operation_id": "authoring_001_directory",
            "capability": "project_owned_asset_directory",
            "status": "loaded_existing",
            "api_surface_used": ["EditorAssetLibrary.does_directory_exist"],
            "target_asset_path": ASSET_DIR,
            "target_asset_exists": True,
            "details": {"directory": ASSET_DIR},
            "blocker": None,
        }
    created = unreal.EditorAssetLibrary.make_directory(ASSET_DIR)
    return {
        "operation_id": "authoring_001_directory",
        "capability": "project_owned_asset_directory",
        "status": "created" if created else "failed",
        "api_surface_used": ["EditorAssetLibrary.make_directory"],
        "target_asset_path": ASSET_DIR,
        "target_asset_exists": unreal.EditorAssetLibrary.does_directory_exist(ASSET_DIR),
        "details": {"directory": ASSET_DIR},
        "blocker": None if created else "EditorAssetLibrary.make_directory returned false.",
    }


def create_or_load_emitter() -> tuple[dict[str, Any], Any]:
    if not hasattr(unreal, "NiagaraEmitterFactoryNew") or not hasattr(unreal, "NiagaraEmitter"):
        return (
            {
                "operation_id": "authoring_002_emitter_asset",
                "capability": "project_owned_niagara_emitter_asset",
                "status": "skipped_api_not_exposed",
                "api_surface_used": [],
                "target_asset_path": EMITTER_PATH,
                "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(EMITTER_PATH),
                "details": {
                    "NiagaraEmitterFactoryNew": hasattr(unreal, "NiagaraEmitterFactoryNew"),
                    "NiagaraEmitter": hasattr(unreal, "NiagaraEmitter"),
                },
                "blocker": "NiagaraEmitterFactoryNew or NiagaraEmitter is not exposed to Python.",
            },
            None,
        )
    if unreal.EditorAssetLibrary.does_asset_exist(EMITTER_PATH):
        asset = unreal.EditorAssetLibrary.load_asset(EMITTER_PATH)
        status = "loaded_existing"
    else:
        factory = unreal.NiagaraEmitterFactoryNew()
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            EMITTER_NAME,
            ASSET_DIR,
            unreal.NiagaraEmitter,
            factory,
        )
        status = "created" if asset is not None else "failed"
    if asset is not None:
        try:
            unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
        except Exception:
            pass
    details: dict[str, Any] = {
        "asset_class": safe_asset_class(asset),
        "method_presence": method_presence(asset, EMITTER_METHODS) if asset else {},
        "editor_properties": important_property_summaries(
            asset,
            [
                "renderer_properties",
                "spawn_script_props",
                "update_script_props",
                "emitter_spawn_script_props",
                "emitter_update_script_props",
                "graph_source",
                "sim_target",
                "determinism",
            ],
        )
        if asset
        else {},
    }
    if asset is not None and hasattr(asset, "get_latest_emitter_data"):
        try:
            data = asset.get_latest_emitter_data()
            details["latest_emitter_data_class"] = safe_asset_class(data)
            details["latest_emitter_data_names"] = public_names(data, limit=80) if data else []
        except Exception as exc:
            details["latest_emitter_data_error"] = f"{type(exc).__name__}: {exc}"
    return (
        {
            "operation_id": "authoring_002_emitter_asset",
            "capability": "project_owned_niagara_emitter_asset",
            "status": status,
            "api_surface_used": ["NiagaraEmitterFactoryNew", "NiagaraEmitter", "AssetTools.create_asset"],
            "target_asset_path": EMITTER_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(EMITTER_PATH),
            "details": details,
            "blocker": None if asset is not None else "AssetTools.create_asset returned None.",
        },
        asset,
    )


def attempt_system_factory_with_emitter_property(emitter: Any) -> dict[str, Any]:
    details: dict[str, Any] = {
        "factory_property_attempted": "emitters_to_add_to_new_system",
        "VersionedNiagaraEmitter": hasattr(unreal, "VersionedNiagaraEmitter"),
        "VersionedNiagaraEmitterBase": hasattr(unreal, "VersionedNiagaraEmitterBase"),
    }
    if emitter is None or not hasattr(unreal, "NiagaraSystemFactoryNew"):
        return {
            "operation_id": "authoring_003_system_factory_emitter_link",
            "capability": "system_factory_emitters_to_add",
            "status": "skipped_api_not_exposed",
            "api_surface_used": [],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "Emitter asset or NiagaraSystemFactoryNew is unavailable.",
        }
    factory = unreal.NiagaraSystemFactoryNew()
    details["factory_instance_names"] = public_names(factory, limit=120)
    versioned = None
    if hasattr(unreal, "VersionedNiagaraEmitter"):
        try:
            versioned = unreal.VersionedNiagaraEmitter()
            details["versioned_constructed"] = True
        except Exception as exc:
            details["versioned_construct_error"] = f"{type(exc).__name__}: {exc}"
    if versioned is None:
        return {
            "operation_id": "authoring_003_system_factory_emitter_link",
            "capability": "system_factory_emitters_to_add",
            "status": "skipped_api_not_exposed",
            "api_surface_used": ["NiagaraSystemFactoryNew"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "FVersionedNiagaraEmitter is not constructible from Python, so the factory emitter array cannot be populated safely.",
        }
    try:
        factory.set_editor_property("emitters_to_add_to_new_system", [versioned])
        details["set_emitters_to_add_to_new_system"] = "succeeded"
        return {
            "operation_id": "authoring_003_system_factory_emitter_link",
            "capability": "system_factory_emitters_to_add",
            "status": "succeeded",
            "api_surface_used": ["NiagaraSystemFactoryNew.set_editor_property", "VersionedNiagaraEmitter"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": None,
        }
    except Exception as exc:
        details["set_emitters_to_add_to_new_system_error"] = f"{type(exc).__name__}: {exc}"
        return {
            "operation_id": "authoring_003_system_factory_emitter_link",
            "capability": "system_factory_emitters_to_add",
            "status": "failed",
            "api_surface_used": ["NiagaraSystemFactoryNew.set_editor_property"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "NiagaraSystemFactoryNew.EmittersToAddToNewSystem is not available as an editor property or was not assignable from Python.",
        }


def create_or_load_system() -> tuple[dict[str, Any], Any]:
    if not hasattr(unreal, "NiagaraSystemFactoryNew") or not hasattr(unreal, "NiagaraSystem"):
        return (
            {
                "operation_id": "authoring_004_system_asset",
                "capability": "project_owned_niagara_system_asset",
                "status": "skipped_api_not_exposed",
                "api_surface_used": [],
                "target_asset_path": SYSTEM_PATH,
                "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
                "details": {},
                "blocker": "NiagaraSystemFactoryNew or NiagaraSystem is not exposed to Python.",
            },
            None,
        )
    if unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH):
        asset = unreal.EditorAssetLibrary.load_asset(SYSTEM_PATH)
        status = "loaded_existing"
    else:
        factory = unreal.NiagaraSystemFactoryNew()
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            SYSTEM_NAME,
            ASSET_DIR,
            unreal.NiagaraSystem,
            factory,
        )
        status = "created" if asset is not None else "failed"
    if asset is not None:
        try:
            unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
        except Exception:
            pass
    details = {
        "asset_class": safe_asset_class(asset),
        "method_presence": method_presence(asset, SYSTEM_METHODS) if asset else {},
        "editor_properties": important_property_summaries(
            asset,
            ["emitter_handles", "asset_tags"],
        )
        if asset
        else {},
        "emitter_count": safe_get_num_emitters(asset),
    }
    return (
        {
            "operation_id": "authoring_004_system_asset",
            "capability": "project_owned_niagara_system_asset",
            "status": status,
            "api_surface_used": ["NiagaraSystemFactoryNew", "NiagaraSystem", "AssetTools.create_asset"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": None if asset is not None else "AssetTools.create_asset returned None.",
        },
        asset,
    )


def attempt_direct_add(system: Any, emitter: Any) -> dict[str, Any]:
    details: dict[str, Any] = {
        "system_methods": method_presence(system, SYSTEM_METHODS) if system else {},
        "emitter_methods": method_presence(emitter, EMITTER_METHODS) if emitter else {},
        "before_emitter_count": safe_get_num_emitters(system),
    }
    if system is None or emitter is None:
        return {
            "operation_id": "authoring_005_direct_add_emitter",
            "capability": "direct_add_emitter_to_system",
            "status": "skipped_api_not_exposed",
            "api_surface_used": [],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "System or emitter asset is unavailable.",
        }
    if not hasattr(system, "add_emitter_handle"):
        return {
            "operation_id": "authoring_005_direct_add_emitter",
            "capability": "direct_add_emitter_to_system",
            "status": "skipped_api_not_exposed",
            "api_surface_used": ["NiagaraSystem"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "NiagaraSystem.add_emitter_handle is not exposed to Python.",
        }
    try:
        version = emitter.get_exposed_version().version_guid
        handle = system.add_emitter_handle(emitter, unreal.Name("SwordSlashArcProjectOwned"), version)
        details["direct_add_return"] = str(handle)
        details["after_emitter_count"] = safe_get_num_emitters(system)
        unreal.EditorAssetLibrary.save_loaded_asset(system, only_if_is_dirty=False)
        return {
            "operation_id": "authoring_005_direct_add_emitter",
            "capability": "direct_add_emitter_to_system",
            "status": "succeeded",
            "api_surface_used": ["NiagaraSystem.add_emitter_handle", "NiagaraEmitter.get_exposed_version"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": None,
        }
    except Exception as exc:
        details["direct_add_error"] = f"{type(exc).__name__}: {exc}"
        details["after_emitter_count"] = safe_get_num_emitters(system)
        return {
            "operation_id": "authoring_005_direct_add_emitter",
            "capability": "direct_add_emitter_to_system",
            "status": "failed",
            "api_surface_used": ["NiagaraSystem.add_emitter_handle"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "Direct add_emitter_handle call failed from Python.",
        }


def attempt_compile_readiness(system: Any) -> dict[str, Any]:
    details: dict[str, Any] = {"before_emitter_count": safe_get_num_emitters(system)}
    if system is None:
        return {
            "operation_id": "authoring_006_compile_readiness",
            "capability": "niagara_system_compile_readiness",
            "status": "skipped_api_not_exposed",
            "api_surface_used": [],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "System asset is unavailable.",
        }
    used: list[str] = []
    try:
        if hasattr(system, "request_compile"):
            used.append("NiagaraSystem.request_compile")
            details["request_compile_return"] = system.request_compile(False)
        if hasattr(system, "wait_for_compilation_complete"):
            used.append("NiagaraSystem.wait_for_compilation_complete")
            system.wait_for_compilation_complete(False, False)
        if hasattr(system, "is_ready_to_run"):
            used.append("NiagaraSystem.is_ready_to_run")
            details["is_ready_to_run"] = bool(system.is_ready_to_run())
        details["after_emitter_count"] = safe_get_num_emitters(system)
        return {
            "operation_id": "authoring_006_compile_readiness",
            "capability": "niagara_system_compile_readiness",
            "status": "succeeded" if used else "skipped_api_not_exposed",
            "api_surface_used": used,
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": None if used else "No compile/readiness methods are exposed to Python.",
        }
    except Exception as exc:
        details["compile_readiness_error"] = f"{type(exc).__name__}: {exc}"
        return {
            "operation_id": "authoring_006_compile_readiness",
            "capability": "niagara_system_compile_readiness",
            "status": "failed",
            "api_surface_used": used,
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "Compile/readiness call failed from Python.",
        }


def api_surface(emitter: Any, system: Any) -> dict[str, Any]:
    factory_names: dict[str, list[str]] = {}
    for name in ["NiagaraEmitterFactoryNew", "NiagaraSystemFactoryNew"]:
        if hasattr(unreal, name):
            try:
                factory_names[name] = public_names(getattr(unreal, name)(), limit=180)
            except Exception as exc:
                factory_names[name] = [f"{type(exc).__name__}: {exc}"]
    return {
        "classes": {name: class_info(name) for name in TARGET_CLASSES},
        "namespace_matches": {term: namespace_matches(term) for term in NAMESPACE_TERMS},
        "factory_instance_names": factory_names,
        "object_method_presence": {
            "created_emitter": method_presence(emitter, EMITTER_METHODS) if emitter else {},
            "created_system": method_presence(system, SYSTEM_METHODS) if system else {},
        },
        "source_code_reference": {
            "emitter_factory_cpp": "Engine/Plugins/FX/Niagara/Source/NiagaraEditor/Private/NiagaraEmitterFactoryNew.cpp",
            "system_factory_cpp": "Engine/Plugins/FX/Niagara/Source/NiagaraEditor/Private/NiagaraSystemFactoryNew.cpp",
            "important_cxx_paths": [
                "UNiagaraEmitterFactoryNew::InitializeEmitter adds default modules/renderers in C++",
                "UNiagaraSystemFactoryNew::EmittersToAddToNewSystem is a non-UPROPERTY TArray in the public header",
                "FNiagaraEditorUtilities::AddEmitterToSystem is C++ editor utility surface",
            ],
        },
    }


def build_summary(attempts: list[dict[str, Any]], system: Any) -> dict[str, Any]:
    emitter_exists = unreal.EditorAssetLibrary.does_asset_exist(EMITTER_PATH)
    system_exists = unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH)
    emitter_count = safe_get_num_emitters(system)
    contains = None if emitter_count is None else emitter_count > 0
    blockers = [attempt["blocker"] for attempt in attempts if attempt["blocker"]]
    blocker_by_operation = {
        attempt["operation_id"]: attempt["blocker"]
        for attempt in attempts
        if attempt["blocker"]
    }
    if contains:
        evidence = "project_owned_system_with_emitter"
        conclusion = "Python created a project-owned Niagara emitter and a system containing at least one emitter."
        primary_blocker = None
    elif emitter_exists and system_exists:
        evidence = "project_owned_system_shell"
        conclusion = "Python created or loaded project-owned Niagara emitter and system assets, but the system has no verified emitter handle."
        primary_blocker = (
            blocker_by_operation.get("authoring_005_direct_add_emitter")
            or blocker_by_operation.get("authoring_003_system_factory_emitter_link")
            or "Emitter-to-system linking was not verified."
        )
    elif emitter_exists:
        evidence = "project_owned_emitter_asset"
        conclusion = "Python created or loaded a project-owned Niagara emitter asset, but no populated system was verified."
        primary_blocker = blockers[-1] if blockers else "System creation or linking was not verified."
    else:
        evidence = "authoring_blocked"
        conclusion = "Project-owned Niagara authoring was blocked before a reusable emitter/system asset was verified."
        primary_blocker = blockers[-1] if blockers else "No successful authoring attempt was recorded."
    return {
        "project_owned_emitter_asset_exists": emitter_exists,
        "project_owned_system_asset_exists": system_exists,
        "system_emitter_count": emitter_count,
        "system_contains_project_owned_emitter": contains,
        "highest_evidence_level": evidence,
        "conclusion": conclusion,
        "boundary": "This probe does not prove a visible toon FX graph, Sim Cache frames, Baker output, Sequencer binding, Data Channel payload, rollback manifest, or MRQ render.",
        "primary_blocker": primary_blocker,
    }


def main() -> None:
    plan = load_plan()
    attempts: list[dict[str, Any]] = []
    attempts.append(ensure_directory())
    emitter_attempt, emitter = create_or_load_emitter()
    attempts.append(emitter_attempt)
    attempts.append(attempt_system_factory_with_emitter_property(emitter))
    system_attempt, system = create_or_load_system()
    attempts.append(system_attempt)
    attempts.append(attempt_direct_add(system, emitter))
    attempts.append(attempt_compile_readiness(system))

    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "niagara_project_owned_authoring_probe",
        "plan_trace_id": plan["trace_id"],
        "target_paths": {
            "asset_directory": ASSET_DIR,
            "emitter_asset": EMITTER_PATH,
            "system_asset": SYSTEM_PATH,
        },
        "api_surface": api_surface(emitter, system),
        "attempts": attempts,
        "summary": build_summary(attempts, system),
        "remaining_gates": [
            "add a C++ or Editor Utility wrapper for AddEmitterToSystem if Python cannot expose emitter handles",
            "upgrade the project-owned system from asset shell to visible CPU sprite/slash graph",
            "verify multi-frame Sim Cache for the project-owned system in editor-environment/D3D12",
            "bind the system/cache into Sequencer and record MRQ preview manifest",
        ],
    }
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon project-owned Niagara authoring probe wrote {path}")


main()
