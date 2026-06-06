"""Monolith R2 preflight inventory wrapper."""

from __future__ import annotations

from typing import Any

from amara_local.backends.preflight import ReadOnlyProtocolProbe, TcpProbe
from amara_local.backends.preflight import build_blocked_preflight_inventory
from amara_local.backends.preflight import probe_tcp_endpoint


BACKEND_ID = "monolith"
DEFAULT_ENDPOINT = "http://127.0.0.1:9316"


def build_monolith_preflight_inventory(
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
            "name": "Monolith UE MCP",
            "url": "https://github.com/tumourlove/monolith",
            "version_basis": "E1 public docs; no local R2 probe passed",
            "docs_url": "https://github.com/tumourlove/monolith/blob/master/Docs/API_REFERENCE.md",
        },
        transport_auth="none",
        claimed_features={
            "assets": True,
            "actors": True,
            "sequencer": True,
            "niagara": True,
            "blueprints": True,
            "materials": True,
            "logs": True,
            "source_or_api_index": True,
            "project_impact_analysis": True,
        },
        escape_hatches=["console"],
        license_info={
            "declared": "MIT",
            "commercial_allowed": "yes",
            "notes": "Public license claim only; port/CORS/auto-update risks still need R2 probe.",
        },
        decision_rationale=(
            "Monolith remains a candidate read-only discovery backend, but its "
            "9316 network exposure risk must pass loopback preflight first."
        ),
        next_action=(
            "Run Monolith only in a disposable copy project, verify loopback "
            "binding, then collect discover/guide read-only inventory."
        ),
        tcp_probe=tcp_probe,
        read_only_probe=read_only_probe,
    )
