# V2 R3 Context Layer Progress

Date: 2026-06-06

## Scope

This slice advances PRD-v2 FR-V2-6 / V2-C7:

- Add `ContextEvidence` side-channel artifacts for `unreal_api_mcp` and `gdep`.
- Keep context evidence out of `OperationPlan` execution and backend calls.
- Convert context source failures or missing payloads into explicit blocker evidence.
- Preserve license review metadata for PolyForm Noncommercial and Apache-2.0 sources.
- Let `shot plan` reference context evidence through compact payload-free `context_refs`.

## Implemented

- `amara_local.context.types`
  - Shared `amara_local.context_evidence` JSON shape.
  - Always marks `operation_plan_dependency=false` and `execute_path=false`.
  - Requires payload for available evidence.
  - Represents failures as `status=blocked` with `blockers`.

- `amara_local.context.unreal_api_mcp`
  - Source id: `unreal_api_mcp`.
  - Purpose: UE API signatures and deprecation checks.
  - License record: PolyForm Noncommercial, not allowed for commercial use without review.
  - Probe exceptions become blocker evidence.

- `amara_local.context.gdep`
  - Source id: `gdep`.
  - Purpose: project structure and impact analysis.
  - License record: Apache-2.0.
  - Supports a read-only local project scan for available disposable-copy project roots.
  - Indexes text/config files and Content `.uasset` / `.umap` paths without reading binary asset payloads.

- `amara_local.context.refs`
  - Compacts context evidence into planner-facing `context_refs`.
  - Drops heavy payloads and execution flags.
  - Keeps source id, status, query, purpose, evidence path, endpoint, license summary, and blockers.

- V2 readiness adjunct summary
  - `build_v2_readiness_pack()` now derives `r3.summary` for planner/context side-channel evidence.
  - The summary records available and blocked context evidence counts, blocked source ids, blocker text, skill-pack policy gaps, context-ref policy gaps, and any context source that incorrectly marks itself as an operation-plan dependency or execute path.
  - If any context source is blocked, marks itself as an operation-plan dependency, enters an execute path, a planner context ref lacks supplied ContextEvidence, a planner context ref names an `evidence_path` not supplied in the readiness pack, a planner context ref is blocked, a planner skill pack lacks Study provenance/template/backend mapping, or a skill-pack `technique_ref` is missing from OperationPlan top-level `technique_refs`, V2 readiness emits policy gaps and keeps `overall_status=not_ready`.
  - The CLI returns this same object as `r3_evidence`, and markdown shows blocked context evidence counts plus blocker text above the R3 evidence table.
  - `acceptance v2-readiness --evidence-root <outputs>` discovers R3 planner evidence and `amara_local.context_evidence` JSON automatically, using narrow predicates so unrelated runtime JSON is not treated as planner/context evidence.
  - Duplicate discovered/explicit planner and context paths are de-duplicated before summary counts are computed.

- CLI
  - `amara-local context collect --source {unreal_api_mcp,gdep} --query ... --payload-json ... --output ...`
- `amara-local context collect --source gdep --query ... --project-root <path> --output ...`
- Missing payload writes blocked context evidence instead of silently returning empty context.
- `amara-local shot plan --context-evidence <path>` attaches compact `context_refs`.
- `amara-local acceptance v2-readiness --evidence-root <outputs>` can now pick up those context artifacts directly for the R3 adjunct summary.

## Verification

- `python -m pytest src/amara_local/tests/test_context_refs.py src/amara_local/tests/test_context_evidence.py src/amara_local/tests/test_planner.py src/amara_local/tests/test_cli.py src/amara_local/tests/test_v2_readiness_pack.py -q`
  - Result: 107 passed
- `python -m pytest src/amara_local/tests -q`
  - Result: 268 passed
- `python -m pytest -q`
  - Result: 268 passed

## Remaining R3 Work

- Keep the V2 readiness pack current as new context evidence is collected.
- Replace payload-json wrapping with a live read-only `unreal_api_mcp` probe when that endpoint is locally available.
- Promote the local gdep project scan to an external gdep adapter only after a documented protocol or CLI contract is available.
