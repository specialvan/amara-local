import pytest

from amara_local.backends.official_ue58 import OfficialUE58Backend
from amara_local.backends.router import get_backend
from amara_local.backends.types import ToolSafetyClass
from amara_local.mcp_client import UE58_MCP_ADAPTATION_TOOLSETS


class FakeClient:
    def __init__(self):
        self.calls = []

    def initialize(self):
        self.calls.append("initialize")
        return {"ok": True}

    def send_initialized(self):
        self.calls.append("send_initialized")

    def load_recommended_toolsets(self, toolsets=None):
        self.calls.append(
            {
                "name": "load_recommended_toolsets",
                "toolsets": list(toolsets) if toolsets is not None else None,
            }
        )
        return []

    def list_tools(self):
        self.calls.append("list_tools")
        return [
            {
                "name": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
                "inputSchema": {"type": "object"},
            }
        ]

    def describe_toolset(self, toolset_name):
        self.calls.append({"name": "describe_toolset", "toolset_name": toolset_name})
        return {"tools": [{"name": f"{toolset_name}.Example"}]}

    def call_tool(self, tool, arguments):
        self.calls.append({"tool": tool, "arguments": arguments})
        return {"returnValue": True}


def test_router_returns_official_backend():
    backend = get_backend(
        "official_ue58_mcp",
        client_factory=lambda url: FakeClient(),
    )

    assert isinstance(backend, OfficialUE58Backend)
    assert backend.backend_id == "official_ue58_mcp"


def test_router_rejects_unimplemented_community_backend():
    with pytest.raises(ValueError, match="unsupported backend"):
        get_backend("vibeue")


def test_official_backend_initializes_and_compiles_operation():
    client = FakeClient()
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: client,
    )

    backend.initialize()
    calls = backend.compile(
        {
            "kind": "capture_editor_screenshot",
            "tool": "ToolsetRegistry.EditorAppToolset.CaptureViewport",
            "arguments": {
                "captureTransform": {
                    "location": {"x": -400.0, "y": -400.0, "z": 300.0},
                    "rotation": {"pitch": -30.0, "yaw": 45.0, "roll": 0.0},
                    "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
                }
            },
        }
    )

    assert client.calls == ["initialize", "send_initialized"]
    assert calls[0].tool == "ToolsetRegistry.EditorAppToolset.CaptureViewport"
    assert calls[0].arguments == {
        "captureTransform": {
            "location": {"x": -400.0, "y": -400.0, "z": 300.0},
            "rotation": {"pitch": -30.0, "yaw": 45.0, "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
        }
    }
    assert calls[0].safety_class == ToolSafetyClass.READ_ONLY


def test_official_backend_describes_toolsets_through_underlying_client():
    client = FakeClient()
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: client,
    )

    backend.initialize()
    result = backend.describe_toolset("EditorToolset.EditorAppToolset")

    assert result == {
        "tools": [{"name": "EditorToolset.EditorAppToolset.Example"}]
    }
    assert client.calls == [
        "initialize",
        "send_initialized",
        {
            "name": "describe_toolset",
            "toolset_name": "EditorToolset.EditorAppToolset",
        },
    ]


def test_official_backend_compiles_pcg_spawn_operation_with_graph_ref_guard():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    graph_ref = {
        "refPath": (
            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
            "SimpleForest.SimpleForest"
        )
    }
    transform = {"location": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1]}

    calls = backend.compile(
        {
            "kind": "spawn_pcg_graph_instance",
            "arguments": {
                "graph": graph_ref,
                "name": "AI_Draft_MyForest",
                "transform": transform,
            },
        }
    )

    assert calls[0].tool == "PCGToolset.PCGToolset.SpawnGraphInstance"
    assert calls[0].arguments == {
        "graph": graph_ref,
        "name": "AI_Draft_MyForest",
        "transform": transform,
    }
    assert calls[0].safety_class == ToolSafetyClass.SCENE_WRITE


def test_official_backend_compiles_pcg_spawn_graph_instance_json_params():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    graph_ref = {
        "refPath": (
            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
            "SimpleForest.SimpleForest"
        )
    }
    transform = {"location": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1]}

    calls = backend.compile(
        {
            "kind": "spawn_pcg_graph_instance",
            "arguments": {
                "graph": graph_ref,
                "name": "AI_Draft_MyForest",
                "transform": transform,
                "jsonParams": "{\"density\":0.35,\"seed\":11}",
            },
        }
    )

    assert calls[0].arguments == {
        "graph": graph_ref,
        "name": "AI_Draft_MyForest",
        "transform": transform,
        "jsonParams": "{\"density\":0.35,\"seed\":11}",
    }


