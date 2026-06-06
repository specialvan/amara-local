# 资产复利的现实路径

本文件回答“资产复利的现实路径”。目标不是一次做出完整国漫工业系统，而是在本地 UE5 工程里建立能不断复用、可审计、可自动化的 toon shot asset economy。

## 复利资产的定义

一个资产只有同时满足以下条件，才算可复利：

1. 有稳定 UE asset path。
2. 有参数 schema，能被脚本/agent 调用。
3. 有 preview map 或 preview shot。
4. 有 MRQ 验收输出。
5. 有 source/license 记录。
6. 有 rollback/替换策略。
7. 能被至少两个不同镜头复用。

## 三个月现实路线

### 第 0 阶段：证据和沙盒

目标：把研究转成可跑工程边界。

- 建 `LV_ToonPreview`：一个角色、一个道具、一个地面、一个标准灯光。
- 建 `MRQ_ToonPreview`：固定输出路径、分辨率、AA、metadata。
- 建 `PP_ToonComposite` 第一版：色阶、描边、LUT。
- 建 `source-registry.asset.json`：所有外部 asset 先登记再使用。
- 导入或登记 Epic Niagara Examples Pack 到私有工程，用作 R1 官方样例 fork 基线。

验收：任意材质/FX 变更都能输出同构 preview PNG，并写 manifest。

### 第 1 阶段：NPR 基础资产库

目标：让角色和场景有稳定卡通观感。

- 角色材质函数：ramp、rim、matcap、face shadow、emissive guard。
- 描边：postprocess Sobel + stencil 分类 + inverted hull 角色方案。
- 风格板：3 套 LUT/palette，分别对应玄幻、现代、热血战斗。
- 自动检查：角色是否开启 CustomDepth、材质是否缺关键 mask。

验收：同一角色在 3 个镜头中保持一致 toon look。

### 第 2 阶段：Niagara 动作 FX primitive

目标：先做 20 个高频 FX，而不是泛化编辑器。

- 完成 FX01-FX20 的最小版本。
- 每个 FX 有 User Parameters、thumbnail、preview shot、MRQ 样张。
- 每个 FX 能从 Sequencer event spawn。
- 每个 FX 有 low/final 两档 quality。
- `impact_flash`、`dust_land`、`footstep` 这类高频事件使用 `NDC_ToonImpact` / `NDC_ToonFootstep` 聚合触发。

验收：用同一套 FX primitives 复刻 3 个动作镜头：冲刺、命中、爆气。

### 第 3 阶段：镜头工厂

目标：把 `OperationPlan` 转成 UE shot。

- `sequencer_shot_build`：创建 LevelSequence、相机、shot track。
- `niagara_fx_attach`：根据动作事件插入 FX。
- `toon_npr_material_apply`：按角色/场景套材质。
- `mrq_toon_render`：自动输出 preview。

验收：给定一个短动作脚本，dry-run 生成 manifest，live apply 后 MRQ 输出可审片。

### 第 4 阶段：高阶复利

目标：补齐高质量差异化能力。

- Houdini Niagara 点缓存：剑气轨迹、法术流线、烟尘场。
- Groom/cloth NPR：角色特写用。
- Control Rig 动作库：冲刺、起跳、挥砍、受击、落地。
- Sim cache 管线：保证重 FX 可复现。

验收：同一动作模板可换角色、换武器、换 FX 风格，仍能稳定输出。

## 资产库目录建议

```text
/Game/Amara/Toon/
  Materials/
    Functions/
    Instances/
    PostProcess/
  FX/
    Primitives/
    Modules/
    Materials/
    Flipbooks/
    Preview/
  Sequencer/
    Templates/
    Cameras/
    Events/
  Render/
    MRQ/
    LUT/
  Data/
    AssetPrimitives/
    ToonStyleBoards/
    LicenseRegistry/
```

## 不该先做的事

- 不先做完整 DCC/资产管理平台。
- 不先 fork 引擎做 custom shading model。
- 不复制无 license GitHub shader。
- 不把商业 Fab asset 混进可发布源码仓库。
- 不追求“像某厂某片”这个不可验证目标；只追可验收的镜头能力。

## 复利指标

| 指标 | 目标 |
| --- | --- |
| 资产复用率 | 每个 primitive 至少被 3 个镜头使用 |
| 参数覆盖率 | 关键视觉差异通过参数控制，而不是复制 asset |
| 验收稳定性 | 同一 manifest 重跑输出路径、资产、帧范围一致 |
| License 完整率 | live apply 使用的外部资产 100% 有 source/license |
| 预览成本 | 单个 FX preview 30 秒内可渲染低清样张 |
| 风格一致性 | 同一 styleboard 下角色/FX/后期不互相污染 |

## 下一步可直接写进 `amara_local` PRD 的 DoD

1. 支持登记 `AssetPrimitive`。
2. 支持 dry-run 检查 asset source/license。
3. 支持生成 `LevelSequence` + Niagara event track。
4. 支持套用 toon postprocess 和 MRQ preset。
5. 支持输出 preview render manifest。
6. 至少提供 5 个内部自制 Niagara primitives 作为验收样例。
7. 至少提供 1 个 Niagara Data Channel listener system，用于命中或脚步事件聚合。
