# amara_local V1 · 六路并行 /goal 指令

> 复制以下全文给 Codex。**开 6 个子 agent 并行执行**，每 agent 独立完成自己的 Task 后 commit，互不等待。

---

## 全局硬约束（每个 agent 必须遵守）

1. **禁止碰 `amara-study/` 目录**。只动 `amara-local/src/amara_local/`。
2. **TDD**：先写测试(RED)→实现(GREEN)→重构。每 agent 收工时自己模块的测试全绿且该模块覆盖率 ≥80%。
3. **治理红线**：写路径 `/Game/AI_Drafts/`、默认 dry-run、保护清单 `["MetaHumanSample_Sequence"]`、本地优先。
4. **Commit 格式**：`feat(amara-local): <中文描述>`。
5. **反黑箱**：遇到无法继续的阻塞→写 `amara-local/src/amara_local/outputs/blockers/<agent>.md` 说明原因并停，不伪造通过。

## 共享接口契约（每个 agent 读这一段，保证拼回来不打架）

以下常量/签名是六方的**共同约定**，各 agent 按此实现自己模块，不需 import 别人：

```python
# config.py 导出（Agent A 实现，其他 agent 直接用这些值写自己的代码和测试）
WRITE_SCOPE = "/Game/AI_Drafts/"
ACTOR_PREFIX = "AI_Draft_"
PROTECTED_ASSETS = ["/Game/Sequencer/MetaHumanSample_Sequence"]
DRY_RUN_DEFAULT = True
EMBEDDING_PROVIDER = "local"
MCP_URL = "http://127.0.0.1:8586/mcp"

# safety.py 导出（Agent A 实现）
def assert_write_scope(path: str) -> None: ...
def assert_not_protected(path: str) -> None: ...
def validate_plan(plan: dict) -> None: ...

# manifest.py 导出（Agent B 实现）
@dataclass(frozen=True)
class RunManifest:
    trace_id: str
    mode: str           # "dry_run" | "execute"
    shot_id: str
    plan_path: str
    tool_calls: list
    writes: list        # [{"path": str, "asserted_scope": bool}]
    screenshots: list[str]
    rollback: dict
    blockers: list[str]
    human_review: list[str]
    def to_json(self, path) -> None: ...
    @staticmethod
    def from_json(path) -> "RunManifest": ...

# mcp_client.py 导出（Agent E 实现）
class MCPClient:
    def __init__(self, url: str): ...
    def initialize(self) -> dict: ...       # 返回服务器 capability
    def send_initialized(self) -> None: ... # 发 notifications/initialized
    @property
    def session_id(self) -> str | None: ...
```

---

## 六个子 agent（并行执行，顺序无关）

### Agent A · `config.py` + `safety.py` + 单测

**产物**：
- `amara-local/src/amara_local/config.py`
- `amara-local/src/amara_local/safety.py`
- `amara-local/src/amara_local/tests/test_config.py`
- `amara-local/src/amara_local/tests/test_safety.py`

**做什么**：
1. 按契约实现 config 六个常量。
2. 按契约实现 safety 三个函数。
3. 单测覆盖：合法路径不抛、非 AI_Drafts 抛 ValueError、保护资产命中抛 ValueError、plan JSON 含非法路径抛 ValueError、空 plan/None plan 处理。

**自检**：`pytest amara-local/src/amara_local/tests/test_config.py amara-local/src/amara_local/tests/test_safety.py -v`

---

### Agent B · `manifest.py` + 单测

**产物**：
- `amara-local/src/amara_local/manifest.py`
- `amara-local/src/amara_local/tests/test_manifest.py`

**做什么**：
1. 按契约实现 RunManifest frozen dataclass + to_json/from_json。
2. to_json 写入 `outputs/<trace_id>/manifest.json`（自动建目录）。
3. 单测：round-trip 字段一致、mode 非法值抛错、必填字段缺失抛 TypeError、JSON 文件实际可读回、trace_id 唯一性。

**自检**：`pytest amara-local/src/amara_local/tests/test_manifest.py -v`

---

### Agent C · `assets/catalog.py` 单测

**产物**：
- `amara-local/src/amara_local/tests/test_catalog.py`

