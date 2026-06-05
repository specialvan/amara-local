# amara_local 契合度与缺口

日期：2026-06-05

## 1. 当前 amara_local 的真实状态

`amara-local/src/amara_local/` 已经不是空壳，当前已有：

- `config.py`：本地 MCP URL、写范围、保护资产等配置。
- `safety.py`：`/Game/AI_Drafts/` 与 protected assets 边界。
- `manifest.py`：run manifest 结构。
- `mcp_client.py`：UE5.8 MCP initialize、initialized、tool call、load toolset、SSE-by-id 解析。
- `driver.py`：plan -> dry-run/execute -> manifest/report/blocker。
- `orchestrate/planner.py`：ShotSpec -> OperationPlan。
- `templates/ink_impact.py`：Niagara seed operation list。

缺口不在“没有代码”，而在 **backend 假设过窄**：

- `RECOMMENDED_TOOLSETS` 写死为官方 UE5.8 ToolsetRegistry toolset。
- operation 的 `tool` 字段直接使用官方 tool name。
- 缺少 backend capability discovery。
- 缺少“社区后端只读盘点/安全审计/工具数 inventory”证据。
- 缺少将 VibeUE skill、Monolith namespace action、UE-MCP flow、StraySpark scope gate 统一映射到本项目语义的层。

## 2. 适配原则

不要把每个社区 MCP 都塞进 `driver.py`。正确边界是：

```text
ShotSpec
  -> local solver
  -> canonical OperationPlan
  -> BackendAdapter.compile(plan)
  -> backend-specific tool/action calls
  -> manifest/report/blocker
```

`OperationPlan` 仍是唯一事实源。不同 backend 只负责把同一个 operation 转成可执行调用。

## 3. 推荐 backend 抽象

```python
class UEBackend:
    backend_id: str

    def initialize(self) -> BackendSession: ...
    def inventory(self) -> BackendInventory: ...
    def classify_tool(self, tool_or_action: str) -> ToolSafetyClass: ...
    def compile_operation(self, operation: dict) -> BackendCall: ...
    def call(self, call: BackendCall) -> dict: ...
```

建议 safety class：

- `read_only`：资产/actor/level/日志/schema/topology 查询。
- `scene_write`：只改 transient scene 或 `/Game/AI_Drafts/` actor。
- `asset_write`：创建/保存/move/copy/delete asset。
- `destructive`：删除、覆盖、source-control checkout、project settings、build/package。
- `escape_hatch`：`execute_python_code`、raw console、raw C++/filesystem。

`amara_local` 默认只允许：

- dry-run：所有 class 可进入 report，但 destructive/escape_hatch 标红。
- execute：只允许 `read_only`、受控 `scene_write`、受控 `asset_write`。
- `escape_hatch` 永远需要单独审批，不进入自动 execute。

## 4. 方案评分

| 方案 | 契合度 | 可以直接借鉴 | 主要风险 | 推荐动作 |
| --- | --- | --- | --- | --- |
| UE5.8 official MCP | 高 | 已有 client/toolset/Sequencer/Niagara/Slate | tool 名长、数量多、schema 易错、官方实验状态 | 继续默认后端，补 inventory |
| VibeUE | 高 | service layer、skills、log/read/deep research、asset facade | API key/云校验；raw Python 权限大 | 装到副本工程做 read-only spike |
| Monolith | 高 | namespace dispatch、discover/guide、offline query、Niagara HLSL | 网络监听风险；UE5.8 未确认 | 做离线 query + read-only editor spike |
| StraySpark | 中高 | scope gates、presets、dry-run、transactions、source-control aware | 商业/locked docs；无法仅凭公开页验证 API | 获取 license 或试用后专门 spike |
| UE-MCP | 中 | flow engine、rollback/hooks、自动部署 | BUSL/commercial license；UE5.8 未确认 | 只做 PoC/非商业评估，先不纳入主线 |
| chongdashu | 低中 | C++ plugin + Python FastMCP 结构 | 实验，功能较早期 | 参考，不接入 |
| kvick-games | 低 | 早期 TCP/Python bridge | WIP，Niagara/Blueprint 还在 roadmap | 参考，不接入 |
| unreal-api-mcp | 高（上下文层） | UE API 签名/include/deprecation | 非编辑器控制；非商业 license | 作为 agent side MCP 候选 |
| gdep | 高（项目结构层） | impact/risk/C++->BP/GAS/BT/ST/ABP | 对二进制资产分析有置信等级，不应盲信 | 作为 read-only project intelligence |

## 5. 最可能契合 amara 的插件潜在方案

### 方案 A：Official UE5.8 MCP + VibeUE-style skills

保留当前官方 MCP 执行面；新增 `skills/` 或 `templates/` 目录，把“墨迹攻击”“推镜”“飞溅”“角色入场”等做成可检索、可懒加载的技法包。执行仍走 `OperationPlan`。

优点：最小破坏；继续复用已有安全边界。
缺点：需要自己写服务层，不能直接吃 VibeUE 的 1049 methods。

### 方案 B：Official UE5.8 MCP + Monolith/UE-MCP namespace adapter

新增 `BackendAdapter`，支持把 canonical operation 编译到 official tool 或 Monolith/UE-MCP action。优先只映射 5 个 operation：

- `find_assets`
- `capture_editor_image`
- `create_niagara_system`
- `set_niagara_params`
- `create_or_update_sequence`

优点：能真正比较后端质量。
缺点：需要安装副本插件并做安全审计。

### 方案 C：StraySpark as production safety reference

不急着接入 StraySpark API，先把它公开的安全概念转成本项目验收项：

- tool preset / capability preset。
- Read/Scene/Destructive gates。
- dry-run preview。
- structured errors + did-you-mean。
- source-control status。
- multi-call transaction。

优点：不依赖 license 也能改进治理。
缺点：真实 API/实现仍需 license 后验证。

## 6. PRD 应改的句子

原口径：

> C6 MCP 客户端封装（handshake / load_toolset / SSE-by-id / 只读盘点 / 写工具调用）

建议替换为：

> C6 UE 控制后端：默认使用 UE5.8 official MCP；所有社区 MCP 通过 backend inventory + safety classification + canonical OperationPlan adapter 接入。任何后端必须证明读写分类、dry-run、manifest、rollback、截图证据与 `/Game/AI_Drafts/` 断言通过，才可进入 execute 路径。
