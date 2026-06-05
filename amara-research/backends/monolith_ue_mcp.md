# Backend Deep Dive: Monolith and db-lyon/UE-MCP

日期：2026-06-05

证据等级：E1（公开 docs/README）为主。未安装、未本地 probe。

## Executive Findings

1. Monolith is a broad UE action surface plus discovery/offline index system. Its main value is namespace dispatch, `discover/guide/action_schema`, project/source/config offline query, and deep Niagara/Blueprint/source-index surface.
2. UE-MCP is an installable execution stack: TypeScript MCP server via WebSocket JSON-RPC to a UE C++ bridge, 21 category tools, 513+ actions, YAML flows, hooks, retry, rollback, git snapshot.
3. Both manage tool flooding: Monolith uses 29-ish MCP tools over 1.3k+ actions; UE-MCP uses 21 category tools with `action` parameters over 513+ actions.
4. For `amara_local`, Monolith’s first value is read-only discovery/source/asset/schema oracle; UE-MCP’s first value is workflow/rollback execution oracle.
5. Neither should replace official UE5.8 MCP without UE5.8 compatibility proof and scoped E4 write probe.
6. Major risks differ: Monolith has HTTP port/CORS/auto-update supply-chain risk; UE-MCP has BUSL/commercial license and Node+C++ bridge install risk.
7. Recommended approach: read-only schema/query adapter first, small write adapter later; mutating backends must pass write-scope, dry-run, manifest, rollback, screenshot/log evidence gates.

## Evidence Table

| Claim | Source | Level | Confidence | Notes |
| --- | --- | --- | --- | --- |
| Monolith README/API browser/tool headline | https://github.com/tumourlove/monolith | E1 | high | Entry source. |
| Monolith API reference lists namespace/action, discover, guide, offline fallback | https://github.com/tumourlove/monolith/blob/master/Docs/API_REFERENCE.md | E1 | high | Version in doc may lag changelog. |
| Monolith Tool Reference wiki | https://github.com/tumourlove/monolith/wiki/Tool-Reference | E1 | high | Runtime discover still required. |
| Monolith SECURITY: port 9316, full-interface binding, firewall/CORS/auto-update risks | https://github.com/tumourlove/monolith/blob/master/SECURITY.md | E1 | high | Critical for safety gate. |
| Monolith CHANGELOG shows action-count drift and Niagara additions | https://github.com/tumourlove/monolith/blob/master/CHANGELOG.md | E1 | high | Do not hardcode 1389/1391/1396. |
| Monolith SPEC_CORE includes namespace dispatcher, annotations, call log, source query cursor | https://github.com/tumourlove/monolith/blob/master/Docs/SPEC_CORE.md | E1 | high | Architecture evidence. |
| Monolith MIT license | https://github.com/tumourlove/monolith/blob/master/LICENSE | E1 | high | Lower license risk. |
| UE-MCP README: Node MCP + C++ bridge, 21 category tools, 513+ actions, YAML flow engine | https://github.com/db-lyon/ue-mcp | E1 | high | Also lists UE 5.4-5.7 Windows, Linux 5.6+. |
| UE-MCP architecture | https://db-lyon.github.io/ue-mcp/architecture/ | E1 | high | stdio MCP -> WebSocket JSON-RPC -> C++ bridge -> UE API. |
| UE-MCP tool reference | https://db-lyon.github.io/ue-mcp/tool-reference/ | E1 | high | 21 category tools / 513+ actions. |
| UE-MCP flows | https://db-lyon.github.io/ue-mcp/flows/ | E1 | high | YAML, hooks, retry, rollback_on_failure, git snapshot. |
| UE-MCP handler conventions | https://db-lyon.github.io/ue-mcp/handler-conventions/ | E1 | high | Need review for rollback contracts. |
| UE-MCP security | https://github.com/db-lyon/ue-mcp/blob/main/SECURITY.md | E1 | high | Loopback/off-host security concerns. |
| UE-MCP commercial license | https://github.com/db-lyon/ue-mcp/blob/main/COMMERCIAL-LICENSE.md | E1 | high | Pricing page not cited; commercial terms need review. |

## Comparison Matrix

| Dimension | Monolith | UE-MCP | `amara_local` Implication |
| --- | --- | --- | --- |
| Shape | UE plugin HTTP/MCP + API browser + namespace dispatch | Node MCP server + UE C++ bridge | Monolith for query/schema; UE-MCP for execution candidate. |
| Tool flood control | 29-ish tools / namespace actions | 21 category tools / `action` parameter | Keep domain adapters, not full tool surface. |
| Count stability | README/API/changelog drift | docs say 21 + 513+ | Version-pin + schema hash. |
| Flow/rollback | batch/call log; no clear YAML rollback engine | YAML flows, hooks, retry, rollback, git snapshot | UE-MCP flow informs governance; `OperationPlan` remains source of truth. |
| Offline query | strong source/project/config/Reflection Intelligence | live/server + some direct FS | Monolith read-only layer is valuable. |
| Niagara | deep search/HLSL/sim-stage/event-handler claims | Niagara category with params/renderers/modules/HLSL | Probe with one draft asset only. |
| Sequencer | level_sequence namespace, inspection/binding inventory | editor sequence actions | UE-MCP maps better to current push-in camera. |
| Security | port 9316 can expose LAN; CORS/auto-update risk | bridge loopback and optional HTTP/SSE auth | firewall/token/disable auto-update gates. |
| License | MIT | BUSL 1.1 + commercial license | UE-MCP not production until license resolved. |
| UE version | UE5.7+ claims | Windows UE 5.4-5.7; Linux 5.6+ | UE5.8 compatibility unproven. |

## Mapping to `BackendAdapter`

| Adapter Concern | Monolith | UE-MCP | Recommendation |
| --- | --- | --- | --- |
| `capabilities()` | `monolith_discover`, `describe_query(action_schema)` | MCP schema + tool reference | Cache schema hash. |
| `query()` | project/source/config/offline RI | project/asset/source/log | Implement read-only adapter first. |
| `execute(operation)` | namespace/action dispatch | category tool + `action` | Translate only allowlisted canonical operations. |
| `flow(plan)` | guide/batch/call log | YAML flow engine | Flow is execution backend, not plan source. |
| `rollback(manifest)` | likely amara-managed inverse | handler rollback/git snapshot | Manifest must hold rollback records. |
| Security preflight | firewall 9316, disable auto-update | loopback, token, license | Adapter init fails to blocker if preflight fails. |

## Stop Conditions

- UE-MCP commercial license unresolved.
- Any backend not proven UE5.8-compatible.
- Monolith/UE-MCP endpoints reachable off-host without mitigation.
- Mutating action lacks schema, write path, dry-run/readback, rollback inverse, or manifest evidence.
- Action count/schema drifts without schema diff tests.
- Backend requires auto-update/remote download/external credentials and cannot be disabled.
- Niagara/Sequencer/Blueprint write relies only on raw Python/escape hatch.

## Opus Review Checklist

- Open every URL and confirm pricing/COMMERCIAL-LICENSE ambiguity is recorded.
- Snapshot runtime schema for Monolith/UE-MCP before any adoption.
- Probe exactly one Niagara draft asset and one draft sequence.
- Blueprint writes require separate ADR; read/compile only for now.
- Network gate: Monolith firewall, UE-MCP loopback/token, no public listen.