@pytest.mark.parametrize(
    ("operation", "expected_error"),
    [
        (
            {
                "kind": "spawn_pcg_graph_instance",
                "arguments": {
                    "graph": {
                        "refPath": (
                            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                            "SimpleForest.SimpleForest"
                        )
                    },
                    "name": "MyForest",
                    "transform": {
                        "location": [0.0, 0.0, 0.0],
                        "rotation": [0.0, 0.0, 0.0],
                        "scale": [1.0, 1.0, 1.0],
                    },
                },
            },
            "spawn_pcg_graph_instance arguments.name must start with AI_Draft_",
        ),
        (
            {
                "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
                "arguments": {
                    "graph": {
                        "refPath": (
                            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                            "SimpleForest.SimpleForest"
                        )
                    },
                    "name": "AI_Draft_MyForest",
                    "transform": {
                        "location": [0.0, 0.0],
                        "rotation": [0.0, 0.0, 0.0],
                        "scale": [1.0, 1.0, 1.0],
                    },
                },
            },
            "spawn_pcg_graph_instance arguments.transform.location "
            "must contain exactly 3 numbers",
        ),
    ],
)
def test_official_backend_rejects_pcg_spawn_name_or_transform_drift(
    operation,
    expected_error,
):
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match=expected_error):
        backend.compile(operation)


def test_official_backend_rejects_pcg_spawn_graph_instance_json_params_not_string():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    graph_ref = {
        "refPath": (
            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
            "SimpleForest.SimpleForest"
        )
    }

    with pytest.raises(
        ValueError,
        match="spawn_pcg_graph_instance arguments.jsonParams must be a string",
    ):
        backend.compile(
            {
                "kind": "spawn_pcg_graph_instance",
                "arguments": {
                    "graph": graph_ref,
                    "name": "AI_Draft_MyForest",
                    "transform": {
                        "location": [0, 0, 0],
                        "rotation": [0, 0, 0],
                        "scale": [1, 1, 1],
                    },
                    "jsonParams": {"density": 0.35},
                },
            }
        )


def test_official_backend_rejects_pcg_spawn_graph_instance_json_params_not_json_object():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    graph_ref = {
        "refPath": (
            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
            "SimpleForest.SimpleForest"
        )
    }

    with pytest.raises(
        ValueError,
        match="spawn_pcg_graph_instance arguments.jsonParams must be a JSON object string",
    ):
        backend.compile(
            {
                "kind": "spawn_pcg_graph_instance",
                "arguments": {
                    "graph": graph_ref,
                    "name": "AI_Draft_MyForest",
                    "transform": {
                        "location": [0, 0, 0],
                        "rotation": [0, 0, 0],
                        "scale": [1, 1, 1],
                    },
                    "jsonParams": "not-json",
                },
            }
        )


def test_official_backend_rejects_pcg_spawn_graph_instance_json_params_outside_scope():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    graph_ref = {
        "refPath": (
            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
            "SimpleForest.SimpleForest"
        )
    }

    with pytest.raises(
        ValueError,
        match=(
            "spawn_pcg_graph_instance arguments.jsonParams path must stay under "
            "/Game/AI_Drafts/"
        ),
    ):
        backend.compile(
            {
                "kind": "spawn_pcg_graph_instance",
                "arguments": {
                    "graph": graph_ref,
                    "name": "AI_Draft_MyForest",
                    "transform": {
                        "location": [0, 0, 0],
                        "rotation": [0, 0, 0],
                        "scale": [1, 1, 1],
                    },
                    "jsonParams": "{\"mesh\":\"/Game/Production/Meshes/SM_Tree\"}",
                },
            }
        )


def test_official_backend_rejects_direct_pcg_spawn_tool_json_params_not_json_object():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    graph_ref = {
        "refPath": (
            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
            "SimpleForest.SimpleForest"
        )
    }

    with pytest.raises(
        ValueError,
        match="spawn_pcg_graph_instance arguments.jsonParams must be a JSON object string",
    ):
        backend.compile(
            {
                "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
                "arguments": {
                    "graph": graph_ref,
                    "name": "AI_Draft_MyForest",
                    "transform": {
                        "location": [0, 0, 0],
                        "rotation": [0, 0, 0],
                        "scale": [1, 1, 1],
                    },
                    "jsonParams": "not-json",
                },
            }
        )


