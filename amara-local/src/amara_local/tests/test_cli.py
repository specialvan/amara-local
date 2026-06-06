import base64
import hashlib
import json
from pathlib import Path
import tomllib

import pytest

import amara_local.cli as cli_module


def write_plan_with_technique_provenance(path):
    path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "skill_packs": [
                    {
                        "card_id": "tutorial/ink",
                        "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": "tutorial/ink",
                            "source": {
                                "path": "tutorials/ink.mp4",
                                "kind": "video",
                                "time_range": "00:12:40-00:14:05",
                            },
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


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


def make_escape_hatch_report(
    *,
    approval_request_path="outputs/v2-g11/trace/approval_request.json",
    approval_request_markdown_path="outputs/v2-g11/trace/approval_request.md",
    approval_request=None,
):
    blocker = (
        "Operation 'run_python' uses escape_hatch tool "
        "'execute_python_code' and cannot execute automatically"
    )
    approval_request = approval_request or make_approval_request(blocker)
    return {
        "status": "blocked",
        "execute": True,
        "operations": [
            {
                "kind": "run_python",
                "tool": "execute_python_code",
                "arguments": {"code": "print('unsafe')"},
            }
        ],
        "tool_calls": [],
        "blockers": [blocker],
        "approval_request": approval_request,
        "approval_request_path": approval_request_path,
        "approval_request_markdown_path": approval_request_markdown_path,
    }


def make_approval_request(blocker):
    request = {
        "request_type": "amara_local.dangerous_tool_approval_request",
        "request_id": "dangerous-tool:trace:abc123",
        "trace_id": "trace",
        "shot_id": "SHOT_AI_INK_IMPACT_001",
        "status": "pending_human_review",
        "execution_policy": "automatic_execute_blocked",
        "plan_hash": "sha256:plan",
        "blocked_operations": [
            {
                "index": 0,
                "kind": "run_python",
                "tool": "execute_python_code",
                "safety_class": "escape_hatch",
                "arguments_hash": "sha256:args",
                "operation_hash": "sha256:operation",
            }
        ],
        "blockers": [blocker],
        "required_review": ["dangerous_tool_approval"],
        "signature": {
            "status": "unsigned",
            "required_reviewer": "human_reviewer",
            "signable_payload_hash": "",
        },
    }
    signable_hash = stable_hash(
        {
            "trace_id": request["trace_id"],
            "shot_id": request["shot_id"],
            "plan_hash": request["plan_hash"],
            "blocked_operations": request["blocked_operations"],
            "blockers": request["blockers"],
        }
    )
    request["signature"]["signable_payload_hash"] = signable_hash
    request["request_id"] = (
        f"dangerous-tool:{request['trace_id']}:{signable_hash.removeprefix('sha256:')[:12]}"
    )
    return request


def stable_hash(payload):
    normalized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return f"sha256:{hashlib.sha256(normalized.encode('utf-8')).hexdigest()}"


def write_escape_hatch_report(path):
    approval_path = path.parent / "approval_request.json"
    approval_markdown_path = path.parent / "approval_request.md"
    report = make_escape_hatch_report(
        approval_request_path=str(approval_path),
        approval_request_markdown_path=str(approval_markdown_path),
    )
    approval_path.write_text(
        json.dumps(report["approval_request"]),
        encoding="utf-8",
    )
    approval_markdown_path.write_text(
        "# Dangerous Tool Approval Request\n",
        encoding="utf-8",
    )
    path.write_text(json.dumps(report), encoding="utf-8")


def write_dry_run_report(path, plan_path):
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = dry_run_manifest_path_for(path)
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "mode": "dry_run",
                "plan_path": str(plan_path),
                "writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(manifest_path),
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [
                    {
                        "kind": "ensure_folder",
                        "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                    }
                ],
                "tool_calls": [],
                "blockers": [],
                "manifest": {"mode": "dry_run"},
            }
        ),
        encoding="utf-8",
    )


def dry_run_manifest_path_for(path):
    if path.name == "report.json":
        return path.parent / "manifest.json"
    return path.with_name(f"{path.stem}.manifest.json")


def write_seed_comparison_passed(path):
    path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.v1_seed_comparison",
                "status": "passed",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "seed": 42117,
                "run_count": 2,
                "matching": {
                    "operation_plan": True,
                    "placements": True,
                },
                "runs": [
                    {
                        "run_index": 1,
                        "placement_hash": "sha256:placement",
                        "operation_plan_hash": "sha256:plan",
                        "placements": [],
                        "writes": [],
                        "operation_count": 1,
                    },
                    {
                        "run_index": 2,
                        "placement_hash": "sha256:placement",
                        "operation_plan_hash": "sha256:plan",
                        "placements": [],
                        "writes": [],
                        "operation_count": 1,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )


def write_structured_blocker_report(path, *, error="connection reset"):
    path.write_text(
        "\n".join(
            [
                "# Blocker",
                "",
                "Tool: toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                'Arguments: {"path": "/Game/AI_Drafts/Reports/SHOT"}',
                f"Error: {error}",
            ]
        ),
        encoding="utf-8",
    )


def write_safety_checklist_passed(path):
    path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.v1_safety_checklist",
                "status": "passed",
                "checks": {
                    "write_scope_assertions": True,
                    "protected_asset_guard": True,
                    "dry_run_default": True,
                    "local_embedding_default": True,
                    "no_hardcoded_secrets": True,
                    "local_mode_no_external_egress": True,
                },
            }
        ),
        encoding="utf-8",
    )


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


