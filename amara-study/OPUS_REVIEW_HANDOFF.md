# HANDOFF - amara-study

`amara-study` is the Amara extension knowledge base package.

## Scope

- Owns the `study` Python package under `study/`.
- Owns Study PRD, backlog, implementation notes, tests, and runtime path policy.
- Owns Study-specific Opus review evidence under `opus-review/`.
- Produces local store/catalog outputs for `amara-local` read-only consumption.

## Read Order

1. `study/HANDOFF.md`
2. `study/PRD.md`
3. `study/TASK-BACKLOG.md`
4. `opus-review/SG1-SG9-REVIEW.md`

## 2026-06-08 Opus Review Delta

- Latest Study-focused commits prepared for Opus:
  - `2ef48c9 test(study): 门禁队列与盘点摘要一致性`
  - `8be8588 test(study): 在验收包呈现期望证据门禁`
  - `43db83e test(study): 在验收包呈现队列审计细节`
  - `7b9c70c test(study): 门禁轻量队列结构完整性`
  - `749dda7 test(study): 门禁轻量队列排除重媒体`
  - `a9ffbe1 fix(study): 允许队列证据使用JSON数组`
  - `dd0110f fix(study): 同步SG1队列审计期望证据`
  - `78583bf feat(study): 收口SG1验收包证据加载`
  - `fc6b049 test(study): 在验收包呈现向量来源覆盖`
  - `e2096d4 fix(study): 扩展LiquiGen轻量模板推断`
  - `9e4ebd1 docs(study): 整理LiquiGen模板推断评审交接`
  - `82db31d docs(study): 同步LiquiGen模板推断评审材料`
  - `a88b77e fix(study): 保留UE资产截断样本稀有类型`
  - `68a7284 docs(study): 同步UE资产采样修复评审材料`
  - `b1f6b20 docs(study): 固化Opus交接提交索引`
  - `1451c82 fix(study): 避免混用非本地向量检索兜底`
  - `49bb3cc feat(study): 统计卡片向量来源分布`
  - `70237f1 test(study): 门禁向量来源统计证据`
- `e2096d4` centralizes LiquiGen project-card inference into rule tables and adds lightweight template candidates for fountain and pipe/pipeline signals.
- New regression coverage: `test_build_project_card_infers_liquigen_fountain_and_pipe_templates` verifies a local `44_Fountain_Pipeline.liquigen` sample maps to `fx.water_fountain` / `fx.pipe_flow` and `niagara.water_fountain` / `niagara.pipe_flow`.
- Boundary for Opus: this is still Study lightweight template-candidate inference. It does not claim UE execution, Niagara asset generation, MRQ output, video transcription, OCR/VLM, or SG5 multimodal completion.
- `a88b77e` keeps the `ue_assets_limit=200` payload cap, but changes truncated `.uproject` Content sampling to `sorted_prefix_with_type_representatives`, so a large sorted prefix cannot completely hide rare inferred asset types such as tail-position Niagara systems or maps.
- `1451c82` tightens local vector fallback boundaries: `query_cards()` now only applies `local_text_embedding(query)` similarity to cards whose `embedding_ref` starts with `vec://study/local-hash/`, so future bge-m3/sentence-transformers vectors will not be accidentally compared with the placeholder hash query vector. Regression coverage: `test_query_cards_skips_non_local_hash_vectors_for_local_embedding_fallback`.
- `49bb3cc` extends `study kb stats` / `study.store.stats.summarize_store()` with `by_embedding_ref_provider` and `by_persisted_embedding_ref_provider`, making local-hash versus future bge-m3/sentence-transformers coverage observable without ad hoc SQL.
- `70237f1` moves those provider stats from optional observability into audit evidence gates: `store_stats_observability_payload` now requires and total-checks both provider maps.
- `fc6b049` renders the same provider distribution in the main `study acceptance-pack` Markdown, so Opus can review local-hash versus future semantic-provider coverage directly from the handoff pack.
- `78583bf` closes another acceptance-pack evidence gap: SG1 now loads `all_sources_queue.json` and `houdini_duplicate_layout_report.json` as required evidence, reports missing queue evidence, and renders queue kind coverage plus duplicate-layout counts/bytes/evidence level.
- `dd0110f` keeps audit and acceptance-pack evidence contracts aligned by adding `all_sources_queue.json` to the default `study audit` expected evidence list.
- `a9ffbe1` teaches `study audit` that the queue evidence root is a JSON array, while other JSON evidence remains object-gated.
- `749dda7` adds an `all_sources_queue_lightweight_scope` audit gate so the default lightweight queue fails if `video` or `audio` heavy-media items enter the queue.
- `7b9c70c` adds an `all_sources_queue_integrity` audit gate so the default lightweight queue fails on malformed items, duplicate `item_id`, missing `content_hash`, or unsupported lightweight `kind`.
- `43db83e` renders both queue audit details directly in the main `study acceptance-pack` SG1 and SG9 sections, so Opus can review the queue boundary without opening `STUDY-audit.json`.
- `8be8588` renders `expected_evidence_present` directly in the main `study acceptance-pack` SG9 section, so the 25-artifact evidence gate is visible in the handoff pack.
- `2ef48c9` adds `all_sources_queue_summary_consistent`, checking that queue item counts and kinds do not exceed the all-source inventory summary, and renders that detail in SG1 and SG9.
- Boundary for Opus: this does not claim semantic embedding replacement is complete; it only prevents provider-mismatched fallback while the explicit `local-hash` placeholder remains in use.

