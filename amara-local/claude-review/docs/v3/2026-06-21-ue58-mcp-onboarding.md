# UE5.8 MCP 端到端接入手册 — 2026-06-21

> 目标：让单人 + codex + Claude 协作链 **在不依赖任何社区 backend** 的前提下，从"UE5.8 编辑器一打开 + MCP 插件一启动"走到"`vp simple --asset-mode real --execute` 真把 Dark Knight 落到场景里"。
> 上一阶段文档：`claude-review/docs/v3/2026-06-21-opus-review-T1-completion-gate.md`、`claude-review/docs/v3/2026-06-21-codex-task-T1-completion-gate-and-asset-registry.md`。
> 触发问题：`E:\ueproject5.6\UE5_8_TSET` 是新建的 UE5.8 真实项目，codex 仍无法触发 MCP，本轮**人开 MCP / Claude 写驱动**，并把"判定 UE5.8 MCP 是否真的连上"做成 `vp probe-ue58-mcp` 一条命令。
> 重要事实更新：第二轮真实探针（`E:\ueproject5.6\UE5_8_TSET\UE5_8_TSET.uproject` + `http://127.0.0.1:8000/mcp`）已确认 amara-local 之前 hardcode 的工具集前缀（`toolset_registry.toolsets.core.*` / `ToolsetRegistry.EditorAppToolset`）是**UE 5.8 早期 commit 残留**，你装的 UE5.8 实际暴露的是 `editor_toolset.toolsets.*` / `EditorToolset.EditorAppToolset` 命名空间。`READ_ONLY_INVENTORY_TOOLSETS` 与 `UE58_MCP_ADAPTATION_TOOLSETS` 已同步修正（commit 见下），`canonical_toolset_name` 在 driver 路径上的 alias 兜底一直存在所以行为未变。

---

## 0. TL;DR

```powershell
# 1. UE5.8 编辑器：启插件 + 启 server（人做，5 步）
# 2. 一行验证（任一终端）
amara-local vp probe-ue58-mcp `
  --mcp-url http://127.0.0.1:8000/mcp `
  --uproject E:/ueproject5.6/UE5_8_TSET/UE5_8_TSET.uproject `
  --output outputs/probe/ue58-mcp-inventory.json `
  --probe-output outputs/probe/ue58-mcp-probe.json `
  --summary-output outputs/probe/ue58-mcp-summary.json
# 期望 stdout: {"verdict": "ready", ...}
# 3. 跑真实管线（real 资产模式）
amara-local vp simple --asset-mode real --execute --mcp-url http://127.0.0.1:8000/mcp ...
```

判定字典写入 `outputs/probe/ue58-mcp-summary.json` 和 `inventory.verdict`，可被 `claude-review/docs/v3/` 系列文档直接嵌入。

---

## 1. 编辑器侧 5 步启 MCP（人做）

| # | 操作 | 期望 |
|---|---|---|
| 1 | 启动编辑器（双击 `E:\ueproject5.6\UE5_8_TSET\UE5_8_TSET.uproject`） | 编辑器加载项目 |
| 2 | 菜单 `Edit → Plugins` 搜 `Model Context Protocol`，勾 Enabled，重启编辑器 | 插件已加载 |
| 3 | 打开 `Window → Output Log`（编辑器底栏 Output Log 标签） | 日志面板可见 |
| 4 | 在 Cmd 输入框执行：`ModelContextProtocol.StartServer` 回车 | 日志出现 `MCP server listening on <endpoint>`，记下 endpoint（默认 `http://127.0.0.1:8000/mcp`，UE 配置可改） |
| 5 | 浏览器访问 endpoint | 不应是 connection refused（405/200 都 OK） |

如果第 4 步端口不是 8586，把真实 endpoint 喂给 `--mcp-url`。

---

## 2. `vp probe-ue58-mcp` 命令契约

`amara-local vp probe-ue58-mcp` 是一个 **只读** 命令，调用既有的 `build_official_backend_inventory`（`src/amara_local/backends/official_ue58.py:729`），不做任何 write/工具调用，只做：

1. `MCPClient.initialize()` + `send_initialized()` → 拿 `Mcp-Session-Id`
2. `load_recommended_toolsets(READ_ONLY_INVENTORY_TOOLSETS)`
3. `collect_read_only_inventory(...)` 探 actor/asset 数量
4. `list_toolsets()` / `list_tools()`
5. 把 raw probe JSON 与 inventory JSON 分别落盘，叠加一个 **verdict** block

