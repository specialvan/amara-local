"""Minimal JSON-RPC client for the UE5 MCP bridge."""

from __future__ import annotations

import json
import http.client
import urllib.parse
from collections.abc import Iterable, Iterator
from typing import Any


PROTOCOL_VERSION = "2025-11-25"
TIMEOUT_SECONDS = 15

RECOMMENDED_TOOLSETS = [
    "toolset_registry.toolsets.core.asset.AssetTools",
    "toolset_registry.toolsets.core.scene.SceneTools",
    "toolset_registry.toolsets.core.actor.ActorTools",
    "ToolsetRegistry.EditorAppToolset",
    "animation_toolset.toolsets.sequencer.SequencerTools",
    "animation_toolset.toolsets.keyframing.SequencerKeyframingTools",
    "animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools",
    "NiagaraToolsets.NiagaraToolset_System",
    "NiagaraToolsets.NiagaraToolset_Component",
    "SlateInspectorToolset.SlateInspectorToolset",
]

READ_ONLY_INVENTORY_TOOLSETS = [
    "toolset_registry.toolsets.core.asset.AssetTools",
    "toolset_registry.toolsets.core.scene.SceneTools",
    "ToolsetRegistry.EditorAppToolset",
    "SlateInspectorToolset.SlateInspectorToolset",
]


class MCPConnectionError(RuntimeError):
    """Raised when the MCP endpoint cannot be reached."""


