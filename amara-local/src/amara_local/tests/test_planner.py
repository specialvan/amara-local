import pytest

from amara_local.backends.official_ue58 import OfficialUE58Backend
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
        "inspect_niagara_system_data",
        "set_ink_impact_params",
        "inspect_niagara_compile_state",
        "create_push_in_sequence",
        "open_push_in_sequence",
        "set_push_in_display_rate",
        "set_push_in_playback_range",
        "set_push_in_work_range",
        "add_stage_floor_to_scene",
        "add_stage_riser_to_scene",
        "add_stage_backdrop_to_scene",
        "add_stage_header_to_scene",
        "add_stage_left_wing_to_scene",
        "add_stage_right_wing_to_scene",
        "add_stage_left_column_to_scene",
        "add_stage_right_column_to_scene",
        "add_hero_plinth_to_scene",
        "add_hero_body_to_scene",
        "add_hero_head_to_scene",
        "add_hero_left_arm_to_scene",
        "add_hero_right_arm_to_scene",
        "add_hero_focus_prop_to_scene",
        "add_ink_impact_to_scene",
        "add_ink_impact_left_to_scene",
        "add_ink_impact_right_to_scene",
        "add_ink_shard_a_to_scene",
        "add_ink_shard_b_to_scene",
        "add_ink_shard_c_to_scene",
        "add_ink_shard_d_to_scene",
        "add_push_in_camera_to_scene",
        "add_key_light_to_scene",
        "resolve_key_light_component",
        "configure_key_light_component_core",
        "configure_key_light_component_color",
        "add_fill_light_to_scene",
        "resolve_fill_light_component",
        "configure_fill_light_component_core",
        "configure_fill_light_component_color",
        "add_rim_light_to_scene",
        "resolve_rim_light_component",
        "configure_rim_light_component_core",
        "configure_rim_light_component_color",
        "add_skylight_to_scene",
        "add_exp_height_fog_to_scene",
        "add_post_process_volume_to_scene",
        "configure_post_process_volume_settings",
        "configure_skylight_intensity",
        "configure_exp_height_fog_density",
        "clear_editor_selection",
        "capture_composition_clean_screenshot",
        "capture_composition_label_screenshot",
    ]
    assert plan["operations"][4]["arguments"] == {
        "assetName": "NS_SHOT_AI_INK_IMPACT_001",
        "assetPath": "/Game/AI_Drafts/Niagara",
        "templateSystem": {
            "refPath": (
                "/Niagara/DefaultAssets/Templates/Systems/"
                "FountainLightweight.FountainLightweight"
            )
        },
    }
    assert plan["operations"][8]["arguments"] == {
        "package_path": "/Game/AI_Drafts/Sequences",
        "asset_name": "LS_SHOT_AI_INK_IMPACT_001",
    }
    assert plan["operations"][13] == {
        "kind": "add_stage_floor_to_scene",
        "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
        "arguments": {
            "asset_path": "/Engine/BasicShapes/Cube",
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_StageFloor",
            "xform": {
                "location": {"x": 0.0, "y": 0.0, "z": -8.0},
                "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
                "scale": {"x": 7.2, "y": 5.6, "z": 0.08},
            },
            "snap_to_ground": False,
        },
        "write_path": "/Game/AI_Drafts/",
        "captures_actor_ref": True,
        "actor_label": "AI_Draft_SHOT_AI_INK_IMPACT_001_StageFloor",
        "asset_registry_entry_id": "blockout.stage.cube",
        "asset_source": "blockout",
        "asset_category": "set",
        "asset_state": "ready",
        "is_blockout": True,
    }
    assert {
        operation["kind"]: operation["asset_registry_entry_id"]
        for operation in plan["operations"]
        if operation["kind"].startswith(("add_stage_", "add_hero_"))
    } == {
        "add_stage_floor_to_scene": "blockout.stage.cube",
        "add_stage_riser_to_scene": "blockout.stage.cube",
        "add_stage_backdrop_to_scene": "blockout.stage.cube",
        "add_stage_header_to_scene": "blockout.stage.cube",
        "add_stage_left_wing_to_scene": "blockout.stage.cube",
        "add_stage_right_wing_to_scene": "blockout.stage.cube",
        "add_stage_left_column_to_scene": "blockout.stage.cylinder",
        "add_stage_right_column_to_scene": "blockout.stage.cylinder",
        "add_hero_plinth_to_scene": "blockout.hero.cylinder",
        "add_hero_body_to_scene": "blockout.hero.cylinder",
        "add_hero_head_to_scene": "blockout.hero.sphere",
        "add_hero_left_arm_to_scene": "blockout.hero.cube",
        "add_hero_right_arm_to_scene": "blockout.hero.cube",
        "add_hero_focus_prop_to_scene": "blockout.hero.cube",
    }
    assert all(
        operation["asset_source"] == "blockout"
        and operation["is_blockout"] is True
        for operation in plan["operations"]
        if operation["kind"].startswith(("add_stage_", "add_hero_"))
    )
    hero_head_operation = next(
        operation
        for operation in plan["operations"]
        if operation["kind"] == "add_hero_head_to_scene"
    )
    assert hero_head_operation["arguments"]["asset_path"] == "/Engine/BasicShapes/Sphere"
    assert hero_head_operation["arguments"]["name"] == (
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroHead"
    )
    assert hero_head_operation["arguments"]["xform"]["location"] == {
        "x": 0.0,
        "y": -20.0,
        "z": 236.0,
    }
    assert hero_head_operation["asset_registry_entry_id"] == "blockout.hero.sphere"
    assert hero_head_operation["asset_category"] == "hero"
    hero_body_operation = next(
        operation
        for operation in plan["operations"]
        if operation["kind"] == "add_hero_body_to_scene"
    )
    assert hero_body_operation["arguments"]["asset_path"] == (
        "/Engine/BasicShapes/Cylinder"
    )
    assert hero_body_operation["asset_registry_entry_id"] == "blockout.hero.cylinder"
    assert {
        operation["kind"]: operation["arguments"]["asset_path"]
        for operation in plan["operations"]
        if operation["kind"].startswith("add_ink_shard")
    } == {
        "add_ink_shard_a_to_scene": "/Engine/BasicShapes/Cone",
        "add_ink_shard_b_to_scene": "/Engine/BasicShapes/Cone",
        "add_ink_shard_c_to_scene": "/Engine/BasicShapes/Cone",
        "add_ink_shard_d_to_scene": "/Engine/BasicShapes/Cone",
    }
    assert sum(
        1
        for operation in plan["operations"]
        if operation["kind"].startswith("add_ink_impact")
    ) == 3
    key_light_config_operation = next(
        operation
        for operation in plan["operations"]
        if operation["kind"] == "configure_key_light_component_core"
    )
    assert key_light_config_operation == {
        "kind": "configure_key_light_component_core",
        "tool": "toolset_registry.toolsets.core.object.ObjectTools.set_properties",
        "arguments": {
            "instance": {
                "componentFromActorLabel": (
                    "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight"
                ),
                "componentProperty": "pointLightComponent",
            },
            "values": (
                '{"attenuationRadius":850.0,"intensity":18000.0,'
                '"sourceRadius":80.0}'
            ),
        },
        "write_path": "/Game/AI_Drafts/",
    }
    key_light_color_operation = next(
        operation
        for operation in plan["operations"]
        if operation["kind"] == "configure_key_light_component_color"
    )
    assert key_light_color_operation["arguments"]["values"] == (
        '{"lightColor":{"a":1.0,"b":0.68,"g":0.86,"r":1.0}}'
    )
    assert plan["operations"][-2]["kind"] == "capture_composition_clean_screenshot"
    assert plan["operations"][-2]["tool"] == "ToolsetRegistry.EditorAppToolset.CaptureViewport"
    assert plan["operations"][-3] == {
        "kind": "clear_editor_selection",
        "tool": "ToolsetRegistry.EditorAppToolset.SelectActors",
        "arguments": {"actors": []},
    }
    assert plan["operations"][-2]["arguments"]["captureTransform"] == {
        "location": {"x": -380.0, "y": -430.0, "z": 235.0},
        "rotation": {"pitch": -20.0, "yaw": 43.0, "roll": 0.0},
        "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
    }
    assert plan["operations"][-2]["arguments"]["annotations"] == {
        "gridSpacing": 0,
        "gridExtent": 0,
        "gridHeight": 0,
        "maxLabelDistance": 0,
        "classFilter": {"refPath": "/Script/Engine.Actor"},
        "maxLabels": 0,
    }
    assert plan["operations"][-2]["arguments"]["bShowUI"] is False
    assert plan["operations"][-2]["screenshot"] is True
    assert plan["operations"][-2]["screenshot_name"] == "composition-clean"
    assert plan["operations"][-1]["kind"] == "capture_composition_label_screenshot"
    assert plan["operations"][-1]["tool"] == "ToolsetRegistry.EditorAppToolset.CaptureViewport"
    assert plan["operations"][-1]["arguments"]["captureTransform"] == (
        plan["operations"][-2]["arguments"]["captureTransform"]
    )
    assert plan["operations"][-1]["arguments"]["annotations"] == {
        "gridSpacing": 0,
        "gridExtent": 0,
        "gridHeight": 0,
        "maxLabelDistance": 2600,
        "classFilter": {"refPath": "/Script/Engine.Actor"},
        "maxLabels": 8,
    }
    assert plan["operations"][-1]["arguments"]["bShowUI"] is False
    assert plan["operations"][-1]["screenshot"] is True
    assert plan["operations"][-1]["screenshot_name"] == "composition-labels"
    assert plan["rollback"] == {
        "new_actors": [],
        "assets": [
            "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
            "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
            "/Game/AI_Drafts/Reports/SHOT_AI_INK_IMPACT_001",
        ],
        "transform_snapshots": [],
    }


