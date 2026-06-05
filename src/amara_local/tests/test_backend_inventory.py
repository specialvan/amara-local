import json
from pathlib import Path

import jsonschema

from amara_local.backends.official_ue58 import build_official_backend_inventory


class FakeReadOnlyMCPClient:
    def __init__(self):
        self.calls = []
        self.session_id_value = "session-official-r0"

    def initialize(self):
        self.calls.append({"name": "initialize"})
        return {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {"listChanged": True}},
            "serverInfo": {"name": "UE5.8 MCP", "version": "5.8"},
        }

    def send_initialized(self):
        self.calls.append({"name": "send_initialized"})

    @property
    def session_id(self):
        return self.session_id_value

    def list_tools(self):
        self.calls.append({"name": "list_tools"})
        return [
            {
                "name": "toolset_registry.toolsets.core.scene.SceneTools.find_actors",
                "inputSchema": {"type": "object"},
            },
            {
                "name": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
                "inputSchema": {"type": "object"},
            },
        ]

    def load_recommended_toolsets(self, toolsets=None):
        self.calls.append(
            {"name": "load_recommended_toolsets", "toolsets": list(toolsets or [])}
        )
        return [
            {
                "toolset": "ToolsetRegistry.EditorAppToolset",
                "result": {"returnValue": True},
            }
        ]

    def collect_read_only_inventory(self, **kwargs):
        self.calls.append({"name": "collect_read_only_inventory", "kwargs": kwargs})
        return {
            "loaded_toolsets": [{"toolset": "ToolsetRegistry.EditorAppToolset"}],
            "current_level": "/Game/Maps/ReviewLevel",
            "actors": {"count": 2, "sample": [{"refPath": "Hero"}]},
            "assets": {"count": 3, "sample": ["/Game/Props/SM_Ink"]},
            "selected_actors": [],
            "editor_image": None,
        }


def test_build_official_backend_inventory_records_read_only_probe():
    client = FakeReadOnlyMCPClient()
    schema = json.loads(
        Path("research/hard-research-mcp/backend_inventory.schema.json").read_text(
            encoding="utf-8"
        )
    )

    inventory, probe = build_official_backend_inventory(
        mcp_client=client,
        mcp_url="http://127.0.0.1:8586/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-05T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/official_ue58_mcp/read_only_probe.json",
    )

    jsonschema.validate(inventory, schema)
    assert inventory["schema_version"] == "1.1"
    assert inventory["backend_id"] == "official_ue58_mcp"
    assert inventory["evidence_grade"] == "E3_READ_ONLY_PROBE"
    assert inventory["capture_method"] == "read_only_probe"
    assert inventory["transport"] == {
        "type": "streamable_http",
        "endpoint": "http://127.0.0.1:8586/mcp",
        "port": 8586,
        "auth": "none",
        "bind_scope": "loopback",
    }
    assert inventory["counts"] == {
        "mcp_tools": 2,
        "actions": 0,
        "categories": [
            "ToolsetRegistry",
            "toolset_registry.toolsets.core.scene.SceneTools",
        ],
        "raw_inventory_path": "outputs/mcp-backends/official_ue58_mcp/read_only_probe.json",
    }
    assert inventory["probe"] == {
        "status": "read_only_passed",
        "read_only_probe_path": "outputs/mcp-backends/official_ue58_mcp/read_only_probe.json",
        "blockers": [],
    }
    assert inventory["safety"]["classifies_read_write"] is False
    assert inventory["safety"]["escape_hatches"] == []
    assert inventory["claimed_features"]["assets"] is True
    assert inventory["observed_features"]["screenshots"] is True
    assert inventory["decision"]["recommendation"] == "default_backend"
    assert probe["session_id"] == "session-official-r0"
    assert probe["tool_count"] == 2
    assert probe["read_only_inventory"]["current_level"] == "/Game/Maps/ReviewLevel"
    assert [call["name"] for call in client.calls] == [
        "initialize",
        "send_initialized",
        "load_recommended_toolsets",
        "collect_read_only_inventory",
        "list_tools",
    ]
