"""Create the S28 flipbook-atlas-backed two-card MRQ setup.

This probe applies the S27 atlas material instances to two project-owned plane
cards, binds them to a one-frame render sequence, and writes a setup report
that the S28 command-line MRQ executor later augments with PNG/hash/pixel
evidence. The card render is static atlas evidence only; it does not drive
flipbook frame-index playback.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S27 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_material_import.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_card_mrq.latest.json")

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_FlipbookAtlasCardMRQProbe"
SEQUENCE_DIR = "/Game/Amara/Toon/Sequencer"
SEQUENCE_NAME = "LS_S28_FlipbookAtlasCardMRQProbe"
SEQUENCE_PATH = f"{SEQUENCE_DIR}/{SEQUENCE_NAME}"
CAMERA_ACTOR_LABEL = "Amara_Toon_S28_RenderCam"
ENGINE_PLANE_CANDIDATES = [
    "/Engine/BasicShapes/Plane",
    "/Engine/BasicShapes/Plane.Plane",
]

CARD_SPECS = [
    {
        "primitive_id": "fx_manga_focus_burst_v1",
        "card_id": "atlas_focus_burst_card",
        "actor_label": "Amara_Toon_S28_FocusBurst_AtlasCard",
        "location": {"x": 0.0, "y": -135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
        "scale": {"x": 2.6, "y": 1.35, "z": 1.0},
        "color_region": "cyan_focus",
    },
    {
        "primitive_id": "fx_sword_slash_arc_v1",
        "card_id": "atlas_sword_slash_card",
        "actor_label": "Amara_Toon_S28_SwordSlash_AtlasCard",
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


def s27_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_MATERIAL_IMPORT", str(DEFAULT_S27)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_CARD_MRQ_OUTPUT", str(DEFAULT_OUTPUT)))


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


def material_binding_by_primitive(s27_report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        item["primitive_id"]: item
        for item in s27_report["material_bindings"]
    }


def texture_import_by_primitive(s27_report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        item["primitive_id"]: item
        for item in s27_report["texture_imports"]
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
        return {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": asset_exists(PREVIEW_WORLD_PATH),
            "status": status,
            "actor_count_after_load": len(unreal.EditorLevelLibrary.get_all_level_actors()),
        }, make_attempt(
            "s28_001_preview_world",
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
            "s28_001_preview_world",
            "preview_world_create_or_load",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        )


def destroy_probe_actors() -> None:
    labels = {CAMERA_ACTOR_LABEL} | {spec["actor_label"] for spec in CARD_SPECS}
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            if actor.get_actor_label() in labels:
                unreal.EditorLevelLibrary.destroy_actor(actor)
        except Exception:
            continue


def spawn_camera() -> tuple[Any, dict[str, Any]]:
    camera_class = unreal.CineCameraActor if class_exists("CineCameraActor") else unreal.CameraActor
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
    texture_import: dict[str, Any],
    mesh: Any,
    mesh_path: str | None,
) -> tuple[Any, dict[str, Any]]:
    material = load_asset(material_binding["material_instance_path"])
    card = {
        "card_id": spec["card_id"],
        "atlas_id": material_binding["atlas_id"],
        "primitive_id": spec["primitive_id"],
        "source_texture_id": material_binding["source_texture_id"],
        "operation_id": operation["operation_id"],
        "actor_label": spec["actor_label"],
        "frame_range": frame_range(operation),
        "texture_asset_path": material_binding["texture_asset_path"],
        "texture_asset_exists": asset_exists(material_binding["texture_asset_path"]),
        "source_atlas_path": texture_import["source_atlas_path"],
        "source_sha256": texture_import["source_sha256"],
        "source_image_metadata": texture_import["source_image_metadata"],
        "material_instance_path": material_binding["material_instance_path"],
        "material_instance_exists": asset_exists(material_binding["material_instance_path"]),
        "scalar_parameters": material_binding["scalar_parameters"],
        "material_applied_to_card": False,
        "sequence_binding_created": False,
        "playback_verified": False,
        "frame_index_driven": False,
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
        if sequence is None:
            raise RuntimeError("Could not create S28 render sequence.")
        set_sequence_range(sequence, 0, 1)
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
            card["sequence_binding_created"] = binding is not None
            card["sequence_binding_id"] = binding_id_text(binding)
            if binding is not None:
                binding_count += 1
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
        seq_report.update({
            "exists": asset_exists(SEQUENCE_PATH),
            "created_or_loaded": state,
            "card_binding_count": binding_count,
        })
        return seq_report, make_attempt(
            "s28_004_render_sequence",
            "flipbook_atlas_card_render_sequence_build",
            "succeeded" if seq_report["camera_cut_created"] and binding_count == len(CARD_SPECS) else "failed",
            "flipbook_atlas_card_sequence_with_camera_cut" if seq_report["camera_cut_created"] else "render_sequence_partial",
            ["EditorAssetLibrary.delete_asset", "AssetTools.create_asset", "LevelSequence.add_possessable", "MovieSceneCameraCutTrack"],
            SEQUENCE_PATH,
            seq_report,
            None if seq_report["camera_cut_created"] and binding_count == len(CARD_SPECS) else "Camera or card sequence binding was incomplete.",
        )
    except Exception as exc:
        message = error_text(exc)
        return seq_report, make_attempt(
            "s28_004_render_sequence",
            "flipbook_atlas_card_render_sequence_build",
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
            "StaticMeshActor": class_exists("StaticMeshActor"),
            "CineCameraActor": class_exists("CineCameraActor"),
            "LevelSequence": class_exists("LevelSequence"),
            "MovieSceneCameraCutTrack": class_exists("MovieSceneCameraCutTrack"),
        },
        "methods": {
            "EditorLevelLibrary.new_level": method_exists("EditorLevelLibrary", "new_level"),
            "EditorLevelLibrary.spawn_actor_from_class": method_exists("EditorLevelLibrary", "spawn_actor_from_class"),
            "LevelSequence.add_possessable": method_exists("LevelSequence", "add_possessable"),
            "StaticMeshComponent.set_material": method_exists("StaticMeshComponent", "set_material"),
        },
    }


def render_budget(output_files: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "gate_id": "S28_flipbook_atlas_card_render_budget_manifest",
        "status": "not_started",
        "measured": False,
        "started_at": None,
        "finished_at": None,
        "elapsed_seconds": None,
        "frame_count": len(output_files),
        "seconds_per_frame": None,
        "output_file_count": len(output_files),
        "output_total_bytes": sum(int(item.get("size_bytes", 0)) for item in output_files),
        "advisory_thresholds": {
            "max_seconds_per_frame": 120.0,
            "max_bytes_per_frame": 5000000,
        },
        "budget_verdict": "S28 setup has not executed the command-line MRQ render yet.",
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s27_report = load_json(s27_path())
    attempts: list[dict[str, Any]] = []
    render_level, level_attempt = ensure_preview_world()
    attempts.append(level_attempt)
    destroy_probe_actors()
    mesh, mesh_path = load_plane_mesh()
    camera, camera_report = spawn_camera()
    material_by_primitive = material_binding_by_primitive(s27_report)
    texture_by_primitive = texture_import_by_primitive(s27_report)
    card_actor_pairs: list[tuple[Any, dict[str, Any]]] = []
    for spec in CARD_SPECS:
        operation = operation_by_primitive(plan, spec["primitive_id"])
        actor, card = spawn_card_actor(
            spec,
            operation,
            material_by_primitive[spec["primitive_id"]],
            texture_by_primitive[spec["primitive_id"]],
            mesh,
            mesh_path,
        )
        card_actor_pairs.append((actor, card))
        attempts.append(make_attempt(
            f"s28_003_card_{spec['card_id']}",
            "flipbook_atlas_card_spawn_and_material_apply",
            "succeeded" if card["material_applied_to_card"] else "failed",
            "flipbook_atlas_material_instance_applied_to_card" if card["material_applied_to_card"] else "api_call_failed",
            ["EditorLevelLibrary.spawn_actor_from_class", "StaticMeshComponent.set_material"],
            card["material_instance_path"],
            card,
            None if card["material_applied_to_card"] else "Card actor, mesh, or material instance was unavailable.",
        ))
    sequence_report, sequence_attempt = create_render_sequence(card_actor_pairs, camera)
    attempts.append(sequence_attempt)
    try:
        unreal.EditorLevelLibrary.save_current_level()
    except Exception:
        pass

    cards = [card for _actor, card in card_actor_pairs]
    applied_count = sum(1 for card in cards if card["material_applied_to_card"])
    output_files: list[dict[str, Any]] = []
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_card_mrq_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s27_flipbook_atlas_material_import": {
                "path": str(s27_path()).replace("\\", "/"),
                "exists": True,
                "evidence_level": s27_report["summary"]["highest_evidence_level"],
                "texture_imports_created": s27_report["summary"]["texture_imports_created"],
                "materials_bound_in_ue": s27_report["summary"]["materials_bound_in_ue"],
                "atlas_parameter_binding_count": s27_report["summary"]["atlas_parameter_binding_count"],
                "playback_verified": s27_report["summary"]["playback_verified"],
                "frames_rendered": s27_report["summary"]["frames_rendered"],
                "mrq_frames_rendered": s27_report["summary"]["mrq_frames_rendered"],
                "atlas_sha256_values": [
                    item["source_sha256"]
                    for item in s27_report["texture_imports"]
                ],
            },
        },
        "render_level": render_level,
        "render_sequence": sequence_report,
        "camera": camera_report,
        "cards": cards,
        "api_surface": api_surface(),
        "commandline_job": {
            "executor_class": "AmaraToonS28FlipbookAtlasCardMRQExecutor",
            "map": PREVIEW_WORLD_PATH,
            "sequence": f"{SEQUENCE_PATH}.{SEQUENCE_NAME}",
            "output_directory": "D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s28",
            "file_name_format": "s28_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": [],
            "job_created": False,
            "render_requested": False,
            "executor_finished": False,
            "executor_success": None,
            "error": None,
        },
        "render_budget": render_budget(output_files),
        "outputs": {
            "output_root": "D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s28",
            "manifest_path": "D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s28/s28_flipbook_atlas_card_render_manifest.json",
            "files": output_files,
        },
        "attempts": attempts,
        "summary": {
            "highest_evidence_level": "flipbook_atlas_card_setup_bound",
            "card_count": len(cards),
            "atlas_backed_card_count": applied_count,
            "visible_card_count": 0,
            "frames_rendered": 0,
            "mrq_frames_rendered": 0,
            "output_hash_count": 0,
            "materials_applied_to_cards": applied_count,
            "playback_verified": False,
            "frame_index_driven": False,
            "boundary": "Static atlas-backed 2D card setup only; does not prove flipbook playback, frame-index animation, MRQ output, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.",
            "primary_blocker": "S28 command-line MRQ render has not run yet.",
        },
        "remaining_gates": [
            "Run the S28 command-line MRQ executor and record PNG/hash/pixel evidence.",
            "Drive flipbook frame index over time and verify material playback.",
            "Add beauty/debug render-layer separation before claiming production quality.",
            "Repeat with Data Channel impact or project-owned visible Niagara when those gates are available.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S28 flipbook-atlas-card setup wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
