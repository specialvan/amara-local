# 生产级 NPR / 卡通渲染工具链

本文件回答“Genshin 式 cel shading、描边、毛发布料、风格化后期，具体插件/开源项目/license”。结论：一人本地落地应优先做 **材质函数 + 后处理 + 自动描边 + MRQ 色彩检查**，商业插件用于提速，开源 repo 主要用于学习，不应直接复制无 license 代码。

## NPR 栈分层

| 层 | 目标 | UE5 落地方式 | 一人复利性 | 风险 |
| --- | --- | --- | --- | --- |
| Lookdev/Post | 统一画面风格、色阶、边缘、色彩管理 | Post Process Material、LUT、MRQ preset、OCIO | 高 | 容易过度全局化，脸部/头发需要特殊 mask |
| Character Cel | 角色二分/三分阴影、脸部 shadow map、rim、matcap | Material Function、Custom HLSL node、Material Layer | 高 | Genshin 式脸部阴影需要模型 UV/贴图规范 |
| Outline | 外描边、内描线、物体边缘、漫画速度线 | Inverted hull、CustomDepth/Sobel、stencil mask、Niagara ribbon | 高 | 后处理描边在复杂景深/透明物上易脏 |
| Hair/Fur/Cloth | 卡通毛发、布料褶皱、风动 | UE Groom/Hair Strands、Chaos Cloth、Alembic cache、材质 ramp | 中 | 高质量毛发/布料仍依赖 DCC 和 sim cache |
| Engine Shading Model | 性能稳定、深度集成 toon BRDF | UE engine fork / custom shading model | 低到中 | 维护成本高，UE 版本升级成本高 |

## Genshin 式 cel shading 可复现拆解

Genshin/Hoyoverse 风格不应被理解为一个“shader 插件”，更像一组资产规范和渲染规则：

1. **角色分区材质**：脸、头发、皮肤、衣服、金属、眼睛分开控制。
2. **Ramp 阴影**：用 ramp/threshold 控制主光二分、三分或局部渐变。
3. **脸部专用阴影**：脸部不完全依赖普通法线光照，常见做法是使用 face shadow texture、SDF mask 或方向贴图。
4. **头发高光与 rim**：用切线/视角/自定义 mask 控制硬边高光。
5. **描边分层**：角色外轮廓、五官/衣纹内线、特效速度线不是同一个系统。
6. **后期统一**：LUT、bloom、色阶、景深、局部描边强度一起决定最终观感。

在 UE5 里最现实的复现顺序：

1. 先做 `MF_ToonRamp`、`MF_FaceShadow`、`MF_ToonRim`、`MF_MatcapHighlight`。
2. 再做 `PP_ToonComposite`：色阶、描边、distance fade、stencil 分类。
3. 最后按角色资产规范补 `face_shadow`、`hair_mask`、`outline_width`、`material_region_id`。

## 插件/项目清单

| 工具/项目 | 类型 | License/使用边界 | 适合程度 | 用法建议 |
| --- | --- | --- | --- | --- |
| Fab/Marketplace toon shader、Cel Shader Plugin、CelPaint、Cel-Shader & Outline、Cartoon Cel Shading Post Process 类资产 | 商业 UE asset | Fab Standard License 或 Epic Marketplace/EULA；需逐项确认是否 UE-only、seat/redistribution 边界 | 高 | 采购 1-2 个做 baseline，拆解参数模型，不能把商业素材纳入开源包 |
| Milton Candelero `ue5-toon-shader-plugin` | GitHub UE5 toon plugin | GitHub API 未检测到 SPDX license；无 license 时默认不可复制/再分发 | 中 | technique study；可本地试跑，不作为项目源代码基础 |
| Ashton Land `Unreal-Engine-Cel-Shading` | UE engine fork / cel + outline | GitHub API 未检测到 SPDX license；且 engine fork 受 Epic UE EULA 约束 | 中/低 | 研究 custom shading model 性能路径；不进入 Phase-1 |
| Eragon-Brisingr `ToonShader` | UE cartoon plugin | GitHub API 未检测到 SPDX license | 中 | technique study；若要采用需先联系作者/换许可清晰方案 |
| UE Post Process Materials + CustomDepth/Stencil | UE 内建能力 | UE 项目内可用，随 UE EULA | 高 | 第一阶段主路径；最适合 `amara_local` 自动化 |
| UE Groom/Hair Strands | UE 内建能力 | UE EULA | 中 | 用于毛发几何/卡通材质检查；生产发丝仍依赖 DCC grooming |
| Chaos Cloth / Panel Cloth Editor | UE 内建能力 | UE EULA | 中 | 镜头级布料 sim cache；不要先做全自动服装解算 |
| Ornatrix for Unreal | 商业毛发插件 | 商业 license；需采购核验 | 中 | 高质量毛发候选；Phase-1 不依赖 |
| BlenderTools / Send to Unreal | EpicGamesExt GitHub | MIT | 高 | 本地资产导入链路；适合一人复利 |
| Houdini Niagara | SideFX GitHub/插件 | GitHub API 未检测到 SPDX license；使用边界需按 SideFX/Houdini 插件发布说明核验 | 高 | 用 Houdini 点缓存/属性驱动 Niagara；适合高阶 FX 复利 |

## 描边方案选择

| 方案 | 优点 | 缺点 | 推荐阶段 |
| --- | --- | --- | --- |
| Inverted hull mesh outline | 角色轮廓稳定，可艺术控制宽度 | 增加 mesh/pass，复杂骨骼/透明材质需要处理 | Phase 1 |
| Post-process Sobel outline | 快速覆盖场景，适合 previz 和非角色物体 | 景深、透明、细发丝、远近尺度容易出问题 | Phase 0/1 |
| CustomDepth + stencil 分类 | 可按角色/FX/道具分层控制 | 需要资产标记规范 | Phase 1 |
| Engine custom outline pass | 性能/质量上限高 | 引擎维护成本高 | Phase 4 |
| Niagara ribbon / mesh line | 适合速度线、刀光、漫画强调线 | 不是通用外轮廓 | Phase 1/2 |

## 风格化后期

本地最小生产栈建议包含：

- `PP_ToonComposite`：色阶压缩、局部 contrast、bloom clamp、outline composite、FX emissive guard。
- `MRQ_ToonPreview`：固定分辨率、AA、motion blur、EXR/PNG 输出、burn-in metadata。
- `LUT_StyleBoard_*`：每个风格板一套 LUT，不把风格写死在材质里。
- `StencilPolicy`：角色、场景、FX、UI/speed line 使用不同 stencil range。

## 本地复现边界

可以一人逆向/复利：

- postprocess toon、CustomDepth outline、角色材质函数、face shadow mask 规范、Niagara speed line、MRQ preset。

不建议一人第一阶段做：

- 引擎 fork shading model、电影级毛发布料自动化、完整大厂剧集资产管理平台、复制无 license 开源 shader 代码。
