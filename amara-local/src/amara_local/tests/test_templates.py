import json

import pytest

from amara_local.templates import bind_template_operations
from amara_local.templates.ink_impact import normalize_ink_impact_params


def test_bind_seed_templates_returns_mcp_bound_operations():
    operations = bind_template_operations(
        fx={
            "template": "niagara.ink_impact",
            "params": {
                "intensity": 0.8,
                "burst": 180,
                "lifetime": 1.4,
                "color": [0.02, 0.02, 0.02, 1.0],
                "curl": 0.35,
            },
        },
        camera={"type": "push_in", "focal_mm": 50, "look_at": "hero"},
        niagara_path="/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
        sequence_path="/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
        duration_seconds=5,
    )

    assert all(operation.get("tool") for operation in operations)
    assert all(isinstance(operation.get("arguments"), dict) for operation in operations)
    assert [operation["kind"] for operation in operations] == [
        "inspect_niagara_system_schema",
        "create_niagara_system",
        "inspect_niagara_system_data",
        "set_ink_impact_params",
        "inspect_niagara_compile_state",
        "create_push_in_sequence",
        "open_push_in_sequence",
        "set_push_in_display_rate",
        "set_push_in_playback_range",
        "set_push_in_work_range",
    ]

    assert operations[0]["tool"] == (
        "NiagaraToolsets.NiagaraToolset_System.GetSystemSchema"
    )
    assert operations[1] == {
        "kind": "create_niagara_system",
        "template": "niagara.ink_impact",
        "tool": "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
        "arguments": {
            "assetName": "NS_SHOT_AI_INK_IMPACT_001",
            "assetPath": "/Game/AI_Drafts/Niagara",
            "templateSystem": {
                "refPath": (
                    "/Niagara/DefaultAssets/Templates/Systems/"
                    "FountainLightweight.FountainLightweight"
                )
            },
        },
        "write_path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
    }

    param_payload = json.loads(
        operations[3]["arguments"]["systemData"]["propertyValues"]
    )
    assert param_payload == {
        "bDeterminism": True,
        "randomSeed": 180,
        "templateAssetDescription": (
            "niagara.ink_impact intensity=0.800 curl=0.350 "
            "rgba=0.020,0.020,0.020,1.000"
        ),
        "warmupTickCount": 34,
        "warmupTime": 1.4,
    }
    assert operations[5] == {
        "kind": "create_push_in_sequence",
        "template": "camera.push_in",
        "tool": "animation_toolset.toolsets.sequencer.SequencerTools.create_level_sequence",
        "arguments": {
            "package_path": "/Game/AI_Drafts/Sequences",
            "asset_name": "LS_SHOT_AI_INK_IMPACT_001",
        },
        "write_path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
        "camera": {"type": "push_in", "focal_mm": 50.0, "look_at": "hero"},
    }
    assert operations[8]["arguments"] == {
        "sequence": {
            "refPath": (
                "/Game/AI_Drafts/Sequences/"
                "LS_SHOT_AI_INK_IMPACT_001.LS_SHOT_AI_INK_IMPACT_001"
            )
        },
        "start_frame": 0,
        "end_frame": 120,
    }


def test_bind_template_operations_rejects_unknown_template():
    with pytest.raises(ValueError, match="Unsupported fx template"):
        bind_template_operations(
            fx={"template": "niagara.freeform_graph", "params": {}},
            camera={"type": "push_in"},
            niagara_path="/Game/AI_Drafts/Niagara/NS_Test",
            sequence_path="/Game/AI_Drafts/Sequences/LS_Test",
            duration_seconds=5,
        )


def test_bind_template_operations_rejects_unsafe_target_path():
    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        bind_template_operations(
            fx={"template": "niagara.ink_impact", "params": {}},
            camera={"type": "push_in"},
            niagara_path="/Game/Production/NS_Test",
            sequence_path="/Game/AI_Drafts/Sequences/LS_Test",
            duration_seconds=5,
        )


def test_normalize_ink_impact_params_applies_defaults_and_validates_ranges():
    assert normalize_ink_impact_params({"intensity": 0.25}) == {
        "intensity": 0.25,
        "burst": 180,
        "lifetime": 1.2,
        "color": {"r": 0.02, "g": 0.02, "b": 0.02, "a": 1.0},
        "curl": 0.5,
    }

    with pytest.raises(ValueError, match="intensity"):
        normalize_ink_impact_params({"intensity": 1.5})

    with pytest.raises(ValueError, match="color"):
        normalize_ink_impact_params({"color": [1.0, 0.0]})