def test_build_operation_plan_compiles_full_vp_chain_for_official_ue58_backend():
    plan = build_operation_plan(
        make_shot_spec(),
        placement_positions=[(100.0, 200.0, 0.0)],
    )
    backend = OfficialUE58Backend(mcp_url="http://127.0.0.1:8586/mcp")

    preview_calls = [
        {
            "kind": operation["kind"],
            "tool": backend_call.tool,
            "arguments": backend_call.arguments,
            "safety_class": backend_call.safety_class.value,
        }
        for operation in plan["operations"]
        for backend_call in backend.compile(operation)
    ]

    assert [call["kind"] for call in preview_calls] == [
        operation["kind"] for operation in plan["operations"]
    ]
    assert {call["safety_class"] for call in preview_calls}.issubset(
        {"read_only", "asset_write", "scene_write"}
    )
    assert preview_calls[4] == {
        "kind": "create_niagara_system",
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
        "safety_class": "asset_write",
    }
    assert preview_calls[6] == {
        "kind": "set_ink_impact_params",
        "tool": "NiagaraToolsets.NiagaraToolset_System.SetSystemData",
        "arguments": plan["operations"][6]["arguments"],
        "safety_class": "asset_write",
    }
    assert preview_calls[8] == {
        "kind": "create_push_in_sequence",
        "tool": (
            "animation_toolset.toolsets.sequencer."
            "SequencerTools.create_level_sequence"
        ),
        "arguments": {
            "package_path": "/Game/AI_Drafts/Sequences",
            "asset_name": "LS_SHOT_AI_INK_IMPACT_001",
        },
        "safety_class": "scene_write",
    }
    assert preview_calls[11] == {
        "kind": "set_push_in_playback_range",
        "tool": (
            "animation_toolset.toolsets.sequencer."
            "SequencerTools.set_playback_range"
        ),
        "arguments": {
            "sequence": {
                "refPath": (
                    "/Game/AI_Drafts/Sequences/"
                    "LS_SHOT_AI_INK_IMPACT_001.LS_SHOT_AI_INK_IMPACT_001"
                )
            },
            "start_frame": 0,
            "end_frame": 120,
        },
        "safety_class": "scene_write",
    }
    stage_floor_call = next(
        call for call in preview_calls if call["kind"] == "add_stage_floor_to_scene"
    )
    assert stage_floor_call["tool"] == (
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    )
    assert stage_floor_call["safety_class"] == "scene_write"
    hero_body_call = next(
        call for call in preview_calls if call["kind"] == "add_hero_body_to_scene"
    )
    assert hero_body_call["tool"] == (
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    )
    assert hero_body_call["safety_class"] == "scene_write"
    assert preview_calls[-2] == {
        "kind": "capture_composition_clean_screenshot",
        "tool": "ToolsetRegistry.EditorAppToolset.CaptureViewport",
        "arguments": {
            "captureTransform": {
                "location": {"x": -380.0, "y": -430.0, "z": 235.0},
                "rotation": {"pitch": -20.0, "yaw": 43.0, "roll": 0.0},
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
            },
            "annotations": {
                "gridSpacing": 0,
                "gridExtent": 0,
                "gridHeight": 0,
                "maxLabelDistance": 0,
                "classFilter": {"refPath": "/Script/Engine.Actor"},
                "maxLabels": 0,
            },
            "bShowUI": False,
        },
        "safety_class": "read_only",
    }
    assert preview_calls[-1]["kind"] == "capture_composition_label_screenshot"
    assert preview_calls[-1]["tool"] == "ToolsetRegistry.EditorAppToolset.CaptureViewport"
    assert preview_calls[-1]["arguments"]["annotations"]["maxLabelDistance"] == 2600
    assert preview_calls[-1]["arguments"]["annotations"]["maxLabels"] == 8
    assert preview_calls[-3] == {
        "kind": "clear_editor_selection",
        "tool": "ToolsetRegistry.EditorAppToolset.SelectActors",
        "arguments": {"actors": []},
        "safety_class": "read_only",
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


def test_build_operation_plan_preserves_asset_primitives_for_execute_gate():
    asset_primitives = [
        {
            "primitive_id": "focus_burst_proxy",
            "capabilities": ["toon_npr_material", "mrq_preview_render"],
            "ue_asset_path": "/Game/AI_Drafts/FX/M_FocusBurstProxy",
            "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
            "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
            "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
            "source": {"origin": "project_owned"},
        }
    ]

    plan = build_operation_plan(
        make_shot_spec(asset_primitives=asset_primitives),
        placement_positions=[(100.0, 200.0, 0.0)],
    )

    assert plan["asset_primitives"] == asset_primitives


def test_build_operation_plan_routes_scene_iteration_through_programmatic_and_pcg():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    scene_iteration = {
        "mode": "fast_beautification",
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "volume_ref": {"refPath": pcg_actor_ref},
        },
        "programmatic_batch": {
            "operations": [
                {
                    "op": "ensure_folders",
                    "paths": [
                        "/Game/AI_Drafts/Sequences/",
                        "/Game/AI_Drafts/Niagara/",
                        "/Game/AI_Drafts/Reports/",
                    ],
                },
                {
                    "op": "set_post_process",
                    "target": "global",
                    "values": {"bloom": 0.35, "vignette": 0.2},
                },
            ]
        },
    }

    plan = build_operation_plan(
        make_shot_spec(scene_iteration=scene_iteration),
        placement_positions=[(100.0, 200.0, 0.0)],
    )

    assert plan["scene_iteration"] == scene_iteration
    assert [operation["kind"] for operation in plan["operations"][:3]] == [
        "batch_scene_iteration_programmatic",
        "spawn_pcg_graph_instance",
        "execute_pcg_graph_instance",
    ]
    assert plan["operations"][0] == {
        "kind": "batch_scene_iteration_programmatic",
        "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
        "arguments": {
            "operations": scene_iteration["programmatic_batch"]["operations"],
            "context": {
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "write_scope": "/Game/AI_Drafts/",
                "mode": "fast_beautification",
            },
        },
        "write_path": "/Game/AI_Drafts/",
        "requires_review": True,
    }
    assert plan["operations"][1] == {
        "kind": "spawn_pcg_graph_instance",
        "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
                "transform": scene_iteration["pcg"]["transform"],
            },
            "write_path": "/Game/AI_Drafts/",
    }
    assert plan["operations"][2] == {
        "kind": "execute_pcg_graph_instance",
        "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
        "arguments": {
            "pCGVolume": scene_iteration["pcg"]["volume_ref"],
        },
        "write_path": "/Game/AI_Drafts/",
    }
    assert (
        "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        not in {operation.get("tool") for operation in plan["operations"]}
    )
    assert plan["rollback"]["new_actors"] == [{"refPath": pcg_actor_ref}]
    assert "programmatic_scene_iteration_review" in plan["requires_human_review"]