class MCPClient:
    def __init__(self, url: str):
        self._url = url
        self._session_id: str | None = None
        self._initialized = False
        self._next_request_id = 1

    def initialize(self) -> dict[str, Any]:
        request_id = self._next_json_rpc_id()
        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "amara_local", "version": "0.1"},
            },
        }

        response_payload, response_headers = self._post_json(
            payload,
            expected_id=request_id,
        )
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

    def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        request_id = self._next_json_rpc_id()
        response_payload, _ = self._post_json(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "tools/call",
                "params": {
                    "name": name,
                    "arguments": arguments or {},
                },
            },
            extra_headers=self._session_headers(),
            expected_id=request_id,
        )
        _raise_json_rpc_error(response_payload)
        return response_payload.get("result", response_payload)

    def list_tools(self) -> list[dict[str, Any]]:
        request_id = self._next_json_rpc_id()
        response_payload, _ = self._post_json(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "tools/list",
                "params": {},
            },
            extra_headers=self._session_headers(),
            expected_id=request_id,
        )
        _raise_json_rpc_error(response_payload)
        result = response_payload.get("result", response_payload)
        tools = result.get("tools") if isinstance(result, dict) else None
        return tools if isinstance(tools, list) else []

    def load_toolset(self, toolset_name: str) -> dict[str, Any]:
        return self.call_tool(
            "load_toolset",
            {"toolset_name": toolset_name},
        )

    def load_recommended_toolsets(
        self,
        toolsets: Iterable[str] | None = None,
    ) -> list[dict[str, Any]]:
        selected_toolsets = toolsets if toolsets is not None else RECOMMENDED_TOOLSETS
        return [
            {
                "toolset": toolset_name,
                "result": self.load_toolset(toolset_name),
            }
            for toolset_name in selected_toolsets
        ]

    def get_current_level(self) -> Any:
        return self._call_tool_value(
            "toolset_registry.toolsets.core.scene.SceneTools.get_current_level",
            {},
        )

    def find_actors(
        self,
        root: dict[str, str] | None = None,
        glob: str = "*",
        actor_type: dict[str, str] | None = None,
        tag: str = "",
    ) -> Any:
        return self._call_tool_value(
            "toolset_registry.toolsets.core.scene.SceneTools.find_actors",
            {
                "root": root,
                "glob": glob,
                "actor_type": actor_type,
                "tag": tag,
            },
        )

    def find_assets(
        self,
        folder_path: str = "/Game",
        name: str = "",
        asset_type: dict[str, str] | None = None,
        recursive: bool = True,
    ) -> Any:
        return self._call_tool_value(
            "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
            {
                "folder_path": folder_path,
                "name": name,
                "asset_type": asset_type,
                "recursive": recursive,
            },
        )

    def get_selected_actors(self) -> Any:
        return self._call_tool_value(
            "ToolsetRegistry.EditorAppToolset.GetSelectedActors",
            {},
        )

    def capture_asset_image(
        self,
        asset_path: str,
        b_show_ui: bool = False,
    ) -> Any:
        return self._call_tool_value(
            "ToolsetRegistry.EditorAppToolset.CaptureAssetImage",
            {"assetPath": asset_path, "bShowUI": b_show_ui},
        )

    def capture_editor_image(self) -> Any:
        return self._call_tool_value(
            "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
            {},
        )

    def collect_read_only_inventory(
        self,
        load_toolsets: bool = True,
        toolsets: Iterable[str] | None = None,
        actor_limit: int = 50,
        asset_limit: int = 50,
        include_editor_image: bool = False,
    ) -> dict[str, Any]:
        loaded_toolsets = []
        if load_toolsets:
            loaded_toolsets = self.load_recommended_toolsets(
                toolsets or READ_ONLY_INVENTORY_TOOLSETS
            )

        current_level = _return_value(self.get_current_level())
        actors = _return_value(self.find_actors())
        assets = _return_value(self.find_assets())
        selected_actors = _return_value(self.get_selected_actors())

        return {
            "loaded_toolsets": loaded_toolsets,
            "current_level": current_level,
            "actors": _bounded_items(actors, actor_limit),
            "assets": _bounded_items(assets, asset_limit),
            "selected_actors": selected_actors,
            "editor_image": (
                _return_value(self.capture_editor_image())
                if include_editor_image
                else None
            ),
        }

    @property
    def session_id(self) -> str | None:
        if not self._initialized:
            raise RuntimeError("MCP session has not been initialized")
        return self._session_id

    def _post_json(
        self,
        payload: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
        expected_id: int | None = None,
    ) -> tuple[dict[str, Any], Any]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Connection": "keep-alive",
        }
        if extra_headers:
            headers.update(extra_headers)

        try:
            response_text, response_headers = _post_http(
                self._url,
                json.dumps(payload).encode("utf-8"),
                headers,
                timeout=TIMEOUT_SECONDS,
                expected_id=expected_id,
            )
            response_payload = _parse_response_payload(
                response_text,
                expected_id=expected_id,
            )
            return response_payload, response_headers
        except (http.client.HTTPException, TimeoutError, OSError) as exc:
            raise MCPConnectionError(
                f"Unable to connect to MCP endpoint {self._url}"
            ) from exc

    def _call_tool_value(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> Any:
        return _parse_tool_text_value(self.call_tool(name, arguments))

    def _session_headers(self) -> dict[str, str]:
        session_id = self.session_id
        if session_id is None:
            raise RuntimeError("MCP session id is unavailable")
        return {
            "Mcp-Session-Id": session_id,
            "Mcp-Protocol-Version": PROTOCOL_VERSION,
        }

    def _next_json_rpc_id(self) -> int:
        request_id = self._next_request_id
        self._next_request_id += 1
        return request_id


def _post_http(
    url: str,
    data: bytes,
    headers: dict[str, str],
    timeout: int,
    expected_id: int | None = None,
) -> tuple[str, dict[str, str]]:
    parsed_url = urllib.parse.urlparse(url)
    if parsed_url.scheme not in {"http", "https"}:
        raise OSError(f"Unsupported MCP URL scheme: {parsed_url.scheme}")

    connection_headers = dict(headers)
    connection_headers["Connection"] = "keep-alive"
    path = parsed_url.path or "/"
    if parsed_url.query:
        path = f"{path}?{parsed_url.query}"

    connection_class = (
        http.client.HTTPSConnection
        if parsed_url.scheme == "https"
        else http.client.HTTPConnection
    )
    connection = connection_class(parsed_url.netloc, timeout=timeout)
    try:
        connection.request("POST", path, body=data, headers=connection_headers)
        response = connection.getresponse()
        response_headers = dict(response.getheaders())
        if expected_id is not None and _is_sse_response(response_headers):
            return (
                _read_sse_response_until_id(response, expected_id),
                response_headers,
            )
        return response.read().decode("utf-8"), response_headers
    finally:
        connection.close()


def _is_sse_response(headers: dict[str, str]) -> bool:
    for key, value in headers.items():
        if key.lower() == "content-type":
            return "text/event-stream" in str(value).lower()
    return False


def _read_sse_response_until_id(response: Any, expected_id: int) -> str:
    event_lines: list[str] = []
    while True:
        raw_line = response.readline()
        if raw_line == b"":
            break

        line = raw_line.decode("utf-8")
        event_lines.append(line)
        if line.strip():
            continue

        event_text = "".join(event_lines)
        if _find_sse_payload_by_id(event_text, expected_id) is not None:
            return event_text
        event_lines = []

    event_text = "".join(event_lines)
    if event_text and _find_sse_payload_by_id(event_text, expected_id) is not None:
        return event_text
    return event_text


def _parse_response_payload(
    response_text: str,
    expected_id: int | None,
) -> dict[str, Any]:
    stripped = response_text.strip()
    if not stripped:
        return {}

    if _looks_like_sse(stripped):
        payload = _find_sse_payload_by_id(stripped, expected_id)
        if payload is None:
            raise MCPConnectionError(
                f"No JSON-RPC response found for id {expected_id}"
            )
        return payload

    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise MCPConnectionError("MCP endpoint returned invalid JSON") from exc

    if expected_id is not None and payload.get("id") != expected_id:
        raise MCPConnectionError(
            f"No JSON-RPC response found for id {expected_id}"
        )
    return payload


def _looks_like_sse(response_text: str) -> bool:
    return (
        response_text.startswith("event:")
        or response_text.startswith("data:")
        or "\ndata:" in response_text
    )


def _find_sse_payload_by_id(
    response_text: str,
    expected_id: int | None,
) -> dict[str, Any] | None:
    for data in _iter_sse_data(response_text):
        try:
            payload = json.loads(data)
        except json.JSONDecodeError:
            continue

        if expected_id is None or payload.get("id") == expected_id:
            return payload

    return None


def _iter_sse_data(response_text: str) -> Iterator[str]:
    event_data: list[str] = []
    for line in response_text.splitlines():
        if line.startswith("data:"):
            event_data.append(line[5:].lstrip())
            continue

        if line.strip() == "":
            if event_data:
                yield "\n".join(event_data)
                event_data = []

    if event_data:
        yield "\n".join(event_data)


def _raise_json_rpc_error(payload: dict[str, Any]) -> None:
    error = payload.get("error")
    if error is None:
        return

    if isinstance(error, dict):
        message = error.get("message", json.dumps(error, ensure_ascii=False))
    else:
        message = str(error)
    raise MCPConnectionError(f"MCP JSON-RPC error: {message}")


def _parse_tool_text_value(result: dict[str, Any]) -> Any:
    content = result.get("content")
    if not isinstance(content, list):
        return result

    for item in content:
        if isinstance(item, dict) and isinstance(item.get("text"), str):
            text = item["text"]
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return text

    return result


def _return_value(value: Any) -> Any:
    if isinstance(value, dict) and "returnValue" in value:
        return value["returnValue"]
    return value


def _bounded_items(value: Any, limit: int) -> dict[str, Any]:
    items = value if isinstance(value, list) else ([] if value is None else [value])
    return {
        "count": len(items),
        "sample": items[:limit],
    }
