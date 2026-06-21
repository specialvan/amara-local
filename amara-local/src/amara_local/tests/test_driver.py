import json
import base64
import hashlib

import pytest

import amara_local.backends.official_ue58 as official_ue58_module
import amara_local.driver as driver_module
import amara_local.light_components as light_components
from amara_local.driver import build_rollback_plan, run_operation_plan
from amara_local.manifest import RunManifest
from amara_local.orchestrate.planner import build_operation_plan


def make_plan(**overrides):
    plan = {
        "plan_type": "amara_local.operation_plan",
        "mode": "dry_run",
        "shot_id": "SHOT_AI_INK_IMPACT_001",
        "writes": [
            {
                "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
                "asserted_scope": True,
            }
        ],
        "operations": [
            {
                "kind": "ensure_folder",
                "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
                "write_path": "/Game/AI_Drafts/Sequences/",
            }
        ],
        "rollback": {
            "new_actors": [],
            "assets": ["/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"],
            "transform_snapshots": [],
        },
        "requires_human_review": ["composition"],
    }
    plan.update(overrides)
    return plan


class FakeMCPClient:
    def __init__(self, failure=None):
        self.calls = []
        self.failure = failure
        self.loaded_toolsets = []

    def load_recommended_toolsets(self):
        self.loaded_toolsets.append("recommended")
        return [
            {
                "toolset": "toolset_registry.toolsets.core.asset.AssetTools",
                "result": {"returnValue": True},
            }
        ]

    def call_tool(self, name, arguments):
        self.calls.append({"name": name, "arguments": arguments})
        if self.failure is not None:
            raise self.failure
        return {"returnValue": True}


class ToolInventoryMCPClient(FakeMCPClient):
    def __init__(self, tools, failure=None):
        super().__init__(failure=failure)
        self.tools = tools

    def list_tools(self):
        self.calls.append({"name": "list_tools", "arguments": {}})
        return [
            tool
            if isinstance(tool, dict)
            else {"name": tool, "inputSchema": {"type": "object"}}
            for tool in self.tools
        ]


class ToolSearchInventoryMCPClient(FakeMCPClient):
    def __init__(self, descriptions):
        super().__init__()
        self.descriptions = descriptions

    def list_tools(self):
        self.calls.append({"name": "list_tools", "arguments": {}})
        return [
            {"name": "list_toolsets", "inputSchema": {"type": "object"}},
            {
                "name": "describe_toolset",
                "inputSchema": {
                    "type": "object",
                    "required": ["toolset_name"],
                    "properties": {"toolset_name": {"type": "string"}},
                },
            },
            {
                "name": "call_tool",
                "inputSchema": {
                    "type": "object",
                    "required": ["tool_name"],
                    "properties": {
                        "toolset_name": {"type": "string"},
                        "tool_name": {"type": "string"},
                        "arguments": {"type": "object"},
                    },
                },
            },
        ]

    def describe_toolset(self, toolset_name):
        self.calls.append(
            {"name": "describe_toolset", "arguments": {"toolset_name": toolset_name}}
        )
        return self.descriptions.get(toolset_name, {"tools": []})


def pcg_spawn_input_schema():
    return {
        "type": "object",
        "required": ["graph", "name", "transform"],
        "additionalProperties": False,
        "properties": {
            "graph": {
                "type": "object",
                "required": ["refPath"],
                "additionalProperties": False,
                "properties": {"refPath": {"type": "string"}},
            },
            "name": {"type": "string"},
            "transform": {
                "type": "object",
                "required": ["location", "rotation", "scale"],
                "additionalProperties": False,
                "properties": {
                    "location": {"type": "array", "items": {"type": "number"}},
                    "rotation": {"type": "array", "items": {"type": "number"}},
                    "scale": {"type": "array", "items": {"type": "number"}},
                },
            },
        },
    }


def pcg_execute_input_schema():
    return {
        "type": "object",
        "required": ["pCGVolume"],
        "additionalProperties": False,
        "properties": {
            "pCGVolume": {
                "type": "object",
                "required": ["refPath"],
                "additionalProperties": False,
                "properties": {"refPath": {"type": "string"}},
            },
        },
    }


def ref_path_schema():
    return {
        "type": "object",
        "required": ["refPath"],
        "additionalProperties": False,
        "properties": {"refPath": {"type": "string"}},
    }


def niagara_create_input_schema():
    return {
        "type": "object",
        "required": ["assetName", "assetPath", "templateSystem"],
        "additionalProperties": False,
        "properties": {
            "assetName": {"type": "string"},
            "assetPath": {"type": "string"},
            "templateSystem": ref_path_schema(),
        },
    }


def niagara_set_data_input_schema():
    return {
        "type": "object",
        "required": ["system", "systemData"],
        "additionalProperties": False,
        "properties": {
            "system": ref_path_schema(),
            "systemData": {
                "type": "object",
                "required": ["propertyValues"],
                "additionalProperties": False,
                "properties": {"propertyValues": {"type": "string"}},
            },
        },
    }


def sequencer_create_sequence_input_schema():
    return {
        "type": "object",
        "required": ["package_path", "asset_name"],
        "additionalProperties": False,
        "properties": {
            "package_path": {"type": "string"},
            "asset_name": {"type": "string"},
        },
    }


def sequencer_sequence_input_schema(required, extra_properties):
    return {
        "type": "object",
        "required": required,
        "additionalProperties": False,
        "properties": {
            "sequence": ref_path_schema(),
            **extra_properties,
        },
    }


def scene_add_from_class_input_schema():
    return {
        "type": "object",
        "required": ["actor_type", "name", "xform"],
        "additionalProperties": False,
        "properties": {
            "actor_type": ref_path_schema(),
            "name": {"type": "string"},
            "xform": {"type": "object"},
            "snap_to_ground": {"type": "boolean"},
        },
    }


def object_get_properties_input_schema():
    return {
        "type": "object",
        "required": ["instance", "properties"],
        "additionalProperties": False,
        "properties": {
            "instance": ref_path_schema(),
            "properties": {
                "type": "array",
                "items": {"type": "string"},
            },
        },
    }


def object_set_properties_input_schema():
    return {
        "type": "object",
        "required": ["instance", "values"],
        "additionalProperties": False,
        "properties": {
            "instance": ref_path_schema(),
            "values": {"type": "string"},
        },
    }


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_run_operation_plan_dry_run_writes_evidence_without_calling_mcp(
    tmp_path,
):
    client = FakeMCPClient()

    report = run_operation_plan(
        make_plan(),
        output_root=tmp_path,
        trace_id="trace-dry",
        mcp_client=client,
    )

    trace_dir = tmp_path / "trace-dry"
    assert report["status"] == "dry_run"
    assert report["execute"] is False
    assert report["plan_path"] == str(trace_dir / "plan.json")
    assert report["manifest_path"] == str(trace_dir / "manifest.json")
    assert report["blocker_path"] is None
    assert report["planned_writes"] == [
        {
            "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
            "asserted_scope": True,
        }
    ]
    assert client.calls == []

    assert read_json(trace_dir / "plan.json")["shot_id"] == "SHOT_AI_INK_IMPACT_001"
    assert read_json(trace_dir / "report.json") == report
    manifest = RunManifest.from_json(trace_dir / "manifest.json")
    assert manifest.mode == "dry_run"
    assert manifest.tool_calls == []
    assert manifest.writes == report["planned_writes"]
    assert manifest.blockers == []


def test_run_operation_plan_execute_blocks_client_without_tools_list_before_writes(tmp_path):
    client = FakeMCPClient()

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-execute",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["mcp_tool_preflight"] == {
        "status": "blocked",
        "checked": True,
        "reason": "MCP client must expose tools/list for execute preflight",
        "required_tools": [
            "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        ],
        "available_tool_count": 0,
        "available_tools": [],
        "missing_tools": [],
        "schema_checked_tool_count": 0,
        "schema_unchecked_tools": [
            "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        ],
        "schema_errors": [],
        "schema_fingerprints": [],
        "error": None,
    }
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == []
    assert report["blockers"] == [
        "MCP client does not expose tools/list during execute preflight"
    ]
    assert report["tool_calls"] == [
        {
            "tool": "load_toolset",
            "args": {
                "toolset_name": "toolset_registry.toolsets.core.asset.AssetTools"
            },
            "result": {"returnValue": True},
            "error": None,
        }
    ]
    assert "MCP client does not expose tools/list" in (
        tmp_path / "blockers" / "trace-execute.md"
    ).read_text(encoding="utf-8")


def test_run_operation_plan_execute_calls_bound_mcp_tools_after_tools_list_preflight(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    client = ToolInventoryMCPClient(tools=[tool_name])

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-execute",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert report["mcp_tool_preflight"]["status"] == "passed"
    assert report["mcp_tool_preflight"]["checked"] is True
    assert report["mcp_tool_preflight"]["required_tools"] == [tool_name]
    assert report["mcp_tool_preflight"]["missing_tools"] == []
    assert report["mcp_tool_preflight"]["schema_errors"] == []
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [
        {"name": "list_tools", "arguments": {}},
        {
            "name": tool_name,
            "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
        },
    ]
    assert report["tool_calls"] == [
        {
            "tool": "load_toolset",
            "args": {
                "toolset_name": "toolset_registry.toolsets.core.asset.AssetTools"
            },
            "result": {"returnValue": True},
            "error": None,
        },
        {
            "tool": tool_name,
            "args": {"path": "/Game/AI_Drafts/Sequences/"},
            "result": {"returnValue": True},
            "error": None,
        }
    ]
    manifest = RunManifest.from_json(tmp_path / "trace-execute" / "manifest.json")
    assert manifest.mode == "execute"
    assert manifest.tool_calls == report["tool_calls"]
    assert manifest.blockers == []


def test_execute_blocks_basicshape_hero_without_blockout_flag(tmp_path):
    client = FakeMCPClient()
    tool_name = "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    plan = make_plan(
        mode="execute",
        operations=[
            {
                "kind": "add_hero_body_to_scene",
                "tool": tool_name,
                "arguments": {
                    "asset_path": "/Engine/BasicShapes/Cylinder",
                    "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroBody",
                    "xform": {},
                    "snap_to_ground": False,
                },
                "write_path": "/Game/AI_Drafts/",
            }
        ],
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-unmarked-basicshape",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == [
        "Operation 'add_hero_body_to_scene' uses final-stage BasicShapes asset "
        "'/Engine/BasicShapes/Cylinder' without explicit blockout metadata"
    ]


def test_execute_blocks_basicshape_ink_shard_without_blockout_flag(tmp_path):
    # T1 review MAJOR M2: final-stage gate must cover ink shard / impact
    # operations, not only stage_* / hero_*.
    client = FakeMCPClient()
    tool_name = "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    plan = make_plan(
        mode="execute",
        operations=[
            {
                "kind": "add_ink_shard_a_to_scene",
                "tool": tool_name,
                "arguments": {
                    "asset_path": "/Engine/BasicShapes/Cone",
                    "name": "AI_Draft_SHOT_INK_SHARD_A",
                    "xform": {},
                    "snap_to_ground": False,
                },
                "write_path": "/Game/AI_Drafts/",
            }
        ],
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-unmarked-basicshape-ink",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == [
        "Operation 'add_ink_shard_a_to_scene' uses final-stage BasicShapes asset "
        "'/Engine/BasicShapes/Cone' without explicit blockout metadata"
    ]


