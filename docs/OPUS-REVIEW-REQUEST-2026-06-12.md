# 2026-06-12 Opus 评审请求

本文是本轮“深度梳理文档，git 按内容区分”的评审入口。

评审范围以当前 HEAD 的提交区间为准：

```text
83b6d81..HEAD
```

评审时用 `git log --reverse --oneline 83b6d81..HEAD` 作为权威提交列表；下方提交分组是人工阅读索引，不替代该命令输出。

## 评审目标

请 Opus 按内容边界审查本轮提交，而不是只看最终文件树。重点确认：

- Git 是否已经按内容而非按目录机械拆分。
- 文档是否准确说明当前证据边界，没有把研究证据夸大成 production-ready 能力。
- `amara-study` 是否仍保持 producer 边界，不执行 UE 编辑。
- `amara-local` 的 UE5.8 MCP / PCG / ProgrammaticToolset 治理是否和测试一致。
- `amara-research/toon` 是否是文本化研究证据、schema、latest JSON、validator 和 probe scripts，不混入 UE 二进制资产。
- `UE58McpProbe` 工程 helper 和 7 个 `.uasset/.umap` 二进制资产是否已经独立隔离。
- 评审只覆盖代码、文档、路径、命名、测试和证据链；不要对 UE 二进制资产做反编译、反汇编或二进制内容分析。

## 本轮提交分组

```text
7d9e869 docs(repo): record worktree content groups
d83e13d feat(local): govern UE5.8 toon scene iteration
c060838 test(study): harden lightweight evidence audit gates
477f796 docs(study): sync lightweight evidence review boundaries
19ff19f test(research): add UE58 toon probe helpers
d51fc2b assets(research): add UE58 toon probe assets
325140b test(research): extend toon evidence gates through S76
```

当前 HEAD 还包含本文所在的最终评审入口修正提交：`docs(repo): address Opus review findings`；具体 SHA 以 `git log --reverse --oneline 83b6d81..HEAD` 输出为准。

### 1. 仓库治理与分组文档

范围：

- `.gitattributes`
- `.gitignore`
- `docs/WORKTREE-CONTENT-GROUPS-2026-06-12.md`
- `docs/2026-06-12-worktree-git-content-groups.md`

评审重点：

- `.tmp-pytest-audit-debug/` 和 `docs/UE5.8-claude/` 是否作为本地临时/原始快照产物排除。
- 分组文档中的建议命令是否和实际可运行方式一致。
- 是否避免了 `git add .` 式的混合提交。

### 2. `amara-local` UE5.8 MCP 与 Toon 治理

范围：

- UE5.8 MCP backend、readiness、risk registry、inventory schema。
- `mcp_client.py` 的 PCG graph ref、actor name、transform、`jsonParams`、`pCGVolume` 策略校验。
- planner/driver/CLI/config/acceptance 中的 scene iteration 与 AssetPrimitive 治理。
- 对应 `amara-local/src/amara_local/tests`。

评审重点：

- PCG actor 必须保持 `AI_Draft_` 前缀。
- PCG volume `refPath` 必须保持在 `/Game/AI_Drafts/` 下。
- ProgrammaticToolset 只允许严格 dict payload 和受控 scene-iteration operations。
- 不应降低 write-scope、rollback、risk registry 或 readiness 的约束。

### 3. `amara-study` producer 能力与文档同步

范围：

- 轻量 UE 项目解析、TechniqueCard、catalog/store/query/stats。
- audit、audit evidence、optional dependency boundary、acceptance pack、video batch acceptance。
- Study handoff、Opus review、task backlog 文档。

评审重点：

- `amara-study` 仍只生产知识、审计和验收证据，不执行 UE edits。
- `.uasset/.umap` 只作为 filename/path 级轻量证据，不声明 headless UE asset registry 已完成。
- `local-hash` 仍是占位 embedding provider，不能写成 bge-m3/sentence-transformers 已接入。
- SG3/SG4/SG5 等 deferred 或 not-yet-satisfied 边界不能被文档误读成完成。

### 4. `UE58McpProbe` helper/code/config

范围：

- UE 工程侧 Python executor、`AmaraToonNiagaraAuthoring` 插件 C++ helper 和过滤配置。

评审重点：

- 本组先于 assets 和 toon research；review 时不要把 UE executor 误读成 research-only artifact。
- 本组不包含 `.uasset/.umap` 二进制资产。
- 本组不声明 final toon quality，只提供 UE 工程侧 probe/helper surface。

### 5. UE 二进制探针资产

范围：

- 2 个 `LV_FlipbookAtlas*LayerMRQProbe.umap`
- 3 个 `MRG_S*_*.uasset`
- 2 个 `LS_S34_*LayerMRQProbe.uasset`

评审重点：

- 7 个二进制资产单独提交，无法通过文本 diff 语义审查。
- 二进制资产应通过命名、路径、对应 latest JSON、validator、UE 本地 probe 结果和人工核对评审。
- 若团队不希望 Git 直接承载这些小型 UE 探针资产，需要后续迁移到资产仓库策略；本轮仅做内容隔离。
- 不要求也不允许对 `.uasset/.umap` 做反编译、反汇编或二进制内容分析。
- 本组先于 toon research evidence，是为了让 toon validator 在 `325140b` 自身即可看到 S48/S60 graph asset presence；不要把 `d51fc2b` 当作单独可证明完整研究证据链的提交。

### 6. `amara-research/toon` 文本证据链

范围：

- S34-S76 研究文档、source registry、claim register。
- validator、pytest、probe scripts、UE script templates。
- `ue_*.schema.json` 与 `ue_*.latest.json` evidence。

评审重点：

- toon 组可以证明研究证据链、MRG/MRQ probe contract、NDC blocker/toolchain 证据和 validator 门禁。
- 不能升级为 final toon quality、visible Niagara、completed human review 或 runtime Data Channel receipt。
- `toon/ue_scripts/*.py` 是研究包保存的脚本来源；UE 工程实际 executor 在 `UE58McpProbe/Content/Python/`，UE graph assets 已在上一组单独提交。

## 已运行验证

以下命令在 `D:\workspace\ue5-niagara` 运行：

```text
git diff --check
python -m pytest amara-local\src\amara_local\tests -q
python -m pytest amara-study\study\tests\study -q
python -m pytest -q
```

以下命令在 `D:\workspace\ue5-niagara\amara-research` 运行：

```text
python -m pytest toon\test_validate_toon_package.py -q
python toon\validate_toon_package.py
```

结果：

```text
git diff --check: passed
amara-local: 791 passed
amara-study: 258 passed
toon pytest: 342 passed
root pytest: 1107 passed
toon validator: TOON PACKAGE VALID
```

## 明确不声明的能力

本轮提交不声明：

- final toon production quality 已完成。
- completed human review 已完成。
- runtime Data Channel receipt 已完成。
- Study 已执行 UE 编辑。
- Study 已读取 UE 二进制 asset registry。
- `local-hash` 等同真实语义 embedding provider。
- UE 二进制资产已被文本 diff 完整语义审查。

## Opus 输出期望

请按以下格式输出评审结果：

1. Critical：会导致策略绕过、错误提交边界、验证虚假通过或严重误导的阻塞问题。
2. Important：提交前应修复的问题，包括文档边界不清、路径/CWD 不稳、测试覆盖缺口。
3. Minor：可后续处理的清理建议。
4. Residual risk：即使当前验证通过仍需人工确认的风险，尤其 UE 二进制资产和研究证据的非 production 声明。

若无阻塞问题，请明确写出“无 Critical / Important 阻塞问题”，并列出仍需人工确认的 UE 资产风险。
