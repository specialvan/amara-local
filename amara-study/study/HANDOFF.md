# HANDOFF - Study 持续学习知识引擎

> Opus / Codex 接手入口。本文按“评审先读什么、当前事实、证据在哪里、哪些事不能碰、下一步怎么推进”组织。除非要深挖实现细节，先读本文即可。

最后更新：2026-06-08
当前原则：工程/文档/资产轻量路径优先；真实视频转录、OCR、VLM 重任务仍需用户显式授权。

---

## 0. Opus 评审索引

建议按以下顺序审查本轮变更：

1. **Embedding provider 边界、观测与门禁**
   入口：`amara-study/study/cards/embeddings.py`、`amara-study/study/store/retrieval.py`、`amara-study/study/quality/acceptance_pack.py`、`amara-study/study/tests/study/test_kb_query.py`、`amara-study/study/tests/study/test_acceptance_pack.py`。
   重点：`1451c82` 让 `query_cards()` 的 embedding fallback 只消费 `vec://study/local-hash/` 前缀的卡片向量，避免未来 bge-m3 / sentence-transformers 向量被 `local_text_embedding(query)` 误比对；`49bb3cc` 让 `study kb stats` 输出 `by_embedding_ref_provider` 与 `by_persisted_embedding_ref_provider`；`70237f1` 让 `study audit` 门禁这些 provider maps；`fc6b049` 让主 `study acceptance-pack` Markdown 直接渲染 provider 覆盖。这里仍不等于语义 embedding 已替换完成。

2. **UE 资产截断采样修复**
   入口：`amara-study/study/parse/project_files.py`、`amara-study/study/tests/study/test_lightweight_project_parsers.py`。
   重点：`a88b77e` 保留 `.uproject` 的 `ue_assets_limit=200` payload 上限，但截断样本会保留每个全量 inferred asset type 的代表项，避免排序尾部的 Niagara system / map 等关键类型完全消失；这仍不读取 `.uasset/.umap` 二进制，也不替代 headless UE asset registry。

3. **LiquiGen 轻量模板候选补充**
   入口：`amara-study/study/cards/lightweight.py`、`amara-study/study/tests/study/test_lightweight_learning_cards.py`。
   重点：`e2096d4` 只把 LiquiGen 工程卡的字符串信号规则表化，并新增 `fountain` / `pipe|pipeline` 到 `fx.water_fountain` / `fx.pipe_flow` 与 `niagara.water_fountain` / `niagara.pipe_flow` 的候选映射；不要把它读成 UE 执行、Niagara 资产生成、MRQ 输出或 SG5 多模态完成。

4. **Video Phase V2 批次治理**
   入口：`amara-study/study/video/batch.py`、`amara-study/study/cli.py`、`amara-study/study/quality/video_batch_acceptance.py`、`amara-study/study/codex-review/PHASE-V2-VIDEO-BATCH-GOVERNANCE.md`。
   重点：只消费显式 pending queue；每轮 `--max-jobs` 有界；只处理本地 transcript + OCR JSON 证据；缺证据 job 写 blocker，不启动 Whisper/OCR/VLM。

5. **主验收包与审计证据收口**
   入口：`amara-study/study/quality/acceptance_pack.py`、`amara-study/study/quality/audit.py`、`amara-study/study/outputs/STUDY-acceptance-pack.md`、`amara-study/study/outputs/STUDY-audit.md`。
   重点：SG1-SG9 不伪装全绿；Moon/Ark 分源 archive summary、Video Phase V2 batch pack、SG1 queue 与 duplicate-layout 证据都纳入主验收包 evidence health。

6. **blocker 写入器去重**
   入口：`amara-study/study/ingest/blockers.py`、`amara-study/study/ingest/lightweight_pipeline.py`、`amara-study/study/watch/incremental.py`。
   重点：archive 与 incremental 共用 `write_ingest_blocker`，保留 source/kind/content_hash、per-file blocker 命名、Houdini best-effort inspection metadata。

