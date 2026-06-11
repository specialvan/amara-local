"""Create the S34 flipbook atlas beauty/debug MRQ layer setup.

S34 upgrades the S24 proxy split into fresh UE/MRQ layer output. It creates
two layer maps and two layer sequences:

- beauty: S32 frame-index atlas materials with Sequencer FrameIndex keys.
- debug: S19 project-owned flat debug materials.

The command-line MRQ executor renders both layer sequences and augments this
setup report with output hashes and budget evidence.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S24 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_texture_card_layer_split.latest.json")
DEFAULT_S29 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_frame_index_material.latest.json")
DEFAULT_S32 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_sequencer_parameter_mrq.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_layer_aov_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s34")

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
SEQUENCE_DIR = "/Game/Amara/Toon/Sequencer"
BEAUTY_MAP = f"{PREVIEW_DIR}/LV_FlipbookAtlasBeautyLayerMRQProbe"
DEBUG_MAP = f"{PREVIEW_DIR}/LV_FlipbookAtlasDebugLayerMRQProbe"
BEAUTY_SEQUENCE_NAME = "LS_S34_BeautyLayerMRQProbe"
DEBUG_SEQUENCE_NAME = "LS_S34_DebugLayerMRQProbe"
BEAUTY_SEQUENCE = f"{SEQUENCE_DIR}/{BEAUTY_SEQUENCE_NAME}"
DEBUG_SEQUENCE = f"{SEQUENCE_DIR}/{DEBUG_SEQUENCE_NAME}"
FRAME_INDEX_PARAMETER = "FrameIndex"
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
        "operation_id": "op_dash_focus_lines",
        "card_id": "focus_burst_card",
        "actor_label": "Amara_Toon_S34_FocusBurst_Card",
        "debug_material_path": "/Game/Amara/Toon/Materials/FX2D/M_MangaFocusBurst2D_Debug",
        "location": {"x": 0.0, "y": -135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
        "scale": {"x": 2.6, "y": 1.35, "z": 1.0},
        "color_region": "cyan_focus",
    },
    {
        "primitive_id": "fx_sword_slash_arc_v1",
        "operation_id": "op_slash_arc",
        "card_id": "sword_slash_card",
        "actor_label": "Amara_Toon_S34_SwordSlash_Card",
        "debug_material_path": "/Game/Amara/Toon/Materials/FX2D/M_SwordSlashCard2D_Debug",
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


def s24_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_TEXTURE_CARD_LAYER_SPLIT_REPORT", str(DEFAULT_S24)))


def s29_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_FRAME_INDEX_MATERIAL", str(DEFAULT_S29)))


def s32_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_SEQUENCER_PARAMETER_MRQ", str(DEFAULT_S32)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_LAYER_AOV_MRQ_OUTPUT", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S34_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root: Path) -> Path:
    return root / "s34_layer_aov_mrq_manifest.json"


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


def ensure_preview_world(map_path: str, layer_role: str) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        ensure_directory(PREVIEW_DIR)
        if asset_exists(map_path):
            loaded = unreal.EditorLevelLibrary.load_level(map_path)
            status = "loaded_existing" if loaded else "loaded_existing_unconfirmed"
        else:
            created = unreal.EditorLevelLibrary.new_level(map_path)
            if created:
                unreal.EditorLevelLibrary.save_current_level()
            status = "created" if created else "failed"
        exists = asset_exists(map_path)
        return {
            "asset_path": map_path,
            "layer_role": layer_role,
            "exists": exists,
            "status": status,
            "actor_count_after_load": len(unreal.EditorLevelLibrary.get_all_level_actors()),
        }, make_attempt(
            f"s34_{layer_role}_001_preview_world",
            "flipbook_atlas_layer_preview_world",
            "succeeded" if exists else "failed",
            "preview_world_loaded" if exists else "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            map_path,
            {"exists": exists, "status": status},
            None if exists else "Preview world could not be created or loaded.",
        )
    except Exception as exc:
        message = error_text(exc)
        return {
            "asset_path": map_path,
            "layer_role": layer_role,
            "exists": False,
            "status": "failed",
            "error": message,
        }, make_attempt(
            f"s34_{layer_role}_001_preview_world",
            "flipbook_atlas_layer_preview_world",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            map_path,
            {"error": message},
            message,
        )


def destroy_layer_actors() -> None:
    for actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        label = None
        try:
            label = actor.get_actor_label()
        except Exception:
            pass
        if label and label.startswith("Amara_Toon_S34_"):
            try:
                unreal.EditorLevelLibrary.destroy_actor(actor)
            except Exception:
                pass


def spawn_camera(layer_role: str) -> tuple[Any, dict[str, Any]]:
    camera_class = getattr(unreal, "CineCameraActor", None)
    if camera_class is None:
        return None, {"label": f"Amara_Toon_S34_{layer_role}_RenderCam", "spawned": False, "blocker": "CineCameraActor unavailable"}
    rotator = unreal.Rotator()
    rotator.pitch = -90.0
    camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
        camera_class,
        unreal.Vector(0.0, 0.0, 920.0),
        rotator,
    )
    label = f"Amara_Toon_S34_{layer_role.capitalize()}_RenderCam"
    details = {
        "label": label,
        "path": object_path(camera),
        "class": object_class_name(camera),
        "location": {"x": 0.0, "y": 0.0, "z": 920.0},
        "rotation": {"pitch": -90.0, "yaw": 0.0, "roll": 0.0},
        "spawned": camera is not None,
    }
    if camera is not None:
        camera.set_actor_label(label)
    return camera, details


def frame_index_material_by_primitive(s29_report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        item["primitive_id"]: item
        for item in s29_report["frame_index_materials"]
    }


def material_binding_for_layer(
    spec: dict[str, Any],
    layer_role: str,
    s29_bindings: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    if layer_role == "beauty":
        binding = s29_bindings[spec["primitive_id"]]
        return {
            "material_source": "s32_frame_index_atlas_materials",
            "material_path": binding["frame_index_material_instance_path"],
            "frame_index_parameter": binding.get("frame_index_parameter", FRAME_INDEX_PARAMETER),
            "scalar_parameters": binding.get("scalar_parameters", {}),
        }
    return {
        "material_source": "s19_debug_flat_materials",
        "material_path": spec["debug_material_path"],
        "frame_index_parameter": None,
        "scalar_parameters": {},
    }


def spawn_card_actor(
    spec: dict[str, Any],
    operation: dict[str, Any],
    layer_role: str,
    material_binding: dict[str, Any],
    mesh: Any,
    mesh_path: str | None,
) -> tuple[Any, dict[str, Any]]:
    material = load_asset(material_binding["material_path"])
    card = {
        "card_id": f"{layer_role}_{spec['card_id']}",
        "layer_role": layer_role,
        "primitive_id": spec["primitive_id"],
        "operation_id": operation["operation_id"],
        "actor_label": f"{spec['actor_label']}_{layer_role}",
        "frame_range": frame_range(operation),
        "material_source": material_binding["material_source"],
        "material_path": material_binding["material_path"],
        "material_exists": asset_exists(material_binding["material_path"]),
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
    actor.set_actor_label(card["actor_label"])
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


def frame_number(value: int):
    try:
        return unreal.FrameNumber(int(value))
    except Exception:
        return int(value)


def material_parameter_info():
    if not hasattr(unreal, "MaterialParameterInfo"):
        return FRAME_INDEX_PARAMETER
    info_class = unreal.MaterialParameterInfo
    for constructor in [
        lambda: info_class(unreal.Name(FRAME_INDEX_PARAMETER)) if hasattr(unreal, "Name") else None,
        lambda: info_class(FRAME_INDEX_PARAMETER),
        lambda: info_class(),
    ]:
        try:
            info = constructor()
            if info is None:
                continue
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
        except Exception:
            pass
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


def set_track_material_index(track: Any, index: int) -> None:
    for name in ["material_index", "MaterialIndex"]:
        try:
            track.set_editor_property(name, int(index))
            return
        except Exception:
            pass
    if hasattr(track, "set_material_index"):
        track.set_material_index(int(index))


def add_frame_index_track(binding: Any, card: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    track_report = {
        "layer_role": card["layer_role"],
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
        "blocker": None,
    }
    if card["layer_role"] != "beauty":
        return track_report, None
    track_class = getattr(unreal, "MovieSceneComponentMaterialTrack", None)
    if track_class is None:
        track_report["blocker"] = "MovieSceneComponentMaterialTrack unavailable"
        return track_report, track_report["blocker"]
    if binding is None or not hasattr(binding, "add_track"):
        track_report["blocker"] = "MovieSceneBindingProxy.add_track unavailable"
        return track_report, track_report["blocker"]
    try:
        track = binding.add_track(track_class)
        set_track_material_index(track, 0)
        section = track.add_section()
        if section is None:
            raise RuntimeError("MovieSceneMaterialTrack.add_section returned None")
        section.set_start_frame(0)
        section.set_end_frame(2)
    except Exception as exc:
        track_report["blocker"] = error_text(exc)
        return track_report, track_report["blocker"]
    track_report["track_class"] = object_class_name(track) or track_report["track_class"]
    track_report["section_class"] = object_class_name(section) or track_report["section_class"]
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


def create_render_sequence(
    sequence_name: str,
    sequence_path: str,
    layer_role: str,
    card_actors: list[tuple[Any, dict[str, Any]]],
    camera: Any,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    seq_report = {
        "layer_role": layer_role,
        "asset_path": sequence_path,
        "exists": asset_exists(sequence_path),
        "created_or_loaded": "failed",
        "frame_start": 0,
        "frame_end": 2,
        "camera_cut_created": False,
        "card_binding_count": 0,
        "frame_index_keyframes_created": False,
        "blockers": [],
    }
    track_reports: list[dict[str, Any]] = []
    try:
        ensure_directory(SEQUENCE_DIR)
        if asset_exists(sequence_path):
            unreal.EditorAssetLibrary.delete_asset(sequence_path)
            state = "recreated"
        else:
            state = "created"
        sequence = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            sequence_name,
            SEQUENCE_DIR,
            unreal.LevelSequence,
            unreal.LevelSequenceFactoryNew(),
        )
        if sequence is None:
            raise RuntimeError(f"Could not create {sequence_name}.")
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
        track_count = 0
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
                    track_count += 1
                    card["sequencer_frame_index_driven"] = True
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
        seq_report.update({
            "exists": asset_exists(sequence_path),
            "created_or_loaded": state,
            "card_binding_count": binding_count,
            "frame_index_keyframes_created": layer_role == "beauty" and track_count == len(CARD_SPECS),
        })
        complete = (
            seq_report["camera_cut_created"]
            and binding_count == len(CARD_SPECS)
            and (layer_role != "beauty" or track_count == len(CARD_SPECS))
        )
        return seq_report, track_reports, make_attempt(
            f"s34_{layer_role}_004_render_sequence",
            "flipbook_atlas_layer_render_sequence_build",
            "succeeded" if complete else "blocked",
            "layer_sequence_with_camera_cut" if complete else "layer_sequence_partial",
            [
                "EditorAssetLibrary.delete_asset",
                "AssetTools.create_asset",
                "LevelSequence.add_possessable",
                "MovieSceneCameraCutTrack",
                "MovieSceneComponentMaterialTrack",
            ],
            sequence_path,
            {"sequence": seq_report, "tracks": track_reports},
            None if complete else "; ".join(seq_report["blockers"]) or "Layer sequence setup was incomplete.",
        )
    except Exception as exc:
        message = error_text(exc)
        seq_report["blockers"].append(message)
        return seq_report, track_reports, make_attempt(
            f"s34_{layer_role}_004_render_sequence",
            "flipbook_atlas_layer_render_sequence_build",
            "failed",
            "api_call_failed",
            ["AssetTools.create_asset", "LevelSequence.add_possessable"],
            sequence_path,
            {"error": message, "sequence": seq_report},
            message,
        )


def source_reports(s24: dict[str, Any], s32: dict[str, Any]) -> dict[str, Any]:
    s24_summary = s24["summary"]
    s32_summary = s32["summary"]
    return {
        "s32_flipbook_atlas_sequencer_parameter_mrq": {
            "exists": True,
            "path": str(s32_path()).replace("\\", "/"),
            "evidence_level": s32_summary["highest_evidence_level"],
            "frames_rendered": s32_summary["frames_rendered"],
            "mrq_frames_rendered": s32_summary["mrq_frames_rendered"],
            "unique_output_hash_count": s32_summary["unique_output_hash_count"],
            "sequencer_animation_verified": s32_summary["sequencer_animation_verified"],
            "material_parameter_keyframes_verified": s32_summary["material_parameter_keyframes_verified"],
            "single_mrq_job_verified": s32_summary["single_mrq_job_verified"],
            "render_layer_aov_output": s32_summary["render_layer_aov_output"],
        },
        "s24_texture_card_layer_split": {
            "exists": True,
            "path": str(s24_path()).replace("\\", "/"),
            "evidence_level": s24_summary["highest_evidence_level"],
            "new_frames_rendered": s24_summary["new_frames_rendered"],
        },
    }


def initial_commandline_job(root: Path) -> dict[str, Any]:
    return {
        "executor_class": "AmaraToonS34LayerAOVMRQExecutor",
        "output_directory": str(root).replace("\\", "/"),
        "file_name_format": "s34_{layer}_{sequence_name}_{frame_number}",
        "output_resolution": {"x": 640, "y": 360},
        "settings": [],
        "job_count": 2,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "frame_range": {"start": 0, "end": 2},
        "error": None,
    }


def placeholder_render_budget() -> dict[str, Any]:
    return {
        "gate_id": "S34_flipbook_atlas_layer_aov_render_budget_manifest",
        "status": "not_started",
        "measured": False,
        "layer_count": 2,
        "frame_count": 0,
        "mrq_job_count": 0,
        "output_file_count": 0,
        "output_hash_count": 0,
        "unique_output_hash_count": 0,
        "output_total_bytes": 0,
        "elapsed_seconds": None,
        "average_seconds_per_frame": None,
        "advisory_thresholds": {
            "max_seconds_per_frame": 120.0,
            "max_bytes_per_frame": 5000000,
        },
    }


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
        },
        "methods": {
            "EditorLevelLibrary.new_level": method_exists("EditorLevelLibrary", "new_level"),
            "EditorLevelLibrary.spawn_actor_from_class": method_exists("EditorLevelLibrary", "spawn_actor_from_class"),
            "LevelSequence.add_possessable": method_exists("LevelSequence", "add_possessable"),
            "MovieSceneBindingProxy.add_track": method_exists("MovieSceneBindingProxy", "add_track"),
        },
    }


def layer_summary(layer_role: str, map_path: str, sequence_path: str, cards: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "layer_id": f"{layer_role}_mrq_layer",
        "layer_role": layer_role,
        "render_authority": "ue_mrq_layer_sequence",
        "material_source": "s32_frame_index_atlas_materials" if layer_role == "beauty" else "s19_debug_flat_materials",
        "map": map_path,
        "sequence": f"{sequence_path}.{sequence_path.rsplit('/', 1)[-1]}",
        "frame_count": 0,
        "cards": cards,
        "output_files": [],
        "visible_color_regions": [],
    }


def build_layer(
    *,
    plan: dict[str, Any],
    s29_bindings: dict[str, dict[str, Any]],
    layer_role: str,
    map_path: str,
    sequence_name: str,
    sequence_path: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    attempts: list[dict[str, Any]] = []
    render_level, level_attempt = ensure_preview_world(map_path, layer_role)
    attempts.append(level_attempt)
    destroy_layer_actors()
    mesh, mesh_path = load_plane_mesh()
    camera, camera_report = spawn_camera(layer_role)
    card_actor_pairs: list[tuple[Any, dict[str, Any]]] = []
    for spec in CARD_SPECS:
        operation = operation_by_primitive(plan, spec["primitive_id"])
        binding = material_binding_for_layer(spec, layer_role, s29_bindings)
        actor, card = spawn_card_actor(
            spec,
            operation,
            layer_role,
            binding,
            mesh,
            mesh_path,
        )
        card_actor_pairs.append((actor, card))
        attempts.append(make_attempt(
            f"s34_{layer_role}_003_card_{card['card_id']}",
            "flipbook_atlas_layer_card_spawn_and_material_apply",
            "succeeded" if card["material_applied_to_card"] else "failed",
            "layer_material_applied_to_card" if card["material_applied_to_card"] else "api_call_failed",
            ["EditorLevelLibrary.spawn_actor_from_class", "StaticMeshComponent.set_material"],
            card["material_path"],
            card,
            None if card["material_applied_to_card"] else "Card actor, mesh, or material was unavailable.",
        ))
    sequence_report, track_reports, sequence_attempt = create_render_sequence(
        sequence_name,
        sequence_path,
        layer_role,
        card_actor_pairs,
        camera,
    )
    attempts.append(sequence_attempt)
    try:
        unreal.EditorLevelLibrary.save_current_level()
    except Exception:
        pass
    cards = [card for _actor, card in card_actor_pairs]
    layer = layer_summary(layer_role, map_path, sequence_path, cards)
    return {
        "render_level": render_level,
        "render_sequence": sequence_report,
        "camera": camera_report,
        "cards": cards,
        "tracks": track_reports,
        "attempts": attempts,
        "layer": layer,
    }, {
        "sequence": sequence_report,
        "cards_ready": sum(
            1
            for card in cards
            if card["material_applied_to_card"]
            and card["actor"]["spawned"]
            and card["sequence_binding_created"]
        ),
        "attempts": attempts,
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s24 = load_json(s24_path())
    s29 = load_json(s29_path())
    s32 = load_json(s32_path())
    s29_bindings = frame_index_material_by_primitive(s29)
    root = output_root()
    beauty, beauty_state = build_layer(
        plan=plan,
        s29_bindings=s29_bindings,
        layer_role="beauty",
        map_path=BEAUTY_MAP,
        sequence_name=BEAUTY_SEQUENCE_NAME,
        sequence_path=BEAUTY_SEQUENCE,
    )
    debug, debug_state = build_layer(
        plan=plan,
        s29_bindings=s29_bindings,
        layer_role="debug",
        map_path=DEBUG_MAP,
        sequence_name=DEBUG_SEQUENCE_NAME,
        sequence_path=DEBUG_SEQUENCE,
    )
    all_attempts = beauty["attempts"] + debug["attempts"]
    ready = (
        beauty_state["cards_ready"] == len(CARD_SPECS)
        and debug_state["cards_ready"] == len(CARD_SPECS)
        and beauty["render_sequence"].get("camera_cut_created") is True
        and debug["render_sequence"].get("camera_cut_created") is True
        and beauty["render_sequence"].get("frame_index_keyframes_created") is True
    )
    primary_blocker = None if ready else next((item["blocker"] for item in all_attempts if item.get("blocker")), None) or "S34 layer setup is incomplete."
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_layer_aov_mrq_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": TARGET_PRIMITIVE_IDS,
        "source_reports": source_reports(s24, s32),
        "render_level": {
            "asset_path": BEAUTY_MAP,
            "exists": beauty["render_level"].get("exists") is True and debug["render_level"].get("exists") is True,
            "layer_maps": [beauty["render_level"], debug["render_level"]],
        },
        "render_sequences": [beauty["render_sequence"], debug["render_sequence"]],
        "cameras": [beauty["camera"], debug["camera"]],
        "layers": [beauty["layer"], debug["layer"]],
        "api_surface": api_surface(),
        "commandline_job": initial_commandline_job(root),
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": [],
        },
        "render_budget": placeholder_render_budget(),
        "attempts": all_attempts,
        "summary": {
            "highest_evidence_level": "flipbook_atlas_layer_aov_mrq_render_blocked" if ready else "flipbook_atlas_layer_aov_mrq_setup_blocked",
            "layer_count": 2,
            "beauty_layer_count": 1,
            "debug_layer_count": 1,
            "frames_rendered": 0,
            "mrq_frames_rendered": 0,
            "mrq_job_count": 0,
            "output_hash_count": 0,
            "unique_output_hash_count": 0,
            "output_total_bytes": 0,
            "new_frames_rendered": 0,
            "true_mrq_layer_output": False,
            "render_layer_aov_output": False,
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "S34 setup only; it does not prove UE MRQ layer output, MRG AOV "
                "output, runtime Data Channel receipt, visible Niagara, production "
                "compositing quality, or final toon quality until the command-line "
                "MRQ executor writes fresh layer frames."
            ),
            "primary_blocker": primary_blocker,
        },
        "remaining_gates": [
            "Run the S34 command-line MRQ executor and record fresh beauty/debug layer PNG/hash evidence.",
            "Promote the MRQ layer split into a Movie Render Graph callback/AOV manifest.",
            "Repeat with Data Channel impact-frame evidence.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S34 layer/AOV MRQ setup wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
