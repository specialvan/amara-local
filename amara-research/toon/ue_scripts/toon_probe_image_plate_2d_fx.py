"""Create a project-owned 2D FX proxy layer and bind it to a shot sequence.

This S13 probe avoids Praxinos Odyssey and commercial assets. It creates or
loads a project-owned debug material, creates/loads a preview level, spawns a
camera-facing plane proxy using UE engine basic shape content, and binds that
actor to the shot_010 LevelSequence as a 2D FX layer manifest target.

The script does not render frames and does not claim final Image Plate parity.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_image_plate_2d_fx.latest.json")

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_ImagePlate2DFXProbe"
MATERIAL_DIR = "/Game/Amara/Toon/Materials/FX2D"
MATERIAL_NAME = "M_MangaFocusBurst2D_Debug"
MATERIAL_PATH = f"{MATERIAL_DIR}/{MATERIAL_NAME}"
ENGINE_PLANE_CANDIDATES = [
    "/Engine/BasicShapes/Plane",
    "/Engine/BasicShapes/Plane.Plane",
]
LAYER_ID = "image_plate_2d_fx_focus_burst_v1"
ACTOR_LABEL = "Amara_Toon_S13_FocusBurst2D_Proxy"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_IMAGE_PLATE_2D_FX_OUTPUT", str(DEFAULT_OUTPUT)))


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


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
    if bool(unreal.EditorAssetLibrary.does_asset_exist(asset_path)):
        return True
    return load_asset(asset_path) is not None


def object_class_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


def object_path(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_path_name()
    except Exception:
        return None


def ensure_directory(directory: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(directory):
        unreal.EditorAssetLibrary.make_directory(directory)


def get_material_parameter(material: Any, expression_class: Any, parameter_name: str):
    if material is None or not class_exists("MaterialEditingLibrary"):
        return None
    try:
        for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
            if not isinstance(expression, expression_class):
                continue
            if str(expression.get_editor_property("parameter_name")) == parameter_name:
                return expression
    except Exception:
        return None
    return None


def ensure_material_debug_outputs(material: Any) -> list[str]:
    """Wire the debug 2D material to visible emissive color.

    The first S13 material contract only created an empty unlit material. Empty
    materials render black, which makes MRQ output hashes valid but visually
    useless. This keeps the material deliberately simple and project-owned.
    """
    notes: list[str] = []
    if material is None:
        return ["material_unavailable"]
    try:
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
        notes.append("blend_mode_opaque")
    except Exception as exc:
        notes.append(f"blend_mode_setup_failed:{error_text(exc)}")
    try:
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        notes.append("shading_model_unlit")
    except Exception as exc:
        notes.append(f"shading_model_setup_failed:{error_text(exc)}")
    try:
        material.set_editor_property("two_sided", True)
        notes.append("two_sided_true")
    except Exception as exc:
        notes.append(f"two_sided_setup_failed:{error_text(exc)}")
    if not class_exists("MaterialEditingLibrary"):
        notes.append("material_editing_library_unavailable")
        return notes
    try:
        color = get_material_parameter(
            material,
            unreal.MaterialExpressionVectorParameter,
            "AmaraDebugEmissiveColor",
        )
        if color is None:
            color = unreal.MaterialEditingLibrary.create_material_expression(
                material,
                unreal.MaterialExpressionVectorParameter,
                node_pos_x=-400,
                node_pos_y=0,
            )
            color.set_editor_property("parameter_name", "AmaraDebugEmissiveColor")
        color.set_editor_property("default_value", unreal.LinearColor(r=0.05, g=0.85, b=1.0, a=1.0))

        # Disconnect first so rerunning the probe refreshes the same output cleanly.
        for property_name in ("MP_EMISSIVE_COLOR", "MP_BASE_COLOR"):
            material_property = getattr(unreal.MaterialProperty, property_name)
            try:
                unreal.MaterialEditingLibrary.disconnect_material_property(material, material_property)
            except Exception:
                pass
            unreal.MaterialEditingLibrary.connect_material_property(color, "RGB", material_property)
        notes.append("emissive_and_base_color_connected")

        scalar = get_material_parameter(
            material,
            unreal.MaterialExpressionScalarParameter,
            "AmaraDebugOpacity",
        )
        if scalar is None:
            scalar = unreal.MaterialEditingLibrary.create_material_expression(
                material,
                unreal.MaterialExpressionScalarParameter,
                node_pos_x=-400,
                node_pos_y=140,
            )
            scalar.set_editor_property("parameter_name", "AmaraDebugOpacity")
        scalar.set_editor_property("default_value", 1.0)
        notes.append("opacity_parameter_created")

        try:
            unreal.MaterialEditingLibrary.layout_material_expressions(material)
        except Exception:
            pass
        errors = unreal.MaterialEditingLibrary.recompile_material(material)
        if errors:
            notes.append("material_compile_errors:" + "|".join(str(item) for item in errors))
        else:
            notes.append("material_recompiled")
    except Exception as exc:
        notes.append(f"debug_output_setup_failed:{error_text(exc)}")
    return notes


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


def target_operation(plan: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    operation = next(
        item for item in plan["operations"]
        if item.get("primitive_id") == "fx_manga_focus_burst_v1"
    )
    shot = next(item for item in plan["shots"] if item["shot_id"] == operation["shot_id"])
    return operation, shot


def ensure_preview_world() -> tuple[dict[str, Any], dict[str, Any]]:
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
        world = {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": asset_exists(PREVIEW_WORLD_PATH),
            "status": status,
            "actor_count_after_setup": len(actors),
            "error": None if status != "failed" else "EditorLevelLibrary could not create/load level.",
        }
        attempt = make_attempt(
            "image2d_001_preview_world",
            "preview_world_create_or_load",
            status,
            "preview_world_asset" if world["exists"] else "api_call_failed",
            [
                "EditorAssetLibrary.make_directory",
                "EditorLevelLibrary.new_level",
                "EditorLevelLibrary.load_level",
                "EditorLevelLibrary.save_current_level",
            ],
            PREVIEW_WORLD_PATH,
            {"actor_count_after_setup": len(actors)},
            world["error"],
        )
        return world, attempt
    except Exception as exc:
        message = error_text(exc)
        world = {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": asset_exists(PREVIEW_WORLD_PATH),
            "status": "failed",
            "actor_count_after_setup": 0,
            "error": message,
        }
        return world, make_attempt(
            "image2d_001_preview_world",
            "preview_world_create_or_load",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        )


def create_or_load_material() -> tuple[dict[str, Any], Any]:
    api_used = ["EditorAssetLibrary.make_directory", "AssetTools.create_asset", "MaterialFactoryNew"]
    try:
        ensure_directory(MATERIAL_DIR)
        if asset_exists(MATERIAL_PATH):
            material = load_asset(MATERIAL_PATH)
            status = "loaded_existing"
        elif not class_exists("MaterialFactoryNew") or not class_exists("Material"):
            material = None
            status = "failed"
        else:
            factory = unreal.MaterialFactoryNew()
            material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                MATERIAL_NAME,
                MATERIAL_DIR,
                unreal.Material,
                factory,
            )
            status = "created" if material is not None else "failed"
        setup_notes: list[str] = []
        if material is not None:
            try:
                if hasattr(unreal, "BlendMode"):
                    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
                    setup_notes.append("blend_mode_translucent")
                if hasattr(unreal, "MaterialShadingModel"):
                    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
                    setup_notes.append("shading_model_unlit")
            except Exception as exc:
                setup_notes.append(f"material_property_setup_skipped:{error_text(exc)}")
            unreal.EditorAssetLibrary.save_loaded_asset(material, only_if_is_dirty=False)
        blocker = None if material is not None else "Could not create or load project-owned 2D FX material asset."
        setup_notes.extend(ensure_material_debug_outputs(material))
        if material is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(material, only_if_is_dirty=False)
        attempt = make_attempt(
            "image2d_002_material",
            "project_owned_2d_material_asset",
            status,
            "project_owned_material_asset" if material is not None else "api_call_failed",
            api_used,
            MATERIAL_PATH,
            {"asset_class": object_class_name(material), "setup_notes": setup_notes},
            blocker,
        )
        return attempt, material
    except Exception as exc:
        message = error_text(exc)
        return make_attempt(
            "image2d_002_material",
            "project_owned_2d_material_asset",
            "failed",
            "api_call_failed",
            api_used,
            MATERIAL_PATH,
            {"error": message},
            message,
        ), None


def load_plane_mesh() -> tuple[Any, str | None]:
    for candidate in ENGINE_PLANE_CANDIDATES:
        mesh = load_asset(candidate)
        if mesh is not None:
            return mesh, candidate
    return None, None


def destroy_existing_probe_actor() -> None:
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            if actor.get_actor_label() == ACTOR_LABEL:
                unreal.EditorLevelLibrary.destroy_actor(actor)
        except Exception:
            continue


def spawn_proxy_actor(world_ok: bool, material: Any) -> tuple[dict[str, Any], dict[str, Any], Any]:
    layer = {
        "layer_id": LAYER_ID,
        "material_asset": {
            "asset_path": MATERIAL_PATH,
            "exists": asset_exists(MATERIAL_PATH),
            "asset_class": object_class_name(load_asset(MATERIAL_PATH)),
        },
        "proxy_actor_label": ACTOR_LABEL,
        "proxy_actor_class": None,
        "proxy_actor_path": None,
        "proxy_actor_spawned": False,
        "proxy_mesh_source": {
            "asset_path": "",
            "exists": False,
            "source_class": None,
            "source_policy": "ue_engine_basic_shape_proxy_not_project_owned_art",
        },
        "source_policy": {
            "type": "internal_debug_proxy",
            "license": "project-owned-material-plus-ue-engine-basic-shape",
            "registry_id": "AMARA-INTERNAL-UE-IMAGE-PLATE-2D-FX",
            "redistribution_boundary": "Only the generated material/probe contract is project-owned; the UE engine basic plane is referenced as engine content.",
        },
    }
    if not world_ok or material is None:
        blocker = "Preview world or material asset is unavailable."
        return make_attempt(
            "image2d_003_proxy_actor",
            "image_plate_proxy_actor_spawn",
            "skipped_precondition_missing",
            "precondition_missing",
            [],
            PREVIEW_WORLD_PATH,
            {"reason": blocker},
            blocker,
        ), layer, None
    mesh, mesh_path = load_plane_mesh()
    layer["proxy_mesh_source"].update(
        {
            "asset_path": mesh_path or "",
            "exists": mesh is not None,
            "source_class": object_class_name(mesh),
        }
    )
    if mesh is None:
        blocker = "Could not load UE engine basic plane mesh."
        return make_attempt(
            "image2d_003_proxy_actor",
            "image_plate_proxy_actor_spawn",
            "failed",
            "api_call_failed",
            ["EditorAssetLibrary.load_asset"],
            PREVIEW_WORLD_PATH,
            {"mesh_candidates": ENGINE_PLANE_CANDIDATES},
            blocker,
        ), layer, None
    try:
        destroy_existing_probe_actor()
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(0.0, 0.0, 180.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        if actor is None:
            raise RuntimeError("spawn_actor_from_class returned None")
        actor.set_actor_label(ACTOR_LABEL)
        actor.set_actor_scale3d(unreal.Vector(3.2, 1.8, 1.0))
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is not None:
            component.set_static_mesh(mesh)
            component.set_material(0, material)
        unreal.EditorLevelLibrary.save_current_level()
        layer.update(
            {
                "material_asset": {
                    "asset_path": MATERIAL_PATH,
                    "exists": asset_exists(MATERIAL_PATH),
                    "asset_class": object_class_name(material),
                },
                "proxy_actor_class": object_class_name(actor),
                "proxy_actor_path": object_path(actor),
                "proxy_actor_spawned": True,
            }
        )
        return make_attempt(
            "image2d_003_proxy_actor",
            "image_plate_proxy_actor_spawn",
            "succeeded",
            "project_owned_2d_proxy_actor_spawned",
            [
                "EditorLevelLibrary.spawn_actor_from_class",
                "StaticMeshActor",
                "StaticMeshComponent.set_static_mesh",
                "StaticMeshComponent.set_material",
            ],
            PREVIEW_WORLD_PATH,
            {
                "actor_label": ACTOR_LABEL,
                "actor_path": object_path(actor),
                "mesh_path": mesh_path,
                "material_path": MATERIAL_PATH,
            },
            None,
        ), layer, actor
    except Exception as exc:
        message = error_text(exc)
        return make_attempt(
            "image2d_003_proxy_actor",
            "image_plate_proxy_actor_spawn",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.spawn_actor_from_class", "StaticMeshActor"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        ), layer, None


def binding_id_text(binding: Any) -> str | None:
    if binding is None:
        return None
    try:
        return str(binding.get_id())
    except Exception:
        try:
            return str(binding.get_binding_id())
        except Exception:
            return None


def operation_frame_range(operation: dict[str, Any]) -> tuple[int, int]:
    timeline = operation["timeline"]
    start = int(timeline["start_frame"])
    return start, start + int(timeline["duration_frames"])


def bind_actor_to_sequence(shot: dict[str, Any], operation: dict[str, Any], actor: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    section_start, section_end = operation_frame_range(operation)
    binding = {
        "target_sequence": shot["sequence"],
        "target_sequence_exists": asset_exists(shot["sequence"]),
        "binding_created": False,
        "binding_id": None,
        "binding_display_name": None,
        "track_created": False,
        "section_frame_start": section_start,
        "section_frame_end": section_end,
        "binding_strategy": "LevelSequence.add_possessable(proxy_actor)+MovieScene3DTransformTrack",
        "error": None,
    }
    if actor is None:
        blocker = "2D proxy actor is unavailable."
        binding["error"] = blocker
        return make_attempt(
            "image2d_004_sequence_binding",
            "shot_sequence_layer_binding",
            "skipped_precondition_missing",
            "precondition_missing",
            [],
            shot["sequence"],
            {"reason": blocker},
            blocker,
        ), binding
    sequence = load_asset(shot["sequence"])
    if sequence is None:
        blocker = f"Target shot sequence is unavailable: {shot['sequence']}"
        binding["error"] = blocker
        return make_attempt(
            "image2d_004_sequence_binding",
            "shot_sequence_layer_binding",
            "failed",
            "api_call_failed",
            ["EditorAssetLibrary.load_asset"],
            shot["sequence"],
            {"reason": blocker},
            blocker,
        ), binding
    api_used = ["LevelSequence.add_possessable"]
    try:
        proxy_binding = sequence.add_possessable(actor)
        binding.update(
            {
                "binding_created": proxy_binding is not None,
                "binding_id": binding_id_text(proxy_binding),
                "binding_display_name": ACTOR_LABEL,
            }
        )
        if proxy_binding is not None and hasattr(proxy_binding, "set_display_name"):
            proxy_binding.set_display_name(ACTOR_LABEL)
        if proxy_binding is not None and hasattr(proxy_binding, "add_track"):
            track = proxy_binding.add_track(unreal.MovieScene3DTransformTrack)
            api_used.append("MovieSceneBindingProxy.add_track(MovieScene3DTransformTrack)")
            if track is not None:
                section = track.add_section()
                api_used.append("MovieScene3DTransformTrack.add_section")
                if section is not None:
                    section.set_range(section_start, section_end)
                    api_used.append("MovieSceneSection.set_range")
                    binding["track_created"] = True
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
        return make_attempt(
            "image2d_004_sequence_binding",
            "shot_sequence_layer_binding",
            "succeeded" if binding["binding_created"] else "failed",
            "sequence_binding_created" if binding["binding_created"] else "api_call_failed",
            api_used,
            shot["sequence"],
            {
                "binding_id": binding["binding_id"],
                "binding_display_name": binding["binding_display_name"],
                "track_created": binding["track_created"],
                "frame_start": binding["section_frame_start"],
                "frame_end": binding["section_frame_end"],
            },
            None if binding["binding_created"] else "LevelSequence.add_possessable returned no binding.",
        ), binding
    except Exception as exc:
        message = error_text(exc)
        binding["error"] = message
        return make_attempt(
            "image2d_004_sequence_binding",
            "shot_sequence_layer_binding",
            "failed",
            "api_call_failed",
            api_used,
            shot["sequence"],
            {"error": message},
            message,
        ), binding


def manifest_attempt(shot: dict[str, Any], operation: dict[str, Any], layer: dict[str, Any]) -> dict[str, Any]:
    return make_attempt(
        "image2d_005_debug_manifest_contract",
        "debug_manifest_contract",
        "succeeded",
        "debug_manifest_contract_ready",
        ["OperationPlan", "ToonStyleBoard", "AssetPrimitive source policy"],
        shot["sequence"],
        {
            "primitive_id": operation["primitive_id"],
            "operation_id": operation["operation_id"],
            "layer_id": layer["layer_id"],
            "expected_outputs": ["2d_layer_debug_png", "manifest"],
            "source_policy": layer["source_policy"],
        },
        None,
    )


def api_surface() -> dict[str, Any]:
    return {
        "classes": {
            "EditorLevelLibrary": class_exists("EditorLevelLibrary"),
            "EditorAssetLibrary": class_exists("EditorAssetLibrary"),
            "AssetToolsHelpers": class_exists("AssetToolsHelpers"),
            "MaterialFactoryNew": class_exists("MaterialFactoryNew"),
            "Material": class_exists("Material"),
            "StaticMeshActor": class_exists("StaticMeshActor"),
            "StaticMeshComponent": class_exists("StaticMeshComponent"),
            "MovieScene3DTransformTrack": class_exists("MovieScene3DTransformTrack"),
            "LevelSequence": class_exists("LevelSequence"),
        },
        "methods": {
            "EditorLevelLibrary.new_level": method_exists("EditorLevelLibrary", "new_level"),
            "EditorLevelLibrary.spawn_actor_from_class": method_exists("EditorLevelLibrary", "spawn_actor_from_class"),
            "EditorLevelLibrary.save_current_level": method_exists("EditorLevelLibrary", "save_current_level"),
            "LevelSequence.add_possessable": method_exists("LevelSequence", "add_possessable"),
        },
    }


def build_summary(
    world: dict[str, Any],
    layer: dict[str, Any],
    binding: dict[str, Any],
    attempts: list[dict[str, Any]],
) -> dict[str, Any]:
    blockers = [attempt["blocker"] for attempt in attempts if attempt["blocker"] and attempt["status"] == "failed"]
    material_exists = bool(layer["material_asset"]["exists"])
    proxy_spawned = bool(layer["proxy_actor_spawned"])
    binding_created = bool(binding["binding_created"])
    if world["exists"] and material_exists and proxy_spawned and binding_created:
        evidence = "project_owned_2d_layer_sequence_bound"
        conclusion = "S13 created a project-owned 2D FX proxy material, spawned a preview-layer actor, and bound it to the target shot sequence as a manifestable 2D FX layer."
        primary_blocker = None
    elif world["exists"] and material_exists and proxy_spawned:
        evidence = "project_owned_2d_layer_actor_spawned"
        conclusion = "S13 created a project-owned 2D FX proxy layer in the preview world, but did not bind it to the target shot sequence."
        primary_blocker = binding.get("error") or (blockers[-1] if blockers else "Sequence binding was not verified.")
    else:
        evidence = "image_plate_2d_fx_blocked"
        conclusion = "S13 could not prove a usable project-owned 2D FX proxy layer."
        primary_blocker = blockers[-1] if blockers else "Preview world, material, or proxy actor evidence is incomplete."
    return {
        "highest_evidence_level": evidence,
        "preview_world_exists": bool(world["exists"]),
        "material_asset_exists": material_exists,
        "proxy_actor_spawned": proxy_spawned,
        "sequence_binding_created": binding_created,
        "frames_rendered": 0,
        "conclusion": conclusion,
        "boundary": "This probe proves a project-owned debug 2D FX layer and sequence binding only. It does not prove Odyssey parity, Image Plate plugin dependency, MRQ output, output hashes, final compositing quality, project-owned Niagara visibility, Sim Cache, Data Channel payloads, or final-frame quality.",
        "primary_blocker": primary_blocker,
    }


def main() -> None:
    plan = load_plan()
    operation, shot = target_operation(plan)
    attempts: list[dict[str, Any]] = []

    world, world_attempt = ensure_preview_world()
    attempts.append(world_attempt)

    material_attempt, material = create_or_load_material()
    attempts.append(material_attempt)

    proxy_attempt, layer, actor = spawn_proxy_actor(bool(world["exists"]), material)
    attempts.append(proxy_attempt)

    binding_attempt, binding = bind_actor_to_sequence(shot, operation, actor)
    attempts.append(binding_attempt)
    attempts.append(manifest_attempt(shot, operation, layer))

    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "image_plate_2d_fx_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_id": operation["primitive_id"],
        "target_operation_id": operation["operation_id"],
        "target_shot": {
            "shot_id": shot["shot_id"],
            "sequence": shot["sequence"],
            "sequence_exists": asset_exists(shot["sequence"]),
            "frame_start": int(operation["timeline"]["start_frame"]),
            "frame_end": int(operation["timeline"]["start_frame"] + operation["timeline"]["duration_frames"]),
            "camera_actor": shot["camera"]["actor"],
            "bind_mode": operation["target"]["bind_mode"],
        },
        "preview_world": world,
        "layer_assets": layer,
        "api_surface": api_surface(),
        "sequence_binding": binding,
        "debug_output_policy": {
            "render_authority": "ue_preview_without_mrq_render",
            "expected_outputs": ["2d_layer_debug_png", "manifest"],
            "manifest_fields": [
                "trace_id",
                "styleboard_id",
                "shot_id",
                "primitive_id",
                "layer_id",
                "material_asset",
                "proxy_actor_label",
                "frame_start",
                "frame_end",
                "camera_actor",
                "source_policy",
            ],
        },
        "attempts": attempts,
        "summary": build_summary(world, layer, binding, attempts),
        "remaining_gates": [
            "Render the 2D layer through MRQ/MRG and record output hashes.",
            "Replace the debug material with a project-owned texture/flipbook or Image Plate source.",
            "Add layer compositing policy for holdout/stencil/depth behavior.",
            "Extend the same pattern to sword slash smear and impact flash layers.",
        ],
    }

    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon S13 2D FX layer probe wrote {path}")


main()
