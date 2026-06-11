# 持续学习知识引擎（Study）· Codex 开发任务清单

版本：V1.0-draft ｜ 日期：2026-06-05 ｜ 配套：[PRD.md](PRD.md)
执行：Codex（与 `amara-local/src/amara_local/` 并行通宵）｜ 验收：Opus（PRD §9 闸门 SG1–SG9）

---

## 0. Codex 自驱动运行手册（先读）

**工作方式**：按 Epic/Task 顺序逐个突破，每个 Task 自包含可验收（目标/产物/验收/依赖/DoD）。

**铁律（违反即回滚该 Task）**：
1. **源只读**：绝不改/删 `E:\` `G:\` 源文件；一律解压/处理到 `amara-study/study/work/`。
2. **TDD + ≥80% 覆盖**（纯逻辑部分）：先测试后实现。
3. **本地优先**：转录/embedding/VLM/OCR 默认本地；密钥走 env；结果只落 `amara-study/study/`。
4. **幂等**：内容哈希去重（务必识别 Houdini 两份重复目录为同一内容）；断点续跑，不重算。
5. **分层处理**：先做高价值/低成本（Tier A 工程解析、盘点、字幕复用），再做 Tier C OCR、最后 Tier D VLM。**不要一上来无脑转录几百 G。**
6. **反黑箱**：解析/转录失败写 `amara-study/study/outputs/blockers/<item>.md`（含路径/工具/错误），跳过继续，不伪造卡片、不无脑重试。
7. **IP**：不外发、不重打包分发任何课程内容。

**并行说明**：本工程与 `amara-local/src/amara_local/` 是两套 backlog，可同时通宵跑。本工程产出 `amara-study/study/store/`，amara_local 只读消费（契约见 PRD §5）；store 未就绪时 amara_local 用 fixture，不互相阻塞。

**环境自检（S0 必做）**：探测 `ffmpeg` / `faster-whisper`(GPU) / `PaddleOCR` 或 `tesseract` / `hython`(Houdini) / headless UE / 7z-unzip 是否可用；缺哪个就把依赖它的 Tier 标 blocked，先做能做的。

**每 Task 完成**：跑验收命令 → 绿 → `git commit`（中文）→ 勾选 → 下一个。

**当前执行偏移（2026-06-05）**：真实源视频转录、OCR/VLM 等重任务仍需用户显式授权；Phase V1 授权片段/fixture 闭环已开放。默认 inventory 会分类视频/音频但不完整哈希、不入轻量队列，避免误触发几百 GB 转录/处理。

---

## Epic S0 · 脚手架与契约

- [x] **S01 工程骨架**：建 `amara-study/study/`（`ingest/ parse/ transcribe/ vision/ align/ cards/ assets/ store/ watch/ feedback/ cli.py`）、`tests/`、`work/`、`outputs/`、依赖锁定（ffmpeg-python、faster-whisper、paddleocr/pytesseract、chromadb/sqlite-vec、sentence-transformers、py7zr/zipfile）。
  - 验收：`pytest` 空测试绿；`pip install -e .[dev]` 成功。DoD：骨架可跑。
- [x] **S02 config + 环境自检**：`config.py`（本地优先开关、路径白名单=六个源目录、work/outputs/store 路径、VLM/外部 API 默认关）；`doctor` 命令探测工具链并报告。
  - 验收：`study doctor` 输出各依赖可用性；源路径只读校验。依赖：S01。
- [x] **S03 存储与契约**：`store/`（sqlite 卡表 + 向量库），定义 `TechniqueCard`/`IngestItem` schema（PRD §7）与 amara_local 共享的资产目录写入格式。
  - 验收：写/读一张 dummy 卡；schema fixture 回归。依赖：S02。

## Epic S1 · 盘点·分类·去重（Tier 0，先做）

- [ ] **S04 inventory 扫描**：`ingest/inventory.py` 遍历六个源目录，记录 path/size/ext/content_hash，分类 kind（video/project_zip/asset/subtitle/pdf/audio）。
  - 验收：**SG1**——产出全量盘点表 + 分类统计；识别 `Houdini more特效第五期` 两份为重复（hash 相同）。依赖：S03。
  - 当前证据：已完成轻量分类器；RedefineFX、月神、方舟实盘输出 inventory/summary/queue 到 `amara-study/study/outputs/lightweight/`。默认六源轻量盘点已输出 `all_sources_summary.json` / `all_sources_queue.json`：1109 个文件，重复 17，视频 719 只分类不入队。`Houdini more特效第五期` 与 `houdini教程\Houdini more特效第五期` 已输出轻量重复证据：444/444 文件相对路径与大小一致，总字节相同，见 `houdini_duplicate_layout_report.json`。完整 SG1 仍未做 46GB 视频内容哈希。
- [ ] **S05 队列与去重**：`ingest/queue.py` 生成 IngestItem 队列，内容哈希去重，按 PRD §2 优先级排序（工程>有字幕>攻击动效>其它视频）。
  - 验收：队列去重正确；优先级排序符合预期。依赖：S04。
  - 当前证据：轻量队列默认跳过 video/audio；支持 `--max-bytes` 避免巨型 zip 入队。RedefineFX 7、月神 11、方舟 17 个轻量项已入队；默认六源轻量队列 117 项（34 project_zip、1 project_file、3 doc、2 pdf、77 asset），无 video/audio；`study audit` 的 `all_sources_queue_lightweight_scope` 会在默认轻量队列出现 video/audio 时 fail，`all_sources_queue_integrity` 会在缺 item_id/kind/content_hash、item_id 重复或 kind 不在轻量白名单时 fail，`all_sources_queue_summary_consistent` 会在 queue 数量超过 summary 盘点时 fail。
  - 视频 Phase V2 补充：已新增 `study video batch-plan`，从显式 manifest 生成多片段 pending `VideoJob` 队列和成本摘要；支持单段 `--max-video-minutes`、总量 `--max-total-minutes`，默认拒绝 VLM tier。该命令只计划，不处理视频。
  - 视频 Phase V2 继续补充：已新增 `study video batch-process`，可在 `--max-jobs` cap 下消费 pending queue，要求每个处理 job 显式提供本地 transcript + OCR JSON；成功 job 写 per-job summary、更新 queue status、入库 mid 置信度视频卡并汇总 done/blocked/pending，缺证据 job 写 blocker 而不启动 Whisper/OCR/VLM。fixture 证据见 `amara-study/study/outputs/video/phase_v2_batch_process_summary.json` 与 `amara-study/study/store/video_phase_v2_fixture.sqlite`。
  - 视频 Phase V2 验收补充：已新增 `study video batch-acceptance-pack`，从 processed queue、batch summary、per-job summary、store card、blocker report 生成 BVSG1-BVSG7 Markdown 验收包；mixed fixture 证据 `amara-study/study/outputs/video/VIDEO-V2-batch-acceptance-pack.md` 显示 BVSG1-BVSG7 全 pass，其中 `done cards found in store=1/1`、`blocked jobs with blocker files=1/1`、`vlm_calls=0`。

## Epic S2 · 工程文件解析（Tier A，最高价值）

- [ ] **S06 解压与识别**：`ingest/unpack.py` 把 project_zip 解压到 `work/`，识别内含 .hip/.uproject/.usd/.hda。
  - 验收：RedefineFX 7 zip、月神/方舟工程 zip 解压并列出工程文件类型。依赖：S05。
  - 当前证据：RedefineFX 7/7 zip 已解包/处理；月神轻量队列 11 个 archive 已全部处理并产出 2 张卡、40 个 asset-feed 记录，方舟轻量队列 13 个 archive 已处理 4 个；`.hip/.hiplc` 在无 hython 时写 blocker。summary 见 `amara-study/study/outputs/lightweight/*_archive_reports/summary.json`。
  - 本轮补充：已跑默认全源轻量 archive 批处理，`amara-study/study/outputs/lightweight/all_sources_archive_reports/summary.json` 记录 34 个 archive 中 25 个 done、9 个 blocked、7 张卡、217 个资产记录；`study audit` 的 `all_sources_archive_summary_consistent` 会校验 done+blocked=total、cards 不超过 done，并确认当前 15 个 blocker report 引用可解析；`all_sources_archive_reports_rollup_consistent` 会重算 34 个 per-archive report 并与 summary 对齐（effective 25 done、9 blocked、7 cards、217 assets、15 blocker refs）；`archive_blocker_reports_current` 会拒绝已经不在当前 archive report blocker 列表中的陈旧 item-level blocker，本轮已清理三个月神 asset-only archive 的 stale empty-archive blocker；未触发视频转录/OCR/VLM。
  - 本轮继续补充：`unpack_project_archive()` 支持 `.7z` 工程包的 lazy `py7zr` 解包；若当前环境未安装 `py7zr` 则写明确 blocker，不调用外部工具。`.7z` member 会在解包前复用 `_safe_destination()` 防目录穿越，`.rar` 仍保持 unsupported blocker。回归覆盖 `.7z` 解包列出 `.uproject`/doc，以及恶意 `../` member 在 extraction 前被拒绝。
- [ ] **S07 Houdini .hip 解析**：`parse/houdini_hip.py` 用 hython/hou 导出节点图/参数/依赖；无 Houdini 时最佳努力提取并标 blocker。
  - 验收：**SG2**——≥1 个 .hip（如 `58_Water_Attack`）导出节点+参数，产 `executable_confidence=high` 技法卡。依赖：S06。
  - 当前证据：无 hython 时仍保持 `blocked`，不伪造节点图；已增加低置信度 best-effort 摘要，只扫描每个 Houdini 文件前 2MB，提取可打印字符串样本、扫描字节数、截断标记和 `inspection_confidence=low`，并把 inspection metadata 写入 archive blocker 的 `Lightweight Inspection` 段。真实本地 `amara-study/study/work` evidence 在 `houdini_best_effort_inspection_evidence.json`：发现 15 个 `.hip/.hiplc/.hda`，抽样 8 个，首个样本 `status=blocked/confidence=low/best_effort_strings_count=15201`。本轮补充：parser metadata 与 acceptance-pack summary 已拆分 `hython_status`、`trusted_node_graph_available` 与 `best_effort_confidence`，避免把 hython 可用性误读为 best-effort 证据置信度；完整 SG2 仍待 hython/hou 导出可信节点图/参数。
  - 本轮补充：`.hip/.hiplc/.hda` best-effort metadata 已支持 whole-file gzip 与 embedded gzip member 解码，并把解码器、gzip offset、解码字节数、文本 token 数写入 `best_effort_decoded_payloads`；该路径仍保持 `status=blocked` 与 `inspection_confidence=low`，只提升无 hython 时的 evidence 质量，不伪造 Houdini 节点图。
- [ ] **S08 UE .uproject 解析**：`parse/ue_project.py` 经 headless UE/asset registry 导出 Niagara/材质/资产清单；无 UE 标 blocker（可复用 amara_local MCP）。
  - 验收：≥1 个 UE 工程导出结构或产 blocker report。依赖：S06。
  - 当前证据：已实现 `.uproject` 本地轻量解析：读取 EngineAssociation、Modules、启用 Plugins，并扫描同目录 `Config/*.ini`、`Plugins/*.uplugin`、`Content/**/*.uasset|*.umap` 文件名清单；不会读取 UE 资产二进制，也不需要 headless UE。G 盘 `AzielArts_Material 5.6` 已产 `g_liquigen_azielarts_uproject_manifest.json` / `g_liquigen_azielarts_uproject_learning_evidence.json`：UE 5.6、启用 `ModelingToolsEditorMode`/`PCG`、4 个 config、227 个 UE 资产文件名（223 asset、4 map，payload 样本 200 条并标记 truncated；截断采样策略为 `sorted_prefix_with_type_representatives`，会保留全量 inferred type 的代表项）；新增 Config `.ini` 轻量摘要，抽取 13 个 section、191 个 key/value 条目（样本 120 条，truncated），地图引用 3 条，敏感键值如 `SecurityToken` 会写 `<redacted>`；新增 UE 文件名前缀/路径级资产类型摘要：audio=71、blueprint=4、map=4、material=5、material_function=20、material_instance=13、pcg_graph=16、static_mesh=10、texture=53；新增本地 `.uplugin` descriptor 摘要，提取 FriendlyName、VersionName、Category、CanContainContent、EnabledByDefault、Modules 与启用的插件依赖，descriptor 中的 Niagara 依赖可驱动 `ue.niagara -> niagara.fx_system` 模板候选；`PCG`、`RayTracing EditorStartupMap` 与 `blueprint texture audio` 查询均命中 `project/AzielArts_Material/be4b24c519e3`。完整 Niagara/材质 asset registry 仍待 headless UE/MCP。
  - 本轮补充：`.uproject` 轻量解析已扫描工程根 `Source/` 与插件 `Plugins/**/Source/` 下的 `*.Build.cs` / `*.Target.cs`，不执行 C# 或 UE，只做文本摘要；Build.cs 提取 `module_name`、public/private/dynamic 依赖，Target.cs 提取 `target_name`、`TargetType` 与 `ExtraModuleNames`。Build.cs 中声明的 `Niagara` 依赖会进入工程 metadata，并驱动 `ue.niagara -> niagara.fx_system` 模板候选。
  - 本轮继续补充：`.uproject` 轻量解析已扫描工程根 `Source/` 与插件 `Plugins/**/Source/` 下的 `*.cpp|*.h|*.hpp|*.inl` 等 UE C++ 源码文件，只读文本、不编译；提取 Niagara/Material/StaticMesh/Blueprint 等常见 API token、`/Game`、`/Engine`、启用插件名与已发现本地插件挂载根资产引用，以及 `SetScalarParameterValue`/Niagara variable setter 等参数设置信号，写入 `source_code_files` / `source_code_details`。源码中出现的 `UNiagaraFunctionLibrary`、`UNiagaraSystem`、`UMaterialInstanceDynamic`、`User.SplashStrength` 等可作为工程知识信号；插件 C++ 中的 `UNiagaraComponent`、`UStaticMesh`、`SetNiagaraVariableFloat` 与 `User.*` 参数同样会进入 metadata。源码里的资产引用保留兼容的 `asset_references` 字符串列表，同时新增 `asset_reference_details[]`（`reference` + `inferred_type`）；源码里的 `/Script/Module.Symbol` 会作为模块/类信号写入 `script_references` / `script_reference_details`，并汇总到 `source_script_module_summary` 与 `source_script_domain_summary`；类型还会按 UE 命名前缀/路径规则汇总为 `source_asset_type_summary`，供 amara_local 只读检索消费。
  - 本轮继续补充：Config `.ini` 轻量摘要会在敏感键值 redaction 之后抽取 `/Game`、`/Engine`、启用插件名与已发现本地插件挂载根 asset references，写入 `config_asset_references`，并保留 file/section/key/value/reference/inferred_type 上下文；允许的引用根记录在 `asset_reference_roots`，未知 slash root 仍会忽略；同时会按 UE 命名前缀/路径规则生成 `config_asset_type_summary`，并避免把普通资产误标成 `map_references`。Config section/value 中的 `/Script/Module.Symbol` 会单独写入 `config_script_references`、`config_script_module_summary` 与 `config_script_domain_summary`，可驱动 blueprint/static mesh 等 read-only tag/template inference，但不加入 asset roots，也不进入 asset details。`SecurityToken` 等敏感 key 仍只保留 `<redacted>`，不会产生资产引用泄露。这是 headless UE asset registry 不可用时的本地替代证据，不读取 `.uasset/.umap` 二进制。

## Epic S3 · 资产编目馈送（连通 amara_local）

- [ ] **S09 资产包编目**：`assets/catalog_feed.py` 处理小行星（tif/obj/fbx）→ 元数据+缩略图→写入 amara_local 共享资产目录格式（PRD §5）。
  - 验收：**SG6**——小行星资产编目并可被 amara_local 目录读取。依赖：S03。
  - 当前证据：小行星资产已按 amara_local 共享格式写入 `amara-study/study/outputs/lightweight/asteroids_asset_catalog.json`（74 条，mesh 记录引用现有 PVW 图）；`amara-local/src/amara_local/assets/catalog.py` 可只读查询该 catalog。真实联调证据在 `amara-study/study/outputs/lightweight/amara_local_integration_evidence.json`。
  - 本轮补充：`amara-local/src/amara_local/assets/catalog.py` 支持合并读取多个 Study asset catalog，并按 `source.content_hash` 去重；真实 evidence `amara-study/study/outputs/lightweight/amara_local_all_sources_asset_query.json` 显示小行星 catalog + 全源 catalog 合并后 217 条去重记录，`fountain fbx` 命中 `/Game/AI_Assets/fountain`。
  - 本轮继续补充：`study audit` 新增 `combined_asset_catalog_query_consistent`，会解析 `amara_local_all_sources_asset_query.json` 的 `catalog_paths`，按去重后的 `asset_path` + `source.content_hash` 记录校验引用 catalog，并校验 `records_total=217`、`deduped_records=217`、`results=1`、query=`fountain fbx`，且每个结果的 `asset_path` + `type` + `source.content_hash` 记录来自引用 catalog；当前还会拒绝重复解析到同一 catalog 的 `catalog_paths` 以及同一 path/hash 在引用 catalog 中出现冲突 `type`，避免 query 结果被模糊 catalog 记录误放行；`study acceptance-pack` 已在 SG6/SG9 渲染该一致性证据，且 SG9 required audit evidence refs 会拒绝缺 query artifact 或任一 catalog JSON 的 stale pass audit row。
  - 本轮继续补充：archive asset-feed 现在会把解包后的 `.uasset/.umap` 作为 filename-only UE asset/map candidates 写入 catalog（`UEAssetFilename` / `UEMapFilename`，带 `asset.ue_filename` tag），但不读取 UE 资产内部、不执行 UE，也不会把 `.mp4` 等重媒体纳入轻量 asset feed。月神 3 个此前 “no lightweight project or document files” archive 因此转为有效资产证据。

## Epic S4 · 音频转录（Tier B）

- [ ] **S10 字幕复用**：`transcribe/subtitles.py` 检测并解析现成字幕（韩国方舟 原声字幕、配音轨），归一化为带时间戳文本。
  - 验收：方舟现成字幕入库，跳过重复转录。依赖：S05。
  - 当前证据：已实现 `.srt/.vtt/.ass/.ssa` 复用解析，`extract-doc`/`learn-doc` 会产带起止时间的 `narration` 并打 `subtitle.reuse` 标签；普通文档支持 UTF-8/GB18030/GBK/Big5 本地解码 fallback，`.html/.htm` 会用标准库抽 visible text 并优先用 heading/title；空文档、UE `Intermediate`/`Saved/ShaderDebugInfo`/`Binaries`/`Build`/`.vs` 等生成物、`免责声明`/`disclaimer`/`면책조항`/`免責事項` 文档会写 blocker/跳过，不再伪装成技法卡。文本层 PDF 会走本地轻量抽取，扫描/不可读 PDF 仍写 blocker，不触发 OCR。默认六源扫描未发现独立字幕文件（韩国方舟“原声字幕”是视频目录，不能轻量复用），证据在 `amara-study/study/outputs/lightweight/default_source_subtitle_discovery.json`；用 `E:\panbaidu\rebelway基础技术进阶` 真实 `.srt` 样本验证出 170 个片段并可被 KB 检索，证据在 `rebelway_srt_extract_sample.json` 与 `rebelway_srt_kb_query_noise.json`。韩国方舟 2 份 PDF 已抽取文本层并入库，检索会归一化 `V\nA\nT` 等 PDF 断行 token，`VAT Houdini` 查询可命中 C02 PDF 卡，证据在 `ark_pdf_text_layer_learning_evidence.json`。完整方舟字幕入库仍待源里出现独立字幕文件，或后续允许 OCR/转录。
- [ ] **S11 Whisper 转录**：`transcribe/audio.py` 对无字幕视频 `ffmpeg` 抽音轨→faster-whisper（GPU，中英）带时间戳；幂等可续。
  - 验收：**SG3**——≥1 门课转写完成；中断重跑不重算。依赖：S10、S02。

## Epic S5 · 视觉补操作（Tier C）

- [ ] **S12 场景帧采样**：`vision/sampler.py` `ffmpeg` 场景变化检测采关键帧到 `work/frames/`，控制数量。
  - 验收：对 1 段视频采出合理数量关键帧（非每秒全采）。依赖：S05。
- [ ] **S13 OCR 抽屏幕文本**：`vision/ocr.py` PaddleOCR/Tesseract（中英）抽节点名/参数标签/数值。
  - 验收：**SG4**——≥1 段视频帧 OCR 出节点名+参数值。依赖：S12。
  - 当前补充：视频 Phase V1 已支持显式 OCR JSON 证据和可选本地 tesseract；fixture 验收中 `Curl Noise Strength 200` 可进入 `screen_ocr` 并被检索。该证据证明授权片段闭环，不等同于真实课程帧 OCR SG4 完成。

## Epic S6 · VLM 与多模态对齐（Tier D）

- [ ] **S14 选择性 VLM**：`vision/vlm.py` 仅对 narration/OCR 标记的高价值段做节点图描述；默认本地 VLM，外部需显式开启。
  - 验收：高价值段产 vlm_notes；未开启外部时不外发。依赖：S13。
- [ ] **S15 时间线对齐**：`align/timeline.py` 把 narration+OCR(+VLM) 按时间戳对齐成技法步骤时间线。
  - 验收：产出一条对齐的「t→旁白/节点/参数」步骤序列。依赖：S11、S13、S14。
  - 当前补充：视频 Phase V1 fixture 已把字幕旁白与 OCR 证据对齐为 `project_graph.timeline`，VLM 仍默认关闭，真实课程扩展仍需用户授权片段。

## Epic S7 · 技法卡与检索 API

- [ ] **S16 技法卡组装**：`cards/build.py` 汇总各通道→`TechniqueCard`（PRD §7），打 technique_tags/tools、置信度、maps_to_templates 候选、本地 embed 入向量库。
  - 验收：**SG5**——≥1 张多模态对齐技法卡入库，含置信度与 embedding。依赖：S15、S07、S03。
  - 当前证据：已补轻量工程/文档卡的 `technique_tags` 与 `maps_to_templates` 候选推断：LiquiGen 工程卡已覆盖水攻击、传送门、气泡、重力、船/尾流、喷泉、管道等本地字符串信号，分别映射到 `niagara.water_attack`、`niagara.water_portal`、`niagara.bubbles_underwater`、`niagara.gravity_field`、`niagara.water_wake`、`niagara.water_fountain`、`niagara.pipe_flow` 等模板候选；UE 工程卡会从插件、Config、map 引用、Content 路径与 UE 文件名前缀级资产类型推断 `ue.materials`/`ue.maps`/`ue.ray_tracing`/`ue.pcg`/`ue.blueprints`/`ue.textures`/`ue.audio`/`ue.static_meshes` 等标签，并映射 `ue.material_lookdev`/`ue.level_map_setup`/`ue.render_ray_tracing`/`ue.blueprint_setup`/`ue.texture_material_pipeline`/`ue.audio_cue_setup`/`ue.pcg_scatter` 等模板候选，同时把 UE asset filename sample 写入 `assets`；文档/字幕卡会从文本层内容推断 `Houdini`、`fx.vertex_animation_texture`、`fx.noise_controls`、`fx.water_attack` 等轻量标签与 `houdini.vertex_animation_texture`、`houdini.noise_controls`、`niagara.water_attack` 等模板候选。已接入本地确定性 `local-hash` embedding：工程/文档卡写入 `embedding_ref=vec://study/local-hash/<card_id>`，并把 64 维向量落到 SQLite `card_embeddings`；`study refresh-cards` 可在不改变已有 `card_id`/`embedding_ref` 的前提下，用最新派生规则刷新 store 内工程/文档卡。真实查询证据：`redefinefx_template_query_water_attack.json` 命中 `project/58_Water_Attack/d8b00992a090 -> niagara.water_attack` 且带 `embedding_ref`；`ark_pdf_template_query_vat_houdini.json` 命中韩国方舟 C02 PDF 卡 `doc/C02-Vfx-艺术家-李基成7-讲课资料-Master/34a9e1a9f4a9 -> houdini.vertex_animation_texture` 且 tools=`Houdini`；`g_liquigen_template_query_material_lookdev.json` 命中 `project/AzielArts_Material/be4b24c519e3 -> ue.material_lookdev/ue.level_map_setup/ue.render_ray_tracing/ue.blueprint_setup/ue.texture_material_pipeline/ue.audio_cue_setup/ue.pcg_scatter`，payload assets=200 且带 `embedding_ref`；`g_liquigen_ue_asset_type_query_blueprint_texture_audio.json` 证明 `blueprint texture audio` 可命中同一卡。完整 SG5 仍未满足：当前没有启动 OCR/VLM/视频转录，也没有生成 narration+OCR(+VLM) 时间对齐卡；`local-hash` 是本地占位 embedding，后续可替换为 bge-m3。
  - 本轮补充：`query_cards()` 的 embedding fallback 现在只对 `vec://study/local-hash/` 前缀卡片使用 `local_text_embedding(query)`，避免未来 bge-m3 / sentence-transformers 等非 hash 向量被同一 placeholder 查询向量误比对；`local-hash` 仍只是占位，语义 embedding 替换仍待本地模型/provider 接入。
  - 本轮补充：UE 工程卡的 `_inspection_text()` 会纳入 Source 规则文件摘要；因此仅在 Build.cs 依赖中出现的 `Niagara` 也可被轻量规则识别为 `ue.niagara`，并映射到 `niagara.fx_system`。这仍是轻量工程/文档路径，不计入完整多模态 SG5。
  - 本轮继续补充：UE 工程卡会纳入 C++ 源码摘要；源码 API token 可驱动 `ue.niagara` / `ue.materials` 等轻量标签和 `niagara.fx_system` / `ue.material_lookdev` 模板候选，源码里的 `/Game` / `/Engine` / 启用插件名 / 已发现本地插件挂载根引用会并入卡片 `assets` 和 searchable `asset_details`，源码参数设置信号会留在 `project_graph.metadata.source_code_details[].parameter_signals` 中，方便 amara_local 只读检索消费。源码引用类型会通过 `asset_reference_details[]` / `source_asset_type_summary` 合并进类型计数，因此仅在源码字符串中出现的 `NS_*` Niagara system 也可驱动 `ue.niagara -> niagara.fx_system`。这仍不替代 headless UE asset registry，也不计入完整多模态 SG5。
  - 本轮继续补充：UE 工程卡 `assets` 现在也会纳入 Config `.ini` 中的 `/Game` / `/Engine` / 启用插件名 / 已发现本地插件挂载根 references（来自 `project_graph.metadata.config_asset_references`），并把 `config_asset_references[].inferred_type` / `config_asset_type_summary` 合并进类型计数；新增顶层 `asset_details` 会为 Content、Config、Source 引用记录 `reference`、`source`、`inferred_type` 与 file/section/key 上下文，`kb query --include-payload` 会返回该字段且检索可命中 `asset_details`。因此仅在 Config 中出现的 `NS_*` Niagara system 等引用也可驱动 `ue.niagara -> niagara.fx_system`，与 Content 文件名样本、C++ 源码 asset references 一起供检索和 amara_local 只读消费。`/Script/Module.Symbol` metadata 保留在 `project_graph.metadata` 作为模块/类检索信号，domain summary 可驱动 `ue.blueprints` / `ue.static_meshes` 等轻量 tags，但不并入卡片资产列表。
  - 视频 Phase V1 补充：已新增 `study video process` 授权片段闭环，能从显式字幕 + OCR JSON 生成 `executable_confidence=mid` 的视频技法卡并入库；`Strength 200` 可通过 `screen_ocr` 命中。该路径证明 VSG5，不把视频证据伪装为 high。
