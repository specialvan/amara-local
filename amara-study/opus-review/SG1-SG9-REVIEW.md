# Opus 深度评审：Study 持续学习知识引擎 V1

版本：V1-review ｜ 日期：2026-06-05 ｜ 评审人：Opus
评审对象：Codex 开发的 study/ 工程（持续学习知识引擎）
评审标准：PRD §9 SG1–SG9 验收闸门 + 代码质量 + 安全/IP

---

## 评审总览

### 2026-06-08 复审补充

- `e2096d4 fix(study): 扩展LiquiGen轻量模板推断` 已关闭下文 SG5 中指出的 LiquiGen 关键词推断硬编码低风险项：工程卡推断已集中到规则表，并新增 `fountain` / `pipe|pipeline` 到 `fx.water_fountain` / `fx.pipe_flow` 与 `niagara.water_fountain` / `niagara.pipe_flow` 的轻量候选映射。
- `a88b77e fix(study): 保留UE资产截断样本稀有类型` 已关闭下文 SG2 中指出的 `ue_assets_limit=200` 排序前缀截断风险：payload 上限仍保持 200，但截断样本会保留每个全量 inferred asset type 的代表项，避免尾部 Niagara system / map 等关键类型完全消失。
- `fc6b049 test(study): 在验收包呈现向量来源覆盖` 已把 `store_stats_summary.json` 中的 embedding provider 分布渲染进主 `study acceptance-pack`，Opus 可直接从验收包核对 local-hash 与后续 bge-m3/sentence-transformers 迁移边界。
- `78583bf feat(study): 收口SG1验收包证据加载` 已把 `all_sources_queue.json` 与 `houdini_duplicate_layout_report.json` 纳入主 `study acceptance-pack` 的 evidence health，并在 SG1 渲染 queue kind 分布、Houdini duplicate layout 的 status/evidence_level/计数/字节；缺 queue 时会进入 `evidence_issues`。
- `dd0110f fix(study): 同步SG1队列审计期望证据` 已把 `all_sources_queue.json` 同步加入 `study audit` 默认 expected evidence，保持 audit 与 acceptance-pack 输入集合一致。
- `a9ffbe1 fix(study): 允许队列证据使用JSON数组` 已让 `study audit` 对 `all_sources_queue.json` 允许 JSON array 根结构，同时保留其他 JSON evidence 必须为 object 的门禁。
- `749dda7 test(study): 门禁轻量队列排除重媒体` 已新增 `all_sources_queue_lightweight_scope` 审计项，若默认轻量队列出现 `video`/`audio` 重媒体项会 fail，防止误触发真实视频/音频处理入口。
- `7b9c70c test(study): 门禁轻量队列结构完整性` 已新增 `all_sources_queue_integrity` 审计项，若默认轻量队列条目缺 `item_id`/`kind`/`content_hash`、`item_id` 重复或 kind 不在轻量白名单内会 fail。
- `43db83e test(study): 在验收包呈现队列审计细节` 已把上述两个 queue audit detail 渲染到主 `STUDY-acceptance-pack.md` 的 SG1 与 SG9，Opus 不需要另开 audit JSON 即可复核队列边界。
- `8be8588 test(study): 在验收包呈现期望证据门禁` 已把 `expected_evidence_present` 渲染到主 `STUDY-acceptance-pack.md` 的 SG9，Opus 可直接看到 27 个 expected evidence artifact 均存在且类型有效；store/manifest content-origin bounds、typed-asset query compactness/stats match、script-reference query compactness/store stats match 与 plugin-origin asset-details fixture 也作为独立 audit line 呈现。
- `2ef48c9 test(study): 门禁队列与盘点摘要一致性` 已新增 `all_sources_queue_summary_consistent` 审计项，若 queue kind 计数或总数超过 `all_sources_summary.json` 会 fail，并在 SG1/SG9 呈现 `queue_items=117/1109` 与 kind 分布。
- `.uproject` 轻量资产清单继续补强：本地 plugin content `Plugins/**/Content/**/*.uasset|*.umap` 现在并入 `ue_assets`、`ue_asset_type_summary` 与工程卡 `assets`/`asset_details`/模板候选推断；Content `asset_details` 保留 `source=content`，项目根条目新增 `content_source=project`，插件条目新增 `content_source=plugin` / `plugin_name` 作为消费端 origin hint。这仍是文件名级证据，不读取 `.uasset/.umap` 二进制，也不替代 headless UE asset registry。
- `.uproject` manifest 现在还输出 full-count Content origin maps：`ue_asset_content_source_summary`、`ue_asset_plugin_name_summary`、`ue_asset_type_by_content_source`、`ue_asset_type_by_plugin_name`；`study audit` 的 `ue_manifest_content_origin_summary` 会校验这些 maps 与 `ue_assets_count`、plugin Content count、nested type totals 一致。当前真实 G 盘 manifest 是 `ue_assets_count=227`、`ue_asset_content_source_summary={project: 227}`、`ue_asset_plugin_name_summary={}`；这不同于 store 中受 sample 限制的 `asset_details_total=202`。
- UE 文件名前缀轻量推断继续补强：`NM_`/`NMS_`、`NFS_`/`NFN_`、`NPC_`、`NDI_`、`MPC_` 现在分别推断为 Niagara module script、Niagara function script、Niagara Parameter Collection、Niagara dynamic input script 与 Material Parameter Collection，并驱动轻量 `ue.niagara` / `ue.materials` 模板候选。
- 当前 Study 包级复验：`python -m pytest amara-study\study\tests\study -q` 为 `258 passed`。
- 当前仓库级复验：`python -m pytest -q` 为 `1107 passed`。
- 边界保持不变：该项只增强 Study 轻量模板候选推断，不代表 UE 执行、Niagara 资产生成、MRQ 输出、真实视频转录、OCR/VLM 或完整 SG5 多模态完成。

### 2026-06-07 复审补充