7. **文档状态与 Opus 复审材料**
   入口：`TASK-BACKLOG.md`、`../opus-review/SG1-SG9-REVIEW.md`、本文。
   重点：SG3/SG4 deferred、SG5 not yet satisfied 是真实边界，不是遗漏；真实课程 Phase V2 复跑仍待用户授权。

本轮已按内容拆分提交：

| Commit | 内容 |
| --- | --- |
| `2ef48c9` | `test(study): 门禁队列与盘点摘要一致性` |
| `8be8588` | `test(study): 在验收包呈现期望证据门禁` |
| `43db83e` | `test(study): 在验收包呈现队列审计细节` |
| `7b9c70c` | `test(study): 门禁轻量队列结构完整性` |
| `749dda7` | `test(study): 门禁轻量队列排除重媒体` |
| `a9ffbe1` | `fix(study): 允许队列证据使用JSON数组` |
| `dd0110f` | `fix(study): 同步SG1队列审计期望证据` |
| `78583bf` | `feat(study): 收口SG1验收包证据加载` |
| `fc6b049` | `test(study): 在验收包呈现向量来源覆盖` |
| `70237f1` | `test(study): 门禁向量来源统计证据` |
| `49bb3cc` | `feat(study): 统计卡片向量来源分布` |
| `1451c82` | `fix(study): 避免混用非本地向量检索兜底` |
| `b1f6b20` | `docs(study): 固化Opus交接提交索引` |
| `a88b77e` | `fix(study): 保留UE资产截断样本稀有类型` |
| `68a7284` | `docs(study): 同步UE资产采样修复评审材料` |
| `e2096d4` | `fix(study): 扩展LiquiGen轻量模板推断` |
| `9e4ebd1` | `docs(study): 整理LiquiGen模板推断评审交接` |
| `82db31d` | `docs(study): 同步LiquiGen模板推断评审材料` |
| `ea8aeaf` | `feat(study): 增强轻量工程资产细节与 KB 观测` |
| `56f5b93` | `test(study): 加强审计与验收包证据门禁` |
| `0327512` | `fix(study): 补齐轻量解包与多语免责声明过滤` |
| `db8854c` | `docs(study): 整理 Opus 评审交接材料` |
| `3e9ad6c` | `fix(study): 拆分 Houdini 可用性与轻量置信度` |
| `c71bc14` | `docs(opus): 梳理根级评审入口与提交边界` |
| `d40cbc5` | `docs(amara_local): 更新 Opus 评审交接状态` |
| `654f052` | `docs(opus): 同步验收包命令与验证快照` |
| `6ff42bc` | `feat(study): 增加视频 Phase V2 批次治理` |
| `4686891` | `test(study): 扩充主验收包与审计证据覆盖` |
| `861c545` | `refactor(study): 统一轻量 ingest blocker 写入` |
| `0fcc37d` | `feat(amara): 增加 V1 验收包生成命令` |
| `881ca9c` | `docs(study): 梳理 Opus 评审 handoff` |
| `77a6bfa` | `test(amara): 规范验收包测试文件命名` |

---

## 1. 当前结论

本工程把用户本地几百 GB 教学/工程/资产资料转成 `amara_local` 可检索、可执行、可复利的知识。当前最稳的价值路径仍是：**优先解析工程文件和已有文本层证据，不逆向真实长视频**。

当前已建立：

