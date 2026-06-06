"""VibeUE R2 preflight inventory wrapper."""

from __future__ import annotations

from typing import Any

from amara_local.backends.preflight import ReadOnlyProtocolProbe, TcpProbe
from amara_local.backends.preflight import build_blocked_preflight_inventory
from amara_local.backends.preflight import probe_tcp_endpoint


BACKEND_ID = "vibeue"
DEFAULT_ENDPOINT = "http://127.0.0.1:8088/mcp"


def build_vibeue_preflight_inventory(
    *,
    endpoint: str = DEFAULT_ENDPOINT,
    uproject: str,
    ue_version: str,
    project_is_copy: bool,
    read_only_probe_path: str,
    captured_at: str | None = None,
    host_os: str | None = None,
    tcp_probe: TcpProbe = probe_tcp_endpoint,
    read_only_probe: ReadOnlyProtocolProbe | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    return build_blocked_preflight_inventory(
        backend_id=BACKEND_ID,
        endpoint=endpoint,
        uproject=uproject,
        ue_version=ue_version,
        project_is_copy=project_is_copy,
        captured_at=captured_at,
        host_os=host_os,
        read_only_probe_path=read_only_probe_path,
        source={
            "name": "VibeUE",
            "url": "https://github.com/kevinpbuckley/VibeUE",
            "version_basis": "E1 public docs; no local R2 probe passed",
            "docs_url": "https://www.vibeue.com/docs/ai-clients",
        },
        transport_auth="api_key",
        claimed_features={
            "assets": True,
            "actors": True,
            "niagara": True,
            "blueprints": True,
            "materials": True,
            "screenshots": True,
            "logs": True,
        },
        escape_hatches=["execute_python"],
        license_info={
            "declared": "MIT",
            "commercial_allowed": "yes",
            "notes": "Public license claim only; auth/API-key behavior still needs R2 probe.",
        },
        decision_rationale=(
            "VibeUE remains a candidate backend because public docs show service "
            "and skill-pack patterns, but no local read-only probe has passed."
        ),
        next_action=(
            "Install VibeUE in a disposable copy project, then rerun read-only "
            "inventory against 127.0.0.1:8088."
        ),
        tcp_probe=tcp_probe,
        read_only_probe=read_only_probe,
    )
