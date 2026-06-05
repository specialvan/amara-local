import base64
import json
from pathlib import Path
import tomllib

import pytest

import amara_local.cli as cli_module


def make_shot_spec_file(tmp_path, **overrides):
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
                "relation": "line",
                "target": "hero",
                "spacing_cm": 120.0,
                "snap": "floor",
            }
        ],
        "camera": {"type": "push_in", "focal_mm": 50, "look_at": "hero"},
        "fx": {
            "template": "niagara.ink_impact",
            "params": {"intensity": 0.8, "burst": 180},
        },
        "requires_human_review": ["composition"],
    }
    shot_spec.update(overrides)
    shot_spec_path = tmp_path / "shot_spec.json"
    shot_spec_path.write_text(json.dumps(shot_spec), encoding="utf-8")
    return shot_spec_path


def make_plan_file(tmp_path):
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
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    return plan_path


def make_manifest_file(tmp_path):
    manifest = {
        "trace_id": "trace-cli-execute",
        "mode": "execute",
        "shot_id": "SHOT_AI_INK_IMPACT_001",
        "plan_path": str(tmp_path / "outputs" / "trace-cli-execute" / "plan.json"),
        "tool_calls": [],
        "writes": [
            {
                "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
                "asserted_scope": True,
            }
        ],
        "screenshots": [],
        "rollback": {
            "new_actors": [],
            "assets": ["/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"],
            "transform_snapshots": [],
        },
        "blockers": [],
        "human_review": [],
    }
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path


def make_catalog_file(tmp_path):
    catalog = [
        {
            "asset_path": "/Game/Study/HeroSpark",
            "type": "NiagaraSystem",
            "tags": ["hero", "impact", "spark"],
            "source": {
                "path": "study/vfx/hero_spark.uasset",
                "content_hash": "hash-hero",
            },
        },
        {
            "asset_path": "/Game/Study/BackgroundMist",
            "type": "Material",
            "tags": ["mist"],
            "source": {
                "path": "study/materials/mist.uasset",
                "content_hash": "hash-mist",
            },
        },
    ]
    catalog_path = tmp_path / "catalog.json"
    catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
    return catalog_path


class CatalogBuildMCPClient:
    instances = []

    def __init__(self, url):
        self.url = url
        self.initialized = False
        self.sent_initialized = False
        self.calls = []
        type(self).instances.append(self)

    def initialize(self):
        self.initialized = True
        return {"capabilities": {"tools": {"listChanged": True}}}

    def send_initialized(self):
        self.sent_initialized = True

    def load_recommended_toolsets(self, toolsets=None):
        self.calls.append(
            {
                "name": "load_recommended_toolsets",
                "toolsets": list(toolsets or []),
            }
        )
        return [{"toolset": "asset-tools", "result": {"returnValue": True}}]

    def find_assets(
        self,
        folder_path="/Game",
        name="",
        asset_type=None,
        recursive=True,
    ):
        self.calls.append(
            {
                "name": "find_assets",
                "folder_path": folder_path,
                "name_filter": name,
                "asset_type": asset_type,
                "recursive": recursive,
            }
        )
        return [
            "/Game/VFX/NS_InkImpact",
            {
                "asset_path": "/Game/VFX/NS_SpeedLines",
                "type": "NiagaraSystem",
                "tags": ["speed_lines"],
                "bounds": {"x": 100, "y": 20, "z": 20},
            },
        ]


class ThumbnailCatalogMCPClient(CatalogBuildMCPClient):
    def find_assets(
        self,
        folder_path="/Game",
        name="",
        asset_type=None,
        recursive=True,
    ):
        self.calls.append(
            {
                "name": "find_assets",
                "folder_path": folder_path,
                "name_filter": name,
                "asset_type": asset_type,
                "recursive": recursive,
            }
        )
        return ["/Game/VFX/NS_InkImpact"]

    def capture_asset_image(self, asset_path, b_show_ui=False):
        self.calls.append(
            {
                "name": "capture_asset_image",
                "asset_path": asset_path,
                "b_show_ui": b_show_ui,
            }
        )
        return {
            "returnValue": {
                "mimeType": "image/png",
                "data": base64.b64encode(b"thumbnail").decode("ascii"),
            }
        }