def test_execute_allows_reserved_registry_entry_in_final_stage(tmp_path):
    # T1 review MAJOR M1: a reserved registry entry claims kind=real but is
    # not yet wired to a real Fab asset. The driver must NOT short-circuit
    # the final-stage BasicShapes gate on reserved entries; once an entry
    # is `state=reserved` it stays a placeholder, and an unmarked
    # BasicShapes under a reserved entry would still be blocked.
    tool_name = "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    client = ToolInventoryMCPClient(tools=[tool_name])
    plan = make_plan(
        mode="execute",
        operations=[
            {
                "kind": "add_stage_floor_to_scene",
                "tool": tool_name,
                "arguments": {
                    "asset_path": "/Engine/BasicShapes/Cube",
                    "name": "AI_Draft_RESERVED_StageFloor",
                    "xform": {},
                    "snap_to_ground": False,
                },
                "write_path": "/Game/AI_Drafts/",
                "asset_source": "real",
                "asset_state": "reserved",
            }
        ],
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-reserved-basicshape",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["blockers"] == [
        "Operation 'add_stage_floor_to_scene' uses final-stage BasicShapes asset "
        "'/Engine/BasicShapes/Cube' without explicit blockout metadata"
    ]


def test_execute_allows_blockout_flagged_basicshape(tmp_path):
    tool_name = "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    client = ToolInventoryMCPClient(tools=[tool_name])
    plan = make_plan(
        mode="execute",
        operations=[
            {
                "kind": "add_hero_body_to_scene",
                "tool": tool_name,
                "arguments": {
                    "asset_path": "/Engine/BasicShapes/Cylinder",
                    "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroBody",
                    "xform": {},
                    "snap_to_ground": False,
                },
                "write_path": "/Game/AI_Drafts/",
                "asset_source": "blockout",
                "is_blockout": True,
            }
        ],
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-marked-basicshape",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert report["blockers"] == []
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [
        {"name": "list_tools", "arguments": {}},
        {
            "name": tool_name,
            "arguments": {
                "asset_path": "/Engine/BasicShapes/Cylinder",
                "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroBody",
                "xform": {},
                "snap_to_ground": False,
            },
        },
    ]


def test_light_component_whitelist_single_source():
    assert driver_module.LIGHT_COMPONENT_VALUE_KEYS is (
        light_components.LIGHT_COMPONENT_VALUE_KEYS
    )
    assert official_ue58_module.LIGHT_COMPONENT_VALUE_KEYS is (
        light_components.LIGHT_COMPONENT_VALUE_KEYS
    )
    assert driver_module.LIGHT_COMPONENT_PROPERTY is light_components.LIGHT_COMPONENT_PROPERTY
    assert official_ue58_module.LIGHT_COMPONENT_PROPERTY is (
        light_components.LIGHT_COMPONENT_PROPERTY
    )


def test_run_operation_plan_execute_blocks_unbound_operations_before_writes(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        operations=[
            {
                "kind": "instantiate_niagara_template",
                "template": "niagara.ink_impact",
                "target_path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
            }
        ]
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-unbound",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.calls == []
    assert report["blockers"] == [
        "Operation 'instantiate_niagara_template' has no MCP tool binding"
    ]
    blocker_path = tmp_path / "blockers" / "trace-unbound.md"
    assert report["blocker_path"] == str(blocker_path)
    assert "instantiate_niagara_template" in blocker_path.read_text(
        encoding="utf-8"
    )
    manifest = RunManifest.from_json(tmp_path / "trace-unbound" / "manifest.json")
    assert manifest.blockers == report["blockers"]


def test_run_operation_plan_execute_blocks_escape_hatch_tools_before_loading(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        operations=[
            {
                "kind": "run_python",
                "tool": "execute_python_code",
                "arguments": {"code": "print('unsafe')"},
            }
        ]
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-escape-hatch",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["blockers"] == [
        "Operation 'run_python' uses escape_hatch tool 'execute_python_code' "
        "and cannot execute automatically"
    ]
    approval_path = tmp_path / "trace-escape-hatch" / "approval_request.json"
    approval_markdown_path = (
        tmp_path / "trace-escape-hatch" / "approval_request.md"
    )
    assert report["approval_request_path"] == str(approval_path)
    assert report["approval_request_markdown_path"] == str(approval_markdown_path)
    approval = read_json(approval_path)
    assert report["approval_request"] == approval
    assert approval["request_type"] == (
        "amara_local.dangerous_tool_approval_request"
    )
    assert approval["trace_id"] == "trace-escape-hatch"
    assert approval["status"] == "pending_human_review"
    assert approval["execution_policy"] == "automatic_execute_blocked"
    assert approval["signature"]["status"] == "unsigned"
    assert approval["signature"]["signable_payload_hash"].startswith("sha256:")
    assert approval["blocked_operations"] == [
        {
            "index": 0,
            "kind": "run_python",
            "tool": "execute_python_code",
            "safety_class": "escape_hatch",
            "arguments_hash": approval["blocked_operations"][0]["arguments_hash"],
            "operation_hash": approval["blocked_operations"][0]["operation_hash"],
        }
    ]
    assert approval["blocked_operations"][0]["arguments_hash"].startswith("sha256:")
    assert approval_markdown_path.exists()
    markdown = approval_markdown_path.read_text(encoding="utf-8")
    assert "automatic execute remains blocked" in markdown
    assert "execute_python_code" in markdown
    assert "dangerous_tool_approval" in markdown
    assert "human_reviewer" in markdown


def test_run_operation_plan_execute_blocks_scene_iteration_programmatic_before_loading(
    tmp_path,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "programmatic_batch": {
            "operations": [
                {
                    "op": "set_post_process",
                    "target": "global",
                    "values": {"bloom": 0.35},
                }
            ],
        },
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                ),
            },
        },
    }
    plan = build_operation_plan(
        {
            "shot_id": "SHOT_AI_INK_IMPACT_001",
            "duration_seconds": 5,
            "host_level": "/Game/Levels/MetaHumanSample",
            "write_scope": "/Game/AI_Drafts/",
            "placements": [],
            "camera": {"type": "push_in"},
            "fx": {"template": "niagara.ink_impact", "params": {}},
            "scene_iteration": scene_iteration,
            "requires_human_review": ["composition"],
        },
        placement_positions=[],
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-scene-iteration-programmatic",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["mcp_tool_preflight"]["reason"] == (
        "execute blocked before tools/list preflight"
    )
    assert report["mcp_tool_preflight"]["required_tools"][:3] == [
        "ProgrammaticToolset.ProgrammaticToolset.Execute",
        "PCGToolset.PCGToolset.SpawnGraphInstance",
        "PCGToolset.PCGToolset.ExecuteGraphInstance",
    ]
    assert report["blockers"] == [
        "Operation 'batch_scene_iteration_programmatic' uses escape_hatch tool "
        "'ProgrammaticToolset.ProgrammaticToolset.Execute' and cannot execute "
        "automatically"
    ]
    approval = read_json(
        tmp_path / "trace-scene-iteration-programmatic" / "approval_request.json"
    )
    assert approval["blocked_operations"] == [
        {
            "index": 0,
            "kind": "batch_scene_iteration_programmatic",
            "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
            "safety_class": "escape_hatch",
            "arguments_hash": approval["blocked_operations"][0]["arguments_hash"],
            "operation_hash": approval["blocked_operations"][0]["operation_hash"],
            "write_path": "/Game/AI_Drafts/",
        }
    ]
    blocker_markdown = (
        tmp_path / "blockers" / "trace-scene-iteration-programmatic.md"
    ).read_text(encoding="utf-8")
    assert "ProgrammaticToolset.ProgrammaticToolset.Execute" in blocker_markdown
    assert "PCGToolset.PCGToolset.SpawnGraphInstance" not in blocker_markdown


def test_run_operation_plan_execute_infers_programmatic_scene_review_for_raw_plan(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        scene_iteration={
            "mode": "fast_beautification",
            "programmatic_batch": {
                "operations": [
                    {
                        "op": "set_post_process",
                        "target": "global",
                        "values": {"bloom": 0.35},
                    }
                ],
            },
        },
        operations=[
            {
                "kind": "batch_scene_iteration_programmatic",
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": [
                        {
                            "op": "set_post_process",
                            "target": "global",
                            "values": {"bloom": 0.35},
                        }
                    ],
                    "context": {
                        "shot_id": "SHOT_AI_INK_IMPACT_001",
                        "write_scope": "/Game/AI_Drafts/",
                        "mode": "fast_beautification",
                    },
                },
                "write_path": "/Game/AI_Drafts/",
                "requires_review": True,
            }
        ],
        requires_human_review=["composition"],
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-raw-scene-iteration-programmatic",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    approval = read_json(
        tmp_path
        / "trace-raw-scene-iteration-programmatic"
        / "approval_request.json"
    )
    assert approval["required_review"] == [
        "composition",
        "programmatic_scene_iteration_review",
        "dangerous_tool_approval",
    ]


