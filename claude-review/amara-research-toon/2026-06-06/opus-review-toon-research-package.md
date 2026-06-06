# Opus 评审报告 — amara-research/toon 国漫 UE5 生产线与本地复现研究包

- 评审日期：2026-06-06
- 评审入口：`amara-research/OPUS_REVIEW_HANDOFF.md` → `amara-research/toon/OPUS_REVIEW_HANDOFF.md`
- 相关提交：`a1dc0fe`、`fb1c622`、`8b258b0`、`fea70bd`
- 评审人：Claude (Opus)

## 一、评审范围

按 toon 子包读序评审：`README.md`、`11` 覆盖审计、`12` 本地环境探针、`15` 落地优先级、`17` 2026 市场补遗、`07` amara_local 实现交接、`source-registry.md`、`claim-register.seed.json`，以及关键证据 JSON（S11/S17/S18A/S18 NDC/S19）。

## 二、总体结论

**通过（附 1 个必修文档缺陷）。** 该研究包证据纪律优秀，是少见的"研究完备性"与"工程已验证"严格分离的范例：

- 验证脚本 `validate_toon_package.py` 全绿：40 claims / 19 candidates / 全部 coverage / placeholders OK / 退出码 0。
- 证据分级克制。S0–S19 的每一个 gate 都明确区分"已证明 / 未证明"，没有把研究结论冒充为成片。
- claim-register 边界措辞精确：S11=`build-blocked`、S16=`no-output`、S17=`nonblack debug-layer`、S18A=`proxy/cache ingest`、S19=`two debug 2D FX cards`，无一越界声称最终 toon 质量或 project-owned Niagara 可见。
- 无第三方资产污染：`git ls-files` 未发现任何被提交的 `.uasset/.umap/.fbx/.abc`；`.uasset` 仅生成于 `UE58McpProbe/Content/Amara/Toon/` sandbox。

## 三、评审重点逐条核验（对照 toon/OPUS_REVIEW_HANDOFF.md）

| # | 评审重点 | 结论 | 证据 |
| --- | --- | --- | --- |
| 1 | 每个 claim 的 evidence ID 都存在于 source-registry | **通过** | validator `check_claim_evidence_ids`（行 1093-1099）真实交叉校验；`CLAIMS OK count=40` |
| 2 | S17/S19 仍是 nonblack debug-layer MRQ/hash，非最终 toon | **通过** | claim `...MRQ-COMMANDLINE-HASH-NONBLACK-FRAME`、`...TWO-CARD-FX-LIBRARY-NONBLACK` 措辞均限定 debug-layer |
| 3 | S11 仍是 C++ wrapper 源码 + toolchain blocker，非已编译 | **通过** | claim `...PROJECT-WRAPPER-BUILD-BLOCKED`；MSVC `14.43.34808` 被 UE5.8 UBT 拒绝；plugin 在 uproject 中保持 disabled |
| 4 | S18A 仍是 proxy/cache 治理 + Sequencer binding，非真实 FBX/Alembic | **通过** | claim `...FBX-CACHE-SEQUENCE-INGEST` 限定 clean-room proxy；`MovieSceneSection.get_channels=false`，transform 曲线未 materialize |
| 5 | S18 Data Channel 仍是 payload/listener 合同级别 | **通过** | `ue_ndc_toon_impact_bridge.latest.json`：`highest_evidence_level=ndc_listener_asset_written`、`frames_rendered=0`，boundary 明确否认 runtime writes / populated Niagara / MRQ / 最终质量 |
| 6 | amara_local 建议可在不提交第三方资产前提下实现 | **通过** | `07` 实现交接全部基于 project-owned schema / dry-run gate / license gate；Odyssey/A-COM/Examples 一律 `adopt_private`/`benchmark_only` |

## 四、Open Decision（S20）裁定

OPUS_REVIEW_HANDOFF 提出："S20 应与当前路线一致（render-budget manifest + private sample topology review），被移除的 `impact_slash_timing_bridge` 文件集不算当前 claim。"

