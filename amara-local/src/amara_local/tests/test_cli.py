import base64
import hashlib
import json
from pathlib import Path
import tomllib

import pytest

from amara_local.backends.official_ue58 import OfficialUE58Backend
from amara_local.backends.types import classify_tool
from amara_local.mcp_client import UE58_MCP_ADAPTATION_TOOLSETS
from amara_local.orchestrate.planner import build_operation_plan
import amara_local.cli as cli_module


def complete_tool_safety_counts(**overrides):
    counts = {
        "read_only": 10,
        "scene_write": 4,
        "asset_write": 3,
        "destructive": 1,
        "escape_hatch": 1,
        "unknown": 0,
    }
    counts.update(overrides)
    return counts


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


def make_scene_iteration():
    return {
        "mode": "fast_beautification",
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


def make_pcg_scene_iteration():
    scene_iteration = make_scene_iteration()
    return {
        "mode": scene_iteration["mode"],
        "include_standard_chain": False,
        "pcg": scene_iteration["pcg"],
    }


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


def official_backend_parity_report():
    plan = build_operation_plan(
        {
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
        },
        placement_positions=[(100.0, 200.0, 0.0)],
    )
    backend = OfficialUE58Backend(mcp_url="http://127.0.0.1:8586/mcp")
    calls = [
        {
            "kind": operation["kind"],
            "tool": backend_call.tool,
            "arguments": backend_call.arguments,
            "safety_class": backend_call.safety_class.value,
        }
        for operation in plan["operations"]
        for backend_call in backend.compile(operation)
    ]
    return {
        "status": "dry_run",
        "execute": False,
        "planned_writes": list(plan["writes"]),
        "operations": list(plan["operations"]),
        "blockers": [],
        "backend_preview": {
            "backend_id": "official_ue58_mcp",
            "mode": "dry_run_compile",
            "calls": calls,
        },
    }


def write_official_backend_parity_report(path):
    path.write_text(json.dumps(official_backend_parity_report()), encoding="utf-8")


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
    operations = [
        {
            "kind": "run_python",
            "tool": "execute_python_code",
            "arguments": {"code": "print('unsafe')"},
        }
    ]
    approval_request = approval_request or make_approval_request(blocker, operations)
    return {
        "trace_id": str(approval_request.get("trace_id") or "trace"),
        "status": "blocked",
        "execute": True,
        "operations": operations,
        "tool_calls": [],
        "blockers": [blocker],
        "manifest": {
            "trace_id": str(approval_request.get("trace_id") or "trace"),
            "shot_id": str(
                approval_request.get("shot_id") or "SHOT_AI_INK_IMPACT_001"
            ),
        },
        "approval_request": approval_request,
        "approval_request_path": approval_request_path,
        "approval_request_markdown_path": approval_request_markdown_path,
    }


def make_approval_request(blocker, operations=None):
    operations = operations or []
    request = {
        "request_type": "amara_local.dangerous_tool_approval_request",
        "request_id": "dangerous-tool:trace:abc123",
        "trace_id": "trace",
        "shot_id": "SHOT_AI_INK_IMPACT_001",
        "status": "pending_human_review",
        "execution_policy": "automatic_execute_blocked",
        "plan_hash": "sha256:plan",
        "blocked_operations": approval_blocked_operations_for(operations),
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


def approval_blocked_operations_for(operations):
    blocked = []
    for index, operation in enumerate(operations):
        if not operation.get("tool"):
            continue
        safety_class = classify_tool(operation["tool"]).value
        if safety_class not in {"escape_hatch", "destructive"}:
            continue
        blocked_operation = {
            "index": index,
            "kind": str(operation.get("kind", "<unknown>")),
            "tool": str(operation["tool"]),
            "safety_class": safety_class,
            "arguments_hash": stable_hash(operation.get("arguments") or {}),
            "operation_hash": stable_hash(operation),
        }
        for key in ("write_path", "actor_ref"):
            if operation.get(key):
                blocked_operation[key] = str(operation[key])
        blocked.append(blocked_operation)
    return blocked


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
        approval_request_markdown(report["approval_request"]),
        encoding="utf-8",
    )
    path.write_text(json.dumps(report), encoding="utf-8")


def approval_request_markdown(approval):
    lines = [
        f"# Dangerous Tool Approval Request {approval['trace_id']}",
        "",
        "automatic execute remains blocked until a separate signed human review exists.",
        "",
        f"- Request ID: {approval['request_id']}",
        f"- Status: {approval['status']}",
        f"- Shot ID: {approval['shot_id']}",
        f"- Plan hash: {approval['plan_hash']}",
        "- Required review: " + ", ".join(approval["required_review"]),
        (
            "- Required reviewer: "
            f"{approval['signature']['required_reviewer']}"
        ),
        (
            "- Signable payload hash: "
            f"{approval['signature']['signable_payload_hash']}"
        ),
        "",
        "## Blocked Operations",
        "",
        "| Index | Kind | Safety | Tool | Arguments Hash |",
        "| --- | --- | --- | --- | --- |",
    ]
    for operation in approval["blocked_operations"]:
        lines.append(
            "| {index} | {kind} | {safety} | {tool} | {arguments_hash} |".format(
                index=operation["index"],
                kind=operation["kind"],
                safety=operation["safety_class"],
                tool=operation["tool"],
                arguments_hash=operation["arguments_hash"],
            )
        )
    lines.extend(
        [
            "",
            "## Blockers",
            "",
            *[f"- {blocker}" for blocker in approval["blockers"]],
            "",
        ]
    )
    return "\n".join(lines)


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
                "editor_toolset.toolsets.asset.AssetTools",
                "editor_toolset.toolsets.scene.SceneTools",
                "EditorToolset.EditorAppToolset",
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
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
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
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
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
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
                "tool_safety_counts": complete_tool_safety_counts(),
            }
        ),
        encoding="utf-8",
    )
    write_official_backend_parity_report(parity_path)
    write_escape_hatch_report(escape_path)
    plan_path.write_text(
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


def test_shot_plan_writes_scene_iteration_programmatic_and_pcg_plan(
    tmp_path,
    capsys,
):
    scene_iteration = make_scene_iteration()
    shot_spec_path = make_shot_spec_file(
        tmp_path,
        scene_iteration=scene_iteration,
    )
    plan_path = tmp_path / "scene_iteration_plan.json"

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

    written_plan = json.loads(plan_path.read_text(encoding="utf-8"))
    stdout_plan = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert stdout_plan == written_plan
    assert written_plan["scene_iteration"] == scene_iteration
    assert [operation["kind"] for operation in written_plan["operations"][:3]] == [
        "batch_scene_iteration_programmatic",
        "spawn_pcg_graph_instance",
        "execute_pcg_graph_instance",
    ]
    assert written_plan["operations"][0]["tool"] == (
        "ProgrammaticToolset.ProgrammaticToolset.Execute"
    )
    assert written_plan["operations"][0]["requires_review"] is True
    assert written_plan["operations"][1]["tool"] == (
        "PCGToolset.PCGToolset.SpawnGraphInstance"
    )
    assert written_plan["operations"][2] == {
        "kind": "execute_pcg_graph_instance",
        "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
        "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
        "write_path": "/Game/AI_Drafts/",
    }
    assert (
        "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        not in {operation.get("tool") for operation in written_plan["operations"]}
    )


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
        self.loaded_toolset_names = []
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
        selected_toolsets = list(toolsets) if toolsets is not None else ["recommended"]
        self.loaded_toolset_names.extend(selected_toolsets)
        return [
            {"toolset": toolset, "result": {"returnValue": True}}
            for toolset in selected_toolsets
        ]

    def call_tool(self, name, arguments):
        self.calls.append({"name": name, "arguments": arguments})
        if name in {
            "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
            "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class",
        }:
            actor_name = arguments["name"]
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "returnValue": {
                                    "refPath": (
                                        "/Temp/Untitled_1.Untitled_1:"
                                        f"PersistentLevel.{actor_name}_UAID_FAKE"
                                    )
                                }
                            }
                        ),
                    }
                ]
            }
        if name == "toolset_registry.toolsets.core.object.ObjectTools.get_properties":
            actor_ref = arguments["instance"]["refPath"]
            requested_properties = arguments.get("properties") or []
            return {
                "returnValue": {
                    property_name: {
                        "refPath": f"{actor_ref}.{property_name}_FAKE"
                    }
                    for property_name in requested_properties
                }
            }
        if name == "toolset_registry.toolsets.core.object.ObjectTools.set_properties":
            return {"returnValue": True}
        if name in {
            "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
            "ToolsetRegistry.EditorAppToolset.CaptureViewport",
        }:
            return {
                "mimeType": "image/png",
                "data": (
                    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
                    "/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
                ),
            }
        return {"returnValue": True}

    @property
    def session_id(self):
        return "session-cli-backend"

    def list_tools(self):
        self.calls.append({"name": "list_tools", "arguments": {}})
        tool_names = [
            "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
            "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "toolset_registry.toolsets.core.asset.AssetTools.delete",
            "toolset_registry.toolsets.core.scene.SceneTools.remove_from_scene",
            "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
            "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class",
            "toolset_registry.toolsets.core.object.ObjectTools.get_properties",
            "toolset_registry.toolsets.core.object.ObjectTools.set_properties",
            "NiagaraToolsets.NiagaraToolset_System.GetSystemSchema",
            "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
            "NiagaraToolsets.NiagaraToolset_System.GetSystemData",
            "NiagaraToolsets.NiagaraToolset_System.SetSystemData",
            "NiagaraToolsets.NiagaraToolset_System.GetSystemCompileState",
            (
                "animation_toolset.toolsets.sequencer."
                "SequencerTools.create_level_sequence"
            ),
            "animation_toolset.toolsets.sequencer.SequencerTools.open_sequence",
            "animation_toolset.toolsets.sequencer.SequencerTools.set_display_rate",
            "animation_toolset.toolsets.sequencer.SequencerTools.set_playback_range",
            "animation_toolset.toolsets.sequencer.SequencerTools.set_work_range",
            "ToolsetRegistry.EditorAppToolset.SelectActors",
            "ToolsetRegistry.EditorAppToolset.CaptureViewport",
        ]
        if "PCGToolset.PCGToolset" in self.loaded_toolset_names:
            tool_names.extend(
                [
                    "PCGToolset.PCGToolset.SpawnGraphInstance",
                    "PCGToolset.PCGToolset.ExecuteGraphInstance",
                ]
            )
        return [
            {"name": name, "inputSchema": _fake_input_schema(name)}
            for name in tool_names
        ]

    def list_toolsets(self):
        self.calls.append({"name": "list_toolsets", "arguments": {}})
        return [
            {"name": "PCGToolset.PCGToolset"},
            {"name": "ToolsetRegistry.EditorAppToolset"},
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


def _fake_input_schema(tool_name):
    if tool_name == "ToolsetRegistry.EditorAppToolset.CaptureViewport":
        vector_schema = {
            "type": "object",
            "required": ["x", "y", "z"],
            "properties": {
                "x": {"type": "number"},
                "y": {"type": "number"},
                "z": {"type": "number"},
            },
        }
        rotator_schema = {
            "type": "object",
            "required": ["pitch", "yaw", "roll"],
            "properties": {
                "pitch": {"type": "number"},
                "yaw": {"type": "number"},
                "roll": {"type": "number"},
            },
        }
        return {
            "type": "object",
            "required": ["captureTransform"],
            "properties": {
                "captureTransform": {
                    "type": "object",
                    "required": ["location", "rotation", "scale"],
                    "properties": {
                        "location": vector_schema,
                        "rotation": rotator_schema,
                        "scale": vector_schema,
                    },
                },
                "annotations": {
                    "type": "object",
                    "required": [
                        "gridSpacing",
                        "gridExtent",
                        "gridHeight",
                        "maxLabelDistance",
                        "classFilter",
                        "maxLabels",
                    ],
                    "properties": {
                        "gridSpacing": {"type": "number"},
                        "gridExtent": {"type": "number"},
                        "gridHeight": {"type": "number"},
                        "maxLabelDistance": {"type": "number"},
                        "classFilter": _fake_ref_schema(),
                        "maxLabels": {"type": "integer"},
                    },
                },
            },
        }
    if tool_name == "ToolsetRegistry.EditorAppToolset.SelectActors":
        return {
            "type": "object",
            "required": ["actors"],
            "properties": {
                "actors": {
                    "type": "array",
                    "items": _fake_ref_schema(),
                },
            },
        }
    if tool_name == "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset":
        return {
            "type": "object",
            "required": ["asset_path", "name", "xform"],
            "properties": {
                "asset_path": {"type": "string"},
                "name": {"type": "string"},
                "xform": _fake_transform_schema(),
                "snap_to_ground": {"type": "boolean"},
            },
        }
    if tool_name == "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class":
        return {
            "type": "object",
            "required": ["actor_type", "name", "xform"],
            "properties": {
                "actor_type": _fake_ref_schema(),
                "name": {"type": "string"},
                "xform": _fake_transform_schema(),
                "snap_to_ground": {"type": "boolean"},
            },
        }
    if tool_name == "toolset_registry.toolsets.core.object.ObjectTools.get_properties":
        return {
            "type": "object",
            "required": ["instance", "properties"],
            "additionalProperties": False,
            "properties": {
                "instance": _fake_ref_schema(),
                "properties": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
        }
    if tool_name == "toolset_registry.toolsets.core.object.ObjectTools.set_properties":
        return {
            "type": "object",
            "required": ["instance", "values"],
            "additionalProperties": False,
            "properties": {
                "instance": _fake_ref_schema(),
                "values": {"type": "string"},
            },
        }
    if tool_name == "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem":
        return {
            "type": "object",
            "required": ["assetName", "assetPath", "templateSystem"],
            "additionalProperties": False,
            "properties": {
                "assetName": {"type": "string"},
                "assetPath": {"type": "string"},
                "templateSystem": _fake_ref_schema(),
            },
        }
    if tool_name == "NiagaraToolsets.NiagaraToolset_System.SetSystemData":
        return {
            "type": "object",
            "required": ["system", "systemData"],
            "additionalProperties": False,
            "properties": {
                "system": _fake_ref_schema(),
                "systemData": {
                    "type": "object",
                    "required": ["propertyValues"],
                    "additionalProperties": False,
                    "properties": {
                        "propertyValues": {"type": "string"},
                    },
                },
            },
        }
    if (
        tool_name
        == "animation_toolset.toolsets.sequencer.SequencerTools.create_level_sequence"
    ):
        return {
            "type": "object",
            "required": ["package_path", "asset_name"],
            "additionalProperties": False,
            "properties": {
                "package_path": {"type": "string"},
                "asset_name": {"type": "string"},
            },
        }
    if tool_name == "animation_toolset.toolsets.sequencer.SequencerTools.open_sequence":
        return _fake_sequence_schema(["sequence"], {})
    if (
        tool_name
        == "animation_toolset.toolsets.sequencer.SequencerTools.set_display_rate"
    ):
        return _fake_sequence_schema(
            ["sequence", "numerator"],
            {
                "numerator": {"type": "integer"},
                "denominator": {"type": "integer", "default": 1},
            },
        )
    if (
        tool_name
        == "animation_toolset.toolsets.sequencer.SequencerTools.set_playback_range"
    ):
        return _fake_sequence_schema(
            ["sequence", "start_frame", "end_frame"],
            {
                "start_frame": {"type": "integer"},
                "end_frame": {"type": "integer"},
            },
        )
    if tool_name == "animation_toolset.toolsets.sequencer.SequencerTools.set_work_range":
        return _fake_sequence_schema(
            ["sequence", "start_seconds", "end_seconds"],
            {
                "start_seconds": {"type": "number"},
                "end_seconds": {"type": "number"},
            },
        )
    if tool_name == "PCGToolset.PCGToolset.SpawnGraphInstance":
        number_array_schema = {
            "type": "array",
            "items": {"type": "number"},
        }
        return {
            "type": "object",
            "required": ["graph", "name", "transform"],
            "additionalProperties": False,
            "properties": {
                "graph": _fake_ref_schema(),
                "name": {"type": "string"},
                "transform": {
                    "type": "object",
                    "required": ["location", "rotation", "scale"],
                    "additionalProperties": False,
                    "properties": {
                        "location": number_array_schema,
                        "rotation": number_array_schema,
                        "scale": number_array_schema,
                    },
                },
            },
        }
    if tool_name == "PCGToolset.PCGToolset.ExecuteGraphInstance":
        return {
            "type": "object",
            "required": ["pCGVolume"],
            "additionalProperties": False,
            "properties": {
                "pCGVolume": _fake_ref_schema(),
            },
        }
    return {"type": "object"}


def _fake_transform_schema():
    vector_schema = {
        "type": "object",
        "required": ["x", "y", "z"],
        "properties": {
            "x": {"type": "number"},
            "y": {"type": "number"},
            "z": {"type": "number"},
        },
    }
    rotator_schema = {
        "type": "object",
        "required": ["pitch", "yaw", "roll"],
        "properties": {
            "pitch": {"type": "number"},
            "yaw": {"type": "number"},
            "roll": {"type": "number"},
        },
    }
    return {
        "type": "object",
        "properties": {
            "location": vector_schema,
            "rotation": rotator_schema,
            "scale": vector_schema,
        },
    }


def _fake_sequence_schema(required, extra_properties):
    return {
        "type": "object",
        "required": required,
        "additionalProperties": False,
        "properties": {
            "sequence": _fake_ref_schema(),
            **extra_properties,
        },
    }


def _fake_ref_schema():
    return {
        "type": "object",
        "required": ["refPath"],
        "additionalProperties": False,
        "properties": {"refPath": {"type": "string"}},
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
        "mcp_tools": 20,
        "evidence_grade": "E3_READ_ONLY_PROBE",
    }
    assert inventory["backend_id"] == "official_ue58_mcp"
    assert inventory["probe"]["read_only_probe_path"] == str(probe_path)
    assert probe["read_only_inventory"]["assets"]["count"] == 1
    assert probe["toolset_count"] == 2
    assert probe["ue58_mcp_adaptation"]["toolset_count_is_live_discovery"] is True
    assert [call["name"] for call in client.calls] == [
        "load_toolset",
        "collect_read_only_inventory",
        "list_toolsets",
        "list_tools",
    ]


def test_backend_inventory_command_rejects_ue57_as_active_development_target(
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
            "D:/backup/AmaraUE57.uproject",
            "--ue-version",
            "5.7",
            "--project-is-copy",
        ]
    )

    output = capsys.readouterr()
    assert exit_code == 2
    assert "UE5.7 is frozen backup/reference only" in output.err
    assert FakeMCPClient.instances == []
    assert not output_path.exists()
    assert not probe_path.exists()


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


def test_backend_inventory_command_blocks_blank_probe_fixture_manifest_path(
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
    fixture_path = tmp_path / "vibeue_protocol_probe_fixture.json"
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
                "manifest_path": "   ",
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
        "vibeue read-only protocol probe "
        "manifest_path field must be a non-empty string"
    ]
    assert probe["protocol_probe"]["manifest_path"] == "   "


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
        "vibeue read-only protocol probe did not record a read-only tool inventory",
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


def test_shot_apply_dry_run_compiles_full_vp_plan_official_backend_preview(
    tmp_path,
    monkeypatch,
    capsys,
):
    shot_spec_path = make_shot_spec_file(tmp_path)
    plan_path = tmp_path / "vp_plan.json"

    assert (
        cli_module.main(
            [
                "shot",
                "plan",
                "--shot-spec",
                str(shot_spec_path),
                "--output",
                str(plan_path),
                "--anchor",
                "100,200,0",
            ]
        )
        == 0
    )
    capsys.readouterr()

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
            "trace-cli-vp-backend-dry",
            "--backend",
            "official_ue58_mcp",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    calls = report["backend_preview"]["calls"]

    assert exit_code == 0
    assert report["status"] == "dry_run"
    assert report["backend_preview"]["backend_id"] == "official_ue58_mcp"
    assert report["backend_preview"]["mode"] == "dry_run_compile"
    assert len(calls) == len(report["operations"]) == 56
    assert {call["safety_class"] for call in calls}.issubset(
        {"read_only", "asset_write", "scene_write"}
    )
    assert calls[4] == {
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
    assert calls[6]["kind"] == "set_ink_impact_params"
    assert calls[6]["tool"] == "NiagaraToolsets.NiagaraToolset_System.SetSystemData"
    assert calls[8] == {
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
    assert calls[11]["tool"] == (
        "animation_toolset.toolsets.sequencer."
        "SequencerTools.set_playback_range"
    )
    assert calls[-2]["kind"] == "capture_composition_clean_screenshot"
    assert calls[-2]["tool"] == "ToolsetRegistry.EditorAppToolset.CaptureViewport"
    assert calls[-2]["arguments"]["annotations"]["maxLabels"] == 0
    assert calls[-1] == {
        "kind": "capture_composition_label_screenshot",
        "tool": "ToolsetRegistry.EditorAppToolset.CaptureViewport",
        "arguments": calls[-1]["arguments"],
        "safety_class": "read_only",
    }
    assert calls[-1]["arguments"]["annotations"]["maxLabels"] == 8
    assert "captureTransform" in calls[-1]["arguments"]


def test_shot_apply_dry_run_compiles_scene_iteration_official_backend_preview(
    tmp_path,
    monkeypatch,
    capsys,
):
    scene_iteration = make_scene_iteration()
    shot_spec_path = make_shot_spec_file(
        tmp_path,
        scene_iteration=scene_iteration,
    )
    plan_path = tmp_path / "scene_iteration_plan.json"

    assert (
        cli_module.main(
            [
                "shot",
                "plan",
                "--shot-spec",
                str(shot_spec_path),
                "--output",
                str(plan_path),
                "--anchor",
                "100,200,0",
            ]
        )
        == 0
    )
    capsys.readouterr()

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
            "trace-cli-scene-iteration-backend-dry",
            "--backend",
            "official_ue58_mcp",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
        ]
    )

    report = json.loads(capsys.readouterr().out)
    calls = report["backend_preview"]["calls"]

    assert exit_code == 0
    assert report["status"] == "dry_run"
    assert report["backend_preview"]["backend_id"] == "official_ue58_mcp"
    assert report["backend_preview"]["mode"] == "dry_run_compile"
    assert calls[:3] == [
        {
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
            "safety_class": "escape_hatch",
        },
        {
            "kind": "spawn_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": scene_iteration["pcg"]["name"],
                "transform": scene_iteration["pcg"]["transform"],
            },
            "safety_class": "scene_write",
        },
        {
            "kind": "execute_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
            "safety_class": "scene_write",
        },
    ]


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
        {"name": "list_tools", "arguments": {}},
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
            "toolsets": UE58_MCP_ADAPTATION_TOOLSETS,
        },
        {"name": "list_tools", "arguments": {}},
        {
            "name": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
        }
    ]
    assert [
        tool_call["args"]["toolset_name"]
        for tool_call in report["tool_calls"][: len(UE58_MCP_ADAPTATION_TOOLSETS)]
    ] == UE58_MCP_ADAPTATION_TOOLSETS
    assert report["tool_calls"][0] == {
        "tool": "load_toolset",
        "args": {"toolset_name": "PCGToolset.PCGToolset"},
        "result": {"returnValue": True},
        "error": None,
    }
    assert report["status"] == "executed"


