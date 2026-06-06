import pytest

from amara_local.orchestrate.planner import build_operation_plan


def make_shot_spec(**overrides):
    shot_spec = {
        "shot_id": "SHOT_AI_INK_IMPACT_001",
        "duration_seconds": 5,
        "host_level": "/Game/Levels/MetaHumanSample",
        "write_scope": "/Game/AI_Drafts/",
        "source_assets": ["/Game/Props/SM_InkShard"],
        "technique_refs": ["fx.ink_burst@tutorial_03#12:40"],
        "placements": [
            {
                "asset_query": "ink shard",
                "relation": "around",
                "target": "hero",
                "snap": "floor",
                "seed": 42117,
            }
        ],
        "camera": {"type": "push_in", "focal_mm": 50, "look_at": "hero"},
        "fx": {
            "template": "niagara.ink_impact",
            "params": {"intensity": 0.8, "burst": 180},
        },
        "requires_human_review": ["composition", "fx_readability"],
    }
    shot_spec.update(overrides)
    return shot_spec


def test_build_operation_plan_returns_safe_dry_run_plan():
    skill_packs = [
        {
            "pack_id": "study.video.Ink_Burst.abc123",
            "card_id": "video/Ink_Burst/abc123",
            "technique_ref": "fx.ink_burst@tutorial_03#12:40",
            "template_candidates": ["niagara.ink_impact"],
            "backend_capabilities": ["niagara"],
        }
    ]
    context_refs = [
        {
            "source_id": "unreal_api_mcp",
            "status": "available",
            "query": "Niagara CreateNiagaraSystem signature",
            "evidence_path": "outputs/context/unreal_api.json",
        }
    ]
    plan = build_operation_plan(
        make_shot_spec(skill_packs=skill_packs, context_refs=context_refs),
        placement_positions=[(100.0, 200.0, 0.0)],
    )

    assert plan["plan_type"] == "amara_local.operation_plan"
    assert plan["mode"] == "dry_run"
    assert plan["shot_id"] == "SHOT_AI_INK_IMPACT_001"
    assert plan["host_level"] == "/Game/Levels/MetaHumanSample"
    assert plan["read_refs"] == [
        "/Game/Levels/MetaHumanSample",
        "/Game/Props/SM_InkShard",
    ]
    assert plan["writes"] == [
        {
            "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
            "asserted_scope": True,
        },
        {
            "path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
            "asserted_scope": True,
        },
        {
            "path": "/Game/AI_Drafts/Reports/SHOT_AI_INK_IMPACT_001",
            "asserted_scope": True,
        },
    ]
    assert plan["placements"] == [
        {
            "asset_query": "ink shard",
            "relation": "around",
            "target": "hero",
            "location": {"x": 100.0, "y": 200.0, "z": 0.0},
        }
    ]
    assert plan["operations"][:3] == [
        {
            "kind": "ensure_folder",
            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
            "write_path": "/Game/AI_Drafts/Sequences/",
        },
        {
            "kind": "ensure_folder",
            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "arguments": {"path": "/Game/AI_Drafts/Niagara/"},
            "write_path": "/Game/AI_Drafts/Niagara/",
        },
        {
            "kind": "ensure_folder",
            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "arguments": {"path": "/Game/AI_Drafts/Reports/"},
            "write_path": "/Game/AI_Drafts/Reports/",
        },
    ]
    assert all(operation.get("tool") for operation in plan["operations"])
    assert all(
        isinstance(operation.get("arguments"), dict)
        for operation in plan["operations"]
    )
    assert plan["skill_packs"] == skill_packs
    assert plan["context_refs"] == context_refs
    assert [operation["kind"] for operation in plan["operations"][3:]] == [
        "inspect_niagara_system_schema",
        "create_niagara_system",
        "inspect_niagara_system_topology",
        "set_ink_impact_params",
        "inspect_niagara_compile_state",
        "create_push_in_sequence",
        "open_push_in_sequence",
        "set_push_in_display_rate",
        "set_push_in_playback_range",
        "set_push_in_work_range",
        "capture_editor_screenshot",
    ]
    assert plan["operations"][4]["arguments"] == {
        "assetName": "NS_SHOT_AI_INK_IMPACT_001",
        "assetPath": "/Game/AI_Drafts/Niagara",
        "templateSystem": {
            "refPath": "/Niagara/DefaultAssets/Templates/Systems/FountainLightweight"
        },
    }
    assert plan["operations"][8]["arguments"] == {
        "package_path": "/Game/AI_Drafts/Sequences",
        "asset_name": "LS_SHOT_AI_INK_IMPACT_001",
    }
    assert plan["operations"][-1] == {
        "kind": "capture_editor_screenshot",
        "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
        "arguments": {},
        "screenshot": True,
    }
    assert plan["rollback"] == {
        "new_actors": [],
        "assets": [
            "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
            "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
            "/Game/AI_Drafts/Reports/SHOT_AI_INK_IMPACT_001",
        ],
        "transform_snapshots": [],
    }


