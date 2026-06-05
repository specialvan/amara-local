# Deep Dive: Early UE Bridges and Context MCP

日期：2026-06-05

证据等级：E1/E2（公开 README + selected raw source). 未安装、未本地 probe。

## Executive Findings

1. `kvick-games/UnrealMCP` and `chongdashu/unreal-mcp` are editor-control bridges, not read-only context layers. They can modify scene/assets/Blueprints.
2. Both are unsuitable for `amara_local` execute backend: WIP/Experimental, no dry-run/manifest/rollback, weak safety boundary, incomplete license signals.
3. `Codeturion/unreal-api-mcp` is a read-only UE API documentation MCP with five tools. It can reduce UE API hallucinations but is not an editor-control backend.
4. `gdep` is a read-only project structure/dependency analysis MCP with 30 tools. It can support C++->Blueprint, GAS, BehaviorTree, StateTree, ABP/Montage, impact/risk review.
5. PRD should explicitly split `control_backend` from `context_mcp`: context MCP can produce evidence and review flags, not executable UE tool calls.
6. License risk matters: `unreal-api-mcp` is PolyForm Noncommercial; gdep has Apache-2.0 repo/NPM but PyPI metadata may differ; kvick/chongdashu license signals are incomplete.

## Evidence Table

| Claim | Source | Level | Confidence | Notes |
| --- | --- | --- | --- | --- |
| kvick is VERY WIP, UE5.5-tested, scene/python/material, Blueprint/Niagara roadmap | https://github.com/kvick-games/UnrealMCP | E1 | high | Research only. |
| kvick Python bridge connects to UE C++ server `localhost:13377` and loads `Commands/` | https://raw.githubusercontent.com/kvick-games/UnrealMCP/master/MCP/unreal_mcp_bridge.py | E2 | high | Architecture evidence. |
| chongdashu is C++ plugin + Python FastMCP, TCP `55557`, UE5.5+ / Python 3.12+ | https://github.com/chongdashu/unreal-mcp | E1 | high | Control backend, experimental. |
| chongdashu Blueprint tool module exists | https://raw.githubusercontent.com/chongdashu/unreal-mcp/main/Python/tools/blueprint_tools.py | E2 | medium | Runtime `tools/list` still required. |
| unreal-api-mcp provides versioned UE API lookup, no UE install needed | https://github.com/Codeturion/unreal-api-mcp | E1 | high | Context layer. |
| unreal-api-mcp DB release supports UE 4.27, 5.0-5.7 | https://github.com/Codeturion/unreal-api-mcp/releases/tag/db-v1 | E1 | high | UE5.8 DB not proven. |
| unreal-api-mcp license is PolyForm Noncommercial | https://github.com/Codeturion/unreal-api-mcp/blob/master/LICENSE | E1 | high | Commercial review required. |
| gdep README advertises 30 MCP tools and UE5 project analysis | https://github.com/pirua-game/ai_game_base_analysis_cli_mcp_tool | E1 | high | Context layer. |
| gdep MCP server source contains 30 `@mcp.tool()` markers | https://raw.githubusercontent.com/pirua-game/ai_game_base_analysis_cli_mcp_tool/main/gdep-cli/gdep_mcp/server.py | E2 | high | Static count evidence. |
| gdep repo license is Apache-2.0 | https://github.com/pirua-game/ai_game_base_analysis_cli_mcp_tool/blob/main/LICENSE | E1 | medium | Metadata mismatch noted by subagent; verify before vendoring. |

## Classification Table

| Project | Classification | Architecture | Recommendation |
| --- | --- | --- | --- |
| `kvick-games/UnrealMCP` | Research only; reject execute | UE C++ plugin + Python FastMCP bridge + TCP/JSON `13377` | Historical bridge pattern; do not import. |
| `chongdashu/unreal-mcp` | Research only; reject execute | UE C++ plugin + Python FastMCP server + TCP `55557` | Historical bridge pattern; no V1 execute. |
| `Codeturion/unreal-api-mcp` | Context layer | Python stdio MCP + versioned SQLite API DB | API verifier if license permits. |
| `gdep` | Context layer | CLI + MCP server + project scan/wiki/cache | Project intelligence if confidence tiers preserved. |

## Fit-Gap and Adoption

- Keep execute path unchanged: `ShotSpec -> solver -> canonical OperationPlan -> official_ue58_mcp -> manifest/report/blocker/rollback`.
- Add `ContextEvidence`: `source`, `query`, `result_summary`, `version`, `confidence`, `retrieved_at`, `allowed_use`.
- `unreal-api-mcp` may influence UE API signatures, include paths, deprecation warnings, and manual review flags.
- `gdep` may influence project structure understanding, impact analysis, GAS/BT/ST/ABP review flags, and test scope.
- Context MCP output may influence `review_flags`, `asset_candidates`, `technique_refs`, and operation preconditions; it must not emit backend calls.
- kvick/chongdashu should be cited as failure-mode references for raw Python/TCP bridge risk.

## Opus Review Checklist

- PRD separates `control_backend` from `context_mcp`.
- `OperationPlan` remains the only executable source of truth.
- No kvick/chongdashu raw Python/TCP/Blueprint graph tool enters execute.
- UE API claims require `unreal-api-mcp` evidence or manual-review flag.
- GAS/BT/ST/ABP/Blueprint mapping claims require gdep evidence with confidence noted.
- Context MCP failures degrade to blocker/review flag, not silent fallback.
- License review blocks Codeturion commercial use and resolves gdep license metadata mismatch.