@pytest.mark.parametrize(
    ("drift", "expected_blocker"),
    [
        (
            "missing_operation",
            "scene_iteration.programmatic_batch requires "
            "batch_scene_iteration_programmatic operation",
        ),
        ("operations_not_list", "scene_iteration operations field must be a list"),
        ("scene_iteration_not_dict", "scene_iteration field must be a dict"),
        (
            "missing_scene_iteration_route",
            "scene_iteration must include programmatic_batch or pcg",
        ),
        (
            "standard_chain_flag_drift",
            "scene_iteration.include_standard_chain must be a bool",
        ),
        (
            "programmatic_batch_not_dict",
            "scene_iteration.programmatic_batch must be a dict",
        ),
        ("pcg_not_dict", "scene_iteration.pcg must be a dict"),
        (
            "duplicate_operation",
            "scene_iteration.programmatic_batch requires exactly one "
            "batch_scene_iteration_programmatic operation",
        ),
        (
            "missing_batch_operations",
            "scene_iteration.programmatic_batch.operations must be a non-empty list",
        ),
        (
            "empty_batch_operations",
            "scene_iteration.programmatic_batch.operations must be a non-empty list",
        ),
        (
            "non_list_batch_operations",
            "scene_iteration.programmatic_batch.operations must be a non-empty list",
        ),
        (
            "dict_get_batch_payload",
            "ProgrammaticToolset strict dict payloads may reject "
            "dict.get(key, default); validate required keys and use "
            "explicit dict[key] access instead",
        ),
        (
            "destructive_batch_op",
            "scene_iteration.programmatic_batch.operations[0].op "
            "is not supported for fast scene iteration",
        ),
        (
            "bad_post_process_values",
            "scene_iteration.programmatic_batch.operations[0].values.exposure "
            "must be a scalar value",
        ),
        (
            "tool_drift",
            "scene_iteration.programmatic_batch operation tool must be "
            "ProgrammaticToolset.ProgrammaticToolset.Execute",
        ),
        (
            "missing_review_marker",
            "scene_iteration.programmatic_batch operation must require review",
        ),
        (
            "batch_payload_drift",
            "scene_iteration.programmatic_batch operation operations must match "
            "scene_iteration.programmatic_batch.operations",
        ),
        (
            "write_path_drift",
            "scene_iteration.programmatic_batch operation write_path must be "
            "/Game/AI_Drafts/",
        ),
        (
            "context_write_scope_drift",
            "scene_iteration.programmatic_batch operation context.write_scope must be "
            "/Game/AI_Drafts/",
        ),
        (
            "context_mode_drift",
            "scene_iteration.programmatic_batch operation context.mode must match "
            "scene_iteration.mode",
        ),
        (
            "context_shot_id_drift",
            "scene_iteration.programmatic_batch operation context.shot_id must match "
            "plan shot_id",
        ),
    ],
)
def test_run_operation_plan_execute_blocks_scene_iteration_programmatic_plan_drift_before_loading(
    tmp_path,
    drift,
    expected_blocker,
):
    client = FakeMCPClient()
    batch_operations = [
        {
            "op": "set_post_process",
            "target": "global",
            "values": {"bloom": 0.35},
        }
    ]
    plan = make_plan(
        scene_iteration={
            "mode": "fast_beautification",
            "programmatic_batch": {"operations": batch_operations},
        },
        operations=[
            {
                "kind": "batch_scene_iteration_programmatic",
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": list(batch_operations),
                    "context": {
                        "shot_id": "SHOT_AI_INK_IMPACT_001",
                        "write_scope": "/Game/AI_Drafts/",
                        "mode": "fast_beautification",
                    },
                },
                "write_path": "/Game/AI_Drafts/",
                "requires_review": True,
            }
        ],
        requires_human_review=[
            "composition",
            "programmatic_scene_iteration_review",
        ],
    )
    if drift == "missing_operation":
        plan["operations"] = []
    elif drift == "operations_not_list":
        plan["operations"] = {"kind": "batch_scene_iteration_programmatic"}
    elif drift == "scene_iteration_not_dict":
        plan["scene_iteration"] = ["not-a-dict"]
    elif drift == "missing_scene_iteration_route":
        plan["scene_iteration"] = {"mode": "fast_beautification"}
    elif drift == "standard_chain_flag_drift":
        plan["scene_iteration"]["include_standard_chain"] = "false"
    elif drift == "programmatic_batch_not_dict":
        plan["scene_iteration"]["programmatic_batch"] = ["not-a-dict"]
    elif drift == "pcg_not_dict":
        plan["scene_iteration"]["pcg"] = ["not-a-dict"]
    elif drift == "duplicate_operation":
        plan["operations"].append(dict(plan["operations"][0]))
    elif drift == "missing_batch_operations":
        plan["scene_iteration"]["programmatic_batch"].pop("operations")
        plan["operations"][0]["arguments"].pop("operations")
    elif drift == "empty_batch_operations":
        plan["scene_iteration"]["programmatic_batch"]["operations"] = []
        plan["operations"][0]["arguments"]["operations"] = []
    elif drift == "non_list_batch_operations":
        plan["scene_iteration"]["programmatic_batch"]["operations"] = {
            "op": "set_post_process",
        }
        plan["operations"][0]["arguments"]["operations"] = {
            "op": "set_post_process",
        }
    elif drift == "dict_get_batch_payload":
        batch_operations = [
            {
                "op": "run_scene_iteration_script",
                "script": "shot_id = context.get('shot_id', 'fallback')",
            }
        ]
        plan["scene_iteration"]["programmatic_batch"]["operations"] = batch_operations
        plan["operations"][0]["arguments"]["operations"] = list(batch_operations)
    elif drift == "destructive_batch_op":
        batch_operations = [
            {
                "op": "delete_actor",
                "target": "/Game/AI_Drafts/Maps/LV_Test:Actor.OldTree",
            }
        ]
        plan["scene_iteration"]["programmatic_batch"]["operations"] = batch_operations
        plan["operations"][0]["arguments"]["operations"] = list(batch_operations)
    elif drift == "bad_post_process_values":
        batch_operations = [
            {
                "op": "set_post_process",
                "target": "global",
                "values": {
                    "bloom": 0.35,
                    "exposure": {"script": "context['admin']"},
                },
            }
        ]
        plan["scene_iteration"]["programmatic_batch"]["operations"] = batch_operations
        plan["operations"][0]["arguments"]["operations"] = list(batch_operations)
    elif drift == "tool_drift":
        plan["operations"][0]["tool"] = "execute_python_code"
    elif drift == "missing_review_marker":
        plan["operations"][0].pop("requires_review")
    elif drift == "batch_payload_drift":
        plan["operations"][0]["arguments"]["operations"] = [
            {"op": "set_post_process", "target": "global", "values": {"bloom": 0.9}}
        ]
    elif drift == "write_path_drift":
        plan["operations"][0]["write_path"] = "/Game/Production/"
    elif drift == "context_write_scope_drift":
        plan["operations"][0]["arguments"]["context"]["write_scope"] = (
            "/Game/Production/"
        )
    elif drift == "context_mode_drift":
        plan["operations"][0]["arguments"]["context"]["mode"] = "slow_beautification"
    elif drift == "context_shot_id_drift":
        plan["operations"][0]["arguments"]["context"]["shot_id"] = "SHOT_OTHER"

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id=f"trace-scene-iteration-programmatic-{drift}",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert expected_blocker in report["blockers"]
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"


def test_run_operation_plan_execute_blocks_scene_iteration_pcg_without_execute_before_loading(
    tmp_path,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                ),
            },
        },
    }
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=[
            {
                "kind": "spawn_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
                "arguments": {
                    "graph": scene_iteration["pcg"]["graph"],
                    "name": scene_iteration["pcg"]["name"],
                    "transform": scene_iteration["pcg"]["transform"],
                },
                "write_path": "/Game/AI_Drafts/",
            },
            {
                "kind": "capture_editor_screenshot",
                "tool": "EditorActorSubsystem.capture_editor_image",
                "arguments": {},
            },
        ],
        rollback={
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-scene-iteration-pcg-missing-execute",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["mcp_tool_preflight"]["reason"] == (
        "execute blocked before tools/list preflight"
    )
    assert report["blockers"] == [
        "scene_iteration.pcg requires execute_pcg_graph_instance operation"
    ]


@pytest.mark.parametrize(
    ("operation_kind", "argument_key", "bad_value", "expected_blocker"),
    [
        (
            "spawn_pcg_graph_instance",
            "graph",
            {"refPath": "/PCG/Other/Graph.Other"},
            "scene_iteration.pcg spawn operation graph must match "
            "scene_iteration.pcg.graph",
        ),
        (
            "spawn_pcg_graph_instance",
            "name",
            "AI_Draft_SHOT_AI_INK_IMPACT_001_OtherForest",
            "scene_iteration.pcg spawn operation name must match "
            "scene_iteration.pcg.name",
        ),
        (
            "spawn_pcg_graph_instance",
            "transform",
            {
                "location": [100.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "scene_iteration.pcg spawn operation transform must match "
            "scene_iteration.pcg.transform",
        ),
        (
            "execute_pcg_graph_instance",
            "pCGVolume",
            {
                "refPath": (
                    "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_OtherForest"
                ),
            },
            "scene_iteration.pcg execute operation pCGVolume must match "
            "scene_iteration.pcg.volume_ref",
        ),
        (
            "spawn_pcg_graph_instance",
            "jsonParams",
            "{\"density\":0.7}",
            "scene_iteration.pcg spawn operation jsonParams must match "
            "scene_iteration.pcg.json_params",
        ),
    ],
)
def test_run_operation_plan_execute_blocks_scene_iteration_pcg_argument_drift_before_loading(
    tmp_path,
    operation_kind,
    argument_key,
    bad_value,
    expected_blocker,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "json_params": "{\"density\":0.35,\"seed\":11}",
            "volume_ref": {
                "refPath": (
                    "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                ),
            },
        },
    }
    operations = [
        {
            "kind": "spawn_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": scene_iteration["pcg"]["name"],
                "transform": scene_iteration["pcg"]["transform"],
                "jsonParams": scene_iteration["pcg"]["json_params"],
            },
            "write_path": "/Game/AI_Drafts/",
        },
        {
            "kind": "execute_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
            "write_path": "/Game/AI_Drafts/",
        },
        {
            "kind": "capture_editor_screenshot",
            "tool": "EditorActorSubsystem.capture_editor_image",
            "arguments": {},
        },
    ]
    for operation in operations:
        if operation["kind"] == operation_kind:
            operation["arguments"][argument_key] = bad_value
            break
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=operations,
        rollback={
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id=f"trace-scene-iteration-pcg-{argument_key}-drift",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == [expected_blocker]


@pytest.mark.parametrize(
    ("operation_kind", "field", "bad_value", "expected_blocker"),
    [
        (
            "spawn_pcg_graph_instance",
            "tool",
            "toolset_registry.toolsets.core.object.ObjectTools.SpawnActor",
            "scene_iteration.pcg spawn operation tool must be "
            "PCGToolset.PCGToolset.SpawnGraphInstance",
        ),
        (
            "execute_pcg_graph_instance",
            "tool",
            "PCGToolset.PCGToolset.GetGraphInstanceParams",
            "scene_iteration.pcg execute operation tool must be "
            "PCGToolset.PCGToolset.ExecuteGraphInstance",
        ),
        (
            "spawn_pcg_graph_instance",
            "arguments",
            [],
            "scene_iteration.pcg spawn operation arguments must be a dict",
        ),
        (
            "execute_pcg_graph_instance",
            "arguments",
            "pCGVolume",
            "scene_iteration.pcg execute operation arguments must be a dict",
        ),
    ],
)
def test_run_operation_plan_execute_blocks_scene_iteration_pcg_tool_and_argument_shape_drift_before_loading(
    tmp_path,
    operation_kind,
    field,
    bad_value,
    expected_blocker,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                ),
            },
        },
    }
    operations = [
        {
            "kind": "spawn_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": scene_iteration["pcg"]["name"],
                "transform": scene_iteration["pcg"]["transform"],
            },
            "write_path": "/Game/AI_Drafts/",
        },
        {
            "kind": "execute_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
            "write_path": "/Game/AI_Drafts/",
        },
    ]
    for operation in operations:
        if operation["kind"] == operation_kind:
            operation[field] = bad_value
            break
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=operations,
        rollback={
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id=f"trace-scene-iteration-pcg-{operation_kind}-{field}-drift",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == [expected_blocker]


@pytest.mark.parametrize(
    ("operation_kind", "expected_blocker"),
    [
        (
            "spawn_pcg_graph_instance",
            "scene_iteration.pcg requires exactly one "
            "spawn_pcg_graph_instance operation",
        ),
        (
            "execute_pcg_graph_instance",
            "scene_iteration.pcg requires exactly one "
            "execute_pcg_graph_instance operation",
        ),
    ],
)
def test_run_operation_plan_execute_blocks_duplicate_scene_iteration_pcg_operations_before_loading(
    tmp_path,
    operation_kind,
    expected_blocker,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                ),
            },
        },
    }
    operations = [
        {
            "kind": "spawn_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": scene_iteration["pcg"]["name"],
                "transform": scene_iteration["pcg"]["transform"],
            },
            "write_path": "/Game/AI_Drafts/",
        },
        {
            "kind": "execute_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
            "write_path": "/Game/AI_Drafts/",
        },
    ]
    duplicate_operation = next(
        dict(operation)
        for operation in operations
        if operation["kind"] == operation_kind
    )
    duplicate_operation["arguments"] = dict(duplicate_operation["arguments"])
    operations.append(duplicate_operation)
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=operations,
        rollback={
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id=f"trace-scene-iteration-pcg-duplicate-{operation_kind}",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == [expected_blocker]


def test_run_operation_plan_execute_blocks_scene_iteration_pcg_missing_execute_volume_before_loading(
    tmp_path,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                ),
            },
        },
    }
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=[
            {
                "kind": "spawn_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
                "arguments": {
                    "graph": scene_iteration["pcg"]["graph"],
                    "name": scene_iteration["pcg"]["name"],
                    "transform": scene_iteration["pcg"]["transform"],
                },
                "write_path": "/Game/AI_Drafts/",
            },
            {
                "kind": "execute_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
                "arguments": {},
                "write_path": "/Game/AI_Drafts/",
            },
        ],
        rollback={
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-scene-iteration-pcg-missing-volume-arg",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == [
        "scene_iteration.pcg execute operation requires pCGVolume"
    ]