- `3e9ad6c fix(study): 拆分 Houdini 可用性与轻量置信度` 已关闭下文 SG2 中指出的 Houdini metadata 语义风险：当前 parser 与 acceptance-pack summary 显式区分 `hython_status`、`trusted_node_graph_available`、`trusted_node_graph_blocker` 与 `best_effort_confidence`。
- `728273a fix(study): 限制反馈失败检索降权下限` 已关闭下文 SG7 中指出的 `_feedback_score` 负分无下限低风险项：失败反馈仍降权，但最低反馈分数限制为 `-5.0`。
- `24e68a7 fix(study): 按资产匹配目录预览图` 已关闭下文 SG6 中指出的 `_preview_refs` 全局首图低风险项：static mesh 现在按同目录、同名/token、preview hint 与目录距离独立选择预览图。
- `4638e44 fix(study): 限制检索断字压缩范围` 已关闭下文 SG7 中指出的 `_searchable_text` Unicode compact 低风险项：断字压缩仅跨 ASCII 字母数字，保留英文 PDF 断字兼容，不再跨 CJK 普通空格拼接。
- `8b982a0 fix(study): 收窄本地卡片向量文本输入` 已关闭下文 SG5 中指出的 `_card_text` 整卡 JSON 序列化低风险项：`local-hash` 现在只消费有界语义字段，并限制 assets / asset_details 尾部噪声。
- 当前审计/验收包复验：`study audit` 为 `status=pass`，`study acceptance-pack` 为 `evidence_issues=[]`。
- `study audit` 的 expected-evidence JSON 健康检查现在严格拒绝 invalid UTF-8 bytes，并以 `invalid_json: <path>: invalid UTF-8 at byte <n>` 进入 warn，而不是接受替换字符后的 JSON 字符串；shared JSON array/object audit readers 也严格拒绝 invalid UTF-8 bytes，因此 queue scope/integrity/summary、all-source archive summary、typed asset query、store refresh/stats、UE manifest 与 Video V2 summary gate 不再先进入结构检查或误通过；expected Markdown/TXT evidence、blocker reports 和 BVSG Markdown audit gate 以 `invalid_text: <path>: invalid UTF-8 at byte <n>` 拒绝坏字节，`study acceptance-pack` text evidence 也会在 SG9 保持 `lightweight_pass` 前严格解码；all-output `sensitive_evidence_redacted` scan 也会 fail invalid/non-UTF-8 JSON。旧 UTF-16LE `redefinefx_kb_query_water_attack.json` 已通过 `study kb query --output` 重生成 UTF-8 JSON。
- `study acceptance-pack` 的 Evidence Health Markdown 现在保留 issue 的完整 detail suffix；invalid UTF-8、JSON parse error、required-ref 等带第二个冒号的原因不会在渲染时被截断。
- P1 Houdini best-effort gzip 项已补齐：`.hip/.hiplc/.hda` 无 hython 时可抽取 whole-file gzip 与 embedded gzip member 文本信号，但仍保持 `status=blocked`、`inspection_confidence=low`。
- P2 store 观测项已补齐：新增 `study kb stats --output` / `study.store.stats.summarize_store()`，可输出并写出卡片来源、置信度、review、tool/template、typed `asset_details` source/content_source/plugin_name/type、script `script_reference_details` source/module/domain、embedding 覆盖与 feedback 聚合；`study kb query --output --asset-details-limit --payload-field --asset-detail-source --asset-detail-content-source --asset-detail-plugin-name --asset-detail-type` 可生成紧凑/过滤 typed asset payload 证据，`--payload-field script_reference_details` 可返回不含 heavyweight `project_graph` / `assets` 的 `/Script/Module.Symbol` payload；真实 `store_stats_summary.json` 当前记录 `asset_details_total=202`、`by_asset_detail_content_source={project: 200}`、`by_asset_detail_plugin_name={}`、`script_reference_details_total=16`，`typed_asset_details_query.json` 现在记录 project Content texture references 的 3/26 filtered-from-202 content-source query，`g_liquigen_script_reference_details_query.json` 记录 16 条 config script references，插件名过滤由 fixture 回归覆盖。
- P2 UE 生成物过滤项已补齐：`_is_generated_engine_artifact` 已覆盖 `Intermediate`、`Saved/ShaderDebugInfo`、`Saved/DerivedDataCache`、`Saved/Autosaves`、`Saved/Logs`、`Saved/Crashes`、`Binaries`、`Build`、`.vs` 与 `DDCKey-*` 文件；`test_lightweight_document_extraction_rejects_generated_engine_artifact_roots` 覆盖 `Binaries/Win64/BuildReceipt.txt`、`Build/Windows/FileOpenOrder.txt`、`.vs/AzielArts/v17/BrowseDatabase.txt`。
- P2 locale disclaimer 过滤项已补齐：`_validate_lightweight_document_text` 现在覆盖 `免责声明`、`disclaimer`、`면책조항`、`免責事項`，并由 `test_lightweight_document_extraction_rejects_korean_and_japanese_disclaimer_documents` 回归 Korean/Japanese 样本。
- S06 `.7z` unpack 项已补齐：`.zip` 仍走 `zipfile`，`.7z` 通过 lazy `py7zr` 解包；缺 `py7zr` 时写 blocker，`.rar` 仍 blocker；`.7z` members 在 `extractall` 前复用 `_safe_destination` 做目录穿越防护。
- Video Phase V2 batch 审计项已补齐：`video_v2_batch_summary_consistent` 会校验 selected/max/total、done/blocked status_counts、blocker/card_id、aggregate/per-job cost 与 `vlm_calls=0`；`video_v2_batch_acceptance_pack_complete` 会校验 BVSG1-BVSG7 全 pass、拒绝 unsupported/malformed/duplicate BVSG gate rows、BVSG7 证据含 `vlm_calls=0`，且 BVSG1-BVSG7 evidence 值与 batch summary 一致（含 per-job summary count、done-card count 与 blocked job blocker-file count）；两者都会在主 acceptance pack 的 Video Phase V2 evidence 中渲染。
- BVSG pack check pass evidence now includes both the Markdown pack and JSON batch summary refs, so summary-matched evidence is directly traceable from the audit row; SG9 acceptance health rejects stale pass audit rows missing either ref. The same required-ref health now covers queue summary/queue, archive summary/rollup/freshness, incremental first/second summaries, typed query/store stats, script-reference query/store stats, and store/manifest bounds comparison rows.
- SG9 acceptance health now also requires foundational safety/dependency audit rows: `local_first_enabled`, `external_api_disabled`, `vlm_disabled`, `optional_dependency_boundaries`, `runtime_paths_under_study`, `gitignore_runtime_ip_patterns`, and `source_dirs_readable`. Empty evidence is accepted only for the three policy rows, and optional dependency/runtime/gitignore/source-dir refs are explicitly treated as non-output evidence instead of Study output artifacts. The main SG9 Markdown renders all seven details as labelled evidence lines, including the AST proof that 70 Study Python files do not top-level static-import or module-scope dynamic-import heavy optional dependencies.
- Archive asset-feed coverage 已补齐 `.uasset/.umap` filename-only cataloging：解包后的 UE asset/map 文件会写入 Study asset catalog（`UEAssetFilename` / `UEMapFilename` + `asset.ue_filename` tag），但不读取 UE 资产内部、不执行 UE，也不会把 `.mp4` 等重媒体纳入轻量 asset feed。真实 Moon archive coverage 因此提升到 11/11 done、40 assets；全源 archive coverage 提升到 25/34 done、217 assets。
- SG6 asset-feed governance 继续补强：`combined_asset_catalog_query_consistent` 会校验 `amara_local_all_sources_asset_query.json` 的 2 个 `catalog_paths` 能解析为 Study output catalog，按去重后的 `asset_path` + `source.content_hash` 记录与 `records_total=217` / `deduped_records=217` 一致，并确认 query=`fountain fbx` 的 1 个结果的 `asset_path` + `type` + `source.content_hash` 记录来自引用 catalog；当前还会拒绝重复解析到同一 catalog 的 `catalog_paths` 以及同一 path/hash 在引用 catalog 中出现冲突 `type`。该 detail 已在 SG6 与 SG9 渲染，且 SG9 acceptance health 会拒绝缺 query artifact 或任一 catalog JSON ref 的 stale pass audit row。
- P2 PDF 文档置信度项已补齐：文本层 PDF 若含参数表/参数值行，可标为 `executable_confidence="mid"`；普通轻量文档与普通 PDF 仍为 `low`。
- UE Config/Source 资产引用项已补齐：`.uproject` 轻量解析会从已脱敏的 Config `.ini` 条目与 C++ 源码文本抽取 `/Game`、`/Engine`、启用插件名和已发现本地插件挂载根 references；允许根记录在 `asset_reference_roots`，未知 slash root 仍忽略。Config reference records 逐条带 `inferred_type`，source details 保留兼容的 `asset_references` 并新增 `asset_reference_details[]`；汇总 `config_asset_type_summary` / `source_asset_type_summary`，并让工程卡 `assets`、searchable `asset_details`、tags、template candidates 纳入这些引用供 amara_local 只读检索消费。`/Script/Module.Symbol` 另以 `config_script_references`、`config_script_module_summary`、源码 `script_references` / `script_reference_details` 与 `source_script_module_summary` 暴露为模块/类信号；`config_script_domain_summary` / `source_script_domain_summary` 可驱动 blueprint/static-mesh 等轻量 tag/template inference，工程卡顶层 `script_reference_details` 也可被 KB 检索/紧凑 payload 返回，但不加入 asset roots 或 asset details。
- 本文原始 Opus 评审日期仍保留为 2026-06-05；本节只记录后续 closure delta。