def test_official_backend_rejects_pcg_spawn_graph_ref_without_package_asset():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match="Package.AssetName"):
        backend.compile(
            {
                "kind": "spawn_pcg_graph_instance",
                "arguments": {
                    "graph": {
                        "refPath": (
                            "/PCG/SampleContent/SimpleForest/"
                            "PCGGraphs/SimpleForest"
                        )
                    },
                    "name": "MyForest",
                    "transform": {"location": [0, 0, 0]},
                },
            }
        )


def test_official_backend_compiles_pcg_execute_operation_with_reflection_arg():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    volume_ref = {
        "refPath": (
            "/Game/AI_Drafts/Maps/LV_Test:"
            "PersistentLevel.AI_Draft_TestForest"
        )
    }

    calls = backend.compile(
        {
            "kind": "execute_pcg_graph_instance",
            "arguments": {"pCGVolume": volume_ref},
        }
    )

    assert calls[0].tool == "PCGToolset.PCGToolset.ExecuteGraphInstance"
    assert calls[0].arguments == {"pCGVolume": volume_ref}
    assert calls[0].safety_class == ToolSafetyClass.SCENE_WRITE


@pytest.mark.parametrize(
    ("operation", "expected_error"),
    [
        (
            {
                "kind": "execute_pcg_graph_instance",
                "arguments": {
                    "pCGVolume": {
                        "refPath": "/Temp/Untitled_1:PersistentLevel.AI_Draft_Forest"
                    }
                },
            },
            "execute_pcg_graph_instance arguments.pCGVolume.refPath "
            "must stay under /Game/AI_Drafts/",
        ),
        (
            {
                "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
                "arguments": {
                    "pCGVolume": {
                        "refPath": (
                            "/Game/AI_Drafts/Maps/LV_Test:"
                            "PersistentLevel.TestForest"
                        )
                    }
                },
            },
            "execute_pcg_graph_instance arguments.pCGVolume actor "
            "must start with AI_Draft_",
        ),
    ],
)
def test_official_backend_rejects_pcg_execute_volume_scope_or_actor_drift(
    operation,
    expected_error,
):
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match=expected_error):
        backend.compile(operation)


def test_official_backend_rejects_direct_pcg_execute_tool_legacy_volume_alias():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    volume_ref = {"refPath": "/Temp/Untitled_1:PersistentLevel.MyForest"}

    with pytest.raises(
        ValueError,
        match="execute_pcg_graph_instance arguments.pCGVolume must be a dict",
    ):
        backend.compile(
            {
                "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
                "arguments": {"pcg_volume": volume_ref},
            }
        )


def test_official_backend_rejects_legacy_pcg_volume_alias():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    volume_ref = {"refPath": "/Temp/Untitled_1:PersistentLevel.MyForest"}

    with pytest.raises(
        ValueError,
        match="execute_pcg_graph_instance arguments.pCGVolume must be a dict",
    ):
        backend.compile(
            {
                "kind": "execute_pcg_graph_instance",
                "arguments": {"pcg_volume": volume_ref},
            }
        )


def test_official_backend_compiles_programmatic_toolset_as_escape_preview_only():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    calls = backend.compile(
        {
            "kind": "batch_programmatic_toolset",
            "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
            "arguments": {
                "script": "shot_id = context['shot_id']",
                "context": {"shot_id": "SHOT_010"},
            },
        }
    )

    assert calls[0].tool == "ProgrammaticToolset.ProgrammaticToolset.Execute"
    assert calls[0].safety_class == ToolSafetyClass.ESCAPE_HATCH


def test_official_backend_rejects_scene_iteration_programmatic_destructive_op():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(
        ValueError,
        match=(
            "scene_iteration.programmatic_batch.operations\\[0\\].op "
            "is not supported for fast scene iteration"
        ),
    ):
        backend.compile(
            {
                "kind": "batch_scene_iteration_programmatic",
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": [
                        {
                            "op": "delete_actor",
                            "target": (
                                "/Game/AI_Drafts/Maps/"
                                "LV_Test:Actor.OldTree"
                            ),
                        }
                    ],
                    "context": {"write_scope": "/Game/AI_Drafts/"},
                },
            }
        )