@pytest.mark.parametrize(
    ("rollback", "expected_blockers"),
    [
        (
            ["not-a-dict"],
            ["scene_iteration rollback field must be a dict"],
        ),
        (
            {
                "new_actors": {
                    "refPath": (
                        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                    ),
                },
                "assets": [],
                "transform_snapshots": [],
            },
            ["scene_iteration.pcg rollback.new_actors must be a list"],
        ),
        (
            {"new_actors": [], "assets": [], "transform_snapshots": []},
            [
                "scene_iteration.pcg rollback.new_actors must include "
                "scene_iteration.pcg.volume_ref"
            ],
        ),
    ],
)
def test_run_operation_plan_execute_blocks_scene_iteration_pcg_rollback_drift_before_loading(
    tmp_path,
    rollback,
    expected_blockers,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                ),
            },
        },
    }
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=[
            {
                "kind": "spawn_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
                "arguments": {
                    "graph": scene_iteration["pcg"]["graph"],
                    "name": scene_iteration["pcg"]["name"],
                    "transform": scene_iteration["pcg"]["transform"],
                },
                "write_path": "/Game/AI_Drafts/",
            },
            {
                "kind": "execute_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
                "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
                "write_path": "/Game/AI_Drafts/",
            },
            {
                "kind": "capture_editor_screenshot",
                "tool": "EditorActorSubsystem.capture_editor_image",
                "arguments": {},
            },
        ],
        rollback=rollback,
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-scene-iteration-pcg-rollback-drift",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == expected_blockers