def test_catalog_build_writes_mcp_asset_records(tmp_path, monkeypatch, capsys):
    CatalogBuildMCPClient.instances = []
    monkeypatch.setattr(cli_module, "MCPClient", CatalogBuildMCPClient)
    output_path = tmp_path / "catalog" / "niagara.json"

    exit_code = cli_module.main(
        [
            "catalog",
            "build",
            "--output",
            str(output_path),
            "--folder",
            "/Game/VFX",
            "--type",
            "NiagaraSystem",
            "--name",
            "NS_",
            "--limit",
            "2",
            "--no-recursive",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
        ]
    )

    stdout_records = json.loads(capsys.readouterr().out)
    written_records = json.loads(output_path.read_text(encoding="utf-8"))
    client = CatalogBuildMCPClient.instances[0]

    assert exit_code == 0
    assert client.url == "http://127.0.0.1:8586/mcp"
    assert client.initialized is True
    assert client.sent_initialized is True
    assert client.calls == [
        {
            "name": "load_recommended_toolsets",
            "toolsets": [
                "toolset_registry.toolsets.core.asset.AssetTools",
                "toolset_registry.toolsets.core.scene.SceneTools",
                "ToolsetRegistry.EditorAppToolset",
                "SlateInspectorToolset.SlateInspectorToolset",
            ],
        },
        {
            "name": "find_assets",
            "folder_path": "/Game/VFX",
            "name_filter": "NS_",
            "asset_type": {"refPath": "/Script/Niagara.NiagaraSystem"},
            "recursive": False,
        },
    ]
    assert stdout_records == written_records
    assert written_records == [
        {
            "asset_path": "/Game/VFX/NS_InkImpact",
            "type": "NiagaraSystem",
            "source": {
                "provider": "ue5_mcp",
                "folder_path": "/Game/VFX",
                "name_filter": "NS_",
                "asset_type": "NiagaraSystem",
                "recursive": False,
            },
        },
        {
            "asset_path": "/Game/VFX/NS_SpeedLines",
            "type": "NiagaraSystem",
            "tags": ["speed_lines"],
            "bounds": {"x": 100, "y": 20, "z": 20},
            "source": {
                "provider": "ue5_mcp",
                "folder_path": "/Game/VFX",
                "name_filter": "NS_",
                "asset_type": "NiagaraSystem",
                "recursive": False,
            },
        },
    ]


def test_catalog_build_can_capture_asset_thumbnails(tmp_path, monkeypatch, capsys):
    ThumbnailCatalogMCPClient.instances = []
    monkeypatch.setattr(cli_module, "MCPClient", ThumbnailCatalogMCPClient)
    output_path = tmp_path / "catalog.json"
    thumbnail_root = tmp_path / "thumbs"
    thumbnail_path = thumbnail_root / "Game_VFX_NS_InkImpact.png"

    exit_code = cli_module.main(
        [
            "catalog",
            "build",
            "--output",
            str(output_path),
            "--folder",
            "/Game/VFX",
            "--limit",
            "1",
            "--capture-thumbnails",
            "--thumbnail-root",
            str(thumbnail_root),
        ]
    )

    records = json.loads(capsys.readouterr().out)
    client = ThumbnailCatalogMCPClient.instances[0]

    assert exit_code == 0
    assert thumbnail_path.read_bytes() == b"thumbnail"
    assert records == [
        {
            "asset_path": "/Game/VFX/NS_InkImpact",
            "source": {
                "provider": "ue5_mcp",
                "folder_path": "/Game/VFX",
                "recursive": True,
            },
            "thumbnail_path": str(thumbnail_path),
        }
    ]
    assert json.loads(output_path.read_text(encoding="utf-8")) == records
    assert client.calls[-1] == {
        "name": "capture_asset_image",
        "asset_path": "/Game/VFX/NS_InkImpact",
        "b_show_ui": False,
    }


