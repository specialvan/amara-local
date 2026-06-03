# AI 辅助影视创作 PoC 路线

## 目标镜头

创建一个 5 秒 UE5.8 影视测试镜头：

- MetaHuman 居中或半身构图。
- Camera slow push-in。
- 背景或角色侧后方加入漫画冲击感 Niagara 特效。
- Sequencer 保存为草稿资产。
- SlateInspector 截图确认编辑器状态。
- MRQ 输出 preview render。

## 推荐项目

候选项目：

```text
D:\epicgames\ueprojects\MetaHumans\MetaHumans.uproject
```

该项目原始 `EngineAssociation` 是 `5.6`。不要直接迁移原项目。

当前已准备 UE5.8 PoC 副本：

```text
D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC
```

副本由 `scripts/Prepare-Ue58MetaHumansPoc.ps1 -Execute` 创建，已设置 `EngineAssociation = "5.8"`，并启用 MCP、AllToolsets、Sequencer、Niagara、MRQ、Python 相关插件。下一步是用 UE5.8 启动该副本并跑 Phase 0 只读盘点。

## 工作目录规则

所有 AI 生成资产写入：

```text
/Game/AI_Drafts/
```

建议子目录：

```text
/Game/AI_Drafts/Sequences/
/Game/AI_Drafts/Niagara/
/Game/AI_Drafts/Blueprints/
/Game/AI_Drafts/MRQ/
/Game/AI_Drafts/Reports/
```

## PoC 分阶段

### Phase 0：只读盘点

目标：证明 agent 能读项目状态，不做写入。

使用 toolset：

- `AssetTools.find_assets`
- `SceneTools.get_current_level`
- `SceneTools.find_actors`
- `EditorAppToolset.GetOpenAssets`
- `SlateInspectorToolset.Snapshot`
- `SlateInspectorToolset.Screenshot`

输出：

- 当前 map
- 可用 MetaHuman/SkeletalMesh/LevelSequence 资产
- 当前场景 actor 摘要
- 编辑器截图

### Phase 1：Sequencer 草稿

目标：在 `/Game/AI_Drafts/Sequences/` 创建或复制一个 5 秒 Level Sequence。

使用 toolset：

- `SequencerTools`
- `SequencerKeyframingTools`
- `ActorTools`
- `EditorAppToolset`

核心动作：

- 创建 `LS_AI_MangaImpact_5s`
- 设置 display rate、playback range
- 绑定现有 MetaHuman 或替代 actor
- 创建 camera 或绑定现有 camera
- 给 camera transform 添加 push-in 关键帧

验收：

- Level Sequence 资产存在
- 时间范围为 5 秒
- camera 轨道和关键帧存在
- 不覆盖原始 sample sequence

### Phase 2：Niagara 漫画冲击特效

目标：创建或复用 Niagara System，并放入镜头背景。

使用 toolset：

- `NiagaraToolsets.NiagaraToolset_System`
- `NiagaraToolsets.NiagaraToolset_Component`
- `SceneTools`
- `ActorTools`

核心动作：

- 在 `/Game/AI_Drafts/Niagara/` 创建 `NS_AI_MangaImpact`
- 查询 system schema/topology
- 添加或配置 emitter/module/renderer
- 在场景中创建 actor/component 引用该 system
- 设置 user variable 控制强度、颜色、持续时间或 burst

验收：

- Niagara System 资产存在
- 场景中存在 NiagaraComponent
- Sequencer 可以绑定或触发该效果

### Phase 3：ControlRig/动画增强

目标：如果 MetaHuman 可用，给脸部或身体增加轻微表演/姿态。

使用 toolset：

- `SequencerControlRigTools`
- `SequencerKeyframingTools`

核心动作：

- 检测可用 ControlRig 绑定
- 设置少量控制器关键帧
- 保持镜头安全，不做复杂重定向

验收：

- ControlRig section 或控制关键帧存在
- 不破坏原 MetaHuman 资产

### Phase 4：UI 与渲染验证

目标：用 UI 截图和 MRQ preview 证明镜头可检查、可渲染。

使用 toolset：

- `SlateInspectorToolset`
- `EditorAppToolset`
- `MovieRenderPipeline` 相关 UE/Python/MCP 能力

核心动作：

- Snapshot/Screenshot 当前 Sequencer 和 viewport
- 配置低成本 preview render
- 输出到草稿目录

验收：

- 截图存在
- preview render 输出存在
- 输出路径在草稿目录或明确指定目录

## 风险和限制

- 当前 MCP 探针工程是空项目，不包含 MetaHuman 内容。
- MetaHumans 项目需要复制后再用 UE5.8 打开，避免不可逆迁移。
- UE MCP 当前强依赖编辑器主线程，长工具调用会阻塞交互。
- `load_toolset` 后的工具只在当前 MCP session 可见；Codex 新会话需要重新加载需要的 toolset。
- MRQ 未发现独立 MCP toolset，可能需要通过 Python/Editor scripting 或项目已有 `MovieRenderPipeline` 插件实现。

## 下一步最小闭环

1. 启动 `D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`，建议 MCP 端口用 `8586`。
2. 新开 Codex 会话以加载 `unreal-mcp`。
3. 对 `http://127.0.0.1:8586/mcp` 执行 Phase 0 只读盘点。
4. 确认资产写入范围为 `/Game/AI_Drafts/`。
5. 再进入 Phase 1 创建 Sequencer 草稿。