核验结果：**S20 已正确收敛**。

- `S20_render_budget_manifest` 已作为 render-budget gate 落地于 `ue_two_card_fx_library`（schema const、validator 行 864、latest.json 行 192-208，记录 elapsed/frame_count/bytes/advisory thresholds）。
- `private_sample_topology_report` 作为 S20 的私有拆解条目保留于 `16-mature-ue5-animation-casebook.md`（不提交资产）。
- 全包仅 `12` 行 389、probe 脚本行 52 出现 `op_impact_slash_arc`，且均为"曾请求 → fallback 解析到实际 `op_slash_arc`"的诚实记录，**不存在** `impact_slash_timing_bridge` 的悬挂 schema/script/claim 引用。

裁定：维持现状，无需变更。

## 五、发现的缺陷

### [必修] S19 PNG SHA-256 文档漂移

研究包自身纪律要求"manifest 记录 hash"，但 S19 的叙述文档与实际产物 hash 不一致：

| 来源 | S19 PNG SHA-256 |
| --- | --- |
| 实际磁盘文件 `outputs/toon/mrq/s19/...0000.png` | `d00e6773…fbfc3cda` |
| 渲染 manifest `s19_two_card_render_manifest.json` | `d00e6773…fbfc3cda` |
| 探针报告 `ue_two_card_fx_library.latest.json`（行 216） | `d00e6773…fbfc3cda` |
| **叙述文档**（README×2、`12`、`15`、`17`、`source-registry`） | **`4dbde373…f412deb3`（旧值）** |

- **根因**：S19 探针被重渲染（`latest.json` 为目录中最新文件，晚于各 md），产出**相同像素统计**（`non_black_pixels=78575`、`unique_color_count=607`、`cyan_focus=57104`、`magenta_slash=21471` 完全一致），但 PNG 字节编码不同 → 新 hash `d00e6773`。叙述文档未同步更新。
- **为何 validator 没拦住**：`validate_toon_package.py` 只校验 hash 的存在性/数量/与文件列表的对应关系，不 pin 具体 hash 字面值，也不校验 md 正文中的 hash 字符串。
- **影响范围**：纯文档可信度问题。claim-register **未引用**任一 hash（grep 计数 0），故机器可读 claim 不受影响；像素统计一致，结论方向不变。
- **对照**：S17 的 hash（`10c5db30…`）在磁盘、latest.json、5 处文档中**完全一致**，说明这是 S19 单点遗漏而非系统性问题。

**修复建议**：将 5 处文档中的 `4dbde373838c0c2d7844eb2e4727d297a878fc8c93915c025f53f502f412deb3` 全部替换为当前真值 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`。

### [建议] validator 增强（非阻塞）

S19 漂移暴露了一个流程缺口：探针重跑后，叙述 hash 可能与 `latest.json` / 磁盘 PNG 脱节而不被发现。建议在 `validate_toon_package.py` 增加一条轻量检查——对 S17/S19 这类已落地 hash 的 gate，断言对应 `latest.json` 的 `outputs.files[].sha256` 与磁盘文件实际 sha256 一致（若 `outputs/` 在校验环境可见）。这能把"文档/报告/产物三者 hash 一致"纳入可重复验证闭环。

## 六、可保留的优秀实践

- "已证明 / 未证明"双列表 + "不应声称的内容"清单，是防止研究结论通胀的有效模式。
- 每个本地 gate 都绑定可重跑命令行、结构化 JSON 报告、schema 校验，证据可追溯、可复现。
- license/source gate 与 `adopt_private`/`benchmark_only`/`technique_only` 分级，把第三方资产风险挡在 live apply 之前。

## 七、放行意见

研究包结论与 amara_local 实现交接**可作为 V2/R0 后端规划输入放行**。唯一必修项为上述 S19 hash 文档漂移，属低风险文档修订，修复后即可视为完全自洽。
