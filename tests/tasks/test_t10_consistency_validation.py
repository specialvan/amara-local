from ue5_mangju_pipeline.tasks.t10_consistency_validation import ConsistencyValidationService


def test_consistency_validation_detects_multiple_issue_types() -> None:
    script_payload = {
        "schema_version": "1.0.0",
        "scenes": [
            {
                "scene_id": "scene_001",
                "scene": "古桥",
                "characters": ["阿青", "黑衣人"],
                "emotion": "紧绷",
                "conflict": "夺剑",
                "beats": [
                    {"beat_id": "beat_001", "beat": "两人对峙。", "emotion": "紧绷", "conflict": "夺剑"}
                ],
            }
        ],
    }
    storyboard_payload = {
        "schema_version": "1.0.0",
        "shots": [
            {
                "shot_id": "shot_001",
                "beat_id": "beat_001",
                "shot_size": "close_up",
                "duration_sec": 2.0,
                "camera_motion": "dolly_in",
                "focus": "路人甲",
                "transition": "cut",
            }
        ],
    }
    action_payload = {
        "schema_version": "1.0.0",
        "actions": [
            {
                "action_id": "action_001",
                "shot_id": "shot_001",
                "startup": 0.1,
                "charge": 0.1,
                "burst": 0.1,
                "recovery": 0.1,
                "animation_state_key": "combat_attack",
            },
            {
                "action_id": "action_002",
                "shot_id": "shot_002",
                "startup": 0.1,
                "charge": 0.1,
                "burst": 0.1,
                "recovery": 0.1,
                "animation_state_key": "combat_evade",
            },
        ],
    }
    vfx_payload = {
        "schema_version": "1.0.0",
        "effects": [
            {
                "effect_id": "effect_001",
                "template": "ink",
                "emission_rate": 60,
                "lifetime": 1.1,
                "color_curve": ["#111111", "#222222"],
                "alpha_curve": [0.0, 0.5, 0.1],
                "noise_strength": 0.3,
            }
        ],
    }
    style_payload = {
        "schema_version": "1.0.0",
        "style_profile": {
            "palette": ["#ff0000"],
            "contrast": 1.6,
            "paper_texture": 0.1,
            "ink_bleed": 0.9,
            "edge_softness": -0.2,
        },
    }

    report = ConsistencyValidationService().validate(
        script_payload, storyboard_payload, action_payload, vfx_payload, style_payload
    )

    assert report["summary"]["issue_count"] >= 3
    categories = {issue["category"] for issue in report["issues"]}
    assert "character_consistency" in categories
    assert "rhythm_consistency" in categories
    assert "vfx_action_match" in categories


def test_consistency_validation_passes_when_payloads_align() -> None:
    script_payload = {
        "schema_version": "1.0.0",
        "scenes": [
            {
                "scene_id": "scene_001",
                "scene": "古桥",
                "characters": ["阿青"],
                "emotion": "中性",
                "conflict": "未定义冲突",
                "beats": [{"beat_id": "beat_001", "beat": "阿青站定。", "emotion": "中性", "conflict": "未定义冲突"}],
            }
        ],
    }
    storyboard_payload = {
        "schema_version": "1.0.0",
        "shots": [
            {
                "shot_id": "shot_001",
                "beat_id": "beat_001",
                "shot_size": "medium",
                "duration_sec": 2.0,
                "camera_motion": "static",
                "focus": "阿青",
                "transition": "cut",
            }
        ],
    }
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
    vfx_payload = {
        "schema_version": "1.0.0",
        "effects": [
            {
                "effect_id": "effect_001",
                "template": "sword_aura",
                "emission_rate": 100,
                "lifetime": 1.2,
                "color_curve": ["#7CC6FF", "#E6F6FF", "#A3D8FF"],
                "alpha_curve": [0.0, 0.8, 0.2],
                "noise_strength": 0.4,
            }
        ],
    }
    style_payload = {
        "schema_version": "1.0.0",
        "style_profile": {
            "palette": ["#111111", "#222222", "#333333"],
            "contrast": 0.75,
            "paper_texture": 0.45,
            "ink_bleed": 0.35,
            "edge_softness": 0.25,
        },
    }

    report = ConsistencyValidationService().validate(
        script_payload, storyboard_payload, action_payload, vfx_payload, style_payload
    )

    assert report["summary"]["issue_count"] == 0
    assert report["issues"] == []

