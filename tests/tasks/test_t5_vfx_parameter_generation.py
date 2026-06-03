from ue5_mangju_pipeline.data.validators.schema_registry import SchemaRegistry
from ue5_mangju_pipeline.tasks.t5_vfx_parameter_generation import VfxParameterGenerationService


def test_vfx_generation_aligns_with_actions() -> None:
    action_payload = {
        "schema_version": "1.0.0",
        "actions": [
            {
                "action_id": "action_001",
                "shot_id": "shot_001",
                "startup": 0.4,
                "charge": 0.5,
                "burst": 0.6,
                "recovery": 0.5,
                "animation_state_key": "combat_attack",
            },
            {
                "action_id": "action_002",
                "shot_id": "shot_002",
                "startup": 0.3,
                "charge": 0.3,
                "burst": 0.4,
                "recovery": 0.5,
                "animation_state_key": "combat_evade",
            },
        ],
    }

    payload = VfxParameterGenerationService().generate(action_payload)

    assert len(payload["effects"]) == len(action_payload["actions"])
    assert payload["effects"][0]["effect_id"] == "effect_001"


def test_vfx_generation_supports_three_base_templates() -> None:
    action_payload = {
        "schema_version": "1.0.0",
        "actions": [
            {
                "action_id": "action_001",
                "shot_id": "shot_001",
                "startup": 0.4,
                "charge": 0.5,
                "burst": 0.6,
                "recovery": 0.5,
                "animation_state_key": "combat_attack",
            },
            {
                "action_id": "action_002",
                "shot_id": "shot_002",
                "startup": 0.3,
                "charge": 0.3,
                "burst": 0.4,
                "recovery": 0.5,
                "animation_state_key": "combat_evade",
            },
            {
                "action_id": "action_003",
                "shot_id": "shot_003",
                "startup": 0.2,
                "charge": 0.2,
                "burst": 0.2,
                "recovery": 0.2,
                "animation_state_key": "combat_ready",
            },
        ],
    }

    payload = VfxParameterGenerationService().generate(action_payload)
    templates = {effect["template"] for effect in payload["effects"]}

    assert templates == {"sword_aura", "trail", "ink"}


def test_vfx_output_matches_schema() -> None:
    action_payload = {
        "schema_version": "1.0.0",
        "actions": [
            {
                "action_id": "action_001",
                "shot_id": "shot_001",
                "startup": 0.4,
                "charge": 0.5,
                "burst": 0.6,
                "recovery": 0.5,
                "animation_state_key": "combat_attack",
            }
        ],
    }

    payload = VfxParameterGenerationService().generate(action_payload)

    SchemaRegistry("schemas").validate("vfx", payload)