def test_build_operation_plan_can_skip_standard_chain_for_fast_scene_iteration():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "volume_ref": {"refPath": pcg_actor_ref},
        },
    }

    plan = build_operation_plan(
        make_shot_spec(scene_iteration=scene_iteration),
        placement_positions=[(100.0, 200.0, 0.0)],
    )

    assert [operation["kind"] for operation in plan["operations"]] == [
        "spawn_pcg_graph_instance",
        "execute_pcg_graph_instance",
        "capture_editor_screenshot",
    ]
    assert plan["writes"] == [
        {"path": "/Game/AI_Drafts/", "asserted_scope": True},
    ]
    assert plan["rollback"] == {
        "new_actors": [{"refPath": pcg_actor_ref}],
        "assets": [],
        "transform_snapshots": [],
    }


def test_build_operation_plan_routes_scene_iteration_pcg_json_params_to_spawn():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "json_params": "{\"density\":0.35,\"seed\":11}",
            "volume_ref": {"refPath": pcg_actor_ref},
        },
    }

    plan = build_operation_plan(
        make_shot_spec(scene_iteration=scene_iteration),
        placement_positions=[(100.0, 200.0, 0.0)],
    )

    assert plan["operations"][0]["arguments"]["jsonParams"] == (
        scene_iteration["pcg"]["json_params"]
    )


