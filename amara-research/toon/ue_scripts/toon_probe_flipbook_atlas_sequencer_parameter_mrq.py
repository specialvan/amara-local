"""Create the S32 Sequencer material-parameter MRQ setup.

This probe binds the S29 frame-index material instances to two 2D cards and
attempts to key the FrameIndex scalar through Sequencer material parameter
tracks. It writes setup evidence only; the command-line MRQ executor renders
the keyed sequence and augments the report with PNG/hash/pixel evidence.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S29 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_frame_index_material.latest.json")
DEFAULT_S31 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_runtime_playback_mrq.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_sequencer_parameter_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s32")

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_FlipbookAtlasSequencerParameterMRQProbe"
SEQUENCE_DIR = "/Game/Amara/Toon/Sequencer"
SEQUENCE_NAME = "LS_S32_FlipbookAtlasSequencerParameterMRQProbe"
SEQUENCE_PATH = f"{SEQUENCE_DIR}/{SEQUENCE_NAME}"
CAMERA_ACTOR_LABEL = "Amara_Toon_S32_RenderCam"
FRAME_INDEX_PARAMETER = "FrameIndex"
FRAME_INDEX_SOURCE = "sequencer_material_parameter_track"
ENGINE_PLANE_CANDIDATES = [
    "/Engine/BasicShapes/Plane",
    "/Engine/BasicShapes/Plane.Plane",
]

TARGET_PRIMITIVE_IDS = [
    "fx_manga_focus_burst_v1",
    "fx_sword_slash_arc_v1",
]

CARD_SPECS = [
    {
        "primitive_id": "fx_manga_focus_burst_v1",
        "card_id": "sequencer_focus_burst_card",
        "actor_label": "Amara_Toon_S32_FocusBurst_SequencerCard",
        "location": {"x": 0.0, "y": -135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
        "scale": {"x": 2.6, "y": 1.35, "z": 1.0},
        "color_region": "cyan_focus",
    },
    {
        "primitive_id": "fx_sword_slash_arc_v1",
        "card_id": "sequencer_sword_slash_card",
        "actor_label": "Amara_Toon_S32_SwordSlash_SequencerCard",
        "location": {"x": 0.0, "y": 135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": -34.0, "roll": 0.0},
        "scale": {"x": 3.15, "y": 0.42, "z": 1.0},
        "color_region": "magenta_slash",
    },
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s29_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_FRAME_INDEX_MATERIAL", str(DEFAULT_S29)))


def s31_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_RUNTIME_PLAYBACK_MRQ", str(DEFAULT_S31)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_SEQUENCER_PARAMETER_MRQ_OUTPUT", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S32_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root: Path) -> Path:
    return root / "s32_sequencer_parameter_mrq_manifest.json"


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def make_vector(data: dict[str, float]):
    return unreal.Vector(float(data["x"]), float(data["y"]), float(data["z"]))


def make_rotator_from_dict(data: dict[str, float]):
    rotator = unreal.Rotator()
    rotator.pitch = float(data.get("pitch", 0.0))
    rotator.yaw = float(data.get("yaw", 0.0))
    rotator.roll = float(data.get("roll", 0.0))
    return rotator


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
    blocker: str | None,
) -> dict[str, Any]:
    return {
        "operation_id": operation_id,
        "capability": capability,
        "status": status,
        "evidence_level": evidence_level,
        "api_surface_used": api_surface_used,
        "target_asset_path": target_asset_path,
        "details": details,
        "blocker": blocker,
    }


def operation_by_primitive(plan: dict[str, Any], primitive_id: str) -> dict[str, Any]:
    for operation in plan["operations"]:
        if operation.get("primitive_id") == primitive_id:
            return operation
    raise KeyError(f"missing operation for primitive_id={primitive_id}")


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


def frame_index_material_by_primitive(s29_report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        item["primitive_id"]: item
        for item in s29_report["frame_index_materials"]
    }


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
        exists = asset_exists(PREVIEW_WORLD_PATH)
        return {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": exists,
            "status": status,
            "actor_count_after_load": len(unreal.EditorLevelLibrary.get_all_level_actors()),
        }, make_attempt(
            "s32_001_preview_world",
            "flipbook_atlas_sequencer_parameter_preview_world",
            "succeeded" if exists else "failed",
            "preview_world_loaded" if exists else "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"exists": exists, "status": status},
            None if exists else "Preview world could not be created or loaded.",
        )
    except Exception as exc:
        message = error_text(exc)
        return {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": False,
            "status": "failed",
            "error": message,
        }, make_attempt(
            "s32_001_preview_world",
            "flipbook_atlas_sequencer_parameter_preview_world",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        )


def destroy_probe_actors() -> None:
    for actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        label = None
        try:
            label = actor.get_actor_label()
        except Exception:
            pass
        if label and label.startswith("Amara_Toon_S32_"):
            try:
                unreal.EditorLevelLibrary.destroy_actor(actor)
            except Exception:
                pass


def spawn_camera() -> tuple[Any, dict[str, Any]]:
    camera_class = getattr(unreal, "CineCameraActor", None)
    if camera_class is None:
        return None, {"label": CAMERA_ACTOR_LABEL, "spawned": False, "blocker": "CineCameraActor unavailable"}
    rotator = unreal.Rotator()
    rotator.pitch = -90.0
    camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
        camera_class,
        unreal.Vector(0.0, 0.0, 920.0),
        rotator,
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


def spawn_card_actor(
    spec: dict[str, Any],
    operation: dict[str, Any],
    material_binding: dict[str, Any],
    mesh: Any,
    mesh_path: str | None,
) -> tuple[Any, dict[str, Any]]:
    material = load_asset(material_binding["frame_index_material_instance_path"])
    card = {
        "card_id": spec["card_id"],
        "primitive_id": spec["primitive_id"],
        "source_texture_id": material_binding["source_texture_id"],
        "operation_id": operation["operation_id"],
        "actor_label": spec["actor_label"],
        "frame_range": frame_range(operation),
        "frame_index_parent_material_path": material_binding["frame_index_parent_material_path"],
        "frame_index_parent_material_exists": asset_exists(material_binding["frame_index_parent_material_path"]),
        "frame_index_material_instance_path": material_binding["frame_index_material_instance_path"],
        "frame_index_material_instance_exists": asset_exists(material_binding["frame_index_material_instance_path"]),
        "frame_index_parameter": material_binding["frame_index_parameter"],
        "scalar_parameters": material_binding["scalar_parameters"],
        "material_applied_to_card": False,
        "sequence_binding_created": False,
        "sequencer_frame_index_driven": False,
        "color_region": spec["color_region"],
        "actor": {
            "path": None,
            "class": None,
            "spawned": False,
            "location": spec["location"],
            "rotation": spec["rotation"],
            "scale": spec["scale"],
            "mesh_path": mesh_path,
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
        card["material_applied_to_card"] = True
    card["actor"].update({
        "path": object_path(actor),
        "class": object_class_name(actor),
        "spawned": True,
    })
    return actor, card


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


def set_track_material_index(track: Any, index: int) -> None:
    for name in ["material_index", "MaterialIndex"]:
        try:
            track.set_editor_property(name, int(index))
            return
        except Exception:
            pass
    if hasattr(track, "set_material_index"):
        track.set_material_index(int(index))


def frame_number(value: int):
    try:
        return unreal.FrameNumber(int(value))
    except Exception:
        return int(value)


def material_parameter_info():
    if not hasattr(unreal, "MaterialParameterInfo"):
        return FRAME_INDEX_PARAMETER
    info_class = unreal.MaterialParameterInfo
    constructors = []
    if hasattr(unreal, "Name"):
        try:
            constructors.append(lambda: info_class(unreal.Name(FRAME_INDEX_PARAMETER)))
        except Exception:
            pass
    constructors.extend([
        lambda: info_class(FRAME_INDEX_PARAMETER),
        lambda: info_class(),
    ])
    last_error = None
    for constructor in constructors:
        try:
            info = constructor()
            for name in ["name", "Name"]:
                try:
                    info.set_editor_property(name, FRAME_INDEX_PARAMETER)
                    return info
                except Exception:
                    pass
            try:
                info.name = FRAME_INDEX_PARAMETER
            except Exception:
                pass
            return info
        except Exception as exc:
            last_error = exc
    if last_error:
        raise last_error
    return FRAME_INDEX_PARAMETER


def scalar_key_arguments(frame: int, value: float) -> list[tuple[Any, ...]]:
    frame_value = frame_number(frame)
    parameter_info = material_parameter_info()
    args: list[tuple[Any, ...]] = [
        (parameter_info, frame_value, float(value), "", ""),
        (FRAME_INDEX_PARAMETER, frame_value, float(value)),
        (FRAME_INDEX_PARAMETER, int(frame), float(value)),
    ]
    if hasattr(unreal, "Name"):
        try:
            args.insert(0, (unreal.Name(FRAME_INDEX_PARAMETER), frame_value, float(value)))
        except Exception:
            pass
    return args


def add_scalar_parameter_key(target: Any, frame: int, value: float) -> tuple[bool, str | None]:
    method = getattr(target, "add_scalar_parameter_key", None)
    if method is None:
        return False, "add_scalar_parameter_key unavailable"
    errors: list[str] = []
    for args in scalar_key_arguments(frame, value):
        try:
            method(*args)
            return True, None
        except Exception as exc:
            errors.append(error_text(exc))
    return False, "; ".join(errors)


def add_frame_index_track(binding: Any, card: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    track_report = {
        "primitive_id": card["primitive_id"],
        "actor_label": card["actor_label"],
        "binding_id": card.get("sequence_binding_id"),
        "track_class": "MovieSceneComponentMaterialTrack",
        "section_class": "MovieSceneParameterSection",
        "material_index": 0,
        "parameter_name": FRAME_INDEX_PARAMETER,
        "keyframes": [],
        "keyframe_count": 0,
        "frame_index_keyframes_created": False,
        "api_surface_used": [
            "LevelSequence.add_possessable",
            "MovieSceneBindingProxy.add_track",
            "MovieSceneComponentMaterialTrack",
            "MovieSceneParameterSection.add_scalar_parameter_key",
        ],
        "blocker": None,
    }
    track_class = getattr(unreal, "MovieSceneComponentMaterialTrack", None)
    if track_class is None:
        track_report["blocker"] = "MovieSceneComponentMaterialTrack unavailable"
        return track_report, track_report["blocker"]
    if binding is None or not hasattr(binding, "add_track"):
        track_report["blocker"] = "MovieSceneBindingProxy.add_track unavailable"
        return track_report, track_report["blocker"]
    try:
        track = binding.add_track(track_class)
    except Exception as exc:
        track_report["blocker"] = error_text(exc)
        return track_report, track_report["blocker"]
    if track is None:
        track_report["blocker"] = "MovieSceneBindingProxy.add_track returned None"
        return track_report, track_report["blocker"]
    track_report["track_class"] = object_class_name(track) or track_report["track_class"]
    try:
        set_track_material_index(track, 0)
    except Exception:
        pass
    try:
        section = track.add_section()
    except Exception as exc:
        track_report["blocker"] = error_text(exc)
        return track_report, track_report["blocker"]
    if section is None:
        track_report["blocker"] = "MovieSceneMaterialTrack.add_section returned None"
        return track_report, track_report["blocker"]
    track_report["section_class"] = object_class_name(section) or track_report["section_class"]
    try:
        section.set_start_frame(0)
        section.set_end_frame(2)
    except Exception:
        pass
    keyframes = []
    for frame, value in [(0, 0.0), (1, 1.0)]:
        ok, error = add_scalar_parameter_key(track, frame, value)
        if not ok:
            ok, error = add_scalar_parameter_key(section, frame, value)
        if not ok:
            track_report["blocker"] = error
            return track_report, error
        keyframes.append({"frame_number": frame, "value": value})
    track_report["keyframes"] = keyframes
    track_report["keyframe_count"] = len(keyframes)
    track_report["frame_index_keyframes_created"] = True
    return track_report, None


def create_render_sequence(card_actors: list[tuple[Any, dict[str, Any]]], camera: Any) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    seq_report = {
        "asset_path": SEQUENCE_PATH,
        "exists": asset_exists(SEQUENCE_PATH),
        "created_or_loaded": "failed",
        "frame_start": 0,
        "frame_end": 2,
        "camera_actor_label": CAMERA_ACTOR_LABEL,
        "camera_cut_created": False,
        "card_binding_count": 0,
        "sequencer_material_parameter_tracks": 0,
        "frame_index_keyframes_created": False,
        "frame_index_parameter": FRAME_INDEX_PARAMETER,
        "frame_index_source": FRAME_INDEX_SOURCE,
        "blockers": [],
    }
    track_reports: list[dict[str, Any]] = []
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
        if sequence is None:
            raise RuntimeError("Could not create S32 render sequence.")
        set_sequence_range(sequence, 0, 2)
        camera_binding = sequence.add_possessable(camera)
        camera_track = sequence.add_track(unreal.MovieSceneCameraCutTrack)
        if camera_track is not None and camera_binding is not None:
            camera_section = camera_track.add_section()
            camera_section.set_start_frame(-1)
            camera_section.set_end_frame(2)
            camera_binding_id = unreal.MovieSceneObjectBindingID()
            camera_binding_id.set_editor_property("Guid", camera_binding.get_id())
            camera_section.set_editor_property("CameraBindingID", camera_binding_id)
            seq_report["camera_cut_created"] = True
        binding_count = 0
        material_track_count = 0
        for actor, card in card_actors:
            if actor is None:
                continue
            binding = sequence.add_possessable(actor)
            card["sequence_binding_created"] = binding is not None
            card["sequence_binding_id"] = binding_id_text(binding)
            if binding is not None:
                binding_count += 1
                track_report, blocker = add_frame_index_track(binding, card)
                track_reports.append(track_report)
                if blocker:
                    seq_report["blockers"].append(f"{card['primitive_id']}: {blocker}")
                elif track_report["frame_index_keyframes_created"]:
                    material_track_count += 1
                    card["sequencer_frame_index_driven"] = True
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
        seq_report.update({
            "exists": asset_exists(SEQUENCE_PATH),
            "created_or_loaded": state,
            "card_binding_count": binding_count,
            "sequencer_material_parameter_tracks": material_track_count,
            "frame_index_keyframes_created": material_track_count == len(CARD_SPECS),
        })
        complete = (
            seq_report["camera_cut_created"]
            and binding_count == len(CARD_SPECS)
            and material_track_count == len(CARD_SPECS)
        )
        return seq_report, track_reports, make_attempt(
            "s32_004_render_sequence",
            "flipbook_atlas_sequencer_parameter_render_sequence_build",
            "succeeded" if complete else "blocked",
            "sequencer_material_parameter_keyframes_created" if complete else "sequencer_material_parameter_api_blocked",
            [
                "EditorAssetLibrary.delete_asset",
                "AssetTools.create_asset",
                "LevelSequence.add_possessable",
                "MovieSceneCameraCutTrack",
                "MovieSceneComponentMaterialTrack",
                "MovieSceneParameterSection.add_scalar_parameter_key",
            ],
            SEQUENCE_PATH,
            {"sequence": seq_report, "tracks": track_reports},
            None if complete else "; ".join(seq_report["blockers"]) or "Sequencer material parameter track setup was incomplete.",
        )
    except Exception as exc:
        message = error_text(exc)
        seq_report["blockers"].append(message)
        return seq_report, track_reports, make_attempt(
            "s32_004_render_sequence",
            "flipbook_atlas_sequencer_parameter_render_sequence_build",
            "failed",
            "api_call_failed",
            ["AssetTools.create_asset", "LevelSequence.add_possessable", "MovieSceneComponentMaterialTrack"],
            SEQUENCE_PATH,
            {"error": message, "sequence": seq_report},
            message,
        )


def api_surface() -> dict[str, Any]:
    return {
        "classes": {
            "EditorLevelLibrary": class_exists("EditorLevelLibrary"),
            "EditorAssetLibrary": class_exists("EditorAssetLibrary"),
            "StaticMeshActor": class_exists("StaticMeshActor"),
            "CineCameraActor": class_exists("CineCameraActor"),
            "LevelSequence": class_exists("LevelSequence"),
            "MovieSceneCameraCutTrack": class_exists("MovieSceneCameraCutTrack"),
            "MovieSceneComponentMaterialTrack": class_exists("MovieSceneComponentMaterialTrack"),
            "MovieSceneMaterialTrack": class_exists("MovieSceneMaterialTrack"),
            "MovieSceneParameterSection": class_exists("MovieSceneParameterSection"),
        },
        "methods": {
            "EditorLevelLibrary.new_level": method_exists("EditorLevelLibrary", "new_level"),
            "EditorLevelLibrary.spawn_actor_from_class": method_exists("EditorLevelLibrary", "spawn_actor_from_class"),
            "LevelSequence.add_possessable": method_exists("LevelSequence", "add_possessable"),
            "MovieSceneBindingProxy.add_track": method_exists("MovieSceneBindingProxy", "add_track"),
            "MovieSceneParameterSection.add_scalar_parameter_key": method_exists("MovieSceneParameterSection", "add_scalar_parameter_key"),
            "StaticMeshComponent.set_material": method_exists("StaticMeshComponent", "set_material"),
        },
    }


def initial_commandline_job(root: Path) -> dict[str, Any]:
    return {
        "executor_class": "AmaraToonS32SequencerParameterMRQExecutor",
        "map": PREVIEW_WORLD_PATH,
        "sequence": f"{SEQUENCE_PATH}.{SEQUENCE_NAME}",
        "output_directory": str(root).replace("\\", "/"),
        "file_name_format": "s32_{sequence_name}_{frame_number}",
        "output_resolution": {"x": 640, "y": 360},
        "settings": [],
        "job_created": False,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "single_mrq_job": True,
        "frame_range": {"start": 0, "end": 2},
        "error": None,
    }


def source_reports(s29: dict[str, Any], s31: dict[str, Any]) -> dict[str, Any]:
    s29_summary = s29["summary"]
    s31_summary = s31["summary"]
    return {
        "s29_flipbook_atlas_frame_index_material": {
            "path": str(s29_path()).replace("\\", "/"),
            "exists": True,
            "evidence_level": s29_summary["highest_evidence_level"],
            "frame_index_material_count": s29_summary["frame_index_material_count"],
            "frame_index_graph_bound_count": s29_summary["frame_index_graph_bound_count"],
            "frame_index_parameter_binding_count": s29_summary["frame_index_parameter_binding_count"],
            "playback_verified": s29_summary["playback_verified"],
            "frames_rendered": s29_summary["frames_rendered"],
            "mrq_frames_rendered": s29_summary["mrq_frames_rendered"],
        },
        "s31_flipbook_atlas_runtime_playback_mrq": {
            "path": str(s31_path()).replace("\\", "/"),
            "exists": True,
            "evidence_level": s31_summary["highest_evidence_level"],
            "frames_rendered": s31_summary["frames_rendered"],
            "mrq_frames_rendered": s31_summary["mrq_frames_rendered"],
            "unique_output_hash_count": s31_summary["unique_output_hash_count"],
            "runtime_playback_verified": s31_summary["runtime_playback_verified"],
            "single_mrq_job_verified": s31_summary["single_mrq_job_verified"],
            "sequencer_animation_verified": s31_summary["sequencer_animation_verified"],
            "render_layer_aov_output": s31_summary["render_layer_aov_output"],
        },
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s29 = load_json(s29_path())
    s31 = load_json(s31_path())
    attempts: list[dict[str, Any]] = []
    root = output_root()
    render_level, level_attempt = ensure_preview_world()
    attempts.append(level_attempt)
    destroy_probe_actors()
    mesh, mesh_path = load_plane_mesh()
    camera, camera_report = spawn_camera()
    material_by_primitive = frame_index_material_by_primitive(s29)
    card_actor_pairs: list[tuple[Any, dict[str, Any]]] = []
    for spec in CARD_SPECS:
        operation = operation_by_primitive(plan, spec["primitive_id"])
        actor, card = spawn_card_actor(
            spec,
            operation,
            material_by_primitive[spec["primitive_id"]],
            mesh,
            mesh_path,
        )
        card_actor_pairs.append((actor, card))
        attempts.append(make_attempt(
            f"s32_003_card_{spec['card_id']}",
            "flipbook_atlas_sequencer_parameter_card_spawn_and_material_apply",
            "succeeded" if card["material_applied_to_card"] else "failed",
            "frame_index_material_instance_applied_to_card" if card["material_applied_to_card"] else "api_call_failed",
            ["EditorLevelLibrary.spawn_actor_from_class", "StaticMeshComponent.set_material"],
            card["frame_index_material_instance_path"],
            card,
            None if card["material_applied_to_card"] else "Card actor, mesh, or frame-index material instance was unavailable.",
        ))
    sequence_report, track_reports, sequence_attempt = create_render_sequence(card_actor_pairs, camera)
    attempts.append(sequence_attempt)
    try:
        unreal.EditorLevelLibrary.save_current_level()
    except Exception:
        pass

    cards = [card for _actor, card in card_actor_pairs]
    sequencer_ready = (
        sequence_report.get("frame_index_keyframes_created") is True
        and int(sequence_report.get("sequencer_material_parameter_tracks", 0)) == len(CARD_SPECS)
    )
    evidence = (
        "flipbook_atlas_sequencer_parameter_mrq_render_blocked"
        if sequencer_ready
        else "flipbook_atlas_sequencer_parameter_mrq_api_blocked"
    )
    primary_blocker = (
        "S32 command-line MRQ executor has not run yet."
        if sequencer_ready
        else "; ".join(sequence_report.get("blockers", [])) or "Sequencer material parameter track/keyframe API surface is unavailable or incomplete."
    )
    boundary = (
        "Sequencer-driven material parameter MRQ setup only; does not prove "
        "runtime Data Channel receipt, visible Niagara, true render layers, "
        "AOV output, production compositing quality, or final toon quality."
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_sequencer_parameter_mrq_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": TARGET_PRIMITIVE_IDS,
        "source_reports": source_reports(s29, s31),
        "render_level": render_level,
        "render_sequence": sequence_report,
        "camera": camera_report,
        "cards": cards,
        "api_surface": api_surface(),
        "sequencer_material_parameter_tracks": track_reports,
        "commandline_job": initial_commandline_job(root),
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": [],
        },
        "sequencer_playback_analysis": {
            "frame_index_source": FRAME_INDEX_SOURCE,
            "sequence_display_rate": 24,
            "frame_index_values": [],
            "hash_delta_verified": False,
            "pixel_delta_verified": False,
            "material_parameter_keyframes_verified": sequencer_ready,
            "single_mrq_job_verified": False,
            "unique_output_hash_count": 0,
        },
        "attempts": attempts,
        "summary": {
            "highest_evidence_level": evidence,
            "frames_rendered": 0,
            "mrq_frames_rendered": 0,
            "output_hash_count": 0,
            "unique_output_hash_count": 0,
            "visible_card_count": 0,
            "sequencer_animation_verified": False,
            "material_parameter_keyframes_verified": sequencer_ready,
            "single_mrq_job_verified": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "render_layer_aov_output": False,
            "final_toon_quality_verified": False,
            "boundary": boundary,
            "primary_blocker": primary_blocker,
        },
        "remaining_gates": [
            "Run the S32 command-line MRQ executor and record at least two Sequencer-keyed FrameIndex outputs.",
            "Promote verified Sequencer material-parameter playback into true beauty/debug render-layer or AOV output.",
            "Repeat with Data Channel impact or project-owned visible Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S32 Sequencer parameter MRQ setup wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
