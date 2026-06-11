import json
import socket

import jsonschema
import pytest

from amara_local.backends.inventory_schema import (
    backend_inventory_schema_path,
    load_backend_inventory_schema,
)
from amara_local.backends.official_ue58 import build_official_backend_inventory
from amara_local.backends.monolith import build_monolith_preflight_inventory
from amara_local.backends.preflight import probe_tcp_endpoint, transport_from_url
from amara_local.backends.vibeue import build_vibeue_preflight_inventory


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
            {
                "name": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                "inputSchema": {"type": "object"},
            },
            {
                "name": "toolset_registry.toolsets.core.asset.AssetTools.delete",
                "inputSchema": {"type": "object"},
            },
            {
                "name": "execute_python_code",
                "inputSchema": {"type": "object"},
            },
            {
                "name": "SlateInspectorToolset.SlateInspectorToolset.Click",
                "inputSchema": {"type": "object"},
            },
            {
                "name": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "inputSchema": {"type": "object"},
            },
        ]

    def list_toolsets(self):
        self.calls.append({"name": "list_toolsets"})
        return [
            {"name": "PCGToolset.PCGToolset"},
            {"name": "ToolsetRegistry.EditorAppToolset"},
            {"name": "ProgrammaticToolset.ProgrammaticToolset"},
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


def test_backend_inventory_schema_is_local_amara_contract():
    schema = load_backend_inventory_schema()

    assert "amara-local" in str(backend_inventory_schema_path())
    assert "slate_ui_automation" in schema["properties"]["safety"][
        "properties"
    ]["escape_hatches"]["items"]["enum"]
    assert "programmatic_toolset" in schema["properties"]["safety"][
        "properties"
    ]["escape_hatches"]["items"]["enum"]


def test_build_official_backend_inventory_records_read_only_probe():
    client = FakeReadOnlyMCPClient()
    schema = load_backend_inventory_schema()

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
        "mcp_tools": 7,
        "actions": 0,
        "categories": [
            "ProgrammaticToolset.ProgrammaticToolset",
            "SlateInspectorToolset.SlateInspectorToolset",
            "ToolsetRegistry",
            "execute_python_code",
            "toolset_registry.toolsets.core.asset.AssetTools",
            "toolset_registry.toolsets.core.scene.SceneTools",
        ],
        "raw_inventory_path": "outputs/mcp-backends/official_ue58_mcp/read_only_probe.json",
    }
    assert inventory["tool_safety_counts"] == {
        "read_only": 2,
        "scene_write": 0,
        "asset_write": 1,
        "destructive": 1,
        "escape_hatch": 3,
        "unknown": 0,
    }
    assert inventory["probe"] == {
        "status": "read_only_passed",
        "read_only_probe_path": "outputs/mcp-backends/official_ue58_mcp/read_only_probe.json",
        "blockers": [],
    }
    assert inventory["safety"]["classifies_read_write"] is True
    assert inventory["safety"]["escape_hatches"] == [
        "execute_python",
        "programmatic_toolset",
        "slate_ui_automation",
    ]
    assert inventory["claimed_features"]["assets"] is True
    assert inventory["observed_features"]["screenshots"] is True
    assert inventory["decision"]["recommendation"] == "default_backend"
    assert probe["session_id"] == "session-official-r0"
    assert probe["tool_count"] == 7
    assert probe["toolset_count"] == 3
    assert probe["toolsets"] == [
        {"name": "PCGToolset.PCGToolset"},
        {"name": "ToolsetRegistry.EditorAppToolset"},
        {"name": "ProgrammaticToolset.ProgrammaticToolset"},
    ]
    assert probe["ue58_mcp_adaptation"]["do_not_compile_ue"] is True
    assert probe["ue58_mcp_adaptation"]["toolset_count_is_live_discovery"] is True
    assert "PCGToolset.PCGToolset" in probe["ue58_mcp_adaptation"][
        "important_toolsets"
    ]
    assert "Package.AssetName" in probe["ue58_mcp_adaptation"]["pcg_graph_path_rule"]
    assert "list_properties" in probe["ue58_mcp_adaptation"][
        "object_property_name_rule"
    ]
    assert "Mcp-Session-Id" in probe["ue58_mcp_adaptation"]["session_rule"]
    assert probe["read_only_inventory"]["current_level"] == "/Game/Maps/ReviewLevel"
    assert [call["name"] for call in client.calls] == [
        "initialize",
        "send_initialized",
        "load_recommended_toolsets",
        "collect_read_only_inventory",
        "list_toolsets",
        "list_tools",
    ]


