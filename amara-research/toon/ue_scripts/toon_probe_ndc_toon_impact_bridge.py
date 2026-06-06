"""Probe the S18 NDC toon impact bridge contract.

This probe does not claim a visible Niagara Data Channel listener. It reads the
project-owned `ndc_toon_impact_v1` primitive and OperationPlan, builds the 20 hit
payloads expected by the action-VFX spike, records the local UE Python NDC API
surface, and writes a binding manifest for the target shot sequence.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
from pathlib import Path
from typing import Any

import unreal


ROOT = Path("D:/workspace/ue5-niagara/amara-research")
DEFAULT_PLAN = ROOT / "toon/fixtures/operation_plan.three_shot_vfx.sample.json"
DEFAULT_PRIMITIVE = ROOT / "toon/fixtures/ndc_toon_impact_v1.json"
DEFAULT_OUTPUT = ROOT / "toon/ue_ndc_toon_impact_bridge.latest.json"
DEFAULT_BINDING_MANIFEST = ROOT / "outputs/toon/ndc/S18_ndc_toon_impact_binding_manifest.json"

NDC_ASSET_DIR = "/Game/Amara/Toon/FX/Niagara"
NDC_ASSET_NAME = "NDC_ToonImpact"
NDC_ASSET_PATH = f"{NDC_ASSET_DIR}/{NDC_ASSET_NAME}"

NDC_CLASS_CANDIDATES = [
    "NiagaraDataChannelAsset",
    "NiagaraDataChannel",
    "NiagaraDataChannelHandler",
    "NiagaraDataInterfaceDataChannelRead",
    "NiagaraDataInterfaceDataChannelWrite",
]

NDC_FACTORY_CANDIDATES = [
    "NiagaraDataChannelAssetFactory",
    "NiagaraDataChannelAssetFactoryNew",
    "NiagaraDataChannelFactoryNew",
]

NDC_LIBRARY_CANDIDATES = [
    "NiagaraDataChannelLibrary",
    "NiagaraDataChannelFunctionLibrary",
    "NiagaraDataChannelWriter",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def primitive_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_PRIMITIVE", str(DEFAULT_PRIMITIVE)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_OUTPUT", str(DEFAULT_OUTPUT)))


def binding_manifest_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_BINDING_MANIFEST", str(DEFAULT_BINDING_MANIFEST)))


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def ensure_directory(directory: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(directory):
        unreal.EditorAssetLibrary.make_directory(directory)


def asset_path_variants(asset_path: str) -> list[str]:
    leaf = asset_path.rsplit("/", 1)[-1]
    variants = [asset_path]
    if "." not in leaf:
        variants.append(f"{asset_path}.{leaf}")
    return variants


def load_asset(asset_path: str):
    for candidate in asset_path_variants(asset_path):
        try:
            if unreal.EditorAssetLibrary.does_asset_exist(candidate):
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


def asset_exists(asset_path: str | None) -> bool:
    if not asset_path:
        return False
    try:
        if bool(unreal.EditorAssetLibrary.does_asset_exist(asset_path)):
            return True
    except Exception:
        pass
    return load_asset(asset_path) is not None


def object_class_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


def make_attempt(
    operation_id: str,
    capability: str,
    status: str,
    evidence_level: str,
    api_surface_used: list[str],
    target_asset_path: str | None,
    details: dict[str, Any],
    blocker: str | None = None,
) -> dict[str, Any]:
    return {
        "operation_id": operation_id,
        "capability": capability,
        "status": status,
        "evidence_level": evidence_level,
        "api_surface_used": api_surface_used,
        "target_asset_path": target_asset_path,
        "target_asset_exists": asset_exists(target_asset_path) if target_asset_path else None,
        "details": details,
        "blocker": blocker,
    }


def target_operation(plan: dict[str, Any], primitive_id: str) -> dict[str, Any]:
    for operation in plan["operations"]:
        if operation.get("primitive_id") == primitive_id:
            return operation
    raise KeyError(f"OperationPlan has no operation for primitive_id={primitive_id}")


def target_shot(plan: dict[str, Any], shot_id: str) -> dict[str, Any]:
    for shot in plan["shots"]:
        if shot["shot_id"] == shot_id:
            return shot
    raise KeyError(f"OperationPlan has no shot_id={shot_id}")


def frame_range(operation: dict[str, Any]) -> dict[str, int]:
    start = int(operation["timeline"]["start_frame"])
    duration = int(operation["timeline"]["duration_frames"])
    return {"start": start, "end": start + duration}


def vector_dict(values: list[float]) -> dict[str, float]:
    return {
        "x": float(values[0]),
        "y": float(values[1]),
        "z": float(values[2]),
    }


def payload_position(base: list[float], index: int, count: int) -> dict[str, float]:
    angle = (math.tau * index) / max(count, 1)
    ring = 18.0 + 4.0 * (index % 3)
    return {
        "x": round(float(base[0]) + math.cos(angle) * ring, 3),
        "y": round(float(base[1]) + math.sin(angle) * ring, 3),
        "z": round(float(base[2]) + float(index % 5) * 2.5, 3),
    }


def build_payload_contract(operation: dict[str, Any], primitive: dict[str, Any]) -> dict[str, Any]:
    params = operation.get("params", {})
    expected_count = int(params.get("event_count", primitive["inputs"]["event_count"]["default"]))
    target = operation["target"]
    frames = frame_range(operation)
    duration = max(frames["end"] - frames["start"], 1)
    hit_class = params.get("hit_class", primitive["inputs"]["hit_class"]["default"])
    palette = params.get("palette", primitive["inputs"]["palette"]["default"])
    payloads: list[dict[str, Any]] = []
    for index in range(expected_count):
        frame = frames["start"] + min(duration - 1, int(index * duration / max(expected_count, 1)))
        payloads.append({
            "payload_id": f"{primitive['primitive_id']}_hit_{index:03d}",
            "event_index": index,
            "frame": frame,
            "position": payload_position(target["world_point"], index, expected_count),
            "normal": vector_dict(target["normal"]),
            "hit_class": hit_class,
            "palette": palette,
            "intensity": round(1.0 + (index % 4) * 0.15, 3),
            "source_operation_id": operation["operation_id"],
        })
    return {
        "primitive_id": primitive["primitive_id"],
        "expected_event_count": expected_count,
        "frame_range": frames,
        "channel_name": "NDC_ToonImpact",
        "payload_schema": {
            "payload_id": "string",
            "event_index": "integer",
            "frame": "integer",
            "position": "Vector3",
            "normal": "Vector3",
            "hit_class": "enum",
            "palette": "enum",
            "intensity": "float",
            "source_operation_id": "string",
        },
        "payloads": payloads,
    }


def api_surface() -> dict[str, Any]:
    classes = {name: class_exists(name) for name in NDC_CLASS_CANDIDATES}
    factories = {name: class_exists(name) for name in NDC_FACTORY_CANDIDATES}
    libraries = {name: class_exists(name) for name in NDC_LIBRARY_CANDIDATES}
    return {
        "classes": classes,
        "factories": factories,
        "libraries": libraries,
        "methods": {
            "EditorAssetLibrary.does_asset_exist": method_exists("EditorAssetLibrary", "does_asset_exist"),
            "EditorAssetLibrary.make_directory": method_exists("EditorAssetLibrary", "make_directory"),
            "AssetTools.create_asset": method_exists("AssetTools", "create_asset"),
        },
        "detected_class_count": sum(1 for value in classes.values() if value),
        "detected_factory_count": sum(1 for value in factories.values() if value),
        "detected_library_count": sum(1 for value in libraries.values() if value),
    }


def surface_attempt(operation: dict[str, Any], surface: dict[str, Any]) -> dict[str, Any]:
    detected = (
        surface["detected_class_count"]
        + surface["detected_factory_count"]
        + surface["detected_library_count"]
    )
    status = "succeeded" if detected else "blocked_api_surface_missing"
    blocker = None if detected else "Current Unreal Python surface did not expose Niagara Data Channel class, factory, or library candidates."
    return make_attempt(
        operation["operation_id"],
        "ndc_api_surface_probe",
        status,
        "ndc_api_surface_detected" if detected else "ndc_api_surface_absent",
        ["hasattr(unreal, candidate)"],
        None,
        surface,
        blocker,
    )


def payload_attempt(operation: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    return make_attempt(
        operation["operation_id"],
        "ndc_payload_contract",
        "succeeded",
        "ndc_payload_contract",
        ["OperationPlan", "AssetPrimitive fixture"],
        None,
        {
            "primitive_id": contract["primitive_id"],
            "expected_event_count": contract["expected_event_count"],
            "payload_count": len(contract["payloads"]),
            "frame_range": contract["frame_range"],
        },
        None,
    )


def try_create_listener_asset(operation: dict[str, Any], primitive: dict[str, Any], surface: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    listener = {
        "asset_path": primitive["ue_asset_path"],
        "exists": asset_exists(primitive["ue_asset_path"]),
        "asset_class": None,
        "created_or_loaded": "missing",
        "factory_class": None,
        "blocker": None,
    }
    existing = load_asset(primitive["ue_asset_path"])
    if existing is not None:
        listener.update({
            "exists": True,
            "asset_class": object_class_name(existing),
            "created_or_loaded": "loaded_existing",
        })
        return listener, make_attempt(
            operation["operation_id"],
            "ndc_listener_asset_create_or_blocker",
            "succeeded",
            "ndc_listener_asset_written",
            ["EditorAssetLibrary.load_asset"],
            primitive["ue_asset_path"],
            listener,
            None,
        )

    asset_class_name = next((name for name, exists in surface["classes"].items() if exists and name.endswith("Asset")), None)
    factory_name = next((name for name, exists in surface["factories"].items() if exists), None)
    if not asset_class_name or not factory_name:
        blocker = "Niagara Data Channel asset class/factory pair is not exposed to Unreal Python in this project."
        listener["blocker"] = blocker
        return listener, make_attempt(
            operation["operation_id"],
            "ndc_listener_asset_create_or_blocker",
            "blocked_api_surface_missing",
            "ndc_listener_asset_blocked",
            ["AssetTools.create_asset"],
            primitive["ue_asset_path"],
            listener,
            blocker,
        )

    try:
        ensure_directory(NDC_ASSET_DIR)
        asset_class = getattr(unreal, asset_class_name)
        factory = getattr(unreal, factory_name)()
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            NDC_ASSET_NAME,
            NDC_ASSET_DIR,
            asset_class,
            factory,
        )
        if asset is None:
            raise RuntimeError("AssetTools.create_asset returned None")
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
        listener.update({
            "exists": asset_exists(primitive["ue_asset_path"]),
            "asset_class": object_class_name(asset),
            "created_or_loaded": "created",
            "factory_class": factory_name,
        })
        return listener, make_attempt(
            operation["operation_id"],
            "ndc_listener_asset_create_or_blocker",
            "succeeded",
            "ndc_listener_asset_written",
            ["AssetTools.create_asset", factory_name, asset_class_name],
            primitive["ue_asset_path"],
            listener,
            None,
        )
    except Exception as exc:
        blocker = error_text(exc)
        listener["blocker"] = blocker
        listener["factory_class"] = factory_name
        return listener, make_attempt(
            operation["operation_id"],
            "ndc_listener_asset_create_or_blocker",
            "failed",
            "api_call_failed",
            ["AssetTools.create_asset", factory_name, asset_class_name],
            primitive["ue_asset_path"],
            listener,
            blocker,
        )


def write_binding_manifest(
    plan: dict[str, Any],
    operation: dict[str, Any],
    shot: dict[str, Any],
    primitive: dict[str, Any],
    contract: dict[str, Any],
    listener: dict[str, Any],
) -> dict[str, Any]:
    path = binding_manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "generated_at": utc_now(),
        "manifest_id": "S18_ndc_toon_impact_binding_manifest",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "primitive_id": primitive["primitive_id"],
        "operation_id": operation["operation_id"],
        "shot_id": shot["shot_id"],
        "target_sequence": shot["sequence"],
        "target_sequence_exists": asset_exists(shot["sequence"]),
        "listener_asset_path": primitive["ue_asset_path"],
        "listener_asset_exists": bool(listener["exists"]),
        "payload_count": len(contract["payloads"]),
        "frame_range": contract["frame_range"],
        "payload_ids": [payload["payload_id"] for payload in contract["payloads"]],
        "rollback_entries": [
            f"Delete listener asset {primitive['ue_asset_path']} only if S18 created it and no downstream gate references it.",
            f"Remove payload binding manifest {path.as_posix()} if the OperationPlan trace changes.",
        ],
    }
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "path": str(path).replace("\\", "/"),
        "written": path.is_file(),
        "target_sequence": shot["sequence"],
        "target_sequence_exists": asset_exists(shot["sequence"]),
        "payload_count": len(contract["payloads"]),
        "rollback_entries": manifest["rollback_entries"],
    }


def binding_attempt(operation: dict[str, Any], binding: dict[str, Any]) -> dict[str, Any]:
    return make_attempt(
        operation["operation_id"],
        "shot_sequence_payload_binding_manifest",
        "succeeded" if binding["written"] else "failed",
        "ndc_payload_binding_manifest",
        ["OperationPlan", "binding_manifest_json"],
        binding["target_sequence"],
        binding,
        None if binding["written"] else "S18 NDC binding manifest was not written.",
    )


def build_summary(
    surface: dict[str, Any],
    contract: dict[str, Any],
    listener: dict[str, Any],
    binding: dict[str, Any],
    attempts: list[dict[str, Any]],
) -> dict[str, Any]:
    blockers = [
        attempt["blocker"]
        for attempt in attempts
        if attempt.get("blocker") and attempt["status"] in {"failed", "blocked_api_surface_missing"}
    ]
    if listener["exists"]:
        evidence = "ndc_listener_asset_written"
        conclusion = "S18 wrote or loaded a Niagara Data Channel listener asset and generated the 20-hit payload binding manifest."
        primary_blocker = None
    elif surface["detected_class_count"] + surface["detected_factory_count"] + surface["detected_library_count"] > 0:
        evidence = "ndc_api_surface_detected"
        conclusion = "S18 detected some Niagara Data Channel Python surface and generated the 20-hit payload contract, but did not create a listener asset."
        primary_blocker = blockers[-1] if blockers else "Listener asset creation was not proven."
    elif binding["written"] and len(contract["payloads"]) == contract["expected_event_count"]:
        evidence = "ndc_payload_contract_bound"
        conclusion = "S18 generated the 20-hit impact payload contract and shot binding manifest, but the local UE Python surface did not expose a usable NDC listener authoring path."
        primary_blocker = blockers[-1] if blockers else "NDC authoring surface was not detected."
    else:
        evidence = "ndc_listener_setup_blocked"
        conclusion = "S18 could not prove the NDC impact bridge contract."
        primary_blocker = blockers[-1] if blockers else "Payload contract or binding manifest is incomplete."
    return {
        "highest_evidence_level": evidence,
        "payload_count": len(contract["payloads"]),
        "expected_event_count": contract["expected_event_count"],
        "api_detected": surface["detected_class_count"] + surface["detected_factory_count"] + surface["detected_library_count"] > 0,
        "listener_asset_exists": bool(listener["exists"]),
        "binding_manifest_written": bool(binding["written"]),
        "frames_rendered": 0,
        "conclusion": conclusion,
        "boundary": "This probe concerns the project-owned NDC toon impact payload contract, local UE Python Data Channel surface, and shot binding manifest. It does not prove runtime Data Channel writes, a populated visible Niagara listener, Sim Cache playback, MRQ output, final toon quality, or final-frame production readiness.",
        "primary_blocker": primary_blocker,
    }


def main() -> None:
    plan = load_json(plan_path())
    primitive = load_json(primitive_path())
    operation = target_operation(plan, primitive["primitive_id"])
    shot = target_shot(plan, operation["shot_id"])
    contract = build_payload_contract(operation, primitive)
    surface = api_surface()
    attempts: list[dict[str, Any]] = [
        surface_attempt(operation, surface),
        payload_attempt(operation, contract),
    ]
    listener, listener_attempt = try_create_listener_asset(operation, primitive, surface)
    attempts.append(listener_attempt)
    binding = write_binding_manifest(plan, operation, shot, primitive, contract, listener)
    attempts.append(binding_attempt(operation, binding))

    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "ndc_toon_impact_bridge_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target": {
            "primitive_id": primitive["primitive_id"],
            "operation_id": operation["operation_id"],
            "shot_id": shot["shot_id"],
            "sequence": shot["sequence"],
            "sequence_exists": asset_exists(shot["sequence"]),
            "capability": operation["capability"],
            "bind_mode": operation["target"]["bind_mode"],
            "world_point": vector_dict(operation["target"]["world_point"]),
            "normal": vector_dict(operation["target"]["normal"]),
        },
        "listener_asset": listener,
        "api_surface": surface,
        "payload_contract": contract,
        "binding_manifest": binding,
        "attempts": attempts,
        "summary": build_summary(surface, contract, listener, binding, attempts),
        "remaining_gates": [
            "Create or enable a real Niagara Data Channel listener asset if UE Python exposes a supported authoring path or after S11 C++ tooling is available.",
            "Drive the 20 payloads through runtime or Sequencer evaluation and verify listener receipt counters.",
            "Render the impact frame through the S17/S19 command-line MRQ hash gate.",
            "Promote debug payload colors to project-owned texture/flipbook and visible Niagara outputs only after listener receipt is proven.",
        ],
    }

    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S18 NDC toon impact bridge probe wrote {path}")


main()
