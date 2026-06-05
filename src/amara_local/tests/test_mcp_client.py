import json
import urllib.error

import pytest

import amara_local.mcp_client as mcp_client_module
from amara_local.mcp_client import MCPClient, MCPConnectionError


class FakeResponse:
    def __init__(self, payload, headers=None):
        self._payload = json.dumps(payload).encode("utf-8")
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return self._payload


def request_payload(request):
    return json.loads(request.data.decode("utf-8"))


def request_headers(request):
    return {key.lower(): value for key, value in request.header_items()}


def test_initialize_returns_result_payload_and_saves_session_id(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["method"] = request.get_method()
        seen["timeout"] = timeout
        seen["headers"] = request_headers(request)
        seen["payload"] = request_payload(request)
        return FakeResponse(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "result": {"capabilities": {"tools": {"listChanged": True}}},
            },
            headers={"Mcp-Session-Id": "session-123"},
        )

    monkeypatch.setattr(mcp_client_module.urllib.request, "urlopen", fake_urlopen)

    client = MCPClient("http://127.0.0.1:8586/mcp")

    assert client.initialize() == {"capabilities": {"tools": {"listChanged": True}}}
    assert client.session_id == "session-123"
    assert seen == {
        "url": "http://127.0.0.1:8586/mcp",
        "method": "POST",
        "timeout": 15,
        "headers": {
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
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

    def fake_urlopen(request, timeout):
        return FakeResponse(payload, headers={"Mcp-Session-Id": "session-456"})

    monkeypatch.setattr(mcp_client_module.urllib.request, "urlopen", fake_urlopen)

    assert MCPClient("http://127.0.0.1:8586/mcp").initialize() == payload


def test_send_initialized_includes_session_and_protocol_headers(monkeypatch):
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(
            {
                "headers": request_headers(request),
                "payload": request_payload(request),
                "timeout": timeout,
            }
        )
        if len(calls) == 1:
            return FakeResponse(
                {"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {}}},
                headers={"Mcp-Session-Id": "session-abc"},
            )
        return FakeResponse({"jsonrpc": "2.0"})

    monkeypatch.setattr(mcp_client_module.urllib.request, "urlopen", fake_urlopen)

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
    def fake_urlopen(request, timeout):
        raise failure

    monkeypatch.setattr(mcp_client_module.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(MCPConnectionError):
        MCPClient("http://127.0.0.1:8586/mcp").initialize()


def test_session_id_before_initialize_raises_runtime_error():
    client = MCPClient("http://127.0.0.1:8586/mcp")

    with pytest.raises(RuntimeError):
        _ = client.session_id