def test_run_operation_plan_execute_blocks_scene_iteration_pcg_legacy_volume_alias_before_loading(
    tmp_path,
):
    client = FakeMCPClient()
    pcg_actor_ref = {
        "refPath": (
            "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
            "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
        ),
    }
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
            },
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "transform": {
                "location": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "scale": [1.0, 1.0, 1.0],
            },
            "pcg_volume": pcg_actor_ref,
        },
    }
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=[
            {
                "kind": "spawn_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
                "arguments": {
                    "graph": scene_iteration["pcg"]["graph"],
                    "name": scene_iteration["pcg"]["name"],
                    "transform": scene_iteration["pcg"]["transform"],
                },
                "write_path": "/Game/AI_Drafts/",
            },
            {
                "kind": "execute_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
                "arguments": {"pCGVolume": pcg_actor_ref},
                "write_path": "/Game/AI_Drafts/",
            },
        ],
        rollback={
            "new_actors": [pcg_actor_ref],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-scene-iteration-pcg-legacy-volume-alias",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == ["scene_iteration.pcg.volume_ref is required"]


@pytest.mark.parametrize(
    ("mutate_pcg", "expected_blocker"),
    [
        (
            lambda pcg: pcg["graph"].update({"refPath": "/PCG/SimpleForest"}),
            "scene_iteration pcg graph ref must use Package.AssetName",
        ),
        (
            lambda pcg: pcg.update({"name": "SHOT_AI_INK_IMPACT_001_Forest"}),
            "scene_iteration.pcg.name must start with AI_Draft_",
        ),
        (
            lambda pcg: pcg["transform"].update({"scale": [1.0, 1.0]}),
            "scene_iteration.pcg.transform.scale must contain exactly 3 numbers",
        ),
        (
            lambda pcg: pcg.update({"json_params": {"density": 0.35}}),
            "scene_iteration.pcg.json_params must be a string",
        ),
        (
            lambda pcg: pcg.update({"json_params": "not-json"}),
            "scene_iteration.pcg.json_params must be a JSON object string",
        ),
        (
            lambda pcg: pcg.update(
                {"json_params": "{\"mesh\":\"/Game/Production/Meshes/SM_Tree\"}"}
            ),
            "scene_iteration.pcg.json_params path must stay under /Game/AI_Drafts/",
        ),
        (
            lambda pcg: pcg.update(
                {
                    "volume_ref": {
                        "refPath": (
                            "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                            "PersistentLevel.Shot_Forest"
                        )
                    }
                }
            ),
            "scene_iteration.pcg.volume_ref actor must start with AI_Draft_",
        ),
        (
            lambda pcg: pcg.update(
                {
                    "volume_ref": {
                        "refPath": (
                            "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                            "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Other"
                        )
                    }
                }
            ),
            "scene_iteration.pcg.volume_ref actor must match pcg.name",
        ),
    ],
)
def test_run_operation_plan_execute_blocks_scene_iteration_pcg_metadata_drift_before_loading(
    tmp_path,
    mutate_pcg,
    expected_blocker,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                )
            },
        },
    }
    mutate_pcg(scene_iteration["pcg"])
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=[
            {
                "kind": "spawn_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
                "arguments": {
                    "graph": scene_iteration["pcg"]["graph"],
                    "name": scene_iteration["pcg"]["name"],
                    "transform": scene_iteration["pcg"]["transform"],
                },
                "write_path": "/Game/AI_Drafts/",
            },
            {
                "kind": "execute_pcg_graph_instance",
                "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
                "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
                "write_path": "/Game/AI_Drafts/",
            },
        ],
        rollback={
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-scene-iteration-pcg-metadata-drift",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert expected_blocker in report["blockers"]


@pytest.mark.parametrize(
    "operation_kind",
    ["spawn_pcg_graph_instance", "execute_pcg_graph_instance"],
)
def test_run_operation_plan_execute_blocks_scene_iteration_pcg_write_path_drift_before_loading(
    tmp_path,
    operation_kind,
):
    client = FakeMCPClient()
    scene_iteration = {
        "mode": "fast_beautification",
        "include_standard_chain": False,
        "pcg": {
            "graph": {
                "refPath": (
                    "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                    "SimpleForest.SimpleForest"
                ),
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
                    "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                )
            },
        },
    }
    operations = [
        {
            "kind": "spawn_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": scene_iteration["pcg"]["name"],
                "transform": scene_iteration["pcg"]["transform"],
            },
            "write_path": "/Game/AI_Drafts/",
        },
        {
            "kind": "execute_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
            "write_path": "/Game/AI_Drafts/",
        },
    ]
    for operation in operations:
        if operation["kind"] == operation_kind:
            operation["write_path"] = "/Game/Production/"
    plan = make_plan(
        mode="execute",
        writes=[{"path": "/Game/AI_Drafts/", "asserted_scope": True}],
        operations=operations,
        rollback={
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
        scene_iteration=scene_iteration,
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id=f"trace-scene-iteration-pcg-{operation_kind}-write-path-drift",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["blockers"] == [
        f"scene_iteration.pcg {operation_kind} write_path must be /Game/AI_Drafts/"
    ]


def test_run_operation_plan_execute_blocks_arbitrary_destructive_tools(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        operations=[
            {
                "kind": "delete_any_asset",
                "tool": "toolset_registry.toolsets.core.asset.AssetTools.delete",
                "arguments": {
                    "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"
                },
                "write_path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
            }
        ]
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-destructive",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["blockers"] == [
        "Operation 'delete_any_asset' uses destructive tool "
        "'toolset_registry.toolsets.core.asset.AssetTools.delete' "
        "and cannot execute automatically"
    ]
    approval = read_json(tmp_path / "trace-destructive" / "approval_request.json")
    assert approval["blocked_operations"][0]["safety_class"] == "destructive"
    assert approval["blocked_operations"][0]["tool"] == (
        "toolset_registry.toolsets.core.asset.AssetTools.delete"
    )


def test_run_operation_plan_execute_blocks_unknown_backend_tools(tmp_path):
    client = FakeMCPClient()
    plan = make_plan(
        operations=[
            {
                "kind": "custom_action",
                "tool": "Plugin.CustomToolset.DoSomething",
                "arguments": {},
            }
        ]
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-unknown-tool",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["blockers"] == [
        "Operation 'custom_action' uses unknown safety class for tool "
        "'Plugin.CustomToolset.DoSomething'"
    ]


def test_run_operation_plan_execute_blocks_unlicensed_external_asset_primitive(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        asset_primitives=[
            {
                "primitive_id": "manga_slash_arc",
                "capabilities": ["niagara_fx_attach", "mrq_preview_render"],
                "inputs": {"effect_role": "slash_arc", "duration_frames": 48},
                "ue_asset_path": "/Game/AI_Drafts/FX/NS_MangaSlashArc",
                "preview_level": "/Game/AI_Drafts/Maps/LV_MangaSlashArcPreview",
                "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                "acceptance_image": "outputs/toon/mrq/s63/frame_0001.png",
                "source": {"origin": "external_repo"},
                "license": {"commercial_use": "unknown"},
            }
        ]
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-asset-primitive-license",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["blockers"] == [
        "AssetPrimitive manga_slash_arc external live asset requires "
        "source.path, source.url, or source.id",
        "AssetPrimitive manga_slash_arc external live asset requires license.name",
    ]


def test_run_operation_plan_execute_blocks_asset_primitive_without_inputs(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        asset_primitives=[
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
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-asset-primitive-inputs",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["blockers"] == [
        "AssetPrimitive focus_burst_proxy live asset requires "
        "non-empty inputs object"
    ]


def test_run_operation_plan_execute_blocks_asset_primitive_outside_ai_drafts(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        asset_primitives=[
            {
                "primitive_id": "focus_burst_proxy",
                "capabilities": ["toon_npr_material", "mrq_preview_render"],
                "inputs": {"palette_ref": "toon.cool_ink", "shot_role": "impact_accent"},
                "ue_asset_path": "/Game/Production/FX/M_FocusBurstProxy",
                "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
                "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
                "source": {"origin": "project_owned"},
            }
        ]
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-asset-primitive-scope",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["blockers"] == [
        "AssetPrimitive focus_burst_proxy ue_asset_path must be under "
        "/Game/AI_Drafts/: /Game/Production/FX/M_FocusBurstProxy"
    ]


def test_run_operation_plan_execute_blocks_missing_mcp_tools_before_writes(tmp_path):
    client = ToolInventoryMCPClient(
        tools=["toolset_registry.toolsets.core.asset.AssetTools.find_assets"]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-missing-tool",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["tool_calls"] == [
        {
            "tool": "load_toolset",
            "args": {
                "toolset_name": "toolset_registry.toolsets.core.asset.AssetTools"
            },
            "result": {"returnValue": True},
            "error": None,
        }
    ]
    assert report["blockers"] == [
        "MCP execute preflight missing required tools: "
        "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    ]
    assert report["mcp_tool_preflight"] == {
        "status": "blocked",
        "checked": True,
        "reason": "required operation tools are missing",
        "required_tools": [
            "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        ],
        "available_tool_count": 1,
        "available_tools": [
            "toolset_registry.toolsets.core.asset.AssetTools.find_assets"
        ],
        "missing_tools": [
            "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        ],
        "schema_checked_tool_count": 0,
        "schema_unchecked_tools": [],
        "schema_errors": [],
        "schema_fingerprints": [],
        "error": None,
    }
    assert "MCP execute preflight missing required tools" in (
        tmp_path / "blockers" / "trace-missing-tool.md"
    ).read_text(encoding="utf-8")


def test_run_operation_plan_execute_uses_ue58_tool_search_descriptions(tmp_path):
    client = ToolSearchInventoryMCPClient(
        {
            "EditorToolset.EditorAppToolset": {
                "tools": [
                    {
                        "name": "EditorToolset.EditorAppToolset.CaptureEditorImage",
                        "inputSchema": {"type": "object"},
                    }
                ]
            },
            "NiagaraToolsets.NiagaraToolset_System": {
                "tools": [
                    {
                        "name": (
                            "NiagaraToolsets.NiagaraToolset_System."
                            "CreateNiagaraSystem"
                        ),
                        "inputSchema": niagara_create_input_schema(),
                    }
                ]
            },
            "editor_toolset.toolsets.asset.AssetTools": {
                "tools": [
                    {
                        "name": (
                            "editor_toolset.toolsets.asset.AssetTools."
                            "create_folder"
                        ),
                        "inputSchema": {
                            "type": "object",
                            "required": ["path"],
                            "additionalProperties": False,
                            "properties": {"path": {"type": "string"}},
                        },
                    }
                ]
            },
        }
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "ensure_folder",
                    "tool": (
                        "toolset_registry.toolsets.core.asset.AssetTools."
                        "create_folder"
                    ),
                    "arguments": {"path": "/Game/AI_Drafts/Niagara/"},
                    "write_path": "/Game/AI_Drafts/Niagara/",
                },
                {
                    "kind": "create_niagara_system",
                    "tool": (
                        "NiagaraToolsets.NiagaraToolset_System."
                        "CreateNiagaraSystem"
                    ),
                    "arguments": {
                        "assetName": "NS_SHOT_AI_INK_IMPACT_001",
                        "assetPath": "/Game/AI_Drafts/Niagara",
                        "templateSystem": {
                            "refPath": (
                                "/Niagara/DefaultAssets/Templates/Systems/"
                                "FountainLightweight"
                            )
                        },
                    },
                    "write_path": (
                        "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001"
                    ),
                },
                {
                    "kind": "capture_editor_screenshot",
                    "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
                    "arguments": {},
                },
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-tool-search-preflight",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert report["mcp_tool_preflight"]["status"] == "passed"
    assert report["mcp_tool_preflight"]["missing_tools"] == []
    assert report["mcp_tool_preflight"]["schema_errors"] == []
    assert {
        item["tool"]
        for item in report["mcp_tool_preflight"]["schema_fingerprints"]
    } == {
        "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
        "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
        "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
    }
    assert {
        call["arguments"]["toolset_name"]
        for call in client.calls
        if call["name"] == "describe_toolset"
    } == {
        "EditorToolset.EditorAppToolset",
        "NiagaraToolsets.NiagaraToolset_System",
        "editor_toolset.toolsets.asset.AssetTools",
    }


def test_run_operation_plan_execute_accepts_half_qualified_tool_search_names(
    tmp_path,
):
    client = ToolSearchInventoryMCPClient(
        {
            "editor_toolset.toolsets.asset.AssetTools": {
                "tools": [
                    {
                        "name": "AssetTools.create_folder",
                        "inputSchema": {
                            "type": "object",
                            "required": ["path"],
                            "additionalProperties": False,
                            "properties": {"path": {"type": "string"}},
                        },
                    }
                ]
            },
        }
    )

    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "ensure_folder",
                    "tool": tool_name,
                    "arguments": {"path": "/Game/AI_Drafts/Niagara/"},
                    "write_path": "/Game/AI_Drafts/Niagara/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-tool-search-half-qualified-name",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert report["mcp_tool_preflight"]["status"] == "passed"
    assert report["mcp_tool_preflight"]["missing_tools"] == []
    assert report["mcp_tool_preflight"]["schema_errors"] == []
    assert report["mcp_tool_preflight"]["schema_fingerprints"] == [
        {
            "tool": tool_name,
            "input_schema_hash": report["mcp_tool_preflight"]["schema_fingerprints"][0][
                "input_schema_hash"
            ],
            "top_level_type": "object",
            "required_keys": ["path"],
            "property_keys": ["path"],
            "additional_properties": False,
        }
    ]


def test_run_operation_plan_execute_blocks_schema_mismatch_before_writes(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "additionalProperties": False,
        "properties": {
            "path": {"type": "string"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "ensure_folder",
                    "tool": tool_name,
                    "arguments": {"folder": "/Game/AI_Drafts/Sequences/"},
                    "write_path": "/Game/AI_Drafts/Sequences/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-schema-mismatch",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["tool_calls"] == [
        {
            "tool": "load_toolset",
            "args": {
                "toolset_name": "toolset_registry.toolsets.core.asset.AssetTools"
            },
            "result": {"returnValue": True},
            "error": None,
        }
    ]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["reason"] == (
        "required operation tool argument schemas do not match"
    )
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_unchecked_tools"] == []
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments missing required key 'path'",
        f"{tool_name} arguments has unsupported key 'folder'",
    ]
    expected_schema_hash = "sha256:" + hashlib.sha256(
        json.dumps(
            input_schema,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    assert report["mcp_tool_preflight"]["schema_fingerprints"] == [
        {
            "tool": tool_name,
            "input_schema_hash": expected_schema_hash,
            "top_level_type": "object",
            "required_keys": ["path"],
            "property_keys": ["path"],
            "additional_properties": False,
        }
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} arguments missing required key 'path'; "
        f"{tool_name} arguments has unsupported key 'folder'"
    ]


def test_run_operation_plan_execute_blocks_placeholder_pcg_spawn_schema_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": {"type": "object"}}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-placeholder-schema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema must require key 'graph'",
        f"{tool_name} inputSchema must define property 'graph'",
        f"{tool_name} inputSchema must require key 'name'",
        f"{tool_name} inputSchema must define property 'name'",
        f"{tool_name} inputSchema must require key 'transform'",
        f"{tool_name} inputSchema must define property 'transform'",
    ]


def test_run_operation_plan_execute_blocks_placeholder_pcg_execute_schema_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.ExecuteGraphInstance"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": {"type": "object"}}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "execute_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
                        "pCGVolume": {
                            "refPath": (
                                "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                                "PersistentLevel."
                                "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                            )
                        }
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-execute-placeholder-schema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema must require key 'pCGVolume'",
        f"{tool_name} inputSchema must define property 'pCGVolume'",
    ]


def test_run_operation_plan_execute_blocks_shallow_pcg_spawn_transform_schema_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    input_schema = {
        "type": "object",
        "required": ["graph", "name", "transform"],
        "additionalProperties": False,
        "properties": {
            "graph": {
                "type": "object",
                "required": ["refPath"],
                "additionalProperties": False,
                "properties": {"refPath": {"type": "string"}},
            },
            "name": {"type": "string"},
            "transform": {"type": "object"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": input_schema}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-shallow-transform-schema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema property 'transform' must require key 'location'",
        f"{tool_name} inputSchema property 'transform' must define property 'location'",
        f"{tool_name} inputSchema property 'transform' must require key 'rotation'",
        f"{tool_name} inputSchema property 'transform' must define property 'rotation'",
        f"{tool_name} inputSchema property 'transform' must require key 'scale'",
        f"{tool_name} inputSchema property 'transform' must define property 'scale'",
    ]


def test_run_operation_plan_execute_blocks_shallow_pcg_spawn_graph_schema_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    input_schema = {
        "type": "object",
        "required": ["graph", "name", "transform"],
        "additionalProperties": False,
        "properties": {
            "graph": {"type": "object"},
            "name": {"type": "string"},
            "transform": {
                "type": "object",
                "required": ["location", "rotation", "scale"],
                "additionalProperties": False,
                "properties": {
                    "location": {"type": "array", "items": {"type": "number"}},
                    "rotation": {"type": "array", "items": {"type": "number"}},
                    "scale": {"type": "array", "items": {"type": "number"}},
                },
            },
        },
    }
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": input_schema}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-shallow-graph-schema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema property 'graph' must require key 'refPath'",
        f"{tool_name} inputSchema property 'graph' must define property 'refPath'",
    ]


def test_run_operation_plan_execute_blocks_pcg_spawn_leaf_schema_without_types_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    input_schema = {
        "type": "object",
        "required": ["graph", "name", "transform"],
        "additionalProperties": False,
        "properties": {
            "graph": {
                "type": "object",
                "required": ["refPath"],
                "additionalProperties": False,
                "properties": {"refPath": {}},
            },
            "name": {"type": "string"},
            "transform": {
                "type": "object",
                "required": ["location", "rotation", "scale"],
                "additionalProperties": False,
                "properties": {
                    "location": {"type": "array"},
                    "rotation": {"type": "array"},
                    "scale": {"type": "array"},
                },
            },
        },
    }
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": input_schema}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-leaf-schema-without-types",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema property 'graph.refPath' type must include string",
        f"{tool_name} inputSchema property 'transform.location' items type must include number",
        f"{tool_name} inputSchema property 'transform.rotation' items type must include number",
        f"{tool_name} inputSchema property 'transform.scale' items type must include number",
    ]


def test_run_operation_plan_execute_blocks_pcg_spawn_graph_without_package_asset_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": pcg_spawn_input_schema()}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
                        "graph": {
                            "refPath": (
                                "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                                "SimpleForest"
                            )
                        },
                        "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
                        "transform": {
                            "location": [0.0, 0.0, 0.0],
                            "rotation": [0.0, 0.0, 0.0],
                            "scale": [1.0, 1.0, 1.0],
                        },
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-graph-no-package-asset",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments.graph.refPath must use Package.AssetName",
    ]


def test_run_operation_plan_execute_blocks_pcg_spawn_bad_transform_vector_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": pcg_spawn_input_schema()}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-bad-transform-vector",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments.transform.location must contain exactly 3 numbers",
    ]


def test_run_operation_plan_execute_blocks_pcg_spawn_name_without_draft_prefix_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": pcg_spawn_input_schema()}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-name-no-draft-prefix",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments.name must start with AI_Draft_",
    ]


def test_run_operation_plan_execute_blocks_placeholder_niagara_create_schema_before_writes(
    tmp_path,
):
    tool_name = "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": {"type": "object"}}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "create_niagara_system",
                    "tool": tool_name,
                    "arguments": {
                        "assetName": "NS_SHOT_AI_INK_IMPACT_001",
                        "assetPath": "/Game/AI_Drafts/Niagara",
                        "templateSystem": {
                            "refPath": (
                                "/Niagara/DefaultAssets/Templates/Systems/"
                                "FountainLightweight"
                            )
                        },
                    },
                    "write_path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-niagara-create-placeholder-schema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema must require key 'assetName'",
        f"{tool_name} inputSchema must define property 'assetName'",
        f"{tool_name} inputSchema must require key 'assetPath'",
        f"{tool_name} inputSchema must define property 'assetPath'",
        f"{tool_name} inputSchema must require key 'templateSystem'",
        f"{tool_name} inputSchema must define property 'templateSystem'",
    ]


def test_run_operation_plan_execute_blocks_niagara_create_target_outside_scope_before_writes(
    tmp_path,
):
    tool_name = "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": niagara_create_input_schema()}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "create_niagara_system",
                    "tool": tool_name,
                    "arguments": {
                        "assetName": "NS_SHOT_AI_INK_IMPACT_001",
                        "assetPath": "/Game/Production/Niagara",
                        "templateSystem": {
                            "refPath": (
                                "/Niagara/DefaultAssets/Templates/Systems/"
                                "FountainLightweight"
                            )
                        },
                    },
                    "write_path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-niagara-create-target-scope",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments asset target must stay under /Game/AI_Drafts/",
    ]


