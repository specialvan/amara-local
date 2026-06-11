"""Read-only preflight inventory helpers for candidate community backends."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
import json
from pathlib import Path
import platform
import socket
from typing import Any
import urllib.parse

from amara_local.backends.types import ToolSafetyClass, classify_tool


TcpProbe = Callable[[str], dict[str, Any]]
ReadOnlyProtocolProbe = Callable[[str], Any]
FEATURE_FLAG_KEYS = (
    "assets",
    "actors",
    "sequencer",
    "niagara",
    "blueprints",
    "materials",
    "control_rig",
    "slate_or_ui",
    "screenshots",
    "logs",
    "pie",
    "source_or_api_index",
    "project_impact_analysis",
)


def probe_tcp_endpoint(endpoint: str, timeout_seconds: float = 0.25) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(endpoint)
    host = parsed.hostname or ""
    port = parsed.port or _default_port(parsed.scheme)
    result = {
        "endpoint": endpoint,
        "host": host,
        "port": port,
        "bind_scope": bind_scope(host),
        "reachable": False,
        "error": "",
    }
    if not host or port is None:
        result["error"] = "endpoint must include host and port"
        return result

    try:
        with socket.create_connection((host, port), timeout=timeout_seconds):
            result["reachable"] = True
    except OSError as exc:
        result["error"] = str(exc)
    return result


def build_blocked_preflight_inventory(
    *,
    backend_id: str,
    endpoint: str,
    uproject: str,
    ue_version: str,
    project_is_copy: bool,
    read_only_probe_path: str,
    source: dict[str, str],
    transport_auth: str,
    claimed_features: dict[str, bool],
    escape_hatches: list[str],
    license_info: dict[str, str],
    decision_rationale: str,
    next_action: str,
    captured_at: str | None = None,
    host_os: str | None = None,
    tcp_probe: TcpProbe = probe_tcp_endpoint,
    read_only_probe: ReadOnlyProtocolProbe | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    captured_at = captured_at or datetime.now(UTC).replace(microsecond=0).isoformat()
    host_os = host_os or platform.system()
    transport = transport_from_url(endpoint, auth=transport_auth)
    network_probe: dict[str, Any]
    blockers: list[str] = []
    protocol_probe: dict[str, Any] | None = None

    if transport["bind_scope"] != "loopback":
        blockers.append(
            f"{backend_id} endpoint must be loopback for R2 preflight: {endpoint}"
        )
        network_probe = {
            "endpoint": endpoint,
            "host": urllib.parse.urlparse(endpoint).hostname or "",
            "port": transport.get("port"),
            "bind_scope": transport["bind_scope"],
            "reachable": False,
            "skipped": True,
            "error": "non-loopback endpoint is not safe to probe",
        }
    else:
        network_probe = tcp_probe(endpoint)
        if not network_probe.get("reachable"):
            blockers.append(
                f"{backend_id} endpoint unreachable: "
                f"{network_probe.get('host', '')}:{network_probe.get('port', '')}"
            )
        elif read_only_probe is not None and not project_is_copy:
            blockers.append(
                f"{backend_id} read-only protocol probe requires a disposable project copy"
            )
        elif read_only_probe is not None:
            protocol_probe = _run_read_only_protocol_probe(
                backend_id,
                endpoint,
                read_only_probe,
            )
            blockers.extend(protocol_probe["blockers"])
        else:
            blockers.append(
                f"{backend_id} endpoint reachable but read-only protocol probe "
                "is not implemented in this slice"
            )

    probe = {
        "backend_id": backend_id,
        "captured_at": captured_at,
        "endpoint": endpoint,
        "network_probe": network_probe,
        "stop_conditions": blockers,
    }
    if protocol_probe is not None:
        probe["protocol_probe"] = protocol_probe["payload"]

    read_only_passed = not blockers and protocol_probe is not None
    counts = _community_counts(read_only_probe_path, protocol_probe)
    tool_safety_counts = _community_safety_counts(protocol_probe)
    operation_mapping = _community_operation_mapping(protocol_probe)
    observed_features = _feature_flags(
        protocol_probe["payload"].get("observed_features", {})
        if read_only_passed
        else {}
    )
    inventory = {
        "schema_version": "1.1",
        "backend_id": backend_id,
        "captured_at": captured_at,
        "evidence_grade": "E3_READ_ONLY_PROBE" if read_only_passed else "E0_UNVERIFIED",
        "capture_method": "read_only_probe",
        "claim_ids": [],
        "source": source,
        "environment": {
            "host_os": host_os,
            "ue_version": ue_version,
            "uproject": uproject,
            "project_is_copy": project_is_copy,
            "notes": (
                "Community plugin read-only protocol probe passed in a disposable copy project."
                if read_only_passed
                else "R2 preflight only; no community plugin read-only probe passed."
            ),
        },
        "transport": transport,
        "counts": counts,
        "tool_safety_counts": tool_safety_counts,
        "safety": {
            "classifies_read_write": read_only_passed,
            "supports_dry_run": False,
            "supports_rollback": False,
            "supports_write_scope_guard": False,
            "supports_source_control_status": False,
            "escape_hatches": escape_hatches,
        },
        "claimed_features": _feature_flags(claimed_features),
        "observed_features": observed_features,
        "operation_mapping": operation_mapping,
        "write_scope_guard_proof": {
            "proved": False,
            "notes": (
                "Read-only probe passed; write-scope guard is not proven until a controlled write probe."
                if read_only_passed
                else "Community backend is blocked before any write-scope probe."
            ),
        },
        "network_observations": {
            "bind_address": network_probe.get("host", ""),
            "auth_required": transport_auth in {"bearer", "api_key", "license"},
            "external_calls_observed": False,
            "notes": "TCP preflight only; no project content was sent.",
        },
        "install_footprint": {
            "requires_project_plugin": True,
            "modifies_uproject": True,
            "requires_engine_build": False,
            "requires_project_copy": True,
            "uninstall_notes": "Use only in a disposable copy project for R2 spike.",
        },
        "probe": {
            "status": "read_only_passed" if read_only_passed else "blocked",
            "read_only_probe_path": read_only_probe_path,
            "blockers": blockers,
        },
        "license": license_info,
        "decision": {
            "recommendation": "candidate_backend",
            "rationale": decision_rationale,
            "next_action": next_action,
        },
    }
    manifest_path = (
        str(protocol_probe["payload"].get("manifest_path") or "")
        if protocol_probe is not None
        else ""
    )
    if read_only_passed and manifest_path:
        inventory["probe"]["manifest_path"] = manifest_path
    return inventory, probe


def transport_from_url(endpoint: str, *, auth: str) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(endpoint)
    port = parsed.port or _default_port(parsed.scheme)
    transport = {
        "type": "streamable_http" if parsed.scheme in {"http", "https"} else "unknown",
        "endpoint": endpoint,
        "auth": auth,
        "bind_scope": bind_scope(parsed.hostname or ""),
    }
    if port is not None:
        transport["port"] = port
    return transport


def bind_scope(host: str) -> str:
    normalized = host.lower()
    if normalized in {"127.0.0.1", "localhost", "::1"}:
        return "loopback"
    if normalized in {"", "0.0.0.0", "::"}:
        return "lan" if normalized else "unknown"
    return "lan"


def _default_port(scheme: str) -> int | None:
    if scheme == "http":
        return 80
    if scheme == "https":
        return 443
    return None


def _zero_safety_counts() -> dict[str, int]:
    return {safety_class.value: 0 for safety_class in ToolSafetyClass}


def _feature_flags(overrides: dict[str, bool]) -> dict[str, bool]:
    return {key: bool(overrides.get(key, False)) for key in FEATURE_FLAG_KEYS}


def _run_read_only_protocol_probe(
    backend_id: str,
    endpoint: str,
    read_only_probe: ReadOnlyProtocolProbe,
) -> dict[str, Any]:
    try:
        payload = read_only_probe(endpoint)
    except Exception as exc:  # noqa: BLE001 - converted to blocker evidence.
        payload = {"status": "read_only_failed", "error": str(exc)}
    if not isinstance(payload, dict):
        error = "read-only protocol probe payload must be an object"
        return {
            "payload": {
                "status": "read_only_failed",
                "error": error,
                "payload_type": type(payload).__name__,
            },
            "blockers": [f"{backend_id} {error}"],
        }

    blockers = _protocol_probe_blockers(backend_id, payload)
    return {
        "payload": payload,
        "blockers": blockers,
    }


def _protocol_probe_blockers(
    backend_id: str,
    payload: dict[str, Any],
) -> list[str]:
    blockers: list[str] = []
    status = payload.get("status")
    if "status" in payload and not isinstance(status, str):
        blockers.append(
            f"{backend_id} read-only protocol probe status field must be a string"
        )
    elif "status" in payload and isinstance(status, str) and not status.strip():
        blockers.append(
            f"{backend_id} read-only protocol probe "
            "status field must be a non-empty string"
        )
    elif status != "read_only_passed":
        blockers.append(
            f"{backend_id} read-only protocol probe did not pass: "
            f"{status or '<missing>'}"
        )
    operations = payload.get("read_only_operations")
    if "read_only_operations" in payload and not isinstance(operations, list):
        blockers.append(
            f"{backend_id} read-only protocol probe "
            "read_only_operations field must be a list"
        )
    elif not isinstance(operations, list) or not operations:
        blockers.append(
            f"{backend_id} read-only protocol probe did not record read-only operations"
        )
    else:
        for index, operation in enumerate(operations):
            blocker = _read_only_operation_blocker(
                backend_id,
                "read-only protocol probe",
                operation,
                operation_field="read_only_operations",
                index=index,
            )
            if blocker:
                blockers.append(blocker)
    tool_shape_blockers = _protocol_tool_shape_blockers(backend_id, payload)
    if _community_safety_counts({"payload": payload}).get(
        ToolSafetyClass.UNKNOWN.value,
        0,
    ):
        blockers.append(
            f"{backend_id} read-only protocol probe has unknown safety classifications"
        )
    if _community_safety_counts({"payload": payload}).get(
        ToolSafetyClass.READ_ONLY.value,
        0,
    ) < 1 and not tool_shape_blockers:
        blockers.append(
            f"{backend_id} read-only protocol probe did not record a read-only tool inventory"
        )
    blockers.extend(_observed_feature_shape_blockers(backend_id, payload))
    blockers.extend(tool_shape_blockers)
    blockers.extend(_tool_safety_declaration_blockers(backend_id, payload))
    blockers.extend(_protocol_manifest_blockers(backend_id, payload))
    return blockers


def _observed_feature_shape_blockers(
    backend_id: str,
    payload: dict[str, Any],
) -> list[str]:
    if "observed_features" not in payload:
        return []
    observed_features = payload.get("observed_features")
    if not isinstance(observed_features, dict):
        return [
            f"{backend_id} read-only protocol probe "
            "observed_features field must be an object"
        ]
    blockers: list[str] = []
    for key in FEATURE_FLAG_KEYS:
        if key in observed_features and not isinstance(observed_features.get(key), bool):
            blockers.append(
                f"{backend_id} read-only protocol probe "
                f"observed_features.{key} field must be a boolean"
            )
    return blockers


def _protocol_tool_shape_blockers(
    backend_id: str,
    payload: dict[str, Any],
) -> list[str]:
    tools = payload.get("tools")
    if "tools" in payload and not isinstance(tools, list):
        return [f"{backend_id} read-only protocol probe tools field must be a list"]
    if not isinstance(tools, list):
        return []
    blockers: list[str] = []
    for index, tool in enumerate(tools):
        if not isinstance(tool, dict):
            blockers.append(
                f"{backend_id} read-only protocol probe "
                f"tools[{index}] field must be an object"
            )
            continue
        if not isinstance(tool.get("name"), str):
            blockers.append(
                f"{backend_id} read-only protocol probe "
                f"tools[{index}].name field must be a string"
            )
        elif not tool.get("name", "").strip():
            blockers.append(
                f"{backend_id} read-only protocol probe "
                f"tools[{index}].name field must be a non-empty string"
            )
        if not isinstance(tool.get("safety_class"), str):
            blockers.append(
                f"{backend_id} read-only protocol probe "
                f"tools[{index}].safety_class field must be a string"
            )
        elif not tool.get("safety_class", "").strip():
            blockers.append(
                f"{backend_id} read-only protocol probe "
                f"tools[{index}].safety_class field must be a non-empty string"
            )
    return blockers


def _tool_safety_declaration_blockers(
    backend_id: str,
    payload: dict[str, Any],
) -> list[str]:
    blockers: list[str] = []
    for tool in _protocol_tools(payload):
        declared = str(tool.get("safety_class") or "")
        name = str(tool.get("name") or "")
        tool_name = name or "<unknown>"
        classified = classify_tool(tool_name)
        if declared != classified.value:
            blockers.append(
                f"{backend_id} read-only protocol probe tool {tool_name} "
                f"declared {declared or '<missing>'} but classifier returned "
                f"{classified.value}"
            )
    return blockers


def _protocol_manifest_blockers(
    backend_id: str,
    payload: dict[str, Any],
) -> list[str]:
    manifest_path_value = payload.get("manifest_path")
    if "manifest_path" in payload and not isinstance(manifest_path_value, str):
        return [
            f"{backend_id} read-only protocol probe "
            "manifest_path field must be a string"
        ]
    if "manifest_path" in payload and isinstance(manifest_path_value, str):
        if not manifest_path_value.strip():
            return [
                f"{backend_id} read-only protocol probe "
                "manifest_path field must be a non-empty string"
            ]
    manifest_path_text = str(manifest_path_value or "")
    if not manifest_path_text:
        return [
            f"{backend_id} read-only protocol probe manifest_path is required"
        ]

    manifest_path = Path(manifest_path_text)
    if not manifest_path.exists():
        return [
            f"{backend_id} read-only protocol probe manifest is missing: {manifest_path_text}"
        ]
    if not manifest_path.is_file():
        return [
            f"{backend_id} read-only protocol probe manifest must be a file: {manifest_path}"
        ]

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [
            f"{backend_id} read-only protocol probe manifest is unreadable: {exc}"
        ]

    if not isinstance(manifest, dict):
        return [
            f"{backend_id} read-only protocol probe manifest must be a JSON object"
        ]

    gaps = _read_only_manifest_status_blockers(
        backend_id,
        "read-only protocol probe manifest",
        manifest,
    )
    operations = manifest.get("read_only_operations")
    operation_field = "read_only_operations"
    if "read_only_operations" in manifest and not isinstance(operations, list):
        gaps.append(
            f"{backend_id} read-only protocol probe manifest "
            "read_only_operations field must be a list"
        )
        return gaps
    if not isinstance(operations, list):
        operations = manifest.get("operations")
        operation_field = "operations"
    if not isinstance(operations, list):
        gaps.append(
            f"{backend_id} read-only protocol probe manifest did not record read-only operations"
        )
        return gaps
    operation_blockers = [
        blocker
        for index, operation in enumerate(operations)
        if (
            blocker := _read_only_operation_blocker(
                backend_id,
                "read-only protocol probe manifest",
                operation,
                operation_field=operation_field,
                index=index,
            )
        )
    ]
    if operation_blockers:
        gaps.extend(operation_blockers)
        return gaps
    if not operations:
        gaps.append(
            f"{backend_id} read-only protocol probe manifest did not record read-only operations"
        )
    return gaps


def _read_only_manifest_status_blockers(
    backend_id: str,
    context: str,
    manifest: dict[str, Any],
) -> list[str]:
    blockers: list[str] = []
    status = manifest.get("status")
    if "status" in manifest and not isinstance(status, str):
        blockers.append(f"{backend_id} {context} status field must be a string")
    elif "status" in manifest and isinstance(status, str) and not status.strip():
        blockers.append(
            f"{backend_id} {context} status field must be a non-empty string"
        )
    elif status != "read_only_passed":
        blockers.append(f"{backend_id} {context} status is {status or '<missing>'}")
    manifest_blockers = manifest.get("blockers")
    if "blockers" in manifest and not isinstance(manifest_blockers, list):
        blockers.append(f"{backend_id} {context} blockers field must be a list")
    elif isinstance(manifest_blockers, list) and manifest_blockers:
        blocker_text_items: list[str] = []
        for index, blocker in enumerate(manifest_blockers):
            if not isinstance(blocker, str):
                blockers.append(
                    f"{backend_id} {context} blockers[{index}] "
                    "field must be a string"
                )
                blocker_text_items.append(str(blocker))
            elif not blocker.strip():
                blockers.append(
                    f"{backend_id} {context} blockers[{index}] "
                    "field must be a non-empty string"
                )
            else:
                blocker_text_items.append(blocker)
        if blocker_text_items:
            blocker_text = " | ".join(blocker_text_items)
            blockers.append(
                f"{backend_id} {context} contains blockers: {blocker_text}"
            )
    return blockers


def _read_only_operation_blocker(
    backend_id: str,
    context: str,
    operation: Any,
    *,
    operation_field: str | None = None,
    index: int | None = None,
) -> str:
    if operation_field is not None and index is not None:
        if not isinstance(operation, dict):
            return (
                f"{backend_id} {context} "
                f"{operation_field}[{index}] field must be an object"
            )
        name_value = operation.get("name")
        if not isinstance(name_value, str):
            return (
                f"{backend_id} {context} "
                f"{operation_field}[{index}].name field must be a string"
            )
        if not name_value.strip():
            return (
                f"{backend_id} {context} "
                f"{operation_field}[{index}].name field must be a non-empty string"
            )
        safety_class_value = operation.get("safety_class")
        if not isinstance(safety_class_value, str):
            return (
                f"{backend_id} {context} "
                f"{operation_field}[{index}].safety_class field must be a string"
            )
        if not safety_class_value.strip():
            return (
                f"{backend_id} {context} "
                f"{operation_field}[{index}].safety_class field must be a non-empty string"
            )
    safety_class = str(
        operation.get("safety_class") if isinstance(operation, dict) else ""
    )
    name = str(operation.get("name") if isinstance(operation, dict) else "")
    operation_name = name or "<unknown>"
    if safety_class != ToolSafetyClass.READ_ONLY.value:
        return (
            f"{backend_id} {context} included unsafe operation "
            f"{operation_name}: {safety_class or '<missing>'}"
        )

    classified = classify_tool(operation_name)
    if classified != ToolSafetyClass.READ_ONLY:
        return (
            f"{backend_id} {context} operation {operation_name} declared read_only "
            f"but classifier returned {classified.value}"
        )
    return ""


def _community_counts(
    read_only_probe_path: str,
    protocol_probe: dict[str, Any] | None,
) -> dict[str, Any]:
    if protocol_probe is None:
        return {
            "mcp_tools": 0,
            "actions": 0,
            "categories": [],
            "raw_inventory_path": read_only_probe_path,
        }
    payload = protocol_probe["payload"]
    tools = _protocol_tools(payload)
    operations = _protocol_operations(payload)
    return {
        "mcp_tools": len(tools),
        "actions": len(operations),
        "categories": _tool_categories(tools),
        "raw_inventory_path": read_only_probe_path,
    }


def _community_safety_counts(
    protocol_probe: dict[str, Any] | None,
) -> dict[str, int]:
    counts = _zero_safety_counts()
    if protocol_probe is None:
        return counts
    for tool in _protocol_tools(protocol_probe["payload"]):
        tool_name = str(tool.get("name") or "")
        safety_class = classify_tool(tool_name).value
        counts[safety_class] += 1
    return counts


def _community_operation_mapping(
    protocol_probe: dict[str, Any] | None,
) -> list[dict[str, str]]:
    if protocol_probe is None:
        return []
    return [
        {
            "canonical_operation": "read_only_probe",
            "backend_call": str(operation.get("name") or ""),
            "safety_class": str(operation.get("safety_class") or ""),
            "evidence_grade": "E3_READ_ONLY_PROBE",
            "notes": str(operation.get("result_summary") or ""),
        }
        for operation in _protocol_operations(protocol_probe["payload"])
    ]


def _protocol_tools(payload: dict[str, Any]) -> list[dict[str, Any]]:
    tools = payload.get("tools")
    if not isinstance(tools, list):
        return []
    return [
        tool
        for tool in tools
        if (
            isinstance(tool, dict)
            and isinstance(tool.get("name"), str)
            and bool(tool.get("name", "").strip())
            and isinstance(tool.get("safety_class"), str)
            and bool(tool.get("safety_class", "").strip())
        )
    ]


def _protocol_operations(payload: dict[str, Any]) -> list[dict[str, Any]]:
    operations = payload.get("read_only_operations")
    return (
        [operation for operation in operations if isinstance(operation, dict)]
        if isinstance(operations, list)
        else []
    )


def _tool_categories(tools: list[dict[str, Any]]) -> list[str]:
    categories = {
        str(tool.get("name") or "").split(".", 1)[0]
        for tool in tools
        if str(tool.get("name") or "")
    }
    return sorted(categories)
