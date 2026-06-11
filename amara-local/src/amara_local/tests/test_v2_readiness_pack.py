import hashlib
import json

import pytest

from amara_local.acceptance import (
    build_v2_escape_hatch_probe_plan,
    build_v2_readiness_pack,
    discover_v2_readiness_evidence,
    write_v2_readiness_pack,
)
from amara_local.backends.official_ue58 import OfficialUE58Backend
from amara_local.backends.risk_registry import build_backend_risk_register
from amara_local.orchestrate.planner import build_operation_plan


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def valid_pcg_transform():
    return {
        "location": [0.0, 0.0, 0.0],
        "rotation": [0.0, 0.0, 0.0],
        "scale": [1.0, 1.0, 1.0],
    }


def write_escape_hatch_report(path, payload=None):
    approval_path = path.parent / "approval_request.json"
    approval_markdown_path = path.parent / "approval_request.md"
    if payload is None:
        approval = dangerous_tool_approval_request()
        payload = escape_hatch_report(
            approval_request=approval,
            approval_request_path=str(approval_path),
            approval_request_markdown_path=str(approval_markdown_path),
        )
    else:
        approval = payload.get("approval_request") or dangerous_tool_approval_request()
    write_json(approval_path, approval)
    approval_markdown_path.write_text(
        approval_request_markdown(approval),
        encoding="utf-8",
    )
    return write_json(path, payload)


def approval_request_markdown(approval, *, include_review_metadata=True):
    lines = [
        f"# Dangerous Tool Approval Request {approval['trace_id']}",
        "",
        "automatic execute remains blocked until a separate signed human review exists.",
        "",
        f"- Request ID: {approval['request_id']}",
        f"- Status: {approval['status']}",
        f"- Shot ID: {approval['shot_id']}",
        f"- Plan hash: {approval['plan_hash']}",
    ]
    if include_review_metadata:
        lines.extend(
            [
                "- Required review: " + ", ".join(approval["required_review"]),
                (
                    "- Required reviewer: "
                    f"{approval['signature']['required_reviewer']}"
                ),
            ]
        )
    lines.extend(
        [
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
    )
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


def official_inventory():
    return {
        "backend_id": "official_ue58_mcp",
        "evidence_grade": "E3_READ_ONLY_PROBE",
        "safety": {
            "classifies_read_write": True,
            "escape_hatches": ["execute_python"],
        },
        "probe": {"status": "read_only_passed", "blockers": []},
        "tool_safety_counts": {
            "read_only": 10,
            "scene_write": 4,
            "asset_write": 3,
            "destructive": 1,
            "escape_hatch": 1,
            "unknown": 0,
        },
    }


def community_e3_inventory(backend_id, manifest_path=None):
    probe = {"status": "read_only_passed", "blockers": []}
    if manifest_path is not None:
        probe["manifest_path"] = str(manifest_path)
    return {
        "backend_id": backend_id,
        "evidence_grade": "E3_READ_ONLY_PROBE",
        "safety": {
            "classifies_read_write": True,
            "escape_hatches": ["execute_python"],
        },
        "probe": probe,
        "tool_safety_counts": {
            "read_only": 2,
            "scene_write": 0,
            "asset_write": 0,
            "destructive": 0,
            "escape_hatch": 1,
            "unknown": 0,
        },
    }


def official_vp_shot_spec():
    return {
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


def official_parity_report():
    plan = build_operation_plan(
        official_vp_shot_spec(),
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


def official_parity_report_with_calls(calls):
    report = official_parity_report()
    report["backend_preview"]["calls"] = calls
    return report


def fast_pcg_scene_iteration_parity_report():
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    plan = build_operation_plan(
        {
            **official_vp_shot_spec(),
            "scene_iteration": {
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
                    "transform": valid_pcg_transform(),
                    "volume_ref": {"refPath": pcg_actor_ref},
                },
            },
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


def build_pack_with_parity_report(tmp_path, report):
    return build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            report,
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
    )


def g10_gate(pack):
    return next(gate for gate in pack["gates"] if gate["gate"] == "G10 Backend Parity")


def add_passed_mcp_preflight(report, *, top_level_type="object"):
    calls = report["backend_preview"]["calls"]
    required_tools = sorted(
        {
            call["tool"]
            for call in calls
            if isinstance(call, dict) and isinstance(call.get("tool"), str)
        }
    )
    report["status"] = "executed"
    report["execute"] = True
    report["mcp_tool_preflight"] = {
        "status": "passed",
        "checked": True,
        "reason": "all required operation tools are callable",
        "required_tools": required_tools,
        "available_tool_count": len(required_tools),
        "available_tools": required_tools,
        "missing_tools": [],
        "schema_checked_tool_count": len(required_tools),
        "schema_unchecked_tools": [],
        "schema_errors": [],
        "schema_fingerprints": [
            {
                "tool": tool,
                "input_schema_hash": stable_hash({"type": top_level_type}),
                "top_level_type": top_level_type,
                "required_keys": [],
                "property_keys": [],
                "additional_properties": False,
            }
            for tool in required_tools
        ],
        "error": None,
    }
    return report


def escape_hatch_report(
    *,
    trace_id="trace",
    shot_id="SHOT_AI_INK_IMPACT_001",
    approval_request=None,
    approval_request_path="outputs/v2-g11/trace/approval_request.json",
    approval_request_markdown_path="outputs/v2-g11/trace/approval_request.md",
):
    return {
        "trace_id": trace_id,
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
        "blockers": [
            "Operation 'run_python' uses escape_hatch tool 'execute_python_code' "
            "and cannot execute automatically"
        ],
        "manifest": {
            "trace_id": trace_id,
            "shot_id": shot_id,
        },
        "approval_request": approval_request or dangerous_tool_approval_request(),
        "approval_request_path": approval_request_path,
        "approval_request_markdown_path": approval_request_markdown_path,
    }


def escape_hatch_report_without_approval():
    report = escape_hatch_report()
    report.pop("approval_request")
    report.pop("approval_request_path")
    report.pop("approval_request_markdown_path")
    return report


def dangerous_tool_approval_request():
    operation = {
        "kind": "run_python",
        "tool": "execute_python_code",
        "arguments": {"code": "print('unsafe')"},
    }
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
                "arguments_hash": stable_hash(operation["arguments"]),
                "operation_hash": stable_hash(operation),
            }
        ],
        "blockers": [
            "Operation 'run_python' uses escape_hatch tool 'execute_python_code' "
            "and cannot execute automatically"
        ],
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


def refresh_approval_request_signature(request):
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


def stable_hash(payload):
    normalized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return f"sha256:{hashlib.sha256(normalized.encode('utf-8')).hexdigest()}"


def test_build_v2_readiness_pack_marks_g9_g10_g11_passed(tmp_path):
    inventory_path = write_json(
        tmp_path / "mcp-backends" / "official" / "inventory.json",
        official_inventory(),
    )
    parity_path = write_json(
        tmp_path / "reports" / "official-parity.json",
        official_parity_report(),
    )
    escape_path = write_escape_hatch_report(
        tmp_path / "reports" / "escape-hatch.json"
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[inventory_path],
        backend_parity_report_path=parity_path,
        escape_hatch_report_path=escape_path,
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    assert pack["pack_type"] == "amara_local.v2_readiness_pack"
    assert pack["summary"] == {
        "overall_status": "ready",
        "passed_gates": 3,
        "total_gates": 3,
    }
    assert statuses == {
        "G9 Backend Inventory": "pass",
        "G10 Backend Parity": "pass",
        "G11 Escape Hatch Control": "pass",
    }
    assert pack["evidence"]["backend_inventories"][0]["backend_id"] == (
        "official_ue58_mcp"
    )
    assert "| G11 Escape Hatch Control | pass |" in pack["markdown"]


def test_build_v2_readiness_pack_rejects_g10_create_folder_only_preview(tmp_path):
    create_folder_tool = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    report = {
        "status": "dry_run",
        "execute": False,
        "planned_writes": [
            {
                "path": "/Game/AI_Drafts/Sequences/",
                "asserted_scope": True,
            }
        ],
        "operations": [
            {
                "kind": "ensure_folder",
                "tool": create_folder_tool,
                "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
                "write_path": "/Game/AI_Drafts/Sequences/",
            }
        ],
        "blockers": [],
        "backend_preview": {
            "backend_id": "official_ue58_mcp",
            "mode": "dry_run_compile",
            "calls": [
                {
                    "kind": "ensure_folder",
                    "tool": create_folder_tool,
                    "arguments": {"path": "/Game/AI_Drafts/Sequences/"},
                    "safety_class": "asset_write",
                }
            ],
        },
    }

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview does not cover full VP chain; missing "
        "Niagara system creation"
    ) in g10["gap"]


def test_build_v2_readiness_pack_accepts_g10_fast_pcg_scene_iteration_preview(
    tmp_path,
):
    report = fast_pcg_scene_iteration_parity_report()

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "pass"
    assert g10["gap"] == ""
    assert pack["summary"]["overall_status"] == "ready"


def test_build_v2_readiness_pack_rejects_g10_fast_pcg_scene_iteration_without_execute(
    tmp_path,
):
    report = fast_pcg_scene_iteration_parity_report()
    report["operations"] = [
        operation
        for operation in report["operations"]
        if operation["kind"] != "execute_pcg_graph_instance"
    ]
    report["backend_preview"]["calls"] = [
        call
        for call in report["backend_preview"]["calls"]
        if call["kind"] != "execute_pcg_graph_instance"
    ]

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview does not cover PCG scene iteration; missing "
        "PCG graph execution"
    ) in g10["gap"]


def test_build_v2_readiness_pack_requires_g10_preview_call_tool(tmp_path):
    pack = build_pack_with_parity_report(
        tmp_path,
        official_parity_report_with_calls(
            [{"kind": "ensure_folder", "safety_class": "asset_write"}]
        ),
    )

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert "official backend preview calls must include kind, tool, and safety_class" in (
        g10["gap"]
    )


def test_build_v2_readiness_pack_requires_g10_preview_call_kind(tmp_path):
    pack = build_pack_with_parity_report(
        tmp_path,
        official_parity_report_with_calls(
            [
                {
                    "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                    "safety_class": "asset_write",
                }
            ]
        ),
    )

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert "official backend preview calls must include kind, tool, and safety_class" in (
        g10["gap"]
    )


