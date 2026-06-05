# HANDOFF · 持续学习知识引擎（study）

> 这是给**后续 Opus 会话**的自动交接。读完本文即可接手，无需人工交接。
> 最后更新：2026-06-05 ｜ 维护：每轮结束时更新「当前状态」与「下一步」两节。

---

## 1. TL;DR（你接手的是什么）

本工程把用户**几百 GB 的教学/工程/资产资料**，转成 amara_local 插件可检索、可执行、可复利的知识。它是 [amara_local 平替](../UE-AMARA/opus-research/HANDOFF.md) 的**知识供给侧**。核心要解决用户的担忧：**字幕转录只能拿旁白、拿不到视频里的 UE 操作**。

## 2. 当前状态（事实，勿夸大）

| 项 | 状态 |
| --- | --- |
| PRD + 任务清单 | ✅ 完成（`study/PRD.md`、`study/TASK-BACKLOG.md`） |
| 源资料盘点 | ✅ 完成（实测六目录，见 PRD §2） |
| **代码（study/ingest/parse/...）** | 🟡 已启动：S01/S02/S03 完成；RedefineFX 轻量 S04/S05/S06 跑通；月神/方舟小包已试跑；小行星 S09 catalog 已产出且 amara_local 可读；S16 轻量工程/文档模板候选可用但非完整多模态卡；S17 只读联调、payload 检索与本地 embedding 兜底检索可用；S18 增量轻量路径与派生卡刷新可用；S19 本地反馈回写可用 |
| Codex 处理几百 G | 🟡 仅轻量工程/文档路径启动；视频转录/OCR/VLM 暂缓 |
| Opus 验收 | ⏳ 未开始 |

**一句话**：基础包、doctor、SQLite schema、轻量 inventory/queue/unpack/doc/project inspector、文本层 PDF 抽取、GB18030/HTML 轻量文档抽取、`.uproject` 轻量清单、archive 批处理、资产候选编目、本地 kb query、amara_local 只读消费端、payload 检索、本地 embedding 兜底检索、轻量工程/文档模板候选、轻量增量 ingest、派生卡刷新/低信号文档 prune、S10 现成字幕复用解析和 S19 本地反馈回写已建立；RedefineFX 7 个 zip 已全部轻量处理（5 张 LiquiGen 工程卡 + 3 个 FBX 资产候选，0 blocker），韩国方舟 C02 PDF 文本层已能推断 Houdini VAT 模板候选，月神/方舟小型工程包已跑出资产/文档卡与 hython blockers，G 盘 UE 工程已跑出 filename-level Content/Config 清单，小行星资产目录已产 74 条共享记录并被 amara_local 查询命中。下一步扩大工程包覆盖或做验收材料，不启动视频转录。

### 本轮新增证据