def test_catalog_index_enables_retrieve_from_store_db(tmp_path, capsys):
    catalog_path = tmp_path / "catalog.json"
    catalog_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_OldWoodChair",
                    "type": "StaticMesh",
                    "vision_tags": ["old", "wooden", "chair"],
                    "thumbnail_path": "thumbs/chair.png",
                },
                {
                    "asset_path": "/Game/Props/SM_CleanMetalTorch",
                    "type": "StaticMesh",
                    "vision_tags": ["metal", "torch"],
                },
            ]
        ),
        encoding="utf-8",
    )
    store_db = tmp_path / "assets.sqlite"

    index_exit_code = cli_module.main(
        [
            "catalog",
            "index",
            "--catalog",
            str(catalog_path),
            "--store-db",
            str(store_db),
        ]
    )
    index_summary = json.loads(capsys.readouterr().out)

    retrieve_exit_code = cli_module.main(
        [
            "retrieve",
            "--query",
            "old wooden chair",
            "--store-db",
            str(store_db),
            "--limit",
            "1",
        ]
    )
    records = json.loads(capsys.readouterr().out)

    assert index_exit_code == 0
    assert index_summary == {
        "status": "indexed",
        "store_db": str(store_db),
        "embedding_provider": "local",
        "record_count": 2,
    }
    assert retrieve_exit_code == 0
    assert records[0]["asset_path"] == "/Game/Props/SM_OldWoodChair"
    assert records[0]["reason"] == "local embedding matched old, wooden, chair"


def test_retrieve_command_outputs_matching_asset_records(tmp_path, capsys):
    catalog_path = make_catalog_file(tmp_path)

    exit_code = cli_module.main(
        [
            "retrieve",
            "--query",
            "hero spark",
            "--catalog",
            str(catalog_path),
            "--limit",
            "1",
        ]
    )

    records = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert records == [
        {
            "asset_path": "/Game/Study/HeroSpark",
            "type": "NiagaraSystem",
            "score_breakdown": {
                "manual": ["hero", "spark"],
                "visual": [],
                "text": ["hero", "spark"],
            },
            "reason": "manual tag matched hero, spark",
        }
    ]


def test_retrieve_command_outputs_visual_match_reasons_for_style_query(
    tmp_path,
    capsys,
):
    catalog = [
        {
            "asset_path": "/Game/Props/SM_Chair_A",
            "type": "StaticMesh",
            "vision_tags": ["破旧", "椅子", "木质"],
            "thumbnail_path": "thumbs/chair-a.png",
            "bounds": {"x": 90, "y": 90, "z": 130},
        }
    ]
    catalog_path = tmp_path / "catalog.json"
    catalog_path.write_text(json.dumps(catalog), encoding="utf-8")

    exit_code = cli_module.main(
        [
            "retrieve",
            "--query",
            "破旧的椅子",
            "--catalog",
            str(catalog_path),
        ]
    )

    records = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert records == [
        {
            "asset_path": "/Game/Props/SM_Chair_A",
            "type": "StaticMesh",
            "thumbnail_path": "thumbs/chair-a.png",
            "bounds": {"x": 90, "y": 90, "z": 130},
            "score_breakdown": {
                "manual": [],
                "visual": ["椅子", "破旧"],
                "text": [],
            },
            "reason": "visual signal matched 椅子, 破旧",
        }
    ]


def test_kb_query_command_outputs_technique_cards(
    tmp_path,
    monkeypatch,
    capsys,
):
    calls = []

    def fake_retrieve_techniques(
        query,
        *,
        store_db,
        limit,
        include_payload,
    ):
        calls.append(
            {
                "query": query,
                "store_db": store_db,
                "limit": limit,
                "include_payload": include_payload,
            }
        )
        return [
            {
                "id": "card-1",
                "title": "Ink burst timing",
                "source": "tutorial_03",
            }
        ]

    monkeypatch.setattr(
        cli_module,
        "retrieve_techniques",
        fake_retrieve_techniques,
    )
    store_db = tmp_path / "study.sqlite"

    exit_code = cli_module.main(
        [
            "kb",
            "query",
            "--store-db",
            str(store_db),
            "--query",
            "ink burst",
            "--limit",
            "3",
            "--no-payload",
        ]
    )

    cards = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert cards == [
        {
            "id": "card-1",
            "title": "Ink burst timing",
            "source": "tutorial_03",
        }
    ]
    assert calls == [
        {
            "query": "ink burst",
            "store_db": store_db,
            "limit": 3,
            "include_payload": False,
        }
    ]