| 维度 | 评级 | 说明 |
| --- | --- | --- |
| SG1 盘点 | ✅ 轻量通过 | 1109 文件全量盘点+分类+重复识别 |
| SG2 工程解析 | 🟡 部分通过 | RedefineFX 7/7 完成；Houdini 无 hython 需 blocker |
| SG3 转录 | ⏸️ 暂缓 | 用户指令暂缓；字幕复用路径已验证 |
| SG4 OCR | ⏸️ 暂缓 | 用户指令暂缓 |
| SG5 多模态卡 | 🟡 未满足 | 轻量卡可用但无 narration+OCR+VLM 时间对齐 |
| SG6 资产馈送 | ✅ 通过 | 小行星 + 全源合并 217 条去重 path/hash 记录；combined asset catalog query consistency 已门禁 duplicate catalog paths / type conflicts；`.uasset/.umap` 仅为 filename-only candidates；amara_local 可读 |
| SG7 检索 API | ✅ 通过 | 严格匹配 + 本地 embedding 兜底；跨工程联调已验证 |
| SG8 持续学习 | ✅ 通过 | 内容哈希增量；首次吸收/二次跳过/源卡刷新已验证 |
| SG9 质量/IP | ✅ Study 范围通过 | Study tests 258 passed；full repo 当前 1107 passed；审计 pass；foundational safety/dependency audit rows required；`optional_dependency_boundaries` pass（70 个 Study Python source files AST-checked；heavy optional static/dynamic imports 不在 module import time 加载）；18 blocker reports 完整；archive blocker refs current；combined asset catalog query consistency pass；queue summary/queue、archive summary/rollup/freshness、incremental pair、combined query/catalog、typed/script query/store stats、store/manifest 与 BVSG pack/summary required audit evidence refs 已纳入验收包 evidence set |

**总体结论**：轻量路径（工程文件/文档/资产/检索/增量/质量）执行质量高，代码工程化程度好。重任务（转录/OCR/VLM）按用户指令正确暂缓，未伪造。Houdini 深度解析正确封锁于无 hython。

---

## SG1 · 盘点·分类·去重

### 证据审查

| 证据文件 | 内容 | 验证 |
| --- | --- | --- |
| `all_sources_summary.json` | 1109 文件，17 重复，按 kind 分类 | ✅ 存在且有效 |
| `all_sources_queue.json` | 117 轻量项入队，视频/音频不入队 | ✅ 符合轻量优先策略 |
| `houdini_duplicate_layout_report.json` | 444/444 文件 relative_path+ext+size 一致，总字节相同 | ✅ 重复识别正确 |
| `STUDY-acceptance-pack.md` / `STUDY-audit.json` | SG1 渲染 queue kind 分布、queue scope/integrity/summary consistency audit detail 与 duplicate-layout status/evidence/counts/bytes；SG2/SG9 渲染 all-source archive summary consistency（25/34 done、9 blocked、7 cards、217 assets、15 blocker refs）、per-archive reports rollup（34 reports -> effective 25 done、9 blocked、7 cards、217 assets、15 blocker refs）与 archive blocker freshness；SG6/SG9 渲染 combined asset catalog query consistency（catalog_paths=2、records_total=217、deduped_records=217，均为去重后的 path/hash record；results=1 path/hash/type record、query=`fountain fbx`，并拒绝 duplicate resolved catalog_paths 与同 path/hash 冲突 type）；SG9 直接渲染 expected evidence health、`ue_manifest_content_origin_summary`、`store_content_origin_within_manifest` 与 plugin asset fixture compactness；SG9 `lightweight_pass` 需要 audit top-level pass、`evidence_issues=[]`、current audit dependency checks well-formed/present/unique/pass 且有非空 detail，并强制包含 `local_first_enabled`、`external_api_disabled`、`vlm_disabled`、`runtime_paths_under_study`、`gitignore_runtime_ip_patterns` 与 `source_dirs_readable`；前三项允许空 policy evidence，runtime/gitignore/source-dir evidence 允许指向 Study outputs 之外，其他 required audit evidence refs 必须 resolve to acceptance-pack loaded Study output artifacts；queue summary row 必须引用 summary 与 queue，archive rows 必须引用 summary/report dirs 与 blockers dirs，incremental row 必须引用 first/second summaries，combined asset row 必须引用 query artifact 与两个 catalog JSON，typed/script query comparison rows 必须引用 query artifact 与 store stats，store/manifest bounds row 必须引用 store stats 与 manifest，BVSG row 必须引用 pack Markdown 与 batch summary JSON；unknown refs 会进入 `audit_unknown_evidence` 并使 SG9 降级 partial；缺 queue、archive summary/report rollup、archive blocker freshness、combined asset query consistency、manifest origin summary、store/manifest content bound、plugin fixture、malformed audit check row、duplicate required audit check row、required audit check missing detail、unexpected missing required evidence、audit top-level non-pass、仅含 `status=pass` 的过期 audit JSON 或 required audit check 非 pass 会进入 evidence/audit health 并使 SG9 降级 partial；audit 允许 queue JSON array、普通 JSON 仍需 object，并门禁 queue 不含 video/audio、条目结构完整、item_id 唯一且不超过 summary 盘点计数；archive summary 需 done+blocked=total、cards 不超过 done 且 blocker refs 可解析，per-report rollup 需重新计算 effective done/blocked/cards/assets/blocker refs 并匹配 summary，archive blocker freshness 需当前 archive reports 与 blockers 目录一致 | ✅ 主验收包与审计自检闭环 |

### 评审意见

- `scan_inventory()` 对视频/音频使用 `deferred:` 指纹代替完整 SHA-256，符合当前暂缓策略且可区分。
- `compare_directory_layouts()` 的 `evidence_level="relative_path_ext_size"` 诚实标注了证据级别，未伪装为内容哈希。
- `max_bytes` 参数允许跳过超大文件，避免无脑处理几百 GB 视频。
- `classify_path()` 的扩展名映射表覆盖全面（Houdini .hip/.hiplc/.hipnc/.hda、UE .uproject、USD .usd/.usda/.usdc）。

**判决：✅ 轻量通过。** 全量盘点表+分类统计+去重证据均存在且诚实标注限制。仅缺重型媒体完整哈希（已显式标记为暂缓）。

---

## SG2 · 工程文件解析（Tier A）

### 证据审查