### 2.1 参数

| 参数 | 必填 | 默认 | 说明 |
|---|---|---|---|
| `--mcp-url` | 否 | `MCP_URL`（`config.py`，现 `http://127.0.0.1:8586/mcp`） | 覆盖默认 endpoint |
| `--uproject` | 否 | 空 | 编辑器打开的 `.uproject` 绝对路径（仅作 evidence 字段） |
| `--ue-version` | 否 | `5.8` | 仅 5.8；其它会被 backend 拒绝 |
| `--project-is-copy` | 否 | false | 新建项目请勾上 |
| `--actor-limit` | 否 | 50 | 探针最多列多少 actor |
| `--asset-limit` | 否 | 50 | 探针最多列多少 asset |
| `--include-editor-image` | 否 | false | 探针再抓一张编辑器截图（编辑器 viewport 可达时才用） |
| `--output` | 否 | `outputs/probe/ue58-mcp-inventory.json` | 完整 inventory（含 verdict block） |
| `--probe-output` | 否 | `outputs/probe/ue58-mcp-probe.json` | 原始 probe JSON |
| `--summary-output` | 否 | 空 | 可选，紧凑 verdict JSON 落盘 |
| `--expected-toolsets` | 可重复 | `READ_ONLY_INVENTORY_TOOLSETS` | 必现工具集；缺一即 blocked |
| `--fail-on-blocked` | 否 | false | blocked 时返回 exit 2（默认 0，便于把 JSON 嵌进 review doc） |

### 2.2 verdict 规则

`status` ∈ {`ready`, `blocked`}。`blocked` 触发条件：

- `probe.status != "read_only_passed"`
- `probe.session_id` 缺失（initialize 失败）
- `expected_toolsets - observed_toolsets` 非空
- `counts.mcp_tools <= 0`（tools/list 返回空）

`ready` 至少满足：initialize ok、session id 有、全部期望 toolsets 都在、tools/list 非空。

### 2.3 stdout JSON 形状

```json
{
  "verdict": "ready",
  "verdict_reasons": ["initialize succeeded, ..."],
  "missing_toolsets": [],
  "observed_toolsets": ["SlateInspectorToolset.SlateInspectorToolset", ...],
  "mcp_tools": 87,
  "actor_count": 12,
  "asset_count": 31,
  "session_id": "...",
  "endpoint": "http://127.0.0.1:8000/mcp",
  "uproject": "E:/ueproject5.6/UE5_8_TSET/UE5_8_TSET.uproject",
  "inventory_path": "outputs/probe/ue58-mcp-inventory.json",
  "probe_path": "outputs/probe/ue58-mcp-probe.json",
  "expected_toolsets": [...],
  "fail_on_blocked": false
}
```

---

## 3. 落地证据

### 3.1 单元测试（已绿）

`src/amara_local/tests/test_cli.py` 追加 4 个 case（`_FakeUE58MCPClient` mock `cli_module.MCPClient`）：

| 测试 | 覆盖路径 |
|---|---|
| `test_vp_probe_ue58_mcp_command_returns_ready_verdict` | happy path：所有 expected toolsets 都在、tools/list 非空 → `verdict=ready`、actor_count/asset_count 透传 |
| `test_vp_probe_ue58_mcp_command_marks_blocked_when_toolsets_missing` | 缺工具集 → `verdict=blocked`，reasons 含 "missing expected toolsets" |
| `test_vp_probe_ue58_mcp_command_fails_on_blocked_when_flag_set` | `--fail-on-blocked` + toolsets 缺失 → `SystemExit(2)` |
| `test_vp_probe_ue58_mcp_command_handles_connection_error` | `initialize()` 抛 `ConnectionError` → inventory 落 `probe.status=blocked`、`probe.error` 含异常 |

全量 `pytest src/amara_local/tests/`：**877 passed**。

### 3.2 真实使用流程（已实测到第一次）

第一轮实测（`E:\ueproject5.6\UE5_8_TSET` + UE 5.8 官方 MCP `http://127.0.0.1:8000/mcp`）：

