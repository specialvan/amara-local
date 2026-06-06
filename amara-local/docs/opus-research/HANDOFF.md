# HANDOFF - amara_local V1 / Opus 评审入口

> 2026-06-06 post-Opus update: this file is a historical V1 handoff. Current review should start from `../../OPUS_REVIEW_HANDOFF.md`, then the `opus-review/2026-06-06-*` evidence set. Latest local full-suite evidence is `python -m pytest -q` -> `268 passed`; V1 G1/G2 verify plan and dry-run write-scope boundaries, V1 G2 requires blocker-free dry-run reports with a real linked dry-run `manifest_path`, V1 G2/G5 require blocker-free execute manifests, V1 G3 requires visual retrieval evidence (`score_breakdown.visual`, visual reason, existing thumbnail file, positive bounds), V1 G4 requires KB card ids to match Study-provenance skill packs in the plan and evidence-root discovery prefers matching KB/plan pairs, V1 G6 requires a passed safety-checklist JSON in addition to pytest/coverage, V1 G7 requires structured seed-comparison evidence, and V1 G8 requires blocker status, concrete failure reason, tool/operation context, and argument/parameter context.

> 最后更新：2026-06-05。本文件是 Opus 接手 amara_local 评审的当前入口。以当前 git 状态和验证命令为准，不要沿用旧对话或首轮过期评审结论。

## 1. 当前定位

`amara-local/src/amara_local/` 是本地 Amara 平替的 V1 独立子包。它定位为叠加在 UE5 MCP 之上的治理优先编排层，用于镜头作用域内的漫画动效草稿生成；它不是 Amara 全量复刻，也不是可交互世界生成器。

当前代码已经不再只是首轮评审时的只读消费桩。现在已经包含安全配置、manifest、MCP 客户端、官方 UE5.8 MCP 后端只读盘点、摆放求解、受控 operation plan、种子模板绑定、dry-run/execute driver、截图记录、回滚、CLI、资产目录构建/索引/检索、acceptance pack 生成器，以及 Study 知识查询与入库交接。

V1 仍未完成。缺口集中在 UE live 证据：真实连接 UE 后创建草稿资产、真实编辑器截图、以及按 PRD G1-G8 汇总的最终验收包。

## 2. 评审范围

Opus 建议按以下顺序读：

1. `amara-local/docs/opus-research/v1/PRD-v1.md`：V1 单一事实源与 G1-G8 闸门。
2. `amara-local/docs/opus-research/v1/TASK-BACKLOG-v1.md`：T01-T27 任务和验收映射。
3. `amara-local/src/amara_local/`：当前 Codex 实现。
4. `amara-local/src/amara_local/tests/`：当前自动化回归证据。
5. `amara-local/opus-review/2026-06-05-codex-work-review.md`：首轮 Opus 评审，仅作为历史基线；其中多项“不存在”判断已被后续提交改变。

不要把 `amara-study/` 或 `amara-research/` 纳入本次 amara_local 评审，除非用户明确切换评审线。`amara-study/` 是教学视频/知识库生产侧，`amara-research/` 是社区 MCP 方案调研侧，本文件只评审本地 Amara 插件开发进度。

## 3. 当前提交链

最近 amara_local 相关提交：

- `0970227 feat(amara): 增加 official UE5.8 MCP 后端盘点`
- `8aa23f5 docs(amara): 补 V2 PRD 社区 MCP 落地 + 三工程边界规范`
- `77a6bfa test(amara): 规范验收包测试文件命名`
- `0fcc37d feat(amara): 增加 V1 验收包生成命令`
- `9f6b16d feat: 索引 amara_local 本地资产库`
- `9d2c3da feat: 捕获 amara_local 资产缩略图`
- `a76ac67 feat: 回滚 amara_local 草稿演员`
- `986313f test: 修正 amara_local 目录覆盖统计`
- `f864a2f feat: 增加 amara_local 知识入库交接`
- `6479fc5 feat: 构建 amara_local 资产目录`
- `0412d45 feat: 支持 amara_local 草稿回滚`
- `7a346a1 feat: 加载 amara_local 执行工具集`
- `bae969f feat: 记录 amara_local 截图证据`
- `02150cf feat: 绑定 amara_local 种子模板操作`

这些提交已按内容拆分。建议 Opus 分层评审：资产检索/目录、知识交接、规划/模板、driver 证据、回滚、本地资产库。

