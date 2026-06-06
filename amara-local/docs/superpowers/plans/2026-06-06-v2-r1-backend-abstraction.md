# V2 R1 Backend Abstraction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the V2 R1 backend abstraction, explicit router, official UE5.8 adapter parity, and safety classification without changing V1 shot planning/apply behavior.

**Architecture:** Keep `OperationPlan` as the only source of truth. A small backend layer wraps MCP clients and compiles canonical operations into backend calls; the default official backend delegates to the existing MCP client behavior. The router only selects explicitly named backends and rejects unsupported community backends until R2 evidence exists.

**Tech Stack:** Python 3.12, `pytest`, existing `amara_local.mcp_client`, existing `driver.run_operation_plan`.

---

### Task 1: Backend Types And Safety Classification

**Files:**
- Create: `src/amara_local/backends/types.py`
- Test: `src/amara_local/tests/test_backend_types.py`

- [x] **Step 1: Write the failing tests**

```python
from amara_local.backends.types import (
    BackendCall,
    ToolSafetyClass,
    classify_tool,
)


def test_classify_tool_assigns_v2_safety_classes():
    assert classify_tool("toolset_registry.toolsets.core.scene.SceneTools.find_actors") == ToolSafetyClass.READ_ONLY
    assert classify_tool("ToolsetRegistry.EditorAppToolset.CaptureEditorImage") == ToolSafetyClass.READ_ONLY
    assert classify_tool("toolset_registry.toolsets.core.scene.SceneTools.spawn_actor") == ToolSafetyClass.SCENE_WRITE
    assert classify_tool("toolset_registry.toolsets.core.asset.AssetTools.create_folder") == ToolSafetyClass.ASSET_WRITE
    assert classify_tool("toolset_registry.toolsets.core.asset.AssetTools.delete") == ToolSafetyClass.DESTRUCTIVE
    assert classify_tool("execute_python_code") == ToolSafetyClass.ESCAPE_HATCH


def test_backend_call_records_classification():
    call = BackendCall(
        tool="ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
        arguments={},
    )

    assert call.safety_class == ToolSafetyClass.READ_ONLY
    assert call.to_tool_call() == {
        "tool": "ToolsetRegistry.EditorAppToolset.CaptureEditorImage",
        "arguments": {},
    }
```

- [x] **Step 2: Run tests to verify they fail**

Run: `python -m pytest src\amara_local\tests\test_backend_types.py -q`

Expected: import failure because `amara_local.backends.types` does not exist.

- [x] **Step 3: Implement minimal types**

Define:
- `ToolSafetyClass(StrEnum)`: `read_only`, `scene_write`, `asset_write`, `destructive`, `escape_hatch`, `unknown`
- `BackendCall(dataclass)`: `tool`, `arguments`, computed `safety_class`, `to_tool_call()`
- `UEBackend(Protocol)`: `initialize`, `inventory`, `classify`, `compile`, `call`
- `classify_tool(tool_name: str) -> ToolSafetyClass`

- [x] **Step 4: Run focused tests**

Run: `python -m pytest src\amara_local\tests\test_backend_types.py -q`

Expected: `2 passed`.

### Task 2: Official Backend Adapter And Router

**Files:**
- Modify: `src/amara_local/backends/official_ue58.py`
- Create: `src/amara_local/backends/router.py`
- Test: `src/amara_local/tests/test_backend_router.py`

- [x] **Step 1: Write failing router/adapter tests**

```python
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
    backend = get_backend("official_ue58_mcp", client_factory=lambda url: FakeClient())

    assert isinstance(backend, OfficialUE58Backend)
    assert backend.backend_id == "official_ue58_mcp"


def test_router_rejects_unimplemented_community_backend():
    with pytest.raises(ValueError, match="unsupported backend"):
        get_backend("vibeue")


def test_official_backend_initializes_and_compiles_operation():
    client = FakeClient()
    backend = OfficialUE58Backend(mcp_url="http://127.0.0.1:8586/mcp", client_factory=lambda url: client)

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
```

