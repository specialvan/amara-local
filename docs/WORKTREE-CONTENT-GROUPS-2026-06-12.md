# 2026-06-12 工作树内容分组与 Git 边界

本文用于把当前未提交工作树按内容拆开审阅、验证和提交。它不是完成证明；提交前仍以当前命令输出和测试结果为准。本文计数来自 2026-06-12 对仓库根目录 `D:\workspace\ue5-niagara` 的 fresh `git status --short --untracked-files=all` 与 `git ls-files --modified --others --exclude-standard` 盘点。

## 当前总览

当前普通 Git 视图下共有 211 个可见变更项，横跨三个 Amara 包、UE 探针工程和根级文档/忽略规则：

| 范围 | 当前状态 | 处理原则 |
| --- | --- | --- |
| `amara-local/` | 32 个变更项：UE5.8 MCP 后端、readiness、AssetPrimitive 治理、执行/CLI/测试、Opus 文档 | 单独提交，不与 Study 或 Research 混合；若要拆 AssetPrimitive 与 scene iteration，必须按 hunk 拆 |
| `amara-research/toon/` | 135 个变更项：toon 研究文档、validator、probe scripts、UE-side script templates、latest/schema evidence | 作为文本化研究证据提交，不与 UE 工程源码或 `.uasset/.umap` 混合 |
| `amara-research/UE58McpProbe/` | 17 个变更项：10 个 UE Python/C++/config 源码项、7 个小型 UE 探针资产 | UE helper 源码先于 toon validator 提交；二进制资产单独确认 |
| `amara-study/` | 24 个变更项：Study 文档、审计/验收、UE 轻量解析、卡片/store/query、测试 | 可拆成 Study 功能门禁、Study 文档同步两组提交 |
| `.gitattributes` / `.gitignore` / `docs/` | 4 个变更项：git 分组说明、忽略规则、UE helper 文本换行固定与 UE 资产 binary 属性 | 先提交为仓库治理文档 |
| `.tmp-pytest-audit-debug/` | 测试运行临时目录 | 忽略，不提交 |
| `docs/UE5.8-claude/` | 原始网页快照和网页资源包 | 忽略；若需要引用，只提交人工整理后的摘要/来源登记 |

## 不纳入 Git 的内容

- `.tmp-pytest-audit-debug/` 是 pytest/debug 运行产物，不应进入任何功能提交。
- `docs/UE5.8-claude/` 是原始下载网页包，包含 HTML、CSS、JS、图片/资源文件；当前只作为本地阅读材料，不作为可审计工程成果提交。
- `amara-study/study/work/`、`amara-study/study/store/*.sqlite`、`outputs/` 等仍按既有 `.gitignore` 保持本地运行/IP 输出。
- 不使用 `git add .`。本轮变更同时包含工程代码、研究证据、UE 二进制资产、原始网页快照和测试临时输出，必须按内容 staging。

## 建议提交组 1：仓库治理与本轮分组说明

目的：先清理 Git 视图，让后续按内容提交时不被运行产物和原始网页快照污染。

建议纳入：

```powershell
git add .gitattributes .gitignore docs/WORKTREE-CONTENT-GROUPS-2026-06-12.md docs/2026-06-12-worktree-git-content-groups.md
```

提交信息建议：

```text
docs(repo): 记录当前工作树内容分组
```

验证：

```powershell
git status --short --ignored .tmp-pytest-audit-debug docs/UE5.8-claude
git diff --check -- .gitattributes .gitignore docs/WORKTREE-CONTENT-GROUPS-2026-06-12.md docs/2026-06-12-worktree-git-content-groups.md
```

## 建议提交组 2：amara-local UE5.8 MCP 后端与 Toon 治理

目的：把本地执行包的 UE5.8 MCP schema-shape、backend routing/readiness、AssetPrimitive governance 和执行桥变更单独提交。

主要内容：

- UE5.8 适配文档和 Opus review/handoff 材料。
- `src/amara_local/backends/*`、`mcp_client.py`、`driver.py`、`orchestrate/planner.py`、`cli.py`、`config.py` 的 UE5.8/MCP 执行与 preflight 变更。
- `src/amara_local/assets/primitives.py` 与 `test_asset_primitives.py` 的 Toon AssetPrimitive 治理。
- readiness pack、backend inventory/router/risk registry、driver、planner、CLI 等回归测试。

建议纳入：