def test_build_operation_plan_rejects_scene_iteration_pcg_json_params_not_string():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    scene_iteration = {
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "json_params": {"density": 0.35},
            "volume_ref": {"refPath": pcg_actor_ref},
        },
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.json_params must be a string",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_json_params_not_json_object():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    scene_iteration = {
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "json_params": "[\"not-object\"]",
            "volume_ref": {"refPath": pcg_actor_ref},
        },
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.json_params must be a JSON object string",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_json_params_outside_scope():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    scene_iteration = {
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "json_params": "{\"mesh\":\"/Game/Production/Meshes/SM_Tree\"}",
            "volume_ref": {"refPath": pcg_actor_ref},
        },
    }

    with pytest.raises(
        ValueError,
        match=(
            "scene_iteration.pcg.json_params path must stay under "
            "/Game/AI_Drafts/"
        ),
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_non_draft_volume_ref():
    scene_iteration = {
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "volume_ref": {
                "refPath": (
                    "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                    "PersistentLevel.SHOT_AI_INK_IMPACT_001_Forest"
                )
            },
        },
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.volume_ref actor must start with AI_Draft_",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_volume_name_mismatch():
    scene_iteration = {
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "volume_ref": {
                "refPath": (
                    "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                    "PersistentLevel.AI_Draft_Other_Forest"
                )
            },
        },
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.volume_ref actor must match pcg.name",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_graph_without_package_asset():
    scene_iteration = {
        "pcg": {
            "graph": {
                "refPath": "/PCG/SampleContent/SimpleForest/PCGGraphs/SimpleForest"
            },
            "name": "BadForest",
            "transform": {"location": [0.0, 0.0, 0.0]},
        }
    }

    with pytest.raises(ValueError, match="Package.AssetName"):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_bad_transform_vector():
    scene_iteration = {
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.transform.location must contain exactly 3 numbers",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_name_without_draft_prefix():
    scene_iteration = {
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.name must start with AI_Draft_",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_without_volume_ref():
    scene_iteration = {
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.volume_ref is required",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_pcg_legacy_volume_alias():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    scene_iteration = {
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                )
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "pcg_volume": {"refPath": pcg_actor_ref},
        }
    }

    with pytest.raises(
        ValueError,
        match="scene_iteration.pcg.volume_ref is required",
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_programmatic_path_outside_scope():
    scene_iteration = {
        "programmatic_batch": {
            "operations": [
                {"op": "set_post_process", "target": "/Game/Production/LV_Main"}
            ]
        }
    }

    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_programmatic_bad_ensure_folders_payload():
    scene_iteration = {
        "programmatic_batch": {
            "operations": [
                {
                    "op": "ensure_folders",
                    "paths": ["/Game/AI_Drafts/Maps/"],
                    "script": "delete everything",
                }
            ]
        }
    }

    with pytest.raises(
        ValueError,
        match=(
            "scene_iteration.programmatic_batch.operations\\[0\\] has "
            "unsupported field: script"
        ),
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_scene_iteration_programmatic_destructive_op():
    scene_iteration = {
        "programmatic_batch": {
            "operations": [
                {
                    "op": "delete_actor",
                    "target": "/Game/AI_Drafts/Maps/LV_Test:Actor.OldTree",
                }
            ]
        }
    }

    with pytest.raises(
        ValueError,
        match=(
            "scene_iteration.programmatic_batch.operations\\[0\\].op "
            "is not supported for fast scene iteration"
        ),
    ):
        build_operation_plan(
            make_shot_spec(scene_iteration=scene_iteration),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


def test_build_operation_plan_rejects_empty_scene_iteration_route():
    with pytest.raises(ValueError, match="programmatic_batch or pcg"):
        build_operation_plan(
            make_shot_spec(scene_iteration={"mode": "fast_beautification"}),
            placement_positions=[(100.0, 200.0, 0.0)],
        )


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


def test_build_operation_plan_real_asset_mode_uses_ue58_ready_entries():
    """real asset mode swaps blockout stage/hero proxies for curated UE5.8 assets."""
    shot_spec = make_shot_spec(asset_mode="real")
    plan = build_operation_plan(shot_spec, placement_positions=[(0.0, 0.0, 0.0)])

    real_scene_ops = [
        op
        for op in plan["operations"]
        if op["kind"].startswith("add_mw_landscape_")
        or op["kind"].startswith("add_dark_knight_to_scene")
    ]
    assert len(real_scene_ops) == 5
    scene_op_by_kind = {op["kind"]: op for op in real_scene_ops}

    mountain_op = scene_op_by_kind["add_mw_landscape_mountain_a_to_scene"]
    assert mountain_op["arguments"]["asset_path"] == (
        "/Game/MWLandscapeAutoMaterial/Meshes/Background/SM_MWAM_MountainA"
    )
    assert mountain_op["asset_source"] == "real"
    assert mountain_op["is_blockout"] is False
    assert mountain_op["asset_registry_entry_id"] == "real.scene.mw_landscape_master"

    hero_op = scene_op_by_kind["add_dark_knight_to_scene"]
    assert hero_op["arguments"]["asset_path"] == (
        "/Game/Dark_Knight/Dark_Knight_Male/Meshes/SKM_DKM_Full_With_Sword"
    )
    assert hero_op["asset_source"] == "real"

    animation_kinds = [
        op["kind"]
        for op in plan["operations"]
        if "dark_knight" in op["kind"] and "animation" in op["kind"]
        or op["kind"] == "bind_dark_knight_to_sequence"
    ]
    assert animation_kinds == [
        "bind_dark_knight_to_sequence",
        "add_dark_knight_animation_track",
        "add_dark_knight_animation_section",
        "set_dark_knight_animation_section_range",
        "set_dark_knight_animation_clip",
    ]
    clip_op = next(
        op for op in plan["operations"] if op["kind"] == "set_dark_knight_animation_clip"
    )
    assert clip_op["arguments"]["anim_sequence_path"] == (
        "/Game/Dark_Knight/Dark_Knight_Male/Animations/Anim_DKM_Attack_01"
    )
    assert clip_op["asset_registry_entry_id"] == (
        "real.animation.dark_knight_attack_01"
    )

    blockout_kinds = {
        op["kind"]
        for op in plan["operations"]
        if op["kind"].startswith("add_stage_")
        or op["kind"].startswith("add_hero_")
    }
    assert not blockout_kinds, (
        f"real asset mode must not contain blockout stage/hero ops: {blockout_kinds}"
    )


def test_build_operation_plan_blockout_mode_unchanged_when_asset_mode_unset():
    """default (blockout) mode keeps the existing V1 trace contract intact."""
    shot_spec = make_shot_spec()
    plan = build_operation_plan(shot_spec, placement_positions=[(0.0, 0.0, 0.0)])
    kinds = [op["kind"] for op in plan["operations"]]
    assert "add_mw_landscape_to_scene" not in kinds
    assert "add_dark_knight_to_scene" not in kinds
    assert "add_stage_floor_to_scene" in kinds
    assert "add_hero_body_to_scene" in kinds