- `study doctor --json` 可报告六个源目录与工具链；外部 API/VLM 默认关闭。
- `study/outputs/lightweight/all_sources_summary.json` / `all_sources_queue.json`：默认六源轻量盘点 1109 个文件，轻量队列 117 项（34 project_zip、1 project_file、3 doc、2 pdf、77 asset），视频/音频未入队。
- `study/outputs/lightweight/houdini_duplicate_layout_report.json`：`E:\panbaidu\Houdini more特效第五期` 与 `E:\panbaidu\houdini教程\Houdini more特效第五期` 轻量目录对比，444/444 文件相对路径与大小一致，总字节相同；证据级别为 `relative_path_ext_size`，未对 46GB 视频做完整内容哈希。
- `study/outputs/lightweight/redefinefx_inventory.json`
- `study/outputs/lightweight/redefinefx_summary.json`
- `study/outputs/lightweight/redefinefx_queue.json`
- `study/outputs/lightweight/redefinefx_archive_reports/summary.json`：RedefineFX 7/7 archives done，5 cards，3 assets，0 blockers。
- `study/outputs/lightweight/redefinefx_asset_catalog.json`：RedefineFX FBX 候选资产共享记录。
- `study/outputs/lightweight/redefinefx_kb_query_water_attack.json`：本地检索命中 `project/58_Water_Attack/d8b00992a090`。
- `study/outputs/lightweight/moon_archive_reports/summary.json`：月神轻量 archive 批处理证据；`.hip/.hiplc` 无 hython 写 blocker。
- `study/outputs/lightweight/ark_archive_reports/summary.json`：方舟轻量 archive 批处理证据；`.hip/.hiplc` 无 hython 写 blocker。
- `study/outputs/lightweight/all_sources_archive_reports/summary.json`：默认全源轻量 archive 批处理证据，34 个 archive 中 22 个 done、12 个 blocked、7 张卡、198 个资产记录；未触发视频转录、OCR 或 VLM。
- `study/outputs/lightweight/asteroids_asset_catalog.json`：小行星资产 74 条共享记录，mesh 记录引用现有 PVW 图。
- `study/outputs/lightweight/amara_local_integration_evidence.json`：`amara_local.knowledge.retrieve` 命中 RedefineFX 水攻击卡，`amara_local.assets.catalog` 命中小行星 FBX。
- `study/outputs/lightweight/amara_local_all_sources_asset_query.json`：`amara_local.assets.catalog` 可合并读取多个 Study asset catalog 并按 `source.content_hash` 去重；小行星 catalog + 全源 catalog 合并后 199 条记录，`fountain fbx` 命中 `/Game/AI_Assets/fountain`。
- `study/outputs/lightweight/g_liquigen_azielarts_payload_query.json`：`study kb query --include-payload` 查询 `RayTracing EditorStartupMap` 命中 `project/AzielArts_Material/be4b24c519e3`，返回 `project_graph` 中 UE Config `entries_count=191`、`map_references=3`，敏感键 `SecurityToken` 为 `<redacted>`；amara_local `retrieve_techniques()` 默认可返回同类 payload，消费端可直接读取工程配置/资产/模板字段。
- `study/outputs/lightweight/redefinefx_template_query_water_attack.json`：`niagara water_attack` 查询命中 `project/58_Water_Attack/d8b00992a090`，`technique_tags` 含 `fx.water_attack`，`maps_to_templates` 含 `niagara.water_attack`，`embedding_ref` 为本地 `vec://study/local-hash/...`。
- `study/outputs/lightweight/redefinefx_embedding_fallback_query.json`：`water attack impact` 在严格全 token 检索为空时走本地 `local-hash` embedding 兜底，命中 `project/58_Water_Attack/d8b00992a090`，`matched_fields` 含 `embedding`。
- `study/outputs/lightweight/ark_pdf_template_query_vat_houdini.json`：`houdini vertex animation texture` 查询命中韩国方舟 C02 PDF 卡 `doc/C02-Vfx-艺术家-李基成7-讲课资料-Master/34a9e1a9f4a9`，`tools` 含 `Houdini`，`technique_tags` 含 `doc.houdini`/`fx.vertex_animation_texture`，`maps_to_templates` 含 `houdini.vertex_animation_texture`。
- `study/outputs/lightweight/store_refresh_cards_summary.json`：`study refresh-cards --project-root .` 对当前真实 store 做派生字段刷新，`cards_total=14/cards_refreshed=14/cards_skipped=0`；刷新路径已覆盖 repo 根相对 `study/work/...` 与 study 根相对 `work/...` 旧 source 记录，不伪造结果。
- `study/outputs/lightweight/g_liquigen_template_query_material_lookdev.json`：`material_lookdev ray_tracing` 查询命中 `project/AzielArts_Material/be4b24c519e3`，`maps_to_templates` 含 `ue.material_lookdev`、`ue.level_map_setup`、`ue.render_ray_tracing`，payload assets 为 200 条 UE filename sample，`embedding_ref` 为本地 `vec://study/local-hash/...`。
- `study/outputs/lightweight/redefinefx_incremental_summary_first.json` / `redefinefx_incremental_summary_second.json`：增量 ingest 首跑吸收 7 项，二跑跳过 7 项且不重算。
- `study/outputs/lightweight/ark_incremental_summary_first.json` / `ark_incremental_summary_second.json`：韩国方舟轻量增量首跑吸收 17 项（1 张文档卡、29 个资产记录，PDF 写 blocker），二跑跳过 17 项且不重算。
- `study/outputs/lightweight/g_liquigen_incremental_summary_first.json` / `g_liquigen_incremental_summary_second.json`：G 盘 `LiquiGen实时流体&UE5` 轻量增量首跑吸收 14 项（9 张卡、6 个资产记录、7 个 archive done），二跑跳过 14 项且不重算。
- `study/outputs/lightweight/g_liquigen_incremental_reports/summary.json`：归档学习摘要保持首跑的 7 个 archive；已加回归测试保证 no-op 增量不再把既有 archive summary 覆盖成 0。
- `study/outputs/lightweight/g_liquigen_azielarts_uproject_manifest.json` / `g_liquigen_azielarts_uproject_learning_evidence.json`：G 盘 `AzielArts_Material 5.6` `.uproject` 本地轻量清单，UE 5.6、启用 `ModelingToolsEditorMode`/`PCG`、4 个 config、227 个 UE 资产文件名（223 asset、4 map，样本 200 条并标记 truncated）；Config `.ini` 摘要抽取 13 个 section、191 个 key/value 条目、3 个地图引用，敏感键值如 `SecurityToken` 写 `<redacted>`；新增 UE 文件名前缀/路径级资产类型摘要：audio=71、blueprint=4、map=4、material=5、material_function=20、material_instance=13、pcg_graph=16、static_mesh=10、texture=53；`.uplugin` descriptor 轻量摘要现可提取 FriendlyName、版本、分类、模块和启用插件依赖，descriptor 中的 Niagara 依赖可驱动 `ue.niagara -> niagara.fx_system`；`PCG`、`RayTracing EditorStartupMap` 与 `blueprint texture audio` 查询命中 `project/AzielArts_Material/be4b24c519e3`；未运行 headless UE。
- `.uproject` Source 规则摘要：本轮新增扫描 `Source/**/*.Build.cs` 与 `Source/**/*.Target.cs`，只读文本、不执行 C# 或 UE；Build.cs 提取模块名、public/private/dynamic 依赖，Target.cs 提取目标名、TargetType 和 ExtraModuleNames。Build.cs 里的 `Niagara` 依赖会进入 metadata，并可驱动工程卡标记 `ue.niagara` 与模板候选 `niagara.fx_system`。
- `.uproject` C++ 源码摘要：本轮新增扫描 `Source/**/*.cpp|*.h|*.hpp|*.inl` 等文本源码文件，只读、不编译；提取 Niagara/Material/StaticMesh/Blueprint 等常见 UE API token 与 `/Game/...` 资产引用。源码 API 信号会进入工程卡模板推断，源码资产引用会并入卡片 `assets`，供 amara_local 只读检索。
- `study/outputs/lightweight/g_liquigen_ue_asset_type_query_blueprint_texture_audio.json`：`blueprint texture audio` 查询命中 `project/AzielArts_Material/be4b24c519e3`，返回 `ue.blueprints`、`ue.textures`、`ue.audio`、`ue.pcg` 等轻量标签与 `ue.blueprint_setup`、`ue.texture_material_pipeline`、`ue.audio_cue_setup`、`ue.pcg_scatter` 等模板候选。
- `study/outputs/lightweight/houdini_best_effort_inspection_evidence.json`：无 hython 时 Houdini `.hip/.hiplc/.hda` 仍标 `blocked`，但本地 best-effort 只扫描前 2MB 并提取低置信度可打印字符串摘要；当前 `study/work` 发现 15 个 Houdini 文件，抽样 8 个，首样本 `status=blocked/confidence=low/best_effort_strings_count=15201`。archive blocker 新增 `Lightweight Inspection` 段，不伪造节点图。
- `study/outputs/lightweight/rebelway_srt_extract_sample.json`：现成 `.srt` 字幕复用样本，归一化出 170 个带起止时间 narration 片段。
- `study/outputs/lightweight/rebelway_srt_kb_query_noise.json`：本地 KB 查询命中 `subtitle.reuse` 字幕卡 `doc/B-010-噪声控制noise controls-中文/3b7c5a887078`。
- `study/outputs/lightweight/ark_pdf_text_layer_learning_evidence.json`：韩国方舟 2 份 PDF 通过本地文本层抽取入库；检索会归一化 `V\nA\nT` 这类 PDF 断行 token，`VAT Houdini` 可命中 C02 PDF 卡；没有启用 OCR。
- 轻量文档抽取现支持 UTF-8/GB18030/GBK/Big5 本地解码 fallback，`.html/.htm` 会用标准库抽 visible text 并优先用 heading/title；空文档、UE `Intermediate`/`Saved/ShaderDebugInfo` 等生成物、`免责声明`/disclaimer 文档会写 blocker/跳过，不再伪装成技法卡。已用 `refresh-cards --prune-invalid` 从当前 store 移除 `doc/DDCKey-Editor/0bbcac77f392`、`doc/extra_urls/6bf2dd5ff5a5`、`doc/免责声明/bcafc5891d91`，当前 `store_refresh_cards_summary.json` 为 `cards_total=11/cards_refreshed=11/cards_skipped=0/cards_pruned=0`。
- `study/outputs/lightweight/default_source_subtitle_discovery.json`：当前默认六源未发现独立 `.srt/.vtt/.ass/.ssa/.smi/.lrc` 字幕文件；韩国方舟“原声字幕”目前是视频目录，不能当作轻量字幕复用。
- `study/outputs/STUDY-audit.json` / `study/outputs/STUDY-audit.md`：`study audit` 质量/IP 审计为 `pass`，覆盖 local-first、外部 API/VLM 关闭、runtime 路径在 `study/`、gitignore runtime/IP 保护、六源存在、关键 evidence 存在且为可解析 JSON object，并确认 20 个 blocker 报表含 source/kind/content_hash/reason、165 个 JSON evidence 文件无未脱敏敏感值；默认锁住 18 个关键 evidence artifact（覆盖 acceptance pack 非 audit 输入与 SG1 duplicate-layout 证据），会对 missing/empty/invalid/non-object evidence 给出 warn；本轮 `python -m pytest -q` 为 142 passed，覆盖率命令为 92 passed / total 91%。
- `study/outputs/STUDY-acceptance-pack.md`：由 `study acceptance-pack` 可重复生成；按 SG1–SG9 串起轻量证据，SG2 已纳入全源轻量 archive 汇总，SG6 已纳入合并 asset catalog 查询证据；新增 `Evidence Health` 段与 JSON `evidence_issues` 字段，真实当前生成结果为 0 个 required evidence 问题；并明确 SG3 转录、SG4 OCR、SG5 多模态卡因当前用户指令暂缓/未满足。
- `study/outputs/lightweight/water_attack_feedback_record.json`：本地记录 RedefineFX 水攻击卡被 `niagara.water_attack` 模板使用并通过 review。
- `study/outputs/lightweight/water_attack_feedback_query.json`：反馈后查询 `Water Attack` 命中同一卡，`feedback_score=3.5`，卡片已标为 `curated`。
- `study/store/study.sqlite`：已写入 RedefineFX 工程卡。

