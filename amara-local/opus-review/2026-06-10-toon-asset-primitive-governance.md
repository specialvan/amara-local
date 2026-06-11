# Toon AssetPrimitive Governance

Date: 2026-06-10

## Scope

This slice implements the first `amara-local` response to the toon research handoff recommendation to turn production-pattern research into governed shot capabilities and reusable asset primitives.

## Implemented

- Added `amara_local.assets.primitives` with a fixed toon shot capability vocabulary:
  - `toon_npr_material`
  - `toon_outline`
  - `toon_postprocess`
  - `niagara_fx_attach`
  - `sequencer_shot_build`
  - `mrq_preview_render`
- Added `AssetPrimitive` validation helpers that allow technique-only records as non-live notes but reject them for live apply.
- Added execute blockers for external live asset primitives without source reference and `license.name` evidence.
- Preserved ShotSpec `asset_primitives` in `OperationPlan`, so driver preflight can enforce the contract.
- Extended V2 R3 planner evidence with `asset_primitive_count`, `asset_primitive_ids`, `asset_primitive_capabilities`, and `asset_primitive_policy_gaps`.
- Extended readiness discovery so asset-primitive-only OperationPlan artifacts are picked up from `--evidence-root`.
- Added readiness policy gaps for invalid live asset primitives, making the V2 pack `not_ready` before live execute is attempted.
- Added R3 markdown visibility for AssetPrimitive counts, primitive ids, capabilities, and AssetPrimitive policy gaps.
- Added a readiness-only artifact check for live AssetPrimitive `acceptance_image` paths; missing image artifacts now become R3 policy gaps.
- Added live UE asset path scope checks for `ue_asset_path`, `preview_level`, and `mrq_preset`; values outside `/Game/AI_Drafts/` now block execute before MCP toolset loading and make R3 readiness `not_ready`.
- Added live AssetPrimitive `inputs` governance. Live primitives now require a non-empty `inputs` object, and R3 evidence/markdown surfaces input keys for audit review.
- Hardened evidence-root discovery so OperationPlans with a present but malformed `asset_primitives` field are still consumed as R3 planner evidence and produce policy gaps instead of being skipped.
- Extended the same R3 malformed-container discovery rule to planner `technique_refs`, `skill_packs`, and `context_refs`; non-string or empty `technique_refs` items are rejected before skill-pack closure, so invalid adjunct containers and string-castable technique refs cannot disappear from readiness evidence.
- Hardened Study skill-pack evidence so string-castable malformed `card_id`, `provenance.card_id`, `technique_ref`, `template_candidates`, and `backend_capabilities` values become R3 policy gaps instead of satisfying provenance, template, backend, or closure checks.
- Hardened planner context-ref evidence so string-castable malformed `source_id`, `status`, `evidence_path`, and `blockers` values become R3 policy gaps instead of satisfying context-source, evidence-path, or blocker-text checks.
- Hardened supplied ContextEvidence so string-castable malformed `source_id`, `status`, and `blockers` values plus non-boolean dependency/execute flags become R3 policy gaps instead of satisfying context-source backing or execute-path separation checks.
- Hardened explicit R3 planner and ContextEvidence path consumption so missing artifacts, unreadable JSON, non-object JSON payloads, and wrong declared artifact types become policy gaps instead of silently counting as empty side-channel evidence.

## Boundary

This does not claim production toon quality, completed human review, runtime Data Channel receipt, or visible project-owned Niagara. It only adds an enforceable local governance contract for reusable toon asset primitives before live apply.

## Verification

```text
python -m pytest src/amara_local/tests/test_asset_primitives.py src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_unlicensed_external_asset_primitive src/amara_local/tests/test_planner.py::test_build_operation_plan_preserves_asset_primitives_for_execute_gate -q
7 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_invalid_asset_primitive src/amara_local/tests/test_v2_readiness_pack.py::test_discover_v2_readiness_evidence_finds_asset_primitive_planner_only -q
2 passed

python -m pytest src/amara_local/tests/test_asset_primitives.py src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_invalid_asset_primitive src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_markdown_lists_asset_primitives src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_missing_asset_primitive_acceptance_image src/amara_local/tests/test_v2_readiness_pack.py::test_discover_v2_readiness_evidence_finds_asset_primitive_planner_only -q
9 passed

python -m pytest src/amara_local/tests/test_asset_primitives.py src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_unlicensed_external_asset_primitive src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_asset_primitive_without_inputs src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_asset_primitive_outside_ai_drafts src/amara_local/tests/test_planner.py::test_build_operation_plan_preserves_asset_primitives_for_execute_gate src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_invalid_asset_primitive src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_markdown_lists_asset_primitives src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_missing_asset_primitive_acceptance_image src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_asset_primitive_without_inputs src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_asset_primitive_outside_ai_drafts src/amara_local/tests/test_v2_readiness_pack.py::test_discover_v2_readiness_evidence_finds_asset_primitive_planner_only src/amara_local/tests/test_v2_readiness_pack.py::test_discover_v2_readiness_evidence_finds_malformed_asset_primitive_planner -q
18 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "malformed_skill_pack_planner or malformed_context_ref_planner"
2 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "malformed_technique_refs_container or non_string_technique_ref_items or malformed_technique_refs_planner"
3 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "non_string_skill_pack_technique_ref or string_castable_skill_pack_lists or string_castable_skill_pack_card_ids"
3 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "string_castable_context_ref_scalars or string_castable_context_ref_blockers"
2 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "malformed_context_evidence_fields or malformed_context_source"
2 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "non_object_planner_evidence_payload or non_object_context_evidence_payload"
2 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "missing_planner_evidence_path or unreadable_planner_evidence_json or missing_context_evidence_path or unreadable_context_evidence_json"
4 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "wrong_type_planner_evidence or wrong_type_context_evidence"
2 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q
257 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q
315 passed

python -m pytest src/amara_local/tests -q
639 passed

python -m pytest -q
918 passed
```