- [ ] **S17 检索 API（跨工程联调）**：`cli.py kb query` + Python API，供 amara_local 只读检索 store。
  - 验收：**SG7**——amara_local 的 `knowledge/retrieve.py` 能查到本 store 技法卡（端到端联调）。依赖：S16。
  - 当前证据：已实现本地只读 `study kb query`、Python `query_cards()`、`amara-local/src/amara_local/knowledge/retrieve.py`。CLI 默认返回轻量结果，可用 `--include-payload` 输出 `project_graph`/`narration`/`assets`/`maps_to_templates` 等消费端字段；amara_local `retrieve_techniques(..., include_payload=True)` 默认返回 payload，也可显式关闭。检索字段已覆盖 title/tools/tags/source/project_graph/narration/maps_to_templates/assets。严格词面匹配有结果时保持原排序；严格匹配为空时，会用已有本地 `local-hash` embedding 加部分字段命中做兜底，并在 `matched_fields` 标记 `embedding`。真实 amara_local 查询 `"Water Attack"` 命中 `project/58_Water_Attack/d8b00992a090`，证据在 `amara-study/study/outputs/lightweight/amara_local_integration_evidence.json`；本地兜底查询 `"water attack impact"` 命中同一卡，证据在 `amara-study/study/outputs/lightweight/redefinefx_embedding_fallback_query.json`；PDF 断行文本检索已覆盖 `VAT Houdini` 命中韩国方舟 C02 PDF 卡，证据在 `amara-study/study/outputs/lightweight/ark_pdf_text_layer_learning_evidence.json`；真实 payload 查询 `"RayTracing EditorStartupMap"` 命中 `project/AzielArts_Material/be4b24c519e3`，返回 UE Config `entries_count=191`、`map_references=3`，且 `SecurityToken=<redacted>`，证据在 `amara-study/study/outputs/lightweight/g_liquigen_azielarts_payload_query.json`。
  - 本轮继续补充：本地 embedding 兜底已增加 provider guard：非 `vec://study/local-hash/` 的卡片即使有持久化向量，也不会被 local-hash 查询向量参与 fallback 排序；回归覆盖 `test_query_cards_skips_non_local_hash_vectors_for_local_embedding_fallback`。
  - 本轮补充：已新增 `study kb stats --store-db <study.sqlite> --output <stats.json> --json` 与 `study.store.stats.summarize_store()`，输出 `cards_total`、source kind、executable confidence、review status、tool/template 分布、typed `asset_details` total/source/type 覆盖、script `script_reference_details` source/module/domain 覆盖、`embedding_ref` 覆盖、持久化 embedding 覆盖、embedding ref/provider 覆盖与 feedback 聚合，避免 Opus/Codex 用 ad hoc SQL 判断 store 健康度；真实证据 `amara-study/study/outputs/lightweight/store_stats_summary.json` 当前记录 `asset_details_total=202`、content=200、config=2、`script_reference_details_total=16`、`by_script_reference_source={config: 16}`、`by_embedding_ref_provider={local-hash: 12}`，type 分布覆盖 asset/audio/blueprint/map/material/material_function/material_instance/pcg_graph/static_mesh/texture。`study kb query` 也支持 `--output`、`--asset-details-limit`、repeated `--payload-field`、`--asset-detail-source` 与 `--asset-detail-type` 生成紧凑/过滤 payload 证据；真实 `typed_asset_details_query.json` 记录 `texture` 命中 `project/AzielArts_Material/be4b24c519e3`，返回 project Content texture references 的 3/26 filtered-from-202 evidence，且 `asset_details_truncated=true`；新增 `g_liquigen_script_reference_details_query.json` 记录 `WorldPartitionEditor` 命中同一卡并返回 16 条 config `/Script/Module.Symbol` references，payload 不包含 heavyweight `project_graph` / `assets`。
  - 本轮继续补充：store stats 已新增 `by_embedding_ref_provider` 与 `by_persisted_embedding_ref_provider`，可区分 `local-hash` 与未来 `bge-m3` / `sentence-transformers` 等 ref 覆盖；回归测试覆盖 local-hash + bge-m3 混合 store，不触发真实模型加载。
  - 本轮继续补充：`study audit` 的 `store_stats_observability_payload` 现在要求 `by_embedding_ref_provider` 与 `by_persisted_embedding_ref_provider` 存在且 totals 分别对齐 `embedding_refs_total` / `persisted_embeddings_total`；当 store stats 暴露 `script_reference_details_total` 时，还会门禁 `by_script_reference_source` / `by_script_reference_module` / `by_script_reference_domain` totals；缺 provider maps 或 script reference maps 的当前 store stats evidence 会 fail。
  - 本轮继续补充：文本层 PDF 若含参数表/参数值行，文档卡可升为 `executable_confidence="mid"`；普通轻量文档和无参数表 PDF 仍保持 `low`，避免把轻量文档路径伪装成高置信可执行知识。
  - amara_local 执行桥补充：`amara-local/src/amara_local/templates/` 已新增 `niagara.ink_impact` 与 `camera.push_in` seed template binder，`build_operation_plan()` 不再输出未绑定占位 operation，而是输出带 MCP `tool` 和结构化 `arguments` 的 Niagara/Sequencer 操作；planner 还会追加 `capture_editor_screenshot`，`run_operation_plan()` 执行态会先加载 recommended toolsets，加载失败则写 blocker，成功后可把 MCP 返回的 base64 editor image 持久化到 `trace/screenshots/` 并写入 manifest，供人工 review。`test_templates.py`、planner、driver 与 CLI 回归覆盖路径安全、参数归一化、未知模板拒绝、unsafe `/Game/Production` 写入拒绝、toolset load blocker 和截图持久化。