def test_context_collect_command_wraps_payload_as_side_channel_evidence(
    tmp_path,
    capsys,
):
    payload_path = tmp_path / "context_payload.json"
    payload_path.write_text(
        json.dumps({"symbol": "CreateNiagaraSystem", "deprecated": False}),
        encoding="utf-8",
    )
    output_path = tmp_path / "context" / "unreal_api.json"

    exit_code = cli_module.main(
        [
            "context",
            "collect",
            "--source",
            "unreal_api_mcp",
            "--query",
            "Niagara CreateNiagaraSystem signature",
            "--payload-json",
            str(payload_path),
            "--output",
            str(output_path),
            "--endpoint",
            "http://127.0.0.1:8765/mcp",
            "--captured-at",
            "2026-06-06T12:00:00Z",
        ]
    )

    evidence = json.loads(capsys.readouterr().out)
    written = json.loads(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert evidence == written
    assert evidence["source_id"] == "unreal_api_mcp"
    assert evidence["status"] == "available"
    assert evidence["operation_plan_dependency"] is False
    assert evidence["execute_path"] is False
    assert evidence["payload"] == {
        "symbol": "CreateNiagaraSystem",
        "deprecated": False,
    }


def test_context_collect_command_writes_blocker_when_payload_missing(
    tmp_path,
    capsys,
):
    output_path = tmp_path / "context" / "gdep_blocked.json"

    exit_code = cli_module.main(
        [
            "context",
            "collect",
            "--source",
            "gdep",
            "--query",
            "Niagara impact surface",
            "--output",
            str(output_path),
            "--captured-at",
            "2026-06-06T12:00:00Z",
        ]
    )

    evidence = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert evidence == json.loads(output_path.read_text(encoding="utf-8"))
    assert evidence["source_id"] == "gdep"
    assert evidence["status"] == "blocked"
    assert evidence["payload"] == {}
    assert evidence["blockers"] == [
        "gdep context payload is required when no live probe is configured"
    ]


def test_context_collect_command_can_probe_gdep_project_root(
    tmp_path,
    capsys,
):
    project_root = tmp_path / "UE58McpProbe"
    source_file = project_root / "Source" / "MoonAttack" / "InkImpact.cpp"
    source_file.parent.mkdir(parents=True)
    source_file.write_text(
        'LoadObject(nullptr, TEXT("/Game/AI_Drafts/Niagara/NS_InkImpact"));\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "context" / "gdep_project.json"

    exit_code = cli_module.main(
        [
            "context",
            "collect",
            "--source",
            "gdep",
            "--query",
            "Niagara impact surface",
            "--project-root",
            str(project_root),
            "--output",
            str(output_path),
            "--captured-at",
            "2026-06-06T12:00:00Z",
        ]
    )

    evidence = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert evidence == json.loads(output_path.read_text(encoding="utf-8"))
    assert evidence["source_id"] == "gdep"
    assert evidence["status"] == "available"
    assert evidence["endpoint"] == project_root.resolve().as_uri()
    assert evidence["payload"]["probe_method"] == "local_read_only_project_scan"
    assert evidence["payload"]["affected_modules"] == ["MoonAttack"]
    assert evidence["payload"]["asset_references"] == [
        "/Game/AI_Drafts/Niagara/NS_InkImpact"
    ]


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


def test_retrieve_command_can_write_matching_asset_records(tmp_path, capsys):
    catalog_path = make_catalog_file(tmp_path)
    output_path = tmp_path / "evidence" / "retrieval.json"

    exit_code = cli_module.main(
        [
            "retrieve",
            "--query",
            "hero spark",
            "--catalog",
            str(catalog_path),
            "--limit",
            "1",
            "--output",
            str(output_path),
        ]
    )

    records = json.loads(capsys.readouterr().out)
    written = json.loads(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert records == written
    assert written[0]["asset_path"] == "/Game/Study/HeroSpark"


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


def test_kb_query_command_can_write_technique_cards(
    tmp_path,
    monkeypatch,
    capsys,
):
    def fake_retrieve_techniques(
        query,
        *,
        store_db,
        limit,
        include_payload,
    ):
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
    output_path = tmp_path / "evidence" / "kb.json"

    exit_code = cli_module.main(
        [
            "kb",
            "query",
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--query",
            "ink burst",
            "--output",
            str(output_path),
        ]
    )

    cards = json.loads(capsys.readouterr().out)
    written = json.loads(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert cards == written
    assert written[0]["title"] == "Ink burst timing"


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
    safety_checklist_path = tmp_path / "safety_checklist.json"
    blocker_path.parent.mkdir()
    write_structured_blocker_report(blocker_path)
    write_safety_checklist_passed(safety_checklist_path)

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
            "--safety-checklist",
            str(safety_checklist_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert summary["output_path"] == str(output_path)
    assert summary["overall_status"] == "not_ready"
    assert summary["gate_statuses"]["G6 Quality"] == "pass"
    assert summary["gate_statuses"]["G8 Resilience"] == "pass"
    assert "| G8 Resilience | pass |" in output_path.read_text(encoding="utf-8")


def test_acceptance_pack_command_accepts_plan_evidence_for_g4(tmp_path, capsys):
    output_path = tmp_path / "V1-acceptance-pack.md"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)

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
            "--kb-query",
            str(kb_path),
            "--plan",
            str(plan_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    markdown = output_path.read_text(encoding="utf-8")

    assert exit_code == 0
    assert summary["gate_statuses"]["G4 Knowledge"] == "pass"
    assert str(kb_path) in markdown
    assert str(plan_path) in markdown


def test_acceptance_pack_command_accepts_dry_run_report_for_g2(tmp_path, capsys):
    output_path = tmp_path / "V1-acceptance-pack.md"
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    thumbnail_path = retrieval_path.parent / "thumbs" / "chair.png"
    thumbnail_path.parent.mkdir(parents=True, exist_ok=True)
    thumbnail_path.write_bytes(b"png")
    retrieval_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_Chair",
                    "reason": "visual signal matched old, wooden, chair",
                    "score_breakdown": {
                        "manual": [],
                        "visual": ["old", "wooden", "chair"],
                        "text": [],
                    },
                    "thumbnail_path": "thumbs/chair.png",
                    "bounds": {"x": 80, "y": 80, "z": 120},
                }
            ]
        ),
        encoding="utf-8",
    )
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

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
            "--manifest",
            str(manifest_path),
            "--screenshot",
            str(screenshot_path),
            "--blocker-report",
            str(blocker_path),
            "--retrieval-demo",
            str(retrieval_path),
            "--kb-query",
            str(kb_path),
            "--plan",
            str(plan_path),
            "--dry-run-report",
            str(dry_run_report_path),
            "--seed-comparison",
            str(seed_path),
            "--safety-checklist",
            str(safety_checklist_path),
            "--live-execution",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    markdown = output_path.read_text(encoding="utf-8")

    assert exit_code == 0
    assert summary["gate_statuses"]["G2 Evidence"] == "pass"
    assert summary["overall_status"] == "ready"
    assert str(dry_run_report_path) in markdown


def test_acceptance_pack_can_write_summary_and_fail_when_not_ready(
    tmp_path,
    capsys,
):
    output_path = tmp_path / "V1-acceptance-pack.md"
    summary_path = tmp_path / "V1-acceptance-summary.json"

    exit_code = cli_module.main(
        [
            "acceptance",
            "pack",
            "--output",
            str(output_path),
            "--summary-output",
            str(summary_path),
            "--pytest-result",
            "110 passed",
            "--coverage-result",
            "TOTAL 94%",
            "--fail-on-not-ready",
        ]
    )

    stdout_summary = json.loads(capsys.readouterr().out)
    file_summary = json.loads(summary_path.read_text(encoding="utf-8"))

    assert exit_code == 1
    assert stdout_summary == file_summary
    assert file_summary["summary_output_path"] == str(summary_path)
    assert file_summary["overall_status"] == "not_ready"
    assert file_summary["gate_statuses"]["G5 End-to-end"] == "not_passed"
    assert "live UE execution evidence is required" in file_summary["gate_gaps"]["G5 End-to-end"]
    assert output_path.exists()


def test_acceptance_pack_can_discover_v1_evidence_root(
    tmp_path,
    capsys,
):
    evidence_root = tmp_path / "amara-live-g5"
    trace_root = evidence_root / "live-g5-exec-20260606"
    screenshot_path = trace_root / "screenshots" / "shot-001.png"
    manifest_path = trace_root / "manifest.json"
    blocker_path = evidence_root / "blockers" / "blocker-missing-tool-20260606.md"
    retrieval_path = evidence_root / "retrieval_demo_live_g5_20260606.json"
    kb_path = evidence_root / "kb_query_live_g5_20260606.json"
    plan_path = trace_root / "plan.json"
    dry_run_report_path = evidence_root / "dry-run-20260606" / "report.json"
    seed_path = evidence_root / "seed_compare_live_g5_20260606.json"
    safety_checklist_path = evidence_root / "safety_checklist_live_g5_20260606.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir(parents=True)
    screenshot_path.write_bytes(b"png")
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-g5-exec-20260606",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    write_structured_blocker_report(blocker_path, error="missing optional tool")
    thumbnail_path = retrieval_path.parent / "thumbs" / "chair.png"
    thumbnail_path.parent.mkdir(parents=True, exist_ok=True)
    thumbnail_path.write_bytes(b"png")
    retrieval_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_Chair",
                    "reason": "visual signal matched old, wooden, chair",
                    "score_breakdown": {
                        "manual": [],
                        "visual": ["old", "wooden", "chair"],
                        "text": [],
                    },
                    "thumbnail_path": "thumbs/chair.png",
                    "bounds": {"x": 80, "y": 80, "z": 120},
                }
            ]
        ),
        encoding="utf-8",
    )
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    pack_path = tmp_path / "V1-acceptance-pack.md"
    summary_path = tmp_path / "V1-acceptance-summary.json"

    exit_code = cli_module.main(
        [
            "acceptance",
            "pack",
            "--output",
            str(pack_path),
            "--summary-output",
            str(summary_path),
            "--evidence-root",
            str(evidence_root),
            "--pytest-result",
            "193 passed",
            "--coverage-result",
            "TOTAL 94%",
            "--live-execution",
            "--fail-on-not-ready",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    written_summary = json.loads(summary_path.read_text(encoding="utf-8"))
    markdown = pack_path.read_text(encoding="utf-8")

    assert exit_code == 0
    assert summary == written_summary
    assert summary["overall_status"] == "ready"
    assert all(status == "pass" for status in summary["gate_statuses"].values())
    assert str(manifest_path) in markdown
    assert str(screenshot_path) in markdown
    assert str(plan_path) in markdown
    assert str(dry_run_report_path) in markdown
    assert str(seed_path) in markdown
    assert str(safety_checklist_path) in markdown
    assert summary["discovered_evidence"]["plan_path"] == str(plan_path)
    assert summary["discovered_evidence"]["dry_run_report_path"] == str(
        dry_run_report_path
    )
    assert summary["discovered_evidence"]["safety_checklist_path"] == str(
        safety_checklist_path
    )


def test_acceptance_seed_compare_command_writes_reproducibility_evidence(
    tmp_path,
    capsys,
):
    shot_spec_path = make_shot_spec_file(
        tmp_path,
        placements=[
            {
                "asset_query": "ink shard",
                "relation": "circle scatter around",
                "target": "hero",
                "spacing_cm": 120.0,
                "count": 3,
                "snap": "floor",
            }
        ],
    )
    output_path = tmp_path / "evidence" / "seed_compare.json"

    exit_code = cli_module.main(
        [
            "acceptance",
            "seed-compare",
            "--shot-spec",
            str(shot_spec_path),
            "--output",
            str(output_path),
            "--anchor",
            "10,20,30",
            "--seed",
            "42117",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    evidence = json.loads(output_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert summary == {
        "output_path": str(output_path),
        "status": "passed",
        "seed": 42117,
        "run_count": 2,
        "operation_plan_match": True,
        "placement_match": True,
    }
    assert evidence["evidence_type"] == "amara_local.v1_seed_comparison"
    assert evidence["status"] == "passed"
    assert evidence["shot_id"] == "SHOT_AI_INK_IMPACT_001"
    assert evidence["anchor"] == {"x": 10.0, "y": 20.0, "z": 30.0}
    assert evidence["matching"] == {
        "operation_plan": True,
        "placements": True,
    }
    assert len(evidence["runs"]) == 2
    assert evidence["runs"][0]["operation_plan_hash"] == (
        evidence["runs"][1]["operation_plan_hash"]
    )
    assert evidence["runs"][0]["placements"] == evidence["runs"][1]["placements"]


def test_acceptance_v2_readiness_command_writes_gate_summary(tmp_path, capsys):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary == {
        "output_path": str(output_path),
        "overall_status": "ready",
        "enabled_backend_ids": [],
        "gate_statuses": {
            "G9 Backend Inventory": "pass",
            "G10 Backend Parity": "pass",
            "G11 Escape Hatch Control": "pass",
        },
        "gate_gaps": {
            "G9 Backend Inventory": "",
            "G10 Backend Parity": "",
            "G11 Escape Hatch Control": "",
        },
        "r3_evidence": {
            "planner_evidence_count": 0,
            "skill_pack_count": 0,
            "context_ref_count": 0,
            "context_evidence_count": 0,
            "available_context_count": 0,
            "blocked_context_count": 0,
            "blocked_context_sources": [],
            "context_blockers": [],
            "operation_plan_dependency_sources": [],
            "execute_path_sources": [],
        },
    }
    markdown = output_path.read_text(encoding="utf-8")
    assert "# amara_local V2 Readiness Pack" in markdown
    assert "| G10 Backend Parity | pass |" in markdown


def test_acceptance_v2_readiness_command_accepts_backend_risk_register(
    tmp_path,
    capsys,
):
    from amara_local.backends.risk_registry import build_backend_risk_register

    output_path = tmp_path / "V2-readiness-pack.md"
    risk_path = tmp_path / "backend-risk-register.json"
    risk_path.write_text(
        json.dumps(build_backend_risk_register()),
        encoding="utf-8",
    )

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--risk-register",
            str(risk_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["risk_evidence"] == {
        "risk_register_count": 1,
        "risk_only_backend_ids": ["strayspark", "ue-mcp"],
        "invalid_risk_register_gaps": [],
    }
    assert "## V2 Backend Risk Register" in output_path.read_text(
        encoding="utf-8"
    )


def test_acceptance_v2_readiness_command_marks_invalid_risk_register_not_ready(
    tmp_path,
    capsys,
):
    from amara_local.backends.risk_registry import build_backend_risk_register

    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    risk_path = tmp_path / "backend-risk-register-invalid.json"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["license"]["allowed_for_code_dependency"] = True
    risk_path.write_text(json.dumps(risk_register), encoding="utf-8")
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--enabled-backend",
            "official_ue58_mcp",
            "--risk-register",
            str(risk_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["gate_statuses"]["G9 Backend Inventory"] == "partial"
    assert summary["gate_gaps"]["G9 Backend Inventory"] == (
        "risk register invalid: strayspark risk_only entry allows code dependency"
    )
    assert summary["risk_evidence"]["invalid_risk_register_gaps"] == [
        "strayspark risk_only entry allows code dependency"
    ]


def test_acceptance_v2_readiness_command_blocks_builtin_risk_only_backend(
    tmp_path,
    capsys,
):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--enabled-backend",
            "official_ue58_mcp",
            "--enabled-backend",
            "strayspark",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["gate_statuses"]["G9 Backend Inventory"] == "partial"
    assert "strayspark is risk_only and cannot be enabled" in (
        summary["gate_gaps"]["G9 Backend Inventory"]
    )


def test_acceptance_v2_readiness_command_reports_context_policy_gap(
    tmp_path,
    capsys,
):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    context_path = tmp_path / "context" / "unsafe_context.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    context_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    context_path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.context_evidence",
                "source_id": "unreal_api_mcp",
                "status": "available",
                "operation_plan_dependency": True,
                "execute_path": True,
                "payload": {"symbol": "CreateNiagaraSystem"},
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--context-evidence",
            str(context_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["policy_gaps"] == [
        "context evidence entered OperationPlan dependency: unreal_api_mcp",
        "context evidence entered execute path: unreal_api_mcp",
    ]
    assert summary["r3_evidence"]["operation_plan_dependency_sources"] == [
        "unreal_api_mcp"
    ]
    assert summary["r3_evidence"]["execute_path_sources"] == ["unreal_api_mcp"]
    assert "## Policy Gaps" in output_path.read_text(encoding="utf-8")


def test_acceptance_v2_readiness_command_reports_blocked_context_policy_gap(
    tmp_path,
    capsys,
):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    context_path = tmp_path / "context" / "blocked_context.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    context_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    context_path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.context_evidence",
                "source_id": "unreal_api_mcp",
                "status": "blocked",
                "operation_plan_dependency": False,
                "execute_path": False,
                "payload": {},
                "blockers": ["unreal_api_mcp endpoint unreachable"],
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--context-evidence",
            str(context_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["policy_gaps"] == [
        "context evidence blocked: unreal_api_mcp: unreal_api_mcp endpoint unreachable"
    ]
    assert summary["r3_evidence"]["blocked_context_sources"] == ["unreal_api_mcp"]


def test_acceptance_v2_readiness_command_reports_skill_pack_policy_gap(
    tmp_path,
    capsys,
):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    planner_path = tmp_path / "r3" / "plan.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True, exist_ok=True)
    planner_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    planner_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "skill_packs": [
                    {
                        "pack_id": "study.video.Ink_Burst.abc123",
                        "card_id": "video/Ink_Burst/abc123",
                        "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                        "provenance": {
                            "kind": "local.note",
                            "card_id": "video/Ink_Burst/abc123",
                        },
                    }
                ],
                "context_refs": [],
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--planner-evidence",
            str(planner_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["policy_gaps"] == [
        "skill pack missing Study provenance: video/Ink_Burst/abc123",
        "skill pack lacks template mapping: video/Ink_Burst/abc123",
        "skill pack lacks backend capability mapping: video/Ink_Burst/abc123",
    ]
    assert summary["r3_evidence"]["skill_pack_policy_gaps"] == [
        "skill pack missing Study provenance: video/Ink_Burst/abc123",
        "skill pack lacks template mapping: video/Ink_Burst/abc123",
        "skill pack lacks backend capability mapping: video/Ink_Burst/abc123",
    ]
    assert "skill pack lacks backend capability mapping: video/Ink_Burst/abc123" in (
        output_path.read_text(encoding="utf-8")
    )


def test_acceptance_v2_readiness_command_reports_unlinked_skill_pack_gap(
    tmp_path,
    capsys,
):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    planner_path = tmp_path / "r3" / "plan.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True, exist_ok=True)
    planner_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    planner_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.other@tutorial_04#00:01:00"],
                "skill_packs": [
                    {
                        "pack_id": "study.video.Ink_Burst.abc123",
                        "card_id": "video/Ink_Burst/abc123",
                        "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                        "template_candidates": ["niagara.ink_impact"],
                        "backend_capabilities": ["niagara"],
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": "video/Ink_Burst/abc123",
                        },
                    }
                ],
                "context_refs": [],
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--planner-evidence",
            str(planner_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["policy_gaps"] == [
        "skill pack technique_ref missing from OperationPlan technique_refs: video/Ink_Burst/abc123: fx.ink_burst@tutorial_03#00:12:40"
    ]
    assert summary["r3_evidence"]["skill_pack_policy_gaps"] == [
        "skill pack technique_ref missing from OperationPlan technique_refs: video/Ink_Burst/abc123: fx.ink_burst@tutorial_03#00:12:40"
    ]
    assert "skill pack technique_ref missing from OperationPlan technique_refs" in (
        output_path.read_text(encoding="utf-8")
    )


def test_acceptance_v2_readiness_command_reports_context_ref_policy_gap(
    tmp_path,
    capsys,
):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    planner_path = tmp_path / "r3" / "plan.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True, exist_ok=True)
    planner_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    planner_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "skill_packs": [
                    {
                        "pack_id": "study.video.Ink_Burst.abc123",
                        "card_id": "video/Ink_Burst/abc123",
                        "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                        "template_candidates": ["niagara.ink_impact"],
                        "backend_capabilities": ["niagara"],
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": "video/Ink_Burst/abc123",
                        },
                    }
                ],
                "context_refs": [
                    {
                        "source_id": "unreal_api_mcp",
                        "status": "available",
                        "evidence_path": "outputs/context/unreal_api.json",
                        "blockers": [],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--planner-evidence",
            str(planner_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["policy_gaps"] == [
        "context ref missing evidence: unreal_api_mcp"
    ]
    assert summary["r3_evidence"]["context_ref_policy_gaps"] == [
        "context ref missing evidence: unreal_api_mcp"
    ]
    assert "context ref missing evidence: unreal_api_mcp" in (
        output_path.read_text(encoding="utf-8")
    )


def test_acceptance_v2_readiness_command_reports_context_ref_path_mismatch(
    tmp_path,
    capsys,
):
    inventory_path = tmp_path / "mcp-backends" / "official" / "inventory.json"
    parity_path = tmp_path / "reports" / "official-parity.json"
    escape_path = tmp_path / "reports" / "escape-hatch.json"
    planner_path = tmp_path / "r3" / "plan.json"
    context_path = tmp_path / "r3" / "context.json"
    output_path = tmp_path / "V2-readiness-pack.md"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True, exist_ok=True)
    planner_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    planner_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "skill_packs": [
                    {
                        "pack_id": "study.video.Ink_Burst.abc123",
                        "card_id": "video/Ink_Burst/abc123",
                        "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                        "template_candidates": ["niagara.ink_impact"],
                        "backend_capabilities": ["niagara"],
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": "video/Ink_Burst/abc123",
                        },
                    }
                ],
                "context_refs": [
                    {
                        "source_id": "unreal_api_mcp",
                        "status": "available",
                        "evidence_path": "outputs/context/stale_unreal_api.json",
                        "blockers": [],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    context_path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.context_evidence",
                "source_id": "unreal_api_mcp",
                "status": "available",
                "operation_plan_dependency": False,
                "execute_path": False,
                "payload": {"symbol": "CreateNiagaraSystem"},
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(output_path),
            "--backend-inventory",
            str(inventory_path),
            "--backend-parity-report",
            str(parity_path),
            "--escape-hatch-report",
            str(escape_path),
            "--planner-evidence",
            str(planner_path),
            "--context-evidence",
            str(context_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["policy_gaps"] == [
        "context ref evidence path not supplied: unreal_api_mcp: outputs/context/stale_unreal_api.json"
    ]
    assert summary["r3_evidence"]["context_ref_policy_gaps"] == [
        "context ref evidence path not supplied: unreal_api_mcp: outputs/context/stale_unreal_api.json"
    ]
    assert "context ref evidence path not supplied: unreal_api_mcp" in (
        output_path.read_text(encoding="utf-8")
    )


def test_acceptance_v2_readiness_command_can_discover_outputs_evidence(
    tmp_path,
    capsys,
):
    from amara_local.backends.risk_registry import build_backend_risk_register

    output_root = tmp_path / "outputs"
    inventory_path = output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    risk_register_path = output_root / "mcp-backends" / "risk-register.json"
    parity_path = output_root / "v2-g10" / "trace-official" / "report.json"
    escape_path = output_root / "v2-g11" / "trace-escape" / "report.json"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    risk_register_path.write_text(
        json.dumps(
            build_backend_risk_register(captured_at="2026-06-06T18:00:00Z")
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)
    planner_path = output_root / "v2-r3-planner" / "ink_impact_operation_plan.json"
    context_path = output_root / "v2-r3-context" / "unreal_api_context_evidence.json"
    planner_path.parent.mkdir(parents=True)
    context_path.parent.mkdir(parents=True)
    planner_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "skill_packs": [
                    {
                        "pack_id": "study.video.Ink_Burst.abc123",
                        "card_id": "video/Ink_Burst/abc123",
                        "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                        "template_candidates": ["niagara.ink_impact"],
                        "backend_capabilities": ["niagara"],
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": "video/Ink_Burst/abc123",
                        },
                    }
                ],
                "context_refs": [
                    {
                        "source_id": "unreal_api_mcp",
                        "status": "available",
                        "blockers": [],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    context_path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.context_evidence",
                "source_id": "unreal_api_mcp",
                "status": "available",
                "operation_plan_dependency": False,
                "execute_path": False,
                "payload": {"symbol": "CreateNiagaraSystem"},
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    pack_path = tmp_path / "V2-readiness-pack.md"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(pack_path),
            "--evidence-root",
            str(output_root),
            "--planner-evidence",
            str(planner_path),
            "--context-evidence",
            str(context_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "ready"
    assert summary["discovered_evidence"] == {
        "backend_inventory_paths": [str(inventory_path)],
        "backend_parity_report_path": str(parity_path),
        "escape_hatch_report_path": str(escape_path),
        "planner_evidence_paths": [str(planner_path)],
        "context_evidence_paths": [str(context_path)],
        "risk_register_paths": [str(risk_register_path)],
    }
    assert summary["r3_evidence"]["planner_evidence_count"] == 1
    assert summary["r3_evidence"]["skill_pack_count"] == 1
    assert summary["r3_evidence"]["context_evidence_count"] == 1
    assert summary["r3_evidence"]["available_context_count"] == 1
    assert summary["risk_evidence"] == {
        "risk_register_count": 1,
        "risk_only_backend_ids": ["strayspark", "ue-mcp"],
        "invalid_risk_register_gaps": [],
    }


def test_acceptance_v2_readiness_can_filter_to_enabled_backend(
    tmp_path,
    capsys,
):
    output_root = tmp_path / "outputs"
    official_path = output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    vibeue_path = output_root / "mcp-backends" / "vibeue" / "inventory.json"
    parity_path = output_root / "v2-g10" / "trace-official" / "report.json"
    escape_path = output_root / "v2-g11" / "trace-escape" / "report.json"
    official_path.parent.mkdir(parents=True)
    vibeue_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True)
    official_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    vibeue_path.write_text(
        json.dumps(
            {
                "backend_id": "vibeue",
                "evidence_grade": "E0_UNVERIFIED",
                "safety": {
                    "classifies_read_write": False,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "blocked", "blockers": ["unreachable"]},
                "tool_safety_counts": {},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)
    pack_path = tmp_path / "V2-readiness-pack.md"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(pack_path),
            "--evidence-root",
            str(output_root),
            "--enabled-backend",
            "official_ue58_mcp",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    markdown = pack_path.read_text(encoding="utf-8")
    assert exit_code == 0
    assert summary["overall_status"] == "ready"
    assert summary["enabled_backend_ids"] == ["official_ue58_mcp"]
    assert summary["gate_statuses"]["G9 Backend Inventory"] == "pass"
    assert "vibeue lacks E3" not in markdown


def test_acceptance_v2_readiness_reports_missing_enabled_backend_inventory(
    tmp_path,
    capsys,
):
    output_root = tmp_path / "outputs"
    official_path = output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    parity_path = output_root / "v2-g10" / "trace-official" / "report.json"
    escape_path = output_root / "v2-g11" / "trace-escape" / "report.json"
    official_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True)
    official_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)
    pack_path = tmp_path / "V2-readiness-pack.md"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(pack_path),
            "--evidence-root",
            str(output_root),
            "--enabled-backend",
            "official_ue58_mcp",
            "--enabled-backend",
            "vibeue",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    markdown = pack_path.read_text(encoding="utf-8")
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["enabled_backend_ids"] == ["official_ue58_mcp", "vibeue"]
    assert summary["gate_statuses"]["G9 Backend Inventory"] == "partial"
    assert "| G9 Backend Inventory | partial |" in markdown
    assert "vibeue inventory file is missing" in markdown
    assert "<missing:vibeue>" in markdown


def test_acceptance_v2_readiness_can_fail_process_when_not_ready(
    tmp_path,
    capsys,
):
    output_root = tmp_path / "outputs"
    official_path = output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    parity_path = output_root / "v2-g10" / "trace-official" / "report.json"
    escape_path = output_root / "v2-g11" / "trace-escape" / "report.json"
    official_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True)
    official_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)
    pack_path = tmp_path / "V2-readiness-pack.md"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(pack_path),
            "--evidence-root",
            str(output_root),
            "--enabled-backend",
            "official_ue58_mcp",
            "--enabled-backend",
            "vibeue",
            "--fail-on-not-ready",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert summary["overall_status"] == "not_ready"
    assert summary["gate_statuses"]["G9 Backend Inventory"] == "partial"
    assert "vibeue inventory file is missing" in summary["gate_gaps"]["G9 Backend Inventory"]
    assert pack_path.exists()


def test_acceptance_v2_readiness_writes_summary_output_before_ci_failure(
    tmp_path,
    capsys,
):
    output_root = tmp_path / "outputs"
    official_path = output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    parity_path = output_root / "v2-g10" / "trace-official" / "report.json"
    escape_path = output_root / "v2-g11" / "trace-escape" / "report.json"
    official_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True)
    official_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)
    pack_path = tmp_path / "V2-readiness-pack.md"
    summary_path = tmp_path / "V2-readiness-summary.json"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(pack_path),
            "--summary-output",
            str(summary_path),
            "--evidence-root",
            str(output_root),
            "--enabled-backend",
            "official_ue58_mcp",
            "--enabled-backend",
            "vibeue",
            "--fail-on-not-ready",
        ]
    )

    stdout_summary = json.loads(capsys.readouterr().out)
    file_summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert exit_code == 1
    assert stdout_summary == file_summary
    assert file_summary["summary_output_path"] == str(summary_path)
    assert file_summary["overall_status"] == "not_ready"
    assert "vibeue inventory file is missing" in file_summary["gate_gaps"]["G9 Backend Inventory"]
    assert pack_path.exists()


def test_acceptance_v2_readiness_surfaces_enabled_backend_probe_blockers(
    tmp_path,
    capsys,
):
    output_root = tmp_path / "outputs"
    official_path = output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    vibeue_path = output_root / "mcp-backends" / "vibeue" / "inventory.json"
    parity_path = output_root / "v2-g10" / "trace-official" / "report.json"
    escape_path = output_root / "v2-g11" / "trace-escape" / "report.json"
    official_path.parent.mkdir(parents=True)
    vibeue_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True)
    official_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    vibeue_path.write_text(
        json.dumps(
            {
                "backend_id": "vibeue",
                "evidence_grade": "E0_UNVERIFIED",
                "safety": {
                    "classifies_read_write": False,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {
                    "status": "blocked",
                    "blockers": ["vibeue endpoint unreachable: 127.0.0.1:8088"],
                },
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)
    pack_path = tmp_path / "V2-readiness-pack.md"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(pack_path),
            "--evidence-root",
            str(output_root),
            "--enabled-backend",
            "official_ue58_mcp",
            "--enabled-backend",
            "vibeue",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    markdown = pack_path.read_text(encoding="utf-8")
    assert exit_code == 0
    assert summary["overall_status"] == "not_ready"
    assert summary["gate_statuses"]["G9 Backend Inventory"] == "partial"
    assert (
        "vibeue probe blockers: vibeue endpoint unreachable: 127.0.0.1:8088"
        in summary["gate_gaps"]["G9 Backend Inventory"]
    )
    assert "vibeue probe blockers: vibeue endpoint unreachable: 127.0.0.1:8088" in markdown


def test_acceptance_v2_readiness_accepts_r3_planner_and_context_evidence(
    tmp_path,
    capsys,
):
    output_root = tmp_path / "outputs"
    inventory_path = output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json"
    parity_path = output_root / "v2-g10" / "trace-official" / "report.json"
    escape_path = output_root / "v2-g11" / "trace-escape" / "report.json"
    plan_path = tmp_path / "r3" / "plan.json"
    context_path = tmp_path / "r3" / "context.json"
    inventory_path.parent.mkdir(parents=True)
    parity_path.parent.mkdir(parents=True)
    escape_path.parent.mkdir(parents=True)
    plan_path.parent.mkdir(parents=True)
    inventory_path.write_text(
        json.dumps(
            {
                "backend_id": "official_ue58_mcp",
                "evidence_grade": "E3_READ_ONLY_PROBE",
                "safety": {
                    "classifies_read_write": True,
                    "escape_hatches": ["execute_python"],
                },
                "probe": {"status": "read_only_passed", "blockers": []},
                "tool_safety_counts": {"unknown": 0},
            }
        ),
        encoding="utf-8",
    )
    parity_path.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_escape_hatch_report(escape_path)
    plan_path.write_text(
        json.dumps(
            {
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "skill_packs": [
                    {
                        "pack_id": "study.video.Ink_Burst.abc123",
                        "card_id": "video/Ink_Burst/abc123",
                        "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                        "template_candidates": ["niagara.ink_impact"],
                        "backend_capabilities": ["niagara"],
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": "video/Ink_Burst/abc123",
                        },
                    }
                ],
                "context_refs": [
                    {
                        "source_id": "unreal_api_mcp",
                        "status": "available",
                        "blockers": [],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    context_path.write_text(
        json.dumps(
            {
                "source_id": "unreal_api_mcp",
                "status": "available",
                "operation_plan_dependency": False,
                "execute_path": False,
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    pack_path = tmp_path / "V2-readiness-pack.md"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-readiness",
            "--output",
            str(pack_path),
            "--evidence-root",
            str(output_root),
            "--enabled-backend",
            "official_ue58_mcp",
            "--planner-evidence",
            str(plan_path),
            "--context-evidence",
            str(context_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["overall_status"] == "ready"
    assert summary["r3_evidence"] == {
        "planner_evidence_count": 1,
        "skill_pack_count": 1,
        "context_ref_count": 1,
        "context_evidence_count": 1,
        "available_context_count": 1,
        "blocked_context_count": 0,
        "blocked_context_sources": [],
        "context_blockers": [],
        "operation_plan_dependency_sources": [],
        "execute_path_sources": [],
    }
    markdown = pack_path.read_text(encoding="utf-8")
    assert "## R3 Planner Evidence" in markdown
    assert "video/Ink_Burst/abc123" in markdown


def test_acceptance_v2_escape_hatch_probe_writes_blocked_report(tmp_path, capsys):
    output_root = tmp_path / "outputs" / "v2-g11-escape-hatch"

    exit_code = cli_module.main(
        [
            "acceptance",
            "v2-escape-hatch-probe",
            "--output-root",
            str(output_root),
            "--trace-id",
            "trace-g11",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    report_path = output_root / "trace-g11" / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert summary == {
        "trace_id": "trace-g11",
        "status": "blocked",
        "report_path": str(report_path),
        "blocker_path": str(output_root / "blockers" / "trace-g11.md"),
        "approval_request_path": str(
            output_root / "trace-g11" / "approval_request.json"
        ),
        "blockers": [
            "Operation 'run_python_escape_hatch_probe' uses escape_hatch tool "
            "'execute_python_code' and cannot execute automatically"
        ],
    }
    assert report["execute"] is True
    assert report["tool_calls"] == []
    assert report["operations"][0]["tool"] == "execute_python_code"
    assert report["approval_request"]["signature"]["status"] == "unsigned"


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
                "title": "Ink burst timing",
                "score": 8.5,
                "matched_fields": ["technique_tags", "maps_to_templates"],
                "source": {
                    "path": "private/tutorial_03.mp4",
                    "time_range": "00:12:40-00:14:05",
                },
                "tools": ["UE5", "Niagara"],
                "technique_tags": ["video.phase_v1", "fx.ink_burst"],
                "maps_to_templates": ["niagara.ink_impact"],
                "executable_confidence": "mid",
                "review_status": "curated",
                "embedding_ref": "vec://study/local-hash/video/Ink_Burst/abc123",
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
    assert plan["skill_packs"] == [
        {
            "pack_id": "study.video.Ink_Burst.abc123",
            "load_mode": "lazy_retrieved",
            "loader": "study.query_cards",
            "retrieval_query": "ink burst",
            "card_id": "video/Ink_Burst/abc123",
            "title": "Ink burst timing",
            "technique_ref": "fx.ink_burst@tutorial_03#00:12:40-00:14:05",
            "technique_tags": ["video.phase_v1", "fx.ink_burst"],
            "template_candidates": ["niagara.ink_impact"],
            "backend_capabilities": ["niagara"],
            "backend_candidates": ["official_ue58_mcp", "vibeue"],
            "tools": ["UE5", "Niagara"],
            "executable_confidence": "mid",
            "retrieval": {
                "score": 8.5,
                "matched_fields": ["technique_tags", "maps_to_templates"],
            },
            "provenance": {
                "kind": "study.technique_card",
                "card_id": "video/Ink_Burst/abc123",
                "source": {
                    "path": "private/tutorial_03.mp4",
                    "time_range": "00:12:40-00:14:05",
                },
                "technique_ref": "fx.ink_burst@tutorial_03#00:12:40-00:14:05",
                "review_status": "curated",
                "embedding_ref": "vec://study/local-hash/video/Ink_Burst/abc123",
            },
        }
    ]
    assert calls == [
        {
            "query": "ink burst",
            "store_db": store_db,
            "limit": 2,
            "include_payload": True,
        }
    ]


def test_shot_plan_can_attach_context_evidence_refs(tmp_path, capsys):
    context_path = tmp_path / "context" / "unreal_api.json"
    context_path.parent.mkdir()
    context_path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.context_evidence",
                "source_id": "unreal_api_mcp",
                "status": "available",
                "query": "Niagara CreateNiagaraSystem signature",
                "purpose": "UE API signatures and deprecation checks",
                "endpoint": "http://127.0.0.1:8765/mcp",
                "operation_plan_dependency": False,
                "execute_path": False,
                "blockers": [],
                "payload": {"large": "api-doc"},
                "license": {
                    "name": "PolyForm Noncommercial",
                    "commercial_use": "not_allowed_without_license_review",
                },
            }
        ),
        encoding="utf-8",
    )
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
            "0,0,0",
            "--context-evidence",
            str(context_path),
        ]
    )

    plan = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert plan["context_refs"] == [
        {
            "source_id": "unreal_api_mcp",
            "status": "available",
            "query": "Niagara CreateNiagaraSystem signature",
            "purpose": "UE API signatures and deprecation checks",
            "evidence_path": str(context_path),
            "endpoint": "http://127.0.0.1:8765/mcp",
            "license": {
                "name": "PolyForm Noncommercial",
                "commercial_use": "not_allowed_without_license_review",
            },
            "blockers": [],
        }
    ]
    assert "payload" not in plan["context_refs"][0]
    assert all("context" not in operation["kind"] for operation in plan["operations"])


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


def test_backend_inventory_command_writes_vibeue_blocked_preflight(
    tmp_path,
    monkeypatch,
    capsys,
):
    def fake_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": False,
            "error": "connection refused",
        }

    monkeypatch.setattr(cli_module, "probe_tcp_endpoint", fake_probe)
    output_path = tmp_path / "mcp-backends" / "vibeue" / "inventory.json"
    probe_path = tmp_path / "mcp-backends" / "vibeue" / "read_only_probe.json"

    exit_code = cli_module.main(
        [
            "backend",
            "inventory",
            "--backend",
            "vibeue",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
            "--mcp-url",
            "http://127.0.0.1:8088/mcp",
            "--uproject",
            "D:/copy/AmaraReview.uproject",
            "--ue-version",
            "5.8",
            "--project-is-copy",
            "--captured-at",
            "2026-06-06T12:00:00Z",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    probe = json.loads(probe_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert summary == {
        "backend_id": "vibeue",
        "inventory_path": str(output_path),
        "probe_path": str(probe_path),
        "probe_status": "blocked",
        "mcp_tools": 0,
        "evidence_grade": "E0_UNVERIFIED",
    }
    assert inventory["probe"]["blockers"] == [
        "vibeue endpoint unreachable: 127.0.0.1:8088"
    ]
    assert probe["network_probe"]["reachable"] is False


def test_backend_risk_register_command_writes_default_license_exclusions(
    tmp_path,
    capsys,
):
    output_path = tmp_path / "mcp-backends" / "risk-register.json"

    exit_code = cli_module.main(
        [
            "backend",
            "risk-register",
            "--output",
            str(output_path),
            "--captured-at",
            "2026-06-06T18:00:00Z",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    register = json.loads(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert summary == {
        "register_path": str(output_path),
        "risk_only_backend_ids": ["strayspark", "ue-mcp"],
        "invalid_entries": [],
    }
    assert register["register_type"] == "amara_local.backend_risk_register"
    assert register["captured_at"] == "2026-06-06T18:00:00Z"
    assert [entry["status"] for entry in register["entries"]] == [
        "risk_only",
        "risk_only",
    ]


def test_backend_inventory_command_promotes_vibeue_with_protocol_probe_fixture(
    tmp_path,
    monkeypatch,
    capsys,
):
    def fake_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    monkeypatch.setattr(cli_module, "probe_tcp_endpoint", fake_probe)
    manifest_path = tmp_path / "vibeue_read_only_manifest.json"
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
    fixture_path = tmp_path / "vibeue_protocol_probe_fixture.json"
    fixture_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "tools": [
                    {"name": "manage_asset.search", "safety_class": "read_only"},
                    {"name": "read_logs", "safety_class": "read_only"},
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
                        "result_summary": "2 warnings",
                    },
                ],
                "observed_features": {
                    "assets": True,
                    "logs": True,
                    "niagara": True,
                },
                "manifest_path": str(manifest_path),
            }
        ),
        encoding="utf-8",
    )
    output_path = tmp_path / "mcp-backends" / "vibeue" / "inventory.json"
    probe_path = tmp_path / "mcp-backends" / "vibeue" / "read_only_probe.json"

    exit_code = cli_module.main(
        [
            "backend",
            "inventory",
            "--backend",
            "vibeue",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
            "--mcp-url",
            "http://127.0.0.1:8088/mcp",
            "--uproject",
            "D:/copy/AmaraReview.uproject",
            "--ue-version",
            "5.8",
            "--project-is-copy",
            "--captured-at",
            "2026-06-06T12:00:00Z",
            "--community-protocol-probe-fixture",
            str(fixture_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    probe = json.loads(probe_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert summary == {
        "backend_id": "vibeue",
        "inventory_path": str(output_path),
        "probe_path": str(probe_path),
        "probe_status": "read_only_passed",
        "mcp_tools": 3,
        "evidence_grade": "E3_READ_ONLY_PROBE",
    }
    assert inventory["probe"]["status"] == "read_only_passed"
    assert inventory["tool_safety_counts"]["unknown"] == 0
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
            "notes": "2 warnings",
        },
    ]
    assert probe["protocol_probe"]["status"] == "read_only_passed"


def test_backend_inventory_command_resolves_probe_fixture_relative_manifest(
    tmp_path,
    monkeypatch,
    capsys,
):
    def fake_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    monkeypatch.setattr(cli_module, "probe_tcp_endpoint", fake_probe)
    fixture_dir = tmp_path / "fixtures"
    fixture_dir.mkdir()
    manifest_path = fixture_dir / "read_only_manifest.json"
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
    fixture_path = fixture_dir / "vibeue_protocol_probe_fixture.json"
    fixture_path.write_text(
        json.dumps(
            {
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
                "observed_features": {
                    "assets": True,
                },
                "manifest_path": "read_only_manifest.json",
            }
        ),
        encoding="utf-8",
    )
    output_path = tmp_path / "mcp-backends" / "vibeue" / "inventory.json"
    probe_path = tmp_path / "mcp-backends" / "vibeue" / "read_only_probe.json"

    exit_code = cli_module.main(
        [
            "backend",
            "inventory",
            "--backend",
            "vibeue",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
            "--mcp-url",
            "http://127.0.0.1:8088/mcp",
            "--uproject",
            "D:/copy/AmaraReview.uproject",
            "--ue-version",
            "5.8",
            "--project-is-copy",
            "--captured-at",
            "2026-06-06T12:00:00Z",
            "--community-protocol-probe-fixture",
            str(fixture_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    probe = json.loads(probe_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert summary["probe_status"] == "read_only_passed"
    assert summary["evidence_grade"] == "E3_READ_ONLY_PROBE"
    assert inventory["probe"]["status"] == "read_only_passed"
    assert inventory["probe"]["manifest_path"] == str(manifest_path)
    assert probe["protocol_probe"]["manifest_path"] == str(manifest_path)


def test_backend_inventory_command_blocks_unsafe_protocol_probe_fixture(
    tmp_path,
    monkeypatch,
    capsys,
):
    def fake_probe(endpoint):
        return {
            "endpoint": endpoint,
            "host": "127.0.0.1",
            "port": 8088,
            "bind_scope": "loopback",
            "reachable": True,
            "error": "",
        }

    monkeypatch.setattr(cli_module, "probe_tcp_endpoint", fake_probe)
    fixture_path = tmp_path / "vibeue_unsafe_protocol_probe_fixture.json"
    fixture_path.write_text(
        json.dumps(
            {
                "status": "read_only_passed",
                "tools": [
                    {"name": "manage_asset.delete", "safety_class": "destructive"},
                ],
                "read_only_operations": [
                    {
                        "name": "manage_asset.delete",
                        "safety_class": "destructive",
                        "result_summary": "delete command was only listed in fixture",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    output_path = tmp_path / "mcp-backends" / "vibeue" / "inventory.json"
    probe_path = tmp_path / "mcp-backends" / "vibeue" / "read_only_probe.json"

    exit_code = cli_module.main(
        [
            "backend",
            "inventory",
            "--backend",
            "vibeue",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
            "--mcp-url",
            "http://127.0.0.1:8088/mcp",
            "--uproject",
            "D:/copy/AmaraReview.uproject",
            "--ue-version",
            "5.8",
            "--project-is-copy",
            "--captured-at",
            "2026-06-06T12:00:00Z",
            "--community-protocol-probe-fixture",
            str(fixture_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    probe = json.loads(probe_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert summary["probe_status"] == "blocked"
    assert summary["evidence_grade"] == "E0_UNVERIFIED"
    assert inventory["probe"]["blockers"] == [
        "vibeue read-only protocol probe included unsafe operation "
        "manage_asset.delete: destructive",
        "vibeue read-only protocol probe manifest_path is required",
    ]
    assert probe["protocol_probe"]["status"] == "read_only_passed"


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


def test_shot_apply_dry_run_can_compile_official_backend_preview(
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
            "trace-cli-backend-dry",
            "--backend",
            "official_ue58_mcp",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    written_report = json.loads(
        (tmp_path / "outputs" / "trace-cli-backend-dry" / "report.json").read_text(
            encoding="utf-8"
        )
    )

    assert exit_code == 0
    assert report == written_report
    assert report["status"] == "dry_run"
    assert report["backend_preview"] == {
        "backend_id": "official_ue58_mcp",
        "mode": "dry_run_compile",
        "calls": [
            {
                "kind": "ensure_folder",
                "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
                "safety_class": "asset_write",
            }
        ],
    }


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


def test_shot_apply_execute_can_use_official_backend_router(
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
            "trace-cli-backend-execute",
            "--execute",
            "--backend",
            "official_ue58_mcp",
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


def test_shot_rollback_execute_can_use_official_backend_router(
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
            "trace-cli-rollback-backend",
            "--execute",
            "--backend",
            "official_ue58_mcp",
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
