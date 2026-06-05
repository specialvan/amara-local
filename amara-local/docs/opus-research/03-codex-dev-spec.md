# 03 · Codex 开发任务书：Amara 本地平替（修正版工程包）

更新时间：2026-06-05
作者：Opus（评审后下发 Codex）
前置必读：[02-opus-review.md](02-opus-review.md)（四大硬伤）、[01-amara-baseline-and-scope.md](01-amara-baseline-and-scope.md)（能力边界）
复用基建：`amara-research/docs/ue5-ai-mcp/{toolset-field-guide,mcp-operations,opus-production-feasibility-review}.md`

> 本任务书取代用户原始的「Gemini 四步开发计划」。Codex 不要按原四步另起 Remote Execution 平行栈，而是按本书叠加在 UE5.8 MCP 之上。

---

## A0. 总体原则（不可违反）

1. **复用 MCP，不重建控制栈**：所有 UE 读写优先走 UE5.8 官方 MCP toolset；MCP 不可用时才降级到项目 driver / UE Python。
2. **写操作三段式**：任何写入 = `plan(JSON) → dry-run → execute`，默认 dry-run。
3. **作用域红线**：AI 写入资产仅限 `/Game/AI_Drafts/`；关卡内新增 actor 前缀 `AI_Draft_`；保护清单内资产（如 `MetaHumanSample_Sequence`）禁止覆盖。
4. **每轮 manifest + 截图**：plan / tool calls / 参数 / 结果 / 截图路径 / 失败点，落 `outputs/amara-local/<trace_id>/`。
5. **本地优先 embedding**：默认 `embedding_provider=local`；外部 API 仅在配置显式开启时使用，且不发送几何/缩略图。
6. **不承诺做不到的**：不做任意 mesh 自动绑定、不做自由 Blueprint graph、不做 PCG 城市。

---

## A1. 工程骨架

建议独立子包（待用户确认 02 节问题 8 后定稿）。目录草案：

```
amara-local/
├── opus-research/                # 本评审包（已存在）
├── plugin/                       # Editor Utility Widget + 最小 UE 内壳（可选，UI 输入用）
├── amara-local/src/amara_local/
│   ├── config.py                 # provider 开关、端口、AI_Drafts 作用域、保护清单
│   ├── mcp_client.py             # 复用/封装现有 MCP handshake + load_toolset + SSE-by-id 解析
│   ├── catalog/                  # Phase A 资产智能目录
│   │   ├── scanner.py            # find_assets + 元数据/bounds/依赖
│   │   ├── thumbnailer.py        # CaptureAssetImage / turntable
│   │   ├── embedder_local.py     # bge-m3 文本 + 本地CLIP 视觉
│   │   ├── store.py              # sqlite + sqlite-vec/chroma 向量存储
│   │   └── tagger.py             # 人工标签 + vision-assist 候选标签
│   ├── retrieval/                # Phase B 混合检索
│   ├── orchestrate/              # Phase C 约束式布局 + 求解器
│   │   ├── intent_llm.py         # LLM → 布局意图 JSON（非绝对坐标）
│   │   ├── solver.py             # trace_world 贴面 + bounds 间距 + 碰撞
│   │   └── planner.py            # 布局 → 操作计划(JSON)，写路径断言
│   ├── viewport/                 # Phase D 视觉视口理解
│   ├── animate/                  # Phase E ControlRig 驱动（拉伸项）
│   └── driver.py                 # plan → dry-run → execute → manifest（复用现有治理）
├── tests/                        # pytest，静态安全断言 + schema fixtures
└── outputs/                      # manifest + 截图证据
```

---

## A2. 分阶段交付（Phase A–E）

每个 Phase 含：目标、复用工具、产物、**硬性验收**、停止条件。

### Phase A · 资产智能目录（先做这个，对应硬伤 2/3）

**目标**：建立可检索的本地资产 catalog，解决「AI 不知道模型是什么」。

**复用 MCP**：`AssetTools.find_assets`（`name=""` 取全量，注意它是子串过滤不是 glob）、`load_asset`、`get_dependencies`、`get_actor_bounds`（经 actor）、`EditorAppToolset.CaptureAssetImage`。

