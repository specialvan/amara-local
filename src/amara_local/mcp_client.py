"""Minimal JSON-RPC client for the UE5 MCP bridge."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


PROTOCOL_VERSION = "2025-11-25"
TIMEOUT_SECONDS = 15


class MCPConnectionError(RuntimeError):
    """Raised when the MCP endpoint cannot be reached."""


class MCPClient:
    def __init__(self, url: str):
        self._url = url
        self._session_id: str | None = None
        self._initialized = False

    def initialize(self) -> dict[str, Any]:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "amara_local", "version": "0.1"},
            },
        }

        response_payload, response_headers = self._post_json(payload)
        self._session_id = response_headers.get("Mcp-Session-Id")
        self._initialized = True
        return response_payload.get("result", response_payload)

    def send_initialized(self) -> None:
        session_id = self.session_id
        if session_id is None:
            raise RuntimeError("MCP session id is unavailable")

        self._post_json(
            {
                "jsonrpc": "2.0",
                "method": "notifications/initialized",
                "params": {},
            },
            extra_headers={
                "Mcp-Session-Id": session_id,
                "Mcp-Protocol-Version": PROTOCOL_VERSION,
            },
        )

    @property
    def session_id(self) -> str | None:
        if not self._initialized:
            raise RuntimeError("MCP session has not been initialized")
        return self._session_id

    def _post_json(
        self,
        payload: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
    ) -> tuple[dict[str, Any], Any]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if extra_headers:
            headers.update(extra_headers)

        request = urllib.request.Request(
            self._url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=TIMEOUT_SECONDS
            ) as response:
                return json.loads(response.read().decode("utf-8")), response.headers
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise MCPConnectionError(
                f"Unable to connect to MCP endpoint {self._url}"
            ) from exc
