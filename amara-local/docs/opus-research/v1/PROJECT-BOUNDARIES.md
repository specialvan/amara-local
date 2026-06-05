# Amara Package Boundaries and Collaboration Rules

Date: 2026-06-06

This document is the single source of truth for the current Amara package boundaries. The root Amara entry surface should expose the three package directories only; root-level Amara handoff/review routers are intentionally removed.

## Three Packages

| Package | Code / Content Directory | Planning / Docs | Role | Current State |
| --- | --- | --- | --- | --- |
| `amara-local` | `amara-local/src/amara_local/` | `amara-local/docs/opus-research/` | Local Amara plugin development and acceptance | V1 code loop exists; still needs UE live G5 evidence |
| `amara-study` | `amara-study/study/` | `amara-study/study/` | Extension knowledge base producer | Lightweight pipeline exists |
| `amara-research` | `amara-research/` | `amara-research/` | Research and development方案输入 | Research package exists; feeds V2/R0 |

## Non-Negotiable Boundary

The packages must not mix implementation directories.

The only allowed runtime cross-package relationship is:

```python
from study.store.retrieval import query_cards
```

`amara-local` may read `amara-study` store/catalog outputs. This is a designed producer/consumer contract, not a coupling bug.

`amara-research` provides evidence, fit-gap analysis, scorecards, and adoption roadmaps for `amara-local` V2/R0. It is not `amara-local` V1 live execution proof.

## Entry Points

| Package | Handoff | Product / Planning | Tasks |
| --- | --- | --- | --- |
| `amara-local` | `amara-local/OPUS_REVIEW_HANDOFF.md` | `amara-local/docs/opus-research/v1/PRD-v1.md`, `amara-local/docs/opus-research/v2/PRD-v2.md` | `amara-local/docs/opus-research/v1/TASK-BACKLOG-v1.md` |
| `amara-study` | `amara-study/OPUS_REVIEW_HANDOFF.md` | `amara-study/study/PRD.md` | `amara-study/study/TASK-BACKLOG.md` |
| `amara-research` | `amara-research/OPUS_REVIEW_HANDOFF.md` | `amara-research/03-adoption-roadmap.md` | R0-R3 in roadmap |

## Review Locations

| Package | Review Directory |
| --- | --- |
| `amara-local` | `amara-local/opus-review/` |
| `amara-study` | `amara-study/opus-review/` |
| `amara-research` | `amara-research/opus-review/` |

There is no root `opus-review/` directory. Package-specific reviews stay inside the owning package.

## Split Status

- The Amara work is physically grouped into `amara-local/`, `amara-study/`, and `amara-research/`.
- Root `OPUS_REVIEW_HANDOFF.md`, root `opus-review/`, old `UE-AMARA/`, and old `research/` are not valid entry points.
- Python import names remain stable: `amara_local` and `study`.
- Runtime/IP outputs remain local and are not committed by default.

## Historical Independent Repository Snapshots

These repositories are historical external snapshots, not submodules of this repository.

| Independent Repo | Path | Last Known Current Commit | Former Scope |
| --- | --- | --- | --- |
| `ue5-amara-local` | `D:\workspace\ue5-amara-local` | `0b247fe fix: 使用 UE 内置 Niagara 模板种子` | `src/amara_local/`, `UE-AMARA/opus-research/`, `opus-review/amara_local/` |
| `ue5-study-knowledge` | `D:\workspace\ue5-study-knowledge` | `078cb98 docs: 增加 Opus 独立评审入口` | `study/`, `opus-review/study/` |
| `ue5-mcp-research` | `D:\workspace\ue5-mcp-research` | `140490d docs: 增加 Opus 独立评审入口` | `research/hard-research-mcp/`, `opus-review/hard-research-mcp/` |

## Verification Commands

```powershell
python -m pytest tests\data\test_amara_package_layout.py -q
python -m pytest amara-local\src\amara_local\tests -q
python -m pytest amara-study\study\tests\study -q
python -m pytest -q
```

Research schema validation:

```powershell
python -m json.tool amara-research\backend_inventory.schema.json
python -m json.tool amara-research\claim-register.schema.json
python -m json.tool amara-research\claim-register.seed.json
```

## Commit Scope Rules

Use package scopes:

```text
feat(amara-local): ...
feat(amara-study): ...
docs(amara-research): ...
docs(opus): ...
```

One commit should touch one package unless the user explicitly asks for a coordinated restructure. Cross-package contract changes should be split into package-scoped commits when preparing final history.

Do not stage with `git add -A` or `git add .`; stage the intended package paths.

## Quick Routing

| Work | Package | Start With |
| --- | --- | --- |
| Develop or review local Amara plugin | `amara-local` | `amara-local/OPUS_REVIEW_HANDOFF.md` |
| Process learning material or knowledge store | `amara-study` | `amara-study/OPUS_REVIEW_HANDOFF.md` |
| Research MCP/community backend方案 | `amara-research` | `amara-research/OPUS_REVIEW_HANDOFF.md` |