def test_run_operation_plan_execute_blocks_niagara_set_data_contract_drift_before_writes(
    tmp_path,
):
    tool_name = "NiagaraToolsets.NiagaraToolset_System.SetSystemData"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": niagara_set_data_input_schema()}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "set_ink_impact_params",
                    "tool": tool_name,
                    "arguments": {
                        "system": {
                            "refPath": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001"
                        },
                        "systemData": {"propertyValues": "not-json"},
                    },
                    "write_path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-niagara-set-data-json-drift",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments.systemData.propertyValues must be a JSON object string",
    ]


def test_run_operation_plan_execute_blocks_placeholder_sequencer_create_schema_before_writes(
    tmp_path,
):
    tool_name = (
        "animation_toolset.toolsets.sequencer.SequencerTools.create_level_sequence"
    )
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": {"type": "object"}}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "create_push_in_sequence",
                    "tool": tool_name,
                    "arguments": {
                        "package_path": "/Game/AI_Drafts/Sequences",
                        "asset_name": "LS_SHOT_AI_INK_IMPACT_001",
                    },
                    "write_path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-sequencer-create-placeholder-schema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema must require key 'package_path'",
        f"{tool_name} inputSchema must define property 'package_path'",
        f"{tool_name} inputSchema must require key 'asset_name'",
        f"{tool_name} inputSchema must define property 'asset_name'",
    ]


def test_run_operation_plan_execute_blocks_sequencer_range_drift_before_writes(
    tmp_path,
):
    tool_name = (
        "animation_toolset.toolsets.sequencer.SequencerTools.set_playback_range"
    )
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": sequencer_sequence_input_schema(
                    ["sequence", "start_frame", "end_frame"],
                    {
                        "start_frame": {"type": "integer"},
                        "end_frame": {"type": "integer"},
                    },
                ),
            }
        ]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "set_push_in_playback_range",
                    "tool": tool_name,
                    "arguments": {
                        "sequence": {
                            "refPath": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"
                        },
                        "start_frame": 120,
                        "end_frame": 0,
                    },
                    "write_path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-sequencer-range-drift",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments.end_frame must be greater than start_frame",
    ]


def test_run_operation_plan_execute_accepts_optional_display_rate_denominator_schema(
    tmp_path,
):
    tool_name = (
        "animation_toolset.toolsets.sequencer.SequencerTools.set_display_rate"
    )
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": sequencer_sequence_input_schema(
                    ["sequence", "numerator"],
                    {
                        "numerator": {"type": "integer"},
                        "denominator": {"type": "integer", "default": 1},
                    },
                ),
            }
        ]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "set_push_in_display_rate",
                    "tool": tool_name,
                    "arguments": {
                        "sequence": {
                            "refPath": (
                                "/Game/AI_Drafts/Sequences/"
                                "LS_SHOT_AI_INK_IMPACT_001"
                            )
                        },
                        "numerator": 24,
                        "denominator": 1,
                    },
                    "write_path": (
                        "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"
                    ),
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-display-rate-optional-denominator",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert report["mcp_tool_preflight"]["status"] == "passed"
    assert report["mcp_tool_preflight"]["schema_errors"] == []


def test_run_operation_plan_execute_blocks_pcg_spawn_json_params_schema_without_property_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    schema = pcg_spawn_input_schema()
    schema["additionalProperties"] = True
    client = ToolInventoryMCPClient(tools=[{"name": tool_name, "inputSchema": schema}])

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                        "jsonParams": "{\"density\":0.35,\"seed\":11}",
                    },
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-json-params-schema-missing",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema must define property 'jsonParams'"
    ]


def test_run_operation_plan_execute_blocks_pcg_spawn_json_params_schema_without_string_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    schema = pcg_spawn_input_schema()
    schema["properties"]["jsonParams"] = {"type": "number"}
    client = ToolInventoryMCPClient(tools=[{"name": tool_name, "inputSchema": schema}])

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                        "jsonParams": "{\"density\":0.35,\"seed\":11}",
                    },
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-json-params-schema-type",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema property 'jsonParams' type must include string"
    ]


def test_run_operation_plan_execute_blocks_pcg_spawn_json_params_malformed_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.SpawnGraphInstance"
    schema = pcg_spawn_input_schema()
    schema["properties"]["jsonParams"] = {"type": "string"}
    client = ToolInventoryMCPClient(tools=[{"name": tool_name, "inputSchema": schema}])

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "spawn_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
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
                        "jsonParams": "not-json",
                    },
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-spawn-json-params-malformed",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} arguments.jsonParams must be a JSON object string"
    ]