## 4. 已实现内容

治理底座：

- `acceptance.py`：保守生成 V1 G1-G8 acceptance pack，显式标记 evidence 和 gap。
- `config.py`：本地默认配置、MCP URL、写入域 `/Game/AI_Drafts/`、actor 前缀 `AI_Draft_`。
- `safety.py`：写入域和保护资产断言。
- `manifest.py`：`RunManifest` JSON 往返与 mode 校验。
- `driver.py`：dry-run/execute report、manifest 持久化、blocker report、截图持久化、recommended toolsets 加载、rollback plan 生成。

MCP 与执行：

- `mcp_client.py`：JSON-RPC initialize、initialized notification、`tools/list`、tool call、SSE id 匹配、只读 inventory wrapper、截图 wrapper、recommended toolsets 加载。
- `backends/official_ue58.py`：生成 official UE5.8 MCP R0 read-only backend inventory 与独立 probe；符合 `amara-research/backend_inventory.schema.json`，但不声明 live execute 通过。
- execute 模式会先加载 recommended toolsets；加载失败会写 blocker，不继续执行写操作。

资产与检索：

- `assets/catalog.py`：多 catalog 读取、按 content_hash 去重、UE MCP catalog build、可选缩略图捕获。
- `assets/embedder_local.py`：fixture 友好的确定性本地 token embedding。
- `assets/store.py`：SQLite asset record + embedding store；`catalog index` 后可用 `retrieve --store-db` 检索。
- `retrieval/hybrid_rank.py`：fixture 级混合排序，输出 manual/visual/text 匹配理由。

知识：

- `knowledge/retrieve.py`：Study store 只读查询适配器。
- `knowledge/refs.py`：把 Study technique card 转成紧凑 technique refs。
- `knowledge/ingest.py`：非侵入式入库交接请求，不修改 Study 或 Study store。

编排：

- `orchestrate/solver.py`：确定性摆放，覆盖 count、spacing、forbidden zones、snap/floor、avoid_intersect。
- `orchestrate/planner.py`：生成 `/Game/AI_Drafts/` 下的安全 operation plan，包含 read refs、technique refs、review flags、截图 operation。
- `templates/ink_impact.py` 与 `templates/push_in.py`：Niagara 与 Sequencer 种子模板的 MCP-bound operation builder。

CLI：

- `amara-local acceptance pack`
- `amara-local catalog build`
- `amara-local catalog index`
- `amara-local backend inventory`
- `amara-local retrieve`
- `amara-local kb ingest`
- `amara-local kb query`
- `amara-local shot plan`
- `amara-local shot apply`
- `amara-local shot rollback`

## 5. 验证快照

本 handoff 更新前最新 scoped 验证：

```powershell
python -m pytest amara-local/src/amara_local/tests/ -q
# 116 passed

python -m pytest amara-local/src/amara_local/tests/ --cov=amara-local/src/amara_local -q
# 116 passed, TOTAL 95%

python -m pytest -q
# 168 passed
```

评审时应重新运行以上命令。`amara-study/` 有独立脏改时，不要用全仓 pytest 替代 amara_local scoped 验证。

## 6. PRD G1-G8 闸门状态

| 闸门 | 当前状态 | 证据 / 缺口 |
| --- | --- | --- |
| G1 边界 | 部分通过 | 安全测试覆盖 `/Game/AI_Drafts/` 和保护资产；仍缺 UE live 写入安全证据。 |
| G2 证据 | 部分通过 | driver 会写 plan/report/manifest/blocker report，并能持久化 MCP 图像 payload；仍缺真实 UE 截图证据。 |
| G3 检索 | 部分通过 | 已有 hybrid fixture 检索、visual-tag 理由、本地 SQLite embedding store、`retrieve --store-db`；acceptance pack 已拒绝 text-only 检索证据，要求 visual score/reason、真实缩略图文件、正数 bounds；尚未接入真实 bge/CLIP/SigLIP。 |
| G4 知识库 | 部分通过 | Study 只读查询与 `kb ingest` handoff 已有；三门真实教程入库证明属于 Study 侧证据，本线未完成。 |
| G5 端到端 | 未通过 | 尚无 connected UE 证明 NL -> plan -> execute -> draft sequence/Niagara -> screenshot。 |
| G6 质量 | 当前包通过 | `amara-local/src/amara_local/tests/` 为 116 passed，包覆盖率 95%；仓库默认测试为 168 passed。 |
| G7 可复现 | 部分通过 | seeded placement 与确定性本地 embedding 路径有测试；仍缺两次 seed acceptance evidence。 |
| G8 韧性 | 部分通过 | MCP failure、toolset load failure、unbound operation、invalid screenshot payload 都有 blocker 测试；仍缺 live UE failure injection evidence。 |

