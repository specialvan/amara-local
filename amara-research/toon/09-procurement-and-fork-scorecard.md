# NPR / VFX 采购与私有 fork 评分表

本文件回答“哪些现成方案值得买、值得 fork/port、值得只学习”。它不替代法务核验；它给 `amara_local` 的工程决策提供筛选门槛。

## 评分维度

| 维度 | 权重 | 高分含义 |
| --- | ---: | --- |
| License 清晰度 | 25 | Epic/Fab/官方或明确开源许可；能登记 source/license；无再分发误解 |
| 本地复现价值 | 25 | 能转成 `AssetPrimitive`、参数 schema、preview map、MRQ 验收 |
| 动漫动作贴合度 | 20 | 直接覆盖 slash、impact、aura、smoke、speed line、toon outline |
| 自动化可接入 | 15 | 能通过 Sequencer、Niagara params、Data Channels、MRQ 脚本驱动 |
| 反向学习价值 | 10 | graph/材质/参数组织值得学习 |
| 维护风险 | 5 | UE 版本兼容和更新成本低 |

总分解释：

- **85-100**：优先纳入私有 sandbox 或 R0/R1 实现计划。
- **70-84**：可采购/试用，但只作为 benchmark 或局部工具。
- **50-69**：只做 technique study 或一次性 spike。
- **<50**：暂缓。

## 候选清单

| 候选 | 来源等级 | 推荐级别 | 分数 | 用途 | 采用方式 |
| --- | --- | --- | ---: | --- | --- |
| Epic Niagara Examples Pack | R1 官方样例 | **优先导入私有 sandbox** | 94 | 50+ Niagara systems、impacts、trails、smoke、buff/debuff、Data Channels、Effect Types、scalability | 私有 fork；重命名命名空间；抽 6 类 primitive；manifest 记录 Epic/Fab source |
| UE 内建 Niagara + Data Channels | R0/R1 | **直接实现** | 93 | 高频 hit/footstep/impact payload 聚合；减少大量 system spawn；便于审计 | 自建 `NDC_ToonImpact`、`NDC_ToonFootstep` |
| UE Niagara Sim Cache | R0 | **直接实现** | 91 | 重 FX 在 Sequencer/MRQ 下可重复回放；cache seed、frame range、source system 可审计 | 自建 `niagara_sim_cache_policy_v1`，manifest 记录 cache asset/hash |
| UE PostProcess + CustomDepth/Stencil outline | R0 | **直接实现** | 90 | toon outline、stencil 分层、debug pass | 自建 `PP_ToonComposite`、`StencilPolicy` |
| UE Niagara Flipbook Baker | R0/R1 | **直接实现** | 88 | 非 hero 烟火/云雾可 bake 成 flipbook，降低 MRQ 和实时预览成本 | 自建 `fx_flipbook_bake_policy_v1`，记录 bake recipe 和 source hash |
| UE Niagara Lightweight Emitters | R0/R1 | **直接实现** | 86 | 大量 sparks、embers、dust motes、speed streaks 的低开销路线 | 只用于简单小 FX；hero FX 仍用普通 Niagara |
| UE Game Animation Sample action timing base | R1 官方样例 | 私有导入或 clean-room 重建 | 82 | Motion Matching、Pose Search、Chooser、动画事件和 socket timing 可作为动作 VFX attach 基线 | 私有工程使用；不把 Epic sample asset 当 project-owned primitive |
| Cel Shader Plugin 类商业 toon shader | R2 商业私有 | 采购 1 个做 benchmark | 78 | toon shading、outline、stencil/overlay、材质参数组织参考 | 只放私有工程；抽参数模型；不复制 asset 到 repo |
| CelPaint / Cartoon Cel Shading Post Process 类资产 | R2 商业私有 | 采购/试用候选 | 74 | painterly/cel postprocess、CustomDepth 控制、快速风格探索 | 做 styleboard benchmark；最终 R0 自建 postprocess |
| Cel-Shader & Outline 类资产 | R2 商业私有 | 局部 benchmark | 72 | 非后处理 cel shader、inverted hull/postprocess outline 取舍 | 对比 outline 质量；实现仍走 R0 |
| Niagara Stylized VFX Pack / Stylized VFX Pack Vol.3 | R2 商业私有 | 采购 1 个做 VFX benchmark | 76 | sword slash、trail、hit、smoke、fire、aura 等动作 FX 参考 | 私有 benchmark；抽参数分类；自建核心 primitives |
| Stylized Sword Slash | R2 商业私有 | 可买单点 benchmark | 70 | 刀光/剑气材质、mesh/ribbon 组织参考 | 如果只缺 slash 质量参考，可买；否则优先自建 |
| Aura Stylized VFX | R2 商业私有 | 可买单点 benchmark | 69 | 爆气/气场 loop 和 action animation timing | 仅作为 aura timing/层级参考 |
| Milton Candelero UE5 toon shader plugin | R3 technique-only | 只读/本地试跑 | 58 | UE5 toon plugin 打包方式、材质/后处理结构参考 | 无 SPDX license，不复制源码 |
| Ashton Land cel shading engine fork | R3/R4 | 研究上限，不进入 Phase T0 | 52 | custom shading model / engine path 上限 | 看设计取舍；不 fork 到本项目 |
| UE Substrate toon material spike | R2/R4 | Phase 2 spike | 72 | UE5.7 后可研究 layered toon material、皮肤/头发/布料/金属材质组合 | 等 Phase T0 后处理/材质函数稳定后再对比 |
| SideFX Houdini Niagara | R2/R4 | Phase 2 spike | 68 | Houdini 点缓存/属性进入 Niagara | 等 R0 primitives 稳定后做 smoke/energy trail spike |
| UE SVT/VDB + SideFX Project GROT volume spike | R4 -> R2 | Phase 2 spike | 67 | loopable smoke、云雾、法术体积的高质量路线 | 只在 Sim Cache/MRQ manifest 稳定后做单镜头体积 spike |
| Ornatrix for Unreal | R2/R4 | 角色特写后期候选 | 55 | 高质量 groom/hair | Phase T0 不依赖；采购前核验 license |

