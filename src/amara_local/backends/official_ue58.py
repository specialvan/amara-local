"""Official UE5.8 MCP backend inventory helpers."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
import platform
import urllib.parse
from typing import Any

from amara_local.mcp_client import READ_ONLY_INVENTORY_TOOLSETS


BACKEND_ID = "official_ue58_mcp"
SCHEMA_VERSION = "1.1"


def build_official_backend_inventory(
    *,
    mcp_client: Any,
    mcp_url: str,
    uproject: str,
    ue_version: str,
    project_is_copy: bool,
    captured_at: str | None = None,
    host_os: str | None = None,
    read_only_probe_path: str,
    toolsets: Iterable[str] | None = None,
    actor_limit: int = 50,
    asset_limit: int = 50,
    include_editor_image: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build a read-only inventory for the default official UE5.8 MCP backend."""

    captured_at = captured_at or datetime.now(UTC).replace(microsecond=0).isoformat()
    host_os = host_os or platform.system()
    selected_toolsets = list(toolsets or READ_ONLY_INVENTORY_TOOLSETS)

    initialize_result = mcp_client.initialize()
    mcp_client.send_initialized()
    loaded_toolsets = mcp_client.load_recommended_toolsets(selected_toolsets)
    read_only_inventory = mcp_client.collect_read_only_inventory(
        load_toolsets=False,
        actor_limit=actor_limit,
        asset_limit=asset_limit,
        include_editor_image=include_editor_image,
    )
    tools = list(mcp_client.list_tools())

    probe = {
        "backend_id": BACKEND_ID,
        "captured_at": captured_at,
        "endpoint": mcp_url,
        "session_id": getattr(mcp_client, "session_id", None),
        "initialize_result": initialize_result,
        "loaded_toolsets": loaded_toolsets,
        "tool_count": len(tools),
        "tools": tools,
        "read_only_inventory": read_only_inventory,
    }

    inventory = {
        "schema_version": SCHEMA_VERSION,
        "backend_id": BACKEND_ID,
        "captured_at": captured_at,
        "evidence_grade": "E3_READ_ONLY_PROBE",
        "capture_method": "read_only_probe",
        "claim_ids": ["CLM-0001", "CLM-0008"],
        "source": {
            "name": "UE5.8 official MCP / ToolsetRegistry",
            "url": "local:UE_5.8/Engine/Plugins/Experimental/ModelContextProtocol",
            "version_basis": "local UE5.8 official MCP read-only probe",
        },
        "environment": {
            "host_os": host_os,
            "ue_version": ue_version,
            "uproject": uproject,
            "project_is_copy": project_is_copy,
        },
        "transport": _transport_from_url(mcp_url),
        "counts": {
            "mcp_tools": len(tools),
            "actions": 0,
            "categories": _tool_categories(tools),
            "raw_inventory_path": read_only_probe_path,
        },
        "tool_safety_counts": {"unknown": len(tools)},
        "safety": {
            "classifies_read_write": False,
            "supports_dry_run": False,
            "supports_rollback": False,
            "supports_write_scope_guard": False,
            "supports_source_control_status": False,
            "escape_hatches": [],
        },
        "claimed_features": _feature_flags_from_tools(tools, read_only_inventory),
        "observed_features": _feature_flags_from_tools(tools, read_only_inventory),
        "operation_mapping": _operation_mapping_from_tools(tools),
        "write_scope_guard_proof": {
            "proved": False,
            "notes": "Read-only probe only; write-scope guard remains implemented by amara_local safety/driver.",
        },
        "network_observations": _network_observations_from_url(mcp_url),
        "install_footprint": {
            "requires_project_plugin": False,
            "modifies_uproject": False,
            "requires_engine_build": False,
            "requires_project_copy": False,
            "uninstall_notes": "Official UE5.8 engine plugin; this probe does not install or modify a project.",
        },
        "probe": {
            "status": "read_only_passed",
            "read_only_probe_path": read_only_probe_path,
            "blockers": [],
        },
        "license": {
            "declared": "Unreal Engine EULA / Epic Games",
            "commercial_allowed": "unknown",
            "notes": "License review is outside this read-only inventory.",
        },
        "decision": {
            "recommendation": "default_backend",
            "rationale": "Current amara_local implementation already targets official UE5.8 MCP; this probe records read-only evidence without enabling writes.",
            "next_action": "Add safety classification and schema hash before treating tool inventory as execute evidence.",
        },
    }
    return inventory, probe


def _transport_from_url(url: str) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    return {
        "type": "streamable_http" if parsed.scheme in {"http", "https"} else "unknown",
        "endpoint": url,
        "port": parsed.port or (443 if parsed.scheme == "https" else 80),
        "auth": "none",
        "bind_scope": _bind_scope(parsed.hostname or ""),
    }


def _network_observations_from_url(url: str) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    return {
        "bind_address": parsed.hostname or "",
        "auth_required": False,
        "external_calls_observed": False,
        "notes": "Client endpoint observation only; server bind address still requires OS-level verification.",
    }


def _bind_scope(host: str) -> str:
    normalized = host.lower()
    if normalized in {"127.0.0.1", "localhost", "::1"}:
        return "loopback"
    return "unknown"


def _tool_categories(tools: list[dict[str, Any]]) -> list[str]:
    categories = {_tool_category(str(tool.get("name", ""))) for tool in tools}
    return sorted(category for category in categories if category)


def _tool_category(tool_name: str) -> str:
    if not tool_name:
        return ""
    if tool_name.startswith("ToolsetRegistry."):
        return "ToolsetRegistry"
    parts = tool_name.split(".")
    if len(parts) <= 1:
        return tool_name
    return ".".join(parts[:-1])


def _feature_flags_from_tools(
    tools: list[dict[str, Any]],
    read_only_inventory: dict[str, Any],
) -> dict[str, bool]:
    names = " ".join(str(tool.get("name", "")) for tool in tools).lower()
    assets_count = _bounded_count(read_only_inventory.get("assets"))
    actors_count = _bounded_count(read_only_inventory.get("actors"))
    return {
        "assets": assets_count > 0 or "asset" in names,
        "actors": actors_count > 0 or "actor" in names or "scene" in names,
        "sequencer": "sequencer" in names,
        "niagara": "niagara" in names,
        "blueprints": "blueprint" in names,
        "materials": "material" in names,
        "control_rig": "controlrig" in names or "control_rig" in names,
        "slate_or_ui": "slate" in names or "ui" in names,
        "screenshots": "capture" in names or "screenshot" in names or "image" in names,
        "logs": "log" in names,
        "pie": "pie" in names,
        "source_or_api_index": False,
        "project_impact_analysis": False,
    }


def _bounded_count(value: Any) -> int:
    if isinstance(value, dict) and isinstance(value.get("count"), int):
        return value["count"]
    return 0


def _operation_mapping_from_tools(tools: list[dict[str, Any]]) -> list[dict[str, str]]:
    names = {str(tool.get("name", "")) for tool in tools}
    mappings: list[dict[str, str]] = []
    candidates = {
        "find_assets": "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
        "find_actors": "toolset_registry.toolsets.core.scene.SceneTools.find_actors",
        "capture_editor_screenshot": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
    }
    for canonical_operation, backend_call in candidates.items():
        if backend_call in names:
            mappings.append(
                {
                    "canonical_operation": canonical_operation,
                    "backend_call": backend_call,
                    "safety_class": "read_only",
                    "evidence_grade": "E3_READ_ONLY_PROBE",
                }
            )
    return mappings