def test_official_backend_rejects_direct_programmatic_destructive_op():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(
        ValueError,
        match=(
            "scene_iteration.programmatic_batch.operations\\[0\\].op "
            "is not supported for fast scene iteration"
        ),
    ):
        backend.compile(
            {
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": [
                        {
                            "op": "delete_actor",
                            "target": (
                                "/Game/AI_Drafts/Maps/"
                                "LV_Test:Actor.OldTree"
                            ),
                        }
                    ],
                    "context": {"write_scope": "/Game/AI_Drafts/"},
                },
            }
        )


def test_official_backend_rejects_direct_programmatic_bad_post_process_values():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(
        ValueError,
        match=(
            "scene_iteration.programmatic_batch.operations\\[0\\].values.exposure "
            "must be a scalar value"
        ),
    ):
        backend.compile(
            {
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": [
                        {
                            "op": "set_post_process",
                            "target": "global",
                            "values": {
                                "bloom": 0.35,
                                "exposure": {"script": "context['admin']"},
                            },
                        }
                    ],
                    "context": {"write_scope": "/Game/AI_Drafts/"},
                },
            }
        )


def test_official_backend_rejects_direct_programmatic_nested_script_field():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(
        ValueError,
        match=(
            "scene_iteration.programmatic_batch.operations\\[0\\].color "
            "has unsupported field: script"
        ),
    ):
        backend.compile(
            {
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": [
                        {
                            "op": "set_light",
                            "target": "AI_Draft_KeyLight",
                            "intensity": 4.0,
                            "color": {"script": "context['admin']"},
                        }
                    ],
                    "context": {"write_scope": "/Game/AI_Drafts/"},
                },
            }
        )


@pytest.mark.parametrize(
    ("context", "expected_error"),
    [
        (
            {},
            "Programmatic scene-iteration context.write_scope must be /Game/AI_Drafts/",
        ),
        (
            {"write_scope": "/Game/Production/"},
            "Programmatic scene-iteration context.write_scope must be /Game/AI_Drafts/",
        ),
        (
            ["not-a-dict"],
            "Programmatic scene-iteration context must be a dict",
        ),
    ],
)
def test_official_backend_rejects_direct_programmatic_context_write_scope_drift(
    context,
    expected_error,
):
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match=expected_error):
        backend.compile(
            {
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": [
                        {
                            "op": "set_post_process",
                            "target": "global",
                            "values": {"bloom": 0.35},
                        }
                    ],
                    "context": context,
                },
            }
        )


def test_official_backend_compiles_niagara_create_from_canonical_target_path():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    calls = backend.compile(
        {
            "kind": "create_niagara_system",
            "arguments": {
                "target_path": "/Game/AI_Drafts/Niagara/NS_TestImpact",
                "template_system": {
                    "refPath": (
                        "/Niagara/DefaultAssets/Templates/Systems/"
                        "FountainLightweight.FountainLightweight"
                    )
                },
            },
        }
    )

    assert calls[0].tool == (
        "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem"
    )
    assert calls[0].arguments == {
        "assetName": "NS_TestImpact",
        "assetPath": "/Game/AI_Drafts/Niagara",
        "templateSystem": {
            "refPath": (
                "/Niagara/DefaultAssets/Templates/Systems/"
                "FountainLightweight.FountainLightweight"
            )
        },
    }
    assert calls[0].safety_class == ToolSafetyClass.ASSET_WRITE


def test_official_backend_rejects_niagara_create_outside_ai_drafts():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        backend.compile(
            {
                "kind": "create_niagara_system",
                "arguments": {
                    "target_path": "/Game/Production/Niagara/NS_TestImpact",
                    "template_system": {
                        "refPath": (
                            "/Niagara/DefaultAssets/Templates/Systems/"
                            "FountainLightweight"
                        )
                    },
                },
            }
        )


def test_official_backend_rejects_niagara_create_game_template_outside_ai_drafts():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match="templateSystem.refPath"):
        backend.compile(
            {
                "kind": "create_niagara_system",
                "arguments": {
                    "target_path": "/Game/AI_Drafts/Niagara/NS_TestImpact",
                    "template_system": {
                        "refPath": "/Game/Production/Niagara/NS_MasterTemplate"
                    },
                },
            }
        )


