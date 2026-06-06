import hashlib
import json

import pytest

from amara_local.acceptance import (
    build_v2_escape_hatch_probe_plan,
    build_v2_readiness_pack,
    discover_v2_readiness_evidence,
    write_v2_readiness_pack,
)
from amara_local.backends.risk_registry import build_backend_risk_register


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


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


def official_parity_report():
    create_folder_tool = "toolset_registry.toolsets.core.asset.AssetTools.create_folder"
    return {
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


def official_parity_report_with_calls(calls):
    report = official_parity_report()
    report["backend_preview"]["calls"] = calls
    return report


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
                "arguments": {"path": "/Game/AI_Drafts/Niagara/"},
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
