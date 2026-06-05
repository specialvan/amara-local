# Backend Deep Dive: official_ue58_mcp

日期：2026-06-05

证据等级：E3（本地只读 probe + 本地源码/报告证据），但 “296 tools” 仍需可重跑 inventory 固化后才能进 PRD DoD。

## Executive Findings

1. UE5.8 official route has local evidence as a three-layer stack: `ModelContextProtocol` transport, `ToolsetRegistry` schema/dispatch, concrete `Toolsets`.
2. UE5.8 uses streamable HTTP on `/mcp`: `POST` JSON-RPC, `GET` SSE, `DELETE` cleanup. Local source pins protocol `2025-11-25`.
3. MCP is not auto-running by assumption. Local runbooks use `-StartModelContextProtocolServer`; probe port `8585`, MetaHumans PoC / `amara_local` default port `8586`.
4. Tool exposure is deferred. Initial `tools/list` should expose only `list_toolsets`, `describe_toolset`, `load_toolset`; concrete tools appear after `load_toolset`.
5. `amara-local/src/amara_local/mcp_client.py` already implements the hard transport pieces: initialize, initialized notification, session/protocol headers, `tools/call`, `load_toolset`, SSE-by-id parsing.
6. The material gap is governance, not transport: no backend adapter boundary, no per-tool safety catalog, no full schema hash / inventory artifact for execute decisions.
7. Official MCP remains the correct default backend, but execute should require adapter compilation, backend inventory, safety classification, schema-before-write, `/Game/AI_Drafts/` assertion, manifest, rollback, and screenshots.

## Evidence Table

| Claim | Source | Level | Confidence | Notes |
| --- | --- | --- | --- | --- |
| Protocol version/path/port are `2025-11-25`, `/mcp`, default `8000` | `G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ModelContextProtocol\Source\ModelContextProtocol\Public\ModelContextProtocol.h:19,45,46` | E2 | high | Local UE5.8 source. |
| UE binds `POST /mcp`, `GET /mcp`, `DELETE /mcp` | `ModelContextProtocolServer.cpp:402-408` | E2 | high | Same route, three verbs. |
| UE dispatches `tools/list`, `tools/call`, `resources/list`, `resources/read` | `ModelContextProtocolServer.cpp:541-603` | E2 | high | Matches `MCPClient.call_tool`. |
| Toolset loading is deferred and emits `tools/list_changed` | `ModelContextProtocolToolsetRegistryAdapter.cpp:167-184,286-338` | E2 | high | Explains SSE notification-before-result behavior. |
| Toolset callable functions use `meta=(AICallable)` | `ToolsetDefinition.h:12-32` | E2 | high | Official ToolsetRegistry contract. |
| Probe project enables `ModelContextProtocol`, `AllToolsets`, Sequencer/MRQ/Niagara plugins | `research/UE58McpProbe/UE58McpProbe.uproject:3-26` | E2 | high | Local probe configuration. |
| Runtime reports prove sessions at `8585` and `8586` with protocol/session metadata | `amara-research/docs/ue5-ai-mcp/reports/phase0-inventory.latest.json`, `metahumans-phase0.current.json` | E3 | high | Read-only inventory, not write proof. |
| Current `amara_local` config sets `MCP_URL=8586`, `WRITE_SCOPE=/Game/AI_Drafts/`, protected `MetaHumanSample_Sequence` | `amara-local/src/amara_local/config.py` | E2 | high | Governance baseline. |
| `mcp_client.py` implements initialize/session headers/tools/call/load toolset/SSE-by-id | `amara-local/src/amara_local/mcp_client.py` | E2 | high | Core default backend implementation. |
| `planner.py` and `ink_impact.py` directly bind operations to official tool names | `amara-local/src/amara_local/orchestrate/planner.py`, `amara-local/src/amara_local/templates/ink_impact.py` | E2 | high | This is useful today but is also the adapter gap. |
| MCP streamable HTTP behavior is part of the protocol spec | https://modelcontextprotocol.io/specification/2025-11-25/basic/transports | E1 | high | Protocol primary source; UE source remains implementation source. |

## Fit-Gap Matrix

| Area | Fit | Gap / Risk | Required Addition |
| --- | --- | --- | --- |
| Default backend | Already practical default via `MCP_URL=8586` | Backend identity implicit | Add `official_ue58_mcp` backend id and adapter wrapper. |
| Handshake | Session id/protocol headers implemented | No inventory record of negotiated capabilities | Persist handshake metadata in backend inventory. |
| SSE handling | `_find_sse_payload_by_id` ignores notification-first SSE | Needs live regression when UE changes | Add live probe fixture for `load_toolset`. |
| Tool inventory | Recommended toolsets known; reports prove subset counts | No full before/after `tools/list` artifact | Store tool catalog, schema hash, loaded toolset list. |
| Operation planning | `OperationPlan` exists and scoped writes are generated | Direct official tool names in operations | Compile canonical operations through adapter. |
| Safety | write scope/protected assets exist | `assert_plan_safe` checks writes, not operation tool safety | Add safety catalog. |
| Niagara | Template reads schema/topology before set/compile check | `SetSystemData.propertyValues` is generic JSON; template may not exist | Verify template and live user variables before execute. |
| Rollback | Draft asset/actor rollback plan exists | Rollback deletes are destructive tools | Classify rollback operations and require dry-run review. |

## PRD Edits

Replace narrow C6 with:

> C6 UE 控制后端：默认 backend 为 `official_ue58_mcp`，使用 UE5.8 official ModelContextProtocol + ToolsetRegistry。所有执行必须经过 backend inventory、tool safety classification、canonical `OperationPlan` adapter、dry-run manifest、rollback plan、截图证据和 `/Game/AI_Drafts/` scope assertion；不得从 planner 直接调用任意 MCP tool。

Add gates:

- G9 Backend Inventory: endpoint, protocol version, session id, loaded toolsets, tool counts, schema hash, read-only probe, safety class.
- G10 Official MCP Transport: initialize, initialized notification, `tools/call`, `load_toolset`, SSE-by-id against `2025-11-25`.
- G11 Safety Catalog: execute only classified read/view/scoped scene/scoped asset writes; destructive/escape hatch need explicit approval.
- G12 Schema-Before-Write: Niagara/Sequencer writes must capture relevant schema/topology in the same run.
- G13 Production Boundary: real projects run from copied UE project; never overwrite `MetaHumanSample_Sequence`; MRQ/save/delete requires human approval.

## Opus Review Checklist

- Replay initial `tools/list`, `load_toolset`, then `tools/list`; confirm or downgrade the 296-tools claim.
- Re-run `describe_toolset` for the 10 recommended toolsets and compare counts.
- Inspect whether schema snippets are only snippets; require full schema/hash before execute.
- Try a malicious plan: safe `writes` plus unsafe `operation.tool` such as asset delete. Current safety should fail until classification is added.
- Confirm `ink_impact.py` parameters match live Niagara schema and template path exists.
- Verify reports marked read-only correspond to scripts that never call create/move/delete/save.
