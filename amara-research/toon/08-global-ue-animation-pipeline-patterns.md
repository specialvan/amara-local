# 全球 UE 实时动画生产线模式

本文件补齐国内案例之外的成熟 UE 动画/实时生产经验，重点提炼可被一人本地工程复现的模式，而不是罗列成功案例。

## 关键结论

1. **成熟 UE 动画产线的核心不是“最终帧一定来自 UE”，而是把 layout、lighting、VFX、camera、review 放到同一个实时上下文里。** Epic Animation Field Guide、Imageworks、DNEG、Disney、Chromosphere 都强调并行生产与上下文审片。
2. **最值得本地复现的 VFX 模式是“少量可参数化系统跨镜头复用”。** Yuki 7 的 Niagara 水尾和 splash 是直接证据：自动触发/复制复用替代逐镜头手工画 FX。
3. **成熟项目会补工具，而不是只依赖手工编辑器操作。** Studio EON 为《Armored Saurus》做 Layer Exporter 和 Batch Render Manager；这对应 `amara_local` 的 render layer、MRQ batch、manifest/rollback 需求。
4. **风格化动画必须有 style guide 和技术约束。** Disney `Big City Greens` 和 Nickelodeon `Max & the Midknights` 都不是简单套 toon shader，而是定义光影、反射、材质、动画帧率、模型尺度、VFX 语言。
5. **DCC 不会消失。** DNEG、Disney 等仍用 Maya、Mari、Substance、ZBrush、XGen、FBX 等；UE 的价值是汇合、审片、灯光、FX、镜头和渲染闭环。

## 全球案例矩阵

| 案例 | UE 用法 | 关键成熟模式 | 对本地复现的启发 |
| --- | --- | --- | --- |
| Cyclone Graphics《No Guns Life》 | UE4 背景制作；漫画转动画；几个月内产出大量 finished cuts | 详细背景资产 + UE 组织管理 + 高质量实时背景 | `toon` 第一阶段可先做背景/场景实时化，不必先全角色 final |
| Chromosphere《Yuki 7》 | Episode 3 迁入 UE；Sequencer 作为全片上下文；Niagara 自动 FX | 整集 Sequencer 可随时播放；少量 splash/water trail 系统跨镜头复用 | 直接支持 `niagara_fx_batch_preview`、`niagara_fx_attach` 和 FX primitive 复利 |
| Studio EON《Armored Saurus》 | 大量 full-CG + live action 结合；UE 贯穿团队与渲染 | 训练 UE artists；自研 Layer Exporter、Batch Render Manager；大量 Sequencer 批渲染 | `amara_local` 应先做 render layer/manifest/batch MRQ，而不是只做单镜头 apply |
| DNEG《Mr. Spam Gets a New Hat》 | DNEG 首个实时动画 pipeline 项目；DCC 资产进入 UE | 自动化 I/O；Maya/Mari/Substance/ZBrush/XGen + UE；layout/lighting/surfacing 并行 | `AssetPrimitive` 不能只记录 UE path，还要记录 DCC/source/license/acceptance |
| Sony Pictures Imageworks《KPop Demon Hunters》 | UE 承担 layout/previs；Maya rig 导入、USD 往返、Control Rig、proxy crowd、体积雾和灯光 handoff | final render 外的成熟 UE 工业化：更快镜头决策、实时空间/光雾预览、向下游离线渲染传递数据 | `amara_local` 应支持 preview-only assets、layout manifest、crowd proxy 和 `render_authority` 标记 |
| Disney《Big City Greens: Virtually Christmas》 | 高风格化 2D->3D，几乎全 in-engine；Sequencer 中统一剪辑 | Style guide；Control Rig/FBX 循环；Blueprint/sub-level/stand-in props；整集 timeline | 本地应建立 `ToonStyleBoard` + stand-in asset strategy，让 preview 先跑起来 |
| Nickelodeon《Max & the Midknights》 | UE5 stop-motion look；整季在一个 UE project 中协作 | 先建整个 CG 世界，再用虚拟摄影机拍 coverage；手工质感 VFX；模块化城镇 | 对国漫动作镜头有启发：先建 shot sandbox/world kit，再拍 coverage，而不是逐镜头孤岛 |
| Epic Animation Field Guide | Real-time animation pipeline 方法论 | story/lookdev/previs/production 并行；Sequencer blocking；资产替换后自动继承材质/filters | `amara_local` 的 dry-run manifest 应覆盖“替换资产后风格/FX 仍可继承” |

## 可复现模式拆解

### 1. Episode/Sequence Context

