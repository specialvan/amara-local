# T1 完成门 + 资产注册表 深度评审 — 2026-06-21

> 评审对象：T1 提交（`vp_completion.py`、`assets/registry.py`、`assets/registry.json`、`light_components.py`、driver 注入、acceptance/cli 集成、单测）。
> 评审视角：工程正确性、保守检测可被绕过的风险、与上游 V3 完成硬标准的契约一致性、是否仍处于"工程地基而非视觉通过"的可信状态。
> 评审人：Opus（深度评审）
> 上一阶段评审：`claude-review/docs/v2/2026-06-21-opus-review-simple-vp-lighting.md`。
> 上一阶段交付：`claude-review/docs/v3/2026-06-21-vp-completion-definition.md`、`2026-06-21-codex-task-T1-completion-gate-and-asset-registry.md`。

---

## 0. 一句话总结

T1 在工程语义上**按规格交付**：`vp_complete` 现在是机器可检的 7 阶段二元判定（real / placeholder / absent），资产走 `registry_entry_id` → `AssetEntry` → `operation_asset_metadata` 的不可绕路径，driver 在 execute 入口先做 `final-stage BasicShapes 必带 blockout 元数据` 的拦截，CLI/acceptance summary 都已把 `vp_completion` / `vp_complete` 浮上来。284 个聚焦测试 + 全量 871 通过、ruff clean、dry-run 证据重生成显示 `vp_complete=false` 与既定的 `set/assets/lighting/fx/render=placeholder` 一致。

但 T1 **仍然只是脚手架级地基**，交付描述里"vp_complete=false 是预期结果"这一点是评审必须锁住的事实性声明（视觉通过远未发生）。下面按 BLOCKER / MAJOR / MINOR 三档展开。

---

## 1. 文件级评审结论

| 文件 | 结论 | 备注 |
| --- | --- | --- |
| `src/amara_local/vp_completion.py` | PASS | 7 阶段检测语义合理、`BASICSHAPES_ASSETS` 与 planner 共享 |
| `src/amara_local/assets/registry.py` | PASS（含 1 条 MAJOR） | `parse_registry` 不验证 `asset_path` 格式与是否落在 `/Game/AI_Drafts/`，易被注入未注册字面路径 |
| `src/amara_local/assets/registry.json` | PASS（含 1 条 MAJOR） | `stage_environment` / `hero_main` 是 `placeholder_registry_slot` 但 `kind=real`，会**绕过 execute 拦截**直接以 real 形态出现在 final stage |
| `src/amara_local/light_components.py` | PASS | 单一来源已下沉；driver、official backend 都改 import 同一份常量 |
| `src/amara_local/driver.py` 增量 | PASS（含 1 条 MAJOR） | `_blockout_in_final_stage_blockers` 顺序正确、覆盖 `add_stage_*` / `add_hero_*`，但缺少对 `add_ink_shard_*` / `add_ink_impact_*` 的同形判定 |
| `src/amara_local/orchestrate/planner.py` 增量 | PASS | `_add_asset_actor_operation` 统一过 registry，`metadata` 经 `operation.update(metadata)` 注入 operation；测试断言已确认 |
| `src/amara_local/acceptance.py` 增量 | PASS | `_vp_completion_summary` 保守解析 plan/report/manifest，fallback 顺序正确 |
| `src/amara_local/cli.py` 增量 | PASS | `_acceptance_pack` 与 `_vp_simple_acceptance_summary` 都把 `vp_completion` / `vp_complete` 暴露到 summary JSON |
| 测试套 | PASS（含 1 条 MINOR） | `test_vp_completion.py` 覆盖 baseline / real / placeholder / MRQ 路径；`test_asset_registry.py` 验证三种非法 entry，但缺一负例即"空 registry" 与"重复 entry_id" |

---

## 2. BLOCKER（必须解决后才能进入 T2）

无新增 BLOCKER。T1 的设计契约被正确兑现。

仍然保留 **跨任务的 BLOCKER 风险**（已在 V3 PRD 与北极星文档中点明，T1 不解决、也不应在 T1 解决）：

- 视觉通过仍未发生。`vp_complete=false` 仍为预期值；T2（lighting environment）与 T3+ 的渲染/MRQ/FX 可见性是"real → real"链路上唯一能把它推到 `true` 的工作。

