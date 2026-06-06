"""Probe Unreal Python surfaces for Toon/VFX reproducibility work.

This script is read-only. It records whether the local Unreal build exposes
Python classes or component methods for Sim Cache, flipbook baking, stateless
emitters, Sparse Volume Texture, Substrate, and animation-event bridge work.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import unreal


DEFAULT_OUTPUT = (
    "D:/workspace/ue5-niagara/amara-research/toon/ue_vfx_repro_api.latest.json"
)
OUTPUT = Path(os.environ.get("AMARA_TOON_VFX_REPRO_API_OUTPUT", DEFAULT_OUTPUT))

TARGET_CLASSES = {
    "sim_cache": [
        "NiagaraSimCache",
        "NiagaraSimCacheCreateParameters",
        "NiagaraSimCacheFactoryNew",
        "MovieSceneNiagaraCacheSection",
        "MovieSceneNiagaraCacheTrack",
    ],
    "flipbook_baker": [
        "NiagaraBakerFunctionLibrary",
        "NiagaraBakerStaticMeshFactoryNew",
        "NiagaraBakerOutputSimCache",
        "NiagaraBakerOutputTexture2D",
        "NiagaraBakerSettings",
        "NiagaraBakerTextureSource",
    ],
    "lightweight_emitters": [
        "NiagaraStatelessEmitter",
        "NiagaraStatelessEmitterData",
        "NiagaraStatelessModule",
        "NiagaraStatelessRenderer",
    ],
    "volume": [
        "SparseVolumeTexture",
        "SparseVolumeTextureFactory",
        "SparseVolumeTextureMaterialFactoryNew",
        "HeterogeneousVolume",
        "HeterogeneousVolumeComponent",
    ],
    "substrate": [
        "SubstrateCommandlet",
        "MaterialExpressionSubstrateBSDF",
        "MaterialExpressionSubstrateSlabBSDF",
    ],
    "animation_bridge": [
        "AnimSequence",
        "AnimNotify",
        "LevelSequence",
        "MovieSceneEventTrack",
        "MovieSceneEventSection",
    ],
}

NAMESPACE_TERMS = [
    "SimCache",
    "Baker",
    "Stateless",
    "Lightweight",
    "SparseVolume",
    "HeterogeneousVolume",
    "Substrate",
    "AnimNotify",
    "MovieSceneEvent",
]

NIAGARA_COMPONENT_METHODS = [
    "get_sim_cache",
    "set_sim_cache",
    "clear_sim_cache",
    "get_random_seed_offset",
    "set_random_seed_offset",
    "advance_simulation",
    "advance_simulation_by_time",
    "seek_to_desired_age",
    "set_desired_age",
]


def public_names(obj) -> list[str]:
    return sorted(name for name in dir(obj) if not name.startswith("_"))


def class_info(name: str) -> dict:
    exists = hasattr(unreal, name)
    info = {"exists": exists, "methods": [], "properties": []}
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


def namespace_matches(term: str) -> list[str]:
    lower = term.lower()
    return sorted(name for name in dir(unreal) if lower in name.lower())[:120]


def method_presence(class_name: str, methods: list[str]) -> dict:
    if not hasattr(unreal, class_name):
        return {method: False for method in methods}
    cls = getattr(unreal, class_name)
    return {method: hasattr(cls, method) for method in methods}


def plugin_hint(name: str) -> dict:
    try:
        plugin_dir = Path(unreal.Paths.engine_plugins_dir())
        matches = sorted(str(path) for path in plugin_dir.rglob(f"{name}.uplugin"))
        return {"exists": bool(matches), "paths": matches[:10]}
    except Exception as exc:
        return {"exists": False, "paths": [], "error": f"{type(exc).__name__}: {exc}"}


def feature_status() -> dict:
    class_groups = {
        group: {name: class_info(name) for name in names}
        for group, names in TARGET_CLASSES.items()
    }
    component_methods = method_presence("NiagaraComponent", NIAGARA_COMPONENT_METHODS)
    namespace = {term: namespace_matches(term) for term in NAMESPACE_TERMS}

    def any_class(group: str) -> bool:
        return any(info["exists"] for info in class_groups[group].values())

    return {
        "class_groups": class_groups,
        "namespace_matches": namespace,
        "component_method_presence": {
            "NiagaraComponent": component_methods,
        },
        "plugin_hints": {
            "Niagara": plugin_hint("Niagara"),
            "NiagaraMRQ": plugin_hint("NiagaraMRQ"),
            "SparseVolumeTexture": plugin_hint("SparseVolumeTexture"),
        },
        "summary": {
            "sim_cache_surface": (
                "python_class_and_component_methods"
                if any_class("sim_cache") and component_methods.get("get_sim_cache")
                else "component_methods_only"
                if component_methods.get("get_sim_cache")
                else "not_detected"
            ),
            "flipbook_baker_surface": (
                "python_classes_detected"
                if any_class("flipbook_baker") or namespace["Baker"]
                else "not_detected"
            ),
            "lightweight_emitter_surface": (
                "stateless_classes_detected"
                if any_class("lightweight_emitters") or namespace["Stateless"]
                else "not_detected"
            ),
            "sparse_volume_surface": (
                "python_classes_or_plugin_detected"
                if any_class("volume") or namespace["SparseVolume"]
                else "not_detected"
            ),
            "substrate_surface": (
                "python_symbols_detected" if any_class("substrate") or namespace["Substrate"] else "not_detected"
            ),
            "animation_event_bridge_surface": (
                "sequencer_event_classes_detected"
                if any_class("animation_bridge")
                else "not_detected"
            ),
        },
    }


def main() -> None:
    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "probe_scope": [
            "niagara_sim_cache",
            "niagara_flipbook_baker",
            "niagara_lightweight_or_stateless_emitters",
            "sparse_volume_texture_or_vdb",
            "substrate_materials",
            "animation_event_bridge",
        ],
        "features": feature_status(),
        "paths": {
            "probe_output": str(OUTPUT),
            "amara_toon_mount": "/Game/Amara/Toon",
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon VFX reproducibility API probe wrote {OUTPUT}")


main()