def test_build_official_backend_inventory_rejects_ue57_active_target():
    client = FakeReadOnlyMCPClient()

    with pytest.raises(ValueError, match="UE5.7 is frozen backup/reference only"):
        build_official_backend_inventory(
            mcp_client=client,
            mcp_url="http://127.0.0.1:8586/mcp",
            uproject="D:/backup/AmaraUE57.uproject",
            ue_version="5.7",
            project_is_copy=True,
            captured_at="2026-06-05T12:00:00Z",
            host_os="Windows",
            read_only_probe_path="outputs/mcp-backends/official_ue58_mcp/read_only_probe.json",
        )

    assert client.calls == []


def test_build_vibeue_preflight_inventory_blocks_unreachable_endpoint():
    def fake_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": False,
            "error": "connection refused",
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_probe,
    )

    jsonschema.validate(inventory, load_backend_inventory_schema())
    assert inventory["backend_id"] == "vibeue"
    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["counts"] == {
        "mcp_tools": 0,
        "actions": 0,
        "categories": [],
        "raw_inventory_path": "outputs/mcp-backends/vibeue/read_only_probe.json",
    }
    assert inventory["probe"] == {
        "status": "blocked",
        "read_only_probe_path": "outputs/mcp-backends/vibeue/read_only_probe.json",
        "blockers": ["vibeue endpoint unreachable: 127.0.0.1:8088"],
    }
    assert inventory["transport"]["auth"] == "api_key"
    assert inventory["safety"]["escape_hatches"] == ["execute_python"]
    assert inventory["claimed_features"]["niagara"] is True
    assert inventory["observed_features"]["niagara"] is False
    assert probe["network_probe"]["reachable"] is False
    assert probe["stop_conditions"] == ["vibeue endpoint unreachable: 127.0.0.1:8088"]