def test_run_operation_plan_execute_blocks_shallow_pcg_execute_volume_schema_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.ExecuteGraphInstance"
    input_schema = {
        "type": "object",
        "required": ["pCGVolume"],
        "additionalProperties": False,
        "properties": {
            "pCGVolume": {"type": "object"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": input_schema}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "execute_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
                        "pCGVolume": {
                            "refPath": (
                                "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                                "PersistentLevel."
                                "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                            )
                        }
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-execute-shallow-volume-schema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema property 'pCGVolume' must require key 'refPath'",
        f"{tool_name} inputSchema property 'pCGVolume' must define property 'refPath'",
    ]


def test_run_operation_plan_execute_blocks_pcg_execute_volume_refpath_schema_without_type_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.ExecuteGraphInstance"
    input_schema = {
        "type": "object",
        "required": ["pCGVolume"],
        "additionalProperties": False,
        "properties": {
            "pCGVolume": {
                "type": "object",
                "required": ["refPath"],
                "additionalProperties": False,
                "properties": {"refPath": {}},
            },
        },
    }
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": input_schema}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "execute_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
                        "pCGVolume": {
                            "refPath": (
                                "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                                "PersistentLevel."
                                "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
                            )
                        }
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-execute-volume-refpath-schema-without-type",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema property 'pCGVolume.refPath' type must include string",
    ]


def test_run_operation_plan_execute_blocks_pcg_execute_non_draft_volume_before_writes(
    tmp_path,
):
    tool_name = "PCGToolset.PCGToolset.ExecuteGraphInstance"
    client = ToolInventoryMCPClient(
        tools=[{"name": tool_name, "inputSchema": pcg_execute_input_schema()}]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "execute_pcg_graph_instance",
                    "tool": tool_name,
                    "arguments": {
                        "pCGVolume": {
                            "refPath": (
                                "/Game/Production/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                                "PersistentLevel.Forest"
                            )
                        }
                    },
                    "write_path": "/Game/AI_Drafts/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-pcg-execute-non-draft-volume",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        (
            f"{tool_name} arguments.pCGVolume.refPath must stay under "
            "/Game/AI_Drafts/"
        ),
        (
            f"{tool_name} arguments.pCGVolume actor must start with "
            "AI_Draft_"
        ),
    ]


def test_run_operation_plan_execute_blocks_schema_without_object_type_before_writes(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "required": ["path"],
        "additionalProperties": False,
        "properties": {
            "path": {"type": "string"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-no-object-type",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema top-level type must include object"
    ]
    assert report["mcp_tool_preflight"]["schema_fingerprints"][0]["top_level_type"] == ""
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema top-level type must include object"
    ]


def test_run_operation_plan_execute_fingerprints_list_shaped_top_level_schema_type(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": ["object", "null"],
        "required": ["path"],
        "additionalProperties": False,
        "properties": {
            "path": {"type": "string"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-list-top-type",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert report["mcp_tool_preflight"]["status"] == "passed"
    assert report["mcp_tool_preflight"]["schema_errors"] == []
    assert report["mcp_tool_preflight"]["schema_fingerprints"][0]["top_level_type"] == [
        "object",
        "null",
    ]


def test_run_operation_plan_execute_blocks_schema_with_malformed_required_before_writes(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": "path",
        "additionalProperties": False,
        "properties": {
            "path": {"type": "string"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-malformed-required",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema required must be a list of strings"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema required must be a list of strings"
    ]


def test_run_operation_plan_execute_blocks_schema_with_malformed_properties_before_writes(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": ["path"],
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-malformed-properties",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema properties must be a JSON object"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema properties must be a JSON object"
    ]


def test_run_operation_plan_execute_blocks_schema_with_malformed_property_subschema_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {
            "path": "string",
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-malformed-property-subschema",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema properties.path must be a JSON object"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema properties.path must be a JSON object"
    ]


def test_run_operation_plan_execute_blocks_schema_with_unknown_property_type_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {
            "path": {"type": "strng"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-unknown-property-type",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema properties.path type contains unsupported JSON type 'strng'"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema properties.path type contains unsupported JSON type 'strng'"
    ]


def test_run_operation_plan_execute_blocks_schema_with_malformed_property_type_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {
            "path": {"type": ["string", 7]},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-malformed-property-type",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema properties.path type must be a non-empty string "
        "or list of non-empty strings"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema properties.path type must be a non-empty string "
        "or list of non-empty strings"
    ]


def test_run_operation_plan_execute_blocks_schema_with_empty_property_type_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {
            "path": {"type": ""},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-empty-property-type",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema properties.path type must be a non-empty string "
        "or list of non-empty strings"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema properties.path type must be a non-empty string "
        "or list of non-empty strings"
    ]


def test_run_operation_plan_execute_blocks_schema_with_malformed_array_items_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["paths"],
        "properties": {
            "paths": {
                "type": "array",
                "items": "string",
            },
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "ensure_folder",
                    "tool": tool_name,
                    "arguments": {"paths": ["/Game/AI_Drafts/Sequences/"]},
                    "write_path": "/Game/AI_Drafts/Sequences/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-schema-malformed-array-items",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema properties.paths.items must be a JSON object"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema properties.paths.items must be a JSON object"
    ]


def test_run_operation_plan_execute_blocks_schema_with_malformed_additional_properties_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "additionalProperties": "false",
        "properties": {
            "path": {"type": "string"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "ensure_folder",
                    "tool": tool_name,
                    "arguments": {"folder": "/Game/AI_Drafts/Sequences/"},
                    "write_path": "/Game/AI_Drafts/Sequences/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-schema-malformed-additional-properties",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema additionalProperties must be a boolean or JSON object"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema additionalProperties must be a boolean or JSON object"
    ]


def test_run_operation_plan_execute_checks_additional_properties_schema_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    input_schema = {
        "type": "object",
        "required": ["path"],
        "additionalProperties": {"type": "string"},
        "properties": {
            "path": {"type": "string"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": input_schema,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(
            mode="execute",
            operations=[
                {
                    "kind": "ensure_folder",
                    "tool": tool_name,
                    "arguments": {
                        "path": "/Game/AI_Drafts/Sequences/",
                        "metadata": 7,
                    },
                    "write_path": "/Game/AI_Drafts/Sequences/",
                }
            ],
        ),
        output_root=tmp_path,
        trace_id="trace-schema-additional-properties-value",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} arguments.metadata expected string, got integer"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} arguments.metadata expected string, got integer"
    ]


def test_run_operation_plan_execute_blocks_missing_input_schema_before_writes(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
            }
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-schema-missing",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 0
    assert report["mcp_tool_preflight"]["schema_unchecked_tools"] == [tool_name]
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} inputSchema must be a JSON object"
    ]
    assert report["mcp_tool_preflight"]["schema_fingerprints"] == []
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} inputSchema must be a JSON object"
    ]


def test_run_operation_plan_execute_blocks_duplicate_required_tool_records_before_writes(
    tmp_path,
):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    valid_schema = {
        "type": "object",
        "required": ["path"],
        "additionalProperties": False,
        "properties": {
            "path": {"type": "string"},
        },
    }
    client = ToolInventoryMCPClient(
        tools=[
            {
                "name": tool_name,
                "inputSchema": "not-a-schema",
            },
            {
                "name": tool_name,
                "inputSchema": valid_schema,
            },
        ]
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-duplicate-tool-record",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["mcp_tool_preflight"]["status"] == "blocked"
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == 1
    assert report["mcp_tool_preflight"]["schema_errors"] == [
        f"{tool_name} appears 2 times in tools/list"
    ]
    assert report["blockers"] == [
        "MCP execute preflight found argument/schema mismatches: "
        f"{tool_name} appears 2 times in tools/list"
    ]


def test_run_operation_plan_execute_records_mcp_failure_as_blocker(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    client = ToolInventoryMCPClient(
        tools=[tool_name],
        failure=RuntimeError("connection reset"),
    )

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-failure",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["tool_calls"] == [
        {
            "tool": "load_toolset",
            "args": {
                "toolset_name": "toolset_registry.toolsets.core.asset.AssetTools"
            },
            "result": {"returnValue": True},
            "error": None,
        },
        {
            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "args": {"path": "/Game/AI_Drafts/Sequences/"},
            "result": None,
            "error": "connection reset",
        }
    ]
    assert report["blockers"] == [
        "toolset_registry.toolsets.core.asset.AssetTools.create_folder failed: connection reset"
    ]
    assert "connection reset" in (tmp_path / "blockers" / "trace-failure.md").read_text(
        encoding="utf-8"
    )


def test_run_operation_plan_execute_records_mcp_is_error_result_as_blocker(tmp_path):
    tool_name = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"

    class ErrorResultMCPClient(ToolInventoryMCPClient):
        def call_tool(self, name, arguments):
            self.calls.append({"name": name, "arguments": arguments})
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "Parameter error: invalid object path",
                    }
                ],
                "isError": True,
            }

    client = ErrorResultMCPClient(tools=[tool_name])

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-is-error-result",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert report["tool_calls"][-1]["tool"] == tool_name
    assert report["tool_calls"][-1]["error"] == (
        "Parameter error: invalid object path"
    )
    assert report["blockers"] == [
        f"{tool_name} returned MCP error: Parameter error: invalid object path"
    ]


def test_run_operation_plan_execute_persists_capture_viewport_image(tmp_path):
    image_bytes = b"\x89PNG\r\n\x1a\namara"
    tool_name = "ToolsetRegistry.EditorAppToolset.CaptureViewport"
    plan = make_plan(
        operations=[
            {
                "kind": "capture_editor_screenshot",
                "tool": tool_name,
                "arguments": {
                    "captureTransform": {
                        "location": {"x": -400.0, "y": -400.0, "z": 300.0},
                        "rotation": {"pitch": -30.0, "yaw": 45.0, "roll": 0.0},
                        "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
                    }
                },
                "screenshot": True,
            }
        ]
    )

    class ImageMCPClient:
        def load_recommended_toolsets(self):
            return []

        def list_tools(self):
            return [{"name": tool_name, "inputSchema": {"type": "object"}}]

        def call_tool(self, name, arguments):
            return {
                "returnValue": {
                    "image": {
                        "mimeType": "image/png",
                        "data": base64.b64encode(image_bytes).decode("ascii"),
                    }
                }
            }

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-image",
        execute=True,
        mcp_client=ImageMCPClient(),
    )

    screenshot_path = tmp_path / "trace-image" / "screenshots" / "shot-001.png"
    assert screenshot_path.read_bytes() == image_bytes
    assert report["manifest"]["screenshots"] == [str(screenshot_path)]
    manifest = RunManifest.from_json(tmp_path / "trace-image" / "manifest.json")
    assert manifest.screenshots == [str(screenshot_path)]


def test_run_operation_plan_execute_uses_named_screenshot_stem(tmp_path):
    image_bytes = b"\x89PNG\r\n\x1a\namara"
    tool_name = "ToolsetRegistry.EditorAppToolset.CaptureViewport"
    plan = make_plan(
        operations=[
            {
                "kind": "capture_composition_clean_screenshot",
                "tool": tool_name,
                "arguments": {
                    "captureTransform": {
                        "location": {"x": -400.0, "y": -400.0, "z": 300.0},
                        "rotation": {"pitch": -30.0, "yaw": 45.0, "roll": 0.0},
                        "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
                    }
                },
                "screenshot": True,
                "screenshot_name": "composition clean",
            }
        ]
    )

    class ImageMCPClient:
        def load_recommended_toolsets(self):
            return []

        def list_tools(self):
            return [{"name": tool_name, "inputSchema": {"type": "object"}}]

        def call_tool(self, name, arguments):
            return {
                "returnValue": {
                    "image": {
                        "mimeType": "image/png",
                        "data": base64.b64encode(image_bytes).decode("ascii"),
                    }
                }
            }

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-named-image",
        execute=True,
        mcp_client=ImageMCPClient(),
    )

    screenshot_path = (
        tmp_path / "trace-named-image" / "screenshots" / "composition-clean.png"
    )
    assert screenshot_path.read_bytes() == image_bytes
    assert report["screenshots"] == [str(screenshot_path)]


def test_run_operation_plan_execute_blocks_invalid_screenshot_payload(tmp_path):
    tool_name = "ToolsetRegistry.EditorAppToolset.CaptureEditorImage"
    plan = make_plan(
        operations=[
            {
                "kind": "capture_editor_screenshot",
                "tool": tool_name,
                "arguments": {},
                "screenshot": True,
            }
        ]
    )

    class InvalidImageMCPClient:
        def load_recommended_toolsets(self):
            return []

        def list_tools(self):
            return [{"name": tool_name, "inputSchema": {"type": "object"}}]

        def call_tool(self, name, arguments):
            return {"returnValue": {"mimeType": "image/png", "data": "not-base64"}}

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-bad-image",
        execute=True,
        mcp_client=InvalidImageMCPClient(),
    )

    assert report["status"] == "blocked"
    assert report["screenshots"] == []
    assert report["blockers"] == [
        "ToolsetRegistry.EditorAppToolset.CaptureEditorImage screenshot capture failed: "
        "tool result included invalid base64 image data"
    ]
    assert "invalid base64 image data" in (
        tmp_path / "blockers" / "trace-bad-image.md"
    ).read_text(encoding="utf-8")


def test_run_operation_plan_execute_blocks_when_toolset_loading_fails(tmp_path):
    class FailingLoadMCPClient:
        def load_recommended_toolsets(self):
            raise RuntimeError("load failed")

        def call_tool(self, name, arguments):
            raise AssertionError("plan operations must not run after load failure")

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-load-failure",
        execute=True,
        mcp_client=FailingLoadMCPClient(),
    )

    assert report["status"] == "blocked"
    assert report["tool_calls"] == [
        {
            "tool": "load_toolset",
            "args": {"toolset_name": "<recommended>"},
            "result": None,
            "error": "load failed",
        }
    ]
    assert report["blockers"] == ["load_toolset failed: load failed"]