## Epic S8 · 持续学习

- [ ] **S18 增量/watch**：`watch/` 监听/扫描新文件→入队→只处理新内容（内容哈希）；提供 `study ingest --incremental`。
  - 验收：**SG8**——新增 1 文件被增量吸收，已处理项不重算。依赖：S05、S16。
  - 当前证据：已实现 `study ingest --incremental` 与状态文件；fixture 测试覆盖新增 doc/asset/PDF 吸收、不可读 PDF blocker 和旧 hash 跳过。RedefineFX 实盘两次运行：第一次 `new_items=7/cards_written=5/assets_cataloged=3`，第二次 `new_items=0/skipped_existing=7/cards_written=0`；韩国方舟旧实盘两次运行：第一次 `new_items=17/cards_written=1/assets_cataloged=29` 且当时 PDF 写 blocker，第二次 `new_items=0/skipped_existing=17`；本轮已补轻量 PDF 文本层抽取并单独入库韩国方舟 2 份 PDF。证据在 `amara-study/study/outputs/lightweight/*_incremental_summary_*.json` 与 `ark_pdf_text_layer_learning_evidence.json`。完整 SG8 仍待全链路 S16 完成后复验。
  - 本轮补充：G 盘 `LiquiGen实时流体&UE5` 轻量增量首跑 `scanned_files=331/queue_count=14/new_items=14/cards_written=9/assets_cataloged=6/archives_done=7`，二跑 `new_items=0/skipped_existing=14`；并新增回归测试覆盖 no-op 增量不会把既有 `reports/summary.json` 归档学习摘要覆盖成 0。G 盘证据见 `amara-study/study/outputs/lightweight/g_liquigen_incremental_summary_first.json`、`g_liquigen_incremental_summary_second.json` 与 `g_liquigen_incremental_reports/summary.json`。新增 `study refresh-cards --project-root . --prune-invalid` 派生刷新/低信号文档清理：已从真实 store 显式移除 `doc/DDCKey-Editor/0bbcac77f392`、`doc/extra_urls/6bf2dd5ff5a5`、`doc/免责声明/bcafc5891d91`；当前证据 `amara-study/study/outputs/lightweight/store_refresh_cards_summary.json` 为 `cards_total=12/cards_refreshed=11/cards_skipped=1/cards_pruned=0`，skipped 项是不可由轻量工程/文档 refresh 重建的 curated video card；并已覆盖 repo 根相对 `amara-study/study/work/...` 与 study 根相对 `work/...` 旧 source 路径。