def test_build_vibeue_preflight_inventory_promotes_safe_read_only_protocol_probe(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
                {"name": "read_logs", "safety_class": "read_only"},
                {"name": "take_screenshot", "safety_class": "read_only"},
                {"name": "execute_python", "safety_class": "escape_hatch"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
                {
                    "name": "read_logs",
                    "safety_class": "read_only",
                    "result_summary": "3 warnings",
                },
            ],
            "observed_features": {
                "assets": True,
                "logs": True,
                "screenshots": True,
                "niagara": True,
            },
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    jsonschema.validate(inventory, load_backend_inventory_schema())
    assert inventory["evidence_grade"] == "E3_READ_ONLY_PROBE"
    assert inventory["counts"] == {
        "mcp_tools": 4,
        "actions": 2,
        "categories": ["execute_python", "manage_asset", "read_logs", "take_screenshot"],
        "raw_inventory_path": "outputs/mcp-backends/vibeue/read_only_probe.json",
    }
    assert inventory["tool_safety_counts"] == {
        "read_only": 3,
        "scene_write": 0,
        "asset_write": 0,
        "destructive": 0,
        "escape_hatch": 1,
        "unknown": 0,
    }
    assert inventory["observed_features"]["assets"] is True
    assert inventory["observed_features"]["logs"] is True
    assert inventory["observed_features"]["screenshots"] is True
    assert inventory["observed_features"]["niagara"] is True
    assert inventory["safety"]["classifies_read_write"] is True
    assert inventory["probe"] == {
        "status": "read_only_passed",
        "read_only_probe_path": "outputs/mcp-backends/vibeue/read_only_probe.json",
        "manifest_path": str(manifest_path),
        "blockers": [],
    }
    assert inventory["operation_mapping"] == [
        {
            "canonical_operation": "read_only_probe",
            "backend_call": "manage_asset.search",
            "safety_class": "read_only",
            "evidence_grade": "E3_READ_ONLY_PROBE",
            "notes": "1 asset",
        },
        {
            "canonical_operation": "read_only_probe",
            "backend_call": "read_logs",
            "safety_class": "read_only",
            "evidence_grade": "E3_READ_ONLY_PROBE",
            "notes": "3 warnings",
        },
    ]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == []


def test_build_vibeue_preflight_inventory_blocks_non_object_protocol_payload():
    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return ["not-a-protocol-payload-object"]

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe payload must be an object"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"] == {
        "status": "read_only_failed",
        "error": "read-only protocol probe payload must be an object",
        "payload_type": "list",
    }
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_protocol_status_field(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": ["read_only_passed"],
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe status field must be a string"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == ["read_only_passed"]
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


@pytest.mark.parametrize("status_value", ["", "   "])
def test_build_vibeue_preflight_inventory_blocks_blank_protocol_status_field(
    tmp_path,
    status_value,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": status_value,
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe status field must be a non-empty string"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == status_value
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_observed_features(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": ["assets"],
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe observed_features field must be an object"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_observed_feature_value(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": "false"},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe observed_features.assets field must be a boolean"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_manifest_path_field(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": [str(manifest_path)],
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest_path field must be a string"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


@pytest.mark.parametrize("manifest_path_value", ["", "   "])
def test_build_vibeue_preflight_inventory_blocks_blank_manifest_path_field(
    manifest_path_value,
):
    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": manifest_path_value,
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe "
        "manifest_path field must be a non-empty string"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_protocol_probe_without_manifest_artifact(
    tmp_path,
):
    missing_manifest_path = tmp_path / "missing_read_only_manifest.json"

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(missing_manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        f"vibeue read-only protocol probe manifest is missing: {missing_manifest_path}"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_directory_manifest_artifact(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest_dir"
    manifest_path.mkdir()

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        f"vibeue read-only protocol probe manifest must be a file: {manifest_path}"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_protocol_probe_with_blocked_manifest(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "blocked",
                "blockers": ["read-only inventory command failed"],
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest status is blocked",
        "vibeue read-only protocol probe manifest contains blockers: "
        "read-only inventory command failed",
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_protocol_probe_manifest_without_status(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest status is <missing>"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_manifest_status_field(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": ["read_only_passed"],
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest status field must be a string"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


@pytest.mark.parametrize("status_value", ["", "   "])
def test_build_vibeue_preflight_inventory_blocks_blank_manifest_status_field(
    tmp_path,
    status_value,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": status_value,
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest "
        "status field must be a non-empty string"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_manifest_blockers(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "blockers": "not-a-list",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest blockers field must be a list"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_manifest_blocker_item(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "blockers": [123],
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest blockers[0] field must be a string",
        "vibeue read-only protocol probe manifest contains blockers: 123",
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


@pytest.mark.parametrize("blocker_value", ["", "   "])
def test_build_vibeue_preflight_inventory_blocks_blank_manifest_blocker_item(
    tmp_path,
    blocker_value,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "blockers": [blocker_value],
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert (
        "vibeue read-only protocol probe manifest "
        "blockers[0] field must be a non-empty string"
    ) in inventory["probe"]["blockers"]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


@pytest.mark.parametrize(
    ("operation", "expected_blocker"),
    [
        (
            {
                "name": ["manage_asset.search"],
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].name field must be a string"
            ),
        ),
        (
            {
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].name field must be a string"
            ),
        ),
        (
            {
                "name": "",
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].name field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "   ",
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].name field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": ["read_only"],
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].safety_class field must be a string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].safety_class field must be a string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": "",
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].safety_class field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": "   ",
            },
            (
                "vibeue read-only protocol probe manifest "
                "read_only_operations[0].safety_class field must be a non-empty string"
            ),
        ),
    ],
)
def test_build_vibeue_preflight_inventory_blocks_malformed_manifest_operation_fields(
    tmp_path,
    operation,
    expected_blocker,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [operation],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [expected_blocker]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_manifest_operations_container(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                },
                "operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe manifest "
        "read_only_operations field must be a list"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


@pytest.mark.parametrize(
    ("operation", "expected_blocker"),
    [
        (
            "manage_asset.search",
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0] field must be an object"
            ),
        ),
        (
            {
                "name": ["manage_asset.search"],
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].name field must be a string"
            ),
        ),
        (
            {
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].name field must be a string"
            ),
        ),
        (
            {
                "name": "",
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].name field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "   ",
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].name field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": ["read_only"],
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].safety_class field must be a string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].safety_class field must be a string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": "",
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].safety_class field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": "   ",
            },
            (
                "vibeue read-only protocol probe "
                "read_only_operations[0].safety_class field must be a non-empty string"
            ),
        ),
    ],
)
def test_build_vibeue_preflight_inventory_blocks_malformed_protocol_operation_fields(
    tmp_path,
    operation,
    expected_blocker,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": [operation],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [expected_blocker]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_protocol_operations_container(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
            ],
            "read_only_operations": {
                "name": "manage_asset.search",
                "safety_class": "read_only",
            },
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe read_only_operations field must be a list"
    ]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


