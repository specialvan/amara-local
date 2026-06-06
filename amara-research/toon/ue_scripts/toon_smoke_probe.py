"""Unreal-side smoke probe for the toon reproduction pipeline.

Run with UnrealEditor-Cmd and set AMARA_TOON_UE_PROBE_OUTPUT to the desired
JSON output path. The script intentionally avoids creating UE assets; it only
checks whether key editor Python surfaces are available.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import unreal


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def try_call(func):
    try:
        return {"ok": True, "value": func()}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def main() -> None:
    output = os.environ.get("AMARA_TOON_UE_PROBE_OUTPUT")
    if not output:
        output = str(Path(unreal.Paths.project_saved_dir()) / "AmaraToon" / "toon_smoke_probe.json")

    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "inside_unreal": True,
        "engine_version": try_call(unreal.SystemLibrary.get_engine_version),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "python_surfaces": {
            "LevelSequence": class_exists("LevelSequence"),
            "MoviePipelineQueue": class_exists("MoviePipelineQueue"),
            "MoviePipelineQueueEngineSubsystem": class_exists("MoviePipelineQueueEngineSubsystem"),
            "NiagaraSystem": class_exists("NiagaraSystem"),
            "NiagaraComponent": class_exists("NiagaraComponent"),
            "AssetToolsHelpers": class_exists("AssetToolsHelpers"),
            "EditorAssetLibrary": class_exists("EditorAssetLibrary"),
            "EditorLevelLibrary": class_exists("EditorLevelLibrary"),
        },
        "paths": {
            "amara_toon_mount": "/Game/Amara/Toon",
            "probe_output": output,
        },
    }

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon smoke probe wrote {output_path}")


main()
