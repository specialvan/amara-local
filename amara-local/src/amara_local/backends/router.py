"""Explicit V2 backend selection."""

from __future__ import annotations

from typing import Any

from amara_local.backends.official_ue58 import BACKEND_ID, OfficialUE58Backend
from amara_local.backends.risk_registry import DEFAULT_RISK_ONLY_BACKEND_IDS
from amara_local.config import MCP_URL
from amara_local.mcp_client import MCPClient


def get_backend(
    name: str,
    *,
    mcp_url: str = MCP_URL,
    client_factory: Any = MCPClient,
) -> OfficialUE58Backend:
    backend_name = str(name or "").strip()
    if backend_name == BACKEND_ID:
        return OfficialUE58Backend(
            mcp_url=mcp_url,
            client_factory=client_factory,
        )
    if backend_name in DEFAULT_RISK_ONLY_BACKEND_IDS:
        raise ValueError(
            f"{backend_name} is risk_only and cannot be selected as an execute backend"
        )
    raise ValueError(f"unsupported backend: {name}")