没有 G5 live 证据和最终验收包前，不要签署 V1 完成。

## 7. V2/R0 后端盘点状态

- 已实现：`amara-local backend inventory --backend official_ue58_mcp` 可连接 MCP、加载只读推荐 toolsets、读取 `tools/list`、采集 current level / actors / assets / optional editor image，并写出 `inventory.json` 与 `read_only_probe.json`。
- 本机 E3：2026-06-05 已在 `D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject` 真连 UE5.8 MCP 8586 跑通 read-only probe，输出：
  - `outputs/mcp-backends/official_ue58_mcp/inventory.json`
  - `outputs/mcp-backends/official_ue58_mcp/read_only_probe.json`
- probe 摘要：`mcp_tools=62`，`current_level=/Game/Levels/MetaHumanSample`，`actors_count=51`，`assets_count=728`，`project_is_copy=True`，inventory 通过 `amara-research/backend_inventory.schema.json` 校验。
- 提交边界：上述 `outputs/` 是本机 runtime evidence，默认不提交；Opus 在当前机器评审时可直接读取。
- 边界：这不是 V1 G5 live execute proof，不证明 `/Game/AI_Drafts/` 写入、Niagara/Sequencer 产物、rollback 或真实截图。
- 社区后端：VibeUE / Monolith 仍未接代码；按 V2 PRD，必须先有 official R0 真实 probe 与后端抽象，再做副本工程 read-only spike。

## 8. 已知风险

- 本地 embedder 是确定性 local bridge，服务 T09 fixture 和本地优先原则；不是生产级 bge-m3 或 CLIP/SigLIP。
- 缩略图与截图目前依赖 MCP image payload；测试使用 fake payload。
- 种子模板 operation 已绑定 MCP tool，但尚未证明在 UE 中成功编译/产出真实资产。
- official UE5.8 MCP backend inventory 已有本机 E3 read-only probe；但只覆盖只读盘点，不覆盖写入安全、rollback、真实截图或 Sequencer/Niagara 产物。
- 首轮 Opus 评审已经过期；其中关于 `safety.py`、`manifest.py`、CLI、driver、templates 等不存在的判断不再适用。
- `amara-study/` 与 `amara-research/` 的工作区内容不能混入 amara_local 评审提交。

## 9. 建议 Opus 评审动作

1. 运行 `git status --short`，确认 review commit 只包含预期 handoff/doc 变更。
2. 运行 `python -m pytest amara-local/src/amara_local/tests/ -q`。
3. 运行 `python -m pytest amara-local/src/amara_local/tests/ --cov=amara-local/src/amara_local -q`。
4. 运行 `python -m pytest -q`，确认默认 pipeline + Study fixture 测试未回退。
5. 重点审查 `driver.py`、`safety.py`、`mcp_client.py`、`backends/official_ue58.py`、`orchestrate/planner.py`、`templates/`、`assets/store.py`。
6. 按 PRD G1-G8 逐条挑战，不要把“部分通过”当作签署。
7. 读取 `outputs/mcp-backends/official_ue58_mcp/inventory.json` 与 `read_only_probe.json`，检查 schema、tool count、network/auth/safety 字段和 probe 原始证据；必要时重跑 `amara-local backend inventory --backend official_ue58_mcp`。
8. 如果 UE MCP 可写副本工程可用，再做一次 live `shot plan` + `shot apply --execute`，检查 manifest 与 screenshot。
9. 新评审报告建议落到 `amara-local/opus-review/`，按 Critical / Important / Minor 分类。

## 10. 下一步开发建议

推荐顺序：

1. 连接 UE MCP，在 `/Game/AI_Drafts/` 下跑一次受控 live draft。
2. 持久化真实 editor screenshot + manifest evidence，并喂给 `amara-local acceptance pack`。
3. 增加 live failure injection 证据以补 G8。
4. 在依赖和运行环境允许后，把 local embedding bridge 升级到目标本地模型/向量后端。

完成这些之前，目标保持 active，不宣称 V1 完成。