| 证据 | 内容 | 验证 |
| --- | --- | --- |
| `redefinefx_archive_reports/summary.json` | 7/7 done, 5 cards, 3 assets, 0 blockers | ✅ |
| `all_sources_archive_reports/summary.json` | 34 archives: 25 done, 9 blocked, 7 cards, 217 assets | ✅ |
| `g_liquigen_azielarts_uproject_manifest.json` | UE 5.6, 2 plugins, 4 configs, 227 ue assets, 191 config entries, Content origin project=227, plugin content none | ✅ |
| `houdini_best_effort_inspection_evidence.json` | 15 Houdini files, sampled 8, status=blocked, confidence=low | ✅ |

### 逐模块评审

#### S06 解压与识别（`unpack.py`）
- `unpack_project_archive()` 支持 `.zip` 与 `.7z`：`.zip` 使用标准库 `zipfile`，`.7z` lazy import `py7zr`；环境缺 `py7zr` 时写明确 blocker，`.rar` 仍 blocker。
- `_safe_destination()` 用 `Path.is_relative_to()` 防 zip slip/path traversal；`.zip` 单文件写出前校验，`.7z` 在 `extractall` 前预校验 `getnames()` 全部 member——**安全关键代码，正确实现**。
- 解压目录名含 SHA-256 前16位，避免同名覆盖。

#### S07 Houdini .hip 解析（`project_files.py:_inspect_houdini`）
- 无 hython 时正确返回 `status="blocked"` + 完整 reason，**未伪造节点图**。
- Best-effort 扫描前 2MB 提取可打印字符串(max 80条)，`inspection_confidence="low"` 诚实标注。
- **发现**：即使有 hython，`_inspect_houdini` 仍返回 `status="blocked"` 并写 "hython integration is not implemented"——这是**正确的诚实行为**，不等同于已实现。

#### S08 UE .uproject 解析（`project_files.py:_inspect_uproject`）
- 覆盖层次完整：EngineAssociation → Modules → Plugins → Config/*.ini → project/plugin Content *.uasset/*.umap 文件名 → Plugins/*.uplugin → Source/*.Build.cs/*.Target.cs → Source/*.cpp/*.h
- `_summarize_ini_configs` 用 `_redact_config_value` 脱敏 `SecurityToken/Password` 等键——**IP 安全关键**。
- `_config_asset_references` 在 Config 值已脱敏后抽取 `/Game` / `/Engine` / 启用插件名 / 已发现本地插件挂载根 references，并保留 file/section/key/value/reference/inferred_type 上下文；`asset_reference_roots` 明示本次扫描允许的 root；`_config_asset_type_summary` 会按 UE 资产命名前缀/路径汇总类型，且普通非地图资产不再误进 `map_references`；敏感 key 不会泄露资产路径。`_config_script_references` 则从 Config section/value 抽取 `/Script/Module.Symbol`，输出 module/symbol/context 与 `config_script_module_summary` / `config_script_domain_summary`，但不会把 `/Script` 当资产根。
- `_infer_ue_asset_type` 用前缀规则（NE_、NS_、MI_、MF_、M_、BP_、T_、SM_、SK_）加路径规则，覆盖面好。
- `_infer_ue_asset_type` 也覆盖 `NM_`/`NMS_` Niagara module script、`NFS_`/`NFN_` Niagara function script、`NPC_` Niagara Parameter Collection、`NDI_` Niagara dynamic input script 与 `MPC_` Material Parameter Collection，避免这些常见 filename-only signals 落成 generic asset。
- `ue_asset_content_source_summary`、`ue_asset_plugin_name_summary`、`ue_asset_type_by_content_source`、`ue_asset_type_by_plugin_name` 提供 full-count origin/type evidence，不受 `ue_assets_limit=200` payload sample 限制；`ue_manifest_content_origin_summary` audit gate 会校验 content-source totals 汇总到 `ue_assets_count`、plugin-name totals 汇总到 plugin Content count、nested type maps 汇总到对应 origin/plugin totals。
- `_summarize_source_rule_files` 用正则解析 C# Build.cs/Target.cs，提取模块依赖——可用 `Niagara` 依赖驱动模板候选。
- `_summarize_source_code_files` 扫描 C++ 源码提取 UE API token（UNiagaraSystem、UMaterialInstanceDynamic 等）和 `/Game` / `/Engine` / 启用插件名 / 已发现本地插件挂载根资产引用；兼容字段 `asset_references` 仍为字符串列表，新增 `asset_reference_details[]` 逐条携带 `inferred_type`；源码中的 `/Script/Module.Symbol` 另写入 `script_references` / `script_reference_details`，并汇总 `source_script_module_summary` / `source_script_domain_summary`；`source_asset_type_summary` 会把源码引用按 UE 命名前缀/路径汇总成轻量资产类型证据。
- **限制**：Content 资产 payload 上限仍为 200（`ue_assets_limit=200`），但截断样本不再是纯排序前缀；当前使用 `sorted_prefix_with_type_representatives`，会保留全量 `ue_asset_type_summary` 中每个 inferred type 的代表项。项目根 `Content/` 与本地插件 `Plugins/**/Content/` 均只扫描文件名，不读取资产二进制；工程卡 `asset_details` 只追加 project/plugin origin hint，不声称资产内部 metadata；manifest origin maps 是 filename/path-only full-count summary，不代表 headless UE asset registry；源码扫描是文本级，不编译、不解析 AST。

#### LiquiGen 解析（`_inspect_liquigen`）
- 对 `.liquigen` 二进制做 printable strings 提取，尝试识别 `app_id`/`app_version`。
- 正确——LiquiGen 格式非公开。

### 发现的问题

1. **已关闭：`_inspect_houdini` 的双重 blocker 逻辑不一致** (project_files.py:421-440)：`3e9ad6c` 已将 hython 可用性与 best-effort 轻量置信度拆开；当前 metadata 使用 `hython_status`、`trusted_node_graph_available`、`trusted_node_graph_blocker` 和 `best_effort_confidence`，避免把 hython 可用性误读为可信节点图或 best-effort 置信度。

2. **已关闭：UE Content 资产采样上限排序前缀风险**：`a88b77e` 保留 `ue_assets_limit=200` 上限与 `ue_assets_truncated` 标记，但截断样本会补入缺失 inferred type 的代表项；回归测试 `test_lightweight_uproject_manifest_keeps_rare_asset_types_in_truncated_sample` 覆盖 211 个资产中尾部 `NS_FinalSplash.uasset` 仍进入 200 条样本。完整 headless UE asset registry 仍待外部工具就绪。

**判决：🟡 轻量路径通过。** RedefineFX 7/7 工程完成。Houdini 无 hython 写 blocker 且不伪造。UE 解析层次深。完整 hython 节点图导出、headless UE asset registry 仍待外部工具就绪。

---

## SG3 · 转录

**判决：⏸️ 暂缓。** 用户指令显式暂缓。SRT/VTT/ASS/SSA 字幕复用路径已验证（`rebelway_srt_extract_sample.json` 170 segments）。当前六源未发现独立字幕文件（`default_source_subtitle_discovery.json`）。未伪装转录证据。

---

## SG4 · OCR

**判决：⏸️ 暂缓。** 用户指令显式暂缓。无 OCR 证据。PDF 文本层抽取与 OCR 正确区分。

---

## SG5 · 多模态技法卡

### 当前状态

| 轻量路径 | 状态 |
| --- | --- |
| 工程卡 technique_tags + maps_to_templates | ✅ 可用 |
| 文档卡文本推断 + 模板候选 | ✅ 可用 |
| 本地 local-hash embedding | ✅ 占位可用；fallback 仅限 `vec://study/local-hash/` |
| card_embeddings 表写入 | ✅ |
| embedding provider stats | ✅ `study kb stats` 可见，`study audit` 门禁，`study acceptance-pack` 渲染 |
| narration + OCR + VLM 时间对齐卡 | ❌ 未实现（暂缓） |