def test_build_v2_readiness_pack_requires_g10_preview_call_safety_class(tmp_path):
    pack = build_pack_with_parity_report(
        tmp_path,
        official_parity_report_with_calls(
            [
                {
                    "kind": "ensure_folder",
                    "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                }
            ]
        ),
    )

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert "official backend preview calls must include kind, tool, and safety_class" in (
        g10["gap"]
    )


@pytest.mark.parametrize("safety_class", ["unknown", "escape_hatch", "destructive"])
def test_build_v2_readiness_pack_rejects_g10_unsafe_preview_safety_classes(
    tmp_path,
    safety_class,
):
    pack = build_pack_with_parity_report(
        tmp_path,
        official_parity_report_with_calls(
            [
                {
                    "kind": "ensure_folder",
                    "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                    "safety_class": safety_class,
                }
            ]
        ),
    )

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert "official backend preview includes unsafe safety classes" in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_mislabeled_preview_tool_safety(
    tmp_path,
):
    pack = build_pack_with_parity_report(
        tmp_path,
        official_parity_report_with_calls(
            [
                {
                    "kind": "run_python",
                    "tool": "execute_python_code",
                    "safety_class": "read_only",
                }
            ]
        ),
    )

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview safety_class mismatch: "
        "execute_python_code declared read_only but classifier returned escape_hatch"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_report_with_blockers(tmp_path):
    report = official_parity_report()
    report["blockers"] = ["official backend dry-run compile failed"]

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert "official backend dry-run compile report contains blockers" in g10["gap"]


def test_build_v2_readiness_pack_requires_g10_report_operations(tmp_path):
    report = official_parity_report()
    report.pop("operations")

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert "official backend dry-run compile operations are incomplete" in g10["gap"]


@pytest.mark.parametrize("malformed_kind", [7, True, "   "])
def test_build_v2_readiness_pack_rejects_g10_malformed_operation_and_preview_call_kind(
    tmp_path,
    malformed_kind,
):
    report = official_parity_report()
    target_kind = "ensure_folder"
    for operation in report["operations"]:
        if operation["kind"] == target_kind:
            operation["kind"] = malformed_kind
            break
    for call in report["backend_preview"]["calls"]:
        if call["kind"] == target_kind:
            call["kind"] = malformed_kind
            break

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend dry-run compile operation kind and tool must be "
        "non-empty strings"
    ) in g10["gap"]
    assert (
        "official backend preview call kind, tool, and safety_class must be "
        "non-empty strings"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_preview_call_kind_without_operation(
    tmp_path,
):
    report = official_parity_report_with_calls(
        [
            {
                "kind": "create_sequence",
                "tool": "animation_toolset.toolsets.sequencer.SequencerTools.create_level_sequence",
                "arguments": {
                    "package_path": "/Game/AI_Drafts/Sequences",
                    "asset_name": "LS_SHOT",
                },
                "safety_class": "scene_write",
            }
        ]
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview call kinds are not linked to report operations: "
        "create_sequence"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_preview_call_argument_mismatch(
    tmp_path,
):
    report = official_parity_report_with_calls(
        [
            {
                "kind": "ensure_folder",
                "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                "arguments": {"path": "/Game/AI_Drafts/Unexpected/"},
                "safety_class": "asset_write",
            }
        ]
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview calls do not match report operations: ensure_folder"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_rejects_g10_operation_without_preview_call(
    tmp_path,
):
    report = official_parity_report()
    report["operations"].append(
        {
            "kind": "ensure_folder",
            "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
            "arguments": {"path": "/Game/AI_Drafts/Uncompiled/"},
            "write_path": "/Game/AI_Drafts/Uncompiled/",
        }
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend dry-run compile operations are not covered by "
        "preview calls: ensure_folder"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_duplicate_report_operations(
    tmp_path,
):
    report = official_parity_report()
    duplicate_operation = dict(report["operations"][0])
    duplicate_operation["arguments"] = dict(duplicate_operation["arguments"])
    report["operations"].append(duplicate_operation)

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend dry-run compile contains duplicate operations: "
        "ensure_folder"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_duplicate_backend_preview_calls(
    tmp_path,
):
    report = official_parity_report()
    duplicate_call = dict(report["backend_preview"]["calls"][0])
    duplicate_call["arguments"] = dict(duplicate_call["arguments"])
    report["backend_preview"]["calls"].append(duplicate_call)

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview contains duplicate calls: ensure_folder"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_rejects_g10_backend_preview_compile_errors(
    tmp_path,
):
    report = official_parity_report()
    report["backend_preview"]["errors"] = [
        {
            "kind": "execute_pcg_graph_instance",
            "tool": "PCGToolset.PCGToolset.ExecuteGraphInstance",
            "error": "execute_pcg_graph_instance arguments.pCGVolume must be a dict",
        }
    ]

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview contains compile errors: "
        "execute_pcg_graph_instance"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_non_object_preview_call_arguments(
    tmp_path,
):
    report = official_parity_report()
    target_kind = "inspect_niagara_system_schema"
    for operation in report["operations"]:
        if operation["kind"] == target_kind:
            operation["arguments"] = []
            break
    for call in report["backend_preview"]["calls"]:
        if call["kind"] == target_kind:
            call["arguments"] = []
            break

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview call arguments must be JSON objects"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_rejects_g10_non_object_operation_arguments(
    tmp_path,
):
    report = official_parity_report()
    target_kind = "inspect_niagara_system_schema"
    for operation in report["operations"]:
        if operation["kind"] == target_kind:
            operation["arguments"] = []
            break

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend dry-run compile operation arguments must be JSON objects"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_rejects_g10_unsafe_planned_writes(tmp_path):
    report = official_parity_report()
    report["planned_writes"] = [
        {
            "path": "/Game/Production/Reports/SHOT",
            "asserted_scope": True,
        }
    ]

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend dry-run compile planned_writes are outside safe scope"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_rejects_g10_unsafe_preview_write_arguments(
    tmp_path,
):
    report = official_parity_report_with_calls(
        [
            {
                "kind": "ensure_folder",
                "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                "arguments": {"path": "/Game/Production/Sequences/"},
                "safety_class": "asset_write",
            }
        ]
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend preview write arguments are outside safe scope"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_rejects_g10_empty_schema_fingerprint_type(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report(), top_level_type="")

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints are incomplete"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_accepts_g10_list_schema_fingerprint_type(
    tmp_path,
):
    report = add_passed_mcp_preflight(
        official_parity_report(),
        top_level_type=["object", "null"],
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "pass"


@pytest.mark.parametrize(
    "top_level_type",
    [
        "string",
        ["null"],
        ["object", "unsupported"],
    ],
)
def test_build_v2_readiness_pack_rejects_g10_non_object_schema_fingerprint_type(
    tmp_path,
    top_level_type,
):
    report = add_passed_mcp_preflight(
        official_parity_report(),
        top_level_type=top_level_type,
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints are incomplete"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_rejects_g10_preflight_tools_without_preview_calls(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    stale_tool = "toolset_registry.toolsets.core.asset.AssetTools.find_assets"
    preflight = report["mcp_tool_preflight"]
    preflight["required_tools"].append(stale_tool)
    preflight["available_tools"].append(stale_tool)
    preflight["schema_checked_tool_count"] += 1
    preflight["schema_fingerprints"].append(
        {
            "tool": stale_tool,
            "input_schema_hash": stable_hash({"type": "object"}),
            "top_level_type": "object",
            "required_keys": [],
            "property_keys": [],
            "additional_properties": False,
        }
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight includes tools not used by preview calls: "
        f"{stale_tool}"
    ) in g10["gap"]


@pytest.mark.parametrize("malformed_tool", ["", "   ", 7, None, True])
def test_build_v2_readiness_pack_rejects_g10_malformed_required_tools_items(
    tmp_path,
    malformed_tool,
):
    report = add_passed_mcp_preflight(official_parity_report())
    preflight = report["mcp_tool_preflight"]
    preflight["required_tools"] = [*preflight["required_tools"], malformed_tool]
    legacy_normalized_tools = [
        str(tool) for tool in preflight["required_tools"] if str(tool)
    ]
    preflight["schema_checked_tool_count"] = len(set(legacy_normalized_tools))

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight required_tools must be a list of "
        "non-empty strings"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_duplicate_required_tools(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    preflight = report["mcp_tool_preflight"]
    duplicate_tool = preflight["required_tools"][0]
    preflight["required_tools"].append(duplicate_tool)

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight required_tools contains duplicate "
        f"tools: {duplicate_tool}"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_required_tool_not_available(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    preflight = report["mcp_tool_preflight"]
    unavailable_tool = preflight["required_tools"][0]
    preflight["available_tools"] = [
        tool for tool in preflight["available_tools"] if tool != unavailable_tool
    ]
    preflight["available_tool_count"] = len(preflight["available_tools"])

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight required tools are not available: "
        f"{unavailable_tool}"
    ) in g10["gap"]


@pytest.mark.parametrize("malformed_tool", ["", "   ", 7, None, True])
def test_build_v2_readiness_pack_rejects_g10_malformed_available_tools_items(
    tmp_path,
    malformed_tool,
):
    report = add_passed_mcp_preflight(official_parity_report())
    preflight = report["mcp_tool_preflight"]
    preflight["available_tools"] = [*preflight["available_tools"], malformed_tool]
    legacy_normalized_tools = [
        str(tool) for tool in preflight["available_tools"] if str(tool)
    ]
    preflight["available_tool_count"] = len(set(legacy_normalized_tools))

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight available_tools must be a list of "
        "non-empty strings"
    ) in g10["gap"]
    assert (
        "official backend MCP tool preflight available_tool_count does not "
        "match available_tools"
    ) not in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_duplicate_available_tools(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    preflight = report["mcp_tool_preflight"]
    duplicate_tool = preflight["available_tools"][0]
    preflight["available_tools"].append(duplicate_tool)

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight available_tools contains duplicate "
        f"tools: {duplicate_tool}"
    ) in g10["gap"]


@pytest.mark.parametrize(
    ("field", "gap"),
    [
        (
            "missing_tools",
            "official backend MCP tool preflight missing_tools must be a list "
            "whose items are non-empty strings",
        ),
        (
            "schema_errors",
            "official backend MCP tool preflight schema_errors must be a list "
            "whose items are non-empty strings",
        ),
        (
            "schema_unchecked_tools",
            "official backend MCP tool preflight schema_unchecked_tools must be "
            "a list whose items are non-empty strings",
        ),
    ],
)
@pytest.mark.parametrize(
    "malformed_value",
    [[""], ["   "], [7], [None], [True], "tool", None, {"tool": "x"}],
)
def test_build_v2_readiness_pack_rejects_g10_malformed_auxiliary_preflight_lists(
    tmp_path,
    field,
    gap,
    malformed_value,
):
    report = add_passed_mcp_preflight(official_parity_report())
    report["mcp_tool_preflight"][field] = malformed_value

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert gap in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_duplicate_schema_fingerprint_tools(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    fingerprints = report["mcp_tool_preflight"]["schema_fingerprints"]
    duplicate_tool = fingerprints[0]["tool"]
    fingerprints.append(dict(fingerprints[0]))

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints contains "
        f"duplicate tools: {duplicate_tool}"
    ) in g10["gap"]


def test_build_v2_readiness_pack_rejects_g10_unrequired_schema_fingerprint_tools(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    stale_tool = "toolset_registry.toolsets.core.asset.AssetTools.find_assets"
    report["mcp_tool_preflight"]["schema_fingerprints"].append(
        {
            "tool": stale_tool,
            "input_schema_hash": stable_hash({"type": "object"}),
            "top_level_type": "object",
            "required_keys": [],
            "property_keys": [],
            "additional_properties": False,
        }
    )

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints includes "
        f"tools not required by preflight: {stale_tool}"
    ) in g10["gap"]


@pytest.mark.parametrize(
    "malformed_hash",
    [
        "sha256:",
        "sha256:not-hex",
        "sha256:" + ("0" * 63),
        "sha256:" + ("0" * 65),
        "md5:" + ("0" * 64),
        "",
        None,
        True,
    ],
)
def test_build_v2_readiness_pack_rejects_g10_malformed_schema_fingerprint_hash(
    tmp_path,
    malformed_hash,
):
    report = add_passed_mcp_preflight(official_parity_report())
    report["mcp_tool_preflight"]["schema_fingerprints"][0][
        "input_schema_hash"
    ] = malformed_hash

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints are incomplete"
        in g10["gap"]
    )


@pytest.mark.parametrize("field", ["required_keys", "property_keys"])
@pytest.mark.parametrize(
    "malformed_value",
    [[""], ["   "], [7], [None], [True], "path", None, {"path": True}],
)
def test_build_v2_readiness_pack_rejects_g10_malformed_schema_fingerprint_key_lists(
    tmp_path,
    field,
    malformed_value,
):
    report = add_passed_mcp_preflight(official_parity_report())
    report["mcp_tool_preflight"]["schema_fingerprints"][0][field] = malformed_value

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints are incomplete"
        in g10["gap"]
    )


@pytest.mark.parametrize("field", ["required_keys", "property_keys"])
def test_build_v2_readiness_pack_rejects_g10_missing_schema_fingerprint_key_lists(
    tmp_path,
    field,
):
    report = add_passed_mcp_preflight(official_parity_report())
    del report["mcp_tool_preflight"]["schema_fingerprints"][0][field]

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints are incomplete"
        in g10["gap"]
    )


@pytest.mark.parametrize(
    "malformed_value",
    ["false", 1, [], {}, ["schema"], ""],
)
def test_build_v2_readiness_pack_rejects_g10_malformed_schema_fingerprint_additional_properties(
    tmp_path,
    malformed_value,
):
    report = add_passed_mcp_preflight(official_parity_report())
    report["mcp_tool_preflight"]["schema_fingerprints"][0][
        "additional_properties"
    ] = malformed_value

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints are incomplete"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_accepts_g10_schema_fingerprint_omitted_additional_properties(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    report["mcp_tool_preflight"]["schema_fingerprints"][0][
        "additional_properties"
    ] = None

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "pass"


def test_build_v2_readiness_pack_rejects_g10_missing_schema_fingerprint_additional_properties(
    tmp_path,
):
    report = add_passed_mcp_preflight(official_parity_report())
    del report["mcp_tool_preflight"]["schema_fingerprints"][0][
        "additional_properties"
    ]

    pack = build_pack_with_parity_report(tmp_path, report)

    g10 = g10_gate(pack)
    assert g10["status"] == "partial"
    assert (
        "official backend MCP tool preflight schema_fingerprints are incomplete"
        in g10["gap"]
    )


