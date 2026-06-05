# Opus Review · amara_local V1 · Codex 首轮产出

日期：2026-06-05
评审人：Opus
被评审：Codex 在 `src/amara_local/` 下按 `v1/PRD-v1.md` + `v1/TASK-BACKLOG-v1.md` 的开发产出
规格依据：`UE-AMARA/opus-research/v1/PRD-v1.md` G1–G8（Opus 八闸门）

---

## 0. 总评

| 维度 | 评级 | 说明 |
| --- | --- | --- |
| 工程骨架 | 🟡 极简 | 2 个消费模块(123 行) + `__init__`，剩余全部模块不存在 |
| 跨工程契约 | 🟢 联通 | catalog 合并/去重 + retrieve 查询均与 study store 联调通过 |
| 核心开发(编排/执行/模板/CLI) | 🔴 未开工 | Epic E0 部分完成，E1–E7 全部未开工 |
| 测试 | 🔴 零 | `assets/catalog.py` + `knowledge/retrieve.py` 无任何自动化测试 |
| 安全与治理 | 🟡 理论合规 | 消费侧只读——但这只是因为还没写会在 UE 写入的模块(safety.py 不存在) |

**结论**：amara_local 本质是**消费侧接口桩**——能从 study 读数据，但编排/执行/模板/CLI 全未开工。Codex 策略正确（优先让 study 轻量栈跑通），amara 编排侧留后。

---

## 1. 按 TASK-BACKLOG 逐 Epic 状态

### E0 骨架与治理 — 部分完成
- T01 脚手架：`src/amara_local/` 包存在，可 import。
- T02 config：`config.py` **不存在**（config 隐含在 study 侧）。
- T03 安全断言：`safety.py` **不存在**——零行代码做写路径/保护清单断言。
- T04 manifest：`manifest.py` **不存在**。

### E1 MCP 客户端 — 未开工
- T05 MCP handshake：无。
- T06 load_toolset：无。

### E2 资产目录 — 消费侧可用
- `catalog.py` 可消费 study 产出：`read_asset_catalog`/`read_asset_catalogs`/`find_assets` 正确去重、合并多源。但 `find_assets()` 是简单 token 关键词打分而非 V1 PRD 要求的**三路加权排序**(人工标签 > 视觉 embedding > 文本 embedding)。

### E3 混合检索 — 未开工
- T11 hybrid_rank：无三路排序，无视觉 embedding 集成。

### E4 技法知识库 — 消费侧就绪
- `retrieve.py` 封装 study `query_cards()`，正确返回 dict。

### E5–E8 全部未开工
- T16–T27：零代码。编排/执行/模板/CLI/故障注入/验收材料全部缺失。

---

## 2. 现有代码质量：逐模块

### `assets/catalog.py` (101 行)

| 维度 | 评级 | 说明 |
| --- | --- | --- |
| 类型注解 | 🟢 | 完整注解，`from __future__ import annotations` |
| 只读安全 | 🟢 | 纯消费 study JSON——无写操作，符合契约 |
| 去重 | 🟢 | 按 `content_hash` → `asset_path+type+source_path` fallback |
| 查找 | 🟡 | 全量 JSON 字符串匹配——可用但非向量；建议改名 `find_assets_by_keyword` 以便未来混合检索共存 |
| 多源 | 🟢 | 支持单个/多个 catalog 合并——联调已验证 |
| 测试 | 🔴 | **零单元测试** |

### `knowledge/retrieve.py` (22 行)

| 维度 | 评级 | 说明 |
| --- | --- | --- |
| 逻辑 | 🟢 | 正确封装 study `query_cards()` |
| 耦合 | 🟡 | 硬 import study——study 缺失时抛 ImportError；需加 config 开关 + fallback |
| 测试 | 🔴 | **零单元测试** |

---

## 3. 按八闸门逐条对照

| 闸门 | 状态 | 缺失 |
| --- | --- | --- |
| G1 边界 | ❌ | `safety.py` 不存在 |
| G2 证据 | ❌ | manifest 模块不存在 |
| G3 检索 | ❌ | 三路混合检索不存在 |
| G4 知识库 | 🟡 | 消费侧就绪但完全依赖 study |
| G5 端到端 | ❌ | 零编排/执行/模板 CLI |
| G6 质量 | 🔴 | 零测试 + 零覆盖率 |
| G7 可复现 | ❌ | solver 不存在 |
| G8 韧性 | ❌ | 零连接/故障注入代码 |

---

## 4. 优先修复清单（给 Codex）

| 优先级 | 动作 | 对应闸门 |
| --- | --- | --- |
| 🔴 | `src/amara_local/tests/` 补 catalog + retrieve 单元测试（mock study store） | G6 |
| 🔴 | 写 `config.py` + `safety.py`（`WRITE_SCOPE`/`PROTECTED_ASSETS`/`DRY_RUN_DEFAULT` + 写路径断言） | G1 |
| 🔴 | 写 `manifest.py`（RunManifest schema + 构造 + JSON + validation） | G2 |
| 🟡 | 写 `mcp_client.py`（T05 握手）——打通与 UE5.8 连接 | E1 |
| 🟡 | `retrieve.py` 硬 import 改为可配开关（`from config import STUDY_STORE_PATH`） | 韧性 |
| ⚪ | `find_assets()` 支持 study embedding fallback——不阻塞 V1 混合检索 | G3 |

---

## 5. 结论

amara_local 首轮正确策略是把编排/执行推到后面、优先让 study 轻量栈跑通。但**消费侧零测试 + 零安全断言**必须立即修补——否则后续一旦开始写 UE 资产(E5–E7)，没有任何安全网拦住越界写。当前签署：零闸门。下一轮可首次签署 G1/G2/G6(G1 safety.py+单测 G2 manifest+单测 G6 覆盖率合格)；最早可签 G4(study store 缺档时 graceful fallback)。
