"""Minimal JSON-RPC client for the UE5 MCP bridge."""

from __future__ import annotations

import json
import http.client
import re
import urllib.parse
from collections.abc import Iterable, Iterator
from typing import Any

from amara_local.config import ACTOR_PREFIX, WRITE_SCOPE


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

UE58_MCP_ADAPTATION_TOOLSETS = [
    "PCGToolset.PCGToolset",
    "toolset_registry.toolsets.core.scene.SceneTools",
    "toolset_registry.toolsets.core.object.ObjectTools",
    "toolset_registry.toolsets.core.asset.AssetTools",
    "ToolsetRegistry.EditorAppToolset",
    "animation_toolset.toolsets.sequencer.SequencerTools",
    "ProgrammaticToolset.ProgrammaticToolset",
    "NiagaraToolsets.NiagaraToolset_System",
    "NiagaraToolsets.NiagaraToolset_Component",
    "GASToolsets.GASToolset",
    "StateTreeToolset.StateTreeToolset",
]

OBJECT_TOOLS_PREFIX = "toolset_registry.toolsets.core.object.ObjectTools"
PCG_TOOLSET_PREFIX = "PCGToolset.PCGToolset"
PROGRAMMATIC_TOOLSET_PREFIX = "ProgrammaticToolset.ProgrammaticToolset"
CANONICAL_PROGRAMMATIC_TOOLSET_PREFIX = (
    "editor_toolset.toolsets.programmatic.ProgrammaticToolset"
)
TOOLSET_NAME_ALIASES = {
    "toolset_registry.toolsets.core.asset.AssetTools": (
        "editor_toolset.toolsets.asset.AssetTools"
    ),
    "toolset_registry.toolsets.core.scene.SceneTools": (
        "editor_toolset.toolsets.scene.SceneTools"
    ),
    "toolset_registry.toolsets.core.actor.ActorTools": (
        "editor_toolset.toolsets.actor.ActorTools"
    ),
    "toolset_registry.toolsets.core.object.ObjectTools": (
        "editor_toolset.toolsets.object.ObjectTools"
    ),
    "ToolsetRegistry.EditorAppToolset": "EditorToolset.EditorAppToolset",
    "ProgrammaticToolset.ProgrammaticToolset": CANONICAL_PROGRAMMATIC_TOOLSET_PREFIX,
    "StateTreeToolset.StateTreeToolset": (
        "state_tree_toolset.toolsets.state_tree.StateTreeTools"
    ),
}
TOP_LEVEL_TOOL_NAMES = frozenset({"list_toolsets", "describe_toolset", "call_tool"})
GAME_PATH_PATTERN = re.compile(r"/Game/[A-Za-z0-9_./:\-]+")
SCENE_ITERATION_PROGRAMMATIC_ALLOWED_OPS = frozenset(
    {
        "ensure_folders",
        "set_actor_transform",
        "set_actor_transforms",
        "set_camera",
        "set_camera_cut",
        "set_light",
        "set_lighting",
        "set_lights",
        "set_material_override",
        "set_material_overrides",
        "set_post_process",
        "tag_actor",
        "tag_actors",
    }
)
SCENE_ITERATION_PROGRAMMATIC_ALLOWED_FIELDS = {
    "ensure_folders": frozenset({"op", "paths"}),
    "set_actor_transform": frozenset({"op", "target", "actor", "ref", "transform"}),
    "set_actor_transforms": frozenset({"op", "items", "transforms"}),
    "set_camera": frozenset(
        {
            "op",
            "target",
            "camera",
            "ref",
            "transform",
            "lens",
            "focal_length",
            "focus_distance",
            "aperture",
        }
    ),
    "set_camera_cut": frozenset(
        {
            "op",
            "camera",
            "target",
            "sequence",
            "start_frame",
            "end_frame",
            "start_time",
            "end_time",
            "duration_seconds",
        }
    ),
    "set_light": frozenset(
        {
            "op",
            "target",
            "light",
            "ref",
            "kind",
            "transform",
            "intensity",
            "color",
            "temperature",
            "visible",
        }
    ),
    "set_lighting": frozenset({"op", "settings", "lights"}),
    "set_lights": frozenset({"op", "lights"}),
    "set_material_override": frozenset(
        {"op", "target", "actor", "material", "slot", "slot_name"}
    ),
    "set_material_overrides": frozenset({"op", "items", "overrides"}),
    "set_post_process": frozenset({"op", "target", "values"}),
    "tag_actor": frozenset({"op", "target", "tags"}),
    "tag_actors": frozenset({"op", "targets", "tags"}),
}


