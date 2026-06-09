# Opus 深度评审 - amara-research/toon（S68–S70 增量）

日期：2026-06-09
评审人：Opus 4.8
评审范围：上一轮收口（`2026-06-06`）之后新增的 S68/S69/S70 门禁链、三个新增 NDC 运行时探针脚本、handoff 文档同步状态。

## 1. 基线复验

| 命令 | 结果 |
| --- | --- |
| `python toon/validate_toon_package.py` | `TOON PACKAGE VALID`（含全部 COVERAGE OK、PLACEHOLDERS OK） |
| `python -m pytest toon/test_validate_toon_package.py -q` | `300 passed in 6.31s` |

基线为绿。validator 已把 S68/S69/S70 接入：FILES 清单、SCHEMA 配对、专属 check 函数、脚本覆盖正则（行 168-173 / 351-353 / 440-442）。运行时主动打印三门禁状态：
- `QUALITY RELEASE BLOCKER ... blockers=2 decision=pending`
- `DUAL RESULT COMPLETION HANDOFF ... requirements=9 decision=pending`
- `COMPLETED RESULT ARTIFACT CONTRACT ... contracts=2 completed=0`

## 2. S70 证据真实性独立核验（非字段自洽）

S70（`completed_result_artifact_contract`）声称两份 intake 工件 hash/size。validator `_check_s70_artifact_contracts()`（行 12786-12789）对磁盘文件执行 `hashlib.sha256(path.read_bytes())` 与 `path.stat().st_size` 真实校验，非 JSON 内部自洽。我用 `sha256sum` / `wc -c` 独立比对：

| 工件 | 声称 SHA-256 | 声称大小 | 独立实测 | 结论 |
| --- | --- | --- | --- | --- |
| S56 human-review intake | `5d6e5b90…4972c` | 1470 | 完全一致 | ✅ 逐字节匹配 |
| S66 production-validation intake | `176ab8dd…6bba6` | 1521 | 完全一致 | ✅ 逐字节匹配 |

无 hash 漂移。

## 3. 反 overclaim 闸门强度（核心评审点）

S70 的 `check_..._report_data()`（行 12795-12935）是**构造性反 overclaim**——除非以下全部满足，否则 `fail()`：

- `validation` 与 `summary` 各 10 个终态标志强制 `is not False`：`completed_human_review_result`、`completed_production_compositing_validation_result`、`production_compositing_quality_validated`、`quality_reviewed`、`production_quality_approved`、`runtime_data_channel_receipt`、`visible_niagara`、`final_toon_quality_verified` 等。
- `completed_result_artifact_count == 0`、`new_frames_rendered == 0`。
- 与 S69 的 `source_gate_count`/`intake_artifact_count`/行数/帧数/hash 数交叉核对（行 12868-12895）。
- `boundary` 文本必须含 `does not prove` 及全部未达成能力词条（行 12912-12927）。
- `remaining_gates` 必须列出三条后续门禁（行 12928-12935）。
- 两份 artifact contract 的 actor/role/行 id 集合/字段清单/`allowed_results=[pass,revise,fail]`/`completed_artifact_present=False` 全部锁定（行 12691-12792）。

S68/S69 同构。结论：**S68–S70 全链保持"只证明被阻塞、不证明已完成"的边界**，无任何能力越权。

## 4. 三个新增（未跟踪）NDC 运行时探针脚本

`toon/ue_scripts/toon_probe_ndc_runtime_{write_receipt,layout_reference,handler_context}.py`，对应证据等级：

| 脚本 | highest_evidence_level | 边界 |
| --- | --- | --- |
| write_receipt | `ndc_runtime_write_read_surface_blocked` | S37：仅运行时写/读面探测，writer 未创建、写未成功 |
| layout_reference | `ndc_runtime_layout_reference_configured_no_writer` | S39：仅布局/引用配置 + 零计数 writer 阻塞 |
| handler_context | `ndc_runtime_handler_context_no_handler_acquired` | S41：仅 handler 获取尝试，`handler_acquired=false` |

三者证据等级均为受限阻塞态，与 handoff S37/S39/S41 记录一致，无 overclaim。`COVERAGE OK` 已覆盖（matches=142/102/92）。

## 5. claim-register / source-registry 一致性

- claim-register 92 条；S68/S69/S70 三条 `AMARA-INTERNAL-UE-MRG-UE-INTERNAL-COMPOSITE-*` 已登记，文末免责（"it does not prove…"）齐全。
- source-registry 已到 S70，evidence grade A，证据文件清单完整且与 validator FILES 清单一致。

## 6. 必修缺口：handoff 审阅清单落后于实际门禁

`toon/OPUS_REVIEW_HANDOFF.md` 是 Opus 复评的逐条核对入口，但落后于包实际状态：

| 段落 | 覆盖到 | 缺失 |
| --- | --- | --- |
| Review Focus "Confirm S…" | S67（行 160 / 196） | **S68、S69、S70** |
| 2026-06-07 Validation Delta "Added S…" | S64（行 292） | **S65、S66、S67、S68、S69、S70** |
| `Date:` | 2026-06-08 | S70 实际 2026-06-09 生成 |

影响：复评者按 Review Focus 逐条核对时，S68–S70 三个最新门禁不在清单内，可能被漏审。这是文档同步缺陷，非工程缺陷。

### 处理

本轮已补齐（见同目录 response 回执与 handoff diff）：为 S68/S69/S70 增加 Review Focus "Confirm" 行、为 S65–S70 增加 Validation Delta 条目、更新日期。validator/测试基线保持绿。

## 7. 结论

- 工程层面：S68–S70 增量**通过深度评审，无 overclaim、无 hash 漂移、validator 真校验到位**。
- 文档层面：handoff 审阅清单存在 S65–S70 覆盖缺口，已在本轮修复。
- 包整体边界未变：仍停在"UE-internal 合成输出已产出 + 等待人工美术评审与生产合成验证结果"，未声称 final toon quality / visible Niagara / runtime Data Channel receipt。
