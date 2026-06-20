# codex 子任务 T1 — VP 完成验收门 + 资产注册表地基

- 日期:2026-06-21
- 指挥:Claude (Opus) → codex
- 前置阅读:`2026-06-21-vp-completion-definition.md`(标准)、`2026-06-21-prd-vp-visual-quality.md`(工作包 W1)、`claude-review/docs/v2/2026-06-21-opus-review-simple-vp-lighting.md`(M1/L1 顺手修)
- 红线:沿用 [[ue58-mcp-governance]];写路径锁 `/Game/AI_Drafts/`;TDD(先 RED 后 GREEN);副本工程 live 验证;中文 commit;不复现即不通过。

> **为什么 T1 是这个而不是直接换真实角色**:要让"主体"阶段真正变 `real` 需要真实 mesh 素材(内容依赖)。但 T1 这两件事是**纯工程、零内容依赖**,且是后续每一步的地基:有了"完成验收门"才能量化每个阶段进度,有了"资产注册表"材质/灯光/渲染才有挂载点。做完 T1,推荐下一步做**灯光环境(阶段4)**——codex 用引擎资产即可自主完成,拿第一个可见胜利。

---

## Part A — VP 完成验收门(把标准变成机器判定)

### 目标
在 acceptance pack 产出 `vp_completion` evidence 块,对 7 个阶段各输出 `{stage, status, signal}`,并给 `vp_complete = all(status=="real")`。判定规则见完成定义文档第 1 节。

### 实现要点
- 新增单一来源常量模块(如 `amara_local/vp_completion.py`):
  - `BASICSHAPES_ASSETS = frozenset({"/Engine/BasicShapes/Cube", ".../Sphere", ".../Cylinder", ".../Cone"})`
  - 7 个阶段的 id 与判定函数 `detect_stage_status(stage, plan, report) -> "real"|"placeholder"|"absent"`。
- 判定信号(最小可行版,后续阶段任务会强化):
  - 阶段1 场景 / 阶段2 主体:扫描 `add_stage_*` / `add_hero_*` operation 的 `asset_path`;若 ∈ BASICSHAPES 且未标 `is_blockout=true` → `placeholder`;否则 `real`。
  - 阶段3 摄影机:存在 camera operation + sequencer push-in 轨 → `real`。
  - 阶段4 灯光:plan 含 SkyLight + PostProcessVolume 且曝光已配置 → `real`,否则 `placeholder`。
  - 阶段5 特效:report 中 FX 层有非黑像素/hash 或 `visible_niagara` → `real`,否则 `placeholder`。
  - 阶段6 动画:存在 sequencer create/range/display-rate 链 → `real`。
  - 阶段7 渲染:输出 executor 为 MRQ/MovieGraph 且 manifest 有 output-hash → `real`;CaptureViewport → `placeholder`。
- acceptance summary 增加 `vp_completion` 与 `vp_complete` 字段;**不改变** V1 G1-G8 现有判定(完成门是叠加的量化视图,不是回归门)。

### RED 测试(先写,必须先失败)
1. `test_vp_completion_reports_current_baseline_as_placeholder`:默认 simple VP plan(全 BasicShapes + PointLight + CaptureViewport)→ 阶段 1/2/4/5/7 = `placeholder`,3/6 = `real`,`vp_complete=False`。
2. `test_vp_completion_marks_real_asset_stage`:当某 hero actor `asset_path` 为非 BasicShapes 真实 mesh 时,阶段 2 = `real`。
3. `test_vp_completion_blockout_basicshape_is_placeholder`:BasicShapes 即使标 `is_blockout=true`,成片阶段仍记 `placeholder`(blockout 不算完成,仅免门禁阻断)。
4. `test_vp_completion_render_stage_real_for_mrq`:report 输出 executor=MRQ/MovieGraph + output-hash → 阶段 7 = `real`;CaptureViewport → `placeholder`。

### DoD(Part A)
- [ ] `vp_completion` + `vp_complete` 进入 acceptance summary,字段稳定可序列化。
- [ ] 上述 4 个 RED 测试全绿。
- [ ] 对 `trace-simple-vp-live-dual-captures-1` 复跑 acceptance,`vp_complete=False` 且 5 个看得见阶段为 `placeholder`(与现实一致,不谎报)。

---

## Part B — 资产注册表地基 + BasicShapes 成片门禁

### 目标
把 planner 写死的 `BOX/SPHERE/CYLINDER/CONE_PROXY_ASSET` 收口到**资产注册表**,每个场景/主体 actor 通过 registry 条目解析 `asset_path`,并携带 `is_blockout` 元数据;新增门禁:成片阶段(`add_stage_*` / `add_hero_*`)若用 BasicShapes 且未显式 `is_blockout=true` → execute 前 blocker。