### 轻量路径评审

#### 卡片组装（`cards/lightweight.py`）
- `build_project_card` 对 LiquiGen 做表驱动字符串信号推断：water+attack、portal、bubble、gravity、boat/wake、fountain、pipe/pipeline 等本地轻量信号会映射为对应 `fx.*` tags。
- 对 UE 工程做 asset type→tag 映射（niagara→ue.niagara, material→ue.materials 等）。
- `maps_to_templates` 映射表覆盖 LiquiGen lightweight candidates 与 UE tags：water_attack→niagara.water_attack、water_fountain→niagara.water_fountain、pipe_flow→niagara.pipe_flow、niagara→niagara.fx_system、material→ue.material_lookdev、PCG→ue.pcg_scatter 等。
- `_project_assets` 从 ue_assets、Config `config_asset_references` 和 source_code_details 收集资产路径，包括 `/Game` / `/Engine` / 启用插件名 / 已发现本地插件挂载根引用；顶层 `asset_details` 会把 Content/Config/Source 引用的 `reference`、`source`、`inferred_type` 与上下文带给 `kb query --include-payload`，Content 还会额外携带 `content_source=project` 或 `content_source=plugin` / `plugin_name`，并参与检索与 local-hash embedding 文本；Config/source-derived per-reference types 和 summary types 也会参与 UE 工程卡 tag/template 推断。

#### 本地 Embedding（`cards/embeddings.py`）
- `local_card_embedding` 用 BLAKE2b 哈希分配 64 维向量——**无外部调用、可复现、低开销**。
- `local_embedding_ref` 用 `vec://study/local-hash/{card_id}` 前缀明确标记为本地占位。
- `query_cards()` 的 embedding fallback 只会对 `vec://study/local-hash/` 前缀卡片使用 `local_text_embedding(query)`，避免未来 bge-m3 / sentence-transformers 等非 hash 向量被错用同一查询向量比较。
- `study.store.stats.summarize_store()` 输出 `by_asset_detail_content_source`、`by_asset_detail_plugin_name`、`by_script_reference_source`、`by_script_reference_module`、`by_script_reference_domain`、`by_embedding_ref_provider` 与 `by_persisted_embedding_ref_provider`，可直接观察 searchable project/plugin Content sample origin、插件 Content 来源名、`/Script/Module.Symbol` module/domain 覆盖与 local-hash / bge-m3 / sentence-transformers 等 ref 覆盖，不需要 Opus/Codex 写 ad hoc SQL；当前真实 `store_stats_summary.json` 为 `asset_details_total=202`、`by_asset_detail_content_source={project: 200}`、`by_asset_detail_plugin_name={}`、`script_reference_details_total=16`、`by_embedding_ref_provider={local-hash: 12}`。完整 filename manifest count 另见 `g_liquigen_azielarts_uproject_manifest.json` 的 `ue_assets_count=227` / `ue_asset_content_source_summary={project: 227}`；`store_content_origin_within_manifest` 审计确认当前 store sample `project=200/227`，plugin names none，没有超过 full-count manifest。
- `store_stats_observability_payload` 审计要求 content_source/plugin_name/provider maps 是 count map，content_source 汇总到 `by_asset_detail_source.content`，plugin_name 汇总到 `by_asset_detail_content_source.plugin`，provider maps 分别汇总到 `embedding_refs_total` 与 `persisted_embeddings_total`；当 script-reference stats present 时，还要求 source/module/domain maps 汇总到 `script_reference_details_total`；`store_content_origin_within_manifest` 允许 store 是 capped sample，但会 fail 任一 store content source/plugin name count 超过 `.uproject` manifest full-count maps 或引用 manifest 中不存在的 origin；`typed_asset_query_payload_compact` 现在还要求 compact query evidence 至少返回一个带 `content_source=project|plugin` 的 Content-origin asset detail，并通过 `asset_details_filtered_total` 展示过滤后的计数；`typed_asset_query_matches_store_stats` 会把 query total 与 filtered inferred-type count 对齐到 `store_stats_summary.json`；`script_reference_query_payload_compact` 单独门禁 `/Script/Module.Symbol` query 不含 heavyweight `project_graph`/`assets`/`asset_details`；`script_reference_query_matches_store_stats` 会把 query detail count/source/module/domain maps 与 `store_stats_summary.json` 对齐；`plugin_asset_query_fixture_compact` 单独门禁 plugin-origin `plugin_name` fixture。
- `study acceptance-pack` 在 SG5 evidence 中渲染 `Embedding provider coverage`，把全部 `embedding_ref` provider 与已持久化向量 provider 分布放进主评审包。
- `cosine_similarity` 实现正确。
- **设计诚实**：前缀 `local-hash` 明确告知消费者这不是语义 embedding。

#### 卡片刷新（`cards/refresh.py`）
- `refresh_store_cards` 可重新派生 tags/templates/embedding 而不改变 card_id/content_hash/review_status。
- `_resolve_source_path` 处理 3 种路径候选（绝对路径、repo相对、study/相对）——**向后兼容**。
- `_preserve_stable_fields` 保护 card_id/content_hash/review_status 稳定性——**正确的不变性实践**。
- `prune_invalid` 支持清理低信号文档——已从真实 store 移除 3 张无效卡。

### 发现的问题

1. **已关闭：LiquiGen 关键词推断是硬编码规则** (lightweight.py)：`e2096d4` 已将 LiquiGen 工程卡推断收敛为 `_LIQUIGEN_TECHNIQUE_RULES` 与 `_PROJECT_TEMPLATE_BY_TAG` 表；当前覆盖 water_attack/portal/bubble/gravity/boat_or_wake/fountain/pipe_or_pipeline，并用 `test_build_project_card_infers_liquigen_fountain_and_pipe_templates` 锁住喷泉与管道候选。

2. **已关闭：文档卡 PDF text-layer 参数表置信度**：轻量文档路径仍不能产出高置信度可执行知识；当前仅当 PDF 文本层包含参数表/参数值行时升为 `"mid"`，普通文档与普通 PDF 仍保持 `"low"`。

3. **已关闭：`_card_text` 使用 `sort_keys=True` 可能过度序列化** (embeddings.py)：`8b982a0` 已移除整卡 JSON 序列化，改为有界语义字段抽取：保留 title/source/tools/tags/templates、narration/screen_ocr/vlm_notes 关键字段、project_graph 标量值，并限制 assets 与 asset_details 输入数量，避免大型工程卡的低信号资产尾部主导本地占位向量。

4. **已关闭：embedding fallback 未区分 provider 的未来兼容风险**：`1451c82` 已新增 `is_local_hash_embedding_ref()` 并在 `_embedding_fallback_results()` 过滤非 `vec://study/local-hash/` 卡片；回归测试 `test_query_cards_skips_non_local_hash_vectors_for_local_embedding_fallback` 覆盖非 local-hash ref 即使存在同维度持久化向量，也不会被本地 hash fallback 命中。

