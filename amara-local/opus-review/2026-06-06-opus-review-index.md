# Opus Review Index - amara_local 2026-06-06

Date: 2026-06-06
Executor: Codex
Scope: Current `amara-local` V1/V2 engineering handoff for Opus review.

## Recommended Review Order

1. `OPUS_REVIEW_HANDOFF.md`
2. `opus-review/2026-06-06-v1-live-acceptance.md`
3. `opus-review/2026-06-06-v2-r1-backend-abstraction.md`
4. `opus-review/2026-06-06-v2-r2-community-preflight.md`
5. `opus-review/2026-06-06-v2-r3-context-layer.md`
6. `opus-review/2026-06-06-v2-r3-readiness-pack.md`
7. `opus-review/2026-06-06-v2-risk-register.md`
8. `opus-review/2026-06-10-toon-asset-primitive-governance.md`
9. `opus-review/2026-06-10-ue58-mcp-scene-iteration-alignment.md`

## Review Questions

- Does V1 G1-G8 live acceptance now require enough real evidence to prevent unsafe-boundary, stale, blocked dry-run/live traces, missing or execute-mode dry-run manifest links, malformed, text-only retrieval, missing-thumbnail retrieval, invalid-bounds retrieval, bare technique-ref knowledge, stale KB/plan discovery, KB/plan card mismatches, thin quality, or thin blocker artifacts from passing?
- Does V2 R1 keep the official UE5.8 MCP backend compatible while adding explicit routing, safety classification, and G10 dry-run parity rejection for blocked reports, incomplete operation evidence, backend-preview calls not linked to report operation kind/tool/arguments, unsafe planned-write evidence, unsafe backend-preview write arguments, unsafe compiled calls, or declared safety classes that do not match the current classifier?
- Does V2 R2 keep VibeUE/Monolith constrained to read-only preflight evidence without enabling execute routing?
- Does V2 R3 preserve context evidence as planner side-channel metadata while requiring explicit planner/ContextEvidence artifacts to exist, load as JSON, have object-shaped payloads, and declare the expected `plan_type` / `evidence_type`, requiring planner context refs to be backed by matching ContextEvidence artifacts, requiring context-ref `source_id` / `status` / `evidence_path` / `blockers` evidence to be strict string/list shapes, requiring supplied ContextEvidence `source_id` / `status` / `blockers` evidence and dependency/execute flags to be strict string/list/boolean shapes, requiring skill-pack `card_id`, provenance, `technique_ref`, template, and backend evidence to be strict string/list shapes, requiring skill-pack `technique_ref` values to be linked through OperationPlan top-level `technique_refs`, discovering malformed `technique_refs` / `skill_packs` / `context_refs` / `asset_primitives` containers instead of skipping them, rejecting non-string `technique_refs`, skill-pack field values, context-ref field values, and supplied context-evidence field values instead of string-casting them, and treating blocked/invalid adjunct evidence as readiness policy gaps?
- Do G9-G11 readiness semantics stay conservative enough for governance-first promotion, including G11 approval-request blocked operations, blocker lists, trace/shot identity, request id, required-review labels, human-reviewer signature metadata, and markdown audit content matching the report's dangerous operations/blockers, review obligations, and report/manifest identity, including embedded manifest trace/shot consistency?
- Are license-locked backends registered as `risk_only` without code dependency or execute routing?
- Did the post-`f77996c` remediation remove the test dependency on dirty `../amara-research/backend_inventory.schema.json` by using the local `amara-local` schema contract?
- Does the new Toon `AssetPrimitive` contract carry ShotSpec asset primitive metadata into OperationPlan evidence, discover present-but-malformed primitive evidence as a policy gap, require and surface live primitive input keys in R3 markdown, keep live UE primitive paths under `/Game/AI_Drafts/`, require acceptance-image evidence artifacts during readiness, and block unlicensed external live asset primitives before any MCP toolset loading or write call?
- Does the new UE5.8 MCP scene-iteration route keep batch asset/scene beautification on `ProgrammaticToolset.ProgrammaticToolset.Execute`, PCG generation on `PCGToolset.PCGToolset.SpawnGraphInstance` / `ExecuteGraphInstance`, reject malformed PCG graph refs and out-of-scope `/Game` paths, preserve the escape-hatch governance boundary for ProgrammaticToolset, and surface malformed scene-iteration planner evidence through V2 R3 readiness policy gaps and markdown?

## Verification Evidence

```text
cd D:\workspace\ue5-niagara\amara-local
python -m pytest src/amara_local/tests -q
652 passed

cd D:\workspace\ue5-niagara
python -m pytest -q
943 passed
```

Post-Opus return note: `claude-review/docs/v2/2026-06-06-opus-deep-review.md` is preserved as the rejection snapshot. Current review should use the closure evidence in `OPUS_REVIEW_HANDOFF.md`, including G1/G2 boundary-evidence hardening, G2 dry-run manifest link hardening, G2/G5 blocker-free manifest hardening, G3 visual retrieval hardening, G4 KB-to-plan provenance hardening, G6 safety-checklist hardening, G7 seed evidence hardening, and G8 blocker-detail hardening, plus the updated R2/R3 notes below.

## Explicit Exclusions

- `../amara-research` UE runtime/project dirty files are excluded from this `amara-local` handoff.
- Community backend execution remains disabled.
- StraySpark and UE-MCP remain risk-only concept references, not dependencies or backends.
- Escape-hatch/destructive operations remain blocked automatically.
