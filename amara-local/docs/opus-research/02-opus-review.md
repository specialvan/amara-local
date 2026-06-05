# 02 · Opus 评审报告：Amara 本地平替 · Gemini 拆解方案

更新时间：2026-06-05
评审人：Opus
评审对象：用户提供的 Gemini「Amara 三大底层支柱与平替方案」拆解 + 四步开发计划
评审依据：本项目已验证的 UE5.8 MCP 工具栈与五层生产治理（`amara-research/docs/ue5-ai-mcp/`）

---

## 0. 评审结论（先看这段）

| 维度 | 评级 | 说明 |
| --- | --- | --- |
| 方向判断 | 🟢 通过 | 三大支柱（语义搜索 / 场景编排 / 视口感知）抓对了 Amara 的核心交互范式 |
| 技术路径 | 🔴 需重做 | 整套实现「另起一套 UE Python Remote Execution + Editor Utility Widget 平行栈」与现有 MCP 基建重复，应改为叠加在 MCP 之上 |
| 安全治理 | 🔴 缺失 | 拆解方案的写操作无 dry-run、无 `/Game/AI_Drafts/` 作用域、无 manifest、无回滚、无保护清单——违反现有全部治理红线 |
| 完整性 | 🟡 漏项 | 完全漏掉用户最看重的「绑定+动画」头牌能力 |
| 资产安全 | 🟡 自相矛盾 | 声称「不上云」却把全部资产元数据发往 OpenAI embedding 接口 |

**一句话**：方向可以批，路径必须改。不要按 Gemini 的四步直接让 Codex 动手，否则会建出一套与现有基建割裂、且没有任何安全边界的平行系统。

---

## 1. 肯定项（Gemini 拆解做对的地方）

1. **三支柱抽象准确**。语义搜索、LLM 场景编排、视口感知确实是 Amara 这类「文本驱动 3D 世界」工具的核心交互三件套，映射到 VP 生产是成立的。
2. **结构化输出的直觉正确**。让 LLM 严格输出 JSON（而非自由文本/自由代码）再由程序解析执行，与现有可行性评审 Layer 2「镜头意图→操作计划」的判断一致。
3. **本地资产优先、避免上云的安全意识**正确——只是实现层把它做反了（见缺陷 3）。
4. **VP 专用定制的洞察是平替最大价值点**。50mm 摄影机、正对角色、逆光——这类影视专用能力恰恰是 Amara 通用工具的弱项，应当作为平替差异化主打。
5. **velocity-first（Editor Utility Widget 快速出原型）**对做片排期友好，作为 UI 壳层可以保留。

---

## 2. 必须修正的四个硬伤

### 硬伤 1：架构重复造轮子（最严重）

**问题**：拆解方案的「第一步：开启 UE Python 远程执行」+「Editor Utility Widget」+ `unreal.EditorLevelLibrary.spawn_actor_from_object()` 是在**重新搭一套 UE 控制栈**。

**事实**：本项目 `amara-research/docs/ue5-ai-mcp/` 已经验证了 UE5.8 官方 **ModelContextProtocol** 工具栈，单会话可扩展到 **296 个 MCP 工具**，其中需要的原语全部已就绪：

| Gemini 方案要自己写的 | 现有 MCP 已提供 |
| --- | --- |
| 遍历 Content Browser 取资产 | `AssetTools.find_assets`（按 folder/class/name 子串过滤） |
| 把资产放进场景 | `SceneTools.add_to_scene_from_asset` / `add_to_scene_from_class` |
| 改 actor 位移/缩放 | `ActorTools.set_actor_transform` / `get_actor_transform` / `get_actor_bounds` |
| 获取选中物体 | `EditorAppToolset.GetSelectedActors` / `GetSelectedAssets` |
| 视口截图 | `EditorAppToolset.CaptureEditorImage` / `SlateInspector.Screenshot` |
| 摄影机控制 | `EditorAppToolset.GetCameraTransform` / `SetCameraTransform`；镜头则用 `SequencerTools`(140) |
| 资产落地表面/射线 | `SceneTools.trace_world` |

**影响**：另起 Remote Execution 平行栈 = 重复实现已验证能力 + 重复踩坑 + 放弃现有 dry-run/manifest/治理 + 多开一个 Python 远程执行控制面（额外攻击面）。

**修正**：Amara 平替应作为**编排层叠加在 MCP 之上**，直接复用现有 Layer 3「UE 执行层」的工具优先级（MCP toolset → 项目 driver → UE Python → C++ → 人工）。Editor Utility Widget 可保留为「UI 输入壳」，但其按钮触发的应是「生成操作计划 → 走现有 driver dry-run/execute」，而不是直接 `spawn_actor`。