**做什么**：
1. 扫描 `/Game` 下 StaticMesh / SkeletalMesh / Niagara 等，落元数据（path / type / bounds / 依赖 / LOD / 材质）。
2. 采集缩略图/turntable（先 30–100 个关键资产）。
3. 本地 embedding：文本（名称+标签）+ 视觉（缩略图）。
4. vision-assist 生成候选标签，人工可确认；写 quality flags。
5. 存 sqlite + 向量库。

**资产记录 schema**（与可行性评审 Layer 1 对齐）：
```json
{
  "asset_path": "/Game/City/Props/SM_NeonSign_A",
  "type": "StaticMesh",
  "bounds_cm": {"x": 240, "y": 40, "z": 120},
  "tags": ["prop.sign", "style.neon", "background.only"],
  "approved_use": ["background", "midground"],
  "quality_flag": "approved",
  "visual_refs": ["outputs/catalog/SM_NeonSign_A_front.png"],
  "text_embedding_ref": "vec://text/SM_NeonSign_A",
  "visual_embedding_ref": "vec://clip/SM_NeonSign_A",
  "risk": "safe"
}
```

**硬性验收**：
- 首批 30–100 资产入库，每条带 bounds + tags + 至少一张缩略图。
- 给定「现代街道背景道具」，返回**带截图+理由**的候选（混合检索，非纯文本相似度）。
- embedding 默认本地，无资产元数据外发（用网络抓包或日志自证）。

**停止条件**：缩略图无法自动/半自动采集；本地 embedding 跑不起来。

### Phase B · 混合语义检索 + 选中高亮

**目标**：自然语言 → 候选资产 → 在 Content Browser 高亮/选中。

**复用 MCP**：`AssetTools.find_assets`（先粗筛缩域）、`EditorAppToolset.GetSelectedAssets`（反查/确认）、`OpenEditorForAsset`（可选预览）。

**做什么**：query → 三路打分（人工标签权威 > 视觉embedding > 文本embedding）→ 排序 → 返回 top-K 带缩略图与理由 → 用户选定后在编辑器内定位/选中。

**硬性验收**：「中世纪木质火把」「破旧的椅子」这类**含形容词的几何/风格查询**能命中视觉相近资产（证明视觉 embedding 起作用，而非仅靠名字）。

### Phase C · 约束式场景编排（对应硬伤 1/4 + 纠正 1）

**目标**：「房间中央放沙发，周围随机散 3 个纸箱」→ 受控批量摆放。

**关键纠正**：LLM **不**直出绝对坐标。流程：
1. `intent_llm`：LLM 输出**约束式布局意图**。
2. `solver`：本地确定性求解——`SceneTools.trace_world` 贴地/贴面、bounds-aware 间距、碰撞/穿插检测、forbidden_zones（hero/相机路径）。
3. `planner`：求解结果 → 操作计划 JSON，所有写路径断言 `/Game/AI_Drafts/`。
4. `driver`：dry-run → execute（`SceneTools.add_to_scene_from_asset` + `ActorTools.set_actor_transform`）→ manifest + `CaptureEditorImage` 截图。

**布局意图 schema（LLM 输出，注意是 relative 不是 world xyz）**：
```json
{
  "anchor": "selected_actor_or_named",
  "placements": [
    {"asset_query": "大沙发", "relation": "at", "target": "room_center", "count": 1, "snap": "floor"},
    {"asset_query": "纸箱", "relation": "around", "target": "sofa", "count": 3,
     "spacing_cm": [120, 220], "jitter": true, "snap": "floor", "avoid_intersect": true}
  ],
  "forbidden_zones": ["hero_character", "camera_path"],
  "write_scope": "/Game/AI_Drafts/"
}
```

**硬性验收**：
- dry-run 报告列出将刷的 actor + 解出的 transform；execute 后截图显示无明显穿插/悬空。
- 全部新增 actor 带 `AI_Draft_` 前缀；未改原关卡既有 actor。
- manifest 完整可回滚（删 draft / 还原快照 transform）。