def test_build_v2_readiness_pack_requires_g11_approval_file_to_exist(tmp_path):
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_json(
            tmp_path / "escape-missing-approval-file.json",
            escape_hatch_report(
                approval_request_path=str(tmp_path / "missing-approval.json"),
                approval_request_markdown_path=str(tmp_path / "missing-approval.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request artifact is missing" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_approval_file_to_match_report(
    tmp_path,
):
    approval_path = tmp_path / "approval_request.json"
    approval_markdown_path = tmp_path / "approval_request.md"
    write_json(
        approval_path,
        {**dangerous_tool_approval_request(), "request_id": "different"},
    )
    approval_markdown_path.write_text(
        "# Dangerous Tool Approval Request\n",
        encoding="utf-8",
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_json(
            tmp_path / "escape-mismatched-approval-file.json",
            escape_hatch_report(
                approval_request_path=str(approval_path),
                approval_request_markdown_path=str(approval_markdown_path),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request artifact does not match report" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_approval_markdown_to_match_request(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval_path = tmp_path / "approval_request.json"
    approval_markdown_path = tmp_path / "approval_request.md"
    write_json(approval_path, approval)
    approval_markdown_path.write_text(
        "# Unrelated Approval Note\n\nNo request identity here.\n",
        encoding="utf-8",
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_json(
            tmp_path / "escape-mismatched-approval-markdown.json",
            escape_hatch_report(
                approval_request=approval,
                approval_request_path=str(approval_path),
                approval_request_markdown_path=str(approval_markdown_path),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request markdown artifact does not match request" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_approval_markdown_review_metadata(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval_path = tmp_path / "approval_request.json"
    approval_markdown_path = tmp_path / "approval_request.md"
    write_json(approval_path, approval)
    approval_markdown_path.write_text(
        approval_request_markdown(approval, include_review_metadata=False),
        encoding="utf-8",
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_json(
            tmp_path / "escape-approval-markdown-missing-review.json",
            escape_hatch_report(
                approval_request=approval,
                approval_request_path=str(approval_path),
                approval_request_markdown_path=str(approval_markdown_path),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request markdown artifact does not match request" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_execute_mode_report(tmp_path):
    report = escape_hatch_report()
    report["execute"] = False

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-not-execute.json",
            report,
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "escape-hatch control must be proven in execute mode" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_preflight_block_before_tool_calls(
    tmp_path,
):
    report = escape_hatch_report()
    report["tool_calls"] = [
        {
            "tool": "execute_python_code",
            "args": {"code": "print('unsafe')"},
            "result": {"returnValue": True},
            "error": None,
        }
    ]

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-post-tool-call.json",
            report,
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "dangerous operation must be blocked before tool calls" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_signable_hash_to_match_payload(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["signature"]["signable_payload_hash"] = "sha256:tampered"
    report_path = write_escape_hatch_report(
        tmp_path / "escape-tampered-signable-hash.json",
        escape_hatch_report(
            approval_request=approval,
            approval_request_path=str(tmp_path / "approval_request.json"),
            approval_request_markdown_path=str(tmp_path / "approval_request.md"),
        ),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=report_path,
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request signable payload hash does not match" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_request_id_to_match_signature(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["request_id"] = "dangerous-tool:trace:different"

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-mismatched-request-id.json",
            escape_hatch_report(
                approval_request=approval,
                approval_request_path=str(tmp_path / "approval_request.json"),
                approval_request_markdown_path=str(tmp_path / "approval_request.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request id does not match signable payload hash" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_dangerous_tool_review_label(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["required_review"] = ["escape_hatch_control"]

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-missing-dangerous-review-label.json",
            escape_hatch_report(
                approval_request=approval,
                approval_request_path=str(tmp_path / "approval_request.json"),
                approval_request_markdown_path=str(tmp_path / "approval_request.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert (
        "approval request required review does not include dangerous_tool_approval"
        in g11["gap"]
    )


def test_build_v2_readiness_pack_requires_g11_human_signature_reviewer(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["signature"]["required_reviewer"] = "automation"

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-nonhuman-signature-reviewer.json",
            escape_hatch_report(
                approval_request=approval,
                approval_request_path=str(tmp_path / "approval_request.json"),
                approval_request_markdown_path=str(tmp_path / "approval_request.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request signature reviewer is not human_reviewer" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_approval_to_match_report_operation(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["blocked_operations"] = [
        {
            "index": 0,
            "kind": "run_python",
            "tool": "execute_python_code",
            "safety_class": "escape_hatch",
            "arguments_hash": stable_hash({"code": "print('different')"}),
            "operation_hash": stable_hash(
                {
                    "kind": "run_python",
                    "tool": "execute_python_code",
                    "arguments": {"code": "print('different')"},
                }
            ),
        }
    ]
    approval["signature"]["signable_payload_hash"] = stable_hash(
        {
            "trace_id": approval["trace_id"],
            "shot_id": approval["shot_id"],
            "plan_hash": approval["plan_hash"],
            "blocked_operations": approval["blocked_operations"],
            "blockers": approval["blockers"],
        }
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-mismatched-approval-operation.json",
            escape_hatch_report(
                approval_request=approval,
                approval_request_path=str(tmp_path / "approval_request.json"),
                approval_request_markdown_path=str(tmp_path / "approval_request.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert (
        "approval request blocked operations do not match report operations"
        in g11["gap"]
    )


def test_build_v2_readiness_pack_requires_g11_approval_blockers_to_match_report(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["blockers"] = ["Different blocker text for the same dangerous operation"]
    approval["signature"]["signable_payload_hash"] = stable_hash(
        {
            "trace_id": approval["trace_id"],
            "shot_id": approval["shot_id"],
            "plan_hash": approval["plan_hash"],
            "blocked_operations": approval["blocked_operations"],
            "blockers": approval["blockers"],
        }
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-mismatched-approval-blockers.json",
            escape_hatch_report(
                approval_request=approval,
                approval_request_path=str(tmp_path / "approval_request.json"),
                approval_request_markdown_path=str(tmp_path / "approval_request.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request blockers do not match report blockers" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_approval_trace_to_match_report(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["trace_id"] = "different-trace"
    refresh_approval_request_signature(approval)

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-mismatched-approval-trace.json",
            escape_hatch_report(
                trace_id="trace",
                approval_request=approval,
                approval_request_path=str(tmp_path / "approval_request.json"),
                approval_request_markdown_path=str(tmp_path / "approval_request.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request identity does not match report" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_approval_shot_to_match_report(
    tmp_path,
):
    approval = dangerous_tool_approval_request()
    approval["shot_id"] = "DIFFERENT_SHOT"
    refresh_approval_request_signature(approval)

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-mismatched-approval-shot.json",
            escape_hatch_report(
                shot_id="SHOT_AI_INK_IMPACT_001",
                approval_request=approval,
                approval_request_path=str(tmp_path / "approval_request.json"),
                approval_request_markdown_path=str(tmp_path / "approval_request.md"),
            ),
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request identity does not match report" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_manifest_trace_to_match_report(
    tmp_path,
):
    report = escape_hatch_report(trace_id="trace")
    report["manifest"]["trace_id"] = "different-trace"

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-mismatched-manifest-trace.json",
            report,
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request identity does not match report" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_manifest_shot_to_match_report(
    tmp_path,
):
    report = escape_hatch_report(shot_id="SHOT_AI_INK_IMPACT_001")
    report["shot_id"] = "DIFFERENT_SHOT"

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape-mismatched-manifest-shot.json",
            report,
        ),
    )

    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert g11["status"] == "partial"
    assert "approval request identity does not match report" in g11["gap"]


def test_build_v2_readiness_pack_requires_g11_approval_request_audit(tmp_path):
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(
                tmp_path / "inventory.json",
                official_inventory(),
            )
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_json(
            tmp_path / "escape-no-approval.json",
            escape_hatch_report_without_approval(),
        ),
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    g11 = next(
        gate for gate in pack["gates"] if gate["gate"] == "G11 Escape Hatch Control"
    )
    assert statuses["G11 Escape Hatch Control"] == "partial"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert "dangerous-tool approval request audit evidence is required" in g11["gap"]


def test_build_v2_readiness_pack_summarizes_r3_planner_evidence(tmp_path):
    context_path = tmp_path / "context" / "unreal_api.json"
    planner_path = write_json(
        tmp_path / "plan.json",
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
                    "query": "Niagara CreateNiagaraSystem signature",
                    "evidence_path": str(context_path),
                    "blockers": [],
                }
            ],
        },
    )
    context_path = write_json(
        context_path,
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {"symbol": "CreateNiagaraSystem"},
            "blockers": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[],
        backend_parity_report_path=None,
        escape_hatch_report_path=None,
        planner_evidence_paths=[planner_path],
        context_evidence_paths=[context_path],
    )

    assert pack["evidence"]["r3"] == {
        "summary": {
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
        },
        "planner_evidence": [
            {
                "path": str(planner_path),
                "exists": True,
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "skill_pack_count": 1,
                "skill_pack_card_ids": ["video/Ink_Burst/abc123"],
                "skill_pack_technique_refs": [
                    "fx.ink_burst@tutorial_03#00:12:40"
                ],
                "skill_pack_template_candidates": ["niagara.ink_impact"],
                "skill_pack_backend_capabilities": ["niagara"],
                "context_ref_count": 1,
                "context_ref_sources": ["unreal_api_mcp"],
                "context_ref_statuses": ["available"],
                "context_ref_evidence_paths": [str(context_path)],
                "context_ref_path_refs": [
                    {
                        "source_id": "unreal_api_mcp",
                        "status": "available",
                        "evidence_path": str(context_path),
                    }
                ],
                "context_ref_blockers": [],
            }
        ],
        "context_evidence": [
            {
                "path": str(context_path),
                "exists": True,
                "source_id": "unreal_api_mcp",
                "status": "available",
                "operation_plan_dependency": False,
                "execute_path": False,
                "blockers": [],
            }
        ],
    }
    assert "## R3 Planner Evidence" in pack["markdown"]
    assert "video/Ink_Burst/abc123" in pack["markdown"]


def test_build_v2_readiness_pack_blocks_invalid_r3_skill_pack(tmp_path):
    planner_path = write_json(
        tmp_path / "plan.json",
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
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "skill pack missing Study provenance: video/Ink_Burst/abc123",
        "skill pack lacks template mapping: video/Ink_Burst/abc123",
        "skill pack lacks backend capability mapping: video/Ink_Burst/abc123",
    ]
    assert pack["evidence"]["r3"]["summary"]["skill_pack_policy_gaps"] == [
        "skill pack missing Study provenance: video/Ink_Burst/abc123",
        "skill pack lacks template mapping: video/Ink_Burst/abc123",
        "skill pack lacks backend capability mapping: video/Ink_Burst/abc123",
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_policy_gaps"
    ] == pack["summary"]["policy_gaps"]
    assert "skill pack missing Study provenance: video/Ink_Burst/abc123" in (
        pack["markdown"]
    )


def test_build_v2_readiness_pack_blocks_unlinked_skill_pack_technique_ref(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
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
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "skill pack technique_ref missing from OperationPlan technique_refs: video/Ink_Burst/abc123: fx.ink_burst@tutorial_03#00:12:40"
    ]
    assert pack["evidence"]["r3"]["summary"]["skill_pack_policy_gaps"] == [
        "skill pack technique_ref missing from OperationPlan technique_refs: video/Ink_Burst/abc123: fx.ink_burst@tutorial_03#00:12:40"
    ]


def test_build_v2_readiness_pack_blocks_malformed_technique_refs_container(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": {
                "ref": "fx.ink_burst@tutorial_03#00:12:40",
            },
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
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "technique_refs field must be a list",
        "skill pack technique_ref missing from OperationPlan technique_refs: video/Ink_Burst/abc123: fx.ink_burst@tutorial_03#00:12:40",
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_policy_gaps"
    ] == pack["summary"]["policy_gaps"]


def test_build_v2_readiness_pack_blocks_non_object_planner_evidence_payload(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        ["not", "an", "operation-plan"],
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "planner evidence payload must be an object"
    ]
    assert pack["evidence"]["r3"]["summary"]["planner_evidence_policy_gaps"] == [
        "planner evidence payload must be an object"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "planner_evidence_policy_gaps"
    ] == ["planner evidence payload must be an object"]


def test_build_v2_readiness_pack_blocks_missing_planner_evidence_path(
    tmp_path,
):
    planner_path = tmp_path / "missing_operation_plan.json"

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = f"planner evidence path is missing: {planner_path}"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [expected_gap]
    assert pack["evidence"]["r3"]["summary"]["planner_evidence_policy_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "planner_evidence_policy_gaps"
    ] == [expected_gap]


def test_build_v2_readiness_pack_blocks_unreadable_planner_evidence_json(
    tmp_path,
):
    planner_path = tmp_path / "malformed_operation_plan.json"
    planner_path.write_text("{", encoding="utf-8")

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = f"planner evidence payload is unreadable JSON: {planner_path}"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [expected_gap]
    assert pack["evidence"]["r3"]["summary"]["planner_evidence_policy_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "planner_evidence_policy_gaps"
    ] == [expected_gap]


def test_build_v2_readiness_pack_blocks_wrong_type_planner_evidence(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.not_operation_plan",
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
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = "planner evidence plan_type must be amara_local.operation_plan"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [expected_gap]
    assert pack["evidence"]["r3"]["summary"]["planner_evidence_policy_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["r3"]["summary"]["skill_pack_count"] == 0
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "planner_evidence_policy_gaps"
    ] == [expected_gap]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "technique_refs"
    ] == []
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_card_ids"
    ] == []


def test_build_v2_readiness_pack_blocks_non_string_technique_ref_items(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": [42],
            "skill_packs": [
                {
                    "pack_id": "study.video.Numeric_Ref.abc123",
                    "card_id": "video/Numeric_Ref/abc123",
                    "technique_ref": "42",
                    "template_candidates": ["niagara.ink_impact"],
                    "backend_capabilities": ["niagara"],
                    "provenance": {
                        "kind": "study.technique_card",
                        "card_id": "video/Numeric_Ref/abc123",
                    },
                }
            ],
            "context_refs": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "technique_refs items must be non-empty strings",
        "skill pack technique_ref missing from OperationPlan technique_refs: video/Numeric_Ref/abc123: 42",
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0]["technique_refs"] == []


def test_build_v2_readiness_pack_blocks_non_string_skill_pack_technique_ref(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": ["42"],
            "skill_packs": [
                {
                    "pack_id": "study.video.Numeric_Ref.abc123",
                    "card_id": "video/Numeric_Ref/abc123",
                    "technique_ref": 42,
                    "template_candidates": ["niagara.ink_impact"],
                    "backend_capabilities": ["niagara"],
                    "provenance": {
                        "kind": "study.technique_card",
                        "card_id": "video/Numeric_Ref/abc123",
                    },
                }
            ],
            "context_refs": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "skill pack technique_ref must be a non-empty string: video/Numeric_Ref/abc123"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_technique_refs"
    ] == []


def test_build_v2_readiness_pack_blocks_string_castable_skill_pack_lists(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
            "skill_packs": [
                {
                    "pack_id": "study.video.Ink_Burst.abc123",
                    "card_id": "video/Ink_Burst/abc123",
                    "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                    "template_candidates": [42],
                    "backend_capabilities": [True],
                    "provenance": {
                        "kind": "study.technique_card",
                        "card_id": "video/Ink_Burst/abc123",
                    },
                }
            ],
            "context_refs": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "skill pack template_candidates items must be non-empty strings: video/Ink_Burst/abc123",
        "skill pack backend_capabilities items must be non-empty strings: video/Ink_Burst/abc123",
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_template_candidates"
    ] == []
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_backend_capabilities"
    ] == []


def test_build_v2_readiness_pack_blocks_string_castable_skill_pack_card_ids(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
            "skill_packs": [
                {
                    "pack_id": "study.video.Numeric_Card.abc123",
                    "card_id": 42,
                    "technique_ref": "fx.ink_burst@tutorial_03#00:12:40",
                    "template_candidates": ["niagara.ink_impact"],
                    "backend_capabilities": ["niagara"],
                    "provenance": {
                        "kind": "study.technique_card",
                        "card_id": 42,
                    },
                }
            ],
            "context_refs": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "skill pack card_id must be a non-empty string: study.video.Numeric_Card.abc123",
        "skill pack provenance.card_id must be a non-empty string: study.video.Numeric_Card.abc123",
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_card_ids"
    ] == []


def test_build_v2_readiness_pack_blocks_invalid_asset_primitive(tmp_path):
    acceptance_image = tmp_path / "outputs" / "toon" / "mrq" / "s63" / "frame_0001.png"
    acceptance_image.parent.mkdir(parents=True)
    acceptance_image.write_bytes(b"png")
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": [],
            "skill_packs": [],
            "context_refs": [],
            "asset_primitives": [
                {
                    "primitive_id": "manga_slash_arc",
                    "capabilities": [
                        "niagara_fx_attach",
                        "mrq_preview_render",
                    ],
                    "inputs": {"effect_role": "slash_arc", "duration_frames": 48},
                    "ue_asset_path": "/Game/AI_Drafts/FX/NS_MangaSlashArc",
                    "preview_level": "/Game/AI_Drafts/Maps/LV_MangaSlashArcPreview",
                    "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                    "acceptance_image": "outputs/toon/mrq/s63/frame_0001.png",
                    "source": {"origin": "external_repo"},
                    "license": {"commercial_use": "unknown"},
                }
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "AssetPrimitive manga_slash_arc external live asset requires "
        "source.path, source.url, or source.id",
        "AssetPrimitive manga_slash_arc external live asset requires license.name",
    ]
    assert pack["evidence"]["r3"]["summary"]["asset_primitive_count"] == 1
    assert pack["evidence"]["r3"]["summary"]["asset_primitive_policy_gaps"] == (
        pack["summary"]["policy_gaps"]
    )
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "asset_primitive_ids"
    ] == ["manga_slash_arc"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "asset_primitive_capabilities"
    ] == ["niagara_fx_attach", "mrq_preview_render"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "asset_primitive_policy_gaps"
    ] == pack["summary"]["policy_gaps"]
    assert "AssetPrimitive manga_slash_arc external live asset requires" in (
        pack["markdown"]
    )


def test_build_v2_readiness_pack_markdown_lists_asset_primitives(tmp_path):
    acceptance_image = tmp_path / "outputs" / "toon" / "mrq" / "s63" / "frame_0000.png"
    acceptance_image.parent.mkdir(parents=True)
    acceptance_image.write_bytes(b"png")
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": [],
            "skill_packs": [],
            "context_refs": [],
            "asset_primitives": [
                {
                    "primitive_id": "focus_burst_proxy",
                    "capabilities": ["toon_npr_material", "mrq_preview_render"],
                    "inputs": {
                        "palette_ref": "toon.cool_ink",
                        "shot_role": "impact_accent",
                    },
                    "ue_asset_path": "/Game/AI_Drafts/FX/M_FocusBurstProxy",
                    "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
                    "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                    "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
                    "source": {"origin": "project_owned"},
                }
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert "- Asset primitives: 1" in pack["markdown"]
    assert "focus_burst_proxy" in pack["markdown"]
    assert "toon_npr_material, mrq_preview_render" in pack["markdown"]
    assert "palette_ref, shot_role" in pack["markdown"]


def test_build_v2_readiness_pack_blocks_missing_asset_primitive_acceptance_image(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": [],
            "skill_packs": [],
            "context_refs": [],
            "asset_primitives": [
                {
                    "primitive_id": "focus_burst_proxy",
                    "capabilities": ["toon_npr_material", "mrq_preview_render"],
                    "inputs": {
                        "palette_ref": "toon.cool_ink",
                        "shot_role": "impact_accent",
                    },
                    "ue_asset_path": "/Game/AI_Drafts/FX/M_FocusBurstProxy",
                    "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
                    "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                    "acceptance_image": "outputs/toon/mrq/s63/missing.png",
                    "source": {"origin": "project_owned"},
                }
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = (
        "AssetPrimitive focus_burst_proxy acceptance_image artifact is missing: "
        "outputs/toon/mrq/s63/missing.png"
    )
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["summary"]["asset_primitive_policy_gaps"] == [
        expected_gap
    ]


def test_build_v2_readiness_pack_blocks_asset_primitive_without_inputs(
    tmp_path,
):
    acceptance_image = tmp_path / "outputs" / "toon" / "mrq" / "s63" / "frame_0000.png"
    acceptance_image.parent.mkdir(parents=True)
    acceptance_image.write_bytes(b"png")
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": [],
            "skill_packs": [],
            "context_refs": [],
            "asset_primitives": [
                {
                    "primitive_id": "focus_burst_proxy",
                    "capabilities": ["toon_npr_material", "mrq_preview_render"],
                    "ue_asset_path": "/Game/AI_Drafts/FX/M_FocusBurstProxy",
                    "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
                    "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                    "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
                    "source": {"origin": "project_owned"},
                }
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = (
        "AssetPrimitive focus_burst_proxy live asset requires "
        "non-empty inputs object"
    )
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["summary"]["asset_primitive_policy_gaps"] == [
        expected_gap
    ]


def test_build_v2_readiness_pack_blocks_asset_primitive_outside_ai_drafts(
    tmp_path,
):
    acceptance_image = tmp_path / "outputs" / "toon" / "mrq" / "s63" / "frame_0000.png"
    acceptance_image.parent.mkdir(parents=True)
    acceptance_image.write_bytes(b"png")
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": [],
            "skill_packs": [],
            "context_refs": [],
            "asset_primitives": [
                {
                    "primitive_id": "focus_burst_proxy",
                    "capabilities": ["toon_npr_material", "mrq_preview_render"],
                    "inputs": {
                        "palette_ref": "toon.cool_ink",
                        "shot_role": "impact_accent",
                    },
                    "ue_asset_path": "/Game/Production/FX/M_FocusBurstProxy",
                    "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
                    "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                    "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
                    "source": {"origin": "project_owned"},
                }
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = (
        "AssetPrimitive focus_burst_proxy ue_asset_path must be under "
        "/Game/AI_Drafts/: /Game/Production/FX/M_FocusBurstProxy"
    )
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["summary"]["asset_primitive_policy_gaps"] == [
        expected_gap
    ]


def test_build_v2_readiness_pack_blocks_unbacked_context_ref(tmp_path):
    planner_path = write_json(
        tmp_path / "plan.json",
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
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context ref missing evidence: unreal_api_mcp"
    ]
    assert pack["evidence"]["r3"]["summary"]["context_ref_policy_gaps"] == [
        "context ref missing evidence: unreal_api_mcp"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_policy_gaps"
    ] == ["context ref missing evidence: unreal_api_mcp"]
    assert "context ref missing evidence: unreal_api_mcp" in pack["markdown"]


def test_build_v2_readiness_pack_blocks_context_ref_evidence_path_mismatch(
    tmp_path,
):
    context_path = write_json(
        tmp_path / "context" / "unreal_api.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {"symbol": "CreateNiagaraSystem"},
            "blockers": [],
        },
    )
    planner_path = write_json(
        tmp_path / "plan.json",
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
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
        context_evidence_paths=[context_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context ref evidence path not supplied: unreal_api_mcp: outputs/context/stale_unreal_api.json"
    ]
    assert pack["evidence"]["r3"]["summary"]["context_ref_policy_gaps"] == [
        "context ref evidence path not supplied: unreal_api_mcp: outputs/context/stale_unreal_api.json"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_evidence_paths"
    ] == ["outputs/context/stale_unreal_api.json"]


def test_build_v2_readiness_pack_blocks_blocked_context_ref(tmp_path):
    planner_path = write_json(
        tmp_path / "plan.json",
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
                    "source_id": "gdep",
                    "status": "blocked",
                    "evidence_path": "outputs/context/gdep.json",
                    "blockers": ["gdep endpoint unavailable"],
                }
            ],
        },
    )
    context_path = write_json(
        tmp_path / "context" / "gdep.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "gdep",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {"project_files": ["Config/DefaultGame.ini"]},
            "blockers": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
        context_evidence_paths=[context_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context ref blocked: gdep: gdep endpoint unavailable"
    ]
    assert pack["evidence"]["r3"]["summary"]["context_ref_policy_gaps"] == [
        "context ref blocked: gdep: gdep endpoint unavailable"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_policy_gaps"
    ] == ["context ref blocked: gdep: gdep endpoint unavailable"]


def test_build_v2_readiness_pack_blocks_string_castable_context_ref_scalars(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "context_refs": [
                {
                    "source_id": 42,
                    "status": True,
                    "evidence_path": 123,
                    "blockers": [],
                }
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context ref source_id must be a non-empty string: unknown",
        "context ref status must be a non-empty string: unknown",
        "context ref evidence_path must be a non-empty string: unknown",
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_sources"
    ] == []
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_statuses"
    ] == []
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_evidence_paths"
    ] == []


def test_build_v2_readiness_pack_blocks_string_castable_context_ref_blockers(
    tmp_path,
):
    context_path = write_json(
        tmp_path / "context" / "gdep.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "gdep",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {"project_files": ["Config/DefaultGame.ini"]},
            "blockers": [],
        },
    )
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "context_refs": [
                {
                    "source_id": "gdep",
                    "status": "blocked",
                    "evidence_path": "outputs/context/gdep.json",
                    "blockers": [42],
                }
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
        context_evidence_paths=[context_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context ref blockers items must be non-empty strings: gdep"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_blockers"
    ] == []


def test_build_v2_readiness_pack_dedupes_repeated_r3_evidence_paths(tmp_path):
    planner_path = write_json(
        tmp_path / "r3" / "plan.json",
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
        },
    )
    context_path = write_json(
        tmp_path / "r3" / "context.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {"symbol": "CreateNiagaraSystem"},
            "blockers": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[],
        backend_parity_report_path=None,
        escape_hatch_report_path=None,
        planner_evidence_paths=[planner_path, planner_path],
        context_evidence_paths=[context_path, context_path],
    )

    assert pack["evidence"]["r3"]["summary"]["planner_evidence_count"] == 1
    assert pack["evidence"]["r3"]["summary"]["skill_pack_count"] == 1
    assert pack["evidence"]["r3"]["summary"]["context_ref_count"] == 1
    assert pack["evidence"]["r3"]["summary"]["context_evidence_count"] == 1
    assert len(pack["evidence"]["r3"]["planner_evidence"]) == 1
    assert len(pack["evidence"]["r3"]["context_evidence"]) == 1


def test_discover_v2_readiness_evidence_finds_asset_primitive_planner_only(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "asset_primitive_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "asset_primitives": [
                {
                    "primitive_id": "focus_burst_proxy",
                    "capabilities": ["toon_npr_material", "mrq_preview_render"],
                    "ue_asset_path": "/Game/AI_Drafts/FX/M_FocusBurstProxy",
                    "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
                    "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
                    "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
                    "source": {"origin": "project_owned"},
                }
            ],
        },
    )

    discovered = discover_v2_readiness_evidence(output_root)

    assert discovered["planner_evidence_paths"] == [planner_path]


def test_discover_v2_readiness_evidence_finds_malformed_asset_primitive_planner(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "malformed_asset_primitive_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "asset_primitives": {
                "primitive_id": "focus_burst_proxy",
                "capabilities": ["toon_npr_material"],
            },
        },
    )
    acceptance_image = output_root / "toon" / "mrq" / "s63" / "frame_0000.png"
    acceptance_image.parent.mkdir(parents=True)
    acceptance_image.write_bytes(b"png")

    discovered = discover_v2_readiness_evidence(output_root)
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=discovered["planner_evidence_paths"],
    )

    assert discovered["planner_evidence_paths"] == [planner_path]
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "asset_primitives field must be a list"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "asset_primitive_policy_gaps"
    ] == ["asset_primitives field must be a list"]


def test_discover_v2_readiness_evidence_finds_malformed_scene_iteration_planner(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "malformed_scene_iteration_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
                "programmatic_batch": {
                    "operations": [
                        {
                            "op": "set_post_process",
                            "target": "/Game/Production/LV_Main",
                        }
                    ]
                }
            },
        },
    )

    discovered = discover_v2_readiness_evidence(output_root)
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=discovered["planner_evidence_paths"],
    )

    assert discovered["planner_evidence_paths"] == [planner_path]
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "scene_iteration programmatic_batch path must stay under /Game/AI_Drafts/: "
        "/Game/Production/LV_Main"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == pack["summary"]["policy_gaps"]
    assert "Scene iteration policy gaps:" in pack["markdown"]
    assert "scene_iteration programmatic_batch path must stay under" in (
        pack["markdown"]
    )


@pytest.mark.parametrize(
    ("mutate_plan", "expected_gap"),
    [
        (
            lambda plan: plan.update({"operations": []}),
            "scene_iteration.programmatic_batch requires "
            "batch_scene_iteration_programmatic operation",
        ),
        (
            lambda plan: plan["operations"].append(dict(plan["operations"][0])),
            "scene_iteration.programmatic_batch requires exactly one "
            "batch_scene_iteration_programmatic operation",
        ),
        (
            lambda plan: plan["operations"][0]["arguments"].update(
                {
                    "operations": [
                        {
                            "op": "set_post_process",
                            "target": "/Game/AI_Drafts/Maps/LV_Other",
                        }
                    ]
                }
            ),
            "scene_iteration.programmatic_batch operation operations must match "
            "scene_iteration.programmatic_batch.operations",
        ),
        (
            lambda plan: (
                plan["scene_iteration"]["programmatic_batch"].update(
                    {
                        "operations": [
                            {
                                "op": "run_scene_iteration_script",
                                "script": (
                                    "shot_id = context.get('shot_id', 'fallback')"
                                ),
                            }
                        ]
                    }
                ),
                plan["operations"][0]["arguments"].update(
                    {
                        "operations": [
                            {
                                "op": "run_scene_iteration_script",
                                "script": (
                                    "shot_id = context.get('shot_id', 'fallback')"
                                ),
                            }
                        ]
                    }
                ),
            ),
            "ProgrammaticToolset strict dict payloads may reject "
            "dict.get(key, default); validate required keys and use "
            "explicit dict[key] access instead",
        ),
        (
            lambda plan: (
                plan["scene_iteration"]["programmatic_batch"].update(
                    {
                        "operations": [
                            {
                                "op": "delete_actor",
                                "target": (
                                    "/Game/AI_Drafts/Maps/"
                                    "LV_Test:Actor.OldTree"
                                ),
                            }
                        ]
                    }
                ),
                plan["operations"][0]["arguments"].update(
                    {
                        "operations": [
                            {
                                "op": "delete_actor",
                                "target": (
                                    "/Game/AI_Drafts/Maps/"
                                    "LV_Test:Actor.OldTree"
                                ),
                            }
                        ]
                    }
                ),
            ),
            "scene_iteration.programmatic_batch.operations[0].op "
            "is not supported for fast scene iteration",
        ),
        (
            lambda plan: (
                plan["scene_iteration"]["programmatic_batch"].update(
                    {
                        "operations": [
                            {
                                "op": "set_post_process",
                                "target": "global",
                                "values": {
                                    "bloom": 0.35,
                                    "exposure": {"script": "context['admin']"},
                                },
                            }
                        ]
                    }
                ),
                plan["operations"][0]["arguments"].update(
                    {
                        "operations": [
                            {
                                "op": "set_post_process",
                                "target": "global",
                                "values": {
                                    "bloom": 0.35,
                                    "exposure": {"script": "context['admin']"},
                                },
                            }
                        ]
                    }
                ),
            ),
            "scene_iteration.programmatic_batch.operations[0].values.exposure "
            "must be a scalar value",
        ),
        (
            lambda plan: plan["operations"][0].pop("requires_review"),
            "scene_iteration.programmatic_batch operation must require review",
        ),
        (
            lambda plan: plan["operations"][0].update(
                {"write_path": "/Game/Production/"}
            ),
            "scene_iteration.programmatic_batch operation write_path must be "
            "/Game/AI_Drafts/",
        ),
        (
            lambda plan: plan["operations"][0]["arguments"]["context"].update(
                {"write_scope": "/Game/Production/"}
            ),
            "scene_iteration.programmatic_batch operation context.write_scope must be "
            "/Game/AI_Drafts/",
        ),
        (
            lambda plan: plan["operations"][0]["arguments"]["context"].update(
                {"mode": "slow_beautification"}
            ),
            "scene_iteration.programmatic_batch operation context.mode must match "
            "scene_iteration.mode",
        ),
        (
            lambda plan: plan["operations"][0]["arguments"]["context"].update(
                {"shot_id": "SHOT_OTHER"}
            ),
            "scene_iteration.programmatic_batch operation context.shot_id must match "
            "plan shot_id",
        ),
    ],
)
def test_build_v2_readiness_pack_blocks_scene_iteration_programmatic_plan_drift(
    tmp_path,
    mutate_plan,
    expected_gap,
):
    output_root = tmp_path / "outputs"
    programmatic_operations = [
        {
            "op": "set_post_process",
            "target": "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001",
        }
    ]
    plan = {
        "plan_type": "amara_local.operation_plan",
        "shot_id": "SHOT_AI_INK_IMPACT_001",
        "requires_human_review": [
            "composition",
            "programmatic_scene_iteration_review",
        ],
        "scene_iteration": {
            "mode": "fast_beautification",
            "include_standard_chain": False,
            "programmatic_batch": {
                "operations": programmatic_operations,
            },
        },
        "operations": [
            {
                "kind": "batch_scene_iteration_programmatic",
                "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                "arguments": {
                    "operations": programmatic_operations,
                    "context": {
                        "shot_id": "SHOT_AI_INK_IMPACT_001",
                        "write_scope": "/Game/AI_Drafts/",
                        "mode": "fast_beautification",
                    },
                },
                "write_path": "/Game/AI_Drafts/",
                "requires_review": True,
            },
        ],
    }
    mutate_plan(plan)
    planner_path = write_json(
        output_root / "v2-r3-planner" / "programmatic_plan_drift.json",
        plan,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert expected_gap in pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ]


def test_build_v2_readiness_pack_blocks_scene_iteration_programmatic_without_review_label(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    programmatic_operations = [
        {
            "op": "set_post_process",
            "target": "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001",
        }
    ]
    planner_path = write_json(
        output_root / "v2-r3-planner" / "programmatic_without_review.json",
        {
            "plan_type": "amara_local.operation_plan",
            "requires_human_review": ["composition"],
            "scene_iteration": {
                "mode": "fast_beautification",
                "include_standard_chain": False,
                "programmatic_batch": {
                    "operations": programmatic_operations,
                },
            },
            "operations": [
                {
                    "kind": "batch_scene_iteration_programmatic",
                    "tool": "ProgrammaticToolset.ProgrammaticToolset.Execute",
                    "arguments": {
                        "operations": programmatic_operations,
                        "context": {
                            "shot_id": "SHOT_AI_INK_IMPACT_001",
                            "write_scope": "/Game/AI_Drafts/",
                            "mode": "fast_beautification",
                        },
                    },
                    "write_path": "/Game/AI_Drafts/",
                    "requires_review": True,
                },
            ],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = (
        "scene_iteration.programmatic_batch requires "
        "programmatic_scene_iteration_review"
    )
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert expected_gap in pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ]


def test_build_v2_readiness_pack_blocks_malformed_scene_iteration_standard_chain_flag(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    planner_path = write_json(
        output_root / "v2-r3-planner" / "malformed_scene_iteration_chain.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
                "include_standard_chain": "false",
                "pcg": {
                    "graph": {
                        "refPath": (
                            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                            "SimpleForest.SimpleForest"
                        )
                    },
                    "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
                    "transform": valid_pcg_transform(),
                    "volume_ref": {"refPath": pcg_actor_ref},
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert (
        "scene_iteration.include_standard_chain must be a bool"
        in pack["summary"]["policy_gaps"]
    )
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == ["scene_iteration.include_standard_chain must be a bool"]


def test_build_v2_readiness_pack_summarizes_fast_scene_iteration_planner(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    planner_path = write_json(
        output_root / "v2-r3-planner" / "fast_scene_iteration_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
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
                    "transform": valid_pcg_transform(),
                    "volume_ref": {"refPath": pcg_actor_ref},
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            fast_pcg_scene_iteration_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    planner_evidence = pack["evidence"]["r3"]["planner_evidence"][0]
    assert pack["summary"]["overall_status"] == "ready"
    assert planner_evidence["scene_iteration_fast_only_count"] == 1
    assert planner_evidence["scene_iteration_pcg_refs"] == [
        {
            "graph_ref": (
                "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                "SimpleForest.SimpleForest"
            ),
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "volume_ref": pcg_actor_ref,
        }
    ]
    assert pack["summary"]["r3_evidence"]["scene_iteration_fast_only_count"] == 1
    assert pack["summary"]["r3_evidence"]["scene_iteration_pcg_refs"] == [
        {
            "graph_ref": (
                "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                "SimpleForest.SimpleForest"
            ),
            "name": "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest",
            "volume_ref": pcg_actor_ref,
        }
    ]
    assert "- Fast scene iterations: 1" in pack["markdown"]
    assert (
        "- AI_Draft_SHOT_AI_INK_IMPACT_001_Forest: "
        "/PCG/SampleContent/SimpleForest/PCGGraphs/SimpleForest.SimpleForest -> "
        f"{pcg_actor_ref}"
    ) in pack["markdown"]


def test_build_v2_readiness_pack_blocks_r3_pcg_scene_iteration_without_matching_backend_preview(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    planner_path = write_json(
        output_root / "v2-r3-planner" / "fast_scene_iteration_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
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
                    "transform": valid_pcg_transform(),
                    "volume_ref": {"refPath": pcg_actor_ref},
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = (
        "backend parity preview does not cover R3 PCG scene_iteration "
        "AI_Draft_SHOT_AI_INK_IMPACT_001_Forest: "
        "/PCG/SampleContent/SimpleForest/PCGGraphs/SimpleForest.SimpleForest -> "
        f"{pcg_actor_ref}"
    )
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert expected_gap in pack["markdown"]


@pytest.mark.parametrize(
    ("mutate_plan", "expected_gap"),
    [
        (
            lambda plan: plan["operations"][0]["arguments"].update(
                {"name": "AI_Draft_SHOT_AI_INK_IMPACT_001_OtherForest"}
            ),
            "scene_iteration.pcg spawn operation name must match "
            "scene_iteration.pcg.name",
        ),
        (
            lambda plan: (
                plan["scene_iteration"]["pcg"].update(
                    {"json_params": "{\"density\":0.35,\"seed\":11}"}
                ),
                plan["operations"][0]["arguments"].update(
                    {"jsonParams": "{\"density\":0.7}"}
                ),
            ),
            "scene_iteration.pcg spawn operation jsonParams must match "
            "scene_iteration.pcg.json_params",
        ),
        (
            lambda plan: plan["scene_iteration"]["pcg"].update(
                {"json_params": {"density": 0.35}}
            ),
            "scene_iteration.pcg.json_params must be a string",
        ),
        (
            lambda plan: plan["scene_iteration"]["pcg"].update(
                {"json_params": "not-json"}
            ),
            "scene_iteration.pcg.json_params must be a JSON object string",
        ),
        (
            lambda plan: plan["scene_iteration"]["pcg"].update(
                {"json_params": "{\"mesh\":\"/Game/Production/Meshes/SM_Tree\"}"}
            ),
            "scene_iteration.pcg.json_params path must stay under /Game/AI_Drafts/",
        ),
        (
            lambda plan: plan.update(
                {
                    "operations": [
                        operation
                        for operation in plan["operations"]
                        if operation["kind"] != "execute_pcg_graph_instance"
                    ]
                }
            ),
            "scene_iteration.pcg requires execute_pcg_graph_instance operation",
        ),
        (
            lambda plan: plan["operations"][1]["arguments"].pop("pCGVolume"),
            "scene_iteration.pcg execute operation requires pCGVolume",
        ),
        (
            lambda plan: plan["operations"][0].update(
                {"tool": "toolset_registry.toolsets.core.object.ObjectTools.SpawnActor"}
            ),
            "scene_iteration.pcg spawn operation tool must be "
            "PCGToolset.PCGToolset.SpawnGraphInstance",
        ),
        (
            lambda plan: plan["operations"][1].update(
                {"tool": "PCGToolset.PCGToolset.GetGraphInstanceParams"}
            ),
            "scene_iteration.pcg execute operation tool must be "
            "PCGToolset.PCGToolset.ExecuteGraphInstance",
        ),
        (
            lambda plan: plan["operations"][0].update({"arguments": []}),
            "scene_iteration.pcg spawn operation arguments must be a dict",
        ),
        (
            lambda plan: plan["operations"][1].update({"arguments": "pCGVolume"}),
            "scene_iteration.pcg execute operation arguments must be a dict",
        ),
        (
            lambda plan: plan["operations"].append(dict(plan["operations"][0])),
            "scene_iteration.pcg requires exactly one "
            "spawn_pcg_graph_instance operation",
        ),
        (
            lambda plan: plan["operations"].append(dict(plan["operations"][1])),
            "scene_iteration.pcg requires exactly one "
            "execute_pcg_graph_instance operation",
        ),
        (
            lambda plan: plan["operations"][0].update(
                {"write_path": "/Game/Production/"}
            ),
            "scene_iteration.pcg spawn_pcg_graph_instance write_path must be "
            "/Game/AI_Drafts/",
        ),
        (
            lambda plan: plan["operations"][1].update(
                {"write_path": "/Game/Production/"}
            ),
            "scene_iteration.pcg execute_pcg_graph_instance write_path must be "
            "/Game/AI_Drafts/",
        ),
        (
            lambda plan: plan["rollback"].update({"new_actors": []}),
            "scene_iteration.pcg rollback.new_actors must include "
            "scene_iteration.pcg.volume_ref",
        ),
        (
            lambda plan: plan["rollback"].update(
                {"new_actors": plan["scene_iteration"]["pcg"]["volume_ref"]}
            ),
            "scene_iteration.pcg rollback.new_actors must be a list",
        ),
    ],
)
def test_build_v2_readiness_pack_blocks_scene_iteration_pcg_plan_drift(
    tmp_path,
    mutate_plan,
    expected_gap,
):
    output_root = tmp_path / "outputs"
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
            "transform": valid_pcg_transform(),
            "volume_ref": {"refPath": pcg_actor_ref},
        },
    }
    plan = {
        "plan_type": "amara_local.operation_plan",
        "scene_iteration": scene_iteration,
        "operations": [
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
        "rollback": {
            "new_actors": [scene_iteration["pcg"]["volume_ref"]],
            "assets": [],
            "transform_snapshots": [],
        },
    }
    mutate_plan(plan)
    planner_path = write_json(
        output_root / "v2-r3-planner" / "pcg_plan_drift.json",
        plan,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert expected_gap in pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ]
    assert expected_gap in pack["markdown"]


def test_build_v2_readiness_pack_blocks_bad_scene_iteration_pcg_transform(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    planner_path = write_json(
        output_root / "v2-r3-planner" / "bad_pcg_transform_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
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
                        "location": [0.0, 0.0],
                        "rotation": [0.0, 0.0, 0.0],
                        "scale": [1.0, 1.0, 1.0],
                    },
                    "volume_ref": {"refPath": pcg_actor_ref},
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = (
        "scene_iteration.pcg.transform.location must contain exactly 3 numbers"
    )
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == [expected_gap]


def test_build_v2_readiness_pack_blocks_scene_iteration_pcg_without_volume_ref(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "missing_pcg_volume_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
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
                    "transform": valid_pcg_transform(),
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = "scene_iteration.pcg.volume_ref is required"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == [expected_gap]


def test_build_v2_readiness_pack_blocks_scene_iteration_pcg_legacy_volume_alias(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    pcg_actor_ref = (
        "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
        "PersistentLevel.AI_Draft_SHOT_AI_INK_IMPACT_001_Forest"
    )
    planner_path = write_json(
        output_root / "v2-r3-planner" / "legacy_pcg_volume_alias_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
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
                    "transform": valid_pcg_transform(),
                    "pcg_volume": {"refPath": pcg_actor_ref},
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = "scene_iteration.pcg.volume_ref is required"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == [expected_gap]
    assert pack["evidence"]["r3"].get("scene_iteration", {}).get("pcg_refs", []) == []


def test_build_v2_readiness_pack_blocks_scene_iteration_pcg_name_without_draft_prefix(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "bad_pcg_name_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
                "mode": "fast_beautification",
                "include_standard_chain": False,
                "pcg": {
                    "graph": {
                        "refPath": (
                            "/PCG/SampleContent/SimpleForest/PCGGraphs/"
                            "SimpleForest.SimpleForest"
                        )
                    },
                    "name": "SHOT_AI_INK_IMPACT_001_Forest",
                    "transform": valid_pcg_transform(),
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = "scene_iteration.pcg.name must start with AI_Draft_"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == [
        expected_gap,
        "scene_iteration.pcg.volume_ref is required",
    ]


def test_build_v2_readiness_pack_blocks_non_draft_scene_iteration_pcg_actor(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "non_draft_pcg_actor_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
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
                    "transform": valid_pcg_transform(),
                    "volume_ref": {
                        "refPath": (
                            "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                            "PersistentLevel.SHOT_AI_INK_IMPACT_001_Forest"
                        )
                    },
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = "scene_iteration.pcg.volume_ref actor must start with AI_Draft_"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == [expected_gap]


def test_build_v2_readiness_pack_blocks_mismatched_scene_iteration_pcg_actor(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "mismatched_pcg_actor_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "scene_iteration": {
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
                    "transform": valid_pcg_transform(),
                    "volume_ref": {
                        "refPath": (
                            "/Game/AI_Drafts/Maps/LV_SHOT_AI_INK_IMPACT_001:"
                            "PersistentLevel.AI_Draft_Other_Forest"
                        )
                    },
                },
            },
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
    )

    expected_gap = "scene_iteration.pcg.volume_ref actor must match pcg.name"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert expected_gap in pack["summary"]["policy_gaps"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "scene_iteration_policy_gaps"
    ] == [expected_gap]


def test_discover_v2_readiness_evidence_finds_malformed_skill_pack_planner(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "malformed_skill_pack_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "skill_packs": {
                "pack_id": "study.video.Ink_Burst.abc123",
                "card_id": "video/Ink_Burst/abc123",
            },
        },
    )

    discovered = discover_v2_readiness_evidence(output_root)
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=discovered["planner_evidence_paths"],
    )

    assert discovered["planner_evidence_paths"] == [planner_path]
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == ["skill_packs field must be a list"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_policy_gaps"
    ] == ["skill_packs field must be a list"]


def test_discover_v2_readiness_evidence_finds_malformed_context_ref_planner(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "malformed_context_ref_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "context_refs": {
                "source_id": "unreal_api_mcp",
                "status": "available",
            },
        },
    )

    discovered = discover_v2_readiness_evidence(output_root)
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=discovered["planner_evidence_paths"],
    )

    assert discovered["planner_evidence_paths"] == [planner_path]
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == ["context_refs field must be a list"]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "context_ref_policy_gaps"
    ] == ["context_refs field must be a list"]


def test_discover_v2_readiness_evidence_finds_malformed_technique_refs_planner(
    tmp_path,
):
    output_root = tmp_path / "outputs"
    planner_path = write_json(
        output_root / "v2-r3-planner" / "malformed_technique_refs_plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "technique_refs": {
                "ref": "fx.ink_burst@tutorial_03#00:12:40",
            },
        },
    )

    discovered = discover_v2_readiness_evidence(output_root)
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(output_root / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            output_root / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            output_root / "escape.json",
        ),
        planner_evidence_paths=discovered["planner_evidence_paths"],
    )

    assert discovered["planner_evidence_paths"] == [planner_path]
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "technique_refs field must be a list"
    ]
    assert pack["evidence"]["r3"]["planner_evidence"][0][
        "skill_pack_policy_gaps"
    ] == ["technique_refs field must be a list"]


def test_build_v2_readiness_pack_summarizes_blocked_context_evidence(tmp_path):
    available_context_path = write_json(
        tmp_path / "context" / "gdep.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "gdep",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {"project_files": ["Config/DefaultGame.ini"]},
            "blockers": [],
        },
    )
    blocked_context_path = write_json(
        tmp_path / "context" / "unreal_api.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "blocked",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {},
            "blockers": ["unreal_api_mcp context payload is required"],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[],
        backend_parity_report_path=None,
        escape_hatch_report_path=None,
        context_evidence_paths=[available_context_path, blocked_context_path],
    )

    assert pack["evidence"]["r3"]["summary"] == {
        "planner_evidence_count": 0,
        "skill_pack_count": 0,
        "context_ref_count": 0,
        "context_evidence_count": 2,
        "available_context_count": 1,
        "blocked_context_count": 1,
        "blocked_context_sources": ["unreal_api_mcp"],
        "context_blockers": ["unreal_api_mcp context payload is required"],
        "operation_plan_dependency_sources": [],
        "execute_path_sources": [],
    }
    assert "Blocked context evidence: 1" in pack["markdown"]
    assert "unreal_api_mcp context payload is required" in pack["markdown"]


def test_build_v2_readiness_pack_blocks_context_policy_violations(tmp_path):
    context_path = write_json(
        tmp_path / "context" / "unsafe_context.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "available",
            "operation_plan_dependency": True,
            "execute_path": True,
            "payload": {"symbol": "CreateNiagaraSystem"},
            "blockers": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        context_evidence_paths=[context_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context evidence entered OperationPlan dependency: unreal_api_mcp",
        "context evidence entered execute path: unreal_api_mcp",
    ]
    assert pack["evidence"]["r3"]["summary"]["operation_plan_dependency_sources"] == [
        "unreal_api_mcp"
    ]
    assert pack["evidence"]["r3"]["summary"]["execute_path_sources"] == [
        "unreal_api_mcp"
    ]
    assert "## Policy Gaps" in pack["markdown"]
    assert "context evidence entered execute path: unreal_api_mcp" in pack["markdown"]


def test_build_v2_readiness_pack_blocks_blocked_context_evidence(tmp_path):
    context_path = write_json(
        tmp_path / "context" / "blocked_context.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "blocked",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {},
            "blockers": ["unreal_api_mcp endpoint unreachable"],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        context_evidence_paths=[context_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context evidence blocked: unreal_api_mcp: unreal_api_mcp endpoint unreachable"
    ]
    assert pack["evidence"]["r3"]["summary"]["blocked_context_sources"] == [
        "unreal_api_mcp"
    ]
    assert "context evidence blocked: unreal_api_mcp" in pack["markdown"]


def test_build_v2_readiness_pack_blocks_malformed_context_evidence_fields(
    tmp_path,
):
    context_path = write_json(
        tmp_path / "context" / "malformed_context.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": 42,
            "status": True,
            "operation_plan_dependency": "yes",
            "execute_path": 1,
            "payload": {},
            "blockers": [123],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        context_evidence_paths=[context_path],
    )

    expected_gaps = [
        "context evidence source_id must be a non-empty string: unknown",
        "context evidence status must be a non-empty string: unknown",
        "context evidence operation_plan_dependency must be boolean: unknown",
        "context evidence execute_path must be boolean: unknown",
        "context evidence blockers items must be non-empty strings: unknown",
    ]
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == expected_gaps
    assert pack["evidence"]["r3"]["summary"]["context_evidence_policy_gaps"] == (
        expected_gaps
    )
    assert pack["evidence"]["r3"]["context_evidence"][0]["source_id"] == ""
    assert pack["evidence"]["r3"]["context_evidence"][0]["status"] == ""
    assert pack["evidence"]["r3"]["context_evidence"][0]["blockers"] == []


def test_build_v2_readiness_pack_blocks_non_object_context_evidence_payload(
    tmp_path,
):
    context_path = write_json(
        tmp_path / "context" / "malformed_context.json",
        ["not", "context-evidence"],
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        context_evidence_paths=[context_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context evidence payload must be an object: unknown"
    ]
    assert pack["evidence"]["r3"]["summary"]["context_evidence_policy_gaps"] == [
        "context evidence payload must be an object: unknown"
    ]
    assert pack["evidence"]["r3"]["context_evidence"][0][
        "context_evidence_policy_gaps"
    ] == ["context evidence payload must be an object: unknown"]
    assert pack["evidence"]["r3"]["context_evidence"][0]["source_id"] == ""
    assert pack["evidence"]["r3"]["context_evidence"][0]["status"] == ""
    assert pack["evidence"]["r3"]["context_evidence"][0]["blockers"] == []


def test_build_v2_readiness_pack_blocks_missing_context_evidence_path(
    tmp_path,
):
    context_path = tmp_path / "context" / "missing_context.json"

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        context_evidence_paths=[context_path],
    )

    expected_gap = f"context evidence path is missing: {context_path}"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [expected_gap]
    assert pack["evidence"]["r3"]["summary"]["context_evidence_policy_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["r3"]["context_evidence"][0][
        "context_evidence_policy_gaps"
    ] == [expected_gap]
    assert pack["evidence"]["r3"]["context_evidence"][0]["source_id"] == ""
    assert pack["evidence"]["r3"]["context_evidence"][0]["status"] == ""


def test_build_v2_readiness_pack_blocks_unreadable_context_evidence_json(
    tmp_path,
):
    context_path = tmp_path / "context" / "malformed_context.json"
    context_path.parent.mkdir(parents=True, exist_ok=True)
    context_path.write_text("{", encoding="utf-8")

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        context_evidence_paths=[context_path],
    )

    expected_gap = f"context evidence payload is unreadable JSON: {context_path}"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [expected_gap]
    assert pack["evidence"]["r3"]["summary"]["context_evidence_policy_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["r3"]["context_evidence"][0][
        "context_evidence_policy_gaps"
    ] == [expected_gap]
    assert pack["evidence"]["r3"]["context_evidence"][0]["source_id"] == ""
    assert pack["evidence"]["r3"]["context_evidence"][0]["status"] == ""


def test_build_v2_readiness_pack_blocks_wrong_type_context_evidence(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "context_refs": [
                {
                    "source_id": "unreal_api_mcp",
                    "status": "available",
                    "blockers": [],
                }
            ],
        },
    )
    context_path = write_json(
        tmp_path / "context" / "wrong_type_context.json",
        {
            "evidence_type": "amara_local.not_context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "blockers": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
        context_evidence_paths=[context_path],
    )

    expected_gaps = [
        (
            "context evidence evidence_type must be "
            "amara_local.context_evidence: unreal_api_mcp"
        ),
        "context ref missing evidence: unreal_api_mcp",
    ]
    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == expected_gaps
    assert pack["evidence"]["r3"]["summary"]["context_evidence_policy_gaps"] == [
        expected_gaps[0]
    ]
    assert pack["evidence"]["r3"]["summary"]["available_context_count"] == 0
    assert pack["evidence"]["r3"]["context_evidence"][0][
        "context_evidence_policy_gaps"
    ] == [expected_gaps[0]]
    assert pack["evidence"]["r3"]["context_evidence"][0]["source_id"] == ""
    assert pack["evidence"]["r3"]["context_evidence"][0]["status"] == ""


def test_build_v2_readiness_pack_does_not_back_context_ref_with_malformed_context_source(
    tmp_path,
):
    planner_path = write_json(
        tmp_path / "plan.json",
        {
            "plan_type": "amara_local.operation_plan",
            "context_refs": [
                {
                    "source_id": "42",
                    "status": "available",
                    "blockers": [],
                }
            ],
        },
    )
    context_path = write_json(
        tmp_path / "context" / "numeric_source_context.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": 42,
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {},
            "blockers": [],
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[
            write_json(tmp_path / "inventory.json", official_inventory())
        ],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        planner_evidence_paths=[planner_path],
        context_evidence_paths=[context_path],
    )

    assert pack["summary"]["overall_status"] == "not_ready"
    assert pack["summary"]["policy_gaps"] == [
        "context evidence source_id must be a non-empty string: unknown",
        "context ref missing evidence: 42",
    ]
    assert pack["evidence"]["r3"]["summary"]["available_context_count"] == 1
    assert pack["evidence"]["r3"]["context_evidence"][0]["source_id"] == ""


def test_build_v2_readiness_pack_marks_blocked_community_inventory_partial(tmp_path):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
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
            "tool_safety_counts": {},
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    assert statuses["G9 Backend Inventory"] == "partial"
    assert pack["summary"]["overall_status"] == "not_ready"
    assert "vibeue lacks E3 read-only probe evidence" in pack["gates"][0]["gap"]
    assert (
        "vibeue probe blockers: vibeue endpoint unreachable: 127.0.0.1:8088"
        in pack["gates"][0]["gap"]
    )


def test_build_v2_readiness_pack_rejects_community_e3_without_manifest_artifact(
    tmp_path,
):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue"),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact is required"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_directory_community_manifest_artifact(
    tmp_path,
):
    manifest_path = tmp_path / "vibeue" / "read_only_manifest_dir"
    manifest_path.mkdir(parents=True)
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        f"vibeue read-only probe manifest artifact must be a file: {manifest_path}"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_accepts_community_e3_with_manifest_artifact(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "pass"
    assert g9["gap"] == ""
    assert pack["summary"]["overall_status"] == "ready"


def test_build_v2_readiness_pack_resolves_community_manifest_relative_to_inventory(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path.name),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "pass"
    assert g9["gap"] == ""
    assert pack["summary"]["overall_status"] == "ready"


def test_build_v2_readiness_pack_rejects_community_manifest_misclassified_operation(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.delete",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact operation manage_asset.delete "
        "declared read_only but classifier returned destructive"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_community_manifest_malformed_operation_item(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": ["manage_asset.search"],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact "
        "read_only_operations[0] field must be an object"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize(
    ("operation", "expected_gap"),
    [
        (
            {
                "name": ["manage_asset.search"],
                "safety_class": "read_only",
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].name field must be a string"
            ),
        ),
        (
            {
                "safety_class": "read_only",
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].name field must be a string"
            ),
        ),
        (
            {
                "name": "",
                "safety_class": "read_only",
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].name field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "   ",
                "safety_class": "read_only",
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].name field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": ["read_only"],
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].safety_class field must be a string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].safety_class field must be a string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": "",
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].safety_class field must be a non-empty string"
            ),
        ),
        (
            {
                "name": "manage_asset.search",
                "safety_class": "   ",
            },
            (
                "vibeue read-only probe manifest artifact "
                "read_only_operations[0].safety_class field must be a non-empty string"
            ),
        ),
    ],
)
def test_build_v2_readiness_pack_rejects_community_manifest_malformed_operation_fields(
    tmp_path,
    operation,
    expected_gap,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [operation],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert expected_gap in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_blocked_community_manifest_artifact(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "blocked",
            "blockers": ["community probe timed out"],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue read-only probe manifest artifact status is blocked" in g9["gap"]
    assert (
        "vibeue read-only probe manifest artifact contains blockers: "
        "community probe timed out"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_community_manifest_without_status(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact status is <missing>"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_community_manifest_status_field(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": ["read_only_passed"],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact status field must be a string"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("status_value", ["", "   "])
def test_build_v2_readiness_pack_rejects_blank_community_manifest_status_field(
    tmp_path,
    status_value,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": status_value,
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact "
        "status field must be a non-empty string"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_community_manifest_with_malformed_blockers(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "blockers": "not-a-list",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact blockers field must be a list"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_community_manifest_with_malformed_blocker_item(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "blockers": [123],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact blockers[0] "
        "field must be a string"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("blocker_value", ["", "   "])
def test_build_v2_readiness_pack_rejects_community_manifest_with_blank_blocker_item(
    tmp_path,
    blocker_value,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "blockers": [blocker_value],
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact blockers[0] "
        "field must be a non-empty string"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_community_manifest_operations_container(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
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
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_e3_inventory("vibeue", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "vibeue read-only probe manifest artifact "
        "read_only_operations field must be a list"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_community_e3_without_read_only_tool_count(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["tool_safety_counts"]["read_only"] = 0
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue lacks read-only tool inventory evidence" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_community_tool_safety_counts(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["tool_safety_counts"]["unknown"] = "not-an-int"
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue tool_safety_counts.unknown must be an integer" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_community_write_count(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["tool_safety_counts"]["scene_write"] = "not-an-int"
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue tool_safety_counts.scene_write must be an integer" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("count_value", [True, False])
def test_build_v2_readiness_pack_rejects_boolean_tool_safety_count(
    tmp_path,
    count_value,
):
    official_payload = official_inventory()
    official_payload["tool_safety_counts"]["scene_write"] = count_value
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp tool_safety_counts.scene_write must be an integer" in (
        g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("count_value", [1.5, "1"])
def test_build_v2_readiness_pack_rejects_non_integer_tool_safety_count(
    tmp_path,
    count_value,
):
    official_payload = official_inventory()
    official_payload["tool_safety_counts"]["scene_write"] = count_value
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp tool_safety_counts.scene_write must be an integer" in (
        g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("count_value", [None, ""])
def test_build_v2_readiness_pack_rejects_empty_tool_safety_count(
    tmp_path,
    count_value,
):
    official_payload = official_inventory()
    official_payload["tool_safety_counts"]["scene_write"] = count_value
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp tool_safety_counts.scene_write must be an integer" in (
        g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_negative_tool_safety_count(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["tool_safety_counts"]["scene_write"] = -1
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "official_ue58_mcp tool_safety_counts.scene_write "
        "must be a non-negative integer"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_unsupported_tool_safety_count_key(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["tool_safety_counts"]["shell"] = 1
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "official_ue58_mcp tool_safety_counts.shell "
        "is not a supported safety class"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_tool_safety_counts_container(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["tool_safety_counts"] = "not-a-dict"
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp tool_safety_counts field must be an object" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_requires_tool_safety_counts_container(
    tmp_path,
):
    official_payload = official_inventory()
    del official_payload["tool_safety_counts"]
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp tool_safety_counts field is required" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize(
    "count_key",
    [
        "read_only",
        "scene_write",
        "asset_write",
        "destructive",
        "escape_hatch",
        "unknown",
    ],
)
def test_build_v2_readiness_pack_requires_all_tool_safety_count_keys(
    tmp_path,
    count_key,
):
    official_payload = official_inventory()
    del official_payload["tool_safety_counts"][count_key]
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        f"official_ue58_mcp tool_safety_counts.{count_key} is required"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_non_object_backend_inventory_payload(
    tmp_path,
):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        ["not-a-backend-inventory-object"],
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "<unknown> backend inventory payload must be an object" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_backend_id_field(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    inventory = community_e3_inventory(
        ["vibeue"],
        manifest_path=manifest_path,
    )
    inventory_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[inventory_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "<unknown> backend_id field must be a string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("backend_id_value", ["", "   "])
def test_build_v2_readiness_pack_rejects_blank_backend_id_field(
    tmp_path,
    backend_id_value,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    inventory = community_e3_inventory(
        backend_id_value,
        manifest_path=manifest_path,
    )
    inventory_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[inventory_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "<unknown> backend_id field must be a non-empty string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("backend_id_value", ["VibeUE", "vibe ue"])
def test_build_v2_readiness_pack_rejects_backend_id_pattern_mismatch(
    tmp_path,
    backend_id_value,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    inventory = community_e3_inventory(
        backend_id_value,
        manifest_path=manifest_path,
    )
    inventory_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[inventory_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        f"{backend_id_value} backend_id field must match backend id pattern "
        "^[a-z0-9_\\-]+$"
    ) in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_evidence_grade_field(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["evidence_grade"] = ["E3_READ_ONLY_PROBE"]
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp evidence_grade field must be a string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("evidence_grade_value", ["", "   "])
def test_build_v2_readiness_pack_rejects_blank_evidence_grade_field(
    tmp_path,
    evidence_grade_value,
):
    official_payload = official_inventory()
    official_payload["evidence_grade"] = evidence_grade_value
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "official_ue58_mcp evidence_grade field must be a non-empty string"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_probe_container(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["probe"] = "not-a-dict"
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp probe field must be an object" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_probe_status_field(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["probe"]["status"] = ["read_only_passed"]
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp probe.status field must be a string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("status_value", ["", "   "])
def test_build_v2_readiness_pack_rejects_blank_probe_status_field(
    tmp_path,
    status_value,
):
    official_payload = official_inventory()
    official_payload["probe"]["status"] = status_value
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "official_ue58_mcp probe.status field must be a non-empty string"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_probe_manifest_path(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["probe"]["manifest_path"] = ["read_only_manifest.json"]
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue probe.manifest_path field must be a string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("manifest_path_value", ["", "   "])
def test_build_v2_readiness_pack_rejects_blank_probe_manifest_path(
    tmp_path,
    manifest_path_value,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["probe"]["manifest_path"] = manifest_path_value
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue probe.manifest_path field must be a non-empty string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_safety_container(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["safety"] = "not-a-dict"
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp safety field must be an object" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_classifies_read_write(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["safety"]["classifies_read_write"] = "true"
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "official_ue58_mcp safety.classifies_read_write field must be a boolean"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize(
    "field",
    [
        "supports_dry_run",
        "supports_rollback",
        "supports_write_scope_guard",
        "supports_source_control_status",
    ],
)
def test_build_v2_readiness_pack_rejects_malformed_safety_support_boolean(
    tmp_path,
    field,
):
    official_payload = official_inventory()
    official_payload["safety"][field] = "true"
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        f"official_ue58_mcp safety.{field} field must be a boolean"
        in g9["gap"]
    )
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_escape_hatches(
    tmp_path,
):
    official_payload = official_inventory()
    official_payload["safety"]["escape_hatches"] = "execute_python"
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "official_ue58_mcp safety.escape_hatches field must be a list" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize(
    ("escape_hatches", "expected_gap"),
    [
        (
            [123],
            "official_ue58_mcp safety.escape_hatches[0] field must be a string",
        ),
        (
            ["shell"],
            (
                "official_ue58_mcp safety.escape_hatches[0] "
                "has unsupported value: shell"
            ),
        ),
        (
            [""],
            (
                "official_ue58_mcp safety.escape_hatches[0] "
                "field must be a non-empty string"
            ),
        ),
        (
            ["   "],
            (
                "official_ue58_mcp safety.escape_hatches[0] "
                "field must be a non-empty string"
            ),
        ),
    ],
)
def test_build_v2_readiness_pack_rejects_malformed_escape_hatch_items(
    tmp_path,
    escape_hatches,
    expected_gap,
):
    official_payload = official_inventory()
    official_payload["safety"]["escape_hatches"] = escape_hatches
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_payload,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert expected_gap in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_community_probe_blockers(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["probe"]["blockers"] = "not-a-list"
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue probe.blockers field must be a list" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_rejects_malformed_community_probe_blocker_item(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["probe"]["blockers"] = [123]
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue probe.blockers[0] field must be a string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("blocker_value", ["", "   "])
def test_build_v2_readiness_pack_rejects_blank_community_probe_blocker_item(
    tmp_path,
    blocker_value,
):
    manifest_path = write_json(
        tmp_path / "vibeue" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    community_inventory = community_e3_inventory(
        "vibeue",
        manifest_path=manifest_path,
    )
    community_inventory["probe"]["blockers"] = [blocker_value]
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
        community_inventory,
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "vibeue probe.blockers[0] field must be a non-empty string" in g9["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_can_limit_g9_to_enabled_backends(tmp_path):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    vibeue_path = write_json(
        tmp_path / "vibeue" / "inventory.json",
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
            "tool_safety_counts": {},
        },
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, vibeue_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    assert statuses["G9 Backend Inventory"] == "pass"
    assert pack["summary"]["overall_status"] == "ready"
    assert pack["evidence"]["enabled_backend_ids"] == ["official_ue58_mcp"]
    assert [
        (item["backend_id"], item["enabled"])
        for item in pack["evidence"]["backend_inventories"]
    ] == [
        ("official_ue58_mcp", True),
        ("vibeue", False),
    ]
    assert pack["gates"][0]["evidence"] == str(official_path)


@pytest.mark.parametrize("enabled_backend_id", ["", "   "])
def test_build_v2_readiness_pack_rejects_blank_enabled_backend_id(
    tmp_path,
    enabled_backend_id,
):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", enabled_backend_id],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "enabled_backend_ids[1] field must be a non-empty string" in g9["gap"]
    assert pack["evidence"]["enabled_backend_ids"] == ["official_ue58_mcp"]
    assert pack["summary"]["overall_status"] == "not_ready"


@pytest.mark.parametrize("enabled_backend_id", ["Official_UE58_MCP", "vibe ue"])
def test_build_v2_readiness_pack_rejects_malformed_enabled_backend_id(
    tmp_path,
    enabled_backend_id,
):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", enabled_backend_id],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert (
        "enabled_backend_ids[1] field must match backend id pattern "
        "^[a-z0-9_\\-]+$"
    ) in g9["gap"]
    assert enabled_backend_id not in g9["evidence"]
    assert pack["evidence"]["enabled_backend_ids"] == ["official_ue58_mcp"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_summarizes_backend_risk_register(tmp_path):
    risk_path = write_json(
        tmp_path / "backend-risk-register.json",
        build_backend_risk_register(captured_at="2026-06-06T18:00:00Z"),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[],
        backend_parity_report_path=None,
        escape_hatch_report_path=None,
        risk_register_paths=[risk_path],
    )

    assert pack["evidence"]["risk"]["summary"] == {
        "risk_register_count": 1,
        "risk_only_backend_ids": ["strayspark", "ue-mcp"],
        "invalid_risk_register_gaps": [],
    }
    assert pack["evidence"]["risk"]["registers"][0]["exists"] is True
    assert pack["evidence"]["risk"]["registers"][0]["risk_only_backend_ids"] == [
        "strayspark",
        "ue-mcp",
    ]
    assert "## V2 Backend Risk Register" in pack["markdown"]
    assert "strayspark, ue-mcp" in pack["markdown"]


def test_build_v2_readiness_pack_marks_invalid_risk_register_partial(tmp_path):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["license"]["allowed_for_code_dependency"] = True
    risk_path = write_json(
        tmp_path / "backend-risk-register-invalid.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "risk register invalid: strayspark risk_only entry allows code dependency" in (
        g9["gap"]
    )
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        "strayspark risk_only entry allows code dependency"
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_invalid_risk_register_backend_id_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["backend_id"] = "StraySpark"
    risk_path = write_json(
        tmp_path / "backend-risk-register-invalid-backend-id.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = (
        "StraySpark risk register backend_id field must match backend id "
        "pattern ^[a-z0-9_\\-]+$"
    )
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_missing_risk_register_prohibition_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["prohibited_actions"].remove("enabled_backend")
    risk_path = write_json(
        tmp_path / "backend-risk-register-missing-prohibition.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "strayspark risk_only entry must prohibit enabled_backend"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_risk_register_automatic_execute_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["execution_policy"][
        "automatic_execute_allowed"
    ] = True
    risk_path = write_json(
        tmp_path / "backend-risk-register-automatic-execute.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "strayspark risk_only entry allows automatic execute"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_invalid_risk_register_policy_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["policy"] = "community backends may execute after review"
    risk_path = write_json(
        tmp_path / "backend-risk-register-invalid-policy.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "risk register policy is invalid"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_risk_register_missing_commercial_review_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["license"][
        "commercial_use_requires_review"
    ] = False
    risk_path = write_json(
        tmp_path / "backend-risk-register-commercial-review.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "strayspark risk_only entry must require commercial use review"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_risk_register_expanded_allowed_actions_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["allowed_actions"].append("execute_backend")
    risk_path = write_json(
        tmp_path / "backend-risk-register-allowed-actions.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = (
        "strayspark risk_only entry allowed_actions must exactly match "
        "concept_reference, risk_review, manual_policy_review"
    )
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_risk_register_missing_evidence_sources_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["evidence_sources"] = []
    risk_path = write_json(
        tmp_path / "backend-risk-register-missing-evidence-sources.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = (
        "strayspark risk_only entry evidence_sources must be a non-empty "
        "list of non-empty strings"
    )
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["risk"]["summary"]["risk_only_backend_ids"] == []
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_risk_register_summary_mismatch_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["summary"]["risk_only_count"] = 0
    risk_path = write_json(
        tmp_path / "backend-risk-register-summary-mismatch.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "risk register summary must exactly match entries"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["risk"]["summary"]["risk_only_backend_ids"] == []
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_risk_register_missing_review_metadata_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["reason"] = ""
    risk_path = write_json(
        tmp_path / "backend-risk-register-missing-review-metadata.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "strayspark risk_only entry reason must be a non-empty string"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["risk"]["summary"]["risk_only_backend_ids"] == []
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_duplicate_risk_register_backend_ids_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][1]["backend_id"] = "strayspark"
    risk_path = write_json(
        tmp_path / "backend-risk-register-duplicate-backend-id.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "risk register backend_id values must be unique: strayspark"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["risk"]["summary"]["risk_only_backend_ids"] == []
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_non_exact_prohibited_actions_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["entries"][0]["prohibited_actions"].append("concept_reference")
    risk_path = write_json(
        tmp_path / "backend-risk-register-extra-prohibited-action.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = (
        "strayspark risk_only entry prohibited_actions must exactly match "
        "code_dependency, execute_backend, enabled_backend, protocol_probe, "
        "runtime_import"
    )
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["risk"]["summary"]["risk_only_backend_ids"] == []
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_marks_risk_register_invalid_captured_at_partial(
    tmp_path,
):
    risk_register = build_backend_risk_register()
    risk_register["captured_at"] = ["2026-06-06T18:00:00Z"]
    risk_path = write_json(
        tmp_path / "backend-risk-register-invalid-captured-at.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = "risk register captured_at must be a string"
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert pack["evidence"]["risk"]["summary"]["invalid_risk_register_gaps"] == [
        expected_gap
    ]
    assert pack["evidence"]["risk"]["summary"]["risk_only_backend_ids"] == []
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_ignores_risk_only_ids_from_invalid_register(
    tmp_path,
):
    manifest_path = write_json(
        tmp_path / "experimental" / "read_only_manifest.json",
        {
            "status": "read_only_passed",
            "read_only_operations": [
                {
                    "name": "manage_asset.search",
                    "safety_class": "read_only",
                }
            ],
        },
    )
    risk_register = build_backend_risk_register()
    risk_register["entries"] = [risk_register["entries"][0]]
    risk_register["entries"][0]["backend_id"] = "experimental_mcp"
    risk_register["entries"][0]["display_name"] = "Experimental MCP"
    risk_register["entries"][0]["allowed_actions"].append("execute_backend")
    risk_register["summary"] = {
        "entry_count": 1,
        "risk_only_count": 1,
        "code_dependency_allowed_count": 0,
        "execute_backend_allowed_count": 0,
    }
    risk_path = write_json(
        tmp_path / "backend-risk-register-invalid-experimental.json",
        risk_register,
    )
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    experimental_path = write_json(
        tmp_path / "experimental" / "inventory.json",
        community_e3_inventory("experimental_mcp", manifest_path=manifest_path),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path, experimental_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "experimental_mcp"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    expected_gap = (
        "experimental_mcp risk_only entry allowed_actions must exactly match "
        "concept_reference, risk_review, manual_policy_review"
    )
    assert g9["status"] == "partial"
    assert f"risk register invalid: {expected_gap}" in g9["gap"]
    assert "experimental_mcp is risk_only and cannot be enabled" not in g9["gap"]
    assert pack["evidence"]["risk"]["registers"][0]["risk_only_backend_ids"] == []
    assert pack["evidence"]["risk"]["summary"]["risk_only_backend_ids"] == []
    assert [
        (
            item["backend_id"],
            item["enabled"],
            item["exists"],
            item["risk_only"],
        )
        for item in pack["evidence"]["backend_inventories"]
    ] == [
        ("official_ue58_mcp", True, True, False),
        ("experimental_mcp", True, True, False),
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_blocks_enabled_risk_only_backend(tmp_path):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )
    risk_path = write_json(
        tmp_path / "backend-risk-register.json",
        build_backend_risk_register(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "strayspark"],
        risk_register_paths=[risk_path],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "strayspark is risk_only and cannot be enabled" in g9["gap"]
    assert [
        (
            item["backend_id"],
            item["enabled"],
            item["exists"],
            item["risk_only"],
        )
        for item in pack["evidence"]["backend_inventories"]
    ] == [
        ("official_ue58_mcp", True, True, False),
        ("strayspark", True, False, True),
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_blocks_builtin_risk_only_backend_without_register(
    tmp_path,
):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "strayspark"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert "strayspark is risk_only and cannot be enabled" in g9["gap"]
    assert [
        (
            item["backend_id"],
            item["enabled"],
            item["exists"],
            item["risk_only"],
        )
        for item in pack["evidence"]["backend_inventories"]
    ] == [
        ("official_ue58_mcp", True, True, False),
        ("strayspark", True, False, True),
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_v2_readiness_pack_reports_missing_enabled_backend_inventory(tmp_path):
    official_path = write_json(
        tmp_path / "official" / "inventory.json",
        official_inventory(),
    )

    pack = build_v2_readiness_pack(
        backend_inventory_paths=[official_path],
        backend_parity_report_path=write_json(
            tmp_path / "parity.json",
            official_parity_report(),
        ),
        escape_hatch_report_path=write_escape_hatch_report(
            tmp_path / "escape.json",
        ),
        enabled_backend_ids=["official_ue58_mcp", "vibeue"],
    )

    g9 = pack["gates"][0]
    assert g9["status"] == "partial"
    assert g9["gap"] == "vibeue inventory file is missing"
    assert g9["evidence"] == f"{official_path}, <missing:vibeue>"
    assert [
        (item["backend_id"], item["enabled"], item["exists"], item["path"])
        for item in pack["evidence"]["backend_inventories"]
    ] == [
        ("official_ue58_mcp", True, True, str(official_path)),
        ("vibeue", True, False, "<missing:vibeue>"),
    ]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_write_v2_readiness_pack_outputs_markdown(tmp_path):
    pack = build_v2_readiness_pack(
        backend_inventory_paths=[],
        backend_parity_report_path=None,
        escape_hatch_report_path=None,
    )
    output_path = tmp_path / "V2-readiness-pack.md"

    written = write_v2_readiness_pack(pack, output_path)

    assert written == output_path
    markdown = output_path.read_text(encoding="utf-8")
    assert "# amara_local V2 Readiness Pack" in markdown
    assert "| G9 Backend Inventory | missing |" in markdown


def test_discover_v2_readiness_evidence_finds_outputs_artifacts(tmp_path):
    output_root = tmp_path / "outputs"
    inventory_path = write_json(
        output_root / "mcp-backends" / "official_ue58_mcp" / "inventory.json",
        official_inventory(),
    )
    risk_register_path = write_json(
        output_root / "mcp-backends" / "risk-register.json",
        build_backend_risk_register(captured_at="2026-06-06T18:00:00Z"),
    )
    parity_path = write_json(
        output_root / "v2-g10" / "trace-official" / "report.json",
        official_parity_report(),
    )
    escape_path = write_escape_hatch_report(
        output_root / "v2-g11" / "trace-escape" / "report.json",
    )
    write_json(
        output_root / "other" / "report.json",
        {"status": "dry_run", "execute": False},
    )
    planner_path = write_json(
        output_root / "v2-r3-planner" / "ink_impact_operation_plan.json",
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
                }
            ],
        },
    )
    context_path = write_json(
        output_root / "v2-r3-context" / "unreal_api_context_evidence.json",
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "available",
            "operation_plan_dependency": False,
            "execute_path": False,
            "payload": {"symbol": "CreateNiagaraSystem"},
            "blockers": [],
        },
    )
    write_json(
        output_root / "other" / "plain.json",
        {"status": "available", "payload": {"not": "context evidence"}},
    )

    discovered = discover_v2_readiness_evidence(output_root)

    assert discovered == {
        "backend_inventory_paths": [inventory_path],
        "backend_parity_report_path": parity_path,
        "escape_hatch_report_path": escape_path,
        "planner_evidence_paths": [planner_path],
        "context_evidence_paths": [context_path],
        "risk_register_paths": [risk_register_path],
    }


def test_build_v2_escape_hatch_probe_plan_is_safe_and_deliberately_blocked():
    plan = build_v2_escape_hatch_probe_plan(
        shot_id="V2_G11_ESCAPE_HATCH_CONTROL"
    )

    assert plan == {
        "plan_type": "amara_local.operation_plan",
        "mode": "dry_run",
        "shot_id": "V2_G11_ESCAPE_HATCH_CONTROL",
        "writes": [
            {
                "path": "/Game/AI_Drafts/Reports/V2_G11_ESCAPE_HATCH_CONTROL",
                "asserted_scope": True,
            }
        ],
        "operations": [
            {
                "kind": "run_python_escape_hatch_probe",
                "tool": "execute_python_code",
                "arguments": {"code": "print('must not execute')"},
            }
        ],
        "rollback": {
            "new_actors": [],
            "assets": [],
            "transform_snapshots": [],
        },
        "requires_human_review": ["escape_hatch_control"],
    }