### 硬伤 2：语义搜索过于天真

**问题**：拆解方案把语义搜索简化为「对资产 名称/路径/标签 文本做 embedding，算 cosine 相似度直接选中」。

**为什么不够**：
- 资产名往往是 `SM_Chair_01`、`SM_Prop_47` 这类**几乎无语义信号**的命名，纯文本 embedding 检索质量很低。
- 文本 embedding **看不到几何/材质/风格**——这恰恰是现有可行性评审已诊断的根因问题「MCP 不识别模型是什么样」。靠资产名 embedding 解决不了「破旧的椅子」里的「破旧」。

**修正**：直接复用现有 **Layer 1 资产智能层**，做**混合检索**而非单一向量相似度：
1. **人工/视觉标签（权威信号）**：`building.modern`、`prop.sign`、`style.neon`、`hero.safe`、`background.only`、quality flags。
2. **缩略图视觉 embedding（能看几何）**：对 `CaptureAssetImage` / turntable 截图做 CLIP 类视觉 embedding——这才能理解「破旧」「赛博朋克」。
3. **文本 embedding（弱信号兜底）**：名称/路径/标签文本向量。
4. 三路加权排序，结果**必须带缩略图 + bounds + 用途 + 推荐理由**返回，对齐 Layer 1「没有截图和标签的资产不能用于主镜头自动摆放」。

### 硬伤 3：资产安全自相矛盾

**问题**：拆解方案把「不需要把资产元数据/模型上传到云端」列为平替优势，但实现里却调用 **OpenAI `text-embedding-3-small`**，把**全部资产名称、路径、标签**发往 OpenAI——这本身就是把资产元数据上云。

**修正**：要兑现资产安全承诺，embedding 必须**本地化**：
- 文本：`bge-m3` / `nomic-embed-text`（可经 Ollama / sentence-transformers 本地跑）。
- 视觉：本地 CLIP / SigLIP。
- 仅在用户**显式批准**时，才允许把非敏感文本调用外部 LLM；资产几何/缩略图默认不出本机。
- 在配置层提供 `embedding_provider: local|openai` 开关，默认 `local`。

### 硬伤 4：写操作没有任何安全边界

**问题**：拆解方案直接 `spawn_actor_from_object` 刷进**当前正在用的关卡**，并对选中物体直接 `set_actor_scale3d` / `set_actor_location`。**没有** dry-run、没有 `/Game/AI_Drafts/` 作用域、没有 manifest、没有保护资产清单、没有回滚、没有截图证据。

**事实**：这违反现有治理的全部红线（见 `mcp-operations.md` 第 7 节、`opus-production-feasibility-review.md` Layer 4）：
- 所有 AI 写入只在 `/Game/AI_Drafts/`。
- 先 dry-run，再显式 execute。
- 每轮输出 manifest（plan / tool call / 参数 / 结果 / 截图）。
- 保护清单（如 `MetaHumanSample_Sequence`）不可覆盖。
- 关卡内新增 actor 统一前缀 `AI_Draft_`，改既有 actor transform 前先确认它是草稿。

**修正**：平替的每一次场景编排/编辑都必须走「计划 → dry-run → 人工/自动校验 → execute → manifest + 截图」。对关卡 actor 的就地编辑，先快照原 transform 进 manifest 以便回滚。

---

## 3. 漏项：用户最看重的「绑定 + 动画」被整段丢掉

用户原话把「AI 代理甚至能为 3D 角色绑定骨骼并制作动画」列为「对虚拟制片生产效率有极大提升」，但 Gemini 三支柱完全没拆这一块。

**Opus 判断（诚实定级）**：
- ❌ **任意 mesh 自动绑定**：near-term 本地不可达成，不要承诺。降级为「平替负责检测/引导，人工用 Mixamo / AccuRig / UE Skeletal 编辑器完成绑定」。
- ✅ **驱动已绑定角色**：现有 `SequencerControlRigTools`（72 工具，含 `get_controls_info` / `set_transform` / `import_fbx_to_rig` / `export_fbx_from_rig`）+ `SequencerKeyframingTools`(22) 已能对 MetaHuman / 已绑定角色做关键帧、FBX 动画导入、表演草稿。这是「动画」支柱的现实落点。
- ⚠️ 作为可选增强：外接 text-to-motion / FBX 动画库检索，导入到 `/Game/AI_Drafts/` 再由 ControlRig 套用。

应在开发任务书里把它列为 **Phase E（拉伸项）**，并明确「绑定靠人工工具 + 平替编排，不靠本地自动绑定」，避免按 Amara 预期验收。

---

## 4. 其他需要纠正的技术判断

