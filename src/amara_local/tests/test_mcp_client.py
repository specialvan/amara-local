import json
import urllib.error

import pytest

import amara_local.mcp_client as mcp_client_module
from amara_local.mcp_client import MCPClient, MCPConnectionError


class FakeResponse:
    def __init__(self, payload=None, headers=None, raw_text=None):
        if raw_text is None:
            self._payload = json.dumps(payload).encode("utf-8")
        else:
            self._payload = raw_text.encode("utf-8")
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return self._payload


def request_payload(request):
    return json.loads(request.decode("utf-8"))


def request_headers(headers):
    return {key.lower(): value for key, value in headers.items()}


def install_fake_http(monkeypatch, responses, calls=None):
    calls = calls if calls is not None else []

    def fake_post(url, data, headers, timeout, expected_id=None):
        calls.append(
            {
                "url": url,
                "method": "POST",
                "headers": request_headers(headers),
                "payload": request_payload(data),
                "timeout": timeout,
            }
        )
        response = responses.pop(0)
        return response.read().decode("utf-8"), response.headers

    monkeypatch.setattr(mcp_client_module, "_post_http", fake_post)
    return calls


def test_http_transport_uses_keep_alive_connection(monkeypatch):
    captured = {}

    class FakeHTTPResponse:
        def read(self):
            return b'{"jsonrpc":"2.0","id":7,"result":{"ok":true}}'

        def getheaders(self):
            return [("Mcp-Session-Id", "session-http")]

    class FakeHTTPConnection:
        def __init__(self, host, timeout):
            captured["host"] = host
            captured["timeout"] = timeout

        def request(self, method, path, body=None, headers=None):
            captured["method"] = method
            captured["path"] = path
            captured["body"] = body
            captured["headers"] = headers

        def getresponse(self):
            return FakeHTTPResponse()

        def close(self):
            captured["closed"] = True

    monkeypatch.setattr(
        mcp_client_module.http.client,
        "HTTPConnection",
        FakeHTTPConnection,
    )

    body, headers = mcp_client_module._post_http(
        "http://127.0.0.1:8586/mcp?session=1",
        b'{"jsonrpc":"2.0","id":7}',
        {"Accept": "application/json, text/event-stream"},
        timeout=15,
    )

    assert body == '{"jsonrpc":"2.0","id":7,"result":{"ok":true}}'
    assert headers == {"Mcp-Session-Id": "session-http"}
    assert captured == {
        "host": "127.0.0.1:8586",
        "timeout": 15,
        "method": "POST",
        "path": "/mcp?session=1",
        "body": b'{"jsonrpc":"2.0","id":7}',
        "headers": {
            "Accept": "application/json, text/event-stream",
            "Connection": "keep-alive",
        },
        "closed": True,
    }


def test_http_transport_stops_sse_read_after_matching_json_rpc_id(monkeypatch):
    captured = {}

    class FakeHTTPResponse:
        def __init__(self):
            self._lines = iter(
                [
                    b"event: message\n",
                    b'data: {"jsonrpc":"2.0","id":99,"result":{"ignored":true}}\n',
                    b"\n",
                    b"event: message\n",
                    b'data: {"jsonrpc":"2.0","method":"notifications/tools/list_changed","params":{}}\n',
                    b"\n",
                    b"event: message\n",
                    b'data: {"jsonrpc":"2.0","id":7,"result":{"ok":true}}\n',
                    b"\n",
                ]
            )
            self.read_called = False

        def read(self):
            self.read_called = True
            raise AssertionError("SSE response should not be read to EOF")

        def readline(self):
            return next(self._lines)

        def getheaders(self):
            return [("Content-Type", "text/event-stream")]

    class FakeHTTPConnection:
        def __init__(self, host, timeout):
            captured["host"] = host
            captured["timeout"] = timeout
            self.response = FakeHTTPResponse()

        def request(self, method, path, body=None, headers=None):
            captured["method"] = method
            captured["path"] = path
            captured["body"] = body
            captured["headers"] = headers

        def getresponse(self):
            return self.response

        def close(self):
            captured["closed"] = True

    monkeypatch.setattr(
        mcp_client_module.http.client,
        "HTTPConnection",
        FakeHTTPConnection,
    )

    body, headers = mcp_client_module._post_http(
        "http://127.0.0.1:8586/mcp",
        b'{"jsonrpc":"2.0","id":7}',
        {"Accept": "application/json, text/event-stream"},
        timeout=15,
        expected_id=7,
    )

    assert mcp_client_module._parse_response_payload(body, expected_id=7) == {
        "jsonrpc": "2.0",
        "id": 7,
        "result": {"ok": True},
    }
    assert headers == {"Content-Type": "text/event-stream"}
    assert captured["closed"] is True


