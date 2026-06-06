import pytest

from amara_local.backends.official_ue58 import OfficialUE58Backend
from amara_local.backends.router import get_backend
from amara_local.backends.types import ToolSafetyClass


class FakeClient:
    def __init__(self):
        self.calls = []

    def initialize(self):
        self.calls.append("initialize")
        return {"ok": True}

    def send_initialized(self):
        self.calls.append("send_initialized")

    def load_recommended_toolsets(self):
        self.calls.append("load_recommended_toolsets")
        return []

    def call_tool(self, tool, arguments):
        self.calls.append({"tool": tool, "arguments": arguments})
        return {"returnValue": True}


def test_router_returns_official_backend():
    backend = get_backend(
        "official_ue58_mcp",
        client_factory=lambda url: FakeClient(),
    )

    assert isinstance(backend, OfficialUE58Backend)
    assert backend.backend_id == "official_ue58_mcp"


def test_router_rejects_unimplemented_community_backend():
    with pytest.raises(ValueError, match="unsupported backend"):
        get_backend("vibeue")


def test_official_backend_initializes_and_compiles_operation():
    client = FakeClient()
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: client,
    )

    backend.initialize()
    calls = backend.compile(
        {
            "kind": "capture_editor_screenshot",
            "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
            "arguments": {},
        }
    )

    assert client.calls == ["initialize", "send_initialized"]
    assert calls[0].tool == "ToolsetRegistry.EditorAppToolset.CaptureEditorImage"
    assert calls[0].arguments == {}
    assert calls[0].safety_class == ToolSafetyClass.READ_ONLY


def test_official_backend_exposes_driver_call_surface():
    client = FakeClient()
    backend = OfficialUE58Backend(
        mcp_url="http://127.0.0.1:8586/mcp",
        client_factory=lambda url: client,
    )

    backend.initialize()
    loaded = backend.load_recommended_toolsets()
    result = backend.call_tool(
        "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
        {},
    )

    assert loaded == []
    assert result == {"returnValue": True}
    assert client.calls == [
        "initialize",
        "send_initialized",
        "load_recommended_toolsets",
        {
            "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
            "arguments": {},
        },
    ]