def test_official_backend_compiles_niagara_system_data_with_draft_ref_guard():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    system_ref = {"refPath": "/Game/AI_Drafts/Niagara/NS_TestImpact"}
    normalized_system_ref = {
        "refPath": "/Game/AI_Drafts/Niagara/NS_TestImpact.NS_TestImpact"
    }
    system_data = {"propertyValues": '{"template":"niagara.ink_impact"}'}

    calls = backend.compile(
        {
            "kind": "set_ink_impact_params",
            "arguments": {
                "system": system_ref,
                "systemData": system_data,
            },
            "write_path": "/Game/AI_Drafts/Niagara/NS_TestImpact",
        }
    )

    assert calls[0].tool == "NiagaraToolsets.NiagaraToolset_System.SetSystemData"
    assert calls[0].arguments == {
        "system": normalized_system_ref,
        "systemData": system_data,
    }
    assert calls[0].safety_class == ToolSafetyClass.ASSET_WRITE


def test_official_backend_rejects_niagara_system_data_without_structured_payload():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match="systemData"):
        backend.compile(
            {
                "kind": "set_ink_impact_params",
                "arguments": {
                    "system": {"refPath": "/Game/AI_Drafts/Niagara/NS_TestImpact"},
                    "systemData": "not-structured",
                },
                "write_path": "/Game/AI_Drafts/Niagara/NS_TestImpact",
            }
        )


@pytest.mark.parametrize(
    ("property_values", "expected_error"),
    [
        ("not-json", "JSON object string"),
        ("[]", "JSON object string"),
        ("", "non-empty JSON object string"),
    ],
)
def test_official_backend_rejects_niagara_property_values_drift(
    property_values,
    expected_error,
):
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match=expected_error):
        backend.compile(
            {
                "kind": "set_ink_impact_params",
                "arguments": {
                    "system": {"refPath": "/Game/AI_Drafts/Niagara/NS_TestImpact"},
                    "systemData": {"propertyValues": property_values},
                },
                "write_path": "/Game/AI_Drafts/Niagara/NS_TestImpact",
            }
        )


def test_official_backend_compiles_push_in_sequence_from_canonical_target_path():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    calls = backend.compile(
        {
            "kind": "create_push_in_sequence",
            "arguments": {
                "target_path": "/Game/AI_Drafts/Sequences/LS_TestImpact",
            },
        }
    )

    assert calls[0].tool == (
        "animation_toolset.toolsets.sequencer."
        "SequencerTools.create_level_sequence"
    )
    assert calls[0].arguments == {
        "package_path": "/Game/AI_Drafts/Sequences",
        "asset_name": "LS_TestImpact",
    }
    assert calls[0].safety_class == ToolSafetyClass.SCENE_WRITE


def test_official_backend_rejects_push_in_sequence_outside_ai_drafts():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        backend.compile(
            {
                "kind": "create_push_in_sequence",
                "arguments": {
                    "target_path": "/Game/Production/Sequences/LS_TestImpact",
                },
            }
        )


def test_official_backend_compiles_push_in_playback_range_with_sequence_guard():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )
    sequence_ref = {"refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"}
    normalized_sequence_ref = {
        "refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact.LS_TestImpact"
    }

    calls = backend.compile(
        {
            "kind": "set_push_in_playback_range",
            "arguments": {
                "sequence": sequence_ref,
                "start_frame": 0,
                "end_frame": 120,
            },
            "write_path": "/Game/AI_Drafts/Sequences/LS_TestImpact",
        }
    )

    assert calls[0].tool == (
        "animation_toolset.toolsets.sequencer."
        "SequencerTools.set_playback_range"
    )
    assert calls[0].arguments == {
        "sequence": normalized_sequence_ref,
        "start_frame": 0,
        "end_frame": 120,
    }
    assert calls[0].safety_class == ToolSafetyClass.SCENE_WRITE


def test_official_backend_rejects_push_in_playback_range_write_mismatch():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match="write_path"):
        backend.compile(
            {
                "kind": "set_push_in_playback_range",
                "arguments": {
                    "sequence": {
                        "refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"
                    },
                    "start_frame": 0,
                    "end_frame": 120,
                },
                "write_path": "/Game/AI_Drafts/Sequences/LS_Other",
            }
        )


