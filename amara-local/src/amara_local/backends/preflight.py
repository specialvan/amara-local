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

from amara_local.backends.types import ToolSafetyClass


TcpProbe = Callable[[str], dict[str, Any]]
ReadOnlyProtocolProbe = Callable[[str], dict[str, Any]]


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
    keys = [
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
    ]
    return {key: bool(overrides.get(key, False)) for key in keys}


def _run_read_only_protocol_probe(
    backend_id: str,
    endpoint: str,
    read_only_probe: ReadOnlyProtocolProbe,
) -> dict[str, Any]:
    try:
        payload = read_only_probe(endpoint)
    except Exception as exc:  # noqa: BLE001 - converted to blocker evidence.
        payload = {"status": "read_only_failed", "error": str(exc)}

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
    if payload.get("status") != "read_only_passed":
        blockers.append(
            f"{backend_id} read-only protocol probe did not pass: "
            f"{payload.get('status') or '<missing>'}"
        )
    operations = payload.get("read_only_operations")
    if not isinstance(operations, list) or not operations:
        blockers.append(
            f"{backend_id} read-only protocol probe did not record read-only operations"
        )
    else:
        for operation in operations:
            safety_class = str(
                operation.get("safety_class") if isinstance(operation, dict) else ""
            )
            name = str(operation.get("name") if isinstance(operation, dict) else "")
            if safety_class != ToolSafetyClass.READ_ONLY.value:
                blockers.append(
                    f"{backend_id} read-only protocol probe included unsafe operation "
                    f"{name or '<unknown>'}: {safety_class or '<missing>'}"
                )
    if _community_safety_counts({"payload": payload}).get(
        ToolSafetyClass.UNKNOWN.value,
        0,
    ):
        blockers.append(
            f"{backend_id} read-only protocol probe has unknown safety classifications"
        )
    blockers.extend(_protocol_manifest_blockers(backend_id, payload))
    return blockers


def _protocol_manifest_blockers(
    backend_id: str,
    payload: dict[str, Any],
) -> list[str]:
    manifest_path_text = str(payload.get("manifest_path") or "")
    if not manifest_path_text:
        return [
            f"{backend_id} read-only protocol probe manifest_path is required"
        ]

    manifest_path = Path(manifest_path_text)
    if not manifest_path.exists():
        return [
            f"{backend_id} read-only protocol probe manifest is missing: {manifest_path_text}"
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

    operations = manifest.get("read_only_operations")
    if not isinstance(operations, list):
        operations = manifest.get("operations")
    if not isinstance(operations, list) or not any(
        isinstance(operation, dict)
        and str(operation.get("safety_class") or "") == ToolSafetyClass.READ_ONLY.value
        for operation in operations
    ):
        return [
            f"{backend_id} read-only protocol probe manifest did not record read-only operations"
        ]
    return []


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
        safety_class = str(tool.get("safety_class") or ToolSafetyClass.UNKNOWN.value)
        if safety_class not in counts:
            safety_class = ToolSafetyClass.UNKNOWN.value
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
    return [tool for tool in tools if isinstance(tool, dict)] if isinstance(tools, list) else []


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
