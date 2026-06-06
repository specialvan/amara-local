"""Create the minimal UE Toon Sequencer sandbox for the 3-shot spike.

This commandlet script reads the OperationPlan fixture, creates/loads the
episode and shot LevelSequence assets under /Game/Amara/Toon/Sequencer, adds
shot sections to the episode sequence, saves assets, and writes a JSON apply
report. It does not create Niagara systems or render MRQ output.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_sandbox_apply.latest.json")
SANDBOX_DIRS = [
    "/Game/Amara",
    "/Game/Amara/Toon",
    "/Game/Amara/Toon/Sequencer",
    "/Game/Amara/Toon/FX",
    "/Game/Amara/Toon/Render",
]


def load_plan() -> dict:
    plan_path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(plan_path.read_text(encoding="utf-8"))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_UE_APPLY_OUTPUT", str(DEFAULT_OUTPUT)))


def split_asset_path(asset_path: str) -> tuple[str, str]:
    package_path, asset_name = asset_path.rsplit("/", 1)
    return package_path, asset_name


def make_directories() -> list[str]:
    created: list[str] = []
    for directory in SANDBOX_DIRS:
        if not unreal.EditorAssetLibrary.does_directory_exist(directory):
            unreal.EditorAssetLibrary.make_directory(directory)
            created.append(directory)
    return created


def set_sequence_range(sequence, start_frame: int, end_frame: int) -> None:
    display_rate = unreal.FrameRate(numerator=24, denominator=1)
    if hasattr(sequence, "set_display_rate"):
        sequence.set_display_rate(display_rate)
    if hasattr(sequence, "set_playback_start"):
        sequence.set_playback_start(start_frame)
    if hasattr(sequence, "set_playback_end"):
        sequence.set_playback_end(end_frame)


def create_or_load_level_sequence(asset_path: str, start_frame: int, end_frame: int) -> tuple[object, str]:
    existing = unreal.EditorAssetLibrary.load_asset(asset_path) if unreal.EditorAssetLibrary.does_asset_exist(asset_path) else None
    state = "loaded"
    sequence = existing
    if sequence is None:
        package_path, asset_name = split_asset_path(asset_path)
        factory = unreal.LevelSequenceFactoryNew()
        sequence = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name,
            package_path,
            unreal.LevelSequence,
            factory,
        )
        state = "created" if sequence is not None else "failed"
    if sequence is not None:
        set_sequence_range(sequence, start_frame, end_frame)
        unreal.EditorAssetLibrary.save_loaded_asset(sequence, only_if_is_dirty=False)
    return sequence, state


def remove_existing_cinematic_tracks(sequence) -> None:
    for track in list(sequence.get_tracks()):
        if isinstance(track, unreal.MovieSceneCinematicShotTrack):
            sequence.remove_track(track)


def add_episode_shot_sections(episode_sequence, shot_sequences: dict[str, object], shots: list[dict]) -> list[dict]:
    sections: list[dict] = []
    try:
        remove_existing_cinematic_tracks(episode_sequence)
        track = episode_sequence.add_track(unreal.MovieSceneCinematicShotTrack)
    except Exception as exc:
        unreal.log_warning(f"Failed to create cinematic shot track: {exc}")
        track = None

    for shot in shots:
        created = False
        if track is not None:
            try:
                section = track.add_section()
                section.set_end_frame_seconds(shot["frame_end"] / 24.0)
                section.set_start_frame_seconds(shot["frame_start"] / 24.0)
                if hasattr(section, "set_sequence"):
                    section.set_sequence(shot_sequences[shot["shot_id"]])
                if hasattr(section, "set_shot_display_name"):
                    section.set_shot_display_name(shot["shot_id"])
                created = True
            except Exception as exc:
                unreal.log_warning(f"Failed to create section for {shot['shot_id']}: {exc}")
        sections.append(
            {
                "shot_id": shot["shot_id"],
                "shot_sequence": shot["sequence"],
                "episode_start_frame": shot["frame_start"],
                "episode_end_frame": shot["frame_end"],
                "created": created,
            }
        )

    unreal.EditorAssetLibrary.save_loaded_asset(episode_sequence, only_if_is_dirty=False)
    return sections


def sequence_report(role: str, shot_id: str | None, path: str, state: str, start: int, end: int) -> dict:
    return {
        "sequence_role": role,
        "shot_id": shot_id,
        "asset_path": path,
        "exists": unreal.EditorAssetLibrary.does_asset_exist(path),
        "created_or_loaded": state,
        "frame_start": start,
        "frame_end": end,
        "display_rate": "24/1",
    }


def main() -> None:
    plan = load_plan()
    directories_created = make_directories()

    episode_start = min(shot["frame_start"] for shot in plan["shots"])
    episode_end = max(shot["frame_end"] for shot in plan["shots"])
    episode_sequence, episode_state = create_or_load_level_sequence(
        plan["episode_sequence"],
        episode_start,
        episode_end,
    )

    sequence_assets = [
        sequence_report(
            "episode",
            None,
            plan["episode_sequence"],
            episode_state,
            episode_start,
            episode_end,
        )
    ]

    shot_sequences: dict[str, object] = {}
    for shot in plan["shots"]:
        sequence, state = create_or_load_level_sequence(
            shot["sequence"],
            shot["frame_start"],
            shot["frame_end"],
        )
        shot_sequences[shot["shot_id"]] = sequence
        sequence_assets.append(
            sequence_report(
                "shot",
                shot["shot_id"],
                shot["sequence"],
                state,
                shot["frame_start"],
                shot["frame_end"],
            )
        )

    episode_sections = add_episode_shot_sections(episode_sequence, shot_sequences, plan["shots"])
    all_assets_exist = all(asset["exists"] for asset in sequence_assets)
    all_sections_created = all(section["created"] for section in episode_sections)
    status = "applied_sequence_sandbox" if all_assets_exist and all_sections_created else "partial"

    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "inside_unreal": True,
        "mode": "create_sequence_sandbox",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
        },
        "sandbox": {
            "root_path": "/Game/Amara/Toon",
            "sequencer_path": "/Game/Amara/Toon/Sequencer",
            "directories_created": directories_created,
        },
        "sequence_assets": sequence_assets,
        "episode_shot_sections": episode_sections,
        "status": status,
        "remaining_gates": [
            "create_r0_niagara_primitives",
            "bind_primitives_to_sequences",
            "render_mrq_preview",
            "write_render_manifest_hashes",
        ],
    }

    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon sequence sandbox report wrote {path}")


main()