- 六源轻量盘点、队列、解包、文档/工程轻量解析。
- RedefineFX / Moon / Ark / G 盘工程包轻量学习证据。
- TechniqueCard 本地 SQLite store、local-hash embedding、KB query；embedding fallback 只对 `vec://study/local-hash/` 卡片向量启用，避免 provider 混用。
- `study kb stats` store 观测命令，可统计卡片来源、置信度、review、tool/template、typed `asset_details` source/type、embedding ref/provider 覆盖与反馈复利信号。
- LiquiGen 工程卡轻量模板候选已覆盖 water attack、portal、bubble、gravity、boat/wake、fountain、pipe/pipeline 等本地字符串信号；新增喷泉/管道覆盖只产 `maps_to_templates` 候选，不执行 UE 或生成 Niagara 资产。
- `.uproject` Content 资产 payload 截断仍受 200 条上限约束，但采样策略已从纯排序前缀改为 `sorted_prefix_with_type_representatives`，保留全量 inferred asset type 的代表项并继续输出 `ue_assets_count` / `ue_assets_truncated` / `ue_asset_type_summary`。
- 文本层 PDF 若含参数表/参数值行，可升为 `executable_confidence="mid"`；普通轻量文档仍保持低置信度。
- `.uproject` 本地轻量解析已从 redacted Config `.ini` 条目与 C++ 源码文本提取 `/Game/...` 资产引用；Config 引用逐条带 `inferred_type`，源码 metadata 保留兼容的 `asset_references` 字符串列表并新增 `asset_reference_details[]` typed payload；同时生成 `config_asset_type_summary` / `source_asset_type_summary`，并把这些 references/types 并入工程卡 `assets`、searchable `asset_details`、tags 与 template candidates，作为 headless UE 不可用时的 asset registry 替代证据之一。
- 小行星与全源 asset catalog，供 `amara_local` 只读消费。
- Phase V1 授权片段/fixture 的字幕 + OCR + 时间线 + 视频卡 + feedback + acceptance pack 闭环。
- Phase V2 批次计划、批次处理、批次验收包：只处理显式证据，不触发重任务。
- `study audit` 与 `study acceptance-pack` 可重复生成质量/IP/验收证据。

当前仍未声称完成：

- 真实课程视频转录（SG3）仍 deferred。
- 真实课程帧 OCR（SG4）仍 deferred。
- narration + OCR + VLM 时间对齐的完整多模态卡（SG5）仍 not yet satisfied。
- bge-m3 / sentence-transformers 等语义 embedding 替换仍待本地模型与向量 provider 接入；当前只收窄了 `local-hash` fallback 的 provider 边界。
- Houdini `.hip` 可信节点图导出仍待 hython/hou；无 hython 时的低置信度 best-effort 已能识别 whole-file gzip 与 embedded gzip member，并抽取文本 token，且 parser metadata 已显式区分 `hython_status`、`trusted_node_graph_available` 与 `best_effort_confidence`。
- UE asset registry / Niagara / 材质深度导出仍待 headless UE 或 MCP live 能力。

---

## 2. 验证快照

最近一次本地验证结果：

| 范围 | 结果 |
| --- | --- |
| Full repo default pytest | `504 passed` |
| `amara-study/study/tests/study` | `160 passed` |
| Expanded coverage scope | historical snapshot: `281 passed`, total coverage `91%` |
| Video focused + subtitle reuse | `26 passed` |
| `study audit` | `pass` |
| `study acceptance-pack` | `evidence_issues=[]` |
| `git diff --check` | clean |

关键命令：

> 以下命令默认从仓库根目录 `D:\workspace\ue5-niagara` 执行；若当前目录是 `amara-study/`，`audit` / `acceptance-pack` 使用 `--project-root ..`。

```powershell
python -m pytest -q
python -m pytest amara-study\study\tests\study -q
$files = @(Get-ChildItem amara-study\study\tests\study -Filter test_video_*.py | ForEach-Object { $_.FullName }); $files += (Resolve-Path amara-study\study\tests\study\test_subtitle_reuse.py).Path; python -m pytest @files -q
coverage erase; coverage run --source=study,amara_local --omit="amara-study/study/tests/*,amara-local/src/amara_local/tests/*,tests/*" -m pytest tests amara-study\study\tests amara-local\src\amara_local\tests -q; coverage report -m
python -m study.cli audit --project-root . --output amara-study\study\outputs\STUDY-audit.json --markdown-output amara-study\study\outputs\STUDY-audit.md --json
python -m study.cli acceptance-pack --project-root . --output amara-study\study\outputs\STUDY-acceptance-pack.md --pytest-result "160 passed" --coverage-result "full repo pytest: 504 passed; study package pytest: 160 passed" --json
```

---

## 3. 证据地图

