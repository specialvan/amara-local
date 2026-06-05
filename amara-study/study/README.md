# Study · 持续学习知识引擎

> **接手先读**：[HANDOFF.md](HANDOFF.md)——后续 Opus/Codex 的唯一入口，包含当前状态、决策、红线、下一步。

把用户几百 GB 的教学/工程/资产资料，转化为 amara_local 插件可检索、可执行、可复利的知识。

## 文档

- [PRD.md](PRD.md) — 开发需求 PRD（单一事实源）：分层多模态抽取、复利机制、跨工程契约、Opus 验收 SG1–SG9
- [TASK-BACKLOG.md](TASK-BACKLOG.md) — Codex 自驱动执行清单（S0–S9 / S01–S21）

## 核心判断（一句话）

你担心「转录拿不到 UE 操作」——但资料里有大量**工程文件（.hip/.uproject）**，那才是结构化的操作知识，**优先解析工程文件**而非逆向视频；视频里拿不到的操作用 **OCR（界面文字）+ 选择性 VLM** 近似补。

## 与 amara_local 的关系

- 本工程（生产者）产出 `amara-study/study/store/`；amara_local（消费者）只读检索。
- 两套 backlog 可**并行通宵跑**，互不阻塞（amara_local 在 store 未就绪时用 fixture）。
- 资产包（小行星等）经本工程编目后直接进 amara_local 资产目录。

## 给 Codex 的最短复利闭环

S0→S1→S2（RedefineFX 水攻击 + 月神攻击动效工程 → high 置信度技法卡）→ S10/S11（复用方舟字幕/转一门课）→ S13 OCR 一段 → S16 出第一张多模态卡 → S17 与 amara_local 联调「能查到」。先跑通一门攻击动效课的闭环，再铺开几百 G。

## 当前轻量优先命令

用户已要求先不做视频转录重任务；当前先跑工程文件/文档内容：

```bash
study doctor --project-root . --json
study inventory --project-root . --source "E:\panbaidu\RedefineFX LiquiGen工程" --output amara-study\study\outputs\lightweight\redefinefx_inventory.json --summary-output amara-study\study\outputs\lightweight\redefinefx_summary.json --queue-output amara-study\study\outputs\lightweight\redefinefx_queue.json --json
study learn-archives --queue-json amara-study\study\outputs\lightweight\redefinefx_queue.json --work-dir amara-study\study\work --store-db amara-study\study\store\study.sqlite --reports-dir amara-study\study\outputs\lightweight\redefinefx_archive_reports --blockers-dir amara-study\study\outputs\blockers --asset-catalog amara-study\study\outputs\lightweight\redefinefx_asset_catalog.json --json
study kb query --store-db amara-study\study\store\study.sqlite --query "Water Attack" --limit 5 --json
study kb query --store-db amara-study\study\store\study.sqlite --query "water attack impact" --limit 1 --include-payload --json
study inventory --project-root . --source "E:\panbaidu\月神三彩世界" --max-bytes 250000000 --output amara-study\study\outputs\lightweight\moon_inventory.json --summary-output amara-study\study\outputs\lightweight\moon_summary.json --queue-output amara-study\study\outputs\lightweight\moon_queue.json --json
study inventory --project-root . --source "E:\panbaidu\韩国方舟第九期" --max-bytes 250000000 --output amara-study\study\outputs\lightweight\ark_inventory.json --summary-output amara-study\study\outputs\lightweight\ark_summary.json --queue-output amara-study\study\outputs\lightweight\ark_queue.json --json
study inspect-project --path "G:\LiquiGen实时流体&UE5\AzielArts_Material 5.6\AzielArts_Material.uproject" --output amara-study\study\outputs\lightweight\g_liquigen_azielarts_uproject_manifest.json --json
study kb query --store-db amara-study\study\store\study.sqlite --query "PCG" --limit 5 --json
study catalog-assets --source "E:\panbaidu\小行星资产" --catalog amara-study\study\outputs\lightweight\asteroids_asset_catalog.json --summary-output amara-study\study\outputs\lightweight\asteroids_asset_summary.json --max-bytes 250000000 --json
python -c "from amara_local.knowledge.retrieve import retrieve_techniques; print(retrieve_techniques('Water Attack', store_db='amara-study/study/store/study.sqlite', limit=1)[0]['card_id'])"
study ingest --incremental --source "E:\panbaidu\RedefineFX LiquiGen工程" --state amara-study\study\outputs\lightweight\redefinefx_incremental_state.json --queue-output amara-study\study\outputs\lightweight\redefinefx_incremental_queue.json --summary-output amara-study\study\outputs\lightweight\redefinefx_incremental_summary.json --store-db amara-study\study\store\study.sqlite --work-dir amara-study\study\work --reports-dir amara-study\study\outputs\lightweight\redefinefx_incremental_reports --blockers-dir amara-study\study\outputs\blockers --asset-catalog amara-study\study\outputs\lightweight\redefinefx_incremental_asset_catalog.json --json
study extract-doc --path "E:\panbaidu\rebelway基础技术进阶\week02\B-010-噪声控制noise controls-中文.srt" --output amara-study\study\outputs\lightweight\rebelway_srt_extract_sample.json --json
study learn-doc --path "E:\panbaidu\韩国方舟第九期\工程\C02-Vfx-艺术家-李基成7-讲课资料-Master.pdf" --store-db amara-study\study\store\study.sqlite --json
study kb query --store-db amara-study\study\store\study.sqlite --query "houdini vertex animation texture" --limit 1 --include-payload --json
study kb query --store-db amara-study\study\store\study.sqlite --query "Houdini" --limit 5 --json
study refresh-cards --store-db amara-study\study\store\study.sqlite --json
study feedback record --store-db amara-study\study\store\study.sqlite --card-id "project/58_Water_Attack/d8b00992a090" --template-id "niagara.water_attack" --used --review-passed --json
study compare-dirs --left "E:\panbaidu\Houdini more特效第五期" --right "E:\panbaidu\houdini教程\Houdini more特效第五期" --output amara-study\study\outputs\lightweight\houdini_duplicate_layout_report.json --json
study audit --project-root . --output amara-study\study\outputs\STUDY-audit.json --markdown-output amara-study\study\outputs\STUDY-audit.md --json
study acceptance-pack --project-root . --output amara-study\study\outputs\STUDY-acceptance-pack.md --pytest-result "63 passed" --coverage-result "63 passed, total coverage 90%" --json
```

PDF 只抽取已有文本层；扫描件或不可读编码继续写 blocker，不启动 OCR。

## 红线

源资料只读（不改 `E:\`/`G:\`）、本地优先、IP 私用不外发、内容哈希幂等、反黑箱（失败写 blocker 不伪造）。