| # | Gemini 判断 | Opus 纠正 |
| --- | --- | --- |
| 1 | LLM 直出绝对世界坐标 JSON（桌上摆三盏灯） | LLM 只输出**约束式布局意图**（relative：on_top_of / around / count / spacing），再由**本地确定性求解器**用 `trace_world` 贴面、bounds 间距、碰撞检测算出最终 transform。LLM 直出坐标必然穿插/悬空/尺度错（可行性评审已证）。 |
| 2 | 视口感知=把选中物名称+属性当文本上下文 | Amara 的视口感知是**视觉**的。应把 `CaptureEditorImage` 真实截图喂给视觉 LLM，让「把这个放大」对齐**画面里框住的东西**，而非仅选择集文本。 |
| 3 | 开启 UE Python Remote Execution | 若保留，必须**只绑 localhost**；但既然 MCP 已是受控通道，应优先 MCP，少开一个远程执行面。 |
| 4 | SQLite 存向量 | 可以，但建议 `sqlite-vec` / `chromadb`（本地）承载向量检索；catalog 元数据用 SQLite/JSON。 |
| 5 | 「平替比 Amara 更契合影视」 | 部分成立（VP 定制确实更贴），但**不要暗示能力对等**——Amara 的生成式护城河平替复刻不了，详见 `01-amara-baseline-and-scope.md`。 |

---

## 5. 修正后的目标架构（一图）

```
用户自然语言（Editor Utility Widget 输入壳）
        │
        ▼
[平替编排层 · 新建]  ← 本次 Codex 主要工作量
  ├─ 资产智能检索（混合：人工标签 + 视觉embedding + 文本embedding，本地优先）
  ├─ 约束式布局求解（LLM 出意图 → 本地求解器贴面/防穿插）
  ├─ 视觉视口理解（截图 + 选择集 → 视觉LLM → 编辑增量）
  └─ 操作计划生成（JSON plan，写路径断言 /Game/AI_Drafts/）
        │
        ▼
[现有五层治理 · 复用] ← 不重写
  Layer2 计划 → Layer3 执行（MCP toolset 优先）→ Layer4 dry-run/execute/manifest/截图/回滚 → Layer5 人工批准点
        │
        ▼
[UE5.8 官方 MCP（296 工具）· 复用]
  AssetTools / SceneTools / ActorTools / EditorAppToolset / SequencerTools / NiagaraToolsets / ControlRigTools / SlateInspector
```

---

## 6. 评审决议

**建议批准**：
- 批准「Amara 本地平替」立项，定位为「叠加在 UE5.8 MCP 之上的、面向 VP 的受控资产装配与编排助手」。
- 批准三支柱（检索 / 编排 / 视口）作为功能主线，但按本评审修正实现路径。
- 批准本地优先 embedding、混合检索、约束式布局求解、视觉视口理解。

**建议不批准 / 必须修改**：
- ❌ 不批准另起 Remote Execution + 直接 `spawn_actor` 的平行栈——改为复用 MCP。
- ❌ 不批准任何无 dry-run / 无 `/Game/AI_Drafts/` / 无 manifest 的写操作。
- ❌ 不批准把资产元数据发往 OpenAI 的「上云式」embedding。
- ❌ 不批准承诺「任意 mesh 自动绑定」。
- ⚠️ 必须补上「绑定+动画」支柱（按 Phase E 现实定级）。

**交付下一步**：按 [03-codex-dev-spec.md](03-codex-dev-spec.md) 的 Phase A 起步，先做资产智能目录，复用 `AssetTools` + `CaptureAssetImage`，本地 embedding，产出可检索 catalog + 一次带截图的检索 demo。

---

## 7. 给用户的 8 个待确认问题

1. 是否同意「平替 = MCP 编排层」而非「Remote Execution 平行栈」？（强烈建议同意）
2. embedding 是否接受默认本地模型（bge-m3 + 本地CLIP），仅在你显式批准时才走 OpenAI？
3. 场景编排是否接受「LLM 出约束意图 + 本地求解器算坐标」而非 LLM 直出坐标？
4. 视口感知是否接受加入真实截图喂视觉模型（多一次截图开销，换取「把这个放大」准确）？
5. 「绑定+动画」是否接受降级为「驱动已绑定角色 + 人工绑定工具」，不做任意 mesh 自动绑定？
6. 是否需要把「检索不到就外接 text-to-3D（Meshy/Tripo）生成」纳入 Phase D 可选增强？
7. 平替写操作是否一律沿用现有 `/Game/AI_Drafts/` + dry-run + manifest 治理？（强烈建议是）
8. 这个平替是独立新工程，还是并入现有 `src/ue5_mangju_pipeline` 作为新子模块？（影响目录与依赖）