def test_initialize_returns_result_payload_and_saves_session_id(monkeypatch):
    calls = install_fake_http(
        monkeypatch,
        [
            FakeResponse(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "result": {"capabilities": {"tools": {"listChanged": True}}},
            },
            headers={"Mcp-Session-Id": "session-123"},
            )
        ],
    )

    client = MCPClient("http://127.0.0.1:8586/mcp")

    assert client.initialize() == {"capabilities": {"tools": {"listChanged": True}}}
    assert client.session_id == "session-123"
    assert calls[0] == {
        "url": "http://127.0.0.1:8586/mcp",
        "method": "POST",
        "timeout": 15,
        "headers": {
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
            "connection": "keep-alive",
        },
        "payload": {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "amara_local", "version": "0.1"},
            },
        },
    }


def test_initialize_returns_full_payload_when_result_is_absent(monkeypatch):
    payload = {"jsonrpc": "2.0", "id": 1, "capabilities": {"prompts": {}}}

    install_fake_http(
        monkeypatch,
        [FakeResponse(payload, headers={"Mcp-Session-Id": "session-456"})],
    )

    assert MCPClient("http://127.0.0.1:8586/mcp").initialize() == payload


def test_send_initialized_includes_session_and_protocol_headers(monkeypatch):
    calls = install_fake_http(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-abc"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
        ],
    )

    client = MCPClient("http://127.0.0.1:8586/mcp")
    client.initialize()
    client.send_initialized()

    initialized_call = calls[1]
    assert initialized_call["timeout"] == 15
    assert initialized_call["payload"] == {
        "jsonrpc": "2.0",
        "method": "notifications/initialized",
        "params": {},
    }
    assert initialized_call["headers"] == {
        "content-type": "application/json",
        "accept": "application/json, text/event-stream",
        "connection": "keep-alive",
        "mcp-session-id": "session-abc",
        "mcp-protocol-version": "2025-11-25",
    }


@pytest.mark.parametrize(
    "failure",
    [
        urllib.error.URLError(OSError("connection refused")),
        TimeoutError("timed out"),
    ],
)
def test_initialize_connection_failures_raise_mcp_connection_error(
    monkeypatch, failure
):
    def fake_post(url, data, headers, timeout, expected_id=None):
        raise failure

    monkeypatch.setattr(mcp_client_module, "_post_http", fake_post)

    with pytest.raises(MCPConnectionError):
        MCPClient("http://127.0.0.1:8586/mcp").initialize()


def test_session_id_before_initialize_raises_runtime_error():
    client = MCPClient("http://127.0.0.1:8586/mcp")

    with pytest.raises(RuntimeError):
        _ = client.session_id


def initialized_client(monkeypatch, responses, calls=None):
    calls = install_fake_http(monkeypatch, responses, calls=calls)

    client = MCPClient("http://127.0.0.1:8586/mcp")
    client.initialize()
    client.send_initialized()
    return client


def test_list_tools_requests_tools_list_with_initialized_session(monkeypatch):
    calls = []
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-tools"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            FakeResponse(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "result": {
                        "tools": [
                            {
                                "name": "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
                                "inputSchema": {"type": "object"},
                            }
                        ]
                    },
                }
            ),
        ],
        calls=calls,
    )

    tools = client.list_tools()

    assert tools == [
        {
            "name": "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
            "inputSchema": {"type": "object"},
        }
    ]
    assert calls[2]["headers"] == {
        "content-type": "application/json",
        "accept": "application/json, text/event-stream",
        "connection": "keep-alive",
        "mcp-session-id": "session-tools",
        "mcp-protocol-version": "2025-11-25",
    }
    assert calls[2]["payload"] == {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {},
    }


