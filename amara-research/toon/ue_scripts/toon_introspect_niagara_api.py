"""Introspect UE Python Niagara/Sequencer classes used by the toon spike."""

from __future__ import annotations

import json
import os
from pathlib import Path

import unreal


OUTPUT = Path(os.environ.get("AMARA_TOON_API_OUTPUT", "D:/workspace/ue5-niagara/amara-research/toon/ue_niagara_api.latest.json"))


def public_names(obj) -> list[str]:
    return sorted(name for name in dir(obj) if not name.startswith("_"))


def class_info(name: str) -> dict:
    exists = hasattr(unreal, name)
    info = {"exists": exists, "methods": [], "properties": []}
    if exists:
        cls = getattr(unreal, name)
        info["methods"] = [name for name in public_names(cls) if callable(getattr(cls, name, None))][:200]
        info["properties"] = [name for name in public_names(cls) if not callable(getattr(cls, name, None))][:200]
    return info


def main() -> None:
    names = [
        "NiagaraActor",
        "NiagaraComponent",
        "NiagaraSystem",
        "MovieScene3DTransformTrack",
        "MovieSceneBoolTrack",
        "MovieSceneNiagaraSystemSpawnSection",
        "MovieSceneNiagaraTrack",
        "LevelSequence",
    ]
    report = {name: class_info(name) for name in names}
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon Niagara API introspection wrote {OUTPUT}")


main()