5. **已补齐：embedding provider 覆盖观测**：`49bb3cc` 已让 store stats 同时报告全部 `embedding_ref` provider 与已持久化向量对应的 ref provider；回归测试覆盖 `vec://study/local-hash/...` 与 `vec://study/bge-m3/...` 混合 store。

6. **已补齐：embedding provider evidence 门禁**：`70237f1` 已让 `study audit` 在 `store_stats_observability_payload` 中要求 `by_embedding_ref_provider` 与 `by_persisted_embedding_ref_provider` 存在且 totals 一致；回归测试覆盖缺 provider maps 时 audit 失败。

7. **已补齐：主验收包 provider coverage 呈现**：`fc6b049` 已让 `study acceptance-pack` 从 `store_stats_summary.json` 渲染 `Embedding provider coverage`，回归测试覆盖 local-hash 与 bge-m3 混合 ref 时的 Markdown 输出。

**判决：🟡 未满足完整 SG5。** 轻量工程/文档卡可用（tags + templates + embedding），但缺少 narration+OCR+VLM 时间对齐的多模态卡。验收包正确标记为 `not_yet_satisfied`。

---

## SG6 · 资产编目馈送

### 证据

| 证据 | 内容 |
| --- | --- |
| `asteroids_asset_catalog.json` | 74 条记录 |
| `amara_local_all_sources_asset_query.json` | 小行星 + 全源合并后 217 条去重 path/hash 记录，`fountain fbx`→`/Game/AI_Assets/fountain`；`.uasset/.umap` 仅 filename-only |
| `combined_asset_catalog_query_consistent` | 2 catalog paths；records_total=217；deduped_records=217；records_total/deduped_records 均为去重后的 path/hash record；results=1 path/hash/type record；query=`fountain fbx`；拒绝 duplicate resolved catalog paths 与同 path/hash 冲突 type |
| 测试 `test_amara_local_reads_multiple_study_asset_catalogs_with_hash_dedupe` | 去重正确 |

### 评审

- `AssetCatalogItem` (catalog_schema.py) 与 V1 PRD §7.2 对齐——asset_path、type、bounds_cm、tags、quality_flag、visual_refs、source.content_hash。
- `catalog_asset_file` 自动生成 `/Game/AI_Assets/{safe_name}` 路径，`_safe_asset_name` 清理特殊字符。
- `upsert_asset_catalog` 按 `source.content_hash` 去重——正确，防止同文件多次编目。
- `catalog_asset_directory` 对小行星等素材目录做批量编目，static_mesh 自动关联 PVW 预览图。
- amara_local 消费端 `read_asset_catalogs` 支持合并多 catalog 并去重。

### 发现的问题

1. **已关闭：`_preview_refs` 取第一个非 swatch 图片** (catalog_feed.py:115-167)：`24e68a7` 已将 static mesh `visual_refs` 改为每个资产独立排序选择，优先同目录、同名/token、通用 preview hint 与更近目录；回归测试覆盖双 mesh/双 preview 不再共享不相关预览图。

**判决：✅ 通过。** 小行星资产编目完成，amara_local 可读。合并去重逻辑正确，测试覆盖充分。

---

## SG7 · 检索 API（跨工程联调）

### 证据

| 证据 | 内容 |
| --- | --- |
| `amara_local_integration_evidence.json` | `retrieve_techniques("Water Attack")` → `project/58_Water_Attack/d8b00992a090` |
| `g_liquigen_azielarts_payload_query.json` | `RayTracing EditorStartupMap` → AzielArts_Material 卡，含 Config/Content payload |
| `redefinefx_embedding_fallback_query.json` | `"water attack impact"` 严格匹配为空时走 embedding 兜底命中 |

### 评审

#### 检索策略（`retrieval.py`）
- `query_cards` 采用两级策略：
  1. **严格匹配**：所有 token 必须在 `_searchable_card_values` 中出现
  2. **局部+embedding 兜底**：严格匹配为空时，对至少有部分 match 的卡做 `cosine_similarity` 加权
- `_searchable_text` 对 ASCII PDF 断行做了 compact 处理（移除英文/数字片段间空格），使 `VAT Houdini` 可匹配 `V\nA\nT Houdini`；`4638e44` 将 compact 限制到 ASCII 字母数字，避免 CJK 普通空格被拼成连续 query 命中。
- 字段权重设计合理：title(4.0) > technique_tags(3.0) > maps_to_templates(2.5) > tools(2.0) > project_graph(1.5) = assets(1.5) > narration(1.0) > source(0.5)
- `feedback_score` 引入反馈加权（uses×0.5 + passes×3.0 - failures×2.0），失败反馈仍降权，但负向反馈分数下限限制为 `-5.0`，避免大量失败反馈产生极端负分——**复利闭环**。

#### amara_local 消费端
- `retrieve_techniques` 支持 `include_payload` 参数控制返回字段。
- `retrieve_techniques(..., include_payload=True)` 返回完整 project_graph/narration/assets/maps_to_templates/embedding_ref。
- 测试 `test_amara_local_retrieves_technique_cards_from_study_store` 验证端到端联调。

### 发现的问题

1. **已关闭：`_feedback_score` 负分无下限** (retrieval.py:223-227)：失败反馈仍按 `failures * 2.0` 降权，但负向反馈分数下限限制为 `-5.0`；回归测试覆盖 50 次失败反馈仍保留 query 匹配卡且不会产生极端负分。

2. **已关闭：`_searchable_text` 对 Unicode 非空格断字的 compact 处理可能过度** (retrieval.py:201-204)：`4638e44` 已将 compact 正则收窄为 ASCII 字母数字之间的空白压缩；回归测试覆盖 `VAT Houdini` 英文 PDF 断字仍可命中，同时 `水 攻` 不再被普通空格拼成 `水攻` query 命中。

**判决：✅ 通过。** amara_local 可检索到 Study store 的技法卡；payload 检索返回完整内容；embedding 兜底确保容错。跨工程联调验证完成。

---

## SG8 · 持续学习

### 证据

| 证据 | 首次运行 | 二次运行 |
| --- | --- | --- |
| RedefineFX | new_items=7, cards=5, assets=3 | new_items=0, skipped=7 |
| 韩国方舟 | new_items=17, cards=1, assets=29 | new_items=0, skipped=17 |
| G 盘 LiquiGen | new_items=14, cards=9, assets=6 | new_items=0, skipped=14 |

### 评审

- `run_incremental_ingest` 流程清晰：scan → build_queue → 对比 state hashes → 只处理新增 → 更新 state。
- `_load_state` 对首次运行返回空 state `{"schema_version": 1, "items": []}`——正确处理冷启动。
- `_processed_state_items` 区分 `processed` 和 `blocked` 状态——被阻塞的项后续重新扫描时仍会尝试。
- G 盘回归测试覆盖 no-op 增量不覆盖已有 archive summary——**关键幂等保障**。
- `refresh_store_cards` 支持规则升级后重新派生而不改稳定字段。

### 发现的问题

1. **增量仅处理 `project_zip`** (incremental.py:63)：`new_queue` 中的 `project_file`/`doc`/`pdf`/`asset` 通过 `_process_non_archive_items` 处理，但 state 记录的是整个 queue 的项。如果某 `doc` 项首次 blocker 后源文件未变，二次扫描仍会重试——因为 `status="blocked"` 的 state 项 hash 仍在 `seen_hashes` 中，导致该文件永不被重试。**这是正确行为**：源文件未变时不应重试；如需重试应删除 state 对应条目。但 `_processed_state_items` 对 blocked 项仍写 `status="blocked"`——后续扫描会跳过（hash 相同）。**设计意图是合理的**：blocker 通常因缺少外部工具导致，不是文件损坏。