def test_call_tool_parses_sse_by_matching_json_rpc_id(monkeypatch):
    calls = []
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-tool"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            FakeResponse(
                raw_text=(
                    "event: message\n"
                    'data: {"jsonrpc":"2.0","method":"notifications/tools/list_changed","params":{}}\n'
                    "\n"
                    "event: message\n"
                    'data: {"jsonrpc":"2.0","id":99,"result":{"content":[{"type":"text","text":"wrong"}]}}\n'
                    "\n"
                    "event: message\n"
                    'data: {"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"ok"}]}}\n'
                    "\n"
                )
            ),
        ],
        calls=calls,
    )

    result = client.call_tool("load_toolset", {"toolset_name": "Example.Tools"})

    assert result == {"content": [{"type": "text", "text": "ok"}]}
    assert calls[2]["headers"] == {
        "content-type": "application/json",
        "accept": "application/json, text/event-stream",
        "connection": "keep-alive",
        "mcp-session-id": "session-tool",
        "mcp-protocol-version": "2025-11-25",
    }
    assert calls[2]["payload"] == {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "load_toolset",
            "arguments": {"toolset_name": "Example.Tools"},
        },
    }


def test_call_tool_raises_for_matching_json_rpc_error(monkeypatch):
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-error"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            FakeResponse(
                raw_text=(
                    "event: message\n"
                    'data: {"jsonrpc":"2.0","id":2,"error":{"code":-32602,"message":"bad args"}}\n'
                    "\n"
                )
            ),
        ],
    )

    with pytest.raises(MCPConnectionError, match="bad args"):
        client.call_tool("bad_tool", {})


def test_call_tool_raises_when_sse_has_no_matching_result(monkeypatch):
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-missing"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            FakeResponse(
                raw_text=(
                    "event: message\n"
                    'data: {"jsonrpc":"2.0","method":"notifications/tools/list_changed","params":{}}\n'
                    "\n"
                    "event: message\n"
                    'data: {"jsonrpc":"2.0","id":99,"result":{"content":[]}}\n'
                    "\n"
                )
            ),
        ],
    )

    with pytest.raises(MCPConnectionError, match="No JSON-RPC response.*id 2"):
        client.call_tool("load_toolset", {"toolset_name": "Example.Tools"})


def test_call_tool_requires_initialized_session(monkeypatch):
    client = MCPClient("http://127.0.0.1:8586/mcp")

    with pytest.raises(RuntimeError):
        client.call_tool("load_toolset", {})


def test_load_recommended_toolsets_calls_production_toolsets(monkeypatch):
    calls = []
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-load"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            FakeResponse(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "result": {"content": [{"type": "text", "text": "loaded asset"}]},
                }
            ),
            FakeResponse(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "result": {"content": [{"type": "text", "text": "loaded scene"}]},
                }
            ),
        ],
        calls=calls,
    )

    results = client.load_recommended_toolsets(
        [
            "toolset_registry.toolsets.core.asset.AssetTools",
            "toolset_registry.toolsets.core.scene.SceneTools",
        ]
    )

    assert results == [
        {
            "toolset": "toolset_registry.toolsets.core.asset.AssetTools",
            "result": {"content": [{"type": "text", "text": "loaded asset"}]},
        },
        {
            "toolset": "toolset_registry.toolsets.core.scene.SceneTools",
            "result": {"content": [{"type": "text", "text": "loaded scene"}]},
        },
    ]
    assert [
        call["payload"]["params"]["arguments"]["toolset_name"]
        for call in calls[2:]
    ] == [
        "toolset_registry.toolsets.core.asset.AssetTools",
        "toolset_registry.toolsets.core.scene.SceneTools",
    ]


