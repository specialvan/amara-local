# Niagara 动漫动作 VFX 技法与可复利模板

本文件回答“高质量国漫动作 VFX 的 Niagara 技法，有哪些现成 FX 系统/模板能 fork/port/复利”。重点不是罗列特效包，而是把可复利的动作镜头 FX 拆成模块。

## 国漫动作 VFX 的高频镜头语法

| 镜头语法 | Niagara 技法 | 资产输入 | 复利价值 |
| --- | --- | --- | --- |
| 冲刺拖尾 | Ribbon renderer、skeletal mesh location、velocity-aligned particles | 角色 socket、速度、颜色 ramp | 极高 |
| 刀光/剑气 | Mesh/Ribbon arc、flipbook impact、depth fade | 武器 socket、slash curve、timing | 极高 |
| 爆气/灵压 | GPU sprites、curl noise、sphere/torus emitter、mesh distance field | 角色 root、强度曲线、颜色 | 极高 |
| 法阵/阵纹 | Mesh decal、sprite sheet、rotating rings、UV distortion | 地面位置、半径、符文贴图 | 高 |
| 命中冲击 | Burst sprites、shockwave ring、camera shake、post flash | hit point、normal、impact class | 极高 |
| 地裂/碎石 | Mesh particles、Chaos cache、decal crack、dust sprites | 地面点、方向、规模 | 高 |
| 烟尘/云雾 | Niagara Fluids、VDB impostor、flipbook smoke | volume cache、wind、density | 高 |
| 漫画集中线 | Screen/world-space ribbons、camera-facing planes | camera、focus point、line count | 高 |
| 速度线 | Ribbon/sprite line fields、postprocess streak | actor velocity、camera vector | 高 |
| 能量球/能量环 | Sphere mesh + particle shell + distortion | center、radius、pulse curve | 高 |
| 召唤/传送 | Ring stack、dissolve mask、mesh particles | actor bounds、mask texture | 中高 |
| 大范围天地异象 | PCG/World Partition + Niagara fog/embers/light shafts | level region、weather preset | 中 |

## 可 fork/port/复利的模板来源

| 来源 | 使用边界 | 可复利内容 | 注意 |
| --- | --- | --- | --- |
| Epic Content Examples / Niagara Examples Pack | Epic/Fab Content License / UE 使用边界 | Niagara 基础 emitter、module、renderer 组合；UE5.7 Niagara Examples Pack 有 50+ systems、Gallery level、Effect Types、Data Channels、scalability、Animation Notify 示例 | 适合学习和内部样板，不要把示例当最终美术 |
| Niagara Fluids | UE 插件/示例能力 | 烟、火、流体、雾、爆炸体积 | 成本较高，要先做低分辨率 preview preset |
| Fab/Marketplace stylized/anime/magic VFX packs | Fab/Epic 商业 license；逐项核验 | 法术、冲击、拖尾、闪光、爆炸的现成系统；例如 Stylized VFX Pack、Niagara Stylized VFX Pack、Stylized Sword Slash、Aura Stylized VFX | 采购后抽象参数，不直接外发 asset |
| Gabriel Aguiar/Real Time VFX 教程类资源 | 视频/项目各自 license | 风格化 VFX 构图、颜色、timing | 作为技法学习，不自动具备商业源码授权 |
| Houdini Niagara | SideFX 插件/工具边界需核验 | 用 Houdini 生成点缓存、轨迹、属性场驱动 Niagara | 中后期高复利；需要 Houdini 资产规范 |
| 自建 flipbook/VDB 库 | project-owned | 烟尘、火焰、能量、符文、冲击波 | 最适合长期复利 |

## 模块化 Niagara 设计

每个动漫 FX primitive 应拆成三层：

1. **Core Niagara System**：粒子逻辑、renderer、材质、参数。
2. **Shot Binding Layer**：绑定 actor/socket/世界点，接收 Sequencer event。
3. **Style Preset**：颜色、timing、强度、后期交互。

示例参数：

```json
{
  "fx_id": "fx_hit_impact_flash_v1",
  "bind": {
    "mode": "world_point",
    "point": [0, 0, 120],
    "normal": [0, 0, 1]
  },
  "timing": {
    "start_frame": 96,
    "duration_frames": 18,
    "ease": "burst_decay"
  },
  "style": {
    "palette": "cyan_gold",
    "outline_boost": 0.4,
    "emissive": 12.0,
    "screen_flash": 0.12
  }
}
```

## 本地先做的 20 个 FX primitives

| 编号 | Primitive | 验收画面 |
| --- | --- | --- |
| FX01 | sword_slash_arc | 武器挥动产生硬边刀光，尾端有消散粒子 |
| FX02 | sword_slash_projectile | 横向剑气飞出，命中后爆散 |
| FX03 | dash_afterimage | 角色冲刺保留 3-5 帧残影 |
| FX04 | speed_lines_camera | 镜头前景速度线随 focal point 汇聚 |
| FX05 | impact_flash | 命中帧出现白/色闪、冲击环和短 camera shake |
| FX06 | shockwave_ring | 地面/空中扩散环，支持 decal crack |
| FX07 | aura_burst | 角色 root 爆气，粒子沿法线和噪声外扩 |
| FX08 | aura_loop | 角色周身持续灵气，支持强度曲线 |
| FX09 | magic_circle_ground | 地面法阵旋转、发光、符文流动 |
| FX10 | magic_circle_air | 空中多环法阵，面向相机或指定方向 |
| FX11 | energy_orb_charge | 能量球蓄力，含外壳、内核、噪声闪烁 |
| FX12 | beam_blast | 直线能量束，支持 hit endpoint |
| FX13 | dust_land | 落地烟尘，按冲击强度调半径 |
| FX14 | rock_debris_burst | 碎石喷射，带 mesh particles |
| FX15 | ground_crack_decal | 地裂 decal 和边缘发光 |
| FX16 | smoke_column | 低成本 flipbook 烟柱 |
| FX17 | ember_field | 火星/碎光环境粒子 |
| FX18 | wind_streaks | 风压线和环境草/布料交互提示 |
| FX19 | teleport_dissolve | 角色 dissolve + 环形粒子 |
| FX20 | manga_focus_burst | 集中线、黑白闪、局部降色 |

## 技术注意点

- **发光不能失控**：动漫 FX 往往 emissive 很高，MRQ preset 必须有 bloom clamp 或按 stencil 控制。
- **FX 与 toon outline 要分层**：FX 不一定需要同样描边，stencil range 应和角色/场景分开。
- **Sim cache 优先**：重 FX 要能缓存，保证 MRQ 与实时 preview 可复现。
- **Timeline 可审**：所有 FX timing 应落在 Sequencer event track 或可导出的 JSON，不只在 Blueprint tick 里随机触发。
- **低模预览先行**：每个 FX 都要有 preview map 和固定相机，便于批量回归。

## 对 `amara_local` 的接口建议

`OperationPlan` 到 Niagara 的映射应至少支持：

- `attach_to`: actor、socket、world_point、camera_space。
- `timing`: start/end frame、duration、ease、prewarm。
- `style`: palette、intensity、emissive、outline_interaction。
- `render_policy`: preview/final quality、sim cache、MRQ override。
- `source`: internal/commercial/open-source-study。