- [ ] **S19 反馈回写**：`feedback/` 接收 amara_local 使用反馈（卡/模板被用、是否通过 review）→ 调整技法卡排序/标记需 curation。
  - 验收：反馈写入后检索排序变化可见。依赖：S17。
  - 当前证据：已实现 `study.feedback.learning.record_feedback` 与 `study feedback record`；SQLite 聚合 `uses/review_passes/review_failures/template_ids`，review 通过时卡片标为 `curated`，检索结果包含 `feedback_score` 并只对原本匹配 query 的卡加权；失败反馈仍会降权，但负向反馈分数下限限制为 `-5.0`，避免大量失败反馈产生不可解释的极端负分。真实 RedefineFX 水攻击卡记录 `niagara.water_attack` 使用反馈后，`Water Attack` 查询显示 `feedback_score=3.5`，证据在 `amara-study/study/outputs/lightweight/water_attack_feedback_record.json` 与 `water_attack_feedback_query.json`；回归测试覆盖 50 次失败反馈仍保留匹配卡且 `feedback_score=-5.0`。

## Epic S9 · 验收打包

- [ ] **S20 覆盖率与 IP/安全检查**：`pytest --cov`≥80%（逻辑层）；核对无外发、源只读、密钥 env、blocker 报表完整。
  - 验收：**SG9**。依赖：全部。
  - 当前证据：已实现 `study audit` 本地质量/IP 审计，检查 local-first、外部 API/VLM 关闭、heavy optional dependency top-level import boundary（当前 70 个 Study Python source file 通过 AST 检查，不在 module import time 加载 `faster_whisper` / `paddleocr` / `pytesseract` / `sentence_transformers` / `chromadb` / `sqlite_vec` / `py7zr` / `ffmpeg` 等可选重依赖；同时覆盖静态 import 与 module-scope dynamic import calls：`import_module(...)`、`importlib.import_module(...)`、`__import__(...)`，函数内 lazy imports 保留允许）、runtime 路径留在 `amara-study/study/`、`.gitignore` 保护 runtime/IP 输出、六源目录存在、关键 evidence 存在且为可解析 JSON object 或非空 Markdown（`all_sources_queue.json` 按真实结构允许 JSON array）、blocker 报表含 source/kind/content_hash/reason，并扫描 JSON evidence 中的敏感键值是否 redacted；真实审计 `amara-study/study/outputs/STUDY-audit.json` / `STUDY-audit.md` 为 `pass`，确认 18 个 blocker 报表完整、188 个 JSON evidence 文件无未脱敏敏感值，默认锁住 27 个关键 evidence artifact（覆盖 acceptance pack 非 audit 输入、Moon/Ark source archive summary、SG1 queue 与 duplicate-layout 证据、store stats/typed asset query/script-reference query 证据、plugin asset fixture 与 Video Phase V2 batch pack），并新增 `all_sources_queue_lightweight_scope` 门禁默认轻量队列不含 video/audio、`all_sources_queue_integrity` 门禁队列条目结构完整且 item_id 唯一、`all_sources_queue_summary_consistent` 门禁 queue 与 summary 盘点计数一致，`all_sources_archive_summary_consistent` 门禁全源 archive summary 计数自洽且 blocker 路径可解析（当前 25/34 done、9 blocked、7 cards、217 assets、15 个 blocker report 引用），`all_sources_archive_reports_rollup_consistent` 门禁 34 个 per-archive report 重新汇总后与 summary 一致（effective 25 done、9 blocked、7 cards、217 assets、15 blocker refs），`archive_blocker_reports_current` 防止当前 archive report 已不再引用的陈旧 item-level blocker 继续计入完成证据，`combined_asset_catalog_query_consistent` 校验 `amara_local_all_sources_asset_query.json` 与其 2 个引用 asset catalog 一致（records_total=217、deduped_records=217，均为去重后的 path/hash record；results=1 path/hash/type record、query=`fountain fbx`，并拒绝重复解析到同一 catalog 的 `catalog_paths` 与同 path/hash 冲突 type），`incremental_summary_pair_consistent` 校验首跑/二跑 no-op 增量证据、`store_refresh_summary_consistent` 校验 derived-card refresh counters、`ue_manifest_content_origin_summary` 校验 `.uproject` full-count Content origin/plugin/type summary totals、`store_stats_observability_payload` 校验 store stats count maps / Content origin/plugin name maps / script reference source/module/domain maps / embedding totals / embedding provider maps、`store_content_origin_within_manifest` 校验 store Content-origin sample 不超过 `.uproject` manifest full-count origin/plugin maps（当前 project=200/227、plugin names none）、`typed_asset_query_payload_compact` 防止 typed query 重新输出 heavyweight `project_graph`/`assets` payload 并门禁 Content-origin `content_source` 证据、`typed_asset_query_matches_store_stats` 校验 typed query total/filtered type count 与 store stats 一致、`script_reference_query_payload_compact` 门禁 `/Script/Module.Symbol` query 不回退到 heavyweight payload、`script_reference_query_matches_store_stats` 校验 query detail count/source/module/domain map 与 store stats 一致、`plugin_asset_query_fixture_compact` 门禁 plugin-origin asset detail fixture、`video_v2_batch_summary_consistent` 校验 Video Phase V2 done/blocked/cost/vlm_calls 聚合、`video_v2_batch_acceptance_pack_complete` 校验 BVSG1-BVSG7、拒绝 unsupported/malformed/duplicate BVSG gate rows、要求 batch summary artifact 可用于 comparison、summary 存在时 BVSG pack 也必须存在、`vlm_calls=0`，并要求 BVSG evidence 值（含 per-job summary count、done-card count 与 blocked job blocker-file count）匹配 batch summary，且 pass evidence 同时引用 BVSG Markdown pack 与 JSON batch summary；主验收包 SG9 也会拒绝 stale pass audit 中缺 summary/queue refs 的 queue row、缺 summary/dir refs 的 archive rollup row、缺 lightweight/blockers dirs 的 archive freshness row、缺 first/second refs 的 incremental pair row、缺 query/catalog refs 的 combined asset row、缺 query/store-stats refs 的 typed 或 script-reference comparison row、缺 store/manifest refs 的 content-origin bounds row，以及缺 pack/summary ref 的 BVSG row；会对 missing/empty/invalid/non-object evidence 给出 warn，expected JSON evidence 与 shared audit JSON array/object readers 会严格拒绝 invalid UTF-8 bytes，expected Markdown/TXT evidence、blocker reports 与 BVSG Markdown audit gate 会以 `invalid_text` 严格拒绝 invalid UTF-8 bytes，acceptance-pack text evidence 也会在 SG9 保持 `lightweight_pass` 前严格解码，且 all-output sensitive evidence scan 会 fail invalid/non-UTF-8 JSON；本轮已按 Opus P1 建 `study.ingest.blockers.write_ingest_blocker`，统一 archive 与 incremental blocker 写入并保留 per-file inspection metadata；旧 UTF-16LE `redefinefx_kb_query_water_attack.json` 已通过 `study kb query --output` 重生成 UTF-8 JSON。当前复验 `python -m pytest amara-study/study/tests/study -q` 为 257 passed，仓库根目录 `python -m pytest -q` 为 1102 passed；历史 expanded coverage scope 为 281 passed / total coverage 91%。
  - 本轮 SG9 继续补强：主验收包 audit health 现在强制要求 foundational safety/dependency rows 存在且为 pass（`local_first_enabled`、`external_api_disabled`、`vlm_disabled`、`optional_dependency_boundaries`、`runtime_paths_under_study`、`gitignore_runtime_ip_patterns`、`source_dirs_readable`）；前三项允许空 policy evidence，optional dependency/runtime/gitignore/source-dir evidence 允许指向 Study outputs 之外，其他 required audit evidence 仍必须解析到验收包加载的 Study output artifact；主 SG9 Markdown 也会直接渲染七项 labelled detail，避免 Opus 只能从 audit JSON 侧验证基础安全与可选重依赖边界。当前复验 `python -m pytest amara-study/study/tests/study -q` 为 257 passed，仓库根目录 `python -m pytest -q` 为 1102 passed。
  - 本轮继续补强：Evidence Health Markdown 现在保留 issue 第一处冒号后的完整 detail，例如 invalid UTF-8 会显示 `invalid UTF-8 at byte <n>`，不再只显示路径。
