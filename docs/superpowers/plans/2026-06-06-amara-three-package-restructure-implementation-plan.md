# Amara Three-Package Restructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move Amara work into `amara-local`, `amara-study`, and `amara-research` top-level packages while preserving current Python imports and CLIs.

**Architecture:** This is a filesystem/package-boundary refactor. Runtime imports stay as `amara_local` and `study`; `pyproject.toml`, test paths, path helpers, and docs are updated to point at the new package roots.

**Tech Stack:** Python 3.11, setuptools package discovery, pytest, PowerShell file moves.

---

## File Structure

- Create `amara-local/` as the owner of `amara_local` source, Amara PRDs/handoff docs, and Amara Opus review evidence.
- Create `amara-study/` as the owner of the `study` Python package, Study PRD/backlog/handoff docs, Study tests, and Study Opus review evidence.
- Create `amara-research/` as the owner of MCP research docs, schemas, backend notes, probe scripts, and research Opus review evidence.
- Keep root `src/ue5_mangju_pipeline/`, root `tests/`, and root `docs/` as baseline pipeline material. Do not keep root Amara handoff/review routers.

## Task 1: Add Layout Regression Test

**Files:**
- Create: `tests/data/test_amara_package_layout.py`

- [ ] **Step 1: Write the failing test**

Add assertions for the target top-level package layout, pyproject path discovery, Study default runtime root, and research schema location.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests\data\test_amara_package_layout.py -q`

Expected before moving files: failures for missing `amara-local`, `amara-study`, and `amara-research` paths.

## Task 2: Move Files Into Package Roots

**Files:**
- Move: `src/amara_local/` to `amara-local/src/amara_local/`
- Move: `UE-AMARA/opus-research/` to `amara-local/docs/opus-research/`
- Move: `opus-review/amara_local/` to `amara-local/opus-review/`
- Move: `study/` to `amara-study/study/`
- Move: `opus-review/study/` to `amara-study/opus-review/`
- Move: `research/hard-research-mcp/*` to `amara-research/`
- Move: `research/docs/` to `amara-research/docs/`
- Move: `research/scripts/` to `amara-research/scripts/`
- Move: `research/UE58McpProbe/` to `amara-research/UE58McpProbe/`
- Move: `opus-review/hard-research-mcp/` to `amara-research/opus-review/`

- [ ] **Step 1: Create package directories**

Run: `New-Item -ItemType Directory -Force amara-local, amara-study, amara-research`

- [ ] **Step 2: Move files with native PowerShell**

Use `Move-Item -LiteralPath ...` for each source path after verifying each target is under the repository root.

## Task 3: Update Configuration and Path Helpers

**Files:**
- Modify: `pyproject.toml`
- Modify: `.gitignore`
- Modify: `amara-study/study/config.py`
- Modify: `amara-study/study/cli.py`
- Modify: `amara-local/src/amara_local/tests/test_backend_inventory.py`
- Modify: `tests/integration/test_ue58_phase0_inventory_script.py`

- [ ] **Step 1: Update package discovery**

Set pytest `pythonpath` to include `src`, `amara-local/src`, `amara-study`, and `.`. Set testpaths to include root tests, `amara-local/src/amara_local/tests`, and `amara-study/study/tests`.

- [ ] **Step 2: Update Study root resolution**

Teach `StudySettings.from_project_root()` to use `root / "amara-study" / "study"` when present, falling back to `root / "study"` for standalone compatibility.

- [ ] **Step 3: Update research schema/script references**

Change research paths from `research/hard-research-mcp/...` or `research/scripts/...` to `amara-research/...`.

## Task 4: Update Handoff and Boundary Documentation

**Files:**
- Modify: `README.md`
- Modify: `amara-local/docs/opus-research/v1/PROJECT-BOUNDARIES.md`
- Create: `amara-local/README.md`
- Create: `amara-local/OPUS_REVIEW_HANDOFF.md`
- Create: `amara-study/README.md`
- Create: `amara-study/OPUS_REVIEW_HANDOFF.md`
- Create: `amara-research/OPUS_REVIEW_HANDOFF.md`

- [ ] **Step 1: Update root routing**

Root docs should expose only `amara-local`, `amara-study`, and `amara-research` as Amara entry points.

- [ ] **Step 2: Add package handoffs**

Each package handoff should identify the package role, entry documents, review directory, and cross-package dependency rules.

- [ ] **Step 3: Remove outer handoff/review routers**

Delete root `OPUS_REVIEW_HANDOFF.md` and root `opus-review/` after their useful split status content is merged into the package boundary source.

## Task 5: Verify

**Commands:**
- `python -m pytest tests\data\test_amara_package_layout.py -q`
- `python -m pytest amara-local\src\amara_local\tests -q`
- `python -m pytest amara-study\study\tests\study -q`
- `python -m pytest -q`
- `git status --short`

Expected: all pytest commands exit 0; root no longer contains `OPUS_REVIEW_HANDOFF.md`, `opus-review/`, `UE-AMARA/`, or `research/`.
