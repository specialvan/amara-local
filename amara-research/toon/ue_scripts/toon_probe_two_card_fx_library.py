"""Create the S19 two-card 2D FX library preview setup.

This probe compounds the S17 command-line nonblack render path. It authors two
project-owned debug 2D card layers, binds them to a one-frame render sequence,
and writes a report that the S19 command-line MRQ executor later augments with
PNG/hash/pixel evidence.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_two_card_fx_library.latest.json")
S17_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrq_commandline_preview_hash.latest.json")

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_TwoCardFXLibraryProbe"
SEQUENCE_DIR = "/Game/Amara/Toon/Sequencer"
SEQUENCE_NAME = "LS_S19_TwoCardFXLibraryProbe"
SEQUENCE_PATH = f"{SEQUENCE_DIR}/{SEQUENCE_NAME}"
MATERIAL_DIR = "/Game/Amara/Toon/Materials/FX2D"
ENGINE_PLANE_CANDIDATES = [
    "/Engine/BasicShapes/Plane",
    "/Engine/BasicShapes/Plane.Plane",
]
CAMERA_ACTOR_LABEL = "Amara_Toon_S19_RenderCam"

CARD_SPECS = [
    {
        "primitive_id": "fx_manga_focus_burst_v1",
        "operation_id": "op_dash_focus_lines",
        "card_id": "focus_burst_card",
        "actor_label": "Amara_Toon_S19_FocusBurst_Card",
        "material_name": "M_MangaFocusBurst2D_Debug",
        "color_parameter": "AmaraDebugEmissiveColor",
        "emissive": {"r": 0.05, "g": 0.85, "b": 1.0, "a": 1.0},
        "location": {"x": 0.0, "y": -135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
        "scale": {"x": 2.6, "y": 1.35, "z": 1.0},
        "color_region": "cyan_focus",
    },
    {
        "primitive_id": "fx_sword_slash_arc_v1",
        "operation_id": "op_impact_slash_arc",
        "card_id": "sword_slash_card",
        "actor_label": "Amara_Toon_S19_SwordSlash_Card",
        "material_name": "M_SwordSlashCard2D_Debug",
        "color_parameter": "AmaraSwordSlashEmissiveColor",
        "emissive": {"r": 1.0, "g": 0.08, "b": 0.55, "a": 1.0},
        "location": {"x": 0.0, "y": 135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": -34.0, "roll": 0.0},
        "scale": {"x": 3.15, "y": 0.42, "z": 1.0},
        "color_region": "magenta_slash",
    },
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TWO_CARD_FX_OUTPUT", str(DEFAULT_OUTPUT)))


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def make_vector(data: dict[str, float]):
    return unreal.Vector(float(data["x"]), float(data["y"]), float(data["z"]))


def make_rotator(pitch: float = 0.0, yaw: float = 0.0, roll: float = 0.0):
    rotator = unreal.Rotator()
    rotator.pitch = pitch
    rotator.yaw = yaw
    rotator.roll = roll
    return rotator


def make_rotator_from_dict(data: dict[str, float]):
    return make_rotator(
        pitch=float(data.get("pitch", 0.0)),
        yaw=float(data.get("yaw", 0.0)),
        roll=float(data.get("roll", 0.0)),
    )


def asset_path_variants(asset_path: str) -> list[str]:
    leaf = asset_path.rsplit("/", 1)[-1]
    variants = [asset_path]
    if "." not in leaf:
        variants.append(f"{asset_path}.{leaf}")
    return variants


def load_asset(asset_path: str):
    if not asset_path:
        return None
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


def source_report(path: Path) -> dict[str, Any]:
    data = load_json(path)
    return {
        "path": str(path).replace("\\", "/"),
        "exists": data is not None,
        "evidence_level": data.get("summary", {}).get("highest_evidence_level") if data else None,
    }


def operation_by_id(plan: dict[str, Any], operation_id: str) -> dict[str, Any]:
    return next(item for item in plan["operations"] if item["operation_id"] == operation_id)


def operation_for_card_spec(plan: dict[str, Any], spec: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    requested_operation_id = spec["operation_id"]
    for operation in plan["operations"]:
        if operation.get("operation_id") == requested_operation_id:
            return operation, {
                "requested_operation_id": requested_operation_id,
                "resolved_operation_id": operation.get("operation_id"),
                "primitive_id": spec["primitive_id"],
                "resolution": "operation_id",
            }

    primitive_matches = [
        operation
        for operation in plan["operations"]
        if operation.get("primitive_id") == spec["primitive_id"]
    ]
    if len(primitive_matches) == 1:
        operation = primitive_matches[0]
        return operation, {
            "requested_operation_id": requested_operation_id,
            "resolved_operation_id": operation.get("operation_id"),
            "primitive_id": spec["primitive_id"],
            "resolution": "primitive_id_fallback",
        }

    available_ids = [
        operation.get("operation_id")
        for operation in plan["operations"]
        if operation.get("primitive_id") == spec["primitive_id"] or operation.get("operation_id") == requested_operation_id
    ]
    raise KeyError(
        f"Could not resolve card operation for primitive_id={spec['primitive_id']} "
        f"operation_id={requested_operation_id}; candidates={available_ids}"
    )


def frame_range(operation: dict[str, Any]) -> dict[str, int]:
    start = int(operation["timeline"]["start_frame"])
    return {
        "start": start,
        "end": start + int(operation["timeline"]["duration_frames"]),
    }


def load_plane_mesh():
    for candidate in ENGINE_PLANE_CANDIDATES:
        mesh = load_asset(candidate)
        if mesh is not None:
            return mesh, candidate
    return None, None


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


def create_or_load_material(spec: dict[str, Any]) -> tuple[Any, dict[str, Any], list[str]]:
    notes: list[str] = []
    material_name = spec["material_name"]
    material_path = f"{MATERIAL_DIR}/{material_name}"
    ensure_directory(MATERIAL_DIR)
    if asset_exists(material_path):
        material = load_asset(material_path)
        status = "loaded_existing"
    else:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            material_name,
            MATERIAL_DIR,
            unreal.Material,
            unreal.MaterialFactoryNew(),
        )
        status = "created" if material is not None else "failed"
    if material is None:
        return None, {
            "asset_path": material_path,
            "exists": False,
            "asset_class": None,
            "status": status,
            "setup_notes": ["material_unavailable"],
        }, ["material_unavailable"]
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
    if class_exists("MaterialEditingLibrary"):
        try:
            color = get_material_parameter(
                material,
                unreal.MaterialExpressionVectorParameter,
                spec["color_parameter"],
            )
            if color is None:
                color = unreal.MaterialEditingLibrary.create_material_expression(
                    material,
                    unreal.MaterialExpressionVectorParameter,
                    node_pos_x=-400,
                    node_pos_y=0,
                )
                color.set_editor_property("parameter_name", spec["color_parameter"])
            rgba = spec["emissive"]
            color.set_editor_property(
                "default_value",
                unreal.LinearColor(r=rgba["r"], g=rgba["g"], b=rgba["b"], a=rgba["a"]),
            )
            for property_name in ("MP_EMISSIVE_COLOR", "MP_BASE_COLOR"):
                material_property = getattr(unreal.MaterialProperty, property_name)
                try:
                    unreal.MaterialEditingLibrary.disconnect_material_property(material, material_property)
                except Exception:
                    pass
                unreal.MaterialEditingLibrary.connect_material_property(color, "RGB", material_property)
            notes.append("emissive_and_base_color_connected")
            try:
                unreal.MaterialEditingLibrary.layout_material_expressions(material)
            except Exception:
                pass
            errors = unreal.MaterialEditingLibrary.recompile_material(material)
            notes.append("material_recompiled" if not errors else "material_compile_errors:" + "|".join(str(item) for item in errors))
        except Exception as exc:
            notes.append(f"material_editing_failed:{error_text(exc)}")
    else:
        notes.append("material_editing_library_unavailable")
    unreal.EditorAssetLibrary.save_loaded_asset(material, only_if_is_dirty=False)
    return material, {
        "asset_path": material_path,
        "exists": asset_exists(material_path),
        "asset_class": object_class_name(material),
        "status": status,
        "setup_notes": notes,
    }, notes


def destroy_probe_actors() -> None:
    labels = {CAMERA_ACTOR_LABEL} | {spec["actor_label"] for spec in CARD_SPECS}
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            if actor.get_actor_label() in labels:
                unreal.EditorLevelLibrary.destroy_actor(actor)
        except Exception:
            continue


def ensure_preview_world() -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        ensure_directory(PREVIEW_DIR)
        if asset_exists(PREVIEW_WORLD_PATH):
            loaded = unreal.EditorLevelLibrary.load_level(PREVIEW_WORLD_PATH)
            status = "loaded_existing" if loaded else "loaded_existing_unconfirmed"
        else:
            created = unreal.EditorLevelLibrary.new_level(PREVIEW_WORLD_PATH)
            if created:
                unreal.EditorLevelLibrary.save_current_level()
            status = "created" if created else "failed"
        return {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": asset_exists(PREVIEW_WORLD_PATH),
            "status": status,
            "actor_count_after_load": len(unreal.EditorLevelLibrary.get_all_level_actors()),
        }, make_attempt(
            "s19_001_preview_world",
            "preview_world_create_or_load",
            status,
            "preview_world_asset" if asset_exists(PREVIEW_WORLD_PATH) else "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level", "EditorLevelLibrary.save_current_level"],
            PREVIEW_WORLD_PATH,
            {"status": status},
            None if asset_exists(PREVIEW_WORLD_PATH) else "Preview world could not be created or loaded.",
        )
    except Exception as exc:
        message = error_text(exc)
        return {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": asset_exists(PREVIEW_WORLD_PATH),
            "status": "failed",
            "actor_count_after_load": 0,
        }, make_attempt(
            "s19_001_preview_world",
            "preview_world_create_or_load",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        )


def spawn_card_actor(spec: dict[str, Any], material: Any, mesh: Any, mesh_path: str | None, operation: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    card = {
        "primitive_id": spec["primitive_id"],
        "operation_id": operation.get("operation_id", spec["operation_id"]),
        "requested_operation_id": spec["operation_id"],
        "card_id": spec["card_id"],
        "color_region": spec["color_region"],
        "frame_range": frame_range(operation),
        "material_asset": {
            "asset_path": f"{MATERIAL_DIR}/{spec['material_name']}",
            "exists": asset_exists(f"{MATERIAL_DIR}/{spec['material_name']}"),
            "asset_class": object_class_name(material),
            "status": "unknown",
            "setup_notes": [],
        },
        "actor": {
            "label": spec["actor_label"],
            "path": None,
            "class": None,
            "spawned": False,
            "location": spec["location"],
            "rotation": spec["rotation"],
            "scale": spec["scale"],
            "mesh_path": mesh_path,
        },
        "sequence_binding": {
            "binding_created": False,
            "binding_id": None,
        },
    }
    if material is None or mesh is None:
        return None, card
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        make_vector(spec["location"]),
        make_rotator_from_dict(spec["rotation"]),
    )
    if actor is None:
        return None, card
    actor.set_actor_label(spec["actor_label"])
    actor.set_actor_scale3d(make_vector(spec["scale"]))
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is not None:
        component.set_static_mesh(mesh)
        component.set_material(0, material)
    card["actor"].update({
        "path": object_path(actor),
        "class": object_class_name(actor),
        "spawned": True,
    })
    return actor, card


def spawn_camera() -> tuple[Any, dict[str, Any]]:
    camera_class = unreal.CineCameraActor if class_exists("CineCameraActor") else unreal.CameraActor
    camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
        camera_class,
        unreal.Vector(0.0, 0.0, 920.0),
        make_rotator(pitch=-90.0),
    )
    details = {
        "label": CAMERA_ACTOR_LABEL,
        "path": object_path(camera),
        "class": object_class_name(camera),
        "location": {"x": 0.0, "y": 0.0, "z": 920.0},
        "rotation": {"pitch": -90.0, "yaw": 0.0, "roll": 0.0},
        "spawned": camera is not None,
    }
    if camera is not None:
        camera.set_actor_label(CAMERA_ACTOR_LABEL)
    return camera, details


def set_sequence_range(sequence, start: int, end: int) -> None:
    sequence.set_display_rate(unreal.FrameRate(numerator=24, denominator=1))
    sequence.set_playback_start(start)
    sequence.set_playback_end(end)


def binding_id_text(binding: Any) -> str | None:
    if binding is None:
        return None
    try:
        return str(binding.get_id())
    except Exception:
        return None


def create_render_sequence(card_actors: list[tuple[Any, dict[str, Any]]], camera: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    seq_report = {
        "asset_path": SEQUENCE_PATH,
        "exists": asset_exists(SEQUENCE_PATH),
        "created_or_loaded": "failed",
        "frame_start": 0,
        "frame_end": 1,
        "camera_actor_label": CAMERA_ACTOR_LABEL,
        "camera_cut_created": False,
        "card_binding_count": 0,
    }
    try:
        ensure_directory(SEQUENCE_DIR)
        if asset_exists(SEQUENCE_PATH):
            unreal.EditorAssetLibrary.delete_asset(SEQUENCE_PATH)
            state = "recreated"
        else:
            state = "created"
        sequence = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            SEQUENCE_NAME,
            SEQUENCE_DIR,
            unreal.LevelSequence,
            unreal.LevelSequenceFactoryNew(),
        )
        if sequence is None and asset_exists(SEQUENCE_PATH):
            sequence = load_asset(SEQUENCE_PATH)
            state = "loaded_existing_after_create_failed"
        else:
            state = state if sequence is not None else "failed"
        if sequence is None:
            raise RuntimeError("Could not create or load S19 sequence.")
        set_sequence_range(sequence, 0, 1)
        for track in list(sequence.get_tracks()):
            try:
                sequence.remove_track(track)
            except Exception:
                pass
        camera_binding = sequence.add_possessable(camera)
        camera_track = sequence.add_track(unreal.MovieSceneCameraCutTrack)
        if camera_track is not None and camera_binding is not None:
            camera_section = camera_track.add_section()
            camera_section.set_start_frame(-1)
            camera_section.set_end_frame(1)
            camera_binding_id = unreal.MovieSceneObjectBindingID()
            camera_binding_id.set_editor_property("Guid", camera_binding.get_id())
            camera_section.set_editor_property("CameraBindingID", camera_binding_id)
            seq_report["camera_cut_created"] = True
        binding_count = 0
        for actor, card in card_actors:
            if actor is None:
                continue
            binding = sequence.add_possessable(actor)
            card["sequence_binding"]["binding_created"] = binding is not None
            card["sequence_binding"]["binding_id"] = binding_id_text(binding)
            if binding is not None:
                binding_count += 1
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
        seq_report.update({
            "exists": asset_exists(SEQUENCE_PATH),
            "created_or_loaded": state,
            "card_binding_count": binding_count,
        })
        return seq_report, make_attempt(
            "s19_004_render_sequence",
            "two_card_render_sequence_build",
            "succeeded" if seq_report["camera_cut_created"] and binding_count == len(CARD_SPECS) else "failed",
            "two_card_sequence_with_camera_cut" if seq_report["camera_cut_created"] else "render_sequence_partial",
            ["EditorAssetLibrary.delete_asset", "AssetTools.create_asset", "LevelSequence.add_possessable", "MovieSceneCameraCutTrack"],
            SEQUENCE_PATH,
            seq_report,
            None if seq_report["camera_cut_created"] and binding_count == len(CARD_SPECS) else "Camera or card sequence binding was incomplete.",
        )
    except Exception as exc:
        message = error_text(exc)
        return seq_report, make_attempt(
            "s19_004_render_sequence",
            "two_card_render_sequence_build",
            "failed",
            "api_call_failed",
            ["AssetTools.create_asset", "LevelSequence.add_possessable", "MovieSceneCameraCutTrack"],
            SEQUENCE_PATH,
            {"error": message},
            message,
        )


def api_surface() -> dict[str, Any]:
    return {
        "classes": {
            "EditorLevelLibrary": class_exists("EditorLevelLibrary"),
            "EditorAssetLibrary": class_exists("EditorAssetLibrary"),
            "MaterialFactoryNew": class_exists("MaterialFactoryNew"),
            "MaterialEditingLibrary": class_exists("MaterialEditingLibrary"),
            "StaticMeshActor": class_exists("StaticMeshActor"),
            "CineCameraActor": class_exists("CineCameraActor"),
            "LevelSequence": class_exists("LevelSequence"),
            "MovieSceneCameraCutTrack": class_exists("MovieSceneCameraCutTrack"),
            "MovieScene3DTransformTrack": class_exists("MovieScene3DTransformTrack"),
        },
        "methods": {
            "EditorLevelLibrary.new_level": method_exists("EditorLevelLibrary", "new_level"),
            "EditorLevelLibrary.spawn_actor_from_class": method_exists("EditorLevelLibrary", "spawn_actor_from_class"),
            "LevelSequence.add_possessable": method_exists("LevelSequence", "add_possessable"),
        },
    }


def empty_outputs() -> dict[str, Any]:
    return {
        "output_root": "D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s19",
        "manifest_path": "D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s19/s19_two_card_render_manifest.json",
        "files": [],
    }


def placeholder_commandline_job() -> dict[str, Any]:
    return {
        "executor_class": "AmaraToonS19TwoCardMRQExecutor",
        "map": PREVIEW_WORLD_PATH,
        "sequence": f"{SEQUENCE_PATH}.{SEQUENCE_NAME}",
        "output_directory": empty_outputs()["output_root"],
        "file_name_format": "s19_{sequence_name}_{frame_number}",
        "output_resolution": {"x": 640, "y": 360},
        "settings": [],
        "job_created": False,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "error": None,
    }


def placeholder_render_budget() -> dict[str, Any]:
    return {
        "gate_id": "S20_render_budget_manifest",
        "status": "not_started",
        "measured": False,
        "started_at": None,
        "finished_at": None,
        "elapsed_seconds": None,
        "frame_count": 0,
        "seconds_per_frame": None,
        "output_file_count": 0,
        "output_total_bytes": 0,
        "advisory_thresholds": {
            "max_seconds_per_frame": 120.0,
            "max_bytes_per_frame": 5000000,
        },
        "budget_verdict": "S19 setup has not executed the command-line MRQ render yet.",
    }


def build_summary(cards: list[dict[str, Any]], sequence: dict[str, Any], blocker: str | None) -> dict[str, Any]:
    cards_ready = sum(
        1
        for card in cards
        if card["material_asset"]["exists"]
        and card["actor"]["spawned"]
        and card["sequence_binding"]["binding_created"]
    )
    ready = cards_ready == len(CARD_SPECS) and sequence["camera_cut_created"]
    return {
        "highest_evidence_level": "two_card_sequence_bound" if ready else "two_card_setup_blocked",
        "card_count": len(cards),
        "cards_ready": cards_ready,
        "visible_card_count": 0,
        "render_job_created": False,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "output_file_count": 0,
        "output_hash_count": 0,
        "frames_rendered": 0,
        "conclusion": "S19 created two project-owned debug 2D cards and bound them to a render sequence." if ready else "S19 could not fully prepare the two-card 2D FX render sequence.",
        "boundary": "This probe concerns project-owned debug 2D card FX and command-line MRQ visibility. It does not prove final toon art, Odyssey parity, commercial asset clearance, project-owned Niagara visibility, Sim Cache playback, Data Channel payloads, or final-frame production readiness.",
        "primary_blocker": None if ready else blocker or "Two-card setup evidence is incomplete.",
    }


def main() -> None:
    plan = load_plan()
    attempts: list[dict[str, Any]] = []
    render_level, level_attempt = ensure_preview_world()
    attempts.append(level_attempt)
    destroy_probe_actors()
    mesh, mesh_path = load_plane_mesh()
    material_attempt_details = []
    card_actor_pairs: list[tuple[Any, dict[str, Any]]] = []
    operation_resolution_reports: list[dict[str, Any]] = []
    for spec in CARD_SPECS:
        operation, operation_resolution = operation_for_card_spec(plan, spec)
        operation_resolution_reports.append(operation_resolution)
        material, material_report, notes = create_or_load_material(spec)
        material_attempt_details.append({
            "primitive_id": spec["primitive_id"],
            "operation_resolution": operation_resolution,
            "material_asset": material_report,
        })
        actor, card = spawn_card_actor(spec, material, mesh, mesh_path, operation)
        card["material_asset"] = material_report
        card_actor_pairs.append((actor, card))
    attempts.append(make_attempt(
        "s19_002_materials",
        "project_owned_two_card_materials",
        "succeeded" if all(item["material_asset"]["exists"] for item in material_attempt_details) else "failed",
        "two_project_owned_materials",
        ["MaterialFactoryNew", "MaterialEditingLibrary", "EditorAssetLibrary.save_loaded_asset"],
        MATERIAL_DIR,
        {
            "materials": material_attempt_details,
            "operation_resolutions": operation_resolution_reports,
        },
        None if all(item["material_asset"]["exists"] for item in material_attempt_details) else "One or more S19 materials are unavailable.",
    ))
    attempts.append(make_attempt(
        "s19_003_card_actors",
        "two_card_actor_spawn",
        "succeeded" if all(card["actor"]["spawned"] for _actor, card in card_actor_pairs) else "failed",
        "two_card_actors_spawned",
        ["EditorLevelLibrary.spawn_actor_from_class", "StaticMeshActor", "StaticMeshComponent.set_material"],
        PREVIEW_WORLD_PATH,
        {"mesh_path": mesh_path, "cards": [card for _actor, card in card_actor_pairs]},
        None if all(card["actor"]["spawned"] for _actor, card in card_actor_pairs) else "One or more S19 card actors are unavailable.",
    ))
    camera, camera_details = spawn_camera()
    render_sequence, sequence_attempt = create_render_sequence(card_actor_pairs, camera)
    attempts.append(sequence_attempt)
    unreal.EditorLevelLibrary.save_current_level()
    cards = [card for _actor, card in card_actor_pairs]
    blocker = next((attempt["blocker"] for attempt in attempts if attempt["blocker"]), None)
    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "two_card_fx_library_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [spec["primitive_id"] for spec in CARD_SPECS],
        "source_reports": {
            "s17_mrq_commandline": source_report(S17_REPORT),
        },
        "render_level": render_level,
        "render_sequence": render_sequence,
        "camera": camera_details,
        "cards": cards,
        "api_surface": api_surface(),
        "commandline_job": placeholder_commandline_job(),
        "render_budget": placeholder_render_budget(),
        "outputs": empty_outputs(),
        "attempts": attempts,
        "summary": build_summary(cards, render_sequence, blocker),
        "remaining_gates": [
            "Run S19 through the command-line MRQ executor and record PNG/hash/pixel evidence.",
            "Replace debug flat materials with project-owned texture/flipbook art.",
            "Add beauty/debug render-layer separation before claiming production quality.",
            "After S18, bind impact payloads to the sword slash card timing.",
        ],
    }
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S19 two-card FX setup wrote {path}")


main()