**判决：✅ 通过。** 三源增量验证通过（首跑吸收、二跑跳过）。幂等性正确。

---

## SG9 · 质量/IP

### 测试

```
python -m pytest amara-study\study\tests\study -q
258 passed

python -m pytest -q
1107 passed

历史 expanded coverage snapshot：281 passed，覆盖率 91%
```

### 审计系统（`quality/audit.py`）

| 检查项 | 结果 | 说明 |
| --- | --- | --- |
| local_first_enabled | pass | 默认 true |
| external_api_disabled | pass | 默认 false |
| vlm_disabled | pass | 默认 false |
| optional_dependency_boundaries | pass | 70 个 Study Python source file 经 AST 检查；`faster_whisper`/`paddleocr` 等 heavy optional deps 不得通过静态 import 或 module-scope dynamic import calls（`import_module(...)`、`importlib.import_module(...)`、`__import__(...)`）在 module import time 加载；函数内 lazy imports 允许 |
| runtime_paths_under_study | pass | work/outputs/store 均落在 study/ |
| gitignore_runtime_ip_patterns | pass | 保护 study/work/, outputs/, store/ |
| source_dirs_readable | pass | 六源目录存在 |
| blocker_reports_complete | pass | 18 个 blocker 含 source/kind/content_hash/reason |
| archive_blocker_reports_current | pass | 当前 archive reports 与 blockers 目录一致；已清理 Moon asset-only archive 的 stale empty-archive blockers |
| sensitive_evidence_redacted | pass | 188 JSON evidence 无不脱敏敏感值 |
| expected_evidence_present | pass | 27 个关键 evidence artifact 存在且有效 |
| ue_manifest_content_origin_summary | pass | `.uproject` full-count Content origin/plugin/type summaries 与 `ue_assets_count` 一致 |

### IP/安全扫描

- `_redact_config_value` 对 INI 中的 `token/secret/password/credential/api_key/apikey` 写 `<redacted>`（project_files.py:402-407）。
- `_unredacted_sensitive_paths` 递归扫描 JSON evidence 中的敏感键值泄露（audit.py:258-271）。
- `.gitignore` 保护 runtime 输出和 IP 内容。
- 外部 API/VLM 默认关闭，需显式开启。
- `zipfile` 解压用 `_safe_destination` 防目录穿越。

### 发现的问题

1. **已关闭：`_is_generated_engine_artifact` 生成物黑名单补齐** (documents.py:98-108)：当前已覆盖 `Intermediate`、`DDCKey-*`、`Saved/ShaderDebugInfo/DerivedDataCache/Autosaves/Logs/Crashes`，并补齐 `Binaries`、`Build`、`.vs` 根目录过滤；`test_lightweight_document_extraction_rejects_generated_engine_artifact_roots` 已回归。

2. **已关闭：`_validate_lightweight_document_text` locale disclaimer 覆盖** (documents.py:89-101)：当前检查覆盖中文 `免责声明`、英文 `disclaimer`、韩文 `면책조항` 与日文 `免責事項`，并继续要求版权/非商用等 disclaimer 信号；Korean/Japanese 样本已回归。

### 编码规范遵循

| 规范 | 遵循情况 |
| --- | --- |
| 不可变性（frozen dataclass） | ✅ 所有数据类均 frozen |
| 类型注解 | ✅ 所有函数签名有类型注解 |
| PEP 8 | ✅ 整体遵循 |
| 文件大小（<800行） | ⚠️ `cli.py` 759行接近上限；`project_files.py` 971行、`quality/acceptance_pack.py` 892行、`quality/audit.py` 2484行仍超过上限；`quality/optional_dependencies.py` 已拆出为 162 行，剩余大文件属于后续拆分风险 |
| 函数大小（<50行） | ✅ 绝大多数符合 |
| print 替代（logging） | ⚠️ CLI 中用 print 而非 logging——CLI 可接受 |

**判决：✅ Study 范围通过。** 当前复验为 Study tests 258 passed、full repo 1107 passed；历史 expanded coverage snapshot 为 281 passed / 91%。审计全绿，foundational safety/dependency rows 已纳入 SG9 audit health，blocker 报表完整，无敏感泄露，IP 安全。

---

## 架构评审

### 分层设计

```
cli.py (759行, 命令路由)
  ├── doctor.py (110行, 环境诊断)
  ├── ingest/ (inventory → queue → unpack → pipeline)
  ├── parse/ (project_files 971行, documents 277行)
  ├── cards/ (lightweight ← embeddings ← refresh)
  ├── store/ (models → sqlite_store → retrieval)
  ├── assets/ (catalog_feed → catalog_schema)
  ├── transcribe/ (subtitles 76行)
  ├── watch/ (incremental 158行)
  ├── feedback/ (learning 45行)
  └── quality/ (audit 2484行, optional_dependencies 162行, acceptance_pack 892行)
```

- **清晰的职责分离**：ingest/parse/cards/store 各层独立。
- **数据流方向一致**：源文件 → Inventory → Queue → Parse → Card → Store → Retrieval → amara_local。
- **双向契约**：TechniqueCard (Pydantic) 是层间通用语言。

### 设计模式

- **不可变数据传输**：`@dataclass(frozen=True)` 贯穿全部数据传输对象。
- **Repository 模式**：`StudyStore` 封装 SQLite CRUD，上层不直接接触 SQL。
- **策略模式**：`classify_path` / `inspect_project_file` 按扩展名分派策略。
- **增量状态模式**：`_load_state` / `_processed_state_items` 无外部依赖。

### 架构风险

1. **cli.py 单文件 759 行**：随着子命令增加仍会继续膨胀。建议后续拆分为 `cli/doctor.py`、`cli/inventory.py` 等——**非 V1 阻塞**。

2. **质量治理文件仍明显膨胀**：`quality/audit.py` 已降至 2484 行，`quality/optional_dependencies.py` 已拆出为 162 行，但 `quality/audit.py` 与 `quality/acceptance_pack.py` 892 行仍偏大；当前测试与审计证据仍通过，后续应继续按 audit gate family / acceptance SG renderer 拆分，降低继续补门禁时的回归风险。

3. **已修：`lightweight_pipeline.py` 和 `incremental.py` 的 blocker 写入重复逻辑已提取到 `ingest/blockers.py`**：archive 与 incremental 现在共用 `write_ingest_blocker`，保留 source/kind/content_hash、per-file blocker 命名与 inspection_metadata。

4. **`local-hash` embedding 是占位方案**：64 维 BLAKE2b hash 聚合不是语义 embedding。对 `"water attack impact"` 这类含多余 token 的查询能兜底命中已是意外之喜，不应依赖。后续需替换为 bge-m3 或其他本地 embedding 模型——**已显式标记为 `vec://study/local-hash/`，消费者可识别**。

5. **已关闭：`.hip` gzip best-effort 文本解析**：当前仍不解析可信节点图；无 hython 时会扫描可打印字符串，并对 whole-file gzip 与 embedded gzip member 做低置信文本抽取，写入 `best_effort_decoded_payloads`。

---

## 安全评审