轻量全局证据：

- `amara-study/study/outputs/lightweight/all_sources_summary.json`：六源 1,109 文件轻量盘点。
- `amara-study/study/outputs/lightweight/all_sources_queue.json`：117 个轻量队列项；视频/音频默认不入队。
- `amara-study/study/outputs/lightweight/houdini_duplicate_layout_report.json`：Houdini duplicate layout 证据。
- `amara-study/study/outputs/lightweight/all_sources_archive_reports/summary.json`：34 archives，22 done，12 blocked，7 cards，198 assets。
- `amara-study/study/outputs/lightweight/redefinefx_archive_reports/summary.json`：RedefineFX 7/7 done，5 cards，3 assets。
- `amara-study/study/outputs/lightweight/moon_archive_reports/summary.json`：Moon 8/11 done，3 blocked，2 cards，24 assets。
- `amara-study/study/outputs/lightweight/ark_archive_reports/summary.json`：Ark 4/13 done，9 blocked，0 cards，28 assets。

KB / asset / amara_local 证据：

- `amara-study/study/outputs/lightweight/amara_local_integration_evidence.json`：`Water Attack` 可从 amara_local 只读查到 Study 技法卡。
- `amara-study/study/outputs/lightweight/amara_local_all_sources_asset_query.json`：小行星 + 全源 asset catalog 合并查询证据。
- `amara-study/study/outputs/lightweight/g_liquigen_azielarts_payload_query.json`：UE 工程卡 payload 查询，敏感值 redacted。
- `amara-study/study/outputs/lightweight/redefinefx_template_query_water_attack.json`：LiquiGen 水攻击卡映射 `niagara.water_attack`。
- `amara-study/study/outputs/lightweight/ark_pdf_template_query_vat_houdini.json`：Ark 文本层 PDF 命中 Houdini VAT 模板候选。
- `study kb stats --store-db <study.sqlite> --output <stats.json> --json`：无需 ad hoc SQL，直接查看并写出 store 卡片分布、typed `asset_details` source/type 覆盖、embedding ref/provider 覆盖与 feedback 聚合；真实证据 `amara-study/study/outputs/lightweight/store_stats_summary.json` 当前为 `asset_details_total=201`、`by_asset_detail_source={content: 200, config: 1}`、`by_embedding_ref_provider={local-hash: 12}`，并记录 asset/audio/blueprint/map/material/material_function/material_instance/pcg_graph/static_mesh/texture inferred type 分布；新字段 `by_embedding_ref_provider` / `by_persisted_embedding_ref_provider` 用于观察 local-hash 与后续语义 provider 迁移覆盖，且 `study audit` 的 `store_stats_observability_payload` 会要求这些字段存在并与 embedding totals 对齐；测试覆盖位于 `study/tests/study/test_kb_query.py` 和 `study/tests/study/test_quality_audit.py`。
- `study kb query --output --asset-details-limit <N> --payload-field asset_details --asset-detail-source <source> --asset-detail-type <type>`：生成紧凑 typed asset payload 证据；真实 `typed_asset_details_query.json` 为 `config entries` 命中 `project/AzielArts_Material/be4b24c519e3`，返回 Config `EditorStartupMap` 的 1/1 filtered-from-201 map reference，且 `asset_details_truncated=false`。
- `study kb query --include-payload`：工程卡 payload 现在返回 searchable `asset_details`，把 Content、Config、源码 `/Game/...` 引用的 `reference`、`source`、`inferred_type` 和上下文 file/section/key 暴露给 amara_local 等只读消费者，同时保留原 `assets` 字符串列表兼容性。

质量 / 验收证据：