def test_shot_apply_execute_full_vp_plan_uses_official_backend_router(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    shot_spec_path = make_shot_spec_file(tmp_path)
    plan_path = tmp_path / "vp_execute_plan.json"
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)

    assert (
        cli_module.main(
            [
                "shot",
                "plan",
                "--shot-spec",
                str(shot_spec_path),
                "--output",
                str(plan_path),
                "--anchor",
                "100,200,0",
            ]
        )
        == 0
    )
    capsys.readouterr()

    exit_code = cli_module.main(
        [
            "shot",
            "apply",
            "--plan",
            str(plan_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-cli-vp-backend-execute",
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
    assert report["status"] == "executed"
    assert report["mcp_tool_preflight"]["status"] == "passed"
    assert report["mcp_tool_preflight"]["checked"] is True
    assert report["mcp_tool_preflight"]["available_tool_count"] == 22
    assert "PCGToolset.PCGToolset.SpawnGraphInstance" in (
        report["mcp_tool_preflight"]["available_tools"]
    )
    assert "PCGToolset.PCGToolset.ExecuteGraphInstance" in (
        report["mcp_tool_preflight"]["available_tools"]
    )
    assert report["mcp_tool_preflight"]["missing_tools"] == []
    assert report["mcp_tool_preflight"]["schema_errors"] == []
    assert report["mcp_tool_preflight"]["schema_unchecked_tools"] == []
    assert report["mcp_tool_preflight"]["schema_checked_tool_count"] == len(
        report["mcp_tool_preflight"]["required_tools"]
    )
    assert len(report["mcp_tool_preflight"]["schema_fingerprints"]) == len(
        report["mcp_tool_preflight"]["required_tools"]
    )
    assert len(report["mcp_tool_preflight"]["required_tools"]) >= 10
    for required_tool in (
        "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
        "NiagaraToolsets.NiagaraToolset_System.SetSystemData",
        (
            "animation_toolset.toolsets.sequencer."
            "SequencerTools.create_level_sequence"
        ),
        "toolset_registry.toolsets.core.object.ObjectTools.get_properties",
        "toolset_registry.toolsets.core.object.ObjectTools.set_properties",
        "ToolsetRegistry.EditorAppToolset.CaptureViewport",
    ):
        assert required_tool in report["mcp_tool_preflight"]["required_tools"]
        assert required_tool in {
            item["tool"]
            for item in report["mcp_tool_preflight"]["schema_fingerprints"]
        }
    assert len(report["tool_calls"]) == len(UE58_MCP_ADAPTATION_TOOLSETS) + 58
    assert [
        tool_call["args"]["toolset_name"]
        for tool_call in report["tool_calls"][: len(UE58_MCP_ADAPTATION_TOOLSETS)]
    ] == UE58_MCP_ADAPTATION_TOOLSETS
    assert "NiagaraToolsets.NiagaraToolset_System" in UE58_MCP_ADAPTATION_TOOLSETS
    assert (
        "animation_toolset.toolsets.sequencer.SequencerTools"
        in UE58_MCP_ADAPTATION_TOOLSETS
    )
    assert "EditorToolset.EditorAppToolset" in UE58_MCP_ADAPTATION_TOOLSETS
    assert len(client.calls) == 60
    assert client.calls[1] == {"name": "list_tools", "arguments": {}}
    assert client.calls[6] == {
        "name": "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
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
    }
    assert client.calls[8]["name"] == (
        "NiagaraToolsets.NiagaraToolset_System.SetSystemData"
    )
    assert client.calls[10] == {
        "name": (
            "animation_toolset.toolsets.sequencer."
            "SequencerTools.create_level_sequence"
        ),
        "arguments": {
            "package_path": "/Game/AI_Drafts/Sequences",
            "asset_name": "LS_SHOT_AI_INK_IMPACT_001",
        },
    }
    assert client.calls[13] == {
        "name": (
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
    }
    assert client.calls[15]["name"] == (
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    )
    assert client.calls[15]["arguments"]["name"] == (
        "AI_Draft_SHOT_AI_INK_IMPACT_001_StageFloor"
    )
    hero_body_call = next(
        call
        for call in client.calls
        if call["name"]
        == "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
        and call["arguments"].get("name")
        == "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroBody"
    )
    assert hero_body_call["name"] == (
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset"
    )
    assert hero_body_call["arguments"]["name"] == (
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroBody"
    )
    key_light_call = next(
        call
        for call in client.calls
        if call["name"]
        == "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class"
        and call["arguments"].get("name")
        == "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight"
    )
    assert key_light_call["name"] == (
        "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class"
    )
    assert key_light_call["arguments"]["name"] == (
        "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight"
    )
    assert client.calls[-1] == {
        "name": "ToolsetRegistry.EditorAppToolset.CaptureViewport",
        "arguments": client.calls[-1]["arguments"],
    }
    assert "captureTransform" in client.calls[-1]["arguments"]
    assert report["screenshots"]

    trace_root = tmp_path / "outputs" / "trace-cli-vp-backend-execute"
    manifest_path = trace_root / "manifest.json"
    assert manifest_path.exists()
    assert report["manifest_path"] == str(manifest_path)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert report["manifest"] == manifest
    assert manifest["mode"] == "execute"
    assert manifest["trace_id"] == "trace-cli-vp-backend-execute"
    assert manifest["shot_id"] == "SHOT_AI_INK_IMPACT_001"
    assert manifest["tool_calls"] == report["tool_calls"]
    assert manifest["screenshots"] == report["screenshots"]
    assert manifest["blockers"] == []
    assert manifest["rollback"]["assets"] == [
        "/Game/AI_Drafts/Sequences/LS_SHOT_AI_INK_IMPACT_001",
        "/Game/AI_Drafts/Niagara/NS_SHOT_AI_INK_IMPACT_001",
        "/Game/AI_Drafts/Reports/SHOT_AI_INK_IMPACT_001",
    ]
    assert [actor["label"] for actor in manifest["rollback"]["new_actors"]] == [
        "AI_Draft_SHOT_AI_INK_IMPACT_001_StageFloor",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_StageRiser",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_Backdrop",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_StageHeader",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_LeftWing",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_RightWing",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_LeftColumn",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_RightColumn",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroPlinth",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroBody",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroHead",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroLeftArm",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroRightArm",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_HeroFocusProp",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_InkImpact",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_InkImpactLeft",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_InkImpactRight",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_InkShardA",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_InkShardB",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_InkShardC",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_InkShardD",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_Camera",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_KeyLight",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_FillLight",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_RimLight",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_SkyLight",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_ExpHeightFog",
        "AI_Draft_SHOT_AI_INK_IMPACT_001_PPV",
    ]

    screenshot_path = Path(report["screenshots"][0])
    assert screenshot_path.exists()
    assert screenshot_path.read_bytes().startswith(b"\x89PNG")


def test_vp_simple_dry_run_generates_full_official_vp_preview(
    tmp_path,
    monkeypatch,
    capsys,
):
    def fail_if_connected(url):
        raise AssertionError(f"unexpected MCP connection to {url}")

    monkeypatch.setattr(cli_module, "MCPClient", fail_if_connected)

    exit_code = cli_module.main(
        [
            "vp",
            "simple",
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-vp-simple-dry",
            "--shot-id",
            "SHOT_AI_SIMPLE_VP_009",
            "--host-level",
            "/Game/Levels/VPStage",
            "--source-asset",
            "/Game/Props/SM_InkShard",
            "--anchor",
            "100,200,0",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    report = json.loads(Path(summary["report_path"]).read_text(encoding="utf-8"))
    shot_spec = json.loads(Path(summary["shot_spec_path"]).read_text(encoding="utf-8"))
    plan = json.loads(Path(summary["plan_path"]).read_text(encoding="utf-8"))
    seed_comparison = json.loads(
        Path(summary["seed_comparison_path"]).read_text(encoding="utf-8")
    )
    calls = report["backend_preview"]["calls"]

    assert exit_code == 0
    assert summary["workflow"] == "amara_local.simple_virtual_production"
    assert summary["status"] == "dry_run"
    assert summary["execute"] is False
    assert summary["backend_id"] == "official_ue58_mcp"
    assert summary["blockers"] == []
    assert summary["dry_run_report_path"] == summary["report_path"]
    assert Path(summary["manifest_path"]).exists()
    assert seed_comparison["evidence_type"] == "amara_local.v1_seed_comparison"
    assert seed_comparison["status"] == "passed"
    assert report["workflow"] == "amara_local.simple_virtual_production"
    assert report["shot_spec_path"] == summary["shot_spec_path"]
    assert report["seed_comparison_path"] == summary["seed_comparison_path"]
    assert shot_spec["host_level"] == "/Game/Levels/VPStage"
    assert shot_spec["source_assets"] == ["/Game/Props/SM_InkShard"]
    assert shot_spec["skill_packs"][0]["card_id"] == (
        "vp.ink-impact.camera-push-in.v1"
    )
    assert shot_spec["skill_packs"][0]["technique_ref"] == (
        "fx.ink_burst@amara_simple_vp#00:00:00"
    )
    assert shot_spec["skill_packs"][0]["provenance"] == {
        "kind": "study.technique_card",
        "card_id": "vp.ink-impact.camera-push-in.v1",
        "source": {
            "path": (
                "docs/opus-research/"
                "2026-06-19-handoff-ue58-simple-vp-preflight.md"
            ),
            "kind": "implementation_handoff",
            "time_range": "00:00:00-00:00:10",
        },
        "technique_ref": "fx.ink_burst@amara_simple_vp#00:00:00",
        "review_status": "implementation_verified",
    }
    assert shot_spec["camera"] == {
        "type": "push_in",
        "focal_mm": 50.0,
        "look_at": "hero",
    }
    assert shot_spec["fx"]["template"] == "niagara.ink_impact"
    assert plan["technique_refs"] == [
        "fx.ink_burst@amara_simple_vp#00:00:00",
        "camera.push_in@amara_simple_vp#00:00:10",
    ]
    assert plan["skill_packs"] == shot_spec["skill_packs"]
    assert plan["writes"] == [
        {
            "path": "/Game/AI_Drafts/Sequences/LS_SHOT_AI_SIMPLE_VP_009",
            "asserted_scope": True,
        },
        {
            "path": "/Game/AI_Drafts/Niagara/NS_SHOT_AI_SIMPLE_VP_009",
            "asserted_scope": True,
        },
        {
            "path": "/Game/AI_Drafts/Reports/SHOT_AI_SIMPLE_VP_009",
            "asserted_scope": True,
        },
    ]
    assert summary["operation_kinds"] == [
        operation["kind"] for operation in report["operations"]
    ]
    assert len(calls) == len(report["operations"]) == 56
    assert [call["kind"] for call in calls[6:]] == [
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


def test_vp_simple_dry_run_can_write_acceptance_pack(
    tmp_path,
    monkeypatch,
    capsys,
):
    def fail_if_connected(url):
        raise AssertionError(f"unexpected MCP connection to {url}")

    monkeypatch.setattr(cli_module, "MCPClient", fail_if_connected)
    output_root = tmp_path / "outputs"
    pack_path = tmp_path / "acceptance" / "simple-vp-pack.md"
    summary_path = tmp_path / "acceptance" / "simple-vp-summary.json"

    exit_code = cli_module.main(
        [
            "vp",
            "simple",
            "--output-root",
            str(output_root),
            "--trace-id",
            "trace-vp-simple-acceptance",
            "--acceptance-pack-output",
            str(pack_path),
            "--acceptance-summary-output",
            str(summary_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    acceptance = summary["acceptance"]
    written_summary = json.loads(summary_path.read_text(encoding="utf-8"))
    markdown = pack_path.read_text(encoding="utf-8")

    assert exit_code == 0
    assert summary["status"] == "dry_run"
    assert acceptance == written_summary
    assert acceptance["output_path"] == str(pack_path)
    assert acceptance["overall_status"] == "not_ready"
    assert acceptance["gate_statuses"]["G2 Evidence"] == "missing"
    assert acceptance["gate_statuses"]["G5 End-to-end"] == "not_passed"
    assert acceptance["gate_statuses"]["G7 Reproducibility"] == "pass"
    assert acceptance["vp_complete"] is False
    assert {
        stage["stage"]: stage["status"]
        for stage in acceptance["vp_completion"]["stages"]
    } == {
        "set": "placeholder",
        "assets": "placeholder",
        "camera": "real",
        "lighting": "real",
        "fx": "placeholder",
        "sequence": "real",
        "animation": "absent",
        "render": "placeholder",
    }
    assert "manifest, dry-run report, and screenshot evidence are required" in (
        acceptance["gate_gaps"]["G2 Evidence"]
    )
    assert str(Path(summary["report_path"])) in markdown
    assert str(Path(summary["seed_comparison_path"])) in markdown


def test_vp_simple_execute_uses_official_ue58_preflight_and_screenshot(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)

    exit_code = cli_module.main(
        [
            "vp",
            "simple",
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-vp-simple-execute",
            "--execute",
            "--no-auto-start-ue",
            "--backend",
            "official_ue58_mcp",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    report = json.loads(Path(summary["report_path"]).read_text(encoding="utf-8"))
    client = FakeMCPClient.instances[0]

    assert exit_code == 0
    assert summary["status"] == "executed"
    assert summary["execute"] is True
    assert summary["blockers"] == []
    assert summary["dry_run_report_path"] == ""
    assert report["status"] == "executed"
    assert report["mcp_tool_preflight"]["status"] == "passed"
    assert report["mcp_tool_preflight"]["checked"] is True
    assert len(report["tool_calls"]) == len(UE58_MCP_ADAPTATION_TOOLSETS) + 58
    assert client.calls[0]["toolsets"] == UE58_MCP_ADAPTATION_TOOLSETS
    assert client.calls[1] == {"name": "list_tools", "arguments": {}}
    assert client.calls[6] == {
        "name": "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
        "arguments": {
            "assetName": "NS_SHOT_AI_SIMPLE_VP_001",
            "assetPath": "/Game/AI_Drafts/Niagara",
            "templateSystem": {
                "refPath": (
                    "/Niagara/DefaultAssets/Templates/Systems/"
                    "FountainLightweight.FountainLightweight"
                )
            },
        },
    }
    assert client.calls[10]["name"] == (
        "animation_toolset.toolsets.sequencer."
        "SequencerTools.create_level_sequence"
    )
    assert client.calls[-1] == {
        "name": "ToolsetRegistry.EditorAppToolset.CaptureViewport",
        "arguments": client.calls[-1]["arguments"],
    }
    assert "captureTransform" in client.calls[-1]["arguments"]
    assert summary["screenshots"] == report["screenshots"]
    screenshot_path = Path(summary["screenshots"][0])
    assert screenshot_path.exists()
    assert screenshot_path.read_bytes().startswith(b"\x89PNG")


def test_vp_simple_execute_can_write_acceptance_pack_with_dry_run_preflight(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)
    output_root = tmp_path / "outputs"
    pack_path = tmp_path / "acceptance" / "simple-vp-live-pack.md"
    summary_path = tmp_path / "acceptance" / "simple-vp-live-summary.json"

    exit_code = cli_module.main(
        [
            "vp",
            "simple",
            "--output-root",
            str(output_root),
            "--trace-id",
            "trace-vp-simple-live-acceptance",
            "--execute",
            "--no-auto-start-ue",
            "--acceptance-pack-output",
            str(pack_path),
            "--acceptance-summary-output",
            str(summary_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    acceptance = summary["acceptance"]
    dry_run_report = json.loads(
        Path(summary["dry_run_report_path"]).read_text(encoding="utf-8")
    )
    markdown = pack_path.read_text(encoding="utf-8")

    assert exit_code == 0
    assert summary["status"] == "executed"
    assert summary["dry_run_report_path"] != summary["report_path"]
    assert dry_run_report["status"] == "dry_run"
    assert dry_run_report["execute"] is False
    assert dry_run_report["workflow"] == "amara_local.simple_virtual_production"
    assert json.loads(summary_path.read_text(encoding="utf-8")) == acceptance
    assert acceptance["gate_statuses"]["G2 Evidence"] == "pass"
    assert acceptance["gate_statuses"]["G5 End-to-end"] == "pass"
    assert acceptance["gate_statuses"]["G7 Reproducibility"] == "pass"
    assert str(Path(summary["manifest_path"])) in markdown
    assert str(Path(summary["screenshots"][0])) in markdown
    assert str(Path(summary["dry_run_report_path"])) in markdown


def test_vp_simple_execute_auto_starts_ue_before_mcp_client(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    launch_calls = []

    def fake_ensure_ue_mcp_running(**kwargs):
        launch_calls.append(kwargs)
        assert FakeMCPClient.instances == []
        return {
            "enabled": True,
            "status": "started",
            "started": True,
            "ready": True,
            "pid": 1234,
            "mcp_url": kwargs["mcp_url"],
            "mcp_port": 8586,
            "ue_root": kwargs["ue_root"],
            "uproject": kwargs["uproject"],
            "wait_seconds": 0.25,
        }

    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)
    monkeypatch.setattr(
        cli_module,
        "ensure_ue_mcp_running",
        fake_ensure_ue_mcp_running,
    )

    exit_code = cli_module.main(
        [
            "vp",
            "simple",
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-vp-simple-auto-ue",
            "--execute",
            "--mcp-url",
            "http://127.0.0.1:8586/mcp",
            "--ue-root",
            r"G:\SteamLibrary\UE_5.8",
            "--uproject",
            r"D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject",
            "--ue-start-timeout-seconds",
            "12",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    report = json.loads(Path(summary["report_path"]).read_text(encoding="utf-8"))

    assert exit_code == 0
    assert len(launch_calls) == 1
    assert launch_calls[0]["mcp_url"] == "http://127.0.0.1:8586/mcp"
    assert launch_calls[0]["timeout_seconds"] == 12
    assert summary["ue_launch"]["status"] == "started"
    assert report["ue_launch"] == summary["ue_launch"]
    assert FakeMCPClient.instances[0].url == "http://127.0.0.1:8586/mcp"


def test_shot_apply_execute_pcg_only_scene_iteration_uses_official_backend_router(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    scene_iteration = make_pcg_scene_iteration()
    shot_spec_path = make_shot_spec_file(
        tmp_path,
        scene_iteration=scene_iteration,
    )
    plan_path = tmp_path / "pcg_scene_iteration_execute_plan.json"
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)

    assert (
        cli_module.main(
            [
                "shot",
                "plan",
                "--shot-spec",
                str(shot_spec_path),
                "--output",
                str(plan_path),
                "--anchor",
                "100,200,0",
            ]
        )
        == 0
    )
    capsys.readouterr()

    exit_code = cli_module.main(
        [
            "shot",
            "apply",
            "--plan",
            str(plan_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-cli-pcg-scene-iteration-execute",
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
    assert report["status"] == "executed"
    assert report["blockers"] == []
    assert report["backend_preview"]["calls"][:2] == [
        {
            "kind": "spawn_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": scene_iteration["pcg"]["name"],
                "transform": scene_iteration["pcg"]["transform"],
            },
            "safety_class": "scene_write",
        },
        {
            "kind": "execute_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
            "safety_class": "scene_write",
        },
    ]
    assert [
        tool_call["args"]["toolset_name"]
        for tool_call in report["tool_calls"][: len(UE58_MCP_ADAPTATION_TOOLSETS)]
    ] == UE58_MCP_ADAPTATION_TOOLSETS
    assert "PCGToolset.PCGToolset.SpawnGraphInstance" in (
        report["mcp_tool_preflight"]["required_tools"]
    )
    assert "PCGToolset.PCGToolset.ExecuteGraphInstance" in (
        report["mcp_tool_preflight"]["required_tools"]
    )
    schema_fingerprints = {
        item["tool"]: item
        for item in report["mcp_tool_preflight"]["schema_fingerprints"]
    }
    assert schema_fingerprints[
        "PCGToolset.PCGToolset.SpawnGraphInstance"
    ]["required_keys"] == ["graph", "name", "transform"]
    assert schema_fingerprints[
        "PCGToolset.PCGToolset.SpawnGraphInstance"
    ]["property_keys"] == ["graph", "name", "transform"]
    assert schema_fingerprints[
        "PCGToolset.PCGToolset.SpawnGraphInstance"
    ]["additional_properties"] is False
    assert schema_fingerprints[
        "PCGToolset.PCGToolset.ExecuteGraphInstance"
    ]["required_keys"] == ["pCGVolume"]
    assert schema_fingerprints[
        "PCGToolset.PCGToolset.ExecuteGraphInstance"
    ]["property_keys"] == ["pCGVolume"]
    assert schema_fingerprints[
        "PCGToolset.PCGToolset.ExecuteGraphInstance"
    ]["additional_properties"] is False
    assert client.calls[0]["toolsets"] == UE58_MCP_ADAPTATION_TOOLSETS
    assert client.calls[1] == {"name": "list_tools", "arguments": {}}
    assert client.calls[2:4] == [
        {
            "name": "PCGToolset.PCGToolset.SpawnGraphInstance",
            "arguments": {
                "graph": scene_iteration["pcg"]["graph"],
                "name": scene_iteration["pcg"]["name"],
                "transform": scene_iteration["pcg"]["transform"],
            },
        },
        {
            "name": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "arguments": {"pCGVolume": scene_iteration["pcg"]["volume_ref"]},
        },
    ]
    assert client.calls[4] == {
        "name": "ToolsetRegistry.EditorAppToolset.CaptureViewport",
        "arguments": client.calls[4]["arguments"],
    }
    assert "captureTransform" in client.calls[4]["arguments"]
    assert len(client.calls) == 5
    assert len(report["tool_calls"]) == len(UE58_MCP_ADAPTATION_TOOLSETS) + 3
    assert not any(
        operation["tool"]
        == "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
        for operation in report["operations"]
    )
    assert not any(
        operation["kind"].startswith(("inspect_niagara", "create_niagara"))
        or operation["kind"].endswith("_sequence")
        or "push_in" in operation["kind"]
        for operation in report["operations"]
    )


def test_shot_apply_execute_blocks_pcg_execute_argument_schema_drift(
    tmp_path,
    monkeypatch,
    capsys,
):
    FakeMCPClient.instances = []
    scene_iteration = make_pcg_scene_iteration()
    shot_spec_path = make_shot_spec_file(
        tmp_path,
        scene_iteration=scene_iteration,
    )
    plan_path = tmp_path / "pcg_schema_drift_plan.json"
    monkeypatch.setattr(cli_module, "MCPClient", FakeMCPClient)

    assert (
        cli_module.main(
            [
                "shot",
                "plan",
                "--shot-spec",
                str(shot_spec_path),
                "--output",
                str(plan_path),
                "--anchor",
                "100,200,0",
            ]
        )
        == 0
    )
    capsys.readouterr()
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    for operation in plan["operations"]:
        if operation["kind"] == "execute_pcg_graph_instance":
            operation["arguments"] = {
                "pcg_volume": scene_iteration["pcg"]["volume_ref"]
            }
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    exit_code = cli_module.main(
        [
            "shot",
            "apply",
            "--plan",
            str(plan_path),
            "--output-root",
            str(tmp_path / "outputs"),
            "--trace-id",
            "trace-cli-pcg-schema-drift",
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
    assert report["status"] == "blocked"
    assert report["backend_preview"]["errors"] == [
        {
            "kind": "execute_pcg_graph_instance",
            "error": "execute_pcg_graph_instance "
            "arguments.pCGVolume must be a dict",
        }
    ]
    assert client.calls == []
    assert report["mcp_tool_preflight"]["status"] == "skipped"
    assert report["mcp_tool_preflight"]["reason"] == (
        "execute blocked before tools/list preflight"
    )
    assert report["blockers"] == [
        "scene_iteration.pcg execute operation requires pCGVolume"
    ]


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
        {"name": "list_tools", "arguments": {}},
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
            "toolsets": UE58_MCP_ADAPTATION_TOOLSETS,
        },
        {"name": "list_tools", "arguments": {}},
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


class _FakeUE58MCPClient:
    def __init__(self, url, *, toolsets, tools, raise_on=None):
        self.url = url
        self.session_id = "sess-1234"
        self._toolsets = list(toolsets)
        self._tools = list(tools)
        self._raise_on = raise_on or {}

    def initialize(self):
        if "initialize" in self._raise_on:
            raise self._raise_on["initialize"]
        return {"protocolVersion": "2024-11-05", "serverInfo": {"name": "fake"}}

    def send_initialized(self):
        if "send_initialized" in self._raise_on:
            raise self._raise_on["send_initialized"]

    def load_recommended_toolsets(self, names):
        if "load_recommended_toolsets" in self._raise_on:
            raise self._raise_on["load_recommended_toolsets"]
        return [
            {"toolset": name, "result": {"loaded": True}}
            for name in names
            if name in {toolset.get("name") for toolset in self._toolsets}
        ]

    def list_toolsets(self):
        return [dict(toolset) for toolset in self._toolsets]

    def list_tools(self):
        return [dict(tool) for tool in self._tools]

    def collect_read_only_inventory(
        self,
        *,
        load_toolsets,
        actor_limit,
        asset_limit,
        include_editor_image,
    ):
        return {
            "actors": {"count": 3, "items": []},
            "assets": {"count": 7, "items": []},
            "editor_image": None,
        }


def _install_fake_mcp_client(monkeypatch, fake_client):
    def _factory(url):
        assert url == fake_client.url
        return fake_client

    monkeypatch.setattr(cli_module, "MCPClient", _factory)


def test_vp_probe_ue58_mcp_command_returns_ready_verdict(tmp_path, monkeypatch, capsys):
    from amara_local.mcp_client import READ_ONLY_INVENTORY_TOOLSETS

    toolset_names = list(READ_ONLY_INVENTORY_TOOLSETS)
    fake_client = _FakeUE58MCPClient(
        url="http://127.0.0.1:8000/mcp",
        toolsets=[{"name": name} for name in toolset_names],
        tools=[
            {"name": "list_tools", "safety": "read_only"},
            {"name": "toolset_registry.toolsets.core.scene.SceneTools.find_actors", "safety": "read_only"},
        ],
    )
    _install_fake_mcp_client(monkeypatch, fake_client)

    output_path = tmp_path / "ue58-mcp-inventory.json"
    probe_path = tmp_path / "ue58-mcp-probe.json"
    summary_path = tmp_path / "ue58-mcp-summary.json"

    exit_code = cli_module.main(
        [
            "vp",
            "probe-ue58-mcp",
            "--mcp-url",
            "http://127.0.0.1:8000/mcp",
            "--uproject",
            "E:/ueproject5.6/UE5_8_TSET/UE5_8_TSET.uproject",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
            "--summary-output",
            str(summary_path),
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["verdict"] == "ready"
    assert summary["mcp_tools"] == 2
    assert summary["actor_count"] == 3
    assert summary["asset_count"] == 7
    assert summary["endpoint"] == "http://127.0.0.1:8000/mcp"
    assert summary["session_id"] == "sess-1234"
    assert summary["missing_toolsets"] == []
    assert summary["expected_toolsets"] == sorted(READ_ONLY_INVENTORY_TOOLSETS)
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    assert inventory["verdict"]["status"] == "ready", (
        f"verdict reasons: {inventory['verdict'].get('reasons')}, "
        f"probe status: {inventory.get('probe', {}).get('status')}, "
        f"counts: {inventory.get('counts')}"
    )
    assert "summary_output_path" not in inventory  # verdict block is on the inventory, not summary

    persisted_summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert persisted_summary["verdict"] == "ready"
    assert persisted_summary["session_id"] == "sess-1234"


def test_vp_probe_ue58_mcp_command_marks_blocked_when_toolsets_missing(
    tmp_path, monkeypatch, capsys
):
    fake_client = _FakeUE58MCPClient(
        url="http://127.0.0.1:8000/mcp",
        toolsets=[{"name": "ToolsetRegistry.Toolsets.Core.Asset"}],
        tools=[{"name": "list_tools", "safety": "read_only"}],
    )
    _install_fake_mcp_client(monkeypatch, fake_client)

    output_path = tmp_path / "ue58-mcp-inventory.json"
    probe_path = tmp_path / "ue58-mcp-probe.json"

    exit_code = cli_module.main(
        [
            "vp",
            "probe-ue58-mcp",
            "--mcp-url",
            "http://127.0.0.1:8000/mcp",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
            "--expected-toolsets",
            "ToolsetRegistry.EditorAppToolset",
            "--expected-toolsets",
            "toolset_registry.toolsets.core.scene.SceneTools",
            "--expected-toolsets",
            "toolset_registry.toolsets.core.asset.AssetTools",
            "--expected-toolsets",
            "SlateInspectorToolset.SlateInspectorToolset",
        ]
    )

    summary = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert summary["verdict"] == "blocked"
    assert summary["missing_toolsets"]
    assert any("missing expected toolsets" in reason for reason in summary["verdict_reasons"])
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    assert inventory["verdict"]["status"] == "blocked"


def test_vp_probe_ue58_mcp_command_fails_on_blocked_when_flag_set(
    tmp_path, monkeypatch
):
    fake_client = _FakeUE58MCPClient(
        url="http://127.0.0.1:8000/mcp",
        toolsets=[],
        tools=[],
    )
    _install_fake_mcp_client(monkeypatch, fake_client)

    output_path = tmp_path / "ue58-mcp-inventory.json"
    probe_path = tmp_path / "ue58-mcp-probe.json"

    with pytest.raises(SystemExit) as exc:
        cli_module.main(
            [
                "vp",
                "probe-ue58-mcp",
                "--mcp-url",
                "http://127.0.0.1:8000/mcp",
                "--output",
                str(output_path),
                "--probe-output",
                str(probe_path),
                "--fail-on-blocked",
            ]
        )
    assert exc.value.code == 2
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    assert inventory["verdict"]["status"] == "blocked"


def test_vp_probe_ue58_mcp_command_handles_connection_error(
    tmp_path, monkeypatch, capsys
):
    fake_client = _FakeUE58MCPClient(
        url="http://127.0.0.1:8000/mcp",
        toolsets=[],
        tools=[],
        raise_on={"initialize": ConnectionError("connection refused")},
    )
    _install_fake_mcp_client(monkeypatch, fake_client)

    output_path = tmp_path / "ue58-mcp-inventory.json"
    probe_path = tmp_path / "ue58-mcp-probe.json"

    exit_code = cli_module.main(
        [
            "vp",
            "probe-ue58-mcp",
            "--mcp-url",
            "http://127.0.0.1:8000/mcp",
            "--output",
            str(output_path),
            "--probe-output",
            str(probe_path),
        ]
    )

    assert exit_code == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["verdict"] == "blocked"
    assert any("connection refused" in reason for reason in summary["verdict_reasons"])
    inventory = json.loads(output_path.read_text(encoding="utf-8"))
    assert inventory["probe"]["status"] == "blocked"
    assert "connection refused" in inventory["probe"]["error"]
