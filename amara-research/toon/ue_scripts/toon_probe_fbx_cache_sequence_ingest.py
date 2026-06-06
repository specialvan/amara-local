"""Probe a clean-room classic-CG cache ingest path into Sequencer.

This S18A probe does not import private DCC assets. It reads a project-owned
JSON cache fixture, hashes it, creates a preview world, spawns a proxy character
and camera, binds them to an existing shot LevelSequence, and writes an ingest
manifest. The goal is to prove the governance path for Malanca/M2-style
FBX/cache -> Sequencer ingest, not real character animation quality.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import unreal


ROOT = Path("D:/workspace/ue5-niagara/amara-research")
DEFAULT_PLAN = ROOT / "toon/fixtures/operation_plan.three_shot_vfx.sample.json"
DEFAULT_CACHE = ROOT / "toon/fixtures/fbx_cache_sequence_ingest.sample.json"
DEFAULT_OUTPUT = ROOT / "toon/ue_fbx_cache_sequence_ingest.latest.json"
DEFAULT_INGEST_MANIFEST = ROOT / "outputs/toon/ingest/S18A_fbx_cache_sequence_ingest_manifest.json"

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_FbxCacheIngestProbe"
ENGINE_CUBE_CANDIDATES = [
    "/Engine/BasicShapes/Cube",
    "/Engine/BasicShapes/Cube.Cube",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def cache_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FBX_CACHE_INGEST_FIXTURE", str(DEFAULT_CACHE)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FBX_CACHE_INGEST_OUTPUT", str(DEFAULT_OUTPUT)))


def ingest_manifest_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FBX_CACHE_INGEST_MANIFEST", str(DEFAULT_INGEST_MANIFEST)))


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def vector(values: list[float]) -> unreal.Vector:
    return unreal.Vector(float(values[0]), float(values[1]), float(values[2]))


def rotator(values: list[float]) -> unreal.Rotator:
    return unreal.Rotator(float(values[0]), float(values[1]), float(values[2]))


def transform_from_payload(payload: dict[str, Any]) -> tuple[unreal.Vector, unreal.Rotator, unreal.Vector]:
    return vector(payload["location"]), rotator(payload["rotation"]), vector(payload["scale"])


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


def target_shot(plan: dict[str, Any], cache: dict[str, Any]) -> dict[str, Any]:
    return next(shot for shot in plan["shots"] if shot["shot_id"] == cache["shot_id"])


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
        actor_count = len(unreal.EditorLevelLibrary.get_all_level_actors())
        world = {
            "asset_path": PREVIEW_WORLD_PATH,
            "exists": asset_exists(PREVIEW_WORLD_PATH),
            "status": status,
            "actor_count_after_setup": actor_count,
            "error": None if status != "failed" else "EditorLevelLibrary could not create/load level.",
        }
        return world, make_attempt(
            "fbx_ingest_002_preview_world",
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
            {"actor_count_after_setup": actor_count},
            world["error"],
        )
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
            "fbx_ingest_002_preview_world",
            "preview_world_create_or_load",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.new_level", "EditorLevelLibrary.load_level"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        )


def destroy_existing_actor(label: str) -> None:
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            if actor.get_actor_label() == label:
                unreal.EditorLevelLibrary.destroy_actor(actor)
        except Exception:
            continue


def load_cube_mesh():
    for candidate in ENGINE_CUBE_CANDIDATES:
        mesh = load_asset(candidate)
        if mesh is not None:
            return mesh, candidate
    return None, None


def spawn_character_proxy(cache: dict[str, Any], world_ok: bool) -> tuple[dict[str, Any], dict[str, Any], Any]:
    payload = cache["character_proxy"]
    actor_info = {
        "actor_label": payload["actor_label"],
        "actor_class": None,
        "actor_path": None,
        "spawned": False,
        "source_policy": payload["import_policy"],
        "transform_key_count_requested": len(payload.get("transform_keys", [])),
        "transform_section_created": False,
        "error": None,
    }
    if not world_ok:
        blocker = "Preview world is unavailable."
        actor_info["error"] = blocker
        return make_attempt(
            "fbx_ingest_003_character_proxy",
            "character_proxy_actor_spawn",
            "skipped_precondition_missing",
            "precondition_missing",
            [],
            PREVIEW_WORLD_PATH,
            {"reason": blocker},
            blocker,
        ), actor_info, None
    mesh, mesh_path = load_cube_mesh()
    if mesh is None:
        blocker = "Could not load UE engine basic cube mesh."
        actor_info["error"] = blocker
        return make_attempt(
            "fbx_ingest_003_character_proxy",
            "character_proxy_actor_spawn",
            "failed",
            "api_call_failed",
            ["EditorAssetLibrary.load_asset"],
            PREVIEW_WORLD_PATH,
            {"mesh_candidates": ENGINE_CUBE_CANDIDATES},
            blocker,
        ), actor_info, None
    try:
        destroy_existing_actor(payload["actor_label"])
        location, rotation, scale = transform_from_payload(payload["initial_transform"])
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            location,
            rotation,
        )
        if actor is None:
            raise RuntimeError("spawn_actor_from_class returned None")
        actor.set_actor_label(payload["actor_label"])
        actor.set_actor_scale3d(scale)
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is not None:
            component.set_static_mesh(mesh)
        unreal.EditorLevelLibrary.save_current_level()
        actor_info.update(
            {
                "actor_class": object_class_name(actor),
                "actor_path": object_path(actor),
                "spawned": True,
            }
        )
        return make_attempt(
            "fbx_ingest_003_character_proxy",
            "character_proxy_actor_spawn",
            "succeeded",
            "character_proxy_actor_spawned",
            [
                "EditorLevelLibrary.spawn_actor_from_class",
                "StaticMeshActor",
                "StaticMeshComponent.set_static_mesh",
            ],
            PREVIEW_WORLD_PATH,
            {
                "actor_label": payload["actor_label"],
                "actor_path": object_path(actor),
                "mesh_path": mesh_path,
                "requested_transform_keys": len(payload.get("transform_keys", [])),
            },
            None,
        ), actor_info, actor
    except Exception as exc:
        message = error_text(exc)
        actor_info["error"] = message
        return make_attempt(
            "fbx_ingest_003_character_proxy",
            "character_proxy_actor_spawn",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.spawn_actor_from_class", "StaticMeshActor"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        ), actor_info, None


def camera_class():
    if hasattr(unreal, "CineCameraActor"):
        return unreal.CineCameraActor
    if hasattr(unreal, "CameraActor"):
        return unreal.CameraActor
    return None


def spawn_camera_proxy(cache: dict[str, Any], world_ok: bool) -> tuple[dict[str, Any], dict[str, Any], Any]:
    payload = cache["camera_cache"]
    actor_info = {
        "actor_label": payload["actor_label"],
        "actor_class": None,
        "actor_path": None,
        "spawned": False,
        "source_policy": "project_owned_camera_cache_proxy",
        "transform_key_count_requested": len(payload.get("transform_keys", [])),
        "transform_section_created": False,
        "error": None,
    }
    cls = camera_class()
    if not world_ok or cls is None:
        blocker = "Preview world or camera actor class is unavailable."
        actor_info["error"] = blocker
        return make_attempt(
            "fbx_ingest_004_camera_proxy",
            "camera_cache_actor_spawn",
            "skipped_precondition_missing" if cls is not None else "failed",
            "precondition_missing",
            [],
            PREVIEW_WORLD_PATH,
            {"camera_class_available": cls is not None},
            blocker,
        ), actor_info, None
    try:
        destroy_existing_actor(payload["actor_label"])
        location, rotation, scale = transform_from_payload(payload["initial_transform"])
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(cls, location, rotation)
        if actor is None:
            raise RuntimeError("spawn_actor_from_class returned None")
        actor.set_actor_label(payload["actor_label"])
        actor.set_actor_scale3d(scale)
        lens_notes: list[str] = []
        try:
            component = actor.get_cine_camera_component()
            if hasattr(component, "set_current_focal_length"):
                component.set_current_focal_length(float(payload["lens_mm"]))
                lens_notes.append("set_current_focal_length")
            else:
                component.set_editor_property("current_focal_length", float(payload["lens_mm"]))
                lens_notes.append("set_editor_property_current_focal_length")
        except Exception as exc:
            lens_notes.append(f"lens_setup_skipped:{error_text(exc)}")
        unreal.EditorLevelLibrary.save_current_level()
        actor_info.update(
            {
                "actor_class": object_class_name(actor),
                "actor_path": object_path(actor),
                "spawned": True,
            }
        )
        return make_attempt(
            "fbx_ingest_004_camera_proxy",
            "camera_cache_actor_spawn",
            "succeeded",
            "camera_cache_actor_spawned",
            ["EditorLevelLibrary.spawn_actor_from_class", object_class_name(actor) or "CameraActor"],
            PREVIEW_WORLD_PATH,
            {
                "actor_label": payload["actor_label"],
                "actor_path": object_path(actor),
                "lens_mm": payload["lens_mm"],
                "lens_notes": lens_notes,
                "requested_transform_keys": len(payload.get("transform_keys", [])),
            },
            None,
        ), actor_info, actor
    except Exception as exc:
        message = error_text(exc)
        actor_info["error"] = message
        return make_attempt(
            "fbx_ingest_004_camera_proxy",
            "camera_cache_actor_spawn",
            "failed",
            "api_call_failed",
            ["EditorLevelLibrary.spawn_actor_from_class"],
            PREVIEW_WORLD_PATH,
            {"error": message},
            message,
        ), actor_info, None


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


def add_transform_section(sequence: Any, binding: Any, keys: list[dict[str, Any]], frame_start: int, frame_end: int) -> tuple[bool, bool, int, str | None]:
    track_created = False
    section_created = False
    keys_written = 0
    try:
        track = binding.add_track(unreal.MovieScene3DTransformTrack)
        track_created = track is not None
        if track is None:
            return track_created, section_created, keys_written, "MovieScene3DTransformTrack was not created."
        section = track.add_section()
        section_created = section is not None
        if section is None:
            return track_created, section_created, keys_written, "Transform section was not created."
        section.set_range(frame_start, frame_end)
        # Best-effort key materialization. Some UE Python builds expose channels,
        # but channel naming/order is not stable enough to make this a hard gate.
        channels = []
        try:
            channels = list(section.get_channels())
        except Exception:
            channels = []
        if len(channels) >= 9:
            for key in keys:
                values = (
                    list(key["location"])
                    + list(key["rotation"])
                    + list(key["scale"])
                )
                for channel, value in zip(channels[:9], values):
                    try:
                        channel.add_key(unreal.FrameNumber(int(key["frame"])), float(value))
                        keys_written += 1
                    except Exception:
                        pass
        return track_created, section_created, keys_written, None
    except Exception as exc:
        return track_created, section_created, keys_written, error_text(exc)


def bind_actor(sequence: Any, actor: Any, actor_label: str, keys: list[dict[str, Any]], frame_start: int, frame_end: int) -> dict[str, Any]:
    detail = {
        "actor_label": actor_label,
        "binding_created": False,
        "binding_id": None,
        "track_created": False,
        "section_created": False,
        "transform_key_count_requested": len(keys),
        "transform_key_count_written": 0,
        "error": None,
    }
    if sequence is None or actor is None:
        detail["error"] = "Sequence or actor is unavailable."
        return detail
    try:
        binding = sequence.add_possessable(actor)
        detail["binding_created"] = binding is not None
        detail["binding_id"] = binding_id_text(binding)
        if binding is not None and hasattr(binding, "set_display_name"):
            binding.set_display_name(actor_label)
        track_created, section_created, keys_written, error = add_transform_section(
            sequence,
            binding,
            keys,
            frame_start,
            frame_end,
        )
        detail["track_created"] = track_created
        detail["section_created"] = section_created
        detail["transform_key_count_written"] = keys_written
        detail["error"] = error
        return detail
    except Exception as exc:
        detail["error"] = error_text(exc)
        return detail


def bind_to_sequence(shot: dict[str, Any], cache: dict[str, Any], character_actor: Any, camera_actor: Any, source_hash: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    frame_start, frame_end = cache["frame_range"]
    binding_report = {
        "target_sequence": shot["sequence"],
        "target_sequence_exists": asset_exists(shot["sequence"]),
        "bindings_created": False,
        "binding_count": 0,
        "binding_details": [],
        "frame_start": int(frame_start),
        "frame_end": int(frame_end),
        "source_hash_written": False,
        "rollback_entries": [
            f"Remove actor binding for {cache['character_proxy']['actor_label']} from {shot['sequence']}",
            f"Remove actor binding for {cache['camera_cache']['actor_label']} from {shot['sequence']}",
            f"Delete preview world {PREVIEW_WORLD_PATH} only if created exclusively for S18A",
        ],
        "error": None,
    }
    sequence = load_asset(shot["sequence"])
    if sequence is None:
        blocker = f"Target sequence is unavailable: {shot['sequence']}"
        binding_report["error"] = blocker
        return make_attempt(
            "fbx_ingest_005_sequence_binding",
            "shot_sequence_ingest_binding",
            "failed",
            "api_call_failed",
            ["EditorAssetLibrary.load_asset"],
            shot["sequence"],
            {"reason": blocker},
            blocker,
        ), binding_report, {}, {}

    character_detail = bind_actor(
        sequence,
        character_actor,
        cache["character_proxy"]["actor_label"],
        cache["character_proxy"].get("transform_keys", []),
        int(frame_start),
        int(frame_end),
    )
    camera_detail = bind_actor(
        sequence,
        camera_actor,
        cache["camera_cache"]["actor_label"],
        cache["camera_cache"].get("transform_keys", []),
        int(frame_start),
        int(frame_end),
    )
    binding_report["binding_details"] = [character_detail, camera_detail]
    binding_count = sum(1 for item in binding_report["binding_details"] if item["binding_created"])
    binding_report["binding_count"] = binding_count
    binding_report["bindings_created"] = binding_count == 2

    try:
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
    except Exception as exc:
        binding_report["error"] = error_text(exc)

    ingest_manifest = {
        "generated_at": utc_now(),
        "capability": "fbx_cache_sequence_ingest",
        "cache_id": cache["cache_id"],
        "source_hash": source_hash,
        "shot_id": shot["shot_id"],
        "sequence": shot["sequence"],
        "frame_range": cache["frame_range"],
        "bindings": binding_report["binding_details"],
        "rollback_entries": binding_report["rollback_entries"],
        "boundary": cache["source_boundary"],
    }
    manifest_path = ingest_manifest_path()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(ingest_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    binding_report["source_hash_written"] = manifest_path.is_file()

    status = "succeeded" if binding_report["bindings_created"] and binding_report["source_hash_written"] else "partial"
    blocker = None if status == "succeeded" else (binding_report["error"] or "Not all sequence bindings/source hash records were created.")
    attempt = make_attempt(
        "fbx_ingest_005_sequence_binding",
        "shot_sequence_ingest_binding",
        status,
        "proxy_cache_sequence_bound" if status == "succeeded" else "proxy_cache_sequence_partial",
        [
            "LevelSequence.add_possessable",
            "MovieScene3DTransformTrack",
            "MovieSceneSection.set_range",
            "EditorAssetLibrary.save_loaded_asset",
        ],
        shot["sequence"],
        {
            "binding_count": binding_count,
            "source_hash_written": binding_report["source_hash_written"],
            "ingest_manifest_path": str(manifest_path),
            "bindings": binding_report["binding_details"],
        },
        blocker,
    )
    return attempt, binding_report, character_detail, camera_detail


def cache_attempt(cache: dict[str, Any], path: Path, digest: str) -> dict[str, Any]:
    return make_attempt(
        "fbx_ingest_001_source_cache_hash",
        "source_cache_hash",
        "succeeded",
        "project_owned_proxy_cache_hashed",
        ["hashlib.sha256", "json.load"],
        str(path),
        {
            "cache_id": cache["cache_id"],
            "source_type": cache["source_type"],
            "sha256": digest,
            "frame_range": cache["frame_range"],
            "frame_rate": cache["frame_rate"],
        },
        None,
    )


def manifest_attempt(cache: dict[str, Any], shot: dict[str, Any], binding: dict[str, Any]) -> dict[str, Any]:
    return make_attempt(
        "fbx_ingest_006_manifest_contract",
        "ingest_manifest_contract",
        "succeeded" if binding["source_hash_written"] else "failed",
        "ingest_manifest_contract_ready" if binding["source_hash_written"] else "ingest_manifest_missing",
        ["OperationPlan", "source_cache_sha256", "rollback_entries"],
        shot["sequence"],
        {
            "cache_id": cache["cache_id"],
            "shot_id": shot["shot_id"],
            "sequence": shot["sequence"],
            "rollback_entries": binding["rollback_entries"],
        },
        None if binding["source_hash_written"] else "Ingest manifest file was not written.",
    )


def api_surface() -> dict[str, Any]:
    return {
        "classes": {
            "EditorLevelLibrary": class_exists("EditorLevelLibrary"),
            "EditorAssetLibrary": class_exists("EditorAssetLibrary"),
            "StaticMeshActor": class_exists("StaticMeshActor"),
            "StaticMeshComponent": class_exists("StaticMeshComponent"),
            "CineCameraActor": class_exists("CineCameraActor"),
            "CameraActor": class_exists("CameraActor"),
            "LevelSequence": class_exists("LevelSequence"),
            "MovieScene3DTransformTrack": class_exists("MovieScene3DTransformTrack"),
            "FrameNumber": class_exists("FrameNumber"),
        },
        "methods": {
            "EditorLevelLibrary.new_level": method_exists("EditorLevelLibrary", "new_level"),
            "EditorLevelLibrary.spawn_actor_from_class": method_exists("EditorLevelLibrary", "spawn_actor_from_class"),
            "LevelSequence.add_possessable": method_exists("LevelSequence", "add_possessable"),
            "MovieSceneSection.get_channels": method_exists("MovieSceneSection", "get_channels"),
        },
    }


def build_summary(
    source_cache: dict[str, Any],
    world: dict[str, Any],
    character: dict[str, Any],
    camera: dict[str, Any],
    binding: dict[str, Any],
    attempts: list[dict[str, Any]],
) -> dict[str, Any]:
    blockers = [
        item["blocker"]
        for item in attempts
        if item["blocker"] and item["status"] in {"failed", "partial"}
    ]
    if (
        source_cache["fixture_exists"]
        and bool(source_cache["sha256"])
        and world["exists"]
        and character["spawned"]
        and camera["spawned"]
        and binding["bindings_created"]
        and binding["source_hash_written"]
    ):
        evidence = "proxy_cache_sequence_bound"
        conclusion = "S18A hashed a project-owned proxy cache fixture, spawned character/camera proxy actors, bound both to the target shot sequence, and wrote an ingest manifest with rollback entries."
        primary_blocker = None
    elif world["exists"] and character["spawned"] and camera["spawned"]:
        evidence = "proxy_cache_actors_spawned"
        conclusion = "S18A created proxy actors from the cache fixture, but did not fully bind them and source hash metadata to the shot sequence."
        primary_blocker = blockers[-1] if blockers else "Sequence binding was incomplete."
    else:
        evidence = "proxy_cache_ingest_blocked"
        conclusion = "S18A could not prove the proxy cache ingest path."
        primary_blocker = blockers[-1] if blockers else "Source cache, preview world, or actor spawn evidence is incomplete."
    return {
        "highest_evidence_level": evidence,
        "source_cache_hashed": bool(source_cache["sha256"]),
        "preview_world_exists": bool(world["exists"]),
        "character_proxy_spawned": bool(character["spawned"]),
        "camera_proxy_spawned": bool(camera["spawned"]),
        "sequence_bindings_created": bool(binding["bindings_created"]),
        "frames_rendered": 0,
        "conclusion": conclusion,
        "boundary": "This probe proves clean-room proxy/cache governance, Sequencer binding, source hashing, and rollback manifest only. It does not prove real FBX import, real skeletal animation, ShotGrid integration, MRQ output, VFX visibility, or final-frame quality.",
        "primary_blocker": primary_blocker,
    }


def main() -> None:
    plan = load_json(plan_path())
    cache_file = cache_path()
    cache = load_json(cache_file)
    digest = sha256_file(cache_file)
    shot = target_shot(plan, cache)
    attempts: list[dict[str, Any]] = [cache_attempt(cache, cache_file, digest)]

    world, world_attempt = ensure_preview_world()
    attempts.append(world_attempt)

    character_attempt, character_info, character_actor = spawn_character_proxy(cache, bool(world["exists"]))
    attempts.append(character_attempt)

    camera_attempt, camera_info, camera_actor_obj = spawn_camera_proxy(cache, bool(world["exists"]))
    attempts.append(camera_attempt)

    binding_attempt, binding, character_binding, camera_binding = bind_to_sequence(
        shot,
        cache,
        character_actor,
        camera_actor_obj,
        digest,
    )
    attempts.append(binding_attempt)
    attempts.append(manifest_attempt(cache, shot, binding))

    character_info["transform_section_created"] = bool(character_binding.get("section_created", False))
    camera_info["transform_section_created"] = bool(camera_binding.get("section_created", False))

    source_cache = {
        "cache_id": cache["cache_id"],
        "source_type": cache["source_type"],
        "fixture_path": str(cache_file),
        "fixture_exists": cache_file.is_file(),
        "sha256": digest,
        "license": cache["license"],
        "frame_range": cache["frame_range"],
        "frame_rate": cache["frame_rate"],
        "source_boundary": cache["source_boundary"],
    }

    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "fbx_cache_sequence_ingest_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "source_cache": source_cache,
        "target_shot": {
            "shot_id": shot["shot_id"],
            "sequence": shot["sequence"],
            "sequence_exists": asset_exists(shot["sequence"]),
            "frame_start": int(shot["frame_start"]),
            "frame_end": int(shot["frame_end"]),
            "camera_actor": shot["camera"]["actor"],
        },
        "preview_world": world,
        "ingested_actors": {
            "character_proxy": character_info,
            "camera_proxy": camera_info,
            "fx_attach_points": cache.get("fx_attach_points", []),
        },
        "sequence_binding": binding,
        "api_surface": api_surface(),
        "attempts": attempts,
        "summary": build_summary(source_cache, world, character_info, camera_info, binding, attempts),
        "remaining_gates": [
            "Replace the project-owned JSON proxy cache with a private-authorized FBX or Alembic cache and keep the same source-hash manifest contract.",
            "Materialize transform keys if the current UE Python channel API exposes stable channels for this section type.",
            "Attach S13/S19 2D FX and S18 Data Channel events to the ingested proxy/camera bindings.",
            "Run S17 MRQ/MRG output hash after the ingest binding is present.",
        ],
    }

    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon S18A FBX/cache ingest probe wrote {path}")


main()
