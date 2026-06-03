import json
from pathlib import Path

import pytest

from ue5_mangju_pipeline.cli_apply import prepare_bundle_for_apply


def _bundle() -> dict:
    return {
        "script": {},
        "project": {
            "trace_id": "trace_cli_001",
            "sequencer": {"tracks": []},
            "niagara": {"systems": []},
            "render_jobs": {},
        },
    }


def test_prepare_bundle_can_inject_bridge_module() -> None:
    bundle = _bundle()

    prepared = prepare_bundle_for_apply(bundle, bridge_module="foo.bar.bridge")

    assert prepared["project"]["ue5_bridge_module"] == "foo.bar.bridge"


def test_prepare_bundle_can_set_disable_bridge() -> None:
    bundle = _bundle()

    prepared = prepare_bundle_for_apply(bundle, disable_bridge=True)

    assert prepared["project"]["disable_ue5_bridge"] is True


def test_prepare_bundle_can_merge_live_context_json(tmp_path: Path) -> None:
    bundle = _bundle()
    context_path = tmp_path / "live_context.json"
    context_path.write_text(
        json.dumps(
            {
                "level_sequence_path": "/Game/Cinematics/LS_Test",
                "niagara_asset_map": {"sword_aura": "/Game/VFX/NS_SwordAura"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    prepared = prepare_bundle_for_apply(bundle, live_context_json=context_path)

    assert prepared["project"]["ue5_live_context"]["level_sequence_path"] == "/Game/Cinematics/LS_Test"
    assert prepared["project"]["ue5_live_context"]["niagara_asset_map"]["sword_aura"] == "/Game/VFX/NS_SwordAura"


def test_prepare_bundle_requires_project_block() -> None:
    with pytest.raises(ValueError):
        prepare_bundle_for_apply({"script": {}}, bridge_module="foo.bar.bridge")

