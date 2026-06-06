"""Attempt an MRQ preview render for the S13 2D FX layer and hash outputs.

This S16 probe creates a contained one-frame render sequence in the S13 preview
level, configures a Movie Render Queue job, and requests execution through the
PIE executor. If MRQ finishes and writes PNGs before shutdown, the callback
rewrites the report with hashes. If the executor cannot complete in this
startup-script environment, the report remains a structured render-request
blocker instead of claiming output frames.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrq_preview_render_hash.latest.json")
S12_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_manifest_probe.latest.json")
S13_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_image_plate_2d_fx.latest.json")

OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s16")
OUTPUT_MANIFEST = OUTPUT_ROOT / "s16_render_manifest.json"

PREVIEW_WORLD_PATH = "/Game/Amara/Toon/Preview/LV_ImagePlate2DFXProbe"
RENDER_SEQUENCE_DIR = "/Game/Amara/Toon/Sequencer"
RENDER_SEQUENCE_NAME = "LS_S16_ImagePlate2D_RenderProbe"
RENDER_SEQUENCE_PATH = f"{RENDER_SEQUENCE_DIR}/{RENDER_SEQUENCE_NAME}"
MATERIAL_PATH = "/Game/Amara/Toon/Materials/FX2D/M_MangaFocusBurst2D_Debug"
ENGINE_PLANE_CANDIDATES = [
    "/Engine/BasicShapes/Plane",
    "/Engine/BasicShapes/Plane.Plane",
]
PROXY_ACTOR_LABEL = "Amara_Toon_S16_FocusBurst2D_RenderProxy"
CAMERA_ACTOR_LABEL = "Amara_Toon_S16_RenderCam"

GLOBAL_EXECUTOR = None
GLOBAL_REPORT: dict[str, Any] | None = None


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_MRQ_PREVIEW_RENDER_HASH_OUTPUT", str(DEFAULT_OUTPUT)))


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def make_rotator(pitch: float = 0.0, yaw: float = 0.0, roll: float = 0.0):
    rotator = unreal.Rotator()
    rotator.pitch = pitch
    rotator.yaw = yaw
    rotator.roll = roll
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
        unreal.EditorAssetLibrary.save_loaded_asset(material, only_if_is_dirty=False)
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


def target_operation(plan: dict[str, Any]) -> dict[str, Any]:
    return next(
        item for item in plan["operations"]
        if item.get("primitive_id") == "fx_manga_focus_burst_v1"
    )


def source_report(path: Path, key: str) -> dict[str, Any]:
    data = load_json(path)
    evidence = None
    if data:
        evidence = data.get("summary", {}).get("highest_evidence_level")
    return {
        "path": str(path).replace("\\", "/"),
        "exists": data is not None,
        "evidence_level": evidence,
    }


def api_surface() -> dict[str, Any]:
    return {
        "classes": {
            "MoviePipelineQueueSubsystem": class_exists("MoviePipelineQueueSubsystem"),
            "MoviePipelineQueue": class_exists("MoviePipelineQueue"),
            "MoviePipelineExecutorJob": class_exists("MoviePipelineExecutorJob"),
            "MoviePipelinePIEExecutor": class_exists("MoviePipelinePIEExecutor"),
            "MoviePipelineOutputSetting": class_exists("MoviePipelineOutputSetting"),
            "MoviePipelineDeferredPassBase": class_exists("MoviePipelineDeferredPassBase"),
            "MoviePipelineImageSequenceOutput_PNG": class_exists("MoviePipelineImageSequenceOutput_PNG"),
            "LevelSequence": class_exists("LevelSequence"),
            "CineCameraActor": class_exists("CineCameraActor"),
            "StaticMeshActor": class_exists("StaticMeshActor"),
        },
        "methods": {
            "MoviePipelineQueue.allocate_new_job": method_exists("MoviePipelineQueue", "allocate_new_job"),
            "MoviePipelineQueue.delete_all_jobs": method_exists("MoviePipelineQueue", "delete_all_jobs"),
            "MoviePipelineQueueSubsystem.render_queue_with_executor_instance": method_exists("MoviePipelineQueueSubsystem", "render_queue_with_executor_instance"),
            "MoviePipelineExecutorJob.get_configuration": method_exists("MoviePipelineExecutorJob", "get_configuration"),
            "LevelSequence.add_possessable": method_exists("LevelSequence", "add_possessable"),
        },
    }


def load_render_level() -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        if not asset_exists(PREVIEW_WORLD_PATH):
            blocker = f"Preview level does not exist: {PREVIEW_WORLD_PATH}"
            return {
                "asset_path": PREVIEW_WORLD_PATH,
                "exists": False,
            }, make_attempt(
                "mrq_001_load_level",
                "render_level_load",
                "failed",
                "precondition_missing",
                ["EditorAssetLibrary.does_asset_exist"],
                PREVIEW_WORLD_PATH,
                {"reason": blocker},
                blocker,
            )
        loaded = unreal.EditorLevelLibrary.load_level(PREVIEW_WORLD_PATH)
        return {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": bool(loaded) or asset_exists(PREVIEW_WORLD_PATH),
        }, make_attempt(
            "mrq_001_load_level",
            "render_level_load",
            "succeeded" if loaded else "loaded_existing",
            "render_level_loaded",
            ["EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"loaded": bool(loaded)},
            None,
        )
    except Exception as exc:
        message = error_text(exc)
        return {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": asset_exists(PREVIEW_WORLD_PATH),
        }, make_attempt(
            "mrq_001_load_level",
            "render_level_load",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        )


def destroy_actor_by_label(label: str) -> None:
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            if actor.get_actor_label() == label:
                unreal.EditorLevelLibrary.destroy_actor(actor)
        except Exception:
            continue


def load_plane_mesh():
    for candidate in ENGINE_PLANE_CANDIDATES:
        mesh = load_asset(candidate)
        if mesh is not None:
            return mesh, candidate
    return None, None


def setup_render_actors() -> tuple[dict[str, Any], Any, Any]:
    api = [
        "EditorLevelLibrary.spawn_actor_from_class",
        "CineCameraActor",
        "StaticMeshActor",
        "StaticMeshComponent.set_static_mesh",
        "StaticMeshComponent.set_material",
    ]
    try:
        material = load_asset(MATERIAL_PATH)
        mesh, mesh_path = load_plane_mesh()
        if material is None or mesh is None:
            blocker = "S13 material or UE basic plane mesh is unavailable."
            return make_attempt(
                "mrq_002_setup_render_actors",
                "render_actor_setup",
                "skipped_precondition_missing",
                "precondition_missing",
                ["EditorAssetLibrary.load_asset"],
                PREVIEW_WORLD_PATH,
                {"material": MATERIAL_PATH, "mesh_candidates": ENGINE_PLANE_CANDIDATES},
                blocker,
            ), None, None
        material_setup_notes = ensure_material_debug_outputs(material)
        destroy_actor_by_label(PROXY_ACTOR_LABEL)
        destroy_actor_by_label(CAMERA_ACTOR_LABEL)
        proxy = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(0.0, 0.0, 180.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        camera_class = unreal.CineCameraActor if class_exists("CineCameraActor") else unreal.CameraActor
        camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
            camera_class,
            unreal.Vector(0.0, 0.0, 700.0),
            make_rotator(pitch=-90.0),
        )
        if proxy is None or camera is None:
            raise RuntimeError("Failed to spawn render proxy or camera actor.")
        proxy.set_actor_label(PROXY_ACTOR_LABEL)
        proxy.set_actor_scale3d(unreal.Vector(3.2, 1.8, 1.0))
        camera.set_actor_label(CAMERA_ACTOR_LABEL)
        component = proxy.get_component_by_class(unreal.StaticMeshComponent)
        if component is not None:
            component.set_static_mesh(mesh)
            component.set_material(0, material)
        unreal.EditorLevelLibrary.save_current_level()
        return make_attempt(
            "mrq_002_setup_render_actors",
            "render_actor_setup",
            "succeeded",
            "render_proxy_and_camera_spawned",
            api,
            PREVIEW_WORLD_PATH,
            {
                "proxy_actor_label": PROXY_ACTOR_LABEL,
                "proxy_actor_path": object_path(proxy),
                "camera_actor_label": CAMERA_ACTOR_LABEL,
                "camera_actor_path": object_path(camera),
                "mesh_path": mesh_path,
                "material_path": MATERIAL_PATH,
                "material_setup_notes": material_setup_notes,
            },
            None,
        ), proxy, camera
    except Exception as exc:
        message = error_text(exc)
        return make_attempt(
            "mrq_002_setup_render_actors",
            "render_actor_setup",
            "failed",
            "api_call_failed",
            api,
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        ), None, None


def set_sequence_range(sequence, start: int, end: int) -> None:
    sequence.set_display_rate(unreal.FrameRate(numerator=24, denominator=1))
    sequence.set_playback_start(start)
    sequence.set_playback_end(end)


def create_or_load_sequence(proxy: Any, camera: Any) -> tuple[dict[str, Any], dict[str, Any], Any]:
    seq_report = {
        "asset_path": RENDER_SEQUENCE_PATH,
        "exists": asset_exists(RENDER_SEQUENCE_PATH),
        "created_or_loaded": "failed",
        "frame_start": 0,
        "frame_end": 1,
        "camera_actor_label": CAMERA_ACTOR_LABEL,
        "camera_cut_created": False,
        "proxy_binding_created": False,
    }
    api = [
        "AssetTools.create_asset",
        "LevelSequence.add_possessable",
        "MovieSceneCameraCutTrack",
        "MovieScene3DTransformTrack",
    ]
    if proxy is None or camera is None:
        blocker = "Render proxy or camera actor is unavailable."
        return make_attempt(
            "mrq_003_render_sequence",
            "render_sequence_build",
            "skipped_precondition_missing",
            "precondition_missing",
            [],
            RENDER_SEQUENCE_PATH,
            {"reason": blocker},
            blocker,
        ), seq_report, None
    try:
        ensure_directory(RENDER_SEQUENCE_DIR)
        if asset_exists(RENDER_SEQUENCE_PATH):
            sequence = load_asset(RENDER_SEQUENCE_PATH)
            state = "loaded_existing"
        else:
            sequence = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                RENDER_SEQUENCE_NAME,
                RENDER_SEQUENCE_DIR,
                unreal.LevelSequence,
                unreal.LevelSequenceFactoryNew(),
            )
            state = "created" if sequence is not None else "failed"
        if sequence is None:
            raise RuntimeError("Could not create or load render sequence.")
        set_sequence_range(sequence, 0, 1)
        for track in list(sequence.get_tracks()):
            try:
                sequence.remove_track(track)
            except Exception:
                pass
        camera_binding = sequence.add_possessable(camera)
        proxy_binding = sequence.add_possessable(proxy)
        seq_report["proxy_binding_created"] = proxy_binding is not None
        camera_cut_track = sequence.add_track(unreal.MovieSceneCameraCutTrack)
        if camera_cut_track is not None:
            camera_section = camera_cut_track.add_section()
            camera_section.set_start_frame(-1)
            camera_section.set_end_frame(1)
            camera_binding_id = unreal.MovieSceneObjectBindingID()
            camera_binding_id.set_editor_property("Guid", camera_binding.get_id())
            camera_section.set_editor_property("CameraBindingID", camera_binding_id)
            seq_report["camera_cut_created"] = True
        if proxy_binding is not None:
            transform_track = proxy_binding.add_track(unreal.MovieScene3DTransformTrack)
            if transform_track is not None:
                section = transform_track.add_section()
                if section is not None:
                    section.set_range(0, 1)
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
        seq_report.update(
            {
                "exists": asset_exists(RENDER_SEQUENCE_PATH),
                "created_or_loaded": state,
            }
        )
        return make_attempt(
            "mrq_003_render_sequence",
            "render_sequence_build",
            "succeeded" if seq_report["camera_cut_created"] and seq_report["proxy_binding_created"] else "failed",
            "render_sequence_with_camera_cut" if seq_report["camera_cut_created"] else "render_sequence_partial",
            api,
            RENDER_SEQUENCE_PATH,
            seq_report,
            None if seq_report["camera_cut_created"] and seq_report["proxy_binding_created"] else "Camera or proxy binding was not fully created.",
        ), seq_report, sequence
    except Exception as exc:
        message = error_text(exc)
        return make_attempt(
            "mrq_003_render_sequence",
            "render_sequence_build",
            "failed",
            "api_call_failed",
            api,
            RENDER_SEQUENCE_PATH,
            {"error": message},
            message,
        ), seq_report, None


def clean_output_root() -> None:
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    for pattern in ["*.png", "*.jpg", "*.jpeg", "*.exr", "*.json"]:
        for path in OUTPUT_ROOT.glob(pattern):
            try:
                path.unlink()
            except Exception:
                pass


def hash_outputs() -> list[dict[str, Any]]:
    files: list[dict[str, Any]] = []
    if not OUTPUT_ROOT.is_dir():
        return files
    for path in sorted(OUTPUT_ROOT.rglob("*")):
        if not path.is_file() or path.name == OUTPUT_MANIFEST.name:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        files.append({
            "path": str(path).replace("\\", "/"),
            "size_bytes": path.stat().st_size,
            "sha256": digest,
        })
    return files


def build_base_report(
    plan: dict[str, Any],
    operation: dict[str, Any],
    render_level: dict[str, Any],
    sequence_report: dict[str, Any],
    queue_job: dict[str, Any],
    attempts: list[dict[str, Any]],
    output_files: list[dict[str, Any]],
    executor_finished: bool,
    executor_success: bool | None,
    blocker: str | None,
) -> dict[str, Any]:
    hashes = len(output_files)
    if hashes:
        evidence = "mrq_preview_render_hashes"
        conclusion = "S16 produced MRQ preview output files and recorded SHA-256 hashes."
        primary_blocker = None
    elif queue_job["render_requested"]:
        evidence = "mrq_render_requested_no_completion"
        conclusion = "S16 created an MRQ job and requested execution, but no output files were available when the report was written."
        primary_blocker = blocker or "The PIE executor did not finish and flush output files before editor shutdown."
    else:
        evidence = "mrq_render_execution_blocked"
        conclusion = "S16 could not request an MRQ preview render."
        primary_blocker = blocker or queue_job.get("error") or "MRQ render request was not reached."
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "mrq_preview_render_hash_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_id": operation["primitive_id"],
        "target_operation_id": operation["operation_id"],
        "source_reports": {
            "s12_mrg_manifest": source_report(S12_REPORT, "s12"),
            "s13_2d_layer": source_report(S13_REPORT, "s13"),
        },
        "render_level": render_level,
        "render_sequence": sequence_report,
        "queue_job": queue_job,
        "api_surface": api_surface(),
        "outputs": {
            "output_root": str(OUTPUT_ROOT).replace("\\", "/"),
            "manifest_path": str(OUTPUT_MANIFEST).replace("\\", "/"),
            "files": output_files,
        },
        "attempts": attempts,
        "summary": {
            "highest_evidence_level": evidence,
            "render_job_created": bool(queue_job["job_created"]),
            "render_requested": bool(queue_job["render_requested"]),
            "executor_finished": executor_finished,
            "executor_success": executor_success,
            "output_file_count": len(output_files),
            "output_hash_count": hashes,
            "frames_rendered": len(output_files),
            "conclusion": conclusion,
            "boundary": "This probe only concerns MRQ preview execution and output hashes for the S13 debug 2D layer. It does not prove final toon quality, visible project-owned Niagara, Sim Cache playback, Data Channel payloads, commercial asset license clearance, or final-frame production readiness.",
            "primary_blocker": primary_blocker,
        },
        "remaining_gates": [
            "If this run did not produce hashes, execute MRQ through a mode that keeps the editor alive until the PIE executor finishes.",
            "Replace the S13 debug material with project-owned texture or flipbook art.",
            "Add beauty/outline/FX render-layer outputs once MRG graph assets are authored.",
            "After S11/S15, repeat the render with project-owned visible Niagara included.",
        ],
    }


def write_report(report: dict[str, Any]) -> None:
    output = output_path()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    OUTPUT_MANIFEST.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def configure_and_request_render(
    sequence_report: dict[str, Any],
    attempts: list[dict[str, Any]],
) -> dict[str, Any]:
    queue = {
        "job_created": False,
        "render_requested": False,
        "executor_class": None,
        "map": PREVIEW_WORLD_PATH,
        "sequence": RENDER_SEQUENCE_PATH,
        "output_directory": str(OUTPUT_ROOT).replace("\\", "/"),
        "file_name_format": "s16_{sequence_name}_{frame_number}",
        "output_resolution": {"x": 640, "y": 360},
        "settings": [],
        "error": None,
    }
    if not sequence_report["exists"]:
        queue["error"] = "Render sequence does not exist."
        attempts.append(make_attempt(
            "mrq_004_queue_job",
            "mrq_queue_job_configure",
            "skipped_precondition_missing",
            "precondition_missing",
            [],
            RENDER_SEQUENCE_PATH,
            {"reason": queue["error"]},
            queue["error"],
        ))
        return queue
    try:
        clean_output_root()
        subsystem = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
        pipeline_queue = subsystem.get_queue()
        pipeline_queue.delete_all_jobs()
        job = pipeline_queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        job.job_name = "Amara S16 2D Layer Preview Hash"
        job.author = "amara-research"
        job.map = unreal.SoftObjectPath(PREVIEW_WORLD_PATH)
        job.sequence = unreal.SoftObjectPath(RENDER_SEQUENCE_PATH)
        config = job.get_configuration()
        output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
        output_setting.output_resolution = unreal.IntPoint(queue["output_resolution"]["x"], queue["output_resolution"]["y"])
        output_setting.output_directory.set_editor_property("path", queue["output_directory"])
        output_setting.file_name_format = queue["file_name_format"]
        output_setting.override_existing_output = True
        output_setting.handle_frame_count = 0
        output_setting.output_frame_step = 1
        output_setting.use_custom_playback_range = True
        output_setting.custom_start_frame = 0
        output_setting.custom_end_frame = 1
        output_setting.flush_disk_writes_per_shot = True
        render_pass = config.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
        if hasattr(render_pass, "disable_multisample_effects"):
            render_pass.disable_multisample_effects = True
        config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
        queue["settings"] = [
            "MoviePipelineOutputSetting",
            "MoviePipelineDeferredPassBase",
            "MoviePipelineImageSequenceOutput_PNG",
        ]
        queue["job_created"] = True
        attempts.append(make_attempt(
            "mrq_004_queue_job",
            "mrq_queue_job_configure",
            "succeeded",
            "mrq_job_configured",
            [
                "MoviePipelineQueueSubsystem.get_queue",
                "MoviePipelineQueue.delete_all_jobs",
                "MoviePipelineQueue.allocate_new_job",
                "MoviePipelineOutputSetting",
                "MoviePipelineDeferredPassBase",
                "MoviePipelineImageSequenceOutput_PNG",
            ],
            RENDER_SEQUENCE_PATH,
            {
                "job_name": job.job_name,
                "output_directory": queue["output_directory"],
                "use_custom_playback_range": output_setting.use_custom_playback_range,
                "custom_start_frame": output_setting.custom_start_frame,
                "custom_end_frame": output_setting.custom_end_frame,
                "handle_frame_count": output_setting.handle_frame_count,
                "output_frame_step": output_setting.output_frame_step,
                "override_existing_output": output_setting.override_existing_output,
            },
            None,
        ))
        global GLOBAL_EXECUTOR
        GLOBAL_EXECUTOR = unreal.MoviePipelinePIEExecutor(subsystem)
        queue["executor_class"] = object_class_name(GLOBAL_EXECUTOR)
        GLOBAL_EXECUTOR.on_executor_finished_delegate.add_callable_unique(on_queue_finished)
        subsystem.render_queue_with_executor_instance(GLOBAL_EXECUTOR)
        queue["render_requested"] = True
        attempts.append(make_attempt(
            "mrq_005_render_request",
            "mrq_render_request",
            "requested",
            "mrq_render_requested",
            ["MoviePipelineQueueSubsystem.render_queue_with_executor_instance", "MoviePipelinePIEExecutor"],
            RENDER_SEQUENCE_PATH,
            {"executor_class": queue["executor_class"]},
            "The report remains pending until the async executor callback records output files.",
        ))
        return queue
    except Exception as exc:
        message = error_text(exc)
        queue["error"] = message
        attempts.append(make_attempt(
            "mrq_004_queue_job",
            "mrq_queue_job_configure",
            "failed",
            "api_call_failed",
            ["MoviePipelineQueueSubsystem", "MoviePipelinePIEExecutor"],
            RENDER_SEQUENCE_PATH,
            {"error": message},
            message,
        ))
        return queue


def on_queue_finished(executor, success):
    global GLOBAL_REPORT
    try:
        if GLOBAL_REPORT is None:
            return
        output_files = hash_outputs()
        report = build_base_report(
            GLOBAL_REPORT["_plan"],
            GLOBAL_REPORT["_operation"],
            GLOBAL_REPORT["render_level"],
            GLOBAL_REPORT["render_sequence"],
            GLOBAL_REPORT["queue_job"],
            GLOBAL_REPORT["attempts"],
            output_files,
            True,
            bool(success),
            None if output_files else "MRQ executor finished but no output files were found.",
        )
        write_report(report)
        unreal.log(f"Amara S16 MRQ preview render callback wrote {output_path()}")
    except Exception as exc:
        unreal.log_error(f"Amara S16 callback failed: {error_text(exc)}")


def main() -> None:
    plan = load_plan()
    operation = target_operation(plan)
    attempts: list[dict[str, Any]] = []
    render_level, level_attempt = load_render_level()
    attempts.append(level_attempt)
    actor_attempt, proxy, camera = setup_render_actors()
    attempts.append(actor_attempt)
    seq_attempt, seq_report, _sequence = create_or_load_sequence(proxy, camera)
    attempts.append(seq_attempt)
    queue = configure_and_request_render(seq_report, attempts)
    report = build_base_report(
        plan,
        operation,
        render_level,
        seq_report,
        queue,
        attempts,
        hash_outputs(),
        False,
        None,
        None if queue["render_requested"] else queue.get("error"),
    )
    # Stash inputs so the async callback can produce a final report if MRQ finishes.
    report["_plan"] = plan
    report["_operation"] = operation
    global GLOBAL_REPORT
    GLOBAL_REPORT = report
    public_report = dict(report)
    public_report.pop("_plan", None)
    public_report.pop("_operation", None)
    write_report(public_report)
    unreal.log(f"Amara S16 MRQ preview render request wrote {output_path()}")


main()
