# 采用路线图

日期：2026-06-05

## Phase R0：补证据，不动生产线

目标：把“工具数/能力/安全边界”从口头判断变成可复验 inventory。

交付：

- `backend_inventory.schema.json`
- `outputs/mcp-backends/<backend_id>/inventory.json`
- `outputs/mcp-backends/<backend_id>/read_only_probe.json`
- `outputs/mcp-backends/<backend_id>/risk_notes.md`

每个 backend 至少记录：

- endpoint / transport / port。
- UE version。
- tool count / action count。
- categories / namespaces。
- read/write/destructive/escape-hatch 分类。
- auth/CORS/network binding。
- 是否支持 screenshot/logs/source-control/PIE/dry-run/rollback。
- 是否能将结果落进本项目 manifest。

首批 backend：

1. `official_ue58_mcp`：当前默认，端口 8586。
2. `vibeue`：只读工具 + manage_asset/search + read_logs + screenshot。
3. `monolith`：discover/guide + project/engine query + read-only level/asset probe。
4. `strayspark`：如果没有 license，只记录 public docs；有 license 后跑只读 probe。
5. `ue_mcp`：在非商业 PoC 下跑 install/init/read-only probe。

## Phase R1：最小多后端 adapter

目标：不改 `ShotSpec`，只让同一个 operation 能编译到不同 backend。

新增概念：

```text
amara-local/src/amara_local/backends/
  __init__.py
  types.py
  official_ue58.py
  probe.py
```

先不要一次接入所有社区后端。先把现有 `MCPClient` 包进 `official_ue58.py`，让项目内部接口从“直接 call MCP tool”变成“call backend adapter”。

最小可测 operation：

- `ensure_folder`
- `capture_editor_screenshot`
- `inspect_niagara_system_schema`
- `create_niagara_system`
- `set_ink_impact_params`

验收：

- 原有 tests 全绿。
- official backend 的 dry-run/execute 行为不回退。
- inventory 能写入 manifest。

## Phase R2：社区后端 spike

目标：用副本工程实测，不把未验证工具推进主线。

### VibeUE spike

只测：

- `manage_asset(action="search")`
- `read_logs(action="errors")`
- screenshot/viewport。
- Niagara service 只读 discovery。

不测：

- raw `execute_python_code` 自动写入。
- project settings。
- destructive asset operations。

通过标准：

- 能在 `outputs/mcp-backends/vibeue/` 写完整 inventory。
- 能把至少一个读操作映射回 `amara_local` 的 manifest evidence。
- API key /联网校验行为记录清楚。

### Monolith spike

只测：

- `monolith_discover()`
- `monolith_guide()`
- project asset/source/read-only query。
- Niagara discovery。

额外安全检查：

- 端口 9316 是否监听非 loopback。
- 是否可通过防火墙或配置收紧。

通过标准：

- namespace action list 可被压缩成 capability map。
- 能证明“29 MCP tools + 约 1.4k actions”的分发模式是否比官方长 tool name 更好用，并用实测 inventory 解决 README body 与 GitHub About/title 的 action count 差异。

### StraySpark spike

前提：拿到 license 或 trial。

只测：

- preset 切换。
- scope gate 行为。
- dry-run preview。
- structured error / did-you-mean。
- source-control status。

通过标准：

- 能证明 Read/Scene/Destructive gate 可替代或增强本项目 safety。
- 能说明是否值得采购/长期依赖。

### UE-MCP spike

只测非商业 PoC：

- `npx ue-mcp init` 自动部署是否破坏当前工程。
- read-only level/asset/log。
- YAML flow dry-run/rollback 是否能套进 `OperationPlan`。

通过标准：

- license 风险写明。
- 只在副本工程试，不接商业主线。

## Phase R3：PRD 修订

只有当 R0/R1/R2 有证据后，才改 PRD DoD。

建议新增闸门：

- G9 Backend Inventory：每个启用 backend 有 inventory、safety classification 和 read-only probe。
- G10 Backend Parity：同一个 `ShotSpec` 至少可通过 official backend dry-run；社区 backend 只在显式开关下可用。
- G11 Escape Hatch Control：raw Python / console / destructive action 永不自动 execute。

## Stop Conditions

任一条件触发即停止接入社区后端：

- 插件要求联网授权但无法说明发送内容。
- 无法限制写路径到 `/Game/AI_Drafts/`。
- 无法区分 read/write/destructive。
- 不能输出可落 manifest 的结构化结果。
- 安装会修改真实项目而不是副本工程。
- license 不允许当前商业/生产用途。
