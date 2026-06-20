# PRD / 架构清单 — amara-local 虚拟制片视觉质量提升(V3 toon-vp)

- 日期:2026-06-21
- 作者:Claude (Opus) 代理
- 指挥对象:codex(在 `D:\workspace\ue5-niagara\amara-local` 执行)
- 决策依据:`amara-research/01-community-map.md`、`02-amara-fit-gap.md`、`04-selection-scorecard.md`、`backends/*.md`、`toon/02|07|15`,当前 `planner.py` 源码,以及 2026-06-21 对 VibeUE / Monolith 公开状态的复核。
- 安全红线:沿用 [[ue58-mcp-governance]](`/Game/AI_Drafts/` 作用域、dry-run、manifest、rollback、禁 escape_hatch)。本 PRD **不放宽**任何红线。

---

## 0. 一句话结论

**官方 MCP 路径没有选错,不要切后端。当前虚拟制片"效果差"的根因在后端之上——场景全部由 `/Engine/BasicShapes/*` 灰色图元 + 裸 PointLight + 空 Niagara 模板 + 编辑器截图构成,缺的是资产 / 材质(NPR)/ 灯光环境 / 真实 FX / 影院级渲染。换成社区 MCP 也救不了灰盒子。** 正确动作是:在已验证的 `OperationPlan + BackendAdapter` 架构上,补齐"资产→材质→灯光→渲染"内容层,并把 VibeUE(UE5.8 原生 AgentSkillToolset)与 Monolith(Niagara HLSL 直编)作为**受控能力增量**评估,而非替换主干。

---

## 1. 决策回答(对用户三问)

### Q1:用官方 MCP 连接不对吗?
**对,是正确默认。** 证据:
- 架构上 `OperationPlan` 是唯一事实源,backend 只做编译;官方 MCP 已实测可跑通 dry-run/execute,V1 G1-G8 acceptance 真实可复现(见 `claude-review/docs/v2/2026-06-21-...`)。
- **行业信号反向印证**:VibeUE 在 UE5.8 已从"独立 server + API key"**改为扩展官方** ToolsetRegistry / ModelContextProtocol / AgentSkillToolset(无独立 server、无 key)。连最成熟的社区方案都把官方 MCP 当底座,说明押官方是对的。
- "效果差"与传输层无关:planner.py:38-41 把 hero/stage/shard 全建成 `BasicShapes/Cube|Sphere|Cylinder|Cone`,默认灰材质;KEY_LIGHT 用 `/Script/Engine.PointLight` 裸强度;Niagara 是 template-derived 空壳;证据是单张 `CaptureViewport` 编辑器截图(非 MRQ 终帧)。这些都在 backend 之上。

### Q2:要不要切到社区开源 MCP?
**不要"切",要"按门禁增量评估"。** 社区 MCP 的价值不是替代官方,而是补官方暂缺的**创作能力**:
- 官方 UE5.8 已含 Material / Mesh / Niagara / Sequencer toolset,**P0/P1 大部分可在官方面上完成**,无需引入第三方即可显著提质。
- 仅当遇到官方面做不动的硬骨头(尤其 **project-owned 可见 Niagara**,当前卡在 MSVC C++ toolchain,见 toon/15 S9-S11)时,才上社区能力。
- 任何社区后端进入 execute 前必须全过 `04-selection-scorecard.md` §4 的 Pass/Fail Gate(inventory / 安全分类 / 写路径锁 `/Game/AI_Drafts/` / manifest / 副本工程 read-only probe / license / 禁 raw python)。

### Q3:有没有现成的轮子?
有,已盘点。按"对本项目的增量价值 × 可用性"排序:

