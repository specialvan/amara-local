# 2026-06-12 工作区文档梳理与 Git 内容分组

> 当前执行版见仓库根级 `docs/WORKTREE-CONTENT-GROUPS-2026-06-12.md`。本文保留更细的盘点依据、内容边界和评审注意事项，作为执行版的补充。

本文面向当前工作区的提交拆分和评审交接。范围来自仓库根目录 `D:\workspace\ue5-niagara` 的当前 `git status --short --untracked-files=all`、`git diff --stat`、关键 Markdown/Python diff 和未跟踪文件清单。

## 总览

- 当前分支：`master`。
- 已跟踪修改：63 个文件，约 55,462 行新增、1,602 行删除；其中新增行主要集中在 `amara-local` 回归测试、`amara-research/toon` validator 与 `amara-study` 审计测试。
- 普通 Git 视图下的可见变更项：211 个。
- 当前内容分布：`amara-local` 32 项、`amara-research/toon` 135 项、`amara-research/UE58McpProbe` 17 项、`amara-study` 24 项、根级 `.gitattributes`、`.gitignore` 与 `docs/` 4 项。
- `.tmp-pytest-audit-debug/` 与 `docs/UE5.8-claude/` 已加入项目级 `.gitignore`，普通 `git status --short` 不再显示这两类运行/原始快照产物。
- 不建议一次性 `git add .`。当前工作区混有治理代码、研究验证器、UE 二进制探针资产、原始网页抓取文件和 pytest 临时输出。

## 内容分组总原则

1. 按评审语义分组，不按目录机械合并：`amara-local` 是可执行治理能力，`amara-study` 是知识 producer，`amara-research/toon` 是研究证据，`UE58McpProbe` 是 UE 工程侧探针。
2. 二进制 UE 资产单独处理：`.uasset/.umap` 不能用普通文本 diff 审查，应依赖对应 latest JSON、validator、UE 本地 probe 结果和人工命名/路径核对。
3. 文档只声明当前证据能证明的边界：NDC runtime blocker 不能写成 visible Niagara，reference composite/human-review request 不能写成 completed production quality。
4. 根级忽略规则和分组说明先提交：这能把原始网页快照和临时测试输出从后续普通状态视图中剔除。
5. 每组提交前要跑与该组相关的 fresh verification，不要用旧 handoff 里的历史 passed 数字替代当前命令结果。

## 推荐提交顺序

### 0. 根级治理：忽略规则与分组说明

**内容边界**

这一组只处理仓库治理，不承载功能实现。它的价值是让后续 `git status` 和 review queue 稳定，不被本地临时输出或原始网页快照干扰。

**包含内容**

- `.gitignore`：新增忽略 `.tmp-pytest-audit-debug/` 和 `docs/UE5.8-claude/`。
- `.gitattributes`：固定 UE helper C++/C# 文本源为 LF，避免 source hash 在 Windows 独立检出时漂移；同时把 `.uasset/.umap` 标为 binary。
- `docs/WORKTREE-CONTENT-GROUPS-2026-06-12.md`：执行版 Git 内容分组。
- `docs/2026-06-12-worktree-git-content-groups.md`：详细盘点与评审依据。

**建议命令**

```bash
git add .gitattributes
git add .gitignore
git add docs/WORKTREE-CONTENT-GROUPS-2026-06-12.md
git add docs/2026-06-12-worktree-git-content-groups.md
git commit -m "docs(repo): record worktree content groups"
```

**验证**

```bash
git status --short --ignored .tmp-pytest-audit-debug docs/UE5.8-claude
git diff --check -- .gitattributes .gitignore docs/WORKTREE-CONTENT-GROUPS-2026-06-12.md docs/2026-06-12-worktree-git-content-groups.md
```

### 1. `amara-local`：UE5.8 MCP 与 Toon 治理主线

**内容边界**

这一组是 `amara-local` 的可执行治理能力，建议作为一个工程提交处理。严格拆成 AssetPrimitive 和 Scene Iteration 两个提交也可以，但会涉及 `acceptance.py`、`driver.py`、`planner.py`、`cli.py`、`official_ue58.py` 等共享文件的 hunk 级拆分，不能只靠路径分组安全完成。

**包含内容**

