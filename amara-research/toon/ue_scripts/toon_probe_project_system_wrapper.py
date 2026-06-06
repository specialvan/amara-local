"""Probe a C++ editor wrapper for project-owned Niagara system population."""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_niagara_project_system_wrapper.latest.json")

PLUGIN_NAME = "AmaraToonNiagaraAuthoring"
PLUGIN_MODULE = "AmaraToonNiagaraAuthoring"
PLUGIN_CLASS = "AmaraToonNiagaraAuthoringBPLibrary"
PLUGIN_FUNCTION = "add_emitter_to_system_json"
PROJECT_PLUGIN_PATH = "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring"

ASSET_DIR = "/Game/Amara/Toon/FX/NiagaraAuthoring"
EMITTER_NAME = "NE_SwordSlashArc_ProjectOwnedProbe"
SYSTEM_NAME = "NS_SwordSlashArc_ProjectSystemWrapperProbe"
EMITTER_PATH = f"{ASSET_DIR}/{EMITTER_NAME}"
SYSTEM_PATH = f"{ASSET_DIR}/{SYSTEM_NAME}"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NIAGARA_PROJECT_SYSTEM_WRAPPER_OUTPUT", str(DEFAULT_OUTPUT)))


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


def safe_asset_class(asset: Any) -> str | None:
    if asset is None:
        return None
    try:
        return asset.get_class().get_name()
    except Exception:
        return type(asset).__name__