| 轮子 | 现状(2026-06) | 对本项目的最高价值能力 | License/门槛 | 建议动作 |
| --- | --- | --- | --- | --- |
| **VibeUE**(kevinpbuckley) | UE5.8 已转**原生 AgentSkillToolset 扩展**;32 services/1068 methods/34 skill packs | 把"墨迹/推镜/国漫 FX"做成 UE5.8 原生 **lazy-load skill pack**;材质/Niagara/截图服务面 | UE5.8 原生路径宣称无 key(需副本工程实测确认) | **P1 副本工程评估**:它扩展的是你已在用的官方 MCP,契合度最高 |
| **Monolith**(tumourlove) | UE5.7,native C++,1400+ actions,v0.18 **Niagara HLSL 直编**(`get/set_custom_hlsl_text`、`create_module_from_hlsl`、ParameterMap bridge)、SQLite FTS5 项目检索 | **直编 CustomHlsl 节点**可绕过本项目 project-owned Niagara 的 C++ toolchain 阻塞 | License 未公开确认(prior 记 MIT,需复核);UE5.8 兼容未声明(标 5.7) | **P2 副本工程 spike**:仅当官方 Niagara 面+VibeUE 仍不够时;先确认 license+UE5.8 |
| StraySpark | 商业,359 tools,scope gate/preset/dry-run/PIE | 安全治理**概念参照**(已部分内化为本项目 gate) | 商业 license + locked docs | 不接入,仅作治理参照 |
| UE-MCP(db-lyon) | 513+ actions,flow/rollback/hooks | OperationPlan/rollback 设计参照 | **BUSL 1.1 商业受限** | 不接入主线 |
| unreal-api-mcp / gdep | 只读上下文 MCP | 降 UE API 幻觉 / 项目影响面分析 | 非商业 license 需确认 | **agent 侧只读上下文**候选,不碰写边界 |

> 结论:**首选不引入第三方,先把官方面 + 自建 skill/material/lighting 层做到位;VibeUE 是若引入则首选(同底座);Monolith 仅为 Niagara HLSL 硬骨头保留。**

---

## 2. 目标架构(保持单一事实源,新增内容层)

```text
ShotSpec(含风格意图: toon profile / 参考图 / 镜头语言)
  └─ local solver
       └─ canonical OperationPlan          ← 唯一事实源,不变
            ├─ asset layer      解析"真实资产引用"(库索引),禁止裸 BasicShapes 作为成片主体
            ├─ material layer   绑定 NPR 材质函数/材质实例(MF_ToonRamp/FaceShadow/Rim/Outline)
            ├─ lighting layer   灯光环境预设(key/fill/rim + sky/HDRI + ExposurePPV + toon LUT)
            ├─ fx layer         Niagara 引用(官方面)/ 直编(Monolith spike)
            └─ render layer     MRQ / Movie Graph 终帧渲染(替代编辑器截图作为质量证据)
       └─ BackendAdapter.compile(plan)      ← official 默认;VibeUE/Monolith 为受控增量
       └─ manifest / report / blocker / 证据(渲染帧 + 参数 + hash)
```

**不可破坏的不变量:**
1. planner 不直接调任意 MCP tool,一律经 adapter 编译。
2. 写路径恒锁 `/Game/AI_Drafts/`;protected assets 不可覆盖。
3. 每个 operation 有 safety class;execute 仅放行 read_only / 受控 scene_write / 受控 asset_write。
4. escape_hatch(execute_python_code / console / raw C++)永不进自动 execute。
5. 新增的每一层都要有 dry-run 预检 + 测试 + manifest 证据,先 RED 后 GREEN(TDD)。

---

## 3. 根因 → 工作包(按杠杆排序,P0 最高)