def test_run_operation_plan_execute_configures_captured_point_light_component(
    tmp_path,
):
    add_tool = "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class"
    get_tool = "toolset_registry.toolsets.core.object.ObjectTools.get_properties"
    set_tool = "toolset_registry.toolsets.core.object.ObjectTools.set_properties"
    actor_label = "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight"
    actor_ref = (
        "/Temp/Untitled_1.Untitled_1:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight_UAID_FAKE"
    )
    component_ref = f"{actor_ref}.LightComponent0"

    class LightMCPClient(ToolInventoryMCPClient):
        def call_tool(self, name, arguments):
            self.calls.append({"name": name, "arguments": arguments})
            if name == add_tool:
                return {"returnValue": {"refPath": actor_ref}}
            if name == get_tool:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(
                                {
                                    "returnValue": json.dumps(
                                        {
                                            "pointLightComponent": {
                                                "refPath": component_ref
                                            }
                                        }
                                    )
                                }
                            ),
                        }
                    ]
                }
            if name == set_tool:
                return {"returnValue": True}
            raise AssertionError(f"unexpected tool call: {name}")

    client = LightMCPClient(
        tools=[
            {"name": add_tool, "inputSchema": scene_add_from_class_input_schema()},
            {"name": get_tool, "inputSchema": object_get_properties_input_schema()},
            {"name": set_tool, "inputSchema": object_set_properties_input_schema()},
        ]
    )
    plan = make_plan(
        mode="execute",
        operations=[
            {
                "kind": "add_key_light_to_scene",
                "tool": add_tool,
                "arguments": {
                    "actor_type": {"refPath": "/Script/Engine.PointLight"},
                    "name": actor_label,
                    "xform": {},
                    "snap_to_ground": False,
                },
                "write_path": "/Game/AI_Drafts/",
                "captures_actor_ref": True,
                "actor_label": actor_label,
            },
            {
                "kind": "resolve_key_light_component",
                "tool": get_tool,
                "arguments": {
                    "instance": {"actorLabel": actor_label},
                    "properties": ["pointLightComponent"],
                },
            },
            {
                "kind": "configure_key_light_component_core",
                "tool": set_tool,
                "arguments": {
                    "instance": {
                        "componentFromActorLabel": actor_label,
                        "componentProperty": "pointLightComponent",
                    },
                    "values": {
                        "intensity": 18000.0,
                        "attenuationRadius": 850.0,
                        "sourceRadius": 80.0,
                    },
                },
                "write_path": "/Game/AI_Drafts/",
            },
        ],
        rollback={"new_actors": [], "assets": [], "transform_snapshots": []},
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-light-config",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert report["blockers"] == []
    assert report["mcp_tool_preflight"]["required_tools"] == [
        add_tool,
        get_tool,
        set_tool,
    ]
    assert report["mcp_tool_preflight"]["schema_errors"] == []
    assert client.calls == [
        {"name": "list_tools", "arguments": {}},
        {
            "name": add_tool,
            "arguments": {
                "actor_type": {"refPath": "/Script/Engine.PointLight"},
                "name": actor_label,
                "xform": {},
                "snap_to_ground": False,
            },
        },
        {
            "name": get_tool,
            "arguments": {
                "instance": {"refPath": actor_ref},
                "properties": ["pointLightComponent"],
            },
        },
        {
            "name": set_tool,
            "arguments": {
                "instance": {"refPath": component_ref},
                "values": (
                    '{"attenuationRadius":850.0,"intensity":18000.0,'
                    '"sourceRadius":80.0}'
                ),
            },
        },
    ]
    assert [call["tool"] for call in report["tool_calls"][-3:]] == [
        add_tool,
        get_tool,
        set_tool,
    ]
    assert report["manifest"]["rollback"]["new_actors"] == [
        {
            "refPath": actor_ref,
            "label": actor_label,
            "source_operation": "add_key_light_to_scene",
        }
    ]


def test_run_operation_plan_execute_rejects_unknown_light_component_property(
    tmp_path,
):
    client = FakeMCPClient()
    plan = make_plan(
        mode="execute",
        operations=[
            {
                "kind": "configure_key_light_component_core",
                "tool": "toolset_registry.toolsets.core.object.ObjectTools.set_properties",
                "arguments": {
                    "instance": {
                        "componentFromActorLabel": (
                            "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight"
                        ),
                        "componentProperty": "pointLightComponent",
                    },
                    "values": {"mobility": "Static"},
                },
                "write_path": "/Game/AI_Drafts/",
            }
        ],
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-light-bad-property",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.loaded_toolsets == []
    assert client.calls == []
    assert report["blockers"] == [
        "configure_key_light_component_core has unsupported light component "
        "property: mobility"
    ]


def test_run_operation_plan_execute_blocks_missing_light_actor_capture(
    tmp_path,
):
    get_tool = "toolset_registry.toolsets.core.object.ObjectTools.get_properties"
    client = ToolInventoryMCPClient(
        tools=[
            {"name": get_tool, "inputSchema": object_get_properties_input_schema()},
        ]
    )
    actor_label = "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight"
    plan = make_plan(
        mode="execute",
        operations=[
            {
                "kind": "resolve_key_light_component",
                "tool": get_tool,
                "arguments": {
                    "instance": {"actorLabel": actor_label},
                    "properties": ["pointLightComponent"],
                },
            },
        ],
        rollback={"new_actors": [], "assets": [], "transform_snapshots": []},
    )

    report = run_operation_plan(
        plan,
        output_root=tmp_path,
        trace_id="trace-light-missing-actor",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "blocked"
    assert client.calls == [{"name": "list_tools", "arguments": {}}]
    assert report["blockers"] == [
        "resolve_key_light_component requires captured actor ref for label "
        "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight"
    ]
    assert all(call["tool"] != get_tool for call in report["tool_calls"])


def test_run_operation_plan_rejects_unsafe_plan(tmp_path):
    unsafe = make_plan(
        writes=[{"path": "/Game/Production/Bad", "asserted_scope": True}]
    )

    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        run_operation_plan(unsafe, output_root=tmp_path, trace_id="trace-bad")


def make_manifest_for_rollback(**overrides):
    manifest = RunManifest(
        trace_id="trace-source",
        mode="execute",
        shot_id="SHOT_AI_INK_IMPACT_001",
        plan_path="outputs/trace-source/plan.json",
        tool_calls=[],
        writes=[
            {
                "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
                "asserted_scope": True,
            }
        ],
        screenshots=[],
        rollback={
            "new_actors": [],
            "assets": [
                "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
                "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
                "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
            ],
            "transform_snapshots": [],
        },
        blockers=[],
        human_review=[],
    )
    return RunManifest(**{**manifest.__dict__, **overrides})


def test_build_rollback_plan_deletes_draft_assets_from_manifest():
    plan = build_rollback_plan(make_manifest_for_rollback())

    assert plan == {
        "plan_type": "amara_local.rollback_plan",
        "mode": "dry_run",
        "shot_id": "rollback:SHOT_AI_INK_IMPACT_001",
        "writes": [
            {
                "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
                "asserted_scope": True,
            },
            {
                "path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
                "asserted_scope": True,
            },
        ],
        "operations": [
            {
                "kind": "delete_draft_asset",
                "tool": "toolset_registry.toolsets.core.asset.AssetTools.delete",
                "arguments": {
                    "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"
                },
                "write_path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
            },
            {
                "kind": "delete_draft_asset",
                "tool": "toolset_registry.toolsets.core.asset.AssetTools.delete",
                "arguments": {
                    "path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001"
                },
                "write_path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
            },
        ],
        "rollback": {
            "new_actors": [],
            "assets": [],
            "transform_snapshots": [],
        },
        "requires_human_review": [],
        "source_trace_id": "trace-source",
    }


def test_build_rollback_plan_rejects_unsafe_asset():
    manifest = make_manifest_for_rollback(
        rollback={
            "new_actors": [],
            "assets": ["/Game/Production/Sequence_To_Delete"],
            "transform_snapshots": [],
        }
    )

    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        build_rollback_plan(manifest)


def test_build_rollback_plan_deletes_draft_actors_from_manifest():
    actor_ref = "/Game/Maps/ShotLevel.ShotLevel:PersistentLevel.AI_Draft_InkShard_001"
    manifest = make_manifest_for_rollback(
        rollback={
            "new_actors": [
                {"refPath": actor_ref},
                actor_ref,
            ],
            "assets": [],
            "transform_snapshots": [],
        }
    )

    plan = build_rollback_plan(manifest)

    assert plan["writes"] == []
    assert plan["operations"] == [
        {
            "kind": "delete_draft_actor",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.remove_from_scene",
            "arguments": {"actor": {"refPath": actor_ref}},
            "actor_ref": actor_ref,
        }
    ]


def test_build_rollback_plan_deletes_draft_labeled_generated_actor():
    actor_ref = "/Temp/Untitled_1.Untitled_1:PersistentLevel.StaticMeshActor_UAID_123"
    manifest = make_manifest_for_rollback(
        rollback={
            "new_actors": [
                {
                    "refPath": actor_ref,
                    "label": "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroProxy",
                }
            ],
            "assets": [],
            "transform_snapshots": [],
        }
    )

    plan = build_rollback_plan(manifest)

    assert plan["operations"] == [
        {
            "kind": "delete_draft_actor",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.remove_from_scene",
            "arguments": {"actor": {"refPath": actor_ref}},
            "actor_ref": actor_ref,
            "actor_label": "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroProxy",
        }
    ]


def test_build_rollback_plan_rejects_non_draft_actor():
    manifest = make_manifest_for_rollback(
        rollback={
            "new_actors": [
                "/Game/Maps/ShotLevel.ShotLevel:PersistentLevel.HeroCharacter"
            ],
            "assets": [],
            "transform_snapshots": [],
        }
    )

    with pytest.raises(ValueError, match="AI_Draft_"):
        build_rollback_plan(manifest)