- UE5.8 版本政策和适配说明：`amara-local/README.md`、`amara-local/docs/opus-research/README.md`、`amara-local/docs/opus-research/ue58-mcp-adaptation-notes.md`。
- Opus review/handoff 增量：`amara-local/OPUS_REVIEW_HANDOFF.md`、`amara-local/opus-review/2026-06-06-opus-review-index.md`、`2026-06-06-v2-r2-community-preflight.md`、`2026-06-06-v2-r3-readiness-pack.md`、`2026-06-10-toon-asset-primitive-governance.md`、`2026-06-10-ue58-mcp-scene-iteration-alignment.md`。
- Toon AssetPrimitive 治理：`src/amara_local/assets/primitives.py`、`test_asset_primitives.py`，以及 planner/driver/readiness 中保留、发现、阻断和渲染 `asset_primitives` 的相关 hunk。
- UE5.8 MCP scene iteration 路线：`ProgrammaticToolset.ProgrammaticToolset.Execute`、`PCGToolset.PCGToolset.SpawnGraphInstance`、`PCGToolset.PCGToolset.ExecuteGraphInstance`，以及 PCG graph ref、`AI_Draft_` actor、`jsonParams`、`pCGVolume`、rollback actor ref、Programmatic DSL allowlist 和 R3/G10 evidence parity 的 planner/backend/driver/readiness 流水线。
- MCP 客户端和 schema preflight：`mcp_client.py`、`backends/official_ue58.py`、`backends/preflight.py`、`backends/risk_registry.py`、`backends/types.py`、`backends/backend_inventory.schema.json`。
- 对应测试：backend inventory/router/risk registry/types、CLI/config、driver、mcp client、planner、v2 readiness pack、asset primitives。

**建议命令**

```bash
git add amara-local/README.md
git add amara-local/OPUS_REVIEW_HANDOFF.md
git add amara-local/docs/opus-research/README.md
git add amara-local/docs/opus-research/ue58-mcp-adaptation-notes.md
git add amara-local/opus-review/2026-06-06-opus-review-index.md
git add amara-local/opus-review/2026-06-06-v2-r2-community-preflight.md
git add amara-local/opus-review/2026-06-06-v2-r3-readiness-pack.md
git add amara-local/opus-review/2026-06-10-toon-asset-primitive-governance.md
git add amara-local/opus-review/2026-06-10-ue58-mcp-scene-iteration-alignment.md
git add amara-local/src/amara_local
git commit -m "feat(local): govern UE5.8 toon scene iteration"
```

若必须拆成两个提交，先用 `git add -p` 单独挑选 AssetPrimitive hunk，再挑选 scene-iteration hunk；不要按文件强拆。

### 2. `amara-research/UE58McpProbe`：UE 探针代码、配置与 C++ helper

**内容边界**

这一组是 UE 工程侧的可审查源码/config：Python executor、runtime init、插件过滤配置和 C++ helper。它和 toon research validator 强相关，因为 validator 的 `REQUIRED_FILES` gate 会检查这些 UE 工程文件；若要求每个提交可独立验证，本组必须先于 toon research validator 提交。不要把 `.uasset/.umap` 二进制资产混进本组。

**包含内容**

- Tracked C++/Python 探针变更：`Content/Python/init_unreal.py`、`AmaraToonNiagaraAuthoringBPLibrary.cpp`、`AmaraToonNiagaraAuthoringBPLibrary.h`。
- 新增 UE Python executor：`AmaraToonS34LayerAOVMRQExecutor.py`、`AmaraToonS45MovieGraphCallback.py`、`AmaraToonS46MovieGraphQueueExecutor.py`、`AmaraToonS47MovieGraphBeautyDebugExecutor.py`、`AmaraToonS49SingleGraphMultilayerExecutor.py`、`AmaraToonS60UEInternalCompositeExecutor.py`。
- 新增插件过滤配置：`Plugins/AmaraToonNiagaraAuthoring/Config/FilterPlugin.ini`。

**建议命令**

```bash
git add amara-research/UE58McpProbe/Content/Python/init_unreal.py
git add amara-research/UE58McpProbe/Content/Python/AmaraToonS*.py
git add amara-research/UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Config/FilterPlugin.ini
git add amara-research/UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/AmaraToonNiagaraAuthoring
git commit -m "test(research): add UE58 toon probe helper"
```

**验证建议**

```bash
git diff --check -- amara-research/UE58McpProbe/Content/Python amara-research/UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring
pushd amara-research
python -m pytest toon/test_validate_toon_package.py -q
popd
```

### 3. `amara-research/UE58McpProbe`：UE 探针二进制资产

**内容边界**

