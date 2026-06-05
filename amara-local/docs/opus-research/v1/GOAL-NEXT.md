# amara_local V1 · 纠偏指令 · /goal

> 复制以下全文给 Codex。本次指令**覆盖所有此前 backlog 优先级**，与本指令冲突的旧 backlog 条目以本指令为准。

---

## 硬约束（本轮违反任一条 = 本轮作废）

1. **禁止碰 `amara-study/` 目录下的任何文件**——不改代码、不跑 Study 命令、不补 Study 测试、不生成 Study 报告。amara-study 已跑通的轻量栈暂时够了，后续需要时再单独发指令。
2. **只攻 `amara-local/src/amara_local/`**——所有改动只在这个目录里。
3. 本轮四个 Task 全是**纯 Python，零外部依赖**——不需要连 UE、不需要 MCP、不需要 GPU。没有任何理由跳过或 defer。
4. TDD：每个 Task 先写测试(RED)→实现(GREEN)→重构。每 Task 完成时 `pytest amara-local/src/amara_local/tests/` 绿且该模块覆盖率 ≥80%。

---

## 读这些文件（一次性，做完读完）

- `amara-local/docs/opus-research/v1/PRD-v1.md`——V1 规格：范围、FR、红线、schema
- `amara-local/docs/opus-research/v1/TASK-BACKLOG-v1.md`——T01–T27 任务定义
- `amara-local/opus-review/2026-06-05-codex-work-review.md`——上次评审结论，了解当前缺口
- `amara-research/docs/ue5-ai-mcp/toolset-field-guide.md`——MCP 工具参考（写 mcp_client 时用）

---

## 按序执行（一个完成再下一个，不要跳）

### Task 1 · T02/T03 安全底座

写 `amara-local/src/amara_local/config.py` 和 `amara-local/src/amara_local/safety.py`。

`config.py`：
```python
WRITE_SCOPE = "/Game/AI_Drafts/"
ACTOR_PREFIX = "AI_Draft_"
PROTECTED_ASSETS = ["MetaHumanSample_Sequence"]
DRY_RUN_DEFAULT = True
EMBEDDING_PROVIDER = "local"
MCP_URL = "http://127.0.0.1:8586/mcp"
EXECUTE_FLAG = "--execute"
```

`safety.py`：
- `assert_write_scope(path: str)` → 路径不以 WRITE_SCOPE 开头即 `raise ValueError`
- `assert_not_protected(path: str)` → 路径在 PROTECTED_ASSETS 中即 `raise ValueError`
- `validate_plan(plan: dict)` → 遍历 plan 中所有写路径，逐一过上面两个断言

**单测**（`amara-local/src/amara_local/tests/test_safety.py`）：
- 合法路径 `/Game/AI_Drafts/foo` 不抛异常
- 非法路径 `/Game/Levels/bar` 抛 ValueError
- 保护资产路径命中抛 ValueError
- plan 中有非法路径抛 ValueError

**DoD**：三个函数存在 + 单测 6+ 条(正负例各半)全绿。

---

### Task 2 · T04 manifest

写 `amara-local/src/amara_local/manifest.py`。

RunManifest schema(PRD §7.3)：
```python
@dataclass(frozen=True)
class RunManifest:
    trace_id: str
    mode: str           # "dry_run" | "execute"
    shot_id: str
    plan_path: str
    tool_calls: list[dict]
    writes: list[dict]  # [{"path": "...", "asserted_scope": True}]
    screenshots: list[str]
    rollback: dict
    blockers: list[str]
    human_review: list[str]

    def to_json(self, path: Path) -> None: ...
    @staticmethod
    def from_json(path: Path) -> "RunManifest": ...
```

**单测**（`amara-local/src/amara_local/tests/test_manifest.py`）：
- round-trip: 构造 → to_json → from_json → 字段一致
- mode 非 "dry_run"/"execute" → ValueError
- 必填字段缺失 → TypeError
- schema fixture 回归

**DoD**：dataclass + to/from JSON + 单测 5+ 条全绿。

---

### Task 3 · 补消费侧单测

给 `amara-local/src/amara_local/assets/catalog.py` 和 `amara-local/src/amara_local/knowledge/retrieve.py` 补测试。

`tests/test_catalog.py`：
- `read_asset_catalog` 正常 list 返回记录
- 非 list JSON → ValueError
- `read_asset_catalogs` 合并多源 + 按 content_hash 去重
- `find_assets` token 命中/不命中
- `find_assets` 无 catalog_path 抛错

`tests/test_knowledge_retrieve.py`：
- study store 路径不存在时 graceful fallback(不 crash)
- mock study.store.retrieval.query_cards → 返回正确 dict
- 验证 include_payload 参数透传

**DoD**：两个测试文件存在 + 全部绿 + amara_local 覆盖率从 0 升到 ≥80%。

---

### Task 4 · T05 mcp_client

写 `amara-local/src/amara_local/mcp_client.py`。

- `MCPClient` 类：`__init__(url)` / `initialize()` / `send_initialized()` / `session_id` property
- 参考 `amara-research/docs/ue5-ai-mcp/mcp-operations.md` §4 的 JSON-RPC 握手流程
- 超时 15s；连接失败抛 `MCPConnectionError`

**单测**（`amara-local/src/amara_local/tests/test_mcp_client.py`）：
- mock HTTP → initialize 返回 session_id
- 连接超时 → MCPConnectionError
- session_id 未初始化时访问 → 明确报错

**DoD**：`MCPClient` 类 + 离线 mock 测试全绿。(在线真测可选——UE 开着就连 8586 验证，没开也 blocker 说清)。

---

## 每 Task 完成动作

`pytest amara-local/src/amara_local/tests/ -v --cov=amara-local/src/amara_local --cov-report=term` → 绿且 ≥80% → `git add` → `git commit -m "feat: <中文描述>"` → 勾掉本指令对应条目 → 下一个 Task。

## 本轮不做什么

不碰：编排/执行/模板/CLI(E5–E7)、study 目录、生成式 mesh、视口编辑、ControlRig、机器人、自由蓝图、PCG。

## 本轮完成标准

`amara-local/src/amara_local/` 下多出这六个文件且测试全绿：
```
amara-local/src/amara_local/
├── config.py
├── safety.py
├── manifest.py
├── mcp_client.py
└── tests/
    ├── test_safety.py
    ├── test_manifest.py
    ├── test_catalog.py
    ├── test_knowledge_retrieve.py
    └── test_mcp_client.py
```