class MCPConnectionError(RuntimeError):
    """Raised when the MCP endpoint cannot be reached."""


class MCPClient:
    def __init__(self, url: str):
        self._url = url
        self._session_id: str | None = None
        self._initialized = False
        self._next_request_id = 1
        self._tool_search_mode = False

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
        call_arguments = arguments or {}
        if self._tool_search_mode and _should_call_tool_via_registry(name):
            meta_payload = self._call_meta_tool_payload(
                name,
                call_arguments,
            )
            if meta_payload is not None:
                _raise_json_rpc_error(meta_payload)
                return meta_payload.get("result", meta_payload)

        request_id = self._next_json_rpc_id()
        response_payload, _ = self._post_json(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "tools/call",
                "params": {
                    "name": name,
                    "arguments": call_arguments,
                },
            },
            extra_headers=self._session_headers(),
            expected_id=request_id,
        )
        if _is_unknown_tool_response(response_payload):
            meta_payload = self._call_meta_tool_payload(
                name,
                call_arguments,
            )
            if meta_payload is not None:
                self._tool_search_mode = True
                response_payload = meta_payload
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
        normalized_tools = tools if isinstance(tools, list) else []
        if _is_ue58_tool_search_tool_listing(normalized_tools):
            self._tool_search_mode = True
        return normalized_tools

    def list_toolsets(self) -> list[dict[str, Any]]:
        """Return the live UE5.8 ToolsetRegistry inventory when exposed."""

        return _normalize_toolset_records(
            _return_value(self._call_tool_value("list_toolsets", {}))
        )

    def describe_toolset(self, toolset_name: str) -> Any:
        """Return a read-only ToolsetRegistry description for one toolset."""

        return _return_value(
            self._call_tool_value(
                "describe_toolset",
                {"toolset_name": canonical_toolset_name(toolset_name)},
            )
        )

    def spawn_pcg_graph_instance(
        self,
        graph_ref: dict[str, Any],
        *,
        name: str,
        transform: dict[str, Any],
        json_params: str | None = None,
    ) -> Any:
        """Spawn a PCG graph instance using a Package.AssetName graph ref."""

        _assert_pcg_graph_ref_uses_package_asset_name(graph_ref)
        assert_pcg_spawn_name_is_policy_safe(
            name,
            "spawn_pcg_graph_instance arguments.name",
        )
        assert_pcg_transform_vectors_are_policy_safe(
            transform,
            "spawn_pcg_graph_instance arguments.transform",
        )
        arguments = {
            "graph": graph_ref,
            "name": name,
            "transform": transform,
        }
        if json_params is not None:
            assert_pcg_json_params_is_policy_safe(json_params, "json_params")
            arguments["jsonParams"] = json_params
        return _return_value(
            self._call_tool_value(
                f"{PCG_TOOLSET_PREFIX}.SpawnGraphInstance",
                arguments,
            )
        )

    def execute_pcg_graph_instance(self, pcg_volume_ref: dict[str, Any]) -> Any:
        """Execute a spawned PCG graph instance with UE reflection arg names."""

        assert_pcg_volume_ref_is_policy_safe(
            pcg_volume_ref,
            "execute_pcg_graph_instance arguments.pCGVolume",
        )
        return _return_value(
            self._call_tool_value(
                f"{PCG_TOOLSET_PREFIX}.ExecuteGraphInstance",
                {"pCGVolume": pcg_volume_ref},
            )
        )

    def list_object_properties(self, object_ref: dict[str, Any]) -> list[dict[str, Any]]:
        """Return exact UE reflection JSON property names for an object ref."""

        return _normalize_property_records(
            _return_value(
                self._call_tool_value(
                    f"{OBJECT_TOOLS_PREFIX}.list_properties",
                    {"object": object_ref},
                )
            )
        )

    def set_object_properties_checked(
        self,
        object_ref: dict[str, Any],
        properties: dict[str, Any],
    ) -> Any:
        """Set object properties only after exact-name discovery."""

        if not isinstance(properties, dict):
            raise ValueError("ObjectTools.set_properties properties must be a dict")

        discovered_properties = self.list_object_properties(object_ref)
        discovered_names = _property_names(discovered_properties)
        unknown_names = [
            name
            for name in properties
            if not isinstance(name, str) or name not in discovered_names
        ]
        if unknown_names:
            discovered_text = ", ".join(discovered_names) or "<none>"
            unknown_text = ", ".join(str(name) for name in unknown_names)
            raise ValueError(
                "Unknown UE reflection property names for "
                f"ObjectTools.set_properties: {unknown_text}. "
                f"Discovered exact names: {discovered_text}"
            )

        return _return_value(
            self._call_tool_value(
                f"{OBJECT_TOOLS_PREFIX}.set_properties",
                {
                    "object": object_ref,
                    "properties": properties,
                },
            )
        )

    def load_toolset(self, toolset_name: str) -> dict[str, Any]:
        canonical_name = canonical_toolset_name(toolset_name)
        if self._tool_search_mode:
            return _tool_search_mode_load_toolset_result(canonical_name)
        try:
            return self.call_tool(
                "load_toolset",
                {"toolset_name": toolset_name},
            )
        except MCPConnectionError as exc:
            if not _is_unknown_tool_message(str(exc)):
                raise
            self._tool_search_mode = True
            return _tool_search_mode_load_toolset_result(canonical_name)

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
            "Connection": "close",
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

    def _call_meta_tool_payload(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any] | None:
        meta_arguments = _meta_tool_arguments(name, arguments)
        if meta_arguments is None:
            return None
        request_id = self._next_json_rpc_id()
        response_payload, _ = self._post_json(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "tools/call",
                "params": {
                    "name": "call_tool",
                    "arguments": meta_arguments,
                },
            },
            extra_headers=self._session_headers(),
            expected_id=request_id,
        )
        return response_payload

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
    if expected_id is not None:
        connection_headers["Connection"] = "keep-alive"
    else:
        connection_headers["Connection"] = "close"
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
    if _looks_like_stale_session_error(message):
        message = (
            f"{message}. MCP session may have expired; re-run initialize and "
            "notifications/initialized before retrying."
        )
    raise MCPConnectionError(f"MCP JSON-RPC error: {message}")