- MCP 握手成功，`session_id = 5dda662d4c9a3201c7e7daa39236b59e`
- `tools/list` 返回 67 个工具集（中文描述部分是 UE 资源文档化时遗留，不影响调用）
- 真实命中的核心工具集（partial）：
  - `EditorToolset.EditorAppToolset` ← 旧的 `ToolsetRegistry.EditorAppToolset` 已重命名
  - `editor_toolset.toolsets.asset.AssetTools` ← 旧 `toolset_registry.toolsets.core.asset.AssetTools`
  - `editor_toolset.toolsets.scene.SceneTools` ← 旧 `toolset_registry.toolsets.core.scene.SceneTools`
  - `editor_toolset.toolsets.object.ObjectTools` / `editor_toolset.toolsets.actor.ActorTools` / `editor_toolset.toolsets.programmatic.ProgrammaticToolset` / `editor_toolset.toolsets.static_mesh.StaticMeshTools` / `editor_toolset.toolsets.skeletal_mesh.SkeletalMeshTools` 等
  - `NiagaraToolsets.NiagaraToolset_System` / `_Component` / `_Blueprint` / `_Assets` / `_Info` 同名（未变）
  - `animation_toolset.toolsets.sequencer.SequencerTools` / `PCGToolset.PCGToolset` / `SlateInspectorToolset.SlateInspectorToolset` 同名（未变）
  - 新出现的：`GASToolsets.*` 4 个、`DataflowAgent.DataflowAgentToolset`、`AutomationTestToolset.AutomationTestToolset`、`UMGToolSet.UMGToolSet`、`WorldConditionsToolset.WorldConditionTools`、`PluginToolset.PluginToolset` 等
- Main.umap 当前 0 actor / 1 asset（asset 是 Map 自身）
- verdict 第一轮 = blocked（expected toolsets 写的是旧名 → 全部"缺失"），修复后第二轮 probe 期待 verdict=ready

第二轮实测后该流程预期：

1. **人**：编辑器内 5 步启 MCP（如已断线重连）。
2. **Claude（我）**：跑 `vp probe-ue58-mcp`，把 stdout 摘要贴回对话。
3. **判定**：`verdict=ready` 才继续；否则 blocker 报告 + 等人修编辑器。
4. **下一轮**：把 `vp simple --asset-mode real --execute` 跑通，捕获 Dark Knight 落场景的 `editor_toolset.toolsets.scene.SceneTools.add_to_scene_from_asset` 截图作为 T2 完成门证据。

真实证据快照：`outputs/probe/ue58-summary.json` / `outputs/probe/ue58-inv.json` / `outputs/probe/ue58-probe.json`（commit 已固化）。

---

## 4. 已知未做（后续轮次）

- **`vp probe-ue58-mcp` 自身不开编辑器**。若 MCP 没起，返回 `blocked`，但不开 UE——避免在用户没在场时反复拉编辑器。这与 `vp simple --auto-start-ue` 的策略不同；后者只有 `--execute` 才会拉。
- **`expected_toolsets` 的默认集合**是 `READ_ONLY_INVENTORY_TOOLSETS`，仅含 4 个工具集。若 UE5.8 实际暴露了 11 个 `UE58_MCP_ADAPTATION_TOOLSETS`，命令会通过；但若用户想"按引擎文档全验"，请显式 `--expected-toolsets`。
- **write/safety 评估**：本命令 read-only，不触发 driver 的 preflight 拦截；写入路径的合法判定留给后续 `vp simple --execute` 走 driver。

---

## 5. 变更清单（commit 摘要）

- `src/amara_local/cli.py`：新增 `vp probe-ue58-mcp` 子命令、`_vp_probe_ue58_mcp` handler、`_ue58_probe_verdict` 判定函数。
- `src/amara_local/tests/test_cli.py`：新增 4 个 unit test + `_FakeUE58MCPClient`。
- 本文档：`claude-review/docs/v3/2026-06-21-ue58-mcp-onboarding.md`。
- 第二轮：`src/amara_local/mcp_client.py` 中 `READ_ONLY_INVENTORY_TOOLSETS` / `UE58_MCP_ADAPTATION_TOOLSETS` 同步为 UE5.8 当前命名空间（`editor_toolset.toolsets.*` / `EditorToolset.EditorAppToolset`），并修 2 处测试断言。
- 第二轮证据：`outputs/probe/ue58-summary.json` 等（`git add -f`，因 outputs/ 被 .gitignore）。

文件级评审沿用 T1 标准（PASS / MAJOR / MINOR）——本轮无新增 MAJOR。