成熟案例反复出现一个点：创作者需要在全片或整集上下文里看镜头。Yuki 7 使用 Sequencer 让 episode 对团队始终可播放；Disney 把 `Virtually Christmas` 放到一个 overarching timeline；Max 团队把整季放在同一 UE project 中跨集修 shot。

本地落地：

- `sequencer_shot_build` 不只创建单 shot，还要能创建 `LS_EpisodePreview`。
- 每个 shot manifest 要记录 `episode_sequence`、`shot_section`、`frame_range`。
- MRQ preview 支持单 shot 和 episode cutdown 两档。

### 2. Reusable FX Systems

Yuki 7 的 Niagara 用法最贴合本项目：水尾、splash 这类 FX 不再逐镜头手工画，而是少量系统自动激活、复制和放置。对国漫动作 VFX 来说，这就是 `AssetPrimitive` 的核心价值。

本地落地：

- 每个 Niagara primitive 必须有 `bind_mode`：`socket`、`world_point`、`camera_space`、`data_channel`。
- 高频事件用 `Niagara Data Channels`；低频演出型 FX 用 Sequencer event track。
- 每个 FX 都有 preview map 和 batch thumbnail，避免素材库失控。

### 3. Render Layer / Batch Manager

Armored Saurus 的 Layer Exporter 和 Batch Render Manager 说明成熟 UE 动画项目一定会补渲染管理。对 `amara_local` 来说，这比追求“更多 MCP tools”更直接。

本地落地：

- `mrq_toon_render` 输出 render manifest：sequence、config、layer/stencil policy、frame range、hash。
- `toon_outline_apply` 和 `mrq_toon_render` 共享 stencil/range policy。
- Phase 1 只做 PNG/EXR beauty + outline/debug stencil；Phase 2 再做 Cryptomatte/多层合成。

### 4. Style Guide as Data

Big City Greens 和 Max 都说明风格化不是后期滤镜，而是完整技术风格约束：光影如何作用于角色、反射如何处理、材质尺度、动画帧率、VFX 是否像手工材料。

本地落地：

```json
{
  "styleboard_id": "toon_xuanhuan_v1",
  "lighting": {
    "key_contrast": 0.65,
    "rim_policy": "character_only",
    "bloom_clamp": 0.8
  },
  "materials": {
    "shadow_steps": 3,
    "face_shadow_mode": "sdf_mask",
    "outline_width_px": 2
  },
  "animation": {
    "hold_policy": "ones_for_action_twos_for_comedy",
    "smear_frames": true
  },
  "vfx": {
    "emissive_ceiling": 12,
    "fx_outline_policy": "no_outer_outline",
    "allowed_palettes": ["cyan_gold", "crimson_black", "white_blue"]
  }
}
```

### 5. DCC Round Trip Instead of UE-Only Purism

DNEG and Disney cases show a pragmatic pattern: Maya/FBX/XGen/Substance remain in the loop, while UE owns context, lighting, review, FX, and render. For one-person local reproduction, the correct target is not “all assets authored in UE,” but “asset ingestion is scripted and reversible.”

本地落地：

- `AssetPrimitive.source` 增加 `dcc_origin` 可选字段：Maya/Blender/Houdini/Substance/Marketplace/Internal。
- `manifest.outputs` 记录 imported source hash。
- 先用 BlenderTools/FBX/Alembic/CSV/HBJSON/VDB 等现实路径，不自建 DCC。

## 对现有 `toon/` 方案的修正

| 当前方案 | 全球案例给出的修正 |
| --- | --- |
| 先做单 shot FX primitives | 同时创建 `LS_EpisodePreview`，防止资产只在孤立镜头成立 |
| 只记录 UE asset path | 记录 DCC/source/license/hash/preview acceptance |
| MRQ 只出 beauty preview | 加 debug stencil/outline/layer policy，为后续合成做铺垫 |
| Niagara FX 只靠 Sequencer event | 高频 impact/footstep 用 Data Channels，演出型大招用 Sequencer |
| Toon look 用 shader/postprocess 表达 | 增加 `ToonStyleBoard` 数据，统一光影、动画帧率、VFX emissive、outline policy |

## 下一轮最有价值的实测 spike

1. 用 UE 官方 Niagara Examples Pack fork 一个 private sandbox。
2. 建 `LS_EpisodePreview`，包含 3 个 shots：冲刺、命中、爆气。
3. 建 5 个 R0 primitives：slash、impact、aura、magic circle、manga focus。
4. 建 `NDC_ToonImpact`：20 次 hit event 由一个 listener system 接收。
5. MRQ 输出 beauty + outline debug + manifest。
6. 替换一个 stand-in 角色或武器，验证 style/FX 仍能继承。
