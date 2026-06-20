# Opus 深度评审报告 — amara-local Simple VP 场景质量/灯光切片(Codex 交付)

- 日期:2026-06-21
- 评审人:Claude (Opus) 代理
- 评审范围:当前工作区未提交改动(1552 增 / 104 删,11 文件),对应 `OPUS_REVIEW_HANDOFF.md` 「2026-06-20 Current Opus Review Package」
- 评审方法:文档主张逐条与**源码 / 工作区 / 实跑 pytest+ruff / 磁盘 live trace 证据**交叉验证(trust-but-verify)
- 工作目录:`D:\workspace\ue5-niagara\amara-local`,分支 `master`,HEAD=`5089e8e`
- 受审改动文件:
  - `src/amara_local/orchestrate/planner.py`(灯光 resolve/configure 算子 + 双截图算子)
  - `src/amara_local/driver.py`(灯光组件动态解析/配置执行链 + 预检门禁 + 命名截图)
  - `src/amara_local/backends/official_ue58.py`(dry-run 编译期灯光算子校验)
  - `src/amara_local/acceptance.py`(V1 内容门禁 + G10 截图 kind 并集)
  - 4 个测试文件 + 3 个文档

---

## 0. 结论速览(TL;DR)

| 维度 | 结论 |
| --- | --- |
| 安全设计 | **合格,质量高**。灯光写操作三重收口(仅 `AI_Draft_` 标签 / 仅 `pointLightComponent` / 值白名单),且在**工具执行前**阻断(已实测验证)。 |
| 证据可复现性 | **合格(本轮显著改善)**。与 2026-06-06 轮「244 passed 无法复现」相反,本轮 live trace、截图字节数、report 字段、动态调用次数与文档**逐项吻合**。 |
| 测试 | **合格**。全量 `859 passed`,聚焦集 `272 passed`,均本地实跑复现。 |
| 代码整洁度 | **存在缺陷(非阻断)**。1 处死变量(ruff F841);灯光校验逻辑在 driver / backend **重复定义**,白名单需手工同步。 |
| 是否可作为 Simple VP V1 验收 | **可**。G1-G8 真实 pass 且证据可复现。建议先清掉 M1/L1 再落提交。 |

---

## 1. 证据复现核验(trust-but-verify)

文档在 `OPUS_REVIEW_HANDOFF.md` / handoff 中对 `trace-simple-vp-live-dual-captures-1` 给出强主张。逐项实测:

| 文档主张 | 实测结果 | 判定 |
| --- | --- | --- |
| `status=executed` | `executed` | ✅ |
| `operations=50` | `50` | ✅ |
| `tool_calls=61` | `61` | ✅ |
| `blockers=0` | `[]` | ✅ |
| 动态灯光调用 get=3 / set=6 | `get_properties=3, set_properties=6` | ✅ |
| Clean 截图 718758 bytes | `composition-clean.png` 718758 bytes | ✅ |
| Label 截图 691072 bytes | `composition-labels.png` 691072 bytes | ✅ |
| G1-G8 pass | summary `overall_status=ready`,8 门全 pass、gap 全空 | ✅ |

> 注:3 灯 × (1 resolve get + 2 configure set) = get 3 / set 6,与设计一致。

**实跑命令记录:**

```text
python -m pytest src/amara_local/tests -q
# 859 passed in 5.19s

python -m pytest src/amara_local/tests/test_driver.py src/amara_local/tests/test_planner.py \
                 src/amara_local/tests/test_cli.py src/amara_local/tests/test_amara_acceptance_pack.py -q
# 272 passed

python -m compileall -q src/amara_local
# passed
```

**结论:** 本轮证据真实、可复现,文档无夸大(且主动撤回了 `labeledActors=8` 的旧错误主张,见 L4)。这是相对上一轮的实质性进步。

---

## 2. 设计与安全评审(合格)

### 2.1 灯光写操作三重收口(核心安全点,已验证)
`driver._light_component_operation_blockers` 在 execute 进入工具调用**之前**强制:
1. **作用域**:`actorLabel` / `componentFromActorLabel` 必须 `AI_Draft_` 前缀(`_is_draft_actor_label`);
2. **属性**:resolve 仅 `["pointLightComponent"]`,configure 仅 `componentProperty=="pointLightComponent"`;
3. **值白名单**:`{intensity, attenuationRadius, sourceRadius, lightColor}`,数值非负、`lightColor` 通道 ∈ [0,1] 且无多余通道。

实测 `test_run_operation_plan_execute_rejects_unknown_light_component_property`:传入 `values={"mobility":"Static"}` →
`status=blocked`、`client.calls==[]`、`loaded_toolsets==[]`。即**未加载任何工具集、未发出任何调用即阻断**,符合 UE5.8 MCP 治理红线([[ue58-mcp-governance]])。

### 2.2 工具安全分类正确
`backends/types.classify_tool`:`objecttools.set_properties` → `scene_write`(写),`get_properties`(含 "get") → `read_only`。分类合理,纳入既有 scene_write 收口。