@pytest.mark.parametrize(
    ("method_name", "args", "tool_name", "tool_args"),
    [
        (
            "get_current_level",
            (),
            "toolset_registry.toolsets.core.scene.SceneTools.get_current_level",
            {},
        ),
        (
            "find_actors",
            (),
            "toolset_registry.toolsets.core.scene.SceneTools.find_actors",
            {"root": None, "glob": "*", "actor_type": None, "tag": ""},
        ),
        (
            "find_assets",
            (),
            "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
            {
                "folder_path": "/Game",
                "name": "",
                "asset_type": None,
                "recursive": True,
            },
        ),
        (
            "get_selected_actors",
            (),
            "ToolsetRegistry.EditorAppToolset.GetSelectedActors",
            {},
        ),
        (
            "capture_asset_image",
            ("/Game/Props/SM_Chair",),
            "ToolsetRegistry.EditorAppToolset.CaptureAssetImage",
            {"assetPath": "/Game/Props/SM_Chair", "bShowUI": False},
        ),
        (
            "capture_editor_image",
            (),
            "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
            {},
        ),
    ],
)
def test_read_only_inventory_wrappers_return_structured_tool_values(
    monkeypatch, method_name, args, tool_name, tool_args
):
    calls = []
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-readonly"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            FakeResponse(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(
                                    {"returnValue": ["structured-value"]}
                                ),
                            }
                        ]
                    },
                }
            ),
        ],
        calls=calls,
    )

    result = getattr(client, method_name)(*args)

    assert result == {"returnValue": ["structured-value"]}
    assert calls[2]["payload"] == {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": tool_args},
    }


def test_find_assets_allows_conservative_filters(monkeypatch):
    calls = []
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-assets"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            FakeResponse(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps({"returnValue": []}),
                            }
                        ]
                    },
                }
            ),
        ],
        calls=calls,
    )

    client.find_assets(
        folder_path="/Game/AI_Drafts",
        name="ink",
        asset_type={"refPath": "/Script/Niagara.NiagaraSystem"},
        recursive=False,
    )

    assert calls[2]["payload"]["params"]["arguments"] == {
        "folder_path": "/Game/AI_Drafts",
        "name": "ink",
        "asset_type": {"refPath": "/Script/Niagara.NiagaraSystem"},
        "recursive": False,
    }


def tool_result_response(request_id, value):
    return FakeResponse(
        {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps({"returnValue": value}),
                    }
                ]
            },
        }
    )


def test_collect_read_only_inventory_returns_bounded_structured_report(
    monkeypatch,
):
    calls = []
    client = initialized_client(
        monkeypatch,
        [
            FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-inventory"},
            ),
            FakeResponse({"jsonrpc": "2.0"}),
            tool_result_response(2, "/Game/Maps/ShotLevel"),
            tool_result_response(
                3,
                [{"refPath": "ActorA"}, {"refPath": "ActorB"}],
            ),
            tool_result_response(
                4,
                ["/Game/Props/SM_Chair", "/Game/Props/SM_Torch"],
            ),
            tool_result_response(5, [{"refPath": "HeroActor"}]),
            tool_result_response(
                6,
                {"mimeType": "image/png", "data": "base64-image"},
            ),
        ],
        calls=calls,
    )

    inventory = client.collect_read_only_inventory(
        load_toolsets=False,
        actor_limit=1,
        asset_limit=1,
        include_editor_image=True,
    )

    assert inventory == {
        "loaded_toolsets": [],
        "current_level": "/Game/Maps/ShotLevel",
        "actors": {
            "count": 2,
            "sample": [{"refPath": "ActorA"}],
        },
        "assets": {
            "count": 2,
            "sample": ["/Game/Props/SM_Chair"],
        },
        "selected_actors": [{"refPath": "HeroActor"}],
        "editor_image": {"mimeType": "image/png", "data": "base64-image"},
    }
    assert [call["payload"]["params"]["name"] for call in calls[2:]] == [
        "toolset_registry.toolsets.core.scene.SceneTools.get_current_level",
        "toolset_registry.toolsets.core.scene.SceneTools.find_actors",
        "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
        "ToolsetRegistry.EditorAppToolset.GetSelectedActors",
        "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
    ]