def _is_unknown_tool_response(payload: dict[str, Any]) -> bool:
    error = payload.get("error")
    if error is None:
        return False
    if isinstance(error, dict):
        return _is_unknown_tool_message(error.get("message"))
    return _is_unknown_tool_message(error)


def _is_unknown_tool_message(message: Any) -> bool:
    normalized = str(message).lower()
    return (
        "unknown tool" in normalized
        or "tool '" in normalized
        and "not found" in normalized
    )


def _is_ue58_tool_search_tool_listing(tools: list[dict[str, Any]]) -> bool:
    tool_names = {
        item.get("name")
        for item in tools
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    return (
        bool(tool_names)
        and TOP_LEVEL_TOOL_NAMES.issubset(tool_names)
        and tool_names.issubset(TOP_LEVEL_TOOL_NAMES)
    )


def _tool_search_mode_load_toolset_result(toolset_name: str) -> dict[str, Any]:
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {
                        "returnValue": True,
                        "tool_search_mode": True,
                        "toolset": toolset_name,
                    },
                    ensure_ascii=False,
                ),
            }
        ]
    }


def _looks_like_stale_session_error(message: Any) -> bool:
    normalized = str(message).lower()
    return "session" in normalized and any(
        token in normalized for token in ("invalid", "expired", "unknown", "missing")
    )


def _normalize_toolset_records(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, str):
        return _parse_toolset_catalog_text(value)

    if not isinstance(value, list):
        return []

    records: list[dict[str, Any]] = []
    for item in value:
        if isinstance(item, str):
            records.append({"name": item})
            continue
        if not isinstance(item, dict):
            continue

        record = dict(item)
        name = record.get("name") or record.get("toolset") or record.get("toolset_name")
        if isinstance(name, str) and name.strip():
            record["name"] = name
            records.append(record)
    return records