### 2.3 G10 后端平价门禁未被削弱
`G10_REQUIRED_VP_CALL_KIND_GROUPS["editor screenshot capture"]` 由单值扩为三值并集,消费侧 `_g10_required_kind_group_gaps` 用 `call_kinds.isdisjoint(accepted_kinds)` 判定——**仍要求至少一个截图算子存在**,只是接受新旧三种 kind。旧 `capture_editor_screenshot` 路由对 scene-iteration 计划保留。语义正确。

### 2.4 运行期解析链稳健
- 动态 refPath 提取 `_extract_named_property_value` 递归处理 `content[].text` / `returnValue` 嵌套 JSON 字符串,实测可从双层 JSON 串中取出 `pointLightComponent.refPath`。
- schema 预检对 actorLabel 形态算子用合成 refPath(`_operation_schema_arguments`)校验——**校验形态 == 执行形态**(执行前 `_runtime_light_component_*_arguments` 同样改写为 refPath),不存在漏检。
- 截图命名 `_screenshot_stem` 用 `re.sub(r"[^A-Za-z0-9_.-]+","-")` + strip + 截断 80,**杜绝路径穿越**;空名回退 `shot-{index:03d}`,保留旧默认。

---

## 3. 发现的问题

### M1(中,可维护性/DRY)— 灯光校验逻辑在 driver 与 backend 重复定义
`driver.py` 与 `backends/official_ue58.py` **各持一份**安全白名单与校验:
- 常量:`LIGHT_COMPONENT_PROPERTY`、`LIGHT_COMPONENT_VALUE_KEYS`(两处);
- 谓词:`_is_light_component_resolve_operation`、`_is_light_component_configure_operation`(两处,实现逐字相同);
- 校验:`_light_color_value_*`、`_light_component_value_*`、`_is_number`/`_is_non_bool_number`(两处);
- 工具常量 `OBJECT_GET/SET_PROPERTIES_TOOL` 与字面量 `"pointLightComponent"` 在 planner/driver/backend **三处**重复。

**风险:** 这是一份**安全白名单的两个副本**,必须逐字保持一致。一旦某侧扩列(如新增可配置属性)而另一侧漏改,会出现 dry-run 编译期校验与 execute 运行期门禁**静默不一致**——某些值在 dry-run 放行却被运行期拦截(或反之)。违反全局规范「extract utilities / high cohesion」。

**建议:** 抽到单一来源,如 `amara_local/backends/light_components.py`(或 `mcp_client` 同级),导出常量 + 谓词 + `light_component_value_errors()`,driver 与 backend 共用同一实现。

### L1(低,整洁度)— driver.py:1532 死变量(ruff F841)
`_operation_argument_schema_preflight` 重构引入 `schema_arguments` 后,原 `arguments = operation.get("arguments")` 已全被替换、不再使用:

```text
F841 Local variable `arguments` is assigned to but never used --> driver.py:1532
```

为整个 `src/amara_local` 唯一 ruff 错误(本仓库未配置 ruff/CI 门禁,故不阻断,但属本次改动引入的回归)。删除该行即可。

### L2(低,刚性)— configure 值约束偏硬
- `lightColor` 要求 r/g/b/a **四通道全部存在**,无法做部分色彩更新;
- `intensity/attenuationRadius/sourceRadius` 仅约束 `>= 0`,**无上界**(理论可写 1e12)。

V1 草稿作用域可接受(planner 始终补齐 a=1.0),记录供后续放宽/加固时参考。

### L3(低,快速失败)— 预检未校验 resolve 先于 configure
`_light_component_operation_blockers` 逐算子独立校验,**不检查每个 `configure_*` 前是否有对应 `resolve_*`**。畸形计划(只 configure 不 resolve)会通过预检,直到 execute 中途才以「requires resolved pointLightComponent」阻断——**此时前序写算子可能已改动 live 场景**。Simple VP 固定 resolve→configure,故为理论问题;但加一条预检期配对校验可做到「未动场景即失败」。

### L4(提示,文档)— handoff 保留了已被自身撤回的旧主张
handoff 「Label-evidence continuation snapshot(21:03)」仍记录 `CaptureViewport returned labeledActors=8`,正是新增 Opus Checklist 第 6 条警告「不要声称返回 labeledActors=8」所否定的主张。作为历史快照保留可以,但与 dual-capture 修正叙事并存易误导,建议标注「已被 21:30 dual-capture 取代」。

---

## 4. 整改建议优先级

1. **M1**:抽取灯光校验为单一来源(消除安全白名单双副本)— 落提交前建议处理。
2. **L1**:删除 driver.py:1532 死变量 — 一行,零风险。
3. **L4**:为 21:03 旧快照加「已取代」标注。
4. **L2 / L3**:记录为后续场景质量迭代的加固项,非本轮阻断。

## 5. 提交建议
代码本身可作为 Simple VP V1 场景质量切片落地。建议顺序:先修 L1(+ 视情况 M1),再按 handoff「Commit Plan」拆为内容化提交:① 灯光组件解析/配置 + 安全门禁 + G10 平价;② 双截图命名 + 测试;③ README/handoff 文档。范围外 `amara-research/UE58McpProbe/Content/` 运行期产物**不纳入** amara-local 提交。