| # | 根因(现状) | 工作包 | DoD(完成定义) | 优先级 |
| --- | --- | --- | --- | --- |
| W1 | hero/stage 全是 `BasicShapes` 灰图元(planner.py:38-41,316+) | **资产库索引 + 真实资产引用**:建 `asset_registry`(curated mesh/material 路径 + 元数据),ShotSpec 引用库条目;BasicShapes 仅允许做 blockout,成片主体禁用 | 计划中 hero/stage 至少来自 registry 的真实 mesh;dry-run 报告标注每个 actor 的资产来源;测试覆盖"成片主体禁裸 BasicShapes"门禁 | **P0** |
| W2 | 所有 actor 默认灰材质,无 NPR | **NPR 材质层**:planner 为 draft actor 绑定材质实例;落地 toon/02 的 `MF_ToonRamp/MF_FaceShadow/MF_ToonRim/MF_Outline` + `PP_ToonComposite`(材质资产可先采购/自建,放 `/Game/AI_Drafts/Materials/`) | 计划含 set-material operation(经 ObjectTools/官方材质面,白名单收口);截图中 hero 有可见 toon 上色与描边;测试覆盖材质绑定与白名单 | **P0** |
| W3 | 裸 PointLight + 无环境/后期,画面平 | **灯光环境预设**:把 key/fill/rim 升级为完整 rig = 三点光 + SkyLight/HDRI + ExponentialHeightFog + PostProcessVolume(曝光/色阶/bloom/toon LUT) | dry-run 输出完整 lighting preset;execute 后画面有明确明暗层次与色调;现有灯光白名单扩展并保持单一来源(见 v2 评审 M1) | **P0** |
| W4 | 证据是编辑器 `CaptureViewport`,非终帧 | **MRQ/Movie Graph 渲染层(可审计镜头工厂)**:落地 toon/15 的 graph-bound 渲染,输出终帧 PNG/EXR + output-hash + render preset,作为质量证据 | 至少 1 个镜头有 MRQ/MovieGraph 终帧产物 + manifest 记录 preset/分辨率/hash;编辑器截图降级为"草稿预览" | **P1** |
| W5 | Niagara 是空模板,无可见 FX(C++ toolchain 阻塞) | **可见 FX**:优先引用 curated Niagara 资产(官方面);硬骨头走 Monolith CustomHlsl 直编 spike(副本工程) | 镜头中有可见的墨迹/飞溅 FX(引用或直编);若走 Monolith 须先过 Pass/Fail Gate;阻塞项明确记录不谎报 | **P1** |
| W6 | 缺创作技法的可复用沉淀 | **skill pack 层**:把"墨迹攻击/推镜/入场"做成可懒加载技法包(VibeUE AgentSkillToolset 风格),供 planner 检索 | 至少 1 个 skill pack 被 plan 引用并产出可见结果;provenance 链(card_id/technique_ref)完整 | **P2** |
| W7 | 后端能力未横向验证 | **后端增量评估**:VibeUE(P1)/Monolith(P2)在**副本工程** read-only probe + inventory + 安全分类 | 产出各自 `backend_inventory.json` + 安全分类 + license 结论;不过 Gate 不进 execute | **P2** |

---

## 4. 后端策略(明确"主干不动、增量受控")

1. **主干**:`official_ue58_mcp` 保持默认 execute 后端。P0/P1 的资产/材质/灯光/MRQ **优先在官方 toolset 面完成**(UE5.8 官方已含 Material/Mesh/Niagara/Sequencer/MRQ 相关 toolset)。
2. **VibeUE(P1 评估)**:因其 UE5.8 已扩展**官方** AgentSkillToolset,引入成本最低、契合度最高;先在 `amara-research/UE58McpProbe` 的**副本**上装、做 read-only probe,确认无 key/能力面/安全面,再决定是否把其 skill 机制借鉴进本项目 skill pack 层。
3. **Monolith(P2 spike)**:**仅为 W5 Niagara HLSL 硬骨头**保留。先离线确认 license + UE5.8 兼容,再副本工程 spike `get/set_custom_hlsl_text`;端口 9316 监听全网卡风险必须先用防火墙隔离。
4. **统一收口**:无论哪个后端,都必须经 `BackendAdapter.compile` + 安全分类 + `/Game/AI_Drafts/` 断言 + manifest。**禁止**为了视觉效果引入 raw `execute_python_code` / Blueprint 自由生成(toon/15 明确告警)。

---

## 5. 验收门禁(在 V1 G1-G8 之上新增 V3 视觉门)

| 门 | 名称 | 通过标准 |
| --- | --- | --- |
| GV1 | 真实资产 | 成片主体来自 asset registry 真实 mesh;裸 BasicShapes 仅限 blockout 且被标注 |
| GV2 | NPR 材质 | hero 有可见 toon 上色 + 描边;材质绑定经白名单收口;无默认灰材质成片 |
| GV3 | 灯光环境 | 完整 rig(三点光+sky/HDRI+fog+PPV);画面有明暗层次;参数经白名单 |
| GV4 | 终帧渲染 | 至少 1 镜头有 MRQ/MovieGraph 终帧 + preset/分辨率/output-hash manifest |
| GV5 | 可见 FX | 镜头有可见 Niagara FX(引用或直编);阻塞项如实记录 |
| GV6 | 安全不回退 | `/Game/AI_Drafts/` 锁、dry-run、manifest、rollback、禁 escape_hatch 全部保持;新增层均有阻断测试 |
| GV7 | 视觉 rubric | 人工评审用固定 rubric(构图/上色/描边/灯光/FX 各 1-5 分)给出量化分,存档对比 |