@pytest.mark.parametrize(
    ("tool", "expected_blocker"),
    [
        (
            "manage_asset.search",
            (
                "vibeue read-only protocol probe "
                "tools[1] field must be an object"
            ),
        ),
        (
            {
                "name": ["manage_asset.search"],
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe "
                "tools[1].name field must be a string"
            ),
        ),
        (
            {
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe "
                "tools[1].name field must be a string"
            ),
        ),
        (
            {
                "name": "",
                "safety_class": "read_only",
            },
            (
                "vibeue read-only protocol probe "
                "tools[1].name field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": ["read_only"],
            },
            (
                "vibeue read-only protocol probe "
                "tools[1].safety_class field must be a string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": "",
            },
            (
                "vibeue read-only protocol probe "
                "tools[1].safety_class field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
            },
            (
                "vibeue read-only protocol probe "
                "tools[1].safety_class field must be a string"
            ),
        ),
    ],
)
def test_build_vibeue_preflight_inventory_blocks_malformed_protocol_tool_fields(
    tmp_path,
    tool,
    expected_blocker,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
                tool,
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [expected_blocker]
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_malformed_protocol_tools_container(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": {
                "name": "manage_asset.search",
                "safety_class": "read_only",
            },
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe tools field must be a list"
    ]
    assert inventory["tool_safety_counts"]["read_only"] == 0
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_protocol_probe_without_tools(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe did not record a read-only tool inventory"
    ]
    assert inventory["tool_safety_counts"]["read_only"] == 0
    assert "manifest_path" not in inventory["probe"]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_unsafe_protocol_probe_operation():
    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.delete", "safety_class": "destructive"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.delete",
                    "safety_class": "destructive",
                    "result_summary": "deleted nothing",
                },
            ],
            "observed_features": {"assets": True},
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe included unsafe operation manage_asset.delete: destructive",
        "vibeue read-only protocol probe did not record a read-only tool inventory",
        "vibeue read-only protocol probe manifest_path is required",
    ]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_misclassified_read_only_operation(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.delete", "safety_class": "destructive"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.delete",
                    "safety_class": "read_only",
                    "result_summary": "delete command was mislabeled read-only",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe operation manage_asset.delete "
        "declared read_only but classifier returned destructive",
        "vibeue read-only protocol probe did not record a read-only tool inventory",
    ]
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_misclassified_tool_declaration(
    tmp_path,
):
    manifest_path = tmp_path / "read_only_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "read_only_operations": [
                    {
                        "name": "manage_asset.search",
                        "safety_class": "read_only",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fake_read_only_probe(endpoint):
        return {
            "status": "read_only_passed",
            "tools": [
                {"name": "manage_asset.search", "safety_class": "read_only"},
                {"name": "manage_asset.delete", "safety_class": "read_only"},
            ],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                    "result_summary": "1 asset",
                },
            ],
            "observed_features": {"assets": True},
            "manifest_path": str(manifest_path),
        }

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fake_read_only_probe,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe tool manage_asset.delete "
        "declared read_only but classifier returned destructive"
    ]
    assert inventory["tool_safety_counts"]["read_only"] == 1
    assert inventory["tool_safety_counts"]["destructive"] == 1
    assert probe["protocol_probe"]["status"] == "read_only_passed"
    assert probe["stop_conditions"] == inventory["probe"]["blockers"]


