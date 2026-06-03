# UE5 漫剧动效系统一期 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 4 个 Sprint 内交付「剧本输入 -> UE5 预览渲染任务」的最小可执行闭环，并建立后续风格与校验能力的扩展位。  
**Architecture:** 采用三层结构：`data`（schema/validator）、`tasks`（Ticket 对应服务）、`orchestrator`（主流程编排）。每个 Ticket 保持独立输入输出，统一用版本化 JSON 传输。UE5 侧先以配置导出与可调用任务为目标，后续再增强自动化资产生成。  
**Tech Stack:** Python 3.11、Pydantic v2、JSON Schema、pytest、UE5 Python API（Sequencer/Niagara/MRQ）、YAML/JSON 配置。

---

## 1. 里程碑与日期（Asia/Shanghai）

- Sprint 1: 2026-04-27 ~ 2026-05-08（T1/T2/T3）
- Sprint 2: 2026-05-11 ~ 2026-05-22（T4/T5/T6）
- Sprint 3: 2026-05-25 ~ 2026-06-05（T7/T8）
- Sprint 4: 2026-06-08 ~ 2026-06-19（T9/T10/T11）

**硬门禁（Gate）**
- G1（Sprint 1 末）: 任意短剧本可稳定生成符合 schema 的分镜 JSON。
- G2（Sprint 2 末）: 动作+特效+工程编排输出可在 UE5 项目中被读取并还原配置。
- G3（Sprint 3 末）: Preview/Final 渲染任务可执行，闭环一键跑通。
- G4（Sprint 4 末）: 增强层（风格/一致性/反馈）上线，生成偏差报告与经验沉淀。

## 2. 仓库结构（先建骨架）

### Task 0: 项目初始化与目录基线

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/ue5_mangju_pipeline/__init__.py`
- Create: `src/ue5_mangju_pipeline/data/schema_version.py`
- Create: `src/ue5_mangju_pipeline/data/models/`
- Create: `src/ue5_mangju_pipeline/data/validators/`
- Create: `src/ue5_mangju_pipeline/tasks/`
- Create: `src/ue5_mangju_pipeline/orchestrator/pipeline_runner.py`
- Create: `src/ue5_mangju_pipeline/integrations/ue5/`
- Create: `schemas/`
- Create: `tests/`

- [ ] Step 1: 初始化 Python 工程与依赖（pydantic、pytest、jsonschema、pyyaml）。
- [ ] Step 2: 建立三层目录并补齐 `__init__.py`。
- [ ] Step 3: 建立 `schemas/` 与 `tests/fixtures/` 基线文件夹。
- [ ] Step 4: 运行 `pytest`，预期 0 test collected 且退出码 0。

## 3. Sprint 1（P0 起步：T1/T2/T3）

### Task 1: T1 剧本结构化拆解

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t1_script_structuring.py`
- Create: `src/ue5_mangju_pipeline/data/models/script.py`
- Test: `tests/tasks/test_t1_script_structuring.py`
- Test Data: `tests/fixtures/scripts/basic_short_script.txt`

- [ ] Step 1: 为 `scene/character/emotion/conflict/beat` 定义 Pydantic 模型。
- [ ] Step 2: 编写解析器，将短剧本文本拆成稳定 JSON（无人工补字段）。
- [ ] Step 3: 增加空行、标点、角色缺失场景的容错逻辑。
- [ ] Step 4: 覆盖单测（至少 3 条脚本样例）。
- [ ] Step 5: `pytest tests/tasks/test_t1_script_structuring.py -v` 全绿。

### Task 2: T2 统一 JSON Schema

**Files:**
- Create: `schemas/script.schema.json`
- Create: `schemas/storyboard.schema.json`
- Create: `schemas/action.schema.json`
- Create: `schemas/vfx.schema.json`
- Create: `schemas/style.schema.json`
- Create: `src/ue5_mangju_pipeline/data/validators/schema_registry.py`
- Test: `tests/data/test_schema_registry.py`

- [ ] Step 1: 定义字段命名规范（snake_case）和版本字段 `schema_version`。
- [ ] Step 2: 固化每层必填/可选字段，并标注扩展位（`x_` 前缀）。
- [ ] Step 3: 实现 schema 注册与按类型校验器。
- [ ] Step 4: 用 T1 输出样本做校验测试，确保可被后续模块消费。
- [ ] Step 5: `pytest tests/data/test_schema_registry.py -v` 全绿。

