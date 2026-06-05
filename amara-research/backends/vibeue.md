# Backend Deep Dive: VibeUE

日期：2026-06-05

证据等级：E1（公开 docs/README claim）。未安装、未本地 probe。

## Executive Findings

1. VibeUE is a UE5.7+ plugin with in-editor chat and HTTP MCP server. Public docs describe a Python-first runtime, while install docs say the native C++ MCP server needs no external Python.
2. Public counts drift: tools/docs say `10 MCP tools / 30 services / 1030 methods`; GitHub README says `31 services / 1049 methods`, and another README section says `30 services / 1020 methods`. Counts must be live-inventoried.
3. Architecture split is strong: thin MCP tools for discovery/execution/workflows, real UE capability in `unreal.<ServiceName>.<method>()`, and skills as lazy-loaded guidance rather than execution.
4. Public sources support Blueprint, Asset, Logs, Screenshot, Viewport, Niagara systems/emitters, and Niagara scratch-pad graph authoring. No dedicated high-level `SequencerService` was found.
5. Auth docs conflict. README says API key is required and validated at startup; setup docs say bearer auth can be omitted if no key is set. Treat key-required as the safe assumption until proven otherwise.
6. `execute_python_code` is a raw `unreal.*` escape hatch. It must not become an `OperationPlan` execute primitive.
7. `amara_local` should borrow discover-first, skill packs, safe asset workflow, log reading, screenshot, and Niagara scratch-pad patterns; it should reject project/global settings mutation and destructive asset ops outside controlled draft rollback.

## Evidence Table

| Claim | Source | Level | Confidence | Notes |
| --- | --- | --- | --- | --- |
| VibeUE advertises Python-first architecture | https://www.vibeue.com/tools | E1 | high | Public tools page. |
| Official tools page says `10 MCP tools`, `30 services`, `1030 methods` | https://www.vibeue.com/tools | E1 | high | Count drift warning. |
| GitHub README says `31 specialized services`, `1049 methods`, `34 lazy-loaded skill packs` | https://github.com/kevinpbuckley/VibeUE | E1 | medium | README count conflicts with tools page. |
| Install baseline is UE 5.7+ and no external Python required | https://www.vibeue.com/docs/installation | E1 | high | Native server install docs. |
| Default MCP endpoint is `http://127.0.0.1:8088/mcp`; proxy is `8089` | https://www.vibeue.com/docs/ai-clients, https://www.vibeue.com/docs/mcp-proxy | E1 | high | Runtime/proxy split. |
| README lists MCP tools including `execute_python_code`, `manage_skills`, `manage_asset`, `read_logs` | https://github.com/kevinpbuckley/VibeUE | E1 | high | Tool surface. |
| Direct access to `unreal.*` exists | https://www.vibeue.com/tools | E1 | high | Escape hatch. |
| Blueprint and Niagara services exist; Niagara scratch-pad is advertised | https://github.com/kevinpbuckley/VibeUE | E1 | high | Strong fit for FX research. |
| MIT license and active commits | https://github.com/kevinpbuckley/VibeUE/blob/master/LICENSE, https://github.com/kevinpbuckley/VibeUE/commits/master/ | E1 | high | License lower risk; auth still needs review. |

## Capability Map to `OperationPlan`

| VibeUE Capability | `amara_local` Mapping | Recommendation |
| --- | --- | --- |
| `manage_skills` | Technique/template guidance before plan compilation | Adopt pattern for manga FX skill packs. |
| `discover_python_class` | Schema-before-call invariant | Adopt as backend probe rule. |
| `manage_asset search/open/save/move` | `read_refs`, draft writes, rollback assets | Allow search/open and draft-scoped save only. |
| `read_logs` | Post-execute diagnostics/blocker report | Add as read-only evidence operation. |
| Screenshot service | Existing screenshot evidence | Extend to viewport/per-asset capture if probe passes. |
| Niagara services | `ink_impact` template operations | High-value read-only and draft-scoped spike. |
| Niagara scratch pad | Future custom module authoring | Candidate only after E3/E4 spike. |
| Blueprint services | Future draft Blueprint helpers | Exclude from V1 execute unless draft-scoped and schema-validated. |
| Sequencer | Indirect only | Keep current official UE5.8 Sequencer tools. |
| `execute_python_code` | Raw escape hatch | Read-only probe only; never normal execute. |
| Project/Engine settings | Global mutation | Exclude from execute. |

## Risks and Mitigations

| Risk | Mitigation |
| --- | --- |
| Count drift | Live spike records tools, skills, service methods, manifest timestamp. |
| UE5.7 vs UE5.8 | Disposable project only; plugin load/build failures become blockers. |
| Raw Python | Ban write APIs; require explicit human approval for any escape hatch. |
| Asset mutation | `/Game/AI_Drafts/`, denylist, dry-run, manifest, rollback. |
| Proxy staleness | Prefer direct `8088`; if proxy `8089`, verify manifest timestamp. |
| Auth ambiguity | Treat API key required; never log key. |
| Sequencer overclaim | Mark VibeUE Sequencer as gap until explicit service/probe evidence. |

## Spike Plan

Read-only only:

1. Launch disposable UE project with VibeUE.
2. Connect to `http://127.0.0.1:8088/mcp`; compare proxy `8089`.
3. Record `tools/list`, VibeUE version, proxy manifest timestamp.
4. Load only `vibeue`, `asset-management`, `niagara-systems`, `niagara-emitters`, `screenshots`.
5. Discover `NiagaraService`, `NiagaraEmitterService`, `NiagaraScratchPadService`, `ScreenshotService`, `AssetDiscoveryService`, `BlueprintService`, `ViewportService`.
6. Run `read_logs list/tail/errors`.
7. Run `manage_asset search` under `/Game` and `/Game/AI_Drafts/`.
8. Optional raw Python only: `import unreal; print(unreal.SystemLibrary.get_engine_version())`.

Forbidden: raw Python writes, asset delete/move/duplicate/import/save_all, ProjectSettings/EngineSettings mutation, Niagara/Blueprint writes outside `/Game/AI_Drafts/`.

## Opus Review Checklist

- Count drift is preserved and not normalized away.
- Sequencer is marked as indirect/gap.
- `execute_python_code` is excluded from normal execute.
- Asset mutations are draft-scoped only.
- Auth/API-key handling avoids logging secrets.