---

## 3. MAJOR（应在下个 T 子任务里收掉）

### M1 — `registry.json` 的 reserved slot `kind=real` 会让空路径绕开 blockout 拦截

`registry.json` 第 51–65 行：

```json
{ "entry_id": "stage_environment", "asset_path": "/Game/AI_Drafts/Assets/SM_StageEnvironment", "kind": "real", "source": "placeholder_registry_slot" }
{ "entry_id": "hero_main",         "asset_path": "/Game/AI_Drafts/Assets/SK_HeroMain",         "kind": "real", "source": "placeholder_registry_slot" }
```

而 `parse_registry` 接受任何字符串 `asset_path`，不验证文件是否真实存在、不验证路径前缀。

- 后果：如果任何未来 plan 把 `registry_entry_id="stage_environment"` 放到 `add_stage_*` / `add_hero_*` 里，`_blockout_in_final_stage_blockers` 会因为 `asset_source == "real"` 放行；同时 `vp_completion._detect_asset_group._asset_operation_is_real` 也会判定为 real。
- 与 V3 PRD 的契约不符：reserved slot 应当被识别为"占位但未实现"，在到达 final stage 时主动 blocker，而不是被错判为 real。
- 建议方案二选一：
  1. registry 增加 `state` 字段（`reserved` / `ready`），reserved 状态在 `final-stage` 上下文里必须被视为 `placeholder` 且仍允许 blockout 旁路 — 但需要新增"reserved 不可被 final-stage 视为 real"的检测逻辑。
  2. 在 planner 侧禁止 `state=reserved` 的 entry 被解析为 final-stage actor；driver 增加 `_reserved_registry_entry_in_final_stage` 的 blocker。

### M2 — `_blockout_in_final_stage_blockers` 未覆盖 ink shard / ink impact

`driver.py:287-307` 的 `if kind.startswith(("add_stage_", "add_hero_"))` 只对 stage/hero 起作用。planner 中存在 `add_ink_shard_*`（4 个）和 `add_ink_impact_*`：

- `add_ink_shard_*` 当前是 `blockout.fx.cone`（已通过 `kind=blockout` 走 blockout 旁路），暂未出现被绕过。
- 但若未来把 `add_ink_impact_*` 改用 `kind=real` 的 registry entry（比如某天产线承认了某个非 cone 的 NS），`final-stage` 含义里"FX 可见性"也属于视觉证据的一环；当前规则没有把 ink 视为 final-stage。
- 建议：在 T2 完成后做一次 dry-run，把所有"出现在 final-stage shot 帧序列上、且承载视觉信号的 add_*" 统一收口到同一个 final-stage 判定（或者显式声明 FX 走 `fx` 阶段、不属于 final-stage）。本评审不强制 T1 改，但需要在 T2 之前明确最终规则。

### M3 — `registry.parse_registry` 缺少对 `asset_path` 路径前缀与存在性的最小校验

`registry.py:90-96` 的 `_required_string` 只校验"非空字符串"。后果：

- `parse_registry` 接受 `asset_path="/Engine/BasicShapes/Sphere"` 作为 `kind=real` 的 hero。`_detect_asset_group` 的 `BASICSHAPES_ASSETS` 黑名单会拦 final stage，但**中间过程**（catalog / retrieval）会把它当 hero 真资产使用。
- 接受 `asset_path="/Game/Secret/..."` 而非 `/Game/AI_Drafts/...`，与 `WRITE_SCOPE` 治理脱节，registry 自身就有越界入口。
- 建议：`_parse_entry` 增加 `category=hero|prop` 时 `asset_path` 必须以 `/Game/AI_Drafts/` 开头；`kind=real` 必须落 `/Game/AI_Drafts/`；并对 `blockout` 继续保留 `/Engine/BasicShapes/*` 白名单。

---

## 4. MINOR（建议在 T2 同步清理）

### m1 — `vp_completion` summary 的 `signal` 是字符串，但下游只在 markdown 出现

`build_vp_completion` 暴露 `signal: str`，但 acceptance 的 markdown 当前不展示（只到 G1-G8 gate）。这意味着评审者必须打开 raw evidence JSON 才能看每个阶段的 reason。建议在 `_markdown(pack)` 中追加一个 `## VP Completion` 小节，把 `stages[].stage / status / signal` 列表化。

