"""Probe MRQ/MRG surfaces and write the toon render-manifest contract.

Run with UnrealEditor-Cmd or UnrealEditor using -ExecutePythonScript. The
script intentionally avoids rendering frames. It records whether the current
project exposes enough Movie Render Pipeline surface to bind the existing
episode sequence to a deterministic manifest/callback contract.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_manifest_probe.latest.json")
MANIFEST_ROOT = "D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq"

CLASS_NAMES = [
    "MoviePipelineQueue",
    "MoviePipelineExecutorJob",
    "MoviePipelineExecutorShot",
    "MoviePipelinePIEExecutor",
    "MoviePipelinePythonHostExecutor",
    "MoviePipelineQueueEngineSubsystem",
    "MoviePipelineQueueSubsystem",
    "MovieGraphConfig",
    "MovieGraphPipeline",
    "MovieGraphGlobalOutputSettingNode",
    "MovieGraphExecuteScriptNode",
    "MovieGraphScriptBase",
    "MovieGraphCallbackInterface",
    "LevelSequence",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_plan() -> dict[str, Any]:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_MRG_MANIFEST_OUTPUT", str(DEFAULT_OUTPUT)))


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


def asset_exists(path: str | None) -> bool | None:
    if not path:
        return None
    try:
        return bool(unreal.EditorAssetLibrary.does_asset_exist(path))
    except Exception:
        return False


def primitive_ids_for_shot(plan: dict[str, Any], shot_id: str) -> list[str]:
    ids = {
        operation["primitive_id"]
        for operation in plan["operations"]
        if operation.get("shot_id") == shot_id and operation.get("primitive_id")
    }
    return sorted(ids)


def all_primitive_ids(plan: dict[str, Any]) -> list[str]:
    return sorted({
        operation["primitive_id"]
        for operation in plan["operations"]
        if operation.get("primitive_id")
    })


def shot_manifests(plan: dict[str, Any]) -> list[dict[str, Any]]:
    manifests: list[dict[str, Any]] = []
    outputs = plan.get("render_policy", {}).get("outputs", [])
    for shot in plan["shots"]:
        shot_id = shot["shot_id"]
        manifests.append({
            "shot_id": shot_id,
            "sequence": shot["sequence"],
            "sequence_exists": bool(asset_exists(shot["sequence"])),
            "frame_start": shot["frame_start"],
            "frame_end": shot["frame_end"],
            "camera_actor": shot["camera"]["actor"],
            "expected_output_stems": [
                f"{shot_id}_{output_name}" for output_name in outputs
            ],
            "primitive_ids": primitive_ids_for_shot(plan, shot_id),
        })
    return manifests


def operation_manifests(plan: dict[str, Any]) -> list[dict[str, Any]]:
    manifests: list[dict[str, Any]] = []
    for operation in plan["operations"]:
        timeline = operation.get("timeline", {})
        manifests.append({
            "operation_id": operation["operation_id"],
            "capability": operation["capability"],
            "shot_id": operation.get("shot_id", "episode"),
            "primitive_id": operation.get("primitive_id"),
            "frame_start": int(timeline.get("start_frame", 0)),
            "duration_frames": int(timeline.get("duration_frames", 0)),
            "source_policy": "manifest_requires_registered_source_before_live_apply",
        })
    return manifests


def callback_candidates(classes: dict[str, dict[str, Any]]) -> list[str]:
    candidates: list[str] = []
    for name in [
        "MovieGraphExecuteScriptNode",
        "MovieGraphScriptBase",
        "MovieGraphCallbackInterface",
        "MovieGraphPipeline",
        "MovieGraphConfig",
    ]:
        if classes.get(name, {}).get("exists"):
            candidates.append(name)
    return candidates


def fallback_candidates(classes: dict[str, dict[str, Any]]) -> list[str]:
    candidates: list[str] = []
    for name in [
        "MoviePipelineQueue",
        "MoviePipelineExecutorJob",
        "MoviePipelinePythonHostExecutor",
        "MoviePipelinePIEExecutor",
        "MoviePipelineQueueEngineSubsystem",
        "MoviePipelineQueueSubsystem",
    ]:
        if classes.get(name, {}).get("exists"):
            candidates.append(name)
    return candidates


def build_manifest_contract(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "contract_version": "toon-mrg-manifest-v1",
        "episode_sequence": plan["episode_sequence"],
        "episode_sequence_exists": bool(asset_exists(plan["episode_sequence"])),
        "shot_manifests": shot_manifests(plan),
        "operation_manifests": operation_manifests(plan),
        "expected_outputs": list(plan.get("render_policy", {}).get("outputs", [])),
        "manifest_output_root": MANIFEST_ROOT,
        "callback_payload_fields": [
            "trace_id",
            "styleboard_id",
            "episode_sequence",
            "shot_id",
            "sequence",
            "frame_start",
            "frame_end",
            "primitive_ids",
            "render_policy",
            "output_paths",
            "output_hashes",
            "source_license_gate",
            "rollback_entries",
        ],
    }


def attempt(
    operation_id: str,
    capability: str,
    status: str,
    api_surface_used: list[str],
    target_asset_path: str | None,
    details: dict[str, Any],
    blocker: str | None = None,
) -> dict[str, Any]:
    return {
        "operation_id": operation_id,
        "capability": capability,
        "status": status,
        "api_surface_used": api_surface_used,
        "target_asset_path": target_asset_path,
        "target_asset_exists": asset_exists(target_asset_path),
        "details": details,
        "blocker": blocker,
    }


def build_attempts(
    plan: dict[str, Any],
    classes: dict[str, dict[str, Any]],
    mrg_candidates: list[str],
    mrq_candidates: list[str],
    contract: dict[str, Any],
) -> list[dict[str, Any]]:
    queue_exists = bool(classes["MoviePipelineQueue"]["exists"])
    episode_exists = bool(contract["episode_sequence_exists"])
    missing_shots = [
        shot["shot_id"] for shot in contract["shot_manifests"] if not shot["sequence_exists"]
    ]
    return [
        attempt(
            "mrg_001_class_surface",
            "mrg_or_mrq_class_surface",
            "succeeded" if queue_exists else "failed",
            mrg_candidates + mrq_candidates,
            None,
            {
                "mrg_callback_candidates": mrg_candidates,
                "mrq_fallback_candidates": mrq_candidates,
                "required_class": "MoviePipelineQueue",
            },
            None if queue_exists else "MoviePipelineQueue is not exposed to Unreal Python.",
        ),
        attempt(
            "mrg_002_episode_binding",
            "episode_sequence_manifest_binding",
            "succeeded" if episode_exists and not missing_shots else "failed",
            ["EditorAssetLibrary.does_asset_exist"],
            plan["episode_sequence"],
            {
                "episode_sequence": plan["episode_sequence"],
                "missing_shots": missing_shots,
                "shot_count": len(contract["shot_manifests"]),
            },
            None if episode_exists and not missing_shots else "Episode or shot LevelSequence asset is missing.",
        ),
        attempt(
            "mrg_003_render_manifest_contract",
            "render_manifest_contract",
            "succeeded",
            ["OperationPlan", "render_policy", "AssetPrimitive primitive_id list"],
            plan["episode_sequence"],
            {
                "contract_version": contract["contract_version"],
                "operation_count": len(contract["operation_manifests"]),
                "primitive_ids": all_primitive_ids(plan),
                "expected_outputs": contract["expected_outputs"],
            },
            None,
        ),
        attempt(
            "mrg_004_callback_surface_or_fallback",
            "callback_surface_or_fallback",
            "succeeded" if mrg_candidates else "fallback_ready",
            mrg_candidates or mrq_candidates,
            plan.get("render_policy", {}).get("mrq_preset"),
            {
                "mrg_callback_surface_detected": bool(mrg_candidates),
                "fallback_strategy": "MoviePipelineQueue Python executor writes the same manifest before/after queue execution.",
            },
            None if mrg_candidates or mrq_candidates else "No Movie Render Graph callback or MRQ executor fallback surface was detected.",
        ),
        attempt(
            "mrg_005_no_render_execution",
            "render_execution_boundary",
            "skipped_not_rendered",
            [],
            plan.get("render_policy", {}).get("mrq_preset"),
            {
                "reason": "S12 is a manifest-surface probe only; it does not enqueue or execute render jobs.",
                "frames_rendered": 0,
            },
            "MRQ/MRG render execution remains a later gate.",
        ),
    ]


def build_summary(
    plan: dict[str, Any],
    classes: dict[str, dict[str, Any]],
    mrg_candidates: list[str],
    contract: dict[str, Any],
    attempts: list[dict[str, Any]],
) -> dict[str, Any]:
    blockers = [item["blocker"] for item in attempts if item["blocker"] and item["status"] == "failed"]
    queue_detected = bool(classes["MoviePipelineQueue"]["exists"])
    episode_exists = bool(contract["episode_sequence_exists"])
    if mrg_candidates and queue_detected and episode_exists:
        evidence = "mrg_callback_surface_detected"
        conclusion = "MRG callback-class surface and MRQ queue surface are visible, and the existing episode sequence can be bound to a render-manifest contract."
        primary_blocker = None
    elif queue_detected and episode_exists:
        evidence = "mrq_manifest_contract_ready"
        conclusion = "MRQ queue surface is visible and the existing episode sequence can be bound to a render-manifest contract; MRG callback surface was not detected, so the fallback is a Python executor/queue manifest writer."
        primary_blocker = None
    else:
        evidence = "mrg_manifest_blocked"
        conclusion = "The render-manifest contract could not be fully bound to the current project."
        primary_blocker = blockers[-1] if blockers else "Movie Render Pipeline or episode sequence binding is incomplete."
    return {
        "highest_evidence_level": evidence,
        "manifest_shot_count": len(plan["shots"]),
        "primitive_ids": all_primitive_ids(plan),
        "movie_pipeline_queue_detected": queue_detected,
        "mrg_callback_surface_detected": bool(mrg_candidates),
        "episode_sequence_exists": episode_exists,
        "render_job_created": False,
        "frames_rendered": 0,
        "conclusion": conclusion,
        "boundary": "This probe proves Python-visible MRQ/MRG surfaces and a render-manifest contract only. It does not prove a queued render job, MRG graph asset, callback execution, output image, output hash, Niagara visibility, Sim Cache playback, or final-frame quality.",
        "primary_blocker": primary_blocker,
    }


def main() -> None:
    plan = load_plan()
    classes = {name: class_info(name) for name in CLASS_NAMES}
    mrg_candidates = callback_candidates(classes)
    mrq_candidates = fallback_candidates(classes)
    contract = build_manifest_contract(plan)
    attempts = build_attempts(plan, classes, mrg_candidates, mrq_candidates, contract)
    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "mrg_manifest_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "render_policy": plan["render_policy"],
        "api_surface": {
            "classes": classes,
            "mrg_callback_candidates": mrg_candidates,
            "mrq_fallback_candidates": mrq_candidates,
        },
        "manifest_contract": contract,
        "attempts": attempts,
        "summary": build_summary(plan, classes, mrg_candidates, contract, attempts),
        "remaining_gates": [
            "Create or bind a Movie Render Graph/MRQ preset asset at the render_policy path.",
            "Implement a callback or Python executor that writes the contract payload at job and shot boundaries.",
            "Run MRQ/MRG for LS_EpisodePreview and record output paths plus hashes.",
            "Add render-layer/debug-pass evidence for beauty, outline, FX, and manifest outputs.",
            "Bind project-owned visible Niagara systems before treating the render as toon FX evidence.",
        ],
    }
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon MRG manifest probe wrote {path}")


main()
