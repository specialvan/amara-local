# Amara Three-Package Restructure Design

Date: 2026-06-06

## Goal

Restructure the Amara work in this repository into three top-level engineering packages:

- `amara-local`: local Amara plugin development and acceptance.
- `amara-study`: Amara extension knowledge base production.
- `amara-research`: Amara research and development方案输入.

The restructure must make package boundaries visible in the filesystem while keeping the existing Python import names (`amara_local` and `study`) stable.

## Current Problem

Amara implementation, Study knowledge production, MCP research, planning documents, and Opus review outputs are spread across `src/amara_local/`, `study/`, `research/`, `UE-AMARA/opus-research/`, and root `opus-review/` subdirectories. The existing documents describe three logical projects, but the physical layout still makes review and handoff ambiguous.

## Target Layout

```text
ue5-niagara/
  amara-local/
    src/amara_local/
    docs/opus-research/
    opus-review/
    README.md
    OPUS_REVIEW_HANDOFF.md

  amara-study/
    study/
    opus-review/
    README.md
    OPUS_REVIEW_HANDOFF.md

  amara-research/
    README.md
    OPUS_REVIEW_HANDOFF.md
    backends/
    reviews/
    docs/
    scripts/
    UE58McpProbe/
    *.schema.json
    claim-register.seed.json

  src/ue5_mangju_pipeline/
  tests/
  docs/
  pyproject.toml
```

The repository root does not keep Amara handoff/review routers. Package-specific handoff and review material stays under the owning package.

## Package Boundaries

`amara-local` owns executable plugin code, V1/V2 PRD material, templates, safety, MCP client/backends, dry-run/live driver, rollback, asset retrieval, Study read-only consumption, and local acceptance packs.

`amara-study` owns source inventory, unpacking, parsing, video governance, TechniqueCard generation, SQLite/vector store, asset catalog feeds, audit, and acceptance evidence for knowledge production. It may produce store/catalog artifacts for `amara-local` to consume, but it does not execute UE edits.

`amara-research` owns MCP/community backend research, backend scorecards, claim registers, probe scripts, source registries, and adoption roadmap material. Its conclusions feed `amara-local` V2/R0 planning and must not be counted as `amara-local` V1 execution proof.

## Stable Interfaces

- Keep Python imports as `import amara_local` and `import study`.
- Keep CLI entry points as `amara-local` and `study`.
- Configure packaging through `pyproject.toml` so source discovery uses `amara-local/src` and `amara-study`.
- Update tests and path helpers to resolve the new package roots.

## Verification

Verification must include:

- A package-layout regression test that fails against the old layout and passes after the move.
- Focused `amara_local` tests from `amara-local/src/amara_local/tests`.
- Focused `study` tests from `amara-study/study/tests/study`.
- Full default `python -m pytest -q` from the repository root.

## Migration Constraints

- Do not delete the explicit contract that `amara-local` may read `amara-study` store/catalog outputs.
- Do not move unrelated `ue5_mangju_pipeline` code into the Amara packages.
- Do not commit runtime/IP outputs.