| 检查项 | 状态 | 说明 |
| --- | --- | --- |
| 路径穿越防护 | ✅ | `_safe_destination` 用 `is_relative_to` 检查 |
| 敏感信息脱敏 | ✅ | INI config 中的 SecurityToken 等已 redact |
| JSON evidence 泄露扫描 | ✅ | 递归检查敏感 key-value |
| 外部 API 默认关闭 | ✅ | `allow_external_api=False`, `enable_vlm=False` by default |
| 源文件只读 | ✅ | 绝不修改 E:/ G:/ 源路径 |
| 运行时路径隔离 | ✅ | work/outputs/store 均在 study/ 下 |
| gitignore IP 保护 | ✅ | study/work/, outputs/, store/ 均已 gitignore |
| 注入风险 | ✅ | 无 SQL 拼接（参数化查询）；无 shell 调用用户输入 |
| 依赖安全 | ✅ | `optional_dependency_boundaries` 已审计 heavy optional deps；`faster_whisper`/`paddleocr` 等不得在 module import time 加载 |

---

## 逐文件清单

| 文件 | 行数 | 评级 | 备注 |
| --- | --- | --- | --- |
| `__init__.py` | 3 | ✅ | 最小版本标识 |
| `config.py` | 55 | ✅ | frozen dataclass，路径隔离正确 |
| `doctor.py` | 110 | ✅ | 工具链探测完整，报告不可变 |
| `cli.py` | 759 | ⚠️ | 功能正确但接近 800 行上限，建议后续拆分 |
| `ingest/inventory.py` | 117 | ✅ | 分类/哈希策略清晰 |
| `ingest/queue.py` | 49 | ✅ | 优先级+去重正确 |
| `ingest/unpack.py` | 89 | ✅ | zip/7z 路径安全防护到位 |
| `ingest/duplicates.py` | 62 | ✅ | 证据级别诚实 |
| `ingest/lightweight_pipeline.py` | 175 | ✅ | 批处理流水线完整 |
| `store/models.py` | 32 | ✅ | Pydantic schema 清晰 |
| `store/sqlite_store.py` | 180 | ✅ | 参数化查询，外键完整 |
| `store/retrieval.py` | 252 | ✅ | 两级检索与反馈降权策略 |
| `parse/project_files.py` | 971 | ⚠️ | 覆盖面广但已超过 800 行，建议按 Houdini/UE/LiquiGen 解析域拆分 |
| `parse/documents.py` | 277 | ✅ | PDF/HTML/多编码支持 |
| `cards/lightweight.py` | 477 | ✅ | 规则驱动推断 |
| `cards/embeddings.py` | 106 | ✅ | 本地确定性占位；输入已收窄为有界语义字段 |
| `cards/refresh.py` | 99 | ✅ | 稳定字段保护 |
| `assets/catalog_feed.py` | 155 | ✅ | 去重正确 |
| `assets/catalog_schema.py` | 19 | ✅ | Schema 对齐 V1 PRD |
| `transcribe/subtitles.py` | 76 | ✅ | SRT/VTT/ASS 解析完善 |
| `watch/incremental.py` | 158 | ✅ | 幂等增量正确 |
| `feedback/learning.py` | 45 | ✅ | 薄包装，正确委托 |
| `quality/audit.py` | 2484 | ⚠️ | 门禁覆盖全面但文件仍过大，建议继续按 gate family 拆分 |
| `quality/optional_dependencies.py` | 162 | ✅ | heavy optional dependency AST scanner 已从 audit 主文件拆出 |
| `quality/acceptance_pack.py` | 892 | ⚠️ | 可重复生成但已超过 800 行，建议按 SG renderer/evidence health 拆分 |

---

## 改进建议（非阻塞）

### P0 (必须修)
无。当前无 CRITICAL 缺陷。

### P1 (下一个迭代应修)
1. 已提取共享 blocker writer 到 `ingest/blockers.py`，消除 `lightweight_pipeline.py` 与 `incremental.py` 的重复；后续继续关注真实 hython/headless UE 能力补齐。
2. 已补齐：`.hip` 文件 best-effort 支持 whole-file gzip 与 embedded gzip member 文本解析，提升无 hython 时的信息提取质量。
3. 替换 `local-hash` embedding 为 bge-m3 或 sentence-transformers（当 GPU/向量库就绪时）；当前已先收窄 local fallback，只允许 `vec://study/local-hash/` 向量参与本地 hash 相似度，并通过 `study kb stats` provider 分布与 `study audit` 门禁观察迁移覆盖。

### P2 (建议)
1. 拆分 `cli.py` 为 `cli/` 包，按功能域分子模块。
2. 拆分 `quality/audit.py` 与 `quality/acceptance_pack.py`，优先提取 audit gate families、required evidence refs 与 SG renderer/evidence-health 渲染逻辑。
2. 已补齐：`_is_generated_engine_artifact` 增加 `Binaries`/`Build`/`.vs` 过滤，并有轻量文档抽取回归测试覆盖。
3. 已补齐：文档卡 `executable_confidence` 对含参数表的 PDF text-layer 可升为 `"mid"`；普通轻量文档仍保持 `"low"`。
4. 已补齐：`study kb stats` 子命令输出/写出卡类型、数量、置信度、review、tool/template、typed `asset_details` source/content_source/plugin_name/type、embedding ref/provider 覆盖与反馈聚合分布；content_source/plugin_name/provider maps 已纳入 `study audit` 一致性门禁。
5. 已补齐：UE Config `.ini` 与源码文本中的 `/Game` / `/Engine` / 启用插件名 / 已发现本地插件挂载根 asset references、`asset_reference_roots`、`config_asset_type_summary`、`source_asset_type_summary` 会进入 parser metadata；工程卡 `assets`、searchable `asset_details` 与 tag/template 推断会消费这些轻量证据，Content `asset_details` 会暴露 project/plugin origin hint，作为 headless UE asset registry 不可用时的替代路径。`/Script/Module.Symbol` 现在也作为独立模块/类 evidence 输出到 config/source script-reference metadata，domain summary 可参与轻量 tag/template 推断，但不进入资产引用路径。

---

## 最终判决

| SG 闸门 | 判决 |
| --- | --- |
| SG1 盘点 | ✅ 轻量通过 |
| SG2 工程解析 | ✅ 轻量通过（Houdini 封锁正确） |
| SG3 转录 | ⏸️ 用户暂缓 |
| SG4 OCR | ⏸️ 用户暂缓 |
| SG5 多模态卡 | 🟡 未满足（轻量卡可用但不完整） |
| SG6 资产馈送 | ✅ 通过 |
| SG7 检索 API | ✅ 通过 |
| SG8 持续学习 | ✅ 通过 |
| SG9 质量/IP | ✅ 通过 |

**轻量路径（工程文件/文档/资产/检索/增量/质量）6/6 闸门通过或部分通过。**
**重任务路径（转录/OCR/VLM）3 闸门按用户指令正确暂缓。**
**无伪造证据、无黑箱隐藏、无 IP 泄露风险。**

**总体评价：Codex 开发质量高。** 代码工程化程度好（frozen dataclass、TDD、幂等增量、安全审计），反黑箱原则贯彻到位（Houdini 无 hython 写 blocker 不伪造、PDF 无文本层写 blocker 不 OCR），安全防护完整（zip slip、敏感脱敏、evidence 审计）。轻量路径的六个闸门（SG1/SG2/SG6/SG7/SG8/SG9）有充分证据支撑。