### Task 3: T3 分镜生成

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t3_storyboard_generation.py`
- Create: `src/ue5_mangju_pipeline/data/models/storyboard.py`
- Test: `tests/tasks/test_t3_storyboard_generation.py`

- [ ] Step 1: 读取 script JSON 并按 beat 生成 shot 序列。
- [ ] Step 2: 输出字段 `shot_size/duration_sec/camera_motion/focus/transition`。
- [ ] Step 3: 保证每个 beat 至少映射 1 个 shot。
- [ ] Step 4: 输出自动通过 `storyboard.schema.json`。
- [ ] Step 5: `pytest tests/tasks/test_t3_storyboard_generation.py -v` 全绿。

**Sprint 1 交付物**
- [ ] `script -> storyboard` CLI 可跑通。
- [ ] 至少 5 份脚本样本回归通过。
- [ ] G1 门禁通过。

## 4. Sprint 2（P0 主体：T4/T5/T6）

### Task 4: T4 动作编排

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t4_action_orchestration.py`
- Create: `src/ue5_mangju_pipeline/data/models/action.py`
- Test: `tests/tasks/test_t4_action_orchestration.py`

- [ ] Step 1: 读取 storyboard，按 shot 生成 `startup/charge/burst/recovery`。
- [ ] Step 2: 增补 `hit_react/displacement/facial_change` 字段。
- [ ] Step 3: 增加 `animation_state_key` 映射便于 Animation Blueprint 使用。
- [ ] Step 4: 保障动作时间轴与 shot 时长一致。
- [ ] Step 5: 单测覆盖动作时序与镜头对应关系。

### Task 5: T5 特效参数生成

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t5_vfx_parameter_generation.py`
- Create: `src/ue5_mangju_pipeline/data/models/vfx.py`
- Create: `src/ue5_mangju_pipeline/templates/vfx/ink.yaml`
- Create: `src/ue5_mangju_pipeline/templates/vfx/sword_aura.yaml`
- Create: `src/ue5_mangju_pipeline/templates/vfx/trail.yaml`
- Test: `tests/tasks/test_t5_vfx_parameter_generation.py`

- [ ] Step 1: 根据动作计划生成 Niagara/材质参数集合。
- [ ] Step 2: 固化 `emission_rate/lifetime/color_curve/alpha_curve/noise_strength`。
- [ ] Step 3: 接入三类模板（墨效、剑气、拖尾）并支持覆盖参数。
- [ ] Step 4: 输出通过 `vfx.schema.json`。
- [ ] Step 5: 单测验证模板复用与扩展性。

### Task 6: T6 工程编排

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t6_project_assembly.py`
- Create: `src/ue5_mangju_pipeline/integrations/ue5/blueprint_mapper.py`
- Create: `src/ue5_mangju_pipeline/integrations/ue5/sequencer_mapper.py`
- Create: `src/ue5_mangju_pipeline/integrations/ue5/niagara_mapper.py`
- Create: `src/ue5_mangju_pipeline/integrations/ue5/render_job_mapper.py`
- Test: `tests/tasks/test_t6_project_assembly.py`

- [ ] Step 1: 汇总 T3/T4/T5 输出生成 UE5 工程配置 JSON。
- [ ] Step 2: 生成 Blueprint/Sequencer/Niagara/RenderJob 四类配置块。
- [ ] Step 3: 增加批量写入和自动保存开关配置。
- [ ] Step 4: 产出一套可导入 UE5 的最小镜头配置。
- [ ] Step 5: 集成测试验证可被渲染模块调用。

**Sprint 2 交付物**
- [ ] `script -> ue5_project_config` 一键输出。
- [ ] 至少 1 套可导入工程配置样例。
- [ ] G2 门禁通过。

## 5. Sprint 3（P0 闭环：T7/T8）