def test_kb_ingest_command_writes_handoff_request(tmp_path, capsys):
    source_path = tmp_path / "tutorial.mp4"
    source_path.write_bytes(b"video")
    output_path = tmp_path / "requests" / "kb-ingest.json"
    store_db = tmp_path / "study.sqlite"

    exit_code = cli_module.main(
        [
            "kb",
            "ingest",
            "--source",
            str(source_path),
            "--store-db",
            str(store_db),
            "--output",
            str(output_path),
            "--trace-id",
            "trace-kb-cli",
            "--embedding-provider",
            "local",
        ]
    )

    stdout_request = json.loads(capsys.readouterr().out)
    written_request = json.loads(output_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert stdout_request == written_request
    assert written_request == {
        "request_type": "amara_local.kb_ingest_handoff",
        "trace_id": "trace-kb-cli",
        "status": "ready",
        "embedding_provider": "local",
        "store_db": str(store_db),
        "output_path": str(output_path),
        "sources": [
            {
                "path": str(source_path),
                "exists": True,
                "extension": ".mp4",
            }
        ],
        "blockers": [],
        "next_step": "Run the Study ingest producer with these sources, then query the resulting store from amara_local.",
    }


def test_acceptance_pack_command_writes_gate_summary(tmp_path, capsys):
    output_path = tmp_path / "V1-acceptance-pack.md"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    blocker_path.parent.mkdir()
    blocker_path.write_text("# Blocker\n\nconnection reset", encoding="utf-8")

    exit_code = cli_module.main(
        [
            "acceptance",
            "pack",
            "--output",
            str(output_path),
            "--pytest-result",
            "110 passed",
            "--coverage-result",
            "TOTAL 94%",
            "--blocker-report",
            str(blocker_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert summary["output_path"] == str(output_path)
    assert summary["overall_status"] == "not_ready"
    assert summary["gate_statuses"]["G6 Quality"] == "pass"
    assert summary["gate_statuses"]["G8 Resilience"] == "pass"
    assert "| G8 Resilience | pass |" in output_path.read_text(encoding="utf-8")


def test_shot_plan_writes_operation_plan_from_shot_spec(tmp_path, capsys):
    shot_spec_path = make_shot_spec_file(tmp_path)
    plan_path = tmp_path / "plan.json"

    exit_code = cli_module.main(
        [
            "shot",
            "plan",
            "--shot-spec",
            str(shot_spec_path),
            "--output",
            str(plan_path),
            "--anchor",
            "10,20,30",
            "--seed",
            "99",
        ]
    )

    stdout_plan = json.loads(capsys.readouterr().out)
    written_plan = json.loads(plan_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert stdout_plan == written_plan
    assert written_plan["plan_type"] == "amara_local.operation_plan"
    assert written_plan["mode"] == "dry_run"
    assert written_plan["shot_id"] == "SHOT_AI_INK_IMPACT_001"
    assert written_plan["writes"][0]["path"] == (
        "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"
    )
    assert written_plan["placements"] == [
        {
            "asset_query": "ink shard",
            "relation": "line",
            "target": "hero",
            "location": {"x": 10.0, "y": 20.0, "z": 0.0},
        }
    ]


def test_shot_plan_can_inject_technique_refs_from_kb_query(
    tmp_path,
    monkeypatch,
    capsys,
):
    calls = []

    def fake_retrieve_techniques(
        query,
        *,
        store_db,
        limit,
        include_payload,
    ):
        calls.append(
            {
                "query": query,
                "store_db": store_db,
                "limit": limit,
                "include_payload": include_payload,
            }
        )
        return [
            {
                "card_id": "video/Ink_Burst/abc123",
                "source": {
                    "path": "private/tutorial_03.mp4",
                    "time_range": "00:12:40-00:14:05",
                },
                "technique_tags": ["video.phase_v1", "fx.ink_burst"],
            }
        ]

    monkeypatch.setattr(
        cli_module,
        "retrieve_techniques",
        fake_retrieve_techniques,
    )
    shot_spec_path = make_shot_spec_file(
        tmp_path,
        technique_refs=["fx.hand_authored@existing#00:01:00"],
    )
    plan_path = tmp_path / "plan.json"
    store_db = tmp_path / "study.sqlite"

    exit_code = cli_module.main(
        [
            "shot",
            "plan",
            "--shot-spec",
            str(shot_spec_path),
            "--output",
            str(plan_path),
            "--anchor",
            "0,0,0",
            "--technique-query",
            "ink burst",
            "--technique-store-db",
            str(store_db),
            "--technique-limit",
            "2",
        ]
    )

    plan = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert plan["technique_refs"] == [
        "fx.hand_authored@existing#00:01:00",
        "fx.ink_burst@tutorial_03#00:12:40-00:14:05",
    ]
    assert calls == [
        {
            "query": "ink burst",
            "store_db": store_db,
            "limit": 2,
            "include_payload": False,
        }
    ]


def test_shot_plan_rejects_invalid_anchor(tmp_path):
    shot_spec_path = make_shot_spec_file(tmp_path)

    with pytest.raises(SystemExit) as exc_info:
        cli_module.main(
            [
                "shot",
                "plan",
                "--shot-spec",
                str(shot_spec_path),
                "--output",
                str(tmp_path / "plan.json"),
                "--anchor",
                "10,20",
            ]
        )

    assert exc_info.value.code == 2


class FakeMCPClient:
    instances = []

    def __init__(self, url):
        self.url = url
        self.initialized = False
        self.sent_initialized = False
        self.calls = []
        FakeMCPClient.instances.append(self)

    def initialize(self):
        self.initialized = True
        return {"capabilities": {"tools": {"listChanged": True}}}

    def send_initialized(self):
        self.sent_initialized = True

    def load_recommended_toolsets(self, toolsets=None):
        call = {"name": "load_toolset", "arguments": {"toolset_name": "recommended"}}
        if toolsets is not None:
            call["toolsets"] = list(toolsets)
        self.calls.append(call)
        return [{"toolset": "recommended", "result": {"returnValue": True}}]

    def call_tool(self, name, arguments):
        self.calls.append({"name": name, "arguments": arguments})
        return {"returnValue": True}

    @property
    def session_id(self):
        return "session-cli-backend"

    def list_tools(self):
        self.calls.append({"name": "list_tools", "arguments": {}})
        return [
            {
                "name": "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
                "inputSchema": {"type": "object"},
            }
        ]

    def collect_read_only_inventory(self, **kwargs):
        self.calls.append({"name": "collect_read_only_inventory", "arguments": kwargs})
        return {
            "loaded_toolsets": [{"toolset": "ToolsetRegistry.EditorAppToolset"}],
            "current_level": "/Game/Maps/ReviewLevel",
            "actors": {"count": 0, "sample": []},
            "assets": {"count": 1, "sample": ["/Game/Props/SM_Ink"]},
            "selected_actors": [],
            "editor_image": None,
        }


def test_backend_inventory_command_writes_official_read_only_probe(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)
    output_path = tmp_path / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    probe_path = tmp_path / "mcp-backends" / "official_ue58_mcp" / "read_only_probe.json"

    exit_code = cli_module.main(
        [
            "backend",
            "inventory",
            "--backend",
            "official_ue58_mcp",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
            "--uproject",
            "D:/copy/AmaraReview.uproject",
            "--ue-version",
            "5.8",
            "--project-is-copy",
            "--captured-at",
            "2026-06-05T12:00:00Z",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    probe = json.loads(probe_path.read_text(encoding="utf-8"))
    client = FakeMCPClient.instances[0]

    assert exit_code == 0
    assert summary == {
        "backend_id": "official_ue58_mcp",
        "inventory_path": str(output_path),
        "probe_path": str(probe_path),
        "probe_status": "read_only_passed",
        "mcp_tools": 1,
        "evidence_grade": "E3_READ_ONLY_PROBE",
    }
    assert inventory["backend_id"] == "official_ue58_mcp"
    assert inventory["probe"]["read_only_probe_path"] == str(probe_path)
    assert probe["read_only_inventory"]["assets"]["count"] == 1
    assert [call["name"] for call in client.calls] == [
        "load_toolset",
        "collect_read_only_inventory",
        "list_tools",
    ]


def test_shot_apply_defaults_to_dry_run_and_does_not_connect_mcp(
    tmp_path,
    monkeypatch,
    capsys,
):
    plan_path = make_plan_file(tmp_path)

    def fail_if_connected(url):
        raise AssertionError(f"unexpected MCP connection to {url}")

    monkeypatch.setattr(cli_module, "MCPClient", fail_if_connected)

    exit_code = cli_module.main(
        [
            "shot",
            "apply",
            "--plan",
            str(plan_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-cli-dry",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert report["status"] == "dry_run"
    assert report["execute"] is False
    assert (tmp_path / "outputs" / "trace-cli-dry" / "manifest.json").exists()


def test_shot_apply_execute_initializes_mcp_client(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    plan_path = make_plan_file(tmp_path)
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)

    exit_code = cli_module.main(
        [
            "shot",
            "apply",
            "--plan",
            str(plan_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-cli-execute",
            "--execute",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    client = FakeMCPClient.instances[0]
    assert exit_code == 0
    assert client.url == "http://127.0.0.1:8586/mcp"
    assert client.initialized is True
    assert client.sent_initialized is True
    assert client.calls == [
        {
            "name": "load_toolset",
            "arguments": {"toolset_name": "recommended"},
        },
        {
            "name": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
        }
    ]
    assert report["tool_calls"][0] == {
        "tool": "load_toolset",
        "args": {"toolset_name": "recommended"},
        "result": {"returnValue": True},
        "error": None,
    }
    assert report["status"] == "executed"


def test_shot_rollback_defaults_to_dry_run_and_does_not_connect_mcp(
    tmp_path,
    monkeypatch,
    capsys,
):
    manifest_path = make_manifest_file(tmp_path)

    def fail_if_connected(url):
        raise AssertionError(f"unexpected MCP connection to {url}")

    monkeypatch.setattr(cli_module, "MCPClient", fail_if_connected)

    exit_code = cli_module.main(
        [
            "shot",
            "rollback",
            "--manifest",
            str(manifest_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-cli-rollback",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert report["status"] == "dry_run"
    assert report["execute"] is False
    assert report["operations"] == [
        {
            "kind": "delete_draft_asset",
            "tool": "toolset_registry.toolsets.core.asset.AssetTools.delete",
            "arguments": {
                "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"
            },
            "write_path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
        }
    ]


def test_shot_rollback_execute_initializes_mcp_client_and_deletes_assets(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    manifest_path = make_manifest_file(tmp_path)
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)

    exit_code = cli_module.main(
        [
            "shot",
            "rollback",
            "--manifest",
            str(manifest_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-cli-rollback-execute",
            "--execute",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    client = FakeMCPClient.instances[0]
    assert exit_code == 0
    assert client.initialized is True
    assert client.sent_initialized is True
    assert client.calls == [
        {
            "name": "load_toolset",
            "arguments": {"toolset_name": "recommended"},
        },
        {
            "name": "toolset_registry.toolsets.core.asset.AssetTools.delete",
            "arguments": {
                "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001"
            },
        },
    ]
    assert report["status"] == "executed"


def test_pyproject_registers_amara_local_cli():
    repo_root = next(
        parent
        for parent in Path(__file__).resolve().parents
        if (parent / "pyproject.toml").exists()
    )
    pyproject = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))

    assert pyproject["project"]["scripts"]["amara-local"] == "amara_local.cli:main"
