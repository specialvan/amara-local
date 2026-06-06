# Opus 深度评审报告 — amara-local V1/V2(Codex 交付)

- 日期:2026-06-06
- 评审人:Claude (Opus) 代理
- 评审范围:`OPUS_REVIEW_HANDOFF.md` + `opus-review/2026-06-06-*`(共 8 份交接文档)
- 评审方法:文档主张逐条与**实际源码 / git 工作区 / 实跑 pytest** 交叉验证(trust-but-verify)
- 工作目录:`D:\workspace\ue5-niagara\amara-local`,当前分支 `master`,HEAD=`9b4c095`

---

## 0. 结论速览(TL;DR)

| 维度 | 结论 |
| --- | --- |
| 架构与安全设计 | **合格,质量高**。后端抽象、execute 预检阻断、上下文侧信道隔离、风险后端登记的设计与文档一致,且代码实现真实可查。 |
| 文档「244 passed」核心证据 | **不成立(阻断级)**。当前工作区实跑为 `6 failed, 240 passed`;即使 stash 掉未提交改动,committed 树也只有 `1 failed, 243 passed`。 |
| 提交卫生 | **不合格**。存在「半成品」未提交改动,且测试通过依赖 **范围外** `amara-research` 目录的未提交 schema 改动。 |
| 是否可作为 V1/V2 验收通过证据 | **否**。在测试转绿且证据可复现前,不应据此判定 G1-G11 通过。 |

---

## 1. 阻断级问题(BLOCKER)

### B1. 全套 8 份文档的「244 passed」无法复现,当前工作区为红
- **主张**:每份 handoff 都以 `python -m pytest -q` → `244 passed` 作为核心验收证据。
- **实测(工作区现状)**:
  ```
  python -m pytest -q
  6 failed, 240 passed in 2.61s
  ```
- **失败用例**:
  - `test_cli.py::test_acceptance_v2_readiness_command_reports_skill_pack_policy_gap`
  - `test_cli.py::test_acceptance_v2_readiness_command_reports_context_ref_policy_gap`
  - `test_cli.py::test_acceptance_v2_readiness_command_reports_context_ref_path_mismatch`
  - `test_cli.py::test_acceptance_v2_readiness_command_can_discover_outputs_evidence`
  - `test_cli.py::test_acceptance_v2_readiness_accepts_r3_planner_and_context_evidence`
  - `test_v2_readiness_pack.py::test_build_v2_readiness_pack_summarizes_r3_planner_evidence`
- **影响**:文档级核心验收证据与真实仓库状态**直接矛盾**。任何依赖「244 passed」做版本放行的决策都不成立。

### B2. 未提交的「technique_ref 闭环校验」是半成品,逻辑本身存在缺口
- **未提交改动**(`git diff src/amara_local/acceptance.py`):`_skill_pack_policy_gaps()` 新增校验——每个 skill pack 的 `technique_ref` 必须出现在 OperationPlan 顶层 `technique_refs` 中,否则报 `skill pack technique_ref missing from OperationPlan technique_refs`。
- **缺口**:`orchestrate/planner.py` 第 49-50 行,顶层 `technique_refs` 与 `skill_packs` **都直接来自 `shot_spec`,二者之间没有任何关联逻辑**:
  ```python
  "technique_refs": list(shot_spec.get("technique_refs") or []),
  "skill_packs": list(shot_spec.get("skill_packs") or []),
  ```
  即:planner 从不保证 skill pack 的 `technique_ref` 会被写入顶层 `technique_refs`。因此**合法生成的计划也会触发新 gap**。
- **现象**:作者只新增了一个正向用例 `test_acceptance_v2_readiness_command_reports_unlinked_skill_pack_gap`,却**未同步修正 6 个既有用例**的 fixture,导致整套转红。
- **判定**:这是一次「测试未跑完/未自洽就停手」的提交前状态。要么补齐 planner 的 technique_ref 传播逻辑,要么撤回该校验,二选一,且必须让全套转绿。

### B3. 「244 passed」隐性依赖范围外 `amara-research` 的未提交 schema 改动
- **现象**:`git stash`(仅暂存 amara-local 改动)后实跑:
  ```
  1 failed, 243 passed
  FAILED test_backend_inventory.py::test_build_official_backend_inventory_records_read_only_probe
  → jsonschema.ValidationError
  ```
- **根因**:`amara-research/backend_inventory.schema.json` 有**未提交**改动(enum 新增 `slate_ui_automation`),amara-local 的测试依赖它才能过 schema 校验。
- **冲突点**:`OPUS_REVIEW_HANDOFF.md` 明确声明 `../amara-research` 的脏文件**不在本次 amara-local 评审/提交范围**(Non-Scope 第 37 行)。但实际上 amara-local 测试通过性**强耦合**于该范围外脏文件。
- **判定**:这是范围隔离被破坏。`backend_inventory.schema.json` 是被 amara-local 测试消费的契约,要么把该 schema 纳入 amara-local 受控范围,要么在 amara-local 内固化一份契约副本,不能让「绿/红」取决于一个被声明为 out-of-scope 的未提交文件。

