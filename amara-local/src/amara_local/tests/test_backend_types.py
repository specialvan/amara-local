from amara_local.backends.types import (
    BackendCall,
    ToolSafetyClass,
    classify_tool,
)


def test_classify_tool_assigns_v2_safety_classes():
    assert (
        classify_tool(
            "toolset_registry.toolsets.core.scene.SceneTools.find_actors"
        )
        == ToolSafetyClass.READ_ONLY
    )
    assert (
        classify_tool("ToolsetRegistry.EditorAppToolset.CaptureEditorImage")
        == ToolSafetyClass.READ_ONLY
    )
    assert (
        classify_tool(
            "toolset_registry.toolsets.core.scene.SceneTools.spawn_actor"
        )
        == ToolSafetyClass.SCENE_WRITE
    )
    assert (
        classify_tool(
            "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        )
        == ToolSafetyClass.ASSET_WRITE
    )
    assert (
        classify_tool("toolset_registry.toolsets.core.asset.AssetTools.delete")
        == ToolSafetyClass.DESTRUCTIVE
    )
    assert classify_tool("execute_python_code") == ToolSafetyClass.ESCAPE_HATCH


def test_backend_call_records_classification():
    call = BackendCall(
        tool="ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
        arguments={},
    )

    assert call.safety_class == ToolSafetyClass.READ_ONLY
    assert call.to_tool_call() == {
        "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
        "arguments": {},
    }


def test_v1_operation_tools_have_known_backend_safety_classes():
    tool_names = [
        "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
        "NiagaraToolsets.NiagaraToolset_System.GetSystemSchema",
        "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
        "NiagaraToolsets.NiagaraToolset_System.GetSystemData",
        "NiagaraToolsets.NiagaraToolset_System.SetSystemData",
        "NiagaraToolsets.NiagaraToolset_System.GetSystemCompileState",
        "animation_toolset.toolsets.sequencer.SequencerTools.create_level_sequence",
        "animation_toolset.toolsets.sequencer.SequencerTools.open_sequence",
        "animation_toolset.toolsets.sequencer.SequencerTools.set_display_rate",
        "animation_toolset.toolsets.sequencer.SequencerTools.set_playback_range",
        "animation_toolset.toolsets.sequencer.SequencerTools.set_work_range",
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class",
        "ToolsetRegistry.EditorAppToolset.CaptureViewport",
    ]

    assert {
        tool_name: classify_tool(tool_name)
        for tool_name in tool_names
        if classify_tool(tool_name) == ToolSafetyClass.UNKNOWN
    } == {}


def test_official_inventory_tool_patterns_have_known_safety_classes():
    expected = {
        "describe_toolset": ToolSafetyClass.READ_ONLY,
        "load_toolset": ToolSafetyClass.READ_ONLY,
        "toolset_registry.toolsets.core.scene.SceneTools.trace_world": (
            ToolSafetyClass.READ_ONLY
        ),
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "toolset_registry.toolsets.core.scene.SceneTools.remove_from_scene": (
            ToolSafetyClass.DESTRUCTIVE
        ),
        "toolset_registry.toolsets.core.asset.AssetTools.write_file": (
            ToolSafetyClass.ASSET_WRITE
        ),
        "toolset_registry.toolsets.core.asset.AssetTools.can_edit_asset": (
            ToolSafetyClass.READ_ONLY
        ),
        "toolset_registry.toolsets.core.asset.AssetTools.move": (
            ToolSafetyClass.DESTRUCTIVE
        ),
        "SlateInspectorToolset.SlateInspectorToolset.Click": (
            ToolSafetyClass.ESCAPE_HATCH
        ),
        "ToolsetRegistry.EditorAppToolset.SelectActors": ToolSafetyClass.READ_ONLY,
        "ToolsetRegistry.EditorAppToolset.SetContentBrowserPath": (
            ToolSafetyClass.READ_ONLY
        ),
        "toolset_registry.toolsets.core.actor.ActorTools.has_tag": (
            ToolSafetyClass.READ_ONLY
        ),
        "toolset_registry.toolsets.core.object.ObjectTools.list_properties": (
            ToolSafetyClass.READ_ONLY
        ),
        "toolset_registry.toolsets.core.object.ObjectTools.set_properties": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "PCGToolset.PCGToolset.SpawnGraphInstance": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "PCGToolset.PCGToolset.ExecuteGraphInstance": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "ProgrammaticToolset.ProgrammaticToolset.Execute": (
            ToolSafetyClass.ESCAPE_HATCH
        ),
        "ProgrammaticToolset.ProgrammaticToolset.RunScript": (
            ToolSafetyClass.ESCAPE_HATCH
        ),
        "editor_toolset.toolsets.programmatic.ProgrammaticToolset.Execute": (
            ToolSafetyClass.ESCAPE_HATCH
        ),
        "animation_toolset.toolsets.sequencer.SequencerTools.add_section": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "animation_toolset.toolsets.sequencer.SequencerTools.copy_tracks": (
            ToolSafetyClass.READ_ONLY
        ),
        "animation_toolset.toolsets.keyframing.SequencerKeyframingTools.add_key_float": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools.is_layered_control_rig": (
            ToolSafetyClass.READ_ONLY
        ),
        "animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools.bake_to_control_rig": (
            ToolSafetyClass.SCENE_WRITE
        ),
        "animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools.export_fbx_from_rig": (
            ToolSafetyClass.ASSET_WRITE
        ),
        "NiagaraToolsets.NiagaraToolset_System.SetStackInputData": (
            ToolSafetyClass.ASSET_WRITE
        ),
        "NiagaraToolsets.NiagaraToolset_Component.SetVariable": (
            ToolSafetyClass.SCENE_WRITE
        ),
    }

    assert {
        tool_name: classify_tool(tool_name)
        for tool_name in expected
    } == expected
