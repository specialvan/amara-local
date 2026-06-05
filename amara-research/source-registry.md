# Source Registry

日期：2026-06-05

## 外部来源

| 来源 | URL | 本轮使用方式 | 关键事实 |
| --- | --- | --- | --- |
| VibeUE README | https://github.com/kevinpbuckley/VibeUE | GitHub raw + API | UE5.7+；10 MCP tools；31 services / 1049 methods；34 skills；MIT；需要 VibeUE API key |
| VibeUE tools page | https://www.vibeue.com/tools | web | Python-first architecture；10 tools / 30 services / 1030 methods claim；direct `unreal.*` access claim |
| VibeUE installation | https://www.vibeue.com/docs/installation | web | UE5.7+；native server/no external Python；bearer/auth notes |
| VibeUE docs | https://www.vibeue.com/docs/ai-clients | web | MCP client/proxy 配置参考 |
| VibeUE MCP proxy | https://www.vibeue.com/docs/mcp-proxy | web | Proxy port 8089；tools-manifest behavior |
| StraySpark Unreal MCP Getting Started | https://www.strayspark.studio/docs/unreal-mcp-server/getting-started | web | UE5.7；359 tools；port 13579；precompiled plugin；localhost CORS allow-list；optional auth |
| StraySpark docs overview | https://www.strayspark.studio/docs | web | v3.0 public feature claims：PIE、source-control、runtime debug、scope gates、dry-run previews |
| StraySpark tool categories | https://www.strayspark.studio/docs/unreal-mcp-server/tool-categories | web | 详细 Tool Categories/API 文档 license-locked |
| StraySpark product | https://www.strayspark.studio/products/unreal-mcp-server | web | Pricing/source/license/product claims；fal.ai path noted |
| StraySpark changelog | https://www.strayspark.studio/changelog | web | v3 alpha categories；UE5.7-only；CORS/auth changes |
| StraySpark v3 blog | https://www.strayspark.studio/blog/unreal-mcp-server-v3-359-tools-closed-loop-ai-agent | web | Scope gates；dry-run；source-control wrapper；schema-only/deferred alpha caveats |
| StraySpark terms | https://www.strayspark.studio/terms | web | License restrictions；AI provider responsibility |
| StraySpark privacy | https://www.strayspark.studio/privacy | web | No-telemetry/local traffic claims and AI-provider boundary |
| UE-MCP README | https://github.com/db-lyon/ue-mcp | GitHub raw + API | 21 category tools / 513+ actions；Node MCP + C++ bridge；BUSL-1.1/commercial license |
| UE-MCP website | https://ue-mcp.com/ | web | public product/docs entry |
| UE-MCP architecture | https://db-lyon.github.io/ue-mcp/architecture/ | web | stdio MCP -> WebSocket JSON-RPC -> C++ bridge -> UE API |
| UE-MCP tool reference | https://db-lyon.github.io/ue-mcp/tool-reference/ | web | 21 category tools + 513+ actions |
| UE-MCP flows | https://db-lyon.github.io/ue-mcp/flows/ | web | YAML flows；hooks；retry；rollback_on_failure；git snapshot |
| UE-MCP handler conventions | https://db-lyon.github.io/ue-mcp/handler-conventions/ | web | Handler rollback/idempotency review input |
| UE-MCP security | https://github.com/db-lyon/ue-mcp/blob/main/SECURITY.md | GitHub | Loopback/remote/path/write security notes |
| UE-MCP commercial license | https://github.com/db-lyon/ue-mcp/blob/main/COMMERCIAL-LICENSE.md | GitHub | Commercial/internal pipeline license requirement |
| Monolith README | https://github.com/tumourlove/monolith | GitHub raw + API | 29 MCP tools / README body says 1389 actions / 25 namespaces；GitHub About/title currently says 1,387 actions；MIT；UE5.7+；native C++ |
| Monolith API reference | https://github.com/tumourlove/monolith/blob/master/Docs/API_REFERENCE.md | GitHub | Namespace/action schema；discover/guide；offline fallback |
| Monolith tool reference wiki | https://github.com/tumourlove/monolith/wiki/Tool-Reference | GitHub wiki | Tool/action reference entry |
| Monolith security | https://github.com/tumourlove/monolith/blob/master/SECURITY.md | GitHub | Port 9316；LAN exposure；CORS/auto-update risk |
| Monolith changelog | https://github.com/tumourlove/monolith/blob/master/CHANGELOG.md | GitHub | Action count drift and Niagara changes |
| Monolith core spec | https://github.com/tumourlove/monolith/blob/master/Docs/SPEC_CORE.md | GitHub | Namespace dispatch；annotations；call log；source query cursor |
| Monolith license | https://github.com/tumourlove/monolith/blob/master/LICENSE | GitHub | MIT license |
| kvick-games UnrealMCP README | https://github.com/kvick-games/UnrealMCP | GitHub raw + API | UE5.5；WIP；TCP server；scene/python/material；Niagara/Blueprint/asset roadmap |
| kvick-games UnrealMCP bridge source | https://raw.githubusercontent.com/kvick-games/UnrealMCP/master/MCP/unreal_mcp_bridge.py | GitHub raw | Python bridge to localhost:13377 and dynamic command loading |
| chongdashu unreal-mcp README | https://github.com/chongdashu/unreal-mcp | GitHub raw + API | UE5.5+；experimental；C++ plugin + Python FastMCP |
| chongdashu blueprint tools source | https://raw.githubusercontent.com/chongdashu/unreal-mcp/main/Python/tools/blueprint_tools.py | GitHub raw | Blueprint tool module static evidence |
| Codeturion unreal-api-mcp README | https://github.com/Codeturion/unreal-api-mcp | GitHub raw + API | UE API lookup MCP；versioned SQLite DB；5 tools；PolyForm Noncommercial |
| Codeturion db-v1 release | https://github.com/Codeturion/unreal-api-mcp/releases/tag/db-v1 | GitHub release | Supported UE API DB versions |
| Codeturion license | https://github.com/Codeturion/unreal-api-mcp/blob/master/LICENSE | GitHub | PolyForm Noncommercial |
| gdep README | https://github.com/pirua-game/ai_game_base_analysis_cli_mcp_tool | GitHub raw；GitHub API returned 403 in this environment | 30 MCP tools；UE5/Unity/Axmol codebase analysis；project context / impact / GAS / Blueprint mapping |
| gdep MCP server source | https://raw.githubusercontent.com/pirua-game/ai_game_base_analysis_cli_mcp_tool/main/gdep-cli/gdep_mcp/server.py | GitHub raw | 30 `@mcp.tool()` marker static evidence |
| gdep license | https://github.com/pirua-game/ai_game_base_analysis_cli_mcp_tool/blob/main/LICENSE | GitHub | Apache-2.0；metadata mismatch requires review |