**停止条件**：求解器无法稳定避免穿插；MCP 写入无法返回可解释错误。

### Phase D · 视觉视口感知编辑（纠正 2）

**目标**：选中物体 + 「把这个放大一倍并上移 50cm / 让它逆光」→ 编辑。

**复用 MCP**：`EditorAppToolset.GetSelectedActors` + `CaptureEditorImage`（喂视觉 LLM）；变换走 `ActorTools.set_actor_transform`；摄影机/布光走 `SetCameraTransform` + `SequencerTools`（VP 镜头）。

**做什么**：截图 + 选择集 + 指令 → 视觉 LLM 输出**变换增量/相机参数**（带量纲）→ 校验（bounds/可见性）→ dry-run→execute→截图对比。

**VP 专用动作（平替差异化卖点）**：
- 「建 50mm 摄影机正对当前角色 + 逆光」→ 解析为相机 transform（朝向选中角色）+ 焦距 50mm + 在角色背后放 key light，全部进 `/Game/AI_Drafts/` 草稿。

**硬性验收**：「把这个放大」能对齐**画面里框住的物体**（截图驱动），编辑前后截图可对比，原 transform 已快照可回滚。

### Phase E · ControlRig 驱动动画（拉伸项，对应漏项）

**目标**：对**已绑定**角色（MetaHuman / Mixamo / CC）做表演草稿。**不做任意 mesh 自动绑定。**

**复用 MCP**：`SequencerControlRigTools`（`get_control_rigs` / `get_controls_info` / `set_transform` / `import_fbx_to_rig`）、`SequencerKeyframingTools`、`SequencerTools`。

**做什么**：少量控制器轻量 key（head/eyes/body root）或导入 FBX 动画到草稿 sequence；绑定缺失时**引导用户**用 Mixamo/AccuRig/UE Skeletal 编辑器完成。

**硬性验收**：在草稿 sequence 上对已绑定角色产出可播放的表演草稿 + 截图；不改原 sample sequence。

---

## A3. 配置与安全清单

`config.py` 必备项：
```python
EMBEDDING_PROVIDER = "local"          # local | openai（默认 local）
MCP_URL = "http://127.0.0.1:8586/mcp" # 复用 PoC 端口，避开 8000/8585
WRITE_SCOPE = "/Game/AI_Drafts/"
ACTOR_PREFIX = "AI_Draft_"
PROTECTED_ASSETS = ["/Game/.../MetaHumanSample_Sequence"]
REMOTE_EXEC = False                   # 默认不开 UE Python 远程执行；若开仅 localhost
DRY_RUN_DEFAULT = True
```

提交前安全检查（沿用全局 security 规则）：
- [ ] 无硬编码密钥（OpenAI key 走环境变量/secret）。
- [ ] 写路径断言 `/Game/AI_Drafts/`，单测覆盖。
- [ ] manifest + 截图证据齐全。
- [ ] 保护清单生效，原资产误改 = 0。
- [ ] 本地 embedding 模式下无资产元数据外发。

---

## A4. 测试要求（沿用 80% 覆盖 + TDD）

- 单元：求解器贴面/间距/碰撞、检索打分、计划路径断言、manifest schema。
- 集成：MCP handshake + load_toolset + 一次 dry-run（可对 PoC 副本）。
- 静态安全断言：任何 plan 写路径不在 `/Game/AI_Drafts/` 即 fail；保护清单命中即 fail。
- 回归 fixtures：布局意图 JSON、操作计划 JSON。

---

## A5. 里程碑顺序（建议）

1. **M1**：Phase A 资产目录 + 一次混合检索 demo（带截图+理由）。
2. **M2**：Phase C 单场景约束摆放，dry-run→execute→manifest→截图闭环。
3. **M3**：Phase B 检索 UI（Editor Utility Widget 壳）接入。
4. **M4**：Phase D 视觉视口编辑 + VP 摄影机/布光动作。
5. **M5（拉伸）**：Phase E ControlRig 表演草稿。

> 先打通 A→C 的「检索 + 受控摆放 + 证据闭环」，这是平替对 VP 提效的最短价值路径；视口编辑与动画在其后增量叠加。