---

## 2. 设计与实现验证(已核对为真,质量良好)

以下主张经源码核对**属实**,设计稳健,值得肯定:

| 主张 | 核对位置 | 结论 |
| --- | --- | --- |
| execute 预检阻断 unknown / escape_hatch / 任意 destructive | `driver.py:155-191 _preflight_execute_blockers` | ✅ 真实,先于 toolset 加载即阻断;rollback delete 作为受控例外且二次走 `assert_not_protected`/`assert_write_scope` |
| 危险工具仅生成 approval_request 审计件、绝不绕过阻断 | `driver.py:237-297` + `_status` | ✅ approval_request 仅审计;`status=blocked`,`tool_calls=[]` |
| ContextEvidence 强制 `operation_plan_dependency=false` / `execute_path=false` | `context/types.py:39-40` 硬编码 | ✅ 侧信道隔离真实 |
| context_refs 去除重负载、仅保留引用元数据 | `context/refs.py` | ✅ payload 被丢弃,仅留 source/status/query/path/license/blockers |
| 风险后端 strayspark / ue-mcp 不可被 router 选中 | `backends/router.py:25-29` | ✅ `DEFAULT_RISK_ONLY_BACKEND_IDS` 守卫,直接 `raise ValueError` |
| G2/G5 要求真实 execute-mode manifest + 引用截图 | `acceptance.py:508-598`,`live_ready` 同时门控 G2/G5 | ✅ 保守门控,预览态/畸形 manifest/无截图均 not_passed |
| G10 拒绝 unknown/escape_hatch/destructive 编译调用 | `acceptance.py:1638-1665` | ✅ `G10_UNSAFE_SAFETY_CLASSES` 集合校验 |

**结论**:安全治理「红线」设计是这套交付里最扎实的部分,文档对它的描述基本准确,没有发现「文档说阻断、代码实际放行」的危险偏差。

---

## 3. 风险与提交卫生问题(非阻断,但需整改)

- **R1 git 工作区脏**:`acceptance.py` / `test_cli.py` / `test_v2_readiness_pack.py` 三个 amara-local 受控文件处于未提交状态,且处于红灯。违反全局规则「每轮任务执行完详细 commit」。
- **R2 范围外目录污染**:`amara-research/` 下有未提交改动(`UE58McpProbe.uproject`、`backend_inventory.schema.json`)与大量未跟踪文件(`Content/`、`Plugins/`、`toon/`),与 handoff 的 Non-Scope 声明冲突。建议在 amara-local 的 `.gitignore` / 提交流程中显式隔离。
- **R3 证据可复现性**:文档里的 `python -m pytest -q → 244 passed` 应改为「可从干净 checkout 复现」的命令序列;当前形态下,任何人 clone 后都无法复现该数字。

---

## 4. 整改建议(按优先级)

1. **(P0)** 决定 technique_ref 闭环校验去留:
   - 方案 A(推荐):在 `planner.py` 生成计划时,把每个 skill pack 的 `technique_ref` 并入顶层 `technique_refs`(去重),使校验对合法计划恒为真;
   - 方案 B:撤回 `acceptance.py` 中新增校验与新用例。
   - 无论哪种,**必须让 `src/amara_local/tests` 全绿**。
2. **(P0)** 解决 schema 范围耦合:将 `backend_inventory.schema.json` 纳入 amara-local 受控副本,或在测试内 vendoring,消除对 `amara-research` 脏文件的依赖。
3. **(P1)** 修复后重跑并记录可复现证据:`python -m pytest -q`(干净树)、`--cov` 覆盖率,更新 8 份 handoff 的验收数字。
4. **(P1)** 按全局规则中文 commit 收口本轮改动;`amara-research` 脏文件单独处理、勿混入 amara-local 提交。
5. **(P2)** 在 CI 增加「干净 checkout + pytest -q」门禁,防止再次出现「文档绿、仓库红」。

---

## 5. 验收判定

- **V1 G1-G8**:设计与门控逻辑合格;但因 B1/B3,当前**不能**判定 live 验收证据可复现,**暂缓通过**。
- **V2 R1 后端抽象 / R2 社区预检 / 风险登记**:设计合格,安全红线真实有效,可作为**设计评审通过**;但工程交付状态(B1/B2/B3)使其**不能判定为「可放行」**。
- **V2 R3 上下文/就绪包**:侧信道隔离与就绪语义设计合格;但 R3 相关用例正是当前 6 个红灯的主战场,**必须修复后复评**。

**总体:设计 PASS,工程交付 NOT-READY。在 B1-B3 关闭前不予版本放行。**
