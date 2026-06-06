import json
import base64

import pytest

from amara_local.driver import build_rollback_plan, run_operation_plan
from amara_local.manifest import RunManifest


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


def test_run_operation_plan_execute_calls_bound_mcp_tools(tmp_path):
    client = FakeMCPClient()

    report = run_operation_plan(
        make_plan(mode="execute"),
        output_root=tmp_path,
        trace_id="trace-execute",
        execute=True,
        mcp_client=client,
    )

    assert report["status"] == "executed"
    assert client.loaded_toolsets == ["recommended"]
    assert client.calls == [
        {
            "name": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
        }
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
            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "args": {"path": "/Game/AI_Drafts/Sequences/"},
            "result": {"returnValue": True},
            "error": None,
        }
    ]
    manifest = RunManifest.from_json(tmp_path / "trace-execute" / "manifest.json")
    assert manifest.mode == "execute"
    assert manifest.tool_calls == report["tool_calls"]
    assert manifest.blockers == []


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


def test_run_operation_plan_execute_records_mcp_failure_as_blocker(tmp_path):
    client = FakeMCPClient(failure=RuntimeError("connection reset"))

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


def test_run_operation_plan_execute_persists_capture_editor_image(tmp_path):
    image_bytes = b"\x89PNG\r\n\x1a\namara"
    plan = make_plan(
        operations=[
            {
                "kind": "capture_editor_screenshot",
                "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
                "arguments": {},
                "screenshot": True,
            }
        ]
    )

    class ImageMCPClient:
        def load_recommended_toolsets(self):
            return []

        def call_tool(self, name, arguments):
            return {
                "returnValue": {
                    "mimeType": "image/png",
                    "data": base64.b64encode(image_bytes).decode("ascii"),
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


def test_run_operation_plan_execute_blocks_invalid_screenshot_payload(tmp_path):
    plan = make_plan(
        operations=[
            {
                "kind": "capture_editor_screenshot",
                "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
                "arguments": {},
                "screenshot": True,
            }
        ]
    )

    class InvalidImageMCPClient:
        def load_recommended_toolsets(self):
            return []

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
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.delete_actor",
            "arguments": {"actor": {"refPath": actor_ref}},
            "actor_ref": actor_ref,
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