- [ ] **S21 Opus 验收材料**：`amara-study/study/outputs/STUDY-acceptance-pack.md` 对照 SG1–SG9 逐条贴证据（盘点表、工程解析卡、转录样本、OCR 样本、多模态卡、资产馈送、跨工程检索、增量证明、blocker 报表）。
  - 验收：九闸门逐条有证据。依赖：S20。
  - 本轮补充：`study acceptance-pack` 已接入 `all_sources_archive_reports/summary.json`，SG2 会列出全源轻量工程包证据：25/34 done、9 blocked、7 cards、217 assets；并新增 Moon/Ark source archive breakdown：月神 11/11 done、0 blocked、2 cards、40 assets；方舟 4/13 done、9 blocked、0 cards、28 assets。验收包新增 `Evidence Health` 段与 JSON `evidence_issues` 字段，显式报告 required evidence 的 missing/empty/invalid/non-object 问题，当前真实生成结果为 0 个问题。
  - 本轮继续补充：`study acceptance-pack` 已接入 Video Phase V2 batch evidence：`phase_v2_batch_process_mixed_summary.json` 与 `VIDEO-V2-batch-acceptance-pack.md`，并渲染 `video_v2_batch_summary_consistent` 与 `video_v2_batch_acceptance_pack_complete` 审计详情；同时已在 SG1/SG9 直接渲染 `all_sources_queue_lightweight_scope`、`all_sources_queue_integrity` 与 `all_sources_queue_summary_consistent` 审计详情，在 SG2/SG9 渲染 `all_sources_archive_summary_consistent`、`all_sources_archive_reports_rollup_consistent` 与 `archive_blocker_reports_current`，在 SG6/SG9 渲染含 duplicate resolved `catalog_paths` / type conflict 门禁的 `combined_asset_catalog_query_consistent`，并在 SG2 渲染 UE asset content origins / plugin content summary，在 SG7 渲染 script-reference payload query，在 SG9 直接渲染 `optional_dependency_boundaries`、`expected_evidence_present`、`store_content_origin_within_manifest`、`typed_asset_query_payload_compact`、`typed_asset_query_matches_store_stats`、`script_reference_query_payload_compact`、`script_reference_query_matches_store_stats`、`ue_manifest_content_origin_summary` 与 `plugin_asset_query_fixture_compact`，避免 Opus 评审时只从 audit JSON 侧读队列边界、可选重依赖边界、summary/queue 一致性、全源 archive accounting/blocker refs、per-archive report rollup、combined asset catalog query consistency、27 个 expected evidence artifact 门禁、`.uproject` manifest Content-origin totals、store/manifest Content sample bounds、typed/script-reference query compactness、query/store stats 一致性和 plugin-origin fixture；SG9 `lightweight_pass` 现在要求 audit pass、`evidence_issues=[]`、required audit checks well-formed/present/unique/pass 且有非空 detail，并强制包含 foundational safety/dependency rows（local-first、external API/VLM disabled、optional dependency boundaries、runtime paths、gitignore runtime/IP patterns、source dirs），其中 policy 空证据与非 Study-output path 证据有显式例外；其他 required audit evidence refs 必须 resolve to acceptance-pack loaded Study output artifacts；unknown refs 会进入 `audit_unknown_evidence` 并降级为 `partial`，缺/空/坏 pack evidence（包括 invalid UTF-8 text evidence）也会降级为 `partial`；queue summary pass evidence refs include both summary and queue artifacts, archive pass evidence refs include summary/report directories plus blockers directories, incremental pair refs include both first and second summaries, combined asset catalog query pass evidence refs include the query artifact plus both catalog JSONs, typed and script-reference store-stats comparison refs include their query artifact plus store stats, store/manifest bounds refs include store stats plus manifest, BVSG pack check pass evidence refs include both pack and summary artifacts，且 SG9 会以 `audit_missing_required_evidence_ref` 拒绝缺任一 ref 的 stale audit row；当前真实生成结果 `evidence_issues=[]`，Verification Snapshot 使用 Study 包级 `257 passed`，full repo 当前为 `1102 passed`。
  - 当前证据：已实现 `study acceptance-pack` 可重复生成 `amara-study/study/outputs/STUDY-acceptance-pack.md`，逐条映射 SG1–SG9；轻量工程/文档/资产/检索/增量/质量 IP 有证据，SG5 会列出轻量模板候选但继续标记 not yet satisfied，SG7 会列出 amara_local 技法卡命中与 UE payload 查询命中，SG9 会列出 blocker 完整性与 sensitive evidence redaction，SG3 转录、SG4 OCR、SG5 多模态卡按用户当前指令标为 deferred/not yet satisfied，未伪装最终通过。
  - 视频 Phase V1 补充：已新增 `study video acceptance-pack --store-db --audit-json`，可从 Phase V1 summary、Study store 反馈聚合和 audit JSON 生成 VSG1–VSG7 证据表；fixture 当前可跑到 VSG1–VSG7 全 pass。此为视频 Phase V1 验收包，不替代主 SG1–SG9 最终签署。

