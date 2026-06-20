# 虚拟制片"完成"定义 — codex 的硬标准(机器可判定)

- 日期:2026-06-21
- 作者:Claude (Opus) 代理
- 用途:给 codex 一个**不依赖外部对标**的"完成虚拟制片"标准。不跟任何片子比,只看管线 7 个阶段是否每个都产出**真实(非占位)**产物。
- 关联:`2026-06-21-prd-vp-visual-quality.md`(工作包)、`2026-06-21-northstar-acceptance-ladder.md`(阶梯)

---

## 0. 原则

虚拟制片 = UE 引擎内的镜头生产管线。"完成" **不是**主观好看,而是 **7 个阶段每个都从"占位"变成"真实",并写进 manifest 可审计**。每阶段二元判定:`placeholder` / `real`(缺失记 `absent`)。

> **VP 完成 ⟺ 7 个阶段全部 `real`。** 这是 codex 唯一要追的标准。

---

## 1. 七阶段完成表(每阶段附机器判定规则)

| # | 阶段 | `placeholder`(✗) | `real`(✓) | 机器判定信号(在 report/manifest 上) |
| --- | --- | --- | --- | --- |
| 1 | **场景 Set** | 用 `BasicShapes` 拼地面/背景 | 来自资产注册表的真实环境/舞台 mesh | 该组 actor 的 `asset_path` ∉ BASICSHAPES 白名单,或 registry 条目 `is_blockout=false` |
| 2 | **主体 Assets** | `BasicShapes/Cube/Sphere` 当角色/道具 | 真实角色/道具 mesh | hero_* actor `asset_path` ∉ BASICSHAPES;registry 来源标 `real` |
| 3 | **摄影机 Camera** | 无构图/无运动 | camera actor + 推镜(Sequencer 轨) | 存在 camera operation + sequencer push-in 轨 |
| 4 | **灯光 Lighting** | 裸 PointLight 给个数字 | 三点光 + 天光/SkyLight + (HDRI/fog) + PostProcessVolume(曝光/色阶) | 计划含 SkyLight + PostProcessVolume + 已配置曝光,不止 PointLight |
| 5 | **特效 FX** | 空 Niagara 模板 | 可见 Niagara 或 2D card/flipbook(非黑像素) | FX 层渲染非黑像素 + hash;或 visible_niagara=true |
| 6 | **动画 Sequence** | 无时间线 | Sequencer 驱动镜头/参数 | 存在 sequencer create/range/display-rate 链 |
| 7 | **渲染 Render** | 编辑器 CaptureViewport 截图 | MRQ/MovieGraph 终帧序列 + preset/分辨率/hash | 输出来自 MRQ/MovieGraph executor,manifest 记 preset+output-hash |

> BASICSHAPES 白名单 = `/Engine/BasicShapes/{Cube,Sphere,Cylinder,Cone}`。**仅当 actor 显式标 `is_blockout=true` 时**才允许出现在成片阶段(1/2),否则该阶段判 `placeholder`。

---

## 2. 当前状态基线(2026-06-21,实测自 planner.py + dual-captures trace)

| 阶段 | 当前 | 依据 |
| --- | --- | --- |
| 1 场景 | ✗ placeholder | planner.py:316+ 全 `BOX_PROXY_ASSET` |
| 2 主体 | ✗ placeholder | hero_* 全 `BasicShapes` |
| 3 摄影机 | ◐ 部分 real | 有 camera + push-in 轨 |
| 4 灯光 | ✗ placeholder | 仅三点 PointLight,无 SkyLight/PPV |
| 5 特效 | ✗ placeholder | Niagara 为 template-derived 空壳 |
| 6 动画 | ◐ 部分 real | 有 sequencer 链 |
| 7 渲染 | ✗ placeholder | 证据是 CaptureViewport 编辑器截图 |

**结论:5 个"看得见的阶段"全是占位;3/6 仅部分真实。这就是"看起来差"且"VP 未真正完成"的原因。** 完成 VP = 把这 5 个 ✗ 逐个变 ✓。

---

## 3. codex 落地为验收门(建议实现)

在 acceptance pack 增加 `vp_completion` evidence 块,对每个阶段输出 `{stage, status: real|placeholder|absent, signal}`,并给 `vp_complete = all(real)`。这样:

- **不需要你主观打分**:每阶段由 report/manifest 信号自动判定。
- **进度可见**:每跑一次 `vp`,看 7 格里几个变绿。
- **不谎报**:占位就是占位,trace 可复现(沿用 trust-but-verify)。

判定规则即第 1 节表格右列。codex 实现时把 BASICSHAPES 白名单、各阶段信号做成单一来源常量,配 RED 测试覆盖"占位→判 placeholder""真实→判 real"。

---

## 4. 阶段 → 工作包 → 验收阶梯 对应

| 阶段变绿 | 对应 PRD 工作包 | 对应阶梯 |
| --- | --- | --- |
| 1+2 场景/主体 real | W1 资产注册表 + W2 NPR 材质 | L1 |
| 4 灯光 real | W3 灯光环境预设 | L1 |
| 7 渲染 real | W4 MRQ 终帧 | L2 |
| 5 特效 real | W5 可见 FX | L3 |
| 3+6 摄影机/动画 强化 | 既有链巩固 | L1-L2 |

完成阶段 1/2/4 = 到 L1(可看镜头);+阶段 7 = L2;+阶段 5 = L3。**7 格全绿 = 虚拟制片完成。**