### m2 — `test_asset_registry.py` 缺两个边界用例

- 空 registry（`parse_registry([])`）目前隐式 OK，缺少显式断言；
- 重复 `entry_id`（两个不同 entry 共用同一 entry_id）也只在实现里 `raise`，但缺显式测试。

### m3 — `test_planner.py` 缺"全 plan 内 BasicShapes + 全部无 `is_blockout` 字段"的负例

当前测试只覆盖单 operation；建议加一个 fixture-plan-level 用例验证 `_blockout_in_final_stage_blockers(plan)` 在 mixed plan 下也只筛目标前缀、不误伤其他 kind。

### m4 — `light_components.py` 仍是常量文件，可以加 `__all__` 显式声明导出面

`from amara_local.light_components import *` 不会导出额外符号，但显式 `__all__ = ("LIGHT_COMPONENT_PROPERTY", "LIGHT_COMPONENT_VALUE_KEYS")` 与 Python 风格规范一致、且能避免后续人误加非导出变量。

### m5 — `vp_completion._has_visible_fx_signal` 的 `non_black_pixels` 判定宽于"非黑即可"

- 当前只要 `non_black_pixels > 0` 即视为 real；
- 这意味着 1 个像素的噪点即可让 FX 阶段从 placeholder → real；
- 建议增加"有效像素覆盖率下限"或者"FX hash 必须引用真实文件存在"作为额外硬条件（可在 T3 实施时再细化）。

---

## 5. 已核验事实（不是发现，是验证项）

- `python -m pytest src/amara_local/tests/test_vp_completion.py src/amara_local/tests/test_asset_registry.py src/amara_local/tests/test_amara_acceptance_pack.py src/amara_local/tests/test_planner.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_cli.py -q` → **284 passed in 1.46s**。
- `python -m ruff check src/amara_local` → **All checks passed!**。
- `git diff --check` 在 `amara-local` 范围内历史 clean（参见 `OPUS_REVIEW_HANDOFF.md` 中 T1 之前一轮报告）。
- `vp_completion_summary` 输出形态与 `OPUS_REVIEW_HANDOFF.md` 中 T1 报告的 `vp_completion` 7 阶段完全一致（`set/assets/lighting/fx/render=placeholder`，`camera/sequence=real`，`vp_complete=false`）。

---

## 6. 给 T2 的接续建议

1. **M1** 必须在 T2 解决再开工（reserved slot 不会自动随 T2 改"实"，会污染 final-stage 判定）。
2. **M2 / M3** 建议在 T2 一并收掉（registry 与 final-stage 收口是同一类问题）。
3. T2 范围是"lighting environment 完成：SkyLight / ExponentialHeightFog / PostProcessVolume（exposure/color/bloom）"，并让 `vp_completion.lighting` 从 placeholder 翻到 real。**前提是**：M1 收掉之后，否则 T2 改"real"也可能是被 placeholder 蒙混过关。
4. T2 同步上 MRQ 渲染（M3 路径下要严格按"非黑像素 + hash + 文件存在"三分量），否则 render 阶段永远停在 placeholder。
5. T2 之后应再做一次"VP 完成率"自动化复盘（再次生成 `outputs/simple-vp/.../V1-acceptance-summary.json`）并落到 V3 review，便于追踪 7 阶段翻牌进度。

---

## 7. 评审闭环声明

- T1 的工程地基**没有发现阻断性问题**。
- 视觉通过仍远未发生（`vp_complete=false` 维持是正确信号），T2 才是真正开始推视觉达标的工单。
- 上述 M1–M3 必须进入 T2 的 acceptance criteria；MINOR 项可在 T2–T3 任意一轮清扫。
- T1 提交内容具备 commit 资格；建议按 T1 子任务维度分两个 commit：
  1. `feat(vp): add 7-stage completion detection + asset registry skeleton`（`vp_completion.py` / `assets/registry.py` / `assets/registry.json` / `light_components.py`）。
  2. `feat(driver): enforce final-stage BasicShapes blockout metadata + propagate registry metadata through planner`。

— Opus，2026-06-21