- `amara-study/study/outputs/STUDY-audit.json` / `.md`：local-first、外部 API/VLM 关闭、runtime 路径、gitignore、source dirs、blocker 完整性、sensitive evidence redaction、expected evidence（含 JSON array 结构的 `all_sources_queue.json` 与 SG1 duplicate-layout；普通 JSON evidence 仍要求 object）；并校验 `all_sources_queue_lightweight_scope`（默认轻量队列不得含 video/audio）、`all_sources_queue_integrity`（item_id/kind/content_hash、item_id 唯一性与轻量 kind 白名单）、`all_sources_queue_summary_consistent`（queue 计数不超过 all-source summary）、incremental pair、store refresh/store stats（含 embedding provider maps）、typed asset query compactness、Video V2 batch summary consistency 与 BVSG pack/summary cross-artifact completeness。
- `amara-study/study/outputs/STUDY-acceptance-pack.md`：主 SG1-SG9 验收包；SG1 evidence health 直接加载 `all_sources_queue.json` 与 `houdini_duplicate_layout_report.json` 并渲染队列 kind 覆盖、queue scope/integrity/summary consistency 审计详情、重复布局计数/字节/evidence_level；SG9 也直接列出 queue scope/integrity/summary consistency 与 expected evidence health，SG3/SG4 deferred，SG5 not yet satisfied，并在 SG5 evidence 中渲染 embedding provider coverage，便于复核 local-hash 与后续语义 provider 迁移边界。
- `amara-study/study/outputs/video/VIDEO-V1-acceptance-pack.md`：Phase V1 fixture/授权片段闭环验收。
- `amara-study/study/outputs/video/VIDEO-V2-batch-acceptance-pack.md`：Phase V2 batch BVSG1-BVSG7 验收；done card 与 blocked blocker 都有证据。

blocker 证据：

- `amara-study/study/outputs/blockers/`：21 份 blocker report，均应含 source/kind/content_hash/reason。
- `amara-study/study/ingest/blockers.py`：archive 与 incremental 共享 blocker writer，避免证据字段分叉。

---

## 4. 源资料与红线