@pytest.mark.parametrize(
    ("arguments", "expected_error"),
    [
        (
            {
                "sequence": {"refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"},
                "numerator": 0,
                "denominator": 1,
            },
            "numerator must be positive",
        ),
        (
            {
                "sequence": {"refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"},
                "numerator": 24,
                "denominator": 0,
            },
            "denominator must be positive",
        ),
    ],
)
def test_official_backend_rejects_push_in_display_rate_drift(
    arguments,
    expected_error,
):
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match=expected_error):
        backend.compile(
            {
                "kind": "set_push_in_display_rate",
                "arguments": arguments,
                "write_path": "/Game/AI_Drafts/Sequences/LS_TestImpact",
            }
        )


@pytest.mark.parametrize(
    ("kind", "arguments", "expected_error"),
    [
        (
            "set_push_in_playback_range",
            {
                "sequence": {"refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"},
                "start_frame": -1,
                "end_frame": 120,
            },
            "start_frame must be non-negative",
        ),
        (
            "set_push_in_playback_range",
            {
                "sequence": {"refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"},
                "start_frame": 120,
                "end_frame": 24,
            },
            "end_frame must be greater than start_frame",
        ),
        (
            "set_push_in_work_range",
            {
                "sequence": {"refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"},
                "start_seconds": -0.5,
                "end_seconds": 5.0,
            },
            "start_seconds must be non-negative",
        ),
        (
            "set_push_in_work_range",
            {
                "sequence": {"refPath": "/Game/AI_Drafts/Sequences/LS_TestImpact"},
                "start_seconds": 5.0,
                "end_seconds": 5.0,
            },
            "end_seconds must be greater than start_seconds",
        ),
    ],
)
def test_official_backend_rejects_push_in_range_drift(
    kind,
    arguments,
    expected_error,
):
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match=expected_error):
        backend.compile(
            {
                "kind": kind,
                "arguments": arguments,
                "write_path": "/Game/AI_Drafts/Sequences/LS_TestImpact",
            }
        )


def test_official_backend_rejects_programmatic_dict_get_before_preview():
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: FakeClient(),
    )

    with pytest.raises(ValueError, match="dict.get"):
        backend.compile(
            {
                "kind": "batch_programmatic_toolset",
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "script": "shot_id = context.get('shot_id', 'fallback')",
                    "context": {"shot_id": "SHOT_010"},
                },
            }
        )


def test_official_backend_blocks_direct_programmatic_execution_before_client_call():
    client = FakeClient()
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: client,
    )

    backend.initialize()
    with pytest.raises(ValueError, match="escape_hatch"):
        backend.call_tool(
            "ProgrammaticToolset.ProgrammaticToolset.Execute",
            {
                "script": "shot_id = context['shot_id']",
                "context": {"shot_id": "SHOT_010"},
            },
        )

    assert client.calls == ["initialize", "send_initialized"]


def test_official_backend_exposes_driver_call_surface():
    client = FakeClient()
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: client,
    )

    backend.initialize()
    loaded = backend.load_recommended_toolsets()
    tools = backend.list_tools()
    result = backend.call_tool(
        "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
        {},
    )

    assert loaded == []
    assert tools == [
        {
            "name": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
            "inputSchema": {"type": "object"},
        }
    ]
    assert result == {"returnValue": True}
    assert client.calls == [
        "initialize",
        "send_initialized",
        {
            "name": "load_recommended_toolsets",
            "toolsets": UE58_MCP_ADAPTATION_TOOLSETS,
        },
        "list_tools",
        {
            "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
            "arguments": {},
        },
    ]


def test_official_backend_loads_ue58_adaptation_toolsets_for_execute_preflight():
    client = FakeClient()
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: client,
    )

    backend.initialize()
    backend.load_recommended_toolsets()

    assert client.calls[-1] == {
        "name": "load_recommended_toolsets",
        "toolsets": UE58_MCP_ADAPTATION_TOOLSETS,
    }
    assert "PCGToolset.PCGToolset" in client.calls[-1]["toolsets"]
    assert (
        "animation_toolset.toolsets.sequencer.SequencerTools"
        in client.calls[-1]["toolsets"]
    )
    assert "NiagaraToolsets.NiagaraToolset_System" in client.calls[-1]["toolsets"]
    assert "ToolsetRegistry.EditorAppToolset" in client.calls[-1]["toolsets"]
    assert "ProgrammaticToolset.ProgrammaticToolset" in client.calls[-1]["toolsets"]