---

## 依赖速览（关键路径）

```
S0(01-03) → S1(04-05) → S2(06-08, 最高价值优先)
                      ↘ S3(09 资产→amara_local)
                      ↘ S4(10-11 转录) → S5(12-13 OCR) → S6(14-15 VLM/对齐)
S2/S6 → S7(16-17 卡+API) → S8(18-19 持续学习/反馈) → S9(20-21)
```

**通宵建议处理顺序（按复利最快）**：S0→S1→S2（RedefineFX 水攻击 + 月神攻击动效工程，产 high 置信度卡）→S3（小行星进 amara_local）→S10 复用方舟字幕→S11 选 1 门课转录→S12/13 OCR 一段→S16 出第一张多模态卡→S17 与 amara_local 联调。先打通「一门攻击动效课 → 技法卡 → amara_local 能查到」最小复利闭环，再批量铺开几百 G。

## 验收对照（给 Opus）

| 闸门 | Task |
| --- | --- |
| SG1 盘点 | S04 |
| SG2 工程解析 | S07 |
| SG3 转录 | S11 |
| SG4 OCR | S13 |
| SG5 多模态卡 | S16 |
| SG6 资产馈送 | S09 |
| SG7 检索API | S17 |
| SG8 持续学习 | S18 |
| SG9 质量/IP | S20 |
