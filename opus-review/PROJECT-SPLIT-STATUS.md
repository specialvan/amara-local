# 三工程拆分状态证据 - 2026-06-05

本文是给 Opus 评审的拆分核验页，只记录当前工程边界、独立仓库快照和验证证据。单一边界事实源仍是 `UE-AMARA/opus-research/v1/PROJECT-BOUNDARIES.md`。

## 1. 当前结论

- 三个工程已按目录、评审落点、提交 scope 拆开。
- 根级 `OPUS_REVIEW_HANDOFF.md` 只做评审路由，不承载任何单工程实现细节。
- Opus 评审统一落在根级 `opus-review/<project>/`。
- 三个物理独立仓库快照已在 `D:\workspace\` 下初始化，各自有独立 `.git`。
- 三个物理独立仓库根目录均已有自己的 `OPUS_REVIEW_HANDOFF.md`，可直接交给 Opus 分包评审。

## 2. 主仓库逻辑边界

| 工程 | 主仓库目录 | 规划/入口 | Opus 评审落点 | 当前角色 |
| --- | --- | --- | --- | --- |
| `amara_local` | `src/amara_local/` | `UE-AMARA/opus-research/HANDOFF.md` | `opus-review/amara_local/` | 本地 Amara 插件开发/验收 |
| `study` | `study/` | `study/HANDOFF.md` | `opus-review/study/` | 教学视频转知识库 |
| `research` | `research/hard-research-mcp/` | `research/hard-research-mcp/README.md` | `opus-review/hard-research-mcp/` | UE5 MCP 社区方案调研 |

允许的跨工程关系只有两类：

- `amara_local` 只读消费 Study store/catalog，这是设计契约，不是拆分错误。
- `research` 的结论只进入 `amara_local` V2 规划或后端契约，不进入 `amara_local` V1 DoD。

## 3. 物理独立仓库快照

| 独立仓库 | 路径 | 初始化提交 | 当前提交 | 范围 |
| --- | --- | --- | --- | --- |
| `ue5-amara-local` | `D:\workspace\ue5-amara-local` | `2a4de2f chore: 初始化 amara_local 独立仓库` | `4bcfc91 docs: 增加 Opus 独立评审入口` | `src/amara_local/`、`UE-AMARA/opus-research/`、`opus-review/amara_local/` |
| `ue5-study-knowledge` | `D:\workspace\ue5-study-knowledge` | `4495f47 chore: 初始化 Study 知识库独立仓库` | `078cb98 docs: 增加 Opus 独立评审入口` | `study/`、`opus-review/study/` |
| `ue5-mcp-research` | `D:\workspace\ue5-mcp-research` | `a912ea9 chore: 初始化 MCP research 独立仓库` | `140490d docs: 增加 Opus 独立评审入口` | `research/hard-research-mcp/` 内容平铺为 research 仓库根、`opus-review/hard-research-mcp/` |

这些仓库是独立快照，不是主仓库 submodule；后续若继续开发，需要先明确进入哪个仓库，再按该仓库自己的状态提交。

每个独立仓库的根级 `OPUS_REVIEW_HANDOFF.md`：

- `D:\workspace\ue5-amara-local\OPUS_REVIEW_HANDOFF.md`
- `D:\workspace\ue5-study-knowledge\OPUS_REVIEW_HANDOFF.md`
- `D:\workspace\ue5-mcp-research\OPUS_REVIEW_HANDOFF.md`

## 4. 最近主仓库拆分提交

| 提交 | scope | 内容 |
| --- | --- | --- |
| `7160002` | `docs(study)` | 迁移 Study 的 Opus 评审到根级 `opus-review/study/` |
| `bb55c35` | `docs(opus)` | 补齐根级 Opus 评审索引里的 Study 入口 |
| `f1c21a9` | `docs(opus)` | 将根级 `OPUS_REVIEW_HANDOFF.md` 重整为三工程路由 |
| `0970227` | `feat(amara)` | 增加 official UE5.8 MCP 后端盘点能力 |
| `f77bdab` | `docs(study)` | 从 Study handoff 移除 Amara 验收混入 |
| `53a24a2` | `docs(amara)` | 同步 Amara 后端盘点评审状态 |
| `c514681` | `docs(research)` | 去重 research 侧 Opus 模板索引 |
| `7a52ed3` | `fix(amara)` | 支持真实 MCP SSE 长连接响应 |
| `52503c5` | `docs(amara)` | 记录 official R0 实测证据 |

## 5. 已执行验证

主仓库：

```powershell
git status --short --branch
python -m pytest src\amara_local\tests\ -q
python -m pytest -q
python -m pytest src\amara_local\tests\ --cov=src/amara_local -q
```

独立仓库：

```powershell
# D:\workspace\ue5-amara-local
$env:PYTHONPATH='D:\workspace\ue5-amara-local\src;D:\workspace\ue5-study-knowledge'; python -m pytest src\amara_local\tests -q

# D:\workspace\ue5-study-knowledge
python -m pytest study\tests\study -q

# D:\workspace\ue5-mcp-research
python -m json.tool backend_inventory.schema.json
python -m json.tool claim-register.schema.json
python -m json.tool claim-register.seed.json
```

最近一次已知结果：

- `ue5-amara-local`：`116 passed`
- `ue5-study-knowledge`：`115 passed`
- `ue5-mcp-research`：JSON schema/seed 文件格式校验通过

2026-06-05 独立仓库 handoff 补齐后复跑结果：

- `ue5-amara-local`：`116 passed in 1.21s`
- `ue5-study-knowledge`：`115 passed in 1.86s`
- `ue5-mcp-research`：`research json ok`

## 6. Opus 接手规则

- 评审 `amara_local`：只读 `UE-AMARA/opus-research/HANDOFF.md`，报告写入 `opus-review/amara_local/`。
- 评审 `study`：只读 `study/HANDOFF.md`，报告写入 `opus-review/study/`。
- 评审 `research`：只读 `research/hard-research-mcp/README.md`，报告写入 `opus-review/hard-research-mcp/`。
- 不从历史对话推断状态；以当前文件、当前 git 状态、当前验证命令为准。
- 不使用 `git add -A` 或 `git add .`；一个 commit 只包含一个工程或根级评审路由改动。