> **关键替换**:把"质量证据 = 编辑器截图"升级为"质量证据 = MRQ 终帧 + 视觉 rubric 评分"。编辑器截图仅作过程草稿。

---

## 6. 给 codex 的执行 backlog(严格顺序 + TDD + 提交)

> 每项:先写 RED 测试 → 实现 GREEN → 副本工程 live 验证 → 中文 commit。**不谎报、不复现即不通过**(参见 v2 评审对证据复现的核验标准)。

1. **T1(P0/W1)** asset registry + ShotSpec 真实资产引用 + "成片禁裸 BasicShapes"门禁。先 planner/driver 测试,后 live。
2. **T2(P0/W2)** NPR 材质资产入库(`/Game/AI_Drafts/Materials/`)+ planner 材质绑定 operation + 白名单收口 + dry-run/execute 测试。
3. **T3(P0/W3)** 灯光环境预设(sky/HDRI/fog/PPV/LUT)+ 扩展灯光白名单(**抽成单一来源,顺手修 v2 评审 M1/L1**)+ 测试。
4. **T4(P1/W4)** MRQ/MovieGraph 渲染层 + 终帧+hash+preset manifest + GV4 门 + 测试;编辑器截图降级。
5. **T5(P1/W5)** curated Niagara 资产引用做出可见 FX;阻塞如实记录。
6. **T6(P2/W7)** VibeUE 副本工程 read-only probe + inventory(不进 execute)。
7. **T7(P2/W5+)** 视 T5 结果,决定是否做 Monolith CustomHlsl 直编 spike(先 license/UE5.8/端口安全)。
8. **T8(P2/W6)** skill pack 层 + provenance。

**先做 T1-T3(P0),一轮即可让画面从"灰盒子"变成"有资产/有上色/有灯光"的可看镜头。** T4 让它成为可交付终帧。

---

## 7. 风险与红线

- **R1 视觉提升诱发越权**:为了效果直接上 `execute_python_code`/Blueprint 自由生成 → **禁止**,一切经 OperationPlan + 白名单(toon/15 已明确告警)。
- **R2 商业素材污染开源包**:采购的 toon 材质/资产受 Fab/EULA 约束,**不得**纳入可分发包;只放本地 `/Game/AI_Drafts/`(toon/02 已警示)。
- **R3 社区后端 license/网络风险**:Monolith 端口全网卡监听、UE-MCP BUSL 商业受限、VibeUE key 校验 → 引入前过 Gate,副本工程隔离。
- **R4 Niagara C++ toolchain 阻塞**:project-owned 可见 Niagara 仍受 MSVC 阻塞(toon/15 S11);在解除前**不得声称**已有本地可见 project-owned toon FX,只能用引用/直编替代。
- **R5 证据夸大**:沿用 trust-but-verify——所有 trace/截图/渲染帧字节数、operation 数、门禁状态必须磁盘可复现,文档不得超出实测。

---

## 8. 落地后预期

完成 P0(T1-T3)后,同一条 simple VP 链产出的镜头应从"灰色图元 + 裸点光"变为"真实 mesh + toon 上色描边 + 完整灯光环境"的可评审镜头;完成 P1(T4-T5)后具备 MRQ 终帧 + 可见 FX,成为可交付的国漫虚拟制片镜头草样。后端层在整个过程中**保持官方 MCP 主干不变**,社区轮子仅作受控能力增量。

---

## 参考来源(2026-06-21 复核)

- Monolith:<https://github.com/tumourlove/monolith>(UE5.7 native C++,1400+ actions,v0.18 Niagara HLSL 直编)
- VibeUE:<https://github.com/kevinpbuckley/VibeUE> / <https://www.vibeue.com/>(UE5.8 原生 AgentSkillToolset 扩展,32 services/1068 methods/34 skills)
- UE5.8 官方 MCP:<https://www.unrealengine.com/news/unreal-engine-5-8-is-now-available>
- 本仓内部:`amara-research/{01,02,04}-*.md`、`backends/*.md`、`toon/{02,07,15}-*.md`、`amara-local/src/amara_local/orchestrate/planner.py`