源资料只读，不修改 `E:\` / `G:\`：

| 路径 | 内容 | 当前策略 |
| --- | --- | --- |
| `E:\panbaidu\RedefineFX LiquiGen工程` | 7 个工程 zip | 已轻量处理完成 |
| `E:\panbaidu\月神三彩世界` | 攻击动效视频 + 工程包 | 只处理工程包/文本证据，视频待授权 |
| `E:\panbaidu\韩国方舟第九期` | 视频 + 工程 + PDF/字幕线索 | PDF 文本层已处理，视频待授权 |
| `G:\LiquiGen实时流体&UE5` | UE 工程/视频 | `.uproject` 轻量解析已验证；已覆盖 Config `/Game/...` 资产引用、工程根与插件 `Plugins/**/Source` 的规则/源码文本信号，视频待授权 |
| `E:\panbaidu\Houdini more特效第五期` | Houdini 视频目录 | duplicate layout 已记录，视频待授权 |
| `E:\panbaidu\小行星资产` | tif/obj/fbx asset pack | 已编目为 amara_local 共享资产目录 |

硬红线：

- 本地优先；IP 不外发。
- 不在未授权情况下启动 Whisper、OCR、VLM 或真实长视频处理。
- 扫描件/不可读 PDF 只写 blocker，不启动 OCR。
- Houdini 无 hython 时不伪造节点图；只写 blocker + low-confidence best-effort metadata。
- `.hip/.hiplc/.hda` whole-file gzip 与 embedded gzip member 解码只作为 best-effort evidence，不提升 `status` 或 `inspection_confidence`。
- 失败写 blocker，不伪造 TechniqueCard。
- runtime/IP 输出留在 `amara-study/study/work`、`amara-study/study/store`、`amara-study/study/outputs` 等 gitignore 路径。

---

## 5. Phase V2 视频批次现状

已新增命令：

```powershell
python -m study.cli video batch-plan --manifest <manifest.json> --queue-output <jobs.json> --summary-output <summary.json> --max-video-minutes 15 --max-total-minutes 60 --json
python -m study.cli video batch-process --queue-json <jobs.json> --summary-output <process_summary.json> --summaries-dir <job_summaries> --store-db <study.sqlite> --blockers-dir <blockers> --max-jobs 1 --json
python -m study.cli video batch-acceptance-pack --summary <process_summary.json> --queue-json <processed_jobs.json> --output <VIDEO-V2-batch-acceptance-pack.md> --store-db <study.sqlite> --json
```

治理约束：

- `batch-plan` 只计划，不处理。
- `batch-process` 只消费 pending jobs，且受 `--max-jobs` 限制。
- job 必须显式携带本地 transcript 和 OCR JSON 路径。
- 缺 transcript/OCR、路径不存在、或未产出 narration+OCR aligned card，都写 blocker。
- 不使用 Whisper fallback，不采真实帧，不调用 VLM。
- aggregate summary 会统计 done/blocked/pending 和成本字段：video_minutes、frames_sampled、ocr_entries、vlm_calls。

真实课程复跑条件：

- 用户明确授权具体课程/片段。
- 小 manifest 明确 source、time_range、topic、transcript、ocr_json。
- 继续保持缺证据 job blocker 化，而不是补跑重任务。

---

## 6. Opus 重点审查点

建议 Opus 重点看这些问题：

- `study video batch-process` 是否在所有缺证据路径都保持 blocker-only，不触发重任务。
- `VIDEO-V2-batch-acceptance-pack.md` 的 BVSG1-BVSG7 是否覆盖 queue、summary、store card、blocker report 与 `vlm_calls=0`。
- 主 `acceptance-pack` 是否诚实区分 SG3/SG4 deferred、SG5 not yet satisfied，并直接呈现 SG1 queue/duplicate-layout evidence 与 embedding provider coverage。
- `study audit` 的 expected evidence 是否不会循环依赖自身，能捕获 missing/empty/invalid evidence；主验收包 SG9 是否直接呈现 expected evidence health；并能门禁默认轻量 queue 不含 video/audio。
- 共享 `write_ingest_blocker` 是否保持 archive per-file blocker 命名和 Houdini inspection metadata。
- 文档中任何 “pass” 是否都有可复跑命令或 JSON/Markdown evidence 支撑。

---

## 7. 下一步

无需用户授权即可继续的工作：

- 继续轻量扩大 Moon / Ark / G 盘工程包 coverage。
- 继续提高 `.uproject` 本地轻量解析的 asset registry 替代证据与真实工程 coverage；Config `/Game/...` 资产引用、插件 `Plugins/**/Source` 规则/源码文本扫描已补齐，仍不执行 C#、UE 或资产二进制读取。
- 继续清理 Opus P1/P2 代码质量项；Houdini best-effort confidence 与 hython availability 已在 parser metadata 和 acceptance-pack summary 中拆分，whole-file/embedded gzip best-effort、`study kb stats` 与 PDF 参数表 mid-confidence 规则已补齐，后续可继续关注真实 hython/headless UE 能力补齐。
- 如需扩大 Houdini 轻量路径，可复跑真实 `.hip/.hiplc/.hda` archive evidence，让新 gzip best-effort 字段进入 blocker/inspection 输出。

需要用户显式授权后才能做的工作：

- 对真实课程 5-15 分钟片段跑 Phase V1 视频闭环。
- 对真实课程小 manifest 跑 Phase V2 batch-plan/process/acceptance-pack。
- 启动任何 Whisper 转录、OCR、VLM 或真实视频帧采样重任务。

---

## 8. 外部消费者

`amara_local` 是消费者，只读本工程产出的 `amara-study/study/store/` 与 asset catalog；本工程是生产者。两边可并行推进，Study store 未就绪时 amara_local 可用 fixture，不互相阻塞。

---

## 9. 记忆与导航

优先阅读：

- `PRD.md`
- `TASK-BACKLOG.md`
- `../opus-review/SG1-SG9-REVIEW.md`
- `codex-review/PHASE-V2-VIDEO-BATCH-GOVERNANCE.md`
- `amara-study/study/outputs/STUDY-acceptance-pack.md`
- `amara-study/study/outputs/STUDY-audit.md`

历史记忆位置：

- `.claude/projects/.../memory/study-knowledge-engine`
- `.claude/projects/.../memory/amara-local-replacement`