**做什么**：
给**已有**的 `amara-local/src/amara_local/assets/catalog.py` 补全单元测试（mock study 的 JSON 文件，不依赖真实 study store）：
- `read_asset_catalog` 正常 list 返回记录
- 非 list JSON → ValueError
- `read_asset_catalogs` 合并多源 + 按 content_hash 去重
- `find_assets` token 命中返回记录
- `find_assets` 无匹配 token → 空列表
- `find_assets` 无 catalog_path → ValueError
- `_record_key` hash fallback 逻辑

**自检**：`pytest amara-local/src/amara_local/tests/test_catalog.py -v --cov=amara_local.assets.catalog --cov-report=term`

---

### Agent D · `knowledge/retrieve.py` 单测

**产物**：
- `amara-local/src/amara_local/tests/test_knowledge_retrieve.py`

**做什么**：
给**已有**的 `amara-local/src/amara_local/knowledge/retrieve.py` 补全单元测试（mock `study.store.retrieval.query_cards`）：
- study store 可用时返回正确 dict
- include_payload=True/False 透传
- query_cards 抛异常时 graceful fallback(不 crash，打 warning)
- limit 参数透传

**自检**：`pytest amara-local/src/amara_local/tests/test_knowledge_retrieve.py -v --cov=amara_local.knowledge.retrieve --cov-report=term`

---

### Agent E · `mcp_client.py` + 单测

**产物**：
- `amara-local/src/amara_local/mcp_client.py`
- `amara-local/src/amara_local/tests/test_mcp_client.py`

**做什么**：
1. 按契约实现 MCPClient 类。参考 `amara-research/docs/ue5-ai-mcp/mcp-operations.md` §4 的 JSON-RPC 握手流程。
2. `initialize()` 发 `{"jsonrpc":"2.0","id":1,"method":"initialize","params":{...}}`，从响应头取 `Mcp-Session-Id`。
3. `send_initialized()` 发 `notifications/initialized`。
4. 超时 15s；连接失败抛 `MCPConnectionError`；session_id 未初始化访问抛 `RuntimeError`。
5. 单测：mock HTTP → initialize 成功返回 capability + 保存 session_id；send_initialized 带 session header；连接超时→MCPConnectionError；session_id 未初始化→RuntimeError。

**自检**：`pytest amara-local/src/amara_local/tests/test_mcp_client.py -v --cov=amara_local.mcp_client --cov-report=term`

---

### Agent F · `orchestrate/solver.py` + 单测

**产物**：
- `amara-local/src/amara_local/orchestrate/__init__.py`
- `amara-local/src/amara_local/orchestrate/solver.py`
- `amara-local/src/amara_local/tests/test_solver.py`

**做什么**：
这是**编排层的第一步**——纯几何逻辑，零 UE 依赖：
1. 输入：约束布局意图 JSON（schema: `placements[]` 含 `relation/position/spacing_cm/snap/seed`）
2. `compute_placement(anchor_pos, intent, seed)` → 计算若干候选位置（relative：circle scatter around、at target、grid、line）
3. `check_overlap(positions, bounds_list)` → 两两 bounds 间距检测，碰撞返回冲突对
4. `snap_to_floor(pos, floor_z=0.0)` → Z 轴贴地
5. 同 seed 同输入 → 同输出（伪随机确定性复现）
6. 不使用任何 UE API——全是 `(x,y,z)` tuple/list 运算

**单测**：
- seed 复现：同 seed + 同输入 → 同位置序列
- 不同 seed → 不同位置（分散性）
- 贴地：Z 被修正到 floor_z
- 碰撞检测：两 bounds 重叠→冲突；远距→无冲突
- 非法 relation→ValueError
- 空 placements→空结果

**自检**：`pytest amara-local/src/amara_local/tests/test_solver.py -v --cov=amara_local.orchestrate.solver --cov-report=term`

---

## 每 agent 完成动作

1. `pytest <自己模块的测试路径> -v --cov=<对应源码> --cov-report=term` → 全绿且 ≥80%
2. `git add amara-local/src/amara_local/`
3. `git commit -m "feat(amara-local): <该 agent 做了什么>"`
4. 回报：「Agent X 完成，N tests passed，覆盖率 Y%」

## 全量验收（所有 agent 完成后跑）

```bash
pytest amara-local/src/amara_local/tests/ -v --cov=amara_local --cov-report=term
```

预期：6 个模块共 8+ 测试文件，全部绿，总覆盖率 ≥80%。