### Task 7: T7 渲染控制

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t7_render_control.py`
- Create: `src/ue5_mangju_pipeline/data/models/render.py`
- Test: `tests/tasks/test_t7_render_control.py`

- [ ] Step 1: 生成 Movie Render Queue 配置。
- [ ] Step 2: 区分 Preview/Final 两套参数（分辨率、采样、抗锯齿、编码）。
- [ ] Step 3: 输出 `task_status/log_path/retryable`。
- [ ] Step 4: 增加失败重试标记策略。
- [ ] Step 5: 单测验证任务可追踪性。

### Task 8: T8 最小闭环联调

**Files:**
- Modify: `src/ue5_mangju_pipeline/orchestrator/pipeline_runner.py`
- Create: `src/ue5_mangju_pipeline/cli.py`
- Test: `tests/integration/test_t8_minimum_closed_loop.py`

- [ ] Step 1: 串联 T1-T7 全链路执行。
- [ ] Step 2: 实现 `run-preview` 命令输出完整预览配置。
- [ ] Step 3: 保障无需人工逐项补字段。
- [ ] Step 4: 输出阶段性日志与中间产物目录。
- [ ] Step 5: 集成测试通过并产出示例结果。

**Sprint 3 交付物**
- [ ] 闭环命令可运行：`python -m ue5_mangju_pipeline.cli run-preview --script <path>`。
- [ ] 示例脚本可产出可执行预览渲染任务配置。
- [ ] G3 门禁通过。

## 6. Sprint 4（P1/P2 增强：T9/T10/T11）

### Task 9: T9 风格板生成

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t9_styleboard_generation.py`
- Create: `src/ue5_mangju_pipeline/data/models/style.py`
- Test: `tests/tasks/test_t9_styleboard_generation.py`

- [ ] Step 1: 生成调色板、对比度、纸感、墨渗、边缘柔化参数。
- [ ] Step 2: 输出基础风格约束并挂接到分镜层。
- [ ] Step 3: 结果通过 `style.schema.json`。

### Task 10: T10 一致性校验

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t10_consistency_validation.py`
- Create: `src/ue5_mangju_pipeline/data/models/validation_report.py`
- Test: `tests/tasks/test_t10_consistency_validation.py`

- [ ] Step 1: 校验角色/服装/镜头节奏/特效动作匹配/风格统一性。
- [ ] Step 2: 至少识别三类错误并给出修正建议。
- [ ] Step 3: 输出偏差报告供二次迭代消费。

### Task 11: T11 反馈学习记录

**Files:**
- Create: `src/ue5_mangju_pipeline/tasks/t11_feedback_learning_log.py`
- Create: `src/ue5_mangju_pipeline/data/models/feedback.py`
- Create: `outputs/learning/` (runtime generated)
- Test: `tests/tasks/test_t11_feedback_learning_log.py`

- [ ] Step 1: 记录渲染日志、人工评价、偏差原因、版本变更。
- [ ] Step 2: 生成经验沉淀文件（JSONL/Markdown）。
- [ ] Step 3: 保证每次渲染可追溯。

**Sprint 4 交付物**
- [ ] 风格与一致性检查接入闭环主流程。
- [ ] 学习记录可按版本查询。
- [ ] G4 门禁通过。

## 7. 依赖关系执行策略

- [ ] 先锁定 T2（schema），其余模块一律禁止绕过 schema 直连。
- [ ] 每个 Ticket 输出都必须带 `schema_version` 与 `trace_id`。
- [ ] 每个 Sprint 末保留 1 天只做联调与回归，不新增需求。
- [ ] T8 通过前，禁止进入质量增强优化（T9/T10/T11）。

## 8. 质量门禁与验证

- [ ] 单测覆盖率目标：核心任务层 >= 80%。
- [ ] 集成测试必须覆盖 `T1 -> T7` 全链路至少 1 条 happy path。
- [ ] 失败用例至少包含：schema 缺字段、动作时序越界、模板不匹配。
- [ ] UE5 侧验证至少包含 1 组 Sequencer + Niagara + MRQ 可执行配置。

## 9. 风险与缓解

- [ ] 风险：schema 频繁变更导致模块返工。缓解：T2 冻结后仅做向后兼容扩展。
- [ ] 风险：UE5 API 版本差异。缓解：`integrations/ue5` 隔离适配层并维护版本矩阵。
- [ ] 风险：联调阶段性能抖动。缓解：Preview 参数固定低成本，Final 参数单独档位。

## 10. 开工日（2026-04-27）执行清单

- [ ] 创建仓库基线与 Python 项目结构（Task 0）。
- [ ] 完成 T1 第一版解析与测试样本。
- [ ] 完成 T2 第一版 schema 与校验器。
- [ ] 打通 T3 第一版并产出首个 storyboard JSON。
- [ ] 当日输出 Sprint 1 Day-1 日报与阻塞项。