## 3. 关键判断（接手必须先懂这条）

资料**不全是视频**。实测发现大量**工程文件（.hip/.uproject 在 zip 内）**——RedefineFX 7 个水攻击工程、月神 18 个攻击动效工程、方舟 14 个工程。**工程文件本身就是结构化操作知识，优先解析，无需逆向视频。** 视频里拿不到的操作用 OCR（界面文字）+ 选择性 VLM 近似补。`TechniqueCard.executable_confidence` 字段编码此事：工程=high、旁白+OCR=mid、仅视频=low。

## 4. 源资料地图（只读，绝不修改）

| 路径 | 内容 | 优先级 |
| --- | --- | --- |
| `E:\panbaidu\RedefineFX LiquiGen工程` | 7 工程 zip（水攻击/水门/喷泉…） | **最高** |
| `E:\panbaidu\月神三彩世界` | 152 视频 + 18 工程 zip（攻击动效） | **高**（对齐 V1 种子） |
| `E:\panbaidu\韩国方舟第九期` | 54 mp4 + 工程 + **现成字幕** + pdf | 高（省转录） |
| `G:\LiquiGen实时流体&UE5` | 69 mp4 + UE 工程 + 配音 | 高 |
| `E:\panbaidu\Houdini more特效第五期`（**有重复一份** `houdini教程\` 下） | 444 mp4 | 中（去重） |
| `E:\panbaidu\小行星资产` | 70 tif + obj + fbx | 直接进 amara_local 目录 |

## 5. 处理策略：分层多模态抽取（PRD §3）

- **Tier A 工程文件解析**（.hip 用 hython、.uproject 用 headless UE/MCP）→ high 置信技法卡。**先做。**
- **Tier B 转录**：复用现成字幕，没有的才 faster-whisper（GPU）。
- **Tier C 帧采样 + OCR**：ffmpeg 场景检测 + PaddleOCR 抽节点名/参数值。
- **Tier D 选择性 VLM**：仅高价值段，默认本地。
- 多模态时间对齐 → 技法步骤时间线。

## 6. 不可逾越的红线

- **源只读**：不改/删 `E:\` `G:\`；处理到 `study/work/`。
- 本地优先；密钥 env；结果仅落本地（`study/{work,store,cache,frames}/` 已 gitignore，**勿提交 IP 内容**）。
- IP 私用，不外发、不重打包分发课程内容。
- 内容哈希幂等（识别 Houdini 重复目录）；断点续跑。
- 反黑箱：失败写 `study/outputs/blockers/<item>.md`，不伪造卡片。

## 7. Opus 进来该做什么

- **先读根入口**：`../OPUS_REVIEW_HANDOFF.md` 是本轮评审接入的总入口，明确暂停点、阅读顺序和哪些证据只在本机 `study/outputs/` 中。
- **当前优先级**：用户已明确“视频转录成文本的繁重任务先不做，先学习轻量的工程文件、文档内容”。后续会话不要直接启动 S11/S12/S13/S14；先继续 S04/S05/S06/S07/S08 的轻量工程/文档路径。
- **若继续执行**：`src/amara_local/knowledge/retrieve.py` 与 `src/amara_local/assets/catalog.py` 已有只读消费端；`retrieve_techniques()` 默认包含 `project_graph`/`narration`/`assets`/`maps_to_templates`/`embedding_ref` payload，CLI 侧用 `study kb query --include-payload` 显式输出完整字段；检索语料包含 `maps_to_templates` 和 `assets`，严格词面匹配为空时会用本地 `local-hash` embedding 加部分字段命中兜底。`study ingest --incremental` 已有轻量状态文件，`.srt/.vtt/.ass/.ssa` 可复用成带时间戳 narration，普通文档支持 GB18030/GBK/HTML visible-text 轻量抽取，文本层 PDF 可本地抽取入库并从文本推断 Houdini/VAT/noise 等轻量模板候选；空文档、免责声明和 UE 生成缓存文本会被 blocker/跳过。`.uproject` 可生成 filename-level UE 清单、UE 资产类型摘要、Config `.ini` 摘要（敏感键值 redacted）、本地 `.uplugin` descriptor 摘要、`Source/**/*.Build.cs` / `Source/**/*.Target.cs` 的源码规则摘要，以及 `Source/**/*.cpp|*.h|*.hpp|*.inl` 的 C++ API/资产引用摘要；工程卡会从这些轻量信号推断模板候选并写入本地 `local-hash` embedding，Build.cs 里的 `Niagara` 依赖和源码里的 `UNiagaraFunctionLibrary`/`UNiagaraSystem` 都能驱动 `ue.niagara -> niagara.fx_system`，源码 `/Game/...` 引用会并入卡片 `assets`。`study refresh-cards --prune-invalid` 可用当前推断规则刷新已有 store 卡片、保留稳定 card_id/embedding_ref，并显式移除当前规则拒绝的低信号文档卡；`study feedback record` 可把 card/template 使用反馈写入本地 SQLite 并影响检索排序。下一步可继续扩大月神/方舟/G 盘工程包覆盖，或准备 S20/S21 验收材料；`.hip/.hda/.hiplc` 无 hython 时继续写 blocker，并保留低置信度字符串摘要，不伪造节点图。
- **若 Codex 跑过**：读 `study/outputs/STUDY-acceptance-pack.md`（S21 产物），按 **PRD §9 SG1–SG9** 逐条验收：
  - SG1 盘点去重 · SG2 工程解析出 high 卡 · SG3 转录 · SG4 OCR · SG5 多模态卡 · SG6 资产馈送 amara_local · SG7 跨工程检索联调 · SG8 增量学习 · SG9 质量/IP。
  - 当前轻量验收包只可支持 SG6/SG7/SG8/SG9 的轻量通过判断；SG3/SG4/完整 SG5 按用户指令暂缓，不能为凑数判通过。
  - 验收报告落 `claude-review/`。**不得为凑数接受低质卡片**。

## 8. 跨工程关系（与 amara_local 的契约）

- 本工程产 `study/store/`（sqlite + 向量库）；amara_local `knowledge/retrieve.py` 只读消费。
- 技法卡 schema = PRD §7 `TechniqueCard`（扩展 V1 PRD §7.2）。
- 资产编目写入 amara_local 共享目录格式（V1 FR-1）。
- 两工程 backlog 可**并行通宵跑**，互不阻塞。
- 本工程**取代并扩展** V1 的 C3/FR-3。

## 9. 未决 / 下一步

- [x] Codex 启动 S01/S02/S03，完成工程骨架、doctor、schema/store。
- [x] RedefineFX 7 个 zip 轻量批处理完成：5 张工程卡、3 个资产候选、0 blocker。
- [x] 月神/方舟小型工程 zip 轻量试跑：已输出 archive summary、资产候选与 hython blockers。
- [x] 默认全源轻量 archive 批处理完成：34 个 archive 中 22 个 done、12 个 blocked、7 张卡、198 个资产记录；验收包 SG2 已接入该汇总。
- [x] 小行星资产 S09 Study 侧 catalog：74 条共享记录。
- [x] S09/SG6 多 catalog 资产消费：amara_local 可合并小行星 catalog 与全源 asset catalog，按 content_hash 去重后查询命中工程包资产 `/Game/AI_Assets/fountain`。
- [x] amara_local 最小只读联调：知识卡和资产 catalog 均可查询。
- [x] S18 轻量增量路径：RedefineFX/韩国方舟首跑吸收、二跑跳过已验证。
- [x] S18 G 盘轻量增量路径：`LiquiGen实时流体&UE5` 首跑吸收 14 项、二跑跳过 14 项；no-op 二跑不覆盖既有 archive summary。
- [x] S08 UE `.uproject` 轻量解析：G 盘 `AzielArts_Material 5.6` 已产 Config/Content 文件名级清单、Config `.ini` 摘要与本地 `.uplugin` descriptor 摘要；已新增 Source Build/Target 规则文件文本摘要，可提取模块依赖、Target 类型和额外模块；本轮继续新增 C++ 源码 API/资产引用摘要，可由 Build.cs Niagara 依赖或源码 Niagara API 驱动 `ue.niagara -> niagara.fx_system`；完整 asset registry 仍待 headless UE/MCP。
- [x] S10 现成字幕复用基础路径：`.srt/.vtt/.ass/.ssa` 归一化为带时间戳 narration，并可入库检索；当前默认六源未发现独立字幕文件。
- [x] 文档内容：文本层 PDF 可本地轻量抽取；普通文本支持 GB18030/GBK/HTML visible-text 轻量抽取；空文档、免责声明和 UE 生成缓存文本会 blocker/跳过；韩国方舟 2 份 PDF 已入库并可通过 `VAT Houdini` 查询命中；扫描/不可读 PDF 仍 blocker，不启用 OCR。
- [x] S19 本地反馈回写基础路径：card/template 使用反馈可写入 SQLite，review 通过会标记 `curated`，检索会带 `feedback_score` 加权。
- [x] 默认六源轻量 inventory/queue 证据：已输出 `all_sources_summary.json` / `all_sources_queue.json`；Houdini 重复目录已输出轻量 `relative_path_ext_size` 证据。
- [x] S20 基础质量/IP 审计：`study audit` 可生成 JSON/Markdown 报告，真实项目审计当前为 `pass`，并覆盖 blocker 报表完整性、JSON evidence 敏感值脱敏检查与 expected evidence 健康检查；最终 SG9 仍需纳入 Opus 验收包。
- [x] S21 验收包草案：`study acceptance-pack` 可重复生成 `study/outputs/STUDY-acceptance-pack.md` 并串起 SG1–SG9 当前证据；验收包会显式报告 missing/empty/invalid/non-object required evidence；重任务闸门仍按 deferred/not satisfied 标注。
- [x] S16 轻量模板候选 + 本地 embedding：工程卡可根据文件名/插件/Config/Content 路径推断 `maps_to_templates`，文档/字幕卡可根据文本层内容推断 Houdini/VAT/noise 等轻量模板候选，可通过模板候选或资产路径检索，并写入 `vec://study/local-hash/<card_id>` 与 SQLite 64 维本地向量；完整多模态卡仍未完成。
- [x] S18 派生卡刷新：`study refresh-cards` 可对现有 store 重新派生工程/文档卡字段与本地 embedding，保留原 `card_id`/`embedding_ref`，缺源项写入 skipped 原因。
- [x] 最快复利闭环：RedefineFX 水攻击工程已入本地 kb query，并可被 amara_local `knowledge.retrieve` 查到。
- [x] S17 payload/兜底检索：UE `AzielArts_Material` 卡可通过 `RayTracing EditorStartupMap` 命中，并返回 Config/Content 轻量 payload 给 amara_local 消费；RedefineFX 水攻击卡可在 `"water attack impact"` 这类多余 token 查询下通过本地 embedding 兜底命中。
- [ ] 首轮跑完 Opus 按 SG1–SG9 验收。

## 10. 记忆与背景

项目记忆：`study-knowledge-engine`、`amara-local-replacement`、`user-profile`、`ue58-mcp-governance`。设计依据见本工程 `PRD.md` 与 `../UE-AMARA/opus-research/05`、`06`。