## 2026-06-07 Opus Review Delta

- Latest Study-focused commits prepared for Opus:
  - `ea8aeaf feat(study): 增强轻量工程资产细节与 KB 观测`
  - `56f5b93 test(study): 加强审计与验收包证据门禁`
  - `0327512 fix(study): 补齐轻量解包与多语免责声明过滤`
  - `db8854c docs(study): 整理 Opus 评审交接材料`
  - `728273a fix(study): 限制反馈失败检索降权下限`
  - `24e68a7 fix(study): 按资产匹配目录预览图`
  - `4638e44 fix(study): 限制检索断字压缩范围`
  - `8b982a0 fix(study): 收窄本地卡片向量文本输入`
- Earlier Study baseline commit: `3e9ad6c fix(study): 拆分 Houdini 可用性与轻量置信度`.
- Houdini lightweight inspection now separates `hython_status`, `trusted_node_graph_available`, `trusted_node_graph_blocker`, and `best_effort_confidence`; Opus should not read hython availability as trusted node-graph evidence. Best-effort gzip evidence now covers both whole-file gzip and embedded gzip members, still with `status=blocked` and low confidence.
- `study acceptance-pack` continues to report SG3/SG4 as deferred and SG5 as not yet satisfied; this is the intended boundary while real transcript/OCR/VLM work remains user-authorized only.
- Opus P2 store/document observability is now tighter: `study kb stats --output` writes store health evidence, including typed `asset_details` source/type coverage, and text-layer PDF cards with parameter-table evidence can rise to `executable_confidence="mid"` without treating lightweight documents as high confidence.
- Locale disclaimer filtering now covers Chinese/English/Korean/Japanese non-technique disclaimer documents; the Korean/Japanese cases are covered by `test_lightweight_document_extraction_rejects_korean_and_japanese_disclaimer_documents`.
- S06 unpack now supports `.7z` archives through lazy `py7zr` extraction when the dependency is available, still blocks `.rar`, and prevalidates `.7z` member paths with the same `_safe_destination` traversal guard used for zip files.
- `728273a` keeps failed-review demotion in retrieval ranking, but `_feedback_score` now clamps negative feedback at `-5.0` so many failures cannot create opaque extreme negative scores for otherwise query-matching cards.
- `24e68a7` changes static mesh catalog `visual_refs` from a global first non-swatch image to per-asset preview ranking by same directory, name/token relevance, generic preview hints, and directory distance.
- `4638e44` narrows retrieval text compaction to ASCII alphanumeric fragments, keeping English PDF token recovery such as `V A T` while avoiding false CJK matches across plain spaces.
- `8b982a0` narrows `local-hash` embedding input from whole-card JSON serialization to bounded semantic fields, keeping title/source/tools/tags/templates/channel notes/project scalars plus capped assets and asset_details while avoiding large low-signal asset tails.
- Latest audit evidence includes `incremental_summary_pair_consistent`, which validates first-run plus no-op rerun evidence, `store_refresh_summary_consistent`, which validates derived-card refresh counters, `store_stats_observability_payload`, which validates store stats count maps, embedding/card totals, and embedding provider maps, `typed_asset_query_payload_compact`, which fails if the compact typed asset query regresses into heavyweight `project_graph`/`assets` payload dumps, `video_v2_batch_summary_consistent`, which validates Video Phase V2 done/blocked/cost/vlm_calls consistency, plus `video_v2_batch_acceptance_pack_complete`, which validates BVSG1-BVSG7, `vlm_calls=0`, and BVSG evidence values matching the Video Phase V2 summary. These now surface in SG8/SG9 and Video Phase V2 acceptance evidence.
- UE lightweight `.uproject` parsing now extracts redacted Config `.ini` and source-code `/Game/...` asset references, adds per-reference type metadata (`config_asset_references[].inferred_type` and source `asset_reference_details[]`), summarizes inferred types in `config_asset_type_summary` / `source_asset_type_summary`, and project cards include those references in `assets` plus searchable `asset_details` while using their types for read-only tag/template inference.
- `amara-study` remains a producer package. `amara-local` may read generated store/catalog outputs, but Study does not execute UE edits.

## Verification

Commands below assume the repository root (`D:\workspace\ue5-niagara`) as cwd. From `amara-study/`, use `--project-root ..` for audit/acceptance commands and package-local output paths.

```bash
python -m pytest amara-study/study/tests/study -q
python -m study.cli audit --project-root . --json
python -m study.cli acceptance-pack --project-root . --output amara-study\study\outputs\STUDY-acceptance-pack.md --pytest-result "160 passed" --coverage-result "full repo pytest: 504 passed; study package pytest: 160 passed" --json
```

Current evidence snapshot:

```text
python -m pytest amara-study\study\tests\study -q
160 passed

python -m pytest -q
504 passed

python -m study.cli audit --project-root . --json
status=pass

python -m study.cli acceptance-pack ... --json
evidence_issues=[]
```