def test_build_operation_plan_promotes_skill_pack_technique_refs():
    skill_packs = [
        {
            "pack_id": "study.video.Ink_Burst.abc123",
            "card_id": "video/Ink_Burst/abc123",
            "technique_ref": "fx.ink_burst@tutorial_03#12:40",
        },
        {
            "pack_id": "study.video.Camera_Push.def456",
            "card_id": "video/Camera_Push/def456",
            "technique_ref": "camera.push_in@tutorial_02#00:03:10",
        },
    ]

    plan = build_operation_plan(
        make_shot_spec(
            technique_refs=["fx.hand_authored@existing#00:01:00"],
            skill_packs=skill_packs,
        ),
        placement_positions=[(100.0, 200.0, 0.0)],
    )

    assert plan["technique_refs"] == [
        "fx.hand_authored@existing#00:01:00",
        "fx.ink_burst@tutorial_03#12:40",
        "camera.push_in@tutorial_02#00:03:10",
    ]


def test_build_operation_plan_rejects_absolute_position_in_shot_spec():
    shot_spec = make_shot_spec(
        placements=[
            {
                "asset_query": "ink shard",
                "relation": "at",
                "position": [1.0, 2.0, 3.0],
            }
        ]
    )

    with pytest.raises(ValueError, match="absolute world position"):
        build_operation_plan(shot_spec, placement_positions=[(1.0, 2.0, 3.0)])


def test_build_operation_plan_requires_position_per_placement():
    with pytest.raises(ValueError, match="placement_positions"):
        build_operation_plan(make_shot_spec(), placement_positions=[])


def test_build_operation_plan_expands_counted_placement_positions():
    shot_spec = make_shot_spec(
        placements=[
            {
                "asset_query": "ink shard",
                "relation": "line",
                "target": "hero",
                "count": 3,
                "spacing_cm": [120.0, 220.0],
            }
        ]
    )

    plan = build_operation_plan(
        shot_spec,
        placement_positions=[
            (0.0, 0.0, 0.0),
            (120.0, 0.0, 0.0),
            (240.0, 0.0, 0.0),
        ],
    )

    assert plan["placements"] == [
        {
            "asset_query": "ink shard",
            "relation": "line",
            "target": "hero",
            "instance_index": 0,
            "location": {"x": 0.0, "y": 0.0, "z": 0.0},
        },
        {
            "asset_query": "ink shard",
            "relation": "line",
            "target": "hero",
            "instance_index": 1,
            "location": {"x": 120.0, "y": 0.0, "z": 0.0},
        },
        {
            "asset_query": "ink shard",
            "relation": "line",
            "target": "hero",
            "instance_index": 2,
            "location": {"x": 240.0, "y": 0.0, "z": 0.0},
        },
    ]


def test_build_operation_plan_allows_missing_source_assets():
    plan = build_operation_plan(
        make_shot_spec(source_assets=None),
        placement_positions=[(0.0, 0.0, 0.0)],
    )

    assert plan["read_refs"] == ["/Game/Levels/MetaHumanSample"]


def test_build_operation_plan_rejects_unsafe_write_scope():
    shot_spec = make_shot_spec(write_scope="/Game/Production/")

    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        build_operation_plan(shot_spec, placement_positions=[(0.0, 0.0, 0.0)])