### 实现要点
- 新增 `amara_local/assets/registry.py` + 数据文件 `amara_local/assets/registry.json`:
  - `AssetEntry`: `{entry_id, asset_path, category: set|hero|prop|fx, kind: real|blockout, source, license_note}`
  - `resolve(entry_id) -> AssetEntry`;校验 `asset_path` 非空、`category/kind` 合法(schema-based validation,失败即报)。
  - 种子条目:把当前 BasicShapes 用法登记为 `kind=blockout`(保证现有链不破);预留 `hero_main` / `stage_environment` 等 `kind=real` 槽位(asset_path 由你后续填真实 mesh,或 codex 后续任务拉免费资产)。
- planner.py:`_simple_vp_scene_actor_operations` 内每个 `_add_asset_actor_operation` 改为先 `registry.resolve(entry_id)`,operation 上携带 `asset_source: real|blockout`(供 Part A 阶段1/2 判定)。**保持 operation 形态与现有测试兼容**,新增字段不破坏既有断言(必要时同步更新断言)。
- 门禁:在 driver 预检(参照现有 `_preflight_execute_blockers` 模式)加 `_blockout_in_final_stage_blockers`:成片阶段 actor 用 BasicShapes 且 `asset_source != blockout`(即没主动声明是 blockout)→ blocker。**注意默认行为**:种子把 BasicShapes 标 blockout,所以现有链仍可执行(不阻断),只是 Part A 把它判为 `placeholder`。
- 顺手处理 v2 评审遗留:**L1 死变量**(driver.py:1532)删除;**M1 灯光白名单双副本**抽到单一来源模块(driver 与 official_ue58 共用),本任务一并完成。

### RED 测试(先写,必须先失败)
1. `test_asset_registry_resolves_seed_entries`:resolve 已登记 entry → 返回正确 `asset_path/category/kind`;未登记 → 报错。
2. `test_asset_registry_rejects_invalid_entry`:缺 asset_path / 非法 category / 非法 kind → 校验失败。
3. `test_planner_scene_actors_resolve_via_registry`:simple VP plan 的场景/主体 operation 的 `asset_path` 来自 registry,且带 `asset_source` 字段。
4. `test_execute_blocks_basicshape_hero_without_blockout_flag`:构造一个 hero actor 用 BasicShapes 但 `asset_source` 非 blockout → execute `status=blocked`,blocker 指明成片阶段禁裸 BasicShapes,且未发出工具调用。
5. `test_execute_allows_blockout_flagged_basicshape`:同上但显式 `asset_source=blockout` → 不被该门禁阻断(仍按现有链执行)。
6. `test_light_component_whitelist_single_source`(M1):driver 与 official_ue58 引用同一份白名单常量(import 同一模块,无重复定义)。
7. ruff 干净(L1):`python -m ruff check src/amara_local` 无 F841。

### DoD(Part B)
- [ ] registry 模块 + 数据文件落地,schema 校验完整。
- [ ] planner 场景/主体 actor 全部经 registry 解析,operation 带 `asset_source`。
- [ ] 成片阶段 BasicShapes 门禁生效,默认链不被破坏(BasicShapes 已标 blockout)。
- [ ] M1 白名单单一来源 + L1 死变量清除。
- [ ] 上述 7 个 RED 测试全绿;全量 `pytest src/amara_local/tests -q` 全绿;`ruff` 干净。
- [ ] 副本工程 `vp simple --execute` live 复跑:status=executed、blockers=0、acceptance 仍 ready、`vp_completion` 如实反映(阶段 1/2 仍 placeholder,因 BasicShapes blockout)。

---

## 验证与提交

```powershell
python -m pytest src/amara_local/tests -q
python -m ruff check src/amara_local
# 副本工程 live:
python -m amara_local.cli vp simple --output-root outputs/simple-vp --trace-id trace-t1-completion-gate-1 --execute --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp --ue-root "G:\SteamLibrary\UE_5.8" --uproject "D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject" --acceptance-pack-output outputs/simple-vp/trace-t1-completion-gate-1/V1-acceptance-pack.md --acceptance-summary-output outputs/simple-vp/trace-t1-completion-gate-1/V1-acceptance-summary.json
```

提交拆分:① VP 完成验收门(Part A);② 资产注册表 + 成片门禁 + M1/L1(Part B)。中文 commit,范围外 `amara-research` 运行期产物不纳入。

---

## T1 之后(预告,不在本任务内)
- **T2 = 灯光环境(阶段4 → real)**:SkyLight + 引擎 HDRI + ExponentialHeightFog + PostProcessVolume(曝光/色阶/bloom)。**codex 全自主、引擎资产、视觉跳变最大、复用 resolve→configure 模式。这是第一个能把看得见阶段变绿的任务。**
- **T3 = NPR 材质(阶段1/2 上色 → 配合真实资产)**;**T4 = MRQ 终帧(阶段7 → real)**;**T5 = 可见 FX(阶段5 → real)**。
- **真实主体 mesh** 是内容输入:你提供(MetaHuman/采购)或后续 codex 拉免费资产填 registry 的 `kind=real` 槽位,届时阶段 2 自动变 `real`。
