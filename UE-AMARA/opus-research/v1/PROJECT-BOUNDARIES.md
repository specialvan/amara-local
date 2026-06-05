# 三工程边界与协作规范

日期：2026-06-05
作者：Opus
目的：当前仓库有三条独立工程线，此前 handoff 互相引用、评审目录散落、git 提交易串。本文是**单一边界事实源**，规定每个工程的归属、handoff、评审落点、git commit 规范，避免后续混乱。

---

## 1. 三个工程（边界定死）

| 工程 | 代码目录 | 规划/文档目录 | 角色 | 当前状态 |
| --- | --- | --- | --- | --- |
| **amara_local** | `src/amara_local/` | `UE-AMARA/opus-research/` | 本地 Amara 平替插件（主力） | V1 代码闭环，卡 G5 live |
| **study** | `study/` | `study/`（PRD/BACKLOG 同目录） | 教学视频→知识库（供给侧） | 轻量栈通过 |
| **research** | `research/hard-research-mcp/` | 同目录 | UE5 MCP 社区调研（副线） | 调研完成，待 R0 落地 |

**铁律**：三个工程**代码不混目录**。唯一允许的跨工程引用是 amara_local 只读消费 study 的 store（`from study.store.retrieval import query_cards`），这是设计契约，不是耦合错误。

---

## 2. 每个工程的入口文件（接手只读自己的）

| 工程 | HANDOFF | PRD | 任务清单 |
| --- | --- | --- | --- |
| amara_local | `UE-AMARA/opus-research/HANDOFF.md` | `v1/PRD-v1.md` + `v2/PRD-v2.md` | `v1/TASK-BACKLOG-v1.md` |
| study | `study/HANDOFF.md` | `study/PRD.md` | `study/TASK-BACKLOG.md` |
| research | `research/hard-research-mcp/README.md` | `03-adoption-roadmap.md` | 同上 R0–R3 |

**接手某工程，只读该工程入口，不跨读。** 三个 HANDOFF 各自自包含，外部关系一句话交代（见各 HANDOFF §「外部依赖/消费者」）。

---

## 3. 评审落点（统一，不散落）

所有 Opus 评审统一落 **根级 `opus-review/<工程名>/`**：

```
opus-review/
├── README.md                  # 索引（按工程分列）
├── amara_local/               # amara_local 的所有评审/验收
│   ├── 2026-06-05-codex-work-review.md   (首轮，已过时)
│   └── 2026-06-05-v1-acceptance.md       (V1 验收)
├── study/                     # study 的评审（若有）
└── hard-research-mcp/         # 调研评审
    └── 2026-06-05-research-package-review.md
```

**已清理状态（2026-06-05）**：
- `study/codex-review/`（Codex 自己的实现计划）→ 保留在 study 内（属于 study 的开发文档，不是 Opus 评审）。
- `study/opus-review/`（Opus 对 study 的评审）→ 已迁移到根 `opus-review/study/`，保持「Opus 评审统一在根 opus-review」。
- 当前拆分核验证据见根级 `opus-review/PROJECT-SPLIT-STATUS.md`。

> 根级 `OPUS_REVIEW_HANDOFF.md` 是「评审总入口」，指向三个工程各自的 handoff——保留，但只做路由，不写具体内容。

---

## 4. Git commit 规范（防止提交串）

### 4.1 scope 前缀（必须）

每个 commit 的 type 后带工程 scope：

```
feat(amara): ...      # src/amara_local/ 改动
feat(study): ...      # study/ 改动
docs(research): ...   # research/hard-research-mcp/ 改动
docs(opus): ...       # opus-review/ 评审改动
docs(amara): ...      # UE-AMARA/opus-research/ 规划改动
```

### 4.2 单工程单提交（强约束）

**一个 commit 只动一个工程的文件。** 禁止一次 commit 同时改 `src/amara_local/` 和 `study/`。跨工程的契约改动（如 study store schema 影响 amara 消费），拆成两个 commit，各自 scope，commit message 互相引用。

### 4.3 staging 纪律

- `git add` 只加当前工程目录，**不用 `git add -A` / `git add .`**。
- 提交前 `git status --short` 确认没有别的工程的脏文件混入。
- runtime/IP 产物（`study/{work,store,cache,frames}/`、各 `outputs/`）已 gitignore，不提交。

---

## 5. Codex 工程拆分执行记录

2026-06-05 已完成一次性整理：

- `docs(study): 迁移 Opus 评审到根目录`
  - `study/opus-review/*` 已迁移到 `opus-review/study/`
  - `study/HANDOFF.md` 已改为指向 `../opus-review/study/`
  - `study/codex-review/` 保留不动
- `docs(opus): 补齐 Study 评审索引`
  - `opus-review/README.md` 已加入 `study/` 子目录指针
- `docs(opus): 重整根级评审交接入口`
  - 根级 `OPUS_REVIEW_HANDOFF.md` 已改为三工程路由
- `docs(opus): 补三工程拆分状态证据`
  - 新增 `opus-review/PROJECT-SPLIT-STATUS.md`，记录逻辑边界、物理独立仓库快照和验证命令

后续不要重复执行迁移动作；若继续开发，按第 4 节 commit 纪律进入单一工程。

---

## 6. 速查：我现在该进哪个工程？

| 你要做的事 | 进哪个工程 | 读哪个 HANDOFF |
| --- | --- | --- |
| 开发/验收 amara 插件 | amara_local | `UE-AMARA/opus-research/HANDOFF.md` |
| 处理教学视频/知识库 | study | `study/HANDOFF.md` |
| 落地社区 MCP 后端 | research → amara_local V2 | `research/hard-research-mcp/README.md` + `v2/PRD-v2.md` |
| 写评审报告 | （任意工程）→ 落 `opus-review/<工程>/` | 对应工程 HANDOFF |