这一组只放 UE 探针 `.uasset/.umap` 资产。它应当在 UE helper 源码/config 之后、toon research evidence 之前单独确认，因为 research validator 会检查 S48/S60 graph asset presence，而 Git 不能像审查 Python/C++ 一样审查二进制 UE 资产语义。

**包含内容**

- 新增 UE 资产：2 个 `LV_FlipbookAtlas*LayerMRQProbe.umap`、3 个 `MRG_S*_*.uasset`、2 个 `LS_S34_*LayerMRQProbe.uasset`。

**建议命令**

```bash
git add amara-research/UE58McpProbe/Content/Amara/Toon/Preview/LV_FlipbookAtlas*LayerMRQProbe.umap
git add amara-research/UE58McpProbe/Content/Amara/Toon/Render/MRG_S*.uasset
git add amara-research/UE58McpProbe/Content/Amara/Toon/Sequencer/LS_S34_*LayerMRQProbe.uasset
git commit -m "assets(research): add UE58 toon probe assets"
```

提交前要确认团队愿意把这 7 个 UE 二进制资产纳入 Git。它们当前单个文件约 9.6KB 到 23.8KB，不是大型 DerivedDataCache，但仍是二进制评审面。

### 4. `amara-research/toon`：S34-S76 研究证据链与验证器

**内容边界**

这一组是研究包的文本化证据、schema、latest JSON、生成脚本和静态验证器。它不应与 `amara-local` 可执行治理代码混成同一提交，也不应与 UE 工程源码或 `.uasset/.umap` 混成同一提交，因为它是产品输入和研究证据，不是 live apply 能力。本组排在 UE helper 和 UE graph assets 后面，目的是让 `validate_toon_package.py` 的 helper/file-presence/hash gates 在该提交自身可复验。

**包含内容**

- 研究文档更新：`toon/README.md`、`OPUS_REVIEW_HANDOFF.md`、`11-research-coverage-and-decision-audit.md`、`12-local-environment-probe.md`、`15-production-vfx-landing-priority-stack.md`、`17-2026-market-pipeline-addendum.md`、`source-registry.md`、`claim-register.seed.json`。
- 大型验证器：`toon/validate_toon_package.py`、`toon/test_validate_toon_package.py`。
- 新增 S35-S76 研究脚本与 evidence：`toon/scripts/toon_probe_*.py`、`toon/ue_scripts/toon_probe_*.py`、`toon/ue_*.schema.json`、`toon/ue_*.latest.json`。

**核心语义**

- Movie Graph/MRQ 从 layer output、callback receipt、single-graph multilayer output、reference composite、review packet、human-review request/intake，推进到 UE-internal composite output 和 production-validation blocker。
- NDC runtime 仍停留在 blocker/toolchain 路线：S58/S76 明确说明 BuildPlugin retry precondition 不满足，不能声明 runtime Data Channel receipt、visible Niagara 或 final toon quality。
- 文档中多处强调哪些证据不能升级为 production compositing quality、completed human review、visible Niagara 或 final toon quality。
- `toon/ue_scripts/*.py` 是研究包保存的 UE 执行脚本模板/探针脚本来源；实际 UE 工程中的 `UE58McpProbe/Content/Python/*.py` 已由组 2 提交，`.uasset/.umap` 已由组 3 单独提交。

**建议命令**

```bash
git add amara-research/toon/*.md
git add amara-research/toon/claim-register.seed.json
git add amara-research/toon/source-registry.md
git add amara-research/toon/validate_toon_package.py
git add amara-research/toon/test_validate_toon_package.py
git add amara-research/toon/scripts/*.py
git add amara-research/toon/ue_scripts/*.py
git add amara-research/toon/ue_*.json
git commit -m "test(research): extend toon evidence gates through S76"
```

**验证建议**

```bash
pushd amara-research
python -m pytest toon/test_validate_toon_package.py -q
python toon/validate_toon_package.py
popd
git diff --check -- amara-research/toon
```

### 5. `amara-study`：轻量知识库审计与 UE 文件名证据治理

**内容边界**

这一组是 Study 生产者包的轻量解析、审计、验收包和检索证据治理。它不应与 `amara-local` live apply 或 `amara-research/toon` 研究脚本混在一起。

**包含内容**