def _parse_toolset_catalog_text(value: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for raw_line in value.splitlines():
        line = raw_line.strip()
        if not line.startswith("- "):
            continue
        line = line[2:].strip()
        if not line:
            continue
        name, separator, description = line.partition(":")
        name = name.strip()
        if not name:
            continue
        record = {"name": name}
        if separator and description.strip():
            record["description"] = description.strip()
        records.append(record)
    return records


def canonical_toolset_name(toolset_name: str) -> str:
    return TOOLSET_NAME_ALIASES.get(toolset_name, toolset_name)


def canonical_tool_name(tool_name: str) -> str:
    if tool_name in TOP_LEVEL_TOOL_NAMES:
        return tool_name
    parts = tool_name.split(".")
    for index in range(len(parts) - 1, 0, -1):
        toolset_name = ".".join(parts[:index])
        if toolset_name in TOOLSET_NAME_ALIASES:
            return ".".join(
                [canonical_toolset_name(toolset_name), *parts[index:]]
            )
    return tool_name


def canonical_tool_arguments(
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    canonical_name = canonical_tool_name(tool_name)
    if canonical_name == "editor_toolset.toolsets.scene.SceneTools.find_actors":
        canonical_arguments = dict(arguments)
        if "glob" in canonical_arguments and "name" not in canonical_arguments:
            canonical_arguments["name"] = canonical_arguments.pop("glob")
        canonical_arguments.setdefault("name", "*")
        canonical_arguments.setdefault("tag", "")
        canonical_arguments.setdefault("collision_channels", [])
        return canonical_arguments
    return arguments


def _meta_tool_arguments(
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any] | None:
    canonical_name = canonical_tool_name(tool_name)
    canonical_arguments = canonical_tool_arguments(tool_name, arguments)
    if canonical_name in TOP_LEVEL_TOOL_NAMES:
        return {"tool_name": canonical_name, "arguments": canonical_arguments}

    parts = canonical_name.split(".")
    for index in range(len(parts) - 1, 0, -1):
        toolset_name = ".".join(parts[:index])
        tool_tool_name = ".".join(parts[index:])
        if _looks_like_toolset_name(toolset_name):
            return {
                "toolset_name": toolset_name,
                "tool_name": tool_tool_name,
                "arguments": canonical_arguments,
            }
    return None


def _should_call_tool_via_registry(tool_name: str) -> bool:
    canonical_name = canonical_tool_name(tool_name)
    if canonical_name in TOP_LEVEL_TOOL_NAMES:
        return False
    return _meta_tool_arguments(tool_name, {}) is not None


def _looks_like_toolset_name(value: str) -> bool:
    return (
        value.endswith("Toolset")
        or value.endswith("Tools")
        or ".toolsets." in value
        or "Toolset." in value
        or "Toolsets." in value
        or "Toolset_" in value
    )


def _normalize_property_records(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []

    records: list[dict[str, Any]] = []
    for item in value:
        if isinstance(item, str):
            name = item.strip()
            if name:
                records.append({"name": name})
            continue
        if not isinstance(item, dict):
            continue

        record = dict(item)
        name = (
            record.get("name")
            or record.get("propertyName")
            or record.get("property_name")
            or record.get("jsonName")
            or record.get("json_name")
        )
        if isinstance(name, str) and name.strip():
            record["name"] = name.strip()
            records.append(record)
    return records


def _property_names(records: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for record in records:
        name = record.get("name")
        if isinstance(name, str) and name and name not in names:
            names.append(name)
    return names


def assert_pcg_graph_ref_uses_package_asset_name(graph_ref: dict[str, Any]) -> None:
    _assert_pcg_graph_ref_uses_package_asset_name(graph_ref)


def assert_pcg_spawn_name_is_policy_safe(name: Any, label: str) -> None:
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{label} must be a string")
    if not name.startswith(ACTOR_PREFIX):
        raise ValueError(f"{label} must start with {ACTOR_PREFIX}")


def assert_pcg_transform_vectors_are_policy_safe(
    transform: Any,
    label: str,
) -> None:
    if not isinstance(transform, dict):
        raise ValueError(f"{label} must be a dict")
    for key in ("location", "rotation", "scale"):
        if not _is_number_triplet(transform.get(key)):
            raise ValueError(f"{label}.{key} must contain exactly 3 numbers")


def assert_pcg_volume_ref_is_policy_safe(pcg_volume_ref: Any, label: str) -> None:
    if not isinstance(pcg_volume_ref, dict):
        raise ValueError(f"{label} must be a dict")
    ref_path = pcg_volume_ref.get("refPath")
    if not isinstance(ref_path, str) or not ref_path.strip():
        raise ValueError(f"{label}.refPath must be a string")
    if not ref_path.startswith(WRITE_SCOPE):
        raise ValueError(f"{label}.refPath must stay under {WRITE_SCOPE}")
    actor_name = _actor_name_from_ref_path(ref_path)
    if not actor_name.startswith(ACTOR_PREFIX):
        raise ValueError(f"{label} actor must start with {ACTOR_PREFIX}")


def assert_pcg_json_params_is_policy_safe(json_params: Any, label: str) -> None:
    errors = pcg_json_params_policy_errors(json_params, label)
    if errors:
        raise ValueError(errors[0])


def pcg_json_params_policy_errors(json_params: Any, label: str) -> list[str]:
    if not isinstance(json_params, str):
        return [f"{label} must be a string"]
    if not json_params.strip():
        return []
    try:
        parsed = json.loads(json_params)
    except json.JSONDecodeError:
        return [f"{label} must be a JSON object string"]
    if not isinstance(parsed, dict):
        return [f"{label} must be a JSON object string"]
    return _pcg_json_params_path_errors(parsed, label)


def _pcg_json_params_path_errors(value: Any, label: str) -> list[str]:
    errors: list[str] = []
    if isinstance(value, str):
        for path in GAME_PATH_PATTERN.findall(value):
            if not path.startswith(WRITE_SCOPE):
                errors.append(f"{label} path must stay under {WRITE_SCOPE}")
        return errors
    if isinstance(value, dict):
        for key, item in value.items():
            errors.extend(_pcg_json_params_path_errors(key, label))
            errors.extend(_pcg_json_params_path_errors(item, label))
        return errors
    if isinstance(value, (list, tuple)):
        for item in value:
            errors.extend(_pcg_json_params_path_errors(item, label))
    return errors


def assert_programmatic_toolset_payload_is_strict_dict_compatible(
    tool_name: str,
    arguments: dict[str, Any],
) -> None:
    if not _is_programmatic_toolset_tool(tool_name):
        return
    if not isinstance(arguments, dict):
        raise ValueError("ProgrammaticToolset arguments must be a dict")
    if not _has_programmatic_batch_payload(arguments):
        raise ValueError(
            "ProgrammaticToolset arguments must include a non-empty "
            "script/code/operations payload"
        )
    if _contains_dict_get_call(arguments):
        raise ValueError(
            "ProgrammaticToolset strict dict payloads may reject "
            "dict.get(key, default); validate required keys and use "
            "explicit dict[key] access instead"
        )


def scene_iteration_programmatic_operation_policy_errors(
    operations: Any,
    *,
    check_game_paths: bool = True,
) -> list[str]:
    if not isinstance(operations, list):
        return []
    errors: list[str] = []
    for index, operation in enumerate(operations):
        label = f"scene_iteration.programmatic_batch.operations[{index}]"
        if not isinstance(operation, dict):
            errors.append(f"{label} must be a dict")
            continue
        op_name = operation.get("op")
        if not isinstance(op_name, str) or not op_name.strip():
            errors.append(f"{label}.op must be a non-empty string")
            continue
        if op_name not in SCENE_ITERATION_PROGRAMMATIC_ALLOWED_OPS:
            errors.append(
                f"{label}.op is not supported for fast scene iteration"
            )
            continue
        errors.extend(
            _scene_iteration_programmatic_payload_errors(
                operation,
                op_name,
                label,
                check_game_paths=check_game_paths,
            )
        )
    return errors


def scene_iteration_programmatic_context_policy_errors(
    arguments: dict[str, Any],
) -> list[str]:
    operations = arguments.get("operations")
    if not isinstance(operations, list) or not operations:
        return []
    context = arguments.get("context")
    if not isinstance(context, dict):
        return ["Programmatic scene-iteration context must be a dict"]
    if context.get("write_scope") != WRITE_SCOPE:
        return [
            f"Programmatic scene-iteration context.write_scope must be {WRITE_SCOPE}"
        ]
    return []


def _scene_iteration_programmatic_payload_errors(
    operation: dict[str, Any],
    op_name: str,
    label: str,
    *,
    check_game_paths: bool,
) -> list[str]:
    errors: list[str] = []
    allowed_fields = SCENE_ITERATION_PROGRAMMATIC_ALLOWED_FIELDS[op_name]
    for field in sorted(operation):
        if field not in allowed_fields:
            errors.append(f"{label} has unsupported field: {field}")

    if op_name == "ensure_folders":
        errors.extend(_ensure_folders_payload_errors(operation, label))
    elif op_name == "set_post_process":
        errors.extend(_post_process_payload_errors(operation, label))
    else:
        errors.extend(_common_programmatic_payload_errors(operation, label))

    if check_game_paths:
        errors.extend(_programmatic_game_path_scope_errors(operation, label))
    return errors


def _ensure_folders_payload_errors(
    operation: dict[str, Any],
    label: str,
) -> list[str]:
    paths = operation.get("paths")
    if not isinstance(paths, list) or not paths:
        return [f"{label}.paths must be a non-empty list"]
    errors: list[str] = []
    for index, path in enumerate(paths):
        path_label = f"{label}.paths[{index}]"
        if not isinstance(path, str) or not path.strip():
            errors.append(f"{path_label} must be a non-empty string")
        elif not path.startswith(WRITE_SCOPE):
            errors.append(f"{path_label} must stay under {WRITE_SCOPE}")
    return errors


def _post_process_payload_errors(
    operation: dict[str, Any],
    label: str,
) -> list[str]:
    errors = _common_programmatic_payload_errors(operation, label)
    values = operation.get("values")
    if "values" not in operation:
        return errors
    if not isinstance(values, dict) or not values:
        errors.append(f"{label}.values must be a non-empty dict")
        return errors
    for key, value in values.items():
        if not isinstance(key, str) or not key.strip():
            errors.append(f"{label}.values keys must be non-empty strings")
            continue
        if not _is_programmatic_scalar(value):
            errors.append(f"{label}.values.{key} must be a scalar value")
    return errors


def _common_programmatic_payload_errors(
    operation: dict[str, Any],
    label: str,
) -> list[str]:
    errors: list[str] = []
    handled_fields = {
        "op",
        "paths",
        "target",
        "actor",
        "camera",
        "sequence",
        "material",
        "ref",
        "targets",
        "tags",
        "transform",
        "items",
        "transforms",
        "overrides",
        "lights",
        "settings",
        "lens",
        "values",
    }
    for field in ("target", "actor", "camera", "sequence", "material", "ref"):
        if field in operation:
            errors.extend(_ref_like_errors(operation.get(field), f"{label}.{field}"))
    for field in ("targets", "tags"):
        if field in operation:
            errors.extend(_non_empty_string_list_errors(operation.get(field), f"{label}.{field}"))
    if "transform" in operation:
        errors.extend(_transform_payload_errors(operation.get("transform"), f"{label}.transform"))
    for field in ("items", "transforms", "overrides", "lights"):
        if field in operation:
            errors.extend(_safe_payload_list_errors(operation.get(field), f"{label}.{field}"))
    for field in ("settings", "lens"):
        if field in operation:
            errors.extend(_safe_payload_dict_errors(operation.get(field), f"{label}.{field}"))
    for field, value in operation.items():
        if field not in handled_fields:
            errors.extend(_safe_payload_errors(value, f"{label}.{field}"))
    return errors


def _ref_like_errors(value: Any, label: str) -> list[str]:
    if isinstance(value, str) and value.strip():
        return []
    if isinstance(value, dict):
        ref_path = value.get("refPath")
        if isinstance(ref_path, str) and ref_path.strip():
            return []
    return [f"{label} must be a non-empty string or refPath object"]


def _non_empty_string_list_errors(value: Any, label: str) -> list[str]:
    if not isinstance(value, list) or not value:
        return [f"{label} must be a non-empty list"]
    errors: list[str] = []
    for index, item in enumerate(value):
        item_label = f"{label}[{index}]"
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{item_label} must be a non-empty string")
    return errors


def _transform_payload_errors(value: Any, label: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{label} must be a dict"]
    errors: list[str] = []
    for field in ("location", "rotation", "scale"):
        if field in value and not _is_number_triplet(value.get(field)):
            errors.append(f"{label}.{field} must contain exactly 3 numbers")
    errors.extend(_safe_payload_dict_errors(value, label))
    return errors


def _safe_payload_list_errors(value: Any, label: str) -> list[str]:
    if not isinstance(value, list) or not value:
        return [f"{label} must be a non-empty list"]
    errors: list[str] = []
    for index, item in enumerate(value):
        errors.extend(_safe_payload_errors(item, f"{label}[{index}]"))
    return errors


def _safe_payload_dict_errors(value: Any, label: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{label} must be a dict"]
    return _safe_payload_errors(value, label)


def _safe_payload_errors(value: Any, label: str) -> list[str]:
    if _is_programmatic_scalar(value):
        return []
    if isinstance(value, list):
        errors: list[str] = []
        for index, item in enumerate(value):
            errors.extend(_safe_payload_errors(item, f"{label}[{index}]"))
        return errors
    if isinstance(value, dict):
        errors = []
        for key, item in value.items():
            if not isinstance(key, str) or not key.strip():
                errors.append(f"{label} keys must be non-empty strings")
                continue
            if key not in {"location", "rotation", "scale"} and key in {
                "script",
                "code",
                "command",
                "python",
                "eval",
                "expression",
            }:
                errors.append(f"{label} has unsupported field: {key}")
                continue
            errors.extend(_safe_payload_errors(item, f"{label}.{key}"))
        return errors
    return [f"{label} must be a scalar, list, or dict value"]


def _programmatic_game_path_scope_errors(value: Any, label: str) -> list[str]:
    errors: list[str] = []
    if isinstance(value, str):
        for path in GAME_PATH_PATTERN.findall(value):
            if not path.startswith(WRITE_SCOPE):
                errors.append(f"{label} path must stay under {WRITE_SCOPE}: {path}")
        return errors
    if isinstance(value, dict):
        for item in value.values():
            errors.extend(_programmatic_game_path_scope_errors(item, label))
        return errors
    if isinstance(value, (list, tuple)):
        for item in value:
            errors.extend(_programmatic_game_path_scope_errors(item, label))
    return errors


def _is_programmatic_scalar(value: Any) -> bool:
    return isinstance(value, (str, int, float, bool))


def _is_number_triplet(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            for item in value
        )
    )


def _assert_pcg_graph_ref_uses_package_asset_name(graph_ref: dict[str, Any]) -> None:
    ref_path = graph_ref.get("refPath") if isinstance(graph_ref, dict) else None
    if not isinstance(ref_path, str) or not ref_path.strip():
        raise ValueError(
            "PCG graph ref must include refPath using Package.AssetName"
        )
    asset_name = ref_path.rstrip("/").rsplit("/", 1)[-1]
    if "." not in asset_name:
        raise ValueError(
            "PCG graph refs must use Package.AssetName, for example "
            "/PCG/.../SimpleForest.SimpleForest"
        )


def _actor_name_from_ref_path(ref_path: str) -> str:
    actor_name = ref_path
    for separator in ("/", ":", "."):
        actor_name = actor_name.rsplit(separator, 1)[-1]
    return actor_name


def _is_programmatic_toolset_tool(tool_name: str) -> bool:
    canonical_name = canonical_tool_name(tool_name)
    return canonical_name.startswith(f"{CANONICAL_PROGRAMMATIC_TOOLSET_PREFIX}.")


def _has_programmatic_batch_payload(arguments: dict[str, Any]) -> bool:
    for key in ("script", "code"):
        value = arguments.get(key)
        if isinstance(value, str) and value.strip():
            return True
    operations = arguments.get("operations")
    return isinstance(operations, list) and len(operations) > 0


def _contains_dict_get_call(value: Any) -> bool:
    if isinstance(value, str):
        normalized = "".join(value.split())
        return ".get(" in normalized
    if isinstance(value, dict):
        return any(_contains_dict_get_call(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(_contains_dict_get_call(item) for item in value)
    return False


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