def test_build_vibeue_preflight_inventory_blocks_protocol_probe_without_project_copy():
    def fake_tcp_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    def fail_if_protocol_probed(endpoint):
        raise AssertionError(f"protocol probe requires disposable copy: {endpoint}")

    inventory, probe = build_vibeue_preflight_inventory(
        endpoint="http://127.0.0.1:8088/mcp",
        uproject="D:/prod/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=False,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/vibeue/read_only_probe.json",
        tcp_probe=fake_tcp_probe,
        read_only_probe=fail_if_protocol_probed,
    )

    assert inventory["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe requires a disposable project copy"
    ]
    assert probe["network_probe"]["reachable"] is True
    assert "protocol_probe" not in probe


def test_build_monolith_preflight_inventory_blocks_non_loopback_endpoint():
    def fail_if_probed(endpoint):
        raise AssertionError(f"unsafe endpoint should not be probed: {endpoint}")

    inventory, probe = build_monolith_preflight_inventory(
        endpoint="http://0.0.0.0:9316",
        uproject="D:/copy/AmaraReview.uproject",
        ue_version="5.8",
        project_is_copy=True,
        captured_at="2026-06-06T12:00:00Z",
        host_os="Windows",
        read_only_probe_path="outputs/mcp-backends/monolith/read_only_probe.json",
        tcp_probe=fail_if_probed,
    )

    jsonschema.validate(inventory, load_backend_inventory_schema())
    assert inventory["backend_id"] == "monolith"
    assert inventory["transport"]["bind_scope"] == "lan"
    assert inventory["probe"]["status"] == "blocked"
    assert inventory["probe"]["blockers"] == [
        "monolith endpoint must be loopback for R2 preflight: http://0.0.0.0:9316"
    ]
    assert inventory["network_observations"]["bind_address"] == "0.0.0.0"
    assert inventory["safety"]["escape_hatches"] == ["console"]
    assert probe["network_probe"]["skipped"] is True


def test_preflight_transport_classifies_loopback_and_lan_endpoints():
    assert transport_from_url("http://127.0.0.1:8088/mcp", auth="api_key") == {
        "type": "streamable_http",
        "endpoint": "http://127.0.0.1:8088/mcp",
        "auth": "api_key",
        "bind_scope": "loopback",
        "port": 8088,
    }
    assert transport_from_url("http://0.0.0.0:9316", auth="none") == {
        "type": "streamable_http",
        "endpoint": "http://0.0.0.0:9316",
        "auth": "none",
        "bind_scope": "lan",
        "port": 9316,
    }


def test_probe_tcp_endpoint_reports_missing_host_or_port():
    result = probe_tcp_endpoint("file:///tmp/not-a-service")

    assert result["reachable"] is False
    assert result["bind_scope"] == "unknown"
    assert result["error"] == "endpoint must include host and port"


def test_probe_tcp_endpoint_detects_open_loopback_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]

        result = probe_tcp_endpoint(f"http://127.0.0.1:{port}", timeout_seconds=1.0)

    assert result["reachable"] is True
    assert result["host"] == "127.0.0.1"
    assert result["port"] == port
    assert result["bind_scope"] == "loopback"