- 文档/handoff：`amara-study/OPUS_REVIEW_HANDOFF.md`、`amara-study/opus-review/SG1-SG9-REVIEW.md`、`amara-study/study/HANDOFF.md`、`amara-study/study/TASK-BACKLOG.md`。
- 轻量 UE 项目解析：`parse/project_files.py`、`cards/lightweight.py`、`ingest/lightweight_pipeline.py`。
- 质量审计和验收：`quality/audit.py`、`audit_evidence.py`、`optional_dependencies.py`、`acceptance_pack.py`、`video_batch_acceptance.py`。
- 检索/统计/CLI：`cli.py`、`assets/catalog_feed.py`、`store/models.py`、`store/retrieval.py`、`store/stats.py`。
- 对应测试：`study/tests/study/test_*.py`。

**核心语义**

- `.uproject` 轻量解析加入 project/plugin Content 文件名证据、Content origin/plugin summary、Config/Source `/Game`、`/Engine`、plugin mount roots 和 `/Script/Module.Symbol` 引用。
- `study audit` 增加 optional dependency import boundary、archive rollup、stale blocker freshness、combined asset catalog query consistency、typed/script-reference query vs store stats、store vs manifest origin bounds、invalid UTF-8 gate、BVSG pack/summary required refs 等门禁。
- `study acceptance-pack` 将 SG2/SG6/SG7/SG9 的证据细节直接渲染，降低 Opus 审查时只依赖 JSON 的风险。

**建议命令**

```bash
git add amara-study/OPUS_REVIEW_HANDOFF.md
git add amara-study/opus-review/SG1-SG9-REVIEW.md
git add amara-study/study/HANDOFF.md
git add amara-study/study/TASK-BACKLOG.md
git add amara-study/study/assets/catalog_feed.py
git add amara-study/study/cards/lightweight.py
git add amara-study/study/cli.py
git add amara-study/study/ingest/lightweight_pipeline.py
git add amara-study/study/parse/project_files.py
git add amara-study/study/quality
git add amara-study/study/store
git add amara-study/study/tests/study
git commit -m "test(study): harden lightweight evidence audit gates"
```

若要更精细，可把 Study 拆成两个提交：实现/测试一组，`OPUS_REVIEW_HANDOFF.md`、`SG1-SG9-REVIEW.md`、`HANDOFF.md`、`TASK-BACKLOG.md` 一组。拆分时必须确认文档里引用的能力已经在对应实现提交中存在。

### 6. 根目录原始资料：`docs/UE5.8-claude/`

**内容边界**

这是未跟踪网页快照文件包，约 17.3MB。它们是 UE5.8 MCP 研究来源的本地原始快照，不是治理代码、不是测试产物，也不是 curated note。

**处理建议**

- 默认不并入上面任何工程提交。
- 若需要纳入 Git，应单独提交，并确认版权/授权、体积和长期维护策略。
- 当前已加入项目级 `.gitignore`，默认不再悬挂在普通 `git status`。
- 若未来需要纳入 Git，应先拆成 curated note、来源登记或明确授权的原始资料提交。
- 当前 `amara-local/docs/opus-research/ue58-mcp-adaptation-notes.md` 已经提炼了可执行结论；评审可优先看 curated note。

### 7. 临时测试输出：`.tmp-pytest-audit-debug/`

**内容边界**

这是 pytest/audit 调试输出目录，不属于源码、文档证据或可复验 fixture。

**处理建议**

- 不提交。
- 当前已加入项目级 `.gitignore`，默认不再悬挂在普通 `git status`。
- 若需要清理，应在确认没有用户需要保留其中调试样本后再删除。

## 不建议的操作

- 不建议 `git add .`。
- 不建议把 `amara-local`、`amara-study`、`amara-research/toon` 三个包合成一个巨型提交；它们的评审证据、测试命令和风险面不同。
- 不建议把 `docs/UE5.8-claude/` 原始网页快照和 `amara-local/docs/opus-research/ue58-mcp-adaptation-notes.md` 的 curated note 合成一个提交；一个是原始资料，一个是工程决策摘要。
- 不建议把 UE `.uasset/.umap` 探针资产和纯文本研究 JSON/schema 脚本混成一个提交；二进制资产需要单独确认。
- 不建议提交 `.tmp-pytest-audit-debug/`。

## 验证建议

每组提交前至少运行：

```bash
git diff --check
git status --short
```

建议按内容组运行：

```bash
python -m pytest amara-local/src/amara_local/tests -q
python -m pytest amara-study/study/tests/study -q
pushd amara-research
python toon/validate_toon_package.py
python -m pytest toon/test_validate_toon_package.py -q
popd
python -m pytest -q
```

如果只提交文档分组说明，可用 `git diff --check` 和目标 Markdown 文件人工阅读作为最低验证；不要用旧文档里的历史 passed 数字替代当前 fresh run。