```powershell
git add `
  amara-local/README.md `
  amara-local/OPUS_REVIEW_HANDOFF.md `
  amara-local/docs/opus-research/README.md `
  amara-local/docs/opus-research/ue58-mcp-adaptation-notes.md `
  amara-local/opus-review/2026-06-06-opus-review-index.md `
  amara-local/opus-review/2026-06-06-v2-r2-community-preflight.md `
  amara-local/opus-review/2026-06-06-v2-r3-readiness-pack.md `
  amara-local/opus-review/2026-06-10-toon-asset-primitive-governance.md `
  amara-local/opus-review/2026-06-10-ue58-mcp-scene-iteration-alignment.md `
  amara-local/src/amara_local
```

提交信息建议：

```text
feat(local): govern UE5.8 toon scene iteration
```

如果必须拆成两组提交，建议只在熟悉变更语义后用 `git add -p` 拆分：

```text
feat(local): 增加toon资产primitive治理
feat(local): 增强UE58 MCP场景迭代治理
```

不要仅按文件强拆，因为 `acceptance.py`、`driver.py`、`planner.py`、`cli.py`、`official_ue58.py` 等文件同时承载多个语义。

验证：

```powershell
python -m pytest amara-local\src\amara_local\tests -q
git diff --check -- amara-local
```

## 建议提交组 3：UE58McpProbe 探针工程代码与插件配置

目的：先提交 UE 工程侧的 executor、runtime init、插件 C++ helper 和插件过滤配置。toon validator 的 `REQUIRED_FILES` 会检查这些路径；若要求每个 commit 可独立验证，本组必须先于 toon research validator 提交。

建议纳入：

- `amara-research/UE58McpProbe/Content/Python/init_unreal.py`
- `amara-research/UE58McpProbe/Content/Python/AmaraToonS*.py`
- `amara-research/UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Config/FilterPlugin.ini`
- `amara-research/UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/AmaraToonNiagaraAuthoring/**`

提交信息建议：

```text
test(research): add UE58 toon probe helper
```

验证：

```powershell
git diff --check -- amara-research\UE58McpProbe\Content\Python amara-research\UE58McpProbe\Plugins\AmaraToonNiagaraAuthoring
Push-Location amara-research
python -m pytest toon\test_validate_toon_package.py -q
Pop-Location
```

## 建议提交组 4：UE58McpProbe 探针二进制资产

目的：把 7 个 `.uasset/.umap` 探针资产作为独立资产提交，避免和 Python/Markdown/JSON 证据或 C++ helper 混在一起。toon research validator 会检查 S48/S60 graph asset presence；若要求 research commit 可独立验证，本组必须先于 toon research evidence 提交。

建议纳入：

- `amara-research/UE58McpProbe/Content/Amara/Toon/Preview/LV_FlipbookAtlas*LayerMRQProbe.umap`
- `amara-research/UE58McpProbe/Content/Amara/Toon/Render/MRG_S*.uasset`
- `amara-research/UE58McpProbe/Content/Amara/Toon/Sequencer/LS_S34_*LayerMRQProbe.uasset`

提交信息建议：

```text
assets(research): add UE58 toon probe assets
```

验证：

```powershell
git status --short -- amara-research\UE58McpProbe\Content\Amara\Toon
git diff --check -- amara-research\UE58McpProbe\Content\Amara\Toon
```

UE 二进制资产无法由 `git diff` 语义审查；必须依赖对应 latest JSON、validator、UE 本地 probe 结果和人工命名/路径核对。若团队不希望提交 `.uasset/.umap`，则不要把本组并入源码提交，另行留存或走资产仓库策略。

## 建议提交组 5：toon research 文本证据、validator 与 probe scripts

目的：把研究包的证据合同、validator、probe scripts、latest/schema JSON 作为研究可复验材料提交，和 UE probe 工程源码、UE 二进制资产分开。本组在 UE helper 与 UE graph assets 之后提交，保证 `python toon\validate_toon_package.py` 在该提交自身可通过。

建议纳入：

- `amara-research/toon/*.md`
- `amara-research/toon/source-registry.md`
- `amara-research/toon/claim-register.seed.json`
- `amara-research/toon/validate_toon_package.py`
- `amara-research/toon/test_validate_toon_package.py`
- `amara-research/toon/scripts/*.py`
- `amara-research/toon/ue_scripts/*.py`
- `amara-research/toon/*.schema.json`
- `amara-research/toon/*.latest.json`

核心边界：

- 这一组可以声明 S34-S76 研究证据链、MRG/MRQ probe contract、NDC blocker/toolchain 证据和 validator 门禁。
- 不能把它升级成 final toon quality、visible Niagara、completed human review 或 runtime Data Channel receipt。
- `toon/ue_scripts/*.py` 是研究包保存的 UE 执行脚本模板/探针脚本来源；实际 UE 工程中的 `UE58McpProbe/Content/Python/*.py` 已由组 3 提交，`.uasset/.umap` 已由组 4 单独提交。

