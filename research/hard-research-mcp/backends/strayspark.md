# Backend Deep Dive: StraySpark Unreal MCP Server

日期：2026-06-05

证据等级：E1（公开页面 claim）。详细 API 文档 license-locked；未安装、未本地 probe。

## Executive Findings

1. Current public line claims `v3.0.0-alpha.12`, UE `5.7 only`, `359` tools, `50+` categories, `15` resources, `11` prompts.
2. Public overview/product/changelog establish a safety vocabulary: bearer auth, CORS allow-list, Read/Scene/Destructive scope gates, dry-run, transactions, working set, structured errors.
3. Detailed docs are mostly license-locked: Tool Categories, Presets, Resources, Prompts, PIE, Source Control, Security, API Reference.
4. Current docs say default port `13579`; a newer official blog says `30801`; older tutorial mentions `3000`, `305/304/207` counts. Do not hardcode old values.
5. v3 alpha is not uniformly complete: public blog says Modeling tool bodies, MetaSound graph mutators, parts of Chaos, `metahuman_import`, WebSocket/progress streaming are schema-only or deferred.
6. License is commercial/proprietary with claimed full C++ source; Personal/Professional tiers use a `$100k` revenue/funding threshold and restrict redistribution/key sharing/competitor use.
7. For `amara_local`, StraySpark is currently a safety/governance reference, not an executable backend fact.

## Evidence Table

| Claim | Source | Level | Confidence | Limitation |
| --- | --- | --- | --- | --- |
| UE5.7, 359 tools, 15 resources, 11 prompts, default port 13579, scopes/dry-run/transactions/presets | https://www.strayspark.studio/docs/unreal-mcp-server | E1 | high | Vendor overview only. |
| Install copies `UnrealMCPServer/` into `Plugins/`, endpoint `http://localhost:13579/mcp`, optional bearer token | https://www.strayspark.studio/docs/unreal-mcp-server/getting-started | E1 | high | Detailed install page locked. |
| Product page lists pricing, lifetime license, full C++ source, fal.ai AI 3D generation claim | https://www.strayspark.studio/products/unreal-mcp-server | E1 | high | Prices/time-sensitive; fal.ai path needs data review. |
| Changelog names PIE/source-control/test/debug/MetaSound/Modeling/Material Layers/Chaos/MetaHuman tools and UE5.7-only | https://www.strayspark.studio/changelog | E1 | high | Shows declared surface, not runtime success. |
| v3 blog describes `bRequireAuthToken`, origin allow-list, scopes, `bAllowDestructiveScope=False`, dry-run via cancelled transaction | https://www.strayspark.studio/blog/unreal-mcp-server-v3-359-tools-closed-loop-ai-agent | E1 | medium-high | Blog, not API reference. |
| v3 blog lists schema-only/deferred alpha areas | https://www.strayspark.studio/blog/unreal-mcp-server-v3-359-tools-closed-loop-ai-agent | E1 | high | Negative evidence against treating all tools as implemented. |
| FAQ lists preset counts Full 359 / Scene 150 / Gameplay 186 / Minimal 29 / Custom | https://www.strayspark.studio/faq | E1 | high | Still vendor FAQ. |
| Terms and privacy discuss license restrictions, AI-provider responsibility, local traffic/no telemetry claims | https://www.strayspark.studio/terms, https://www.strayspark.studio/privacy | E1 | high | Does not eliminate AI-provider/fal.ai data risk. |
| Tool categories / security / source control / API reference are license-locked | https://www.strayspark.studio/docs/unreal-mcp-server/tool-categories | E1 | high | Exact schemas unknown. |

## Public Claims vs Locked Unknowns

| Area | Publicly Visible | Unknown Until License/Probe |
| --- | --- | --- |
| Tool count | 359 / 50+ categories public claim | Actual `tools/list` per preset/build. |
| Categories | Actor, Blueprint, Sequencer, Niagara, MetaSound, Modeling, Chaos, PIE, Source Control, etc. | Full schemas, arg validation, per-tool scope. |
| Auth/CORS | Optional bearer, localhost CORS allow-list | Bind address, token storage, CLI behavior. |
| Scope gates | Read / Scene / Destructive | Exact tool classification and override behavior. |
| Dry-run | `arguments.dry_run` on opt-in tools | Which tools support it; whether packages stay clean. |
| Transactions | begin/commit/rollback public claim | Edge cases around assets, levels, modal dialogs. |
| Source control | Provider-agnostic tools public claim | Real P4/Git LFS/Plastic behavior. |
| MetaSound/Modeling/Chaos | Marketed | Several alpha areas schema-only/deferred. |

## Fit-Gap for `amara_local`

| Fit | Absorb | Guardrail |
| --- | --- | --- |
| Governance model | Map Read/Scene/Destructive into safety catalog | Destructive disabled by default. |
| Dry-run | Require dry-run before live apply | Prove no dirty package residue. |
| Transactions | Wrap multi-step edits | Verify rollback across assets/Sequencer/Niagara. |
| Source control | Use status/checkout/diff/revert gates | No submit automation in first spike. |
| PIE loop | Future closed-loop validation | UE5.7 sandbox only until stable. |
| Presets | Lower blast radius | Generate live allowlist; do not trust preset counts. |
| Privacy | No telemetry claim | Disable fal.ai/AI generation unless approved. |

## Procurement and Spike Checklist

- Confirm target is UE 5.7 or isolate UE 5.7 sandbox.
- Buy correct tier; verify commercial use, seats, source modification, CI, internal use.
- Record artifact version/hash/package contents and unlocked docs.
- Run throwaway project; record `tools/list`, resources, prompts, annotations, scopes, dry-run flags, preset counts.
- Verify actual port/bind address/auth/CORS; resolve `13579` vs `30801` vs old docs.
- Test Read/Scene/Destructive denial.
- Test dry-run/transaction rollback with git/perforce diff proving no residue.
- Disable AI image/AI 3D/fal.ai paths unless data handling is approved.

## Opus Review Checklist

- Locked docs and alpha/deferred areas are excluded from DoD.
- PRD does not hardcode ports/counts from conflicting docs.
- Scope gates map to project governance with destructive disabled.
- Outbound data paths to AI providers/fal.ai are blocked or approved.
- Evidence stored as URLs plus local spike logs, not marketing facts.