## 推荐采购顺序

1. **零采购先做**：UE 内建 PostProcess/Stencil、Niagara primitives、Data Channels、Sim Cache、Flipbook Baker、MRQ manifest。
2. **导入免费官方样例**：Niagara Examples Pack 作为私有 R1 sandbox。
3. **补动作输入基线**：Game Animation Sample 私有导入或 clean-room 动作片段，服务 VFX attach timing。
4. **只买两个 benchmark**：一个 toon shader/postprocess 包、一个 stylized Niagara VFX 包。
5. **只在缺口明确时买单点包**：例如 slash 或 aura。
6. **暂缓高价/重插件**：Ornatrix、复杂 Houdini/VDB 商业课程/工具，等角色特写或体积 FX 成为瓶颈再买。

## 采购前硬门槛

| 门槛 | 必须回答 |
| --- | --- |
| License | 是否 Standard License？是否 Reference Only？是否允许用于 UE 项目输出？是否禁止再分发 source assets？ |
| UE 版本 | 是否支持当前测试 UE 版本？是否依赖引擎 fork？ |
| 自动化 | Niagara / Material 参数是否可脚本化？是否能从 Sequencer/MRQ 驱动？ |
| 隔离 | 是否能放进 `/Game/External/Fab/...` 并由 manifest 标记？ |
| 迁移 | 能否把视觉能力抽成 R0 自建 primitive？ |
| 验收 | 是否能 30 分钟内做出 preview render 和 source registry entry？ |

## 私有 fork 规则

所有 R1/R2 资产进入私有 UE 工程时必须：

1. 原始资产路径保持 `/Game/External/<Source>/<AssetName>/...`。
2. 派生资产路径使用 `/Game/Amara/Toon/...`。
3. manifest 记录 `source_evidence_id`、原路径、派生路径、是否包含第三方贴图/材质。
4. 只把参数 schema、评分、截图 hash、验收结论写入 repo。
5. 不把商业 uasset、贴图、Niagara graph、材质 graph 导出进公开仓库。

## 对 `amara_local` 的具体产品要求

新增 `toon-vendor-evaluate` 命令候选：

```bash
python -m amara_local.cli toon-vendor-evaluate \
  --source-id FAB-NIAGARA-STYLIZED \
  --private-path /Game/External/Fab/NiagaraStylizedVFXPack \
  --candidate-kind niagara_fx_pack \
  --output outputs/toon/vendor_eval/FAB-NIAGARA-STYLIZED.json
```

输出字段：

- `source_id`
- `license_class`
- `allowed_use`
- `private_asset_path`
- `candidate_primitives`
- `scriptable_parameters`
- `preview_renders`
- `adoption_decision`: `adopt_private`、`benchmark_only`、`technique_only`、`reject`

最低验收：一个商业包即使被拒绝，也必须留下为什么拒绝的结构化记录，避免重复评估。