- [x] **Step 2: Run tests to verify they fail**

Run: `python -m pytest src\amara_local\tests\test_backend_router.py -q`

Expected: import failure for router/backend class.

- [x] **Step 3: Implement adapter and router**

Add `OfficialUE58Backend` to `official_ue58.py`:
- Constructor accepts `mcp_url` and optional `client_factory`.
- `initialize()` creates an `MCPClient`, calls `initialize()` and `send_initialized()`, stores the client, and returns a session object/dict.
- `classify(tool_name)` delegates to `classify_tool`.
- `compile(operation)` returns one `BackendCall` from `operation["tool"]` and `operation["arguments"]`.
- `call(call)` delegates to `mcp_client.call_tool(call.tool, call.arguments)`.

Add `get_backend(name, mcp_url=MCP_URL, client_factory=MCPClient)` to `router.py`.

- [x] **Step 4: Run focused tests**

Run: `python -m pytest src\amara_local\tests\test_backend_router.py -q`

Expected: `3 passed`.

### Task 3: CLI Shot Apply Backend Parity

**Files:**
- Modify: `src/amara_local/cli.py`
- Test: `src/amara_local/tests/test_cli.py`

- [x] **Step 1: Write failing CLI parity test**

Add a test that invokes:

```python
cli_module.main(
    [
        "shot",
        "apply",
        "--plan",
        str(plan_path),
        "--output-root",
        str(tmp_path / "outputs"),
        "--trace-id",
        "trace-cli-backend-execute",
        "--execute",
        "--backend",
        "official_ue58_mcp",
        "--mcp-url",
        "http://127.0.0.1:8586/mcp",
    ]
)
```

Expected assertions:
- fake client initialized and sent initialized notification once
- `load_recommended_toolsets` is still called by `driver.run_operation_plan`
- first operation result remains identical to current V1 execute path
- report status is `executed`

- [x] **Step 2: Run the single test to verify it fails**

Run: `python -m pytest src\amara_local\tests\test_cli.py::test_shot_apply_execute_can_use_official_backend_router -q`

Expected: argparse failure because `--backend` is not recognized.

- [x] **Step 3: Implement CLI backend option**

In `shot apply` and `shot rollback`, add `--backend` with choices `["official_ue58_mcp"]`.

Change `_execute_client(args)`:
- If `args.execute` is false, return `None`.
- If `args.backend == "official_ue58_mcp"`, get backend via router, initialize it, and return the initialized backend’s MCP client-compatible callable object.
- Preserve current MCP client behavior for omitted/default backend.

- [x] **Step 4: Run focused CLI tests**

Run: `python -m pytest src\amara_local\tests\test_cli.py::test_shot_apply_execute_can_use_official_backend_router src\amara_local\tests\test_cli.py::test_shot_apply_execute_initializes_mcp_client -q`

Expected: `2 passed`.

### Task 4: Verification And Review Evidence

**Files:**
- Modify or create: `opus-review/2026-06-06-v2-r1-backend-abstraction.md`

- [x] **Step 1: Run package tests**

Run: `python -m pytest src\amara_local\tests -q`

Expected: all tests pass.

- [x] **Step 2: Run root tests**

Run from `D:\workspace\ue5-niagara`: `python -m pytest -q`

Expected: all tests pass.

- [x] **Step 3: Run whitespace diff check**

Run: `git diff --check`

Expected: no output and exit code 0.

- [x] **Step 4: Record R1 review note**

Create `opus-review/2026-06-06-v2-r1-backend-abstraction.md` with:
- summary of files changed
- V2 PRD requirement mapping for V2-C1/V2-C2/V2-C4/G10/G11 partial coverage
- test commands and results
- explicit note that VibeUE/Monolith are not implemented in this slice