## GitHub API snapshot

抓取时间：2026-06-05

| Repo | Stars | Forks | Open issues | Last push | License | Notes |
| --- | ---: | ---: | ---: | --- | --- | --- |
| `chongdashu/unreal-mcp` | 1942 | 318 | 35 | 2025-04-22 | not declared by API | Popular early repo; experimental |
| `kvick-games/UnrealMCP` | 583 | 79 | 14 | 2025-06-22 | not declared by API | WIP, early bridge |
| `kevinpbuckley/VibeUE` | 221 | 58 | 21 | 2026-05-29 | MIT | Active; productized services/skills |
| `tumourlove/monolith` | 147 | 38 | 3 | 2026-06-02 | MIT | Active; namespace-dispatch design |
| `db-lyon/ue-mcp` | 124 | 28 | 21 | 2026-06-03 | NOASSERTION/API, README says BUSL-1.1 | Active; broad action surface |
| `Codeturion/unreal-api-mcp` | 81 | 13 | 1 | 2026-06-01 | NOASSERTION/API, README says PolyForm Noncommercial | API docs MCP |
| `pirua-game/ai_game_base_analysis_cli_mcp_tool` | n/a | n/a | n/a | n/a | n/a | GitHub API returned 403 in this environment; README raw was accessible and used only for capability claims |

## 本地来源

| 本地文件 | 用途 |
| --- | --- |
| `amara-research/docs/ue5-ai-mcp/source-deep-dive.md` | UE5.8 official MCP / ToolsetRegistry 本地源码映射 |
| `amara-research/docs/ue5-ai-mcp/toolset-field-guide.md` | 本地推荐 toolset 和影视相关工具分类 |
| `amara-research/docs/ue5-ai-mcp/mcp-operations.md` | 本地 handshake、SSE-by-id、启动命令、安全边界 |
| `amara-local/docs/opus-research/v1/PRD-v1.md` | 当前 V1 PRD 基线 |
| `amara-local/src/amara_local/mcp_client.py` | 当前 official UE5.8 MCP client 实现 |
| `amara-local/src/amara_local/driver.py` | 当前 dry-run/execute/manifest/blocker 执行面 |
| `amara-local/src/amara_local/orchestrate/planner.py` | 当前 ShotSpec -> OperationPlan 映射 |
| `amara-local/src/amara_local/templates/ink_impact.py` | 当前 Niagara seed operation |

## 调研边界

- 本轮没有安装 VibeUE、Monolith、UE-MCP 或 StraySpark 到本机 UE 副本工程。
- StraySpark 详细 API 文档 license-locked，本轮只使用公开 Getting Started / overview 信息。
- `305 tools` 没找到可复验公开来源；本包改用“每 backend 实测 inventory”作为后续标准。
- Monolith 的公开 GitHub 页面内存在 action count 文案差异（README body 1389；About/title 1,387）；后续以 `backend_inventory.json` 实测结果为准。
- GitHub stars/forks/issues 会变化，以上只代表 2026-06-05 抓取快照。