提交信息建议：

```text
test(research): extend toon evidence gates through S76
```

验证：

```powershell
Push-Location amara-research
python -m pytest toon\test_validate_toon_package.py -q
python toon\validate_toon_package.py
Pop-Location
git diff --check -- amara-research\toon
```

## 建议提交组 6：Study 轻量知识边界与验收门禁

目的：把 `amara-study` 的实现变更作为一组 Study producer 能力提交，重点是可复验证据而不是 UE 执行。

主要内容：

- `.uproject` 轻量解析增强：项目/插件 Content origin、full-count type/origin maps、UE 前缀推断、`/Game`/`/Engine`/插件 mount asset reference、`/Script/Module.Symbol` script reference。
- TechniqueCard 增强：project/plugin `asset_details`、`script_reference_details`、LiquiGen fountain/pipe 候选、local-hash embedding provider 边界。
- Store/query 观测增强：`by_embedding_ref_provider`、`by_persisted_embedding_ref_provider`、typed asset query content-source/plugin-name filters、script-reference compact payload。
- Audit/acceptance 增强：required audit evidence refs、optional dependency AST boundary、queue/archive/catalog/query/store/BVSG cross-artifact gates、invalid UTF-8 strict failure、Evidence Health detail 保留。
- Video V2 batch acceptance：只校验显式 transcript/OCR evidence 和 blocker，不启动 Whisper/OCR/VLM。

建议纳入：

```powershell
git add `
  amara-study/study/assets/catalog_feed.py `
  amara-study/study/cards/lightweight.py `
  amara-study/study/cli.py `
  amara-study/study/ingest/lightweight_pipeline.py `
  amara-study/study/parse/project_files.py `
  amara-study/study/quality/audit.py `
  amara-study/study/quality/audit_evidence.py `
  amara-study/study/quality/acceptance_pack.py `
  amara-study/study/quality/optional_dependencies.py `
  amara-study/study/quality/video_batch_acceptance.py `
  amara-study/study/store/models.py `
  amara-study/study/store/retrieval.py `
  amara-study/study/store/stats.py `
  amara-study/study/tests/study/test_acceptance_pack.py `
  amara-study/study/tests/study/test_kb_query.py `
  amara-study/study/tests/study/test_lightweight_archive_pipeline.py `
  amara-study/study/tests/study/test_lightweight_learning_cards.py `
  amara-study/study/tests/study/test_lightweight_project_parsers.py `
  amara-study/study/tests/study/test_quality_audit.py `
  amara-study/study/tests/study/test_video_acceptance.py
```

提交信息建议：

```text
feat(study): 强化轻量知识证据与验收门禁
```

验证：

```powershell
python -m pytest amara-study\study\tests\study -q
python -m study.cli audit --project-root . --json
python -m study.cli acceptance-pack --project-root . --output amara-study\study\outputs\STUDY-acceptance-pack.md --pytest-result "<当前 Study 测试结果>" --coverage-result "<当前覆盖/全仓测试摘要>" --json
git diff --check -- amara-study
```

## 建议提交组 7：Study 文档和 Opus 复审材料

目的：把实现边界、验证快照、not-yet-claimed 范围同步到交接文档，避免 reviewer 把轻量证据误读成真实视频/OCR/VLM/UE asset registry 完成。

建议纳入：

```powershell
git add `
  amara-study/OPUS_REVIEW_HANDOFF.md `
  amara-study/opus-review/SG1-SG9-REVIEW.md `
  amara-study/study/HANDOFF.md `
  amara-study/study/TASK-BACKLOG.md
```

文档必须保持的边界：

- SG3/SG4 仍是 deferred。
- SG5 完整 narration + OCR + VLM 时间对齐卡仍是 not yet satisfied。
- `local-hash` 是占位 embedding provider，不等于 bge-m3/sentence-transformers 已接入。
- `.uasset/.umap` 仅 filename-only，不读取 UE 二进制，不声称 headless UE asset registry。
- `amara-study` 是 producer，不执行 UE 编辑。

提交信息建议：

```text
docs(study): 同步轻量证据与Opus复审边界
```

## 提交前总验证顺序

建议在所有分组都 staging 前先跑：

```powershell
git diff --check
python -m pytest amara-study\study\tests\study -q
python -m pytest amara-local\src\amara_local\tests -q
Push-Location amara-research
python -m pytest toon\test_validate_toon_package.py -q
python toon\validate_toon_package.py
Pop-Location
python -m pytest -q
```

如果全仓测试耗时过长，至少保留前三个包级验证、toon validator 和 `git diff --check` 结果，并在提交说明里明确未跑全仓测试。