def ensure_directory() -> dict[str, Any]:
    if unreal.EditorAssetLibrary.does_directory_exist(ASSET_DIR):
        return {
            "operation_id": "wrapper_001_directory",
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
        "operation_id": "wrapper_001_directory",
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
                "operation_id": "wrapper_002_emitter_asset",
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
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    return (
        {
            "operation_id": "wrapper_002_emitter_asset",
            "capability": "project_owned_niagara_emitter_asset",
            "status": status,
            "api_surface_used": ["NiagaraEmitterFactoryNew", "NiagaraEmitter", "AssetTools.create_asset"],
            "target_asset_path": EMITTER_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(EMITTER_PATH),
            "details": {"asset_class": safe_asset_class(asset)},
            "blocker": None if asset is not None else "AssetTools.create_asset returned None.",
        },
        asset,
    )


def create_or_load_system() -> tuple[dict[str, Any], Any]:
    if not hasattr(unreal, "NiagaraSystemFactoryNew") or not hasattr(unreal, "NiagaraSystem"):
        return (
            {
                "operation_id": "wrapper_003_system_asset",
                "capability": "project_owned_niagara_system_asset",
                "status": "skipped_api_not_exposed",
                "api_surface_used": [],
                "target_asset_path": SYSTEM_PATH,
                "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
                "details": {
                    "NiagaraSystemFactoryNew": hasattr(unreal, "NiagaraSystemFactoryNew"),
                    "NiagaraSystem": hasattr(unreal, "NiagaraSystem"),
                },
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
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    return (
        {
            "operation_id": "wrapper_003_system_asset",
            "capability": "project_owned_niagara_system_asset",
            "status": status,
            "api_surface_used": ["NiagaraSystemFactoryNew", "NiagaraSystem", "AssetTools.create_asset"],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": {"asset_class": safe_asset_class(asset)},
            "blocker": None if asset is not None else "AssetTools.create_asset returned None.",
        },
        asset,
    )


def plugin_info() -> tuple[dict[str, Any], Any]:
    class_names = [name for name in dir(unreal) if "Amara" in name or "NiagaraAuthoring" in name]
    cls = getattr(unreal, PLUGIN_CLASS, None)
    class_available = cls is not None
    function_available = class_available and hasattr(cls, PLUGIN_FUNCTION)
    return (
        {
            "name": PLUGIN_NAME,
            "project_plugin_path": PROJECT_PLUGIN_PATH,
            "module_name": PLUGIN_MODULE,
            "python_class_available": class_available,
            "python_function_available": function_available,
            "python_class_names": sorted(class_names),
        },
        cls,
    )


def plugin_attempt(info: dict[str, Any]) -> dict[str, Any]:
    available = info["python_function_available"]
    return {
        "operation_id": "wrapper_004_plugin_available",
        "capability": "project_authoring_plugin_available",
        "status": "succeeded" if available else "failed",
        "api_surface_used": [f"unreal.{PLUGIN_CLASS}.{PLUGIN_FUNCTION}"] if available else [],
        "target_asset_path": None,
        "target_asset_exists": None,
        "details": info,
        "blocker": None if available else "AmaraToonNiagaraAuthoring plugin function is not available in Unreal Python.",
    }


def wrapper_add_attempt(cls: Any, system: Any, emitter: Any) -> tuple[dict[str, Any], dict[str, Any] | None, str | None]:
    details: dict[str, Any] = {}
    raw: str | None = None
    if cls is None or not hasattr(cls, PLUGIN_FUNCTION):
        return (
            {
                "operation_id": "wrapper_005_add_emitter",
                "capability": "wrapper_add_emitter_to_system",
                "status": "skipped_api_not_exposed",
                "api_surface_used": [],
                "target_asset_path": SYSTEM_PATH,
                "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
                "details": details,
                "blocker": "Wrapper function is unavailable.",
            },
            None,
            raw,
        )
    if system is None or emitter is None:
        return (
            {
                "operation_id": "wrapper_005_add_emitter",
                "capability": "wrapper_add_emitter_to_system",
                "status": "failed",
                "api_surface_used": [f"unreal.{PLUGIN_CLASS}.{PLUGIN_FUNCTION}"],
                "target_asset_path": SYSTEM_PATH,
                "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
                "details": details,
                "blocker": "System or emitter asset is unavailable.",
            },
            None,
            raw,
        )
    try:
        raw = getattr(cls, PLUGIN_FUNCTION)(
            system,
            emitter,
            "SwordSlashArc_ProjectWrapper",
            True,
            True,
        )
        result = json.loads(raw)
        details["wrapper_result"] = result
        if result.get("ok"):
            unreal.EditorAssetLibrary.save_loaded_asset(system, only_if_is_dirty=False)
        return (
            {
                "operation_id": "wrapper_005_add_emitter",
                "capability": "wrapper_add_emitter_to_system",
                "status": "succeeded" if result.get("ok") else "failed",
                "api_surface_used": [
                    f"unreal.{PLUGIN_CLASS}.{PLUGIN_FUNCTION}",
                    "FNiagaraEditorUtilities::AddEmitterToSystem",
                    "UNiagaraSystem::GetNumEmitters",
                ],
                "target_asset_path": SYSTEM_PATH,
                "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
                "details": details,
                "blocker": None if result.get("ok") else result.get("error") or "Wrapper returned ok=false.",
            },
            result,
            raw,
        )
    except Exception as exc:
        details["exception"] = f"{type(exc).__name__}: {exc}"
        return (
            {
                "operation_id": "wrapper_005_add_emitter",
                "capability": "wrapper_add_emitter_to_system",
                "status": "failed",
                "api_surface_used": [f"unreal.{PLUGIN_CLASS}.{PLUGIN_FUNCTION}"],
                "target_asset_path": SYSTEM_PATH,
                "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
                "details": details,
                "blocker": "Calling the wrapper function failed from Python.",
            },
            None,
            raw,
        )


def compile_attempt(wrapper_result: dict[str, Any] | None) -> dict[str, Any]:
    details = {"wrapper_result": wrapper_result or {}}
    if not wrapper_result:
        return {
            "operation_id": "wrapper_006_compile_readiness",
            "capability": "wrapper_compile_readiness",
            "status": "skipped_api_not_exposed",
            "api_surface_used": [],
            "target_asset_path": SYSTEM_PATH,
            "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
            "details": details,
            "blocker": "No wrapper result was available for compile/readiness evidence.",
        }
    ok = bool(wrapper_result.get("ok")) and bool(wrapper_result.get("compile_requested"))
    return {
        "operation_id": "wrapper_006_compile_readiness",
        "capability": "wrapper_compile_readiness",
        "status": "succeeded" if ok else "failed",
        "api_surface_used": [
            "UNiagaraSystem::RequestCompile",
            "UNiagaraSystem::WaitForCompilationComplete",
            "UNiagaraSystem::IsReadyToRun",
        ],
        "target_asset_path": SYSTEM_PATH,
        "target_asset_exists": unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH),
        "details": details,
        "blocker": None if ok else wrapper_result.get("error") or "Wrapper did not report compile_requested=true.",
    }


def build_summary(
    attempts: list[dict[str, Any]],
    wrapper_result: dict[str, Any] | None,
) -> dict[str, Any]:
    emitter_exists = unreal.EditorAssetLibrary.does_asset_exist(EMITTER_PATH)
    system_exists = unreal.EditorAssetLibrary.does_asset_exist(SYSTEM_PATH)
    blockers = [attempt["blocker"] for attempt in attempts if attempt["blocker"]]
    result = wrapper_result or {}
    before = result.get("emitter_count_before")
    after = result.get("emitter_count_after")
    contains = bool(result.get("ok")) and isinstance(after, int) and after > 0
    if contains:
        evidence = "project_owned_system_with_emitter"
        conclusion = "The project editor plugin wrapper added a project-owned Niagara emitter handle to a project-owned Niagara system."
        primary_blocker = None
    elif result:
        evidence = "project_owned_system_shell"
        conclusion = "The wrapper was callable but did not verify a populated project-owned Niagara system."
        primary_blocker = result.get("error") or (blockers[-1] if blockers else "Wrapper did not produce populated-system evidence.")
    elif attempts and any(attempt["capability"] == "project_authoring_plugin_available" and not attempt["blocker"] for attempt in attempts):
        evidence = "wrapper_available"
        conclusion = "The wrapper class was visible, but no add-emitter evidence was produced."
        primary_blocker = blockers[-1] if blockers else "Add-emitter wrapper call was not executed."
    else:
        evidence = "wrapper_blocked"
        conclusion = "The project-owned Niagara system wrapper was not available or could not be executed."
        primary_blocker = blockers[-1] if blockers else "Wrapper availability was not proven."
    return {
        "project_owned_emitter_asset_exists": emitter_exists,
        "project_owned_system_asset_exists": system_exists,
        "system_emitter_count_before": before if isinstance(before, int) else None,
        "system_emitter_count_after": after if isinstance(after, int) else None,
        "system_contains_project_owned_emitter": contains if result else None,
        "added_handle_guid": result.get("added_handle_guid"),
        "emitter_version_guid": result.get("emitter_version_guid"),
        "compile_requested": result.get("compile_requested"),
        "compile_waited": result.get("compile_waited"),
        "is_ready_to_run_after": result.get("is_ready_to_run_after"),
        "highest_evidence_level": evidence,
        "conclusion": conclusion,
        "boundary": "This probe proves emitter-handle population only. It does not prove a stylized visible graph, Sim Cache frames, Baker output, Sequencer binding, Data Channel payload, rollback manifest, or MRQ render.",
        "primary_blocker": primary_blocker,
    }


def main() -> None:
    plan = load_plan()
    attempts: list[dict[str, Any]] = []
    attempts.append(ensure_directory())
    emitter_attempt, emitter = create_or_load_emitter()
    attempts.append(emitter_attempt)
    system_attempt, system = create_or_load_system()
    attempts.append(system_attempt)
    info, cls = plugin_info()
    attempts.append(plugin_attempt(info))
    add_attempt, wrapper_result, wrapper_raw = wrapper_add_attempt(cls, system, emitter)
    attempts.append(add_attempt)
    attempts.append(compile_attempt(wrapper_result))

    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "niagara_project_system_wrapper_probe",
        "plan_trace_id": plan["trace_id"],
        "plugin": info,
        "target_paths": {
            "asset_directory": ASSET_DIR,
            "emitter_asset": EMITTER_PATH,
            "system_asset": SYSTEM_PATH,
        },
        "api_surface": {
            "classes": {
                "AmaraToonNiagaraAuthoringBPLibrary": class_info(PLUGIN_CLASS),
                "NiagaraEmitter": class_info("NiagaraEmitter"),
                "NiagaraSystem": class_info("NiagaraSystem"),
            },
            "wrapper_result_raw": wrapper_raw,
            "source_code_reference": {
                "plugin_uplugin": "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/AmaraToonNiagaraAuthoring.uplugin",
                "plugin_build_cs": "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/AmaraToonNiagaraAuthoring/AmaraToonNiagaraAuthoring.Build.cs",
                "plugin_library_cpp": "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/AmaraToonNiagaraAuthoring/Private/AmaraToonNiagaraAuthoringBPLibrary.cpp",
                "niagara_editor_utility_header": "Engine/Plugins/FX/Niagara/Source/NiagaraEditor/Public/NiagaraEditorUtilities.h",
                "important_cxx_paths": [
                    "FNiagaraEditorUtilities::AddEmitterToSystem is callable from an editor module with NiagaraEditor dependency",
                    "UNiagaraSystem::GetNumEmitters is public C++ but not exposed to Python in S10",
                    "UNiagaraSystem::RequestCompile and WaitForCompilationComplete are public C++ but not exposed to Python in S10",
                ],
            },
        },
        "attempts": attempts,
        "summary": build_summary(attempts, wrapper_result),
        "remaining_gates": [
            "upgrade the project-owned system from default emitter handle to visible toon slash graph",
            "verify editor-environment/D3D12 Sim Cache frames for the project-owned system",
            "bind the project-owned system/cache into Sequencer and record MRQ preview manifest",
            "add rollback manifest coverage for project-owned generated Niagara assets",
        ],
    }
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon project-owned Niagara system wrapper probe wrote {path}")


main()